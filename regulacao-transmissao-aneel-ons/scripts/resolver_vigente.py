#!/usr/bin/env python3
"""Resolve qual(is) documento(s) dos Procedimentos de Rede do ONS (ou do Proret da ANEEL) está(ão) vigente(s).

Lê references/pr_vigentes.tsv (instantâneo da página "Vigentes" do ONS) e, para cada
par (submódulo, tipo de documento), escolhe a revisão com a maior data de vigência
que já começou na data de referência. Revisões com vigência futura saem como
"programada"; revisões superadas que ainda aparecem na página saem como "superada".

A primeira linha do TSV guarda a data do instantâneo ("# instantaneo: AAAA-MM-DD").
Se o índice tiver mais de 60 dias, o script avisa que é preciso conferir a página
oficial antes de citar.

Uso (a partir do diretório da skill, ou com o caminho completo do script):
  python3 scripts/resolver_vigente.py 6.7            # um submódulo
  python3 scripts/resolver_vigente.py 2.11 9.2       # vários
  python3 scripts/resolver_vigente.py 7 --data 2026-12-01   # módulo inteiro, em outra data
  python3 scripts/resolver_vigente.py --busca proteção      # procura no título
  python3 scripts/resolver_vigente.py --tema "parcela variável"  # tema -> documentos vigentes
  python3 scripts/resolver_vigente.py 1.2 --vigentes        # esconde revisões superadas
  python3 scripts/resolver_vigente.py --status              # idade de todos os índices
  python3 scripts/resolver_vigente.py --proret 9.1 2.5      # Proret (ANEEL): versão vigente e programada
  python3 scripts/resolver_vigente.py --proret 9            # módulo inteiro do Proret
  python3 scripts/resolver_vigente.py --proret --busca TUST # procura no título do Proret

O Proret vem de references/proret_vigentes.tsv (instantâneo da página do Proret na ANEEL). A página
marca a "versão vigente" sem a data de início; versões com vigência futura anunciada na página
("terá vigência a partir de") viram vigentes nessa data e a anterior passa a superada.
"""
import argparse
import csv
import datetime as dt
import json
import pathlib
import re
import signal
import sys
import unicodedata

TSV = pathlib.Path(__file__).resolve().parent.parent / "references" / "pr_vigentes.tsv"
PAGINA_VIGENTES = "https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes"
VALIDADE_DIAS = 60


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def parse_date(s: str) -> dt.date:
    """Lê a data dd/mm/aaaa do campo de vigência (que pode trazer "(Retificado)")."""
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", s)
    if not m:
        raise ValueError(f"data de vigência inválida: {s!r}")
    d, mth, y = map(int, m.groups())
    return dt.date(y, mth, d)


def load(path: pathlib.Path = TSV):
    """Devolve (linhas do índice, data do instantâneo ou None)."""
    instantaneo = None
    linhas = []
    with open(path, encoding="utf-8") as f:
        for linha in f:
            if linha.startswith("#"):
                m = re.match(r"#\s*instantaneo:\s*(\d{4}-\d{2}-\d{2})", linha)
                if m:
                    instantaneo = dt.date.fromisoformat(m.group(1))
                continue
            linhas.append(linha)
    return list(csv.DictReader(linhas, delimiter="\t")), instantaneo


def sub_key(sub: str):
    return tuple(int(x) for x in sub.split("."))


def matches(sub: str, query: str) -> bool:
    return sub == query or sub.startswith(query + ".")


def aviso_instantaneo(instantaneo, hoje: dt.date, pagina: str = PAGINA_VIGENTES, nome: str = "Vigentes") -> str:
    """Linha sobre a idade do índice; começa com "ATENÇÃO" quando é preciso conferir a página."""
    if instantaneo is None:
        return (f"ATENÇÃO: o índice não informa a data do instantâneo. Confira a página "
                f"{nome} antes de citar: {pagina}")
    dias = (hoje - instantaneo).days
    base = f"Índice: instantâneo de {instantaneo:%d/%m/%Y} (há {dias} {'dia' if dias == 1 else 'dias'})."
    if dias > VALIDADE_DIAS:
        return (f"ATENÇÃO: {base} Passou de {VALIDADE_DIAS} dias: confira na página {nome} "
                f"se há revisão nova antes de citar: {pagina}")
    return base


def data_iso(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"data inválida: {s!r}; use o formato AAAA-MM-DD, ex.: 2026-12-01")


MAPA = TSV.parent / "mapa-temas.md"
PRORET_TSV = TSV.parent / "proret_vigentes.tsv"
PARAMETROS_PROPDI = "parametros_propdi.json"
PAGINA_PRORET = "https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/proret"
REPOSITORIO_PRORET = "https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/proret?ref_type=heads"
HISTORICO_PRORET = ("https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/proret/"
                    "historico_de_atualizacoes_submodulos_proret.pdf")
INDICES_MD = ["aneel-rste.md", "aneel-proret.md", "aneel-propdi.md", "ons-mpo.md", "ons-referencias.md"]
PARAMETROS_PV = "parametros_pv_rste.json"
INDICADORES_SM92 = "indicadores_sm92.json"
INDICADORES_M9 = "indicadores_modulo9.json"


def ler_mapa(path: pathlib.Path = MAPA):
    """Linhas da tabela do mapa de temas: dicts com tema, aneel, ons e mpo."""
    linhas = []
    for linha in path.read_text(encoding="utf-8").splitlines():
        cols = [c.strip() for c in linha.strip().strip("|").split("|")]
        if len(cols) != 4 or cols[0].startswith("Tema") or set(cols[0]) <= set("-: "):
            continue
        linhas.append(dict(zip(("tema", "aneel", "ons", "mpo"), cols)))
    return linhas


def subs_citados(texto: str):
    """Submódulos citados numa célula do mapa (ex.: "SM 2.12; 2.15; 2.16")."""
    return re.findall(r"(?<![\d.])(\d\.\d{1,2})(?![\d.])", texto)


def buscar_temas(consulta: str, mapa=None):
    """Linhas cujo tema contém todas as palavras da consulta; se nenhuma, procura em todas as colunas."""
    mapa = ler_mapa() if mapa is None else mapa
    palavras = norm(consulta).split()
    achou = [m for m in mapa if all(p in norm(m["tema"]) for p in palavras)]
    if not achou:
        achou = [m for m in mapa if all(p in norm(" ".join(m.values())) for p in palavras)]
    return achou


def status_indices(hoje: dt.date):
    """(arquivo, data do levantamento ou None, linha de aviso) para cada índice da skill."""
    _, instantaneo = load()
    r = [(TSV.name, instantaneo, aviso_instantaneo(instantaneo, hoje))]
    for nome in INDICES_MD:
        texto = (TSV.parent / nome).read_text(encoding="utf-8")
        m = re.search(r"[Ll]evantad[oa] em \*\*(\d{2}/\d{2}/\d{4})\*\*", texto)
        data = parse_date(m.group(1)) if m else None
        r.append((nome, data, aviso_instantaneo(data, hoje)))
    par = json.loads((TSV.parent / PARAMETROS_PV).read_text(encoding="utf-8"))
    data = dt.date.fromisoformat(par["conferido_em"])
    dias = (hoje - data).days
    aviso = (f"Parâmetros da PV: RSTE Mód. 4 rev. {par['revisao']}, conferidos em {data:%d/%m/%Y} "
             f"(há {dias} {'dia' if dias == 1 else 'dias'}).")
    if dias > VALIDADE_DIAS:
        aviso = (f"ATENÇÃO: {aviso} Passou de {VALIDADE_DIAS} dias: confira na página da ANEEL se o Módulo 4 "
                 f"ainda está na rev. {par['revisao']} antes de usar calcular_pv.py --rste.")
    r.append((PARAMETROS_PV, data, aviso))
    sm92 = json.loads((TSV.parent / INDICADORES_SM92).read_text(encoding="utf-8"))
    data = dt.date.fromisoformat(sm92["conferido_em"])
    dias = (hoje - data).days
    aviso = (f"Fórmulas do SM 9.2: {sm92['tipo']} rev. {sm92['revisao']}, conferidas em {data:%d/%m/%Y} "
             f"(há {dias} {'dia' if dias == 1 else 'dias'}).")
    rows, _ = load()
    vigente = revisao_vigente(rows, "9.2", sm92["tipo"], hoje)
    if vigente and vigente != sm92["revisao"]:
        aviso = (f"ATENÇÃO: {aviso} O índice indica a rev. {vigente} como vigente: "
                 "confira as fórmulas antes de usar calcular_indicador.py sm92.")
    elif dias > VALIDADE_DIAS:
        aviso = f"ATENÇÃO: {aviso} Passou de {VALIDADE_DIAS} dias: confira se o 9.2-IN mudou de revisão."
    r.append((INDICADORES_SM92, data, aviso))
    m9 = json.loads((TSV.parent / INDICADORES_M9).read_text(encoding="utf-8"))
    data = dt.date.fromisoformat(m9["conferido_em"])
    dias = (hoje - data).days
    revs = ", ".join(f"{k} rev. {v['revisao']}" for k, v in m9["submodulos"].items())
    aviso = f"Fórmulas do Módulo 9 (IN): {revs}; conferidas em {data:%d/%m/%Y} (há {dias} {'dia' if dias == 1 else 'dias'})."
    mudou = [f"{k} (índice: rev. {vig})" for k, v in m9["submodulos"].items()
             if (vig := revisao_vigente(rows, k, v["tipo"], hoje)) and vig != v["revisao"]]
    if mudou:
        aviso = (f"ATENÇÃO: {aviso} Mudou de revisão no índice: {', '.join(mudou)}. Confira as fórmulas desses "
                 "submódulos antes de usar calcular_indicador.py modulo9.")
    elif dias > VALIDADE_DIAS:
        aviso = f"ATENÇÃO: {aviso} Passou de {VALIDADE_DIAS} dias: confira se algum submódulo do Módulo 9 mudou de revisão."
    r.append((INDICADORES_M9, data, aviso))
    prows, pinst = load(PRORET_TSV)
    aviso = aviso_instantaneo(pinst, hoje, PAGINA_PRORET, "do Proret")
    futuras = sorted({(parse_date(x["vigencia"]), x["sub"], x["versao"]) for x in prows
                      if x["situacao"] == "programada" and parse_date(x["vigencia"]) > hoje})
    if futuras:
        aviso += " Programadas: " + "; ".join(f"{s} v{v} em {d:%d/%m/%Y}" for d, s, v in futuras) + "."
    r.append((PRORET_TSV.name, pinst, aviso))
    pd = json.loads((TSV.parent / PARAMETROS_PROPDI).read_text(encoding="utf-8"))
    data = dt.date.fromisoformat(pd["conferido_em"])
    dias = (hoje - data).days
    aviso = (f"Parâmetros do PROPDI: rev. {pd['revisao']} ({pd['instrumento']}), conferidos em {data:%d/%m/%Y} "
             f"(há {dias} {'dia' if dias == 1 else 'dias'}).")
    if dias > VALIDADE_DIAS:
        aviso = (f"ATENÇÃO: {aviso} Passou de {VALIDADE_DIAS} dias: confira na página do PROPDI se houve resolução "
                 "que alterou os anexos antes de usar calcular_propdi.py.")
    r.append((PARAMETROS_PROPDI, data, aviso))
    r.append(status_obrigacoes(hoje))
    return r


def status_obrigacoes(hoje: dt.date):
    """Idade do índice de obrigações e itens lidos numa revisão que deixou de ser a vigente."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import consultar_obrigacoes as co
    linhas, data = co.carregar()
    vig = co.Vigencia(hoje)
    aviso = co.aviso_idade(data, hoje)
    mudou = sorted({f"{o['documento']}{'-' + o['tipo'] if o['tipo'] else ''}" for o in linhas if vig.aviso(o)})
    if mudou:
        aviso = (f"ATENÇÃO: {aviso.removeprefix('ATENÇÃO: ')} Documentos que mudaram de revisão: {', '.join(mudou)}. "
                 "Releia os prazos deles e atualize obrigacoes.tsv.")
    return co.TSV.name, data, aviso


def revisao_vigente(rows, sub: str, tipo: str, hoje: dt.date):
    """Revisão mais recente do submódulo/tipo com vigência até hoje, segundo o índice."""
    docs = sorted(((parse_date(x["vigencia"]), x["rev"]) for x in rows
                   if x["sub"] == sub and x["tipo"] == tipo and parse_date(x["vigencia"]) <= hoje), reverse=True)
    return docs[0][1] if docs else None


def chave_proret(sub: str):
    m = re.fullmatch(r"(\d+)\.(\d+)(A?)", sub)
    return (int(m.group(1)), int(m.group(2)), m.group(3)) if m else (999, 0, sub)


def casa_proret(sub: str, consulta: str) -> bool:
    """'9' = módulo inteiro; '2.5' = 2.5 e 2.5A; '2.5A' = só o 2.5A."""
    c = consulta.upper()
    return sub == c or sub == c + "A" or sub.startswith(c + ".")


def situacao_proret(docs, ref: dt.date):
    """[(linha, situação)] de um submódulo do Proret na data de referência."""
    datadas = sorted((d for d in docs if d["vigencia"] and d["situacao"] in ("vigente", "programada")),
                     key=lambda d: parse_date(d["vigencia"]))
    comecou = [d for d in datadas if parse_date(d["vigencia"]) <= ref]
    r = []
    for d in docs:
        st = d["situacao"]
        if st == "programada":
            st = "VIGENTE" if d in comecou and d is comecou[-1] else ("programada" if d not in comecou else "superada")
        elif st == "vigente":
            st = "superada" if comecou else "VIGENTE"
        r.append((d, st))
    return r


def imprimir_proret(rows, ref: dt.date, instantaneo):
    grupos = {}
    for r in rows:
        grupos.setdefault(r["sub"], []).append(r)
    passado = instantaneo and ref < instantaneo
    for sub in sorted(grupos, key=chave_proret):
        for d, st in situacao_proret(grupos[sub], ref):
            versao = f"versão {d['versao']}" if d["versao"] else "sem versão publicada"
            if d["situacao"] in ("vigente", "programada"):
                partes = [versao, d["ato"] or "ato não identificado", f"vigência {d['vigencia']}" if d["vigencia"]
                          else "vigência: a página não informa a data de início", st]
            else:
                partes = [f"situação na página: {st}"]
            print(f"Proret Submódulo {d['sub']} — {d['titulo']}\n  Módulo {chave_proret(sub)[0]}: {d['modulo']}\n"
                  f"  {' | '.join(partes)}")
            if d["url"]:
                print(f"  {d['url']}")
            if d["pasta"]:
                print(f"  todas as versões: {d['pasta']}")
            if d["notas"]:
                print(f"  {d['notas']}")
            print()
    if passado:
        print(f"Data anterior ao instantâneo: a página só mostra a versão vigente hoje. Para a versão de "
              f"{ref:%d/%m/%Y}, consulte a pasta 'todas as versões' e o histórico de atualizações: {HISTORICO_PRORET}")


def imprimir_documentos(rows, ref: dt.date, so_vigentes: bool = False):
    groups = {}
    for r in rows:
        groups.setdefault((r["sub"], r["tipo"]), []).append(r)
    for k in sorted(groups, key=lambda k: (sub_key(k[0]), k[1])):
        docs = sorted(groups[k], key=lambda r: parse_date(r["vigencia"]))
        started = [d for d in docs if parse_date(d["vigencia"]) <= ref]
        current = started[-1] if started else None
        for d in docs:
            if d is current:
                status = "VIGENTE"
            elif parse_date(d["vigencia"]) > ref:
                status = "programada"
            else:
                status = "superada"
            if so_vigentes and status == "superada":
                continue
            print(f"SM {d['sub']} — {d['titulo']}\n  {d['tipo']} ({d['tipo_nome']}) | rev. {d['rev']} | "
                  f"vigência {d['vigencia']} | {status}\n  {d['url']}\n")


def main():
    if hasattr(signal, "SIGPIPE"):  # saída cortada (ex.: | head) não vira traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    ap = argparse.ArgumentParser(description="Escolhe a revisão vigente dos Procedimentos de Rede do ONS.")
    ap.add_argument("submodulos", nargs="*", help="ex.: 6.7, 2.11, 9 (módulo inteiro)")
    ap.add_argument("--data", type=data_iso, help="data de referência AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--busca", help="texto a procurar no título do submódulo")
    ap.add_argument("--tema", help="assunto da pergunta: mostra os documentos do mapa de temas e os vigentes")
    ap.add_argument("--vigentes", action="store_true", help="esconde as revisões superadas")
    ap.add_argument("--status", action="store_true", help="mostra a data e a idade de todos os índices")
    ap.add_argument("--proret", action="store_true", help="consulta o Proret (ANEEL) em vez dos Procedimentos de Rede")
    a = ap.parse_args()
    hoje = dt.date.today()
    ref = a.data or hoje

    if a.status:
        print(f"Hoje: {hoje:%d/%m/%Y}. Índices com mais de {VALIDADE_DIAS} dias precisam ser conferidos "
              "na página oficial antes de citar.\n")
        for nome, data, aviso in status_indices(hoje):
            print(f"{nome}\n  {aviso}")
        print("\nO MPO muda toda semana: confira sempre na página, qualquer que seja a idade do índice.")
        return

    if a.proret:
        rows, instantaneo = load(PRORET_TSV)
        print(f"Data de referência: {ref.isoformat()} — Proret (ANEEL)")
        print(aviso_instantaneo(instantaneo, hoje, PAGINA_PRORET, "do Proret"))
        print()
        if a.busca:
            rows = [r for r in rows if norm(a.busca) in norm(f"{r['titulo']} {r['modulo']}")]
        if a.submodulos:
            rows = [r for r in rows if any(casa_proret(r["sub"], s) for s in a.submodulos)]
        if not rows:
            print(f"Nenhum submódulo do Proret encontrado. Confira a página de vigência ({PAGINA_PRORET}) "
                  f"e o repositório oficial ({REPOSITORIO_PRORET}).")
            sys.exit(1)
        imprimir_proret(rows, ref, instantaneo)
        return

    rows, instantaneo = load()
    print(f"Data de referência: {ref.isoformat()}")
    print(aviso_instantaneo(instantaneo, hoje))
    if instantaneo and ref > instantaneo:
        print("Revisões publicadas depois do instantâneo não aparecem aqui.")
    print()

    if a.tema:
        temas = buscar_temas(a.tema)
        if not temas:
            print(f"Nenhum tema do mapa corresponde a {a.tema!r}. Tente outras palavras, --busca no título "
                  "dos submódulos ou leia references/mapa-temas.md.")
            sys.exit(1)
        for t in temas:
            print(f"Tema: {t['tema']}\n  ANEEL (RSTE; Proret; PROPDI): {t['aneel']}\n"
                  f"  ONS — Procedimentos de Rede: {t['ons']}\n  ONS — MPO / Referências: {t['mpo']}\n")
            proret = re.findall(r"Proret (\d+\.\d+A?)(?: a (\d+\.\d+))?", t["aneel"])
            if proret:
                prows, pinst = load(PRORET_TSV)
                escolhidos = []
                for ini, fim in proret:
                    if fim:
                        lo, hi = chave_proret(ini), chave_proret(fim)
                        escolhidos += [r for r in prows if lo <= chave_proret(r["sub"]) <= (hi[0], hi[1], "Z")]
                    else:
                        escolhidos += [r for r in prows if casa_proret(r["sub"], ini)]
                vistos = []
                for r in escolhidos:
                    if r not in vistos and r["situacao"] in ("vigente", "programada"):
                        vistos.append(r)
                print("  Proret — versões no índice:")
                imprimir_proret(vistos, ref, pinst)
            subs = subs_citados(t["ons"])
            fora = [s for s in subs if not any(r["sub"] == s for r in rows)]
            imprimir_documentos([r for r in rows if r["sub"] in subs], ref, so_vigentes=True)
            if fora:
                print(f"  Sem documento no índice: {', '.join(fora)} (5.11 a 5.15 ficam no MPO).\n")
        return

    if a.busca:
        q = norm(a.busca)
        rows = [r for r in rows if q in norm(r["titulo"])]
    if a.submodulos:
        rows = [r for r in rows if any(matches(r["sub"], s) for s in a.submodulos)]

    if not rows:
        print("Nenhum submódulo encontrado no índice. Os submódulos 5.11 a 5.15 ficam no MPO; "
              f"para os demais, confira a página Vigentes do ONS: {PAGINA_VIGENTES}")
        sys.exit(1)
    imprimir_documentos(rows, ref, a.vigentes)


if __name__ == "__main__":
    main()
