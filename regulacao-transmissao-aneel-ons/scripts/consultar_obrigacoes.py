#!/usr/bin/env python3
"""Consulta o índice de obrigações e prazos da transmissora e calcula as datas.

O índice (references/obrigacoes.tsv) reúne prazos da RSTE, dos quadros de prazos dos
Procedimentos de Rede (documentos RS) e do PROPDI, cada um com documento, revisão e
item ou quadro. Ele serve para localizar e calcular; antes de responder, transcreva o
item no documento vigente. O índice não é exaustivo: contrato de concessão, atos de
outorga e resoluções fora dos acervos podem criar outras obrigações.

Uso:
  python3 scripts/consultar_obrigacoes.py RAF                      # procura por palavras
  python3 scripts/consultar_obrigacoes.py --temas                  # temas e quantidade de itens
  python3 scripts/consultar_obrigacoes.py --tema "manutenção"      # todos os itens de um tema
  python3 scripts/consultar_obrigacoes.py --doc "SM 6.4"           # todos os itens de um documento
  python3 scripts/consultar_obrigacoes.py --id PE-12 --marco 2027-01-04   # data-limite a partir do marco
  python3 scripts/consultar_obrigacoes.py --mes 2027-03            # datas fixas e mensais do mês
  python3 scripts/consultar_obrigacoes.py --ano 2027               # calendário anual
  python3 scripts/consultar_obrigacoes.py --proximos 45            # datas fixas dos próximos dias
Opções: --todos inclui prazos do ONS e dos usuários; --feriado AAAA-MM-DD e
--pontos-facultativos mudam os dias úteis; --hoje AAAA-MM-DD simula outra data.

Regras de prazo na coluna "regra" do índice:
  +Nu / +Nc / +Nm   N dias úteis / dias / meses depois do marco (+Nc! = prorroga para o dia útil seguinte)
  -Nu / -Nc / -Nm / -Nh   antes do marco (dias úteis, dias, meses, horas)
  mensal:DD, mensal:Nu, mensal:-Nu   dia do mês, Nº dia útil, N dias úteis antes do último dia
  anual:MM-DD[,MM-DD] ou anual:MM:Nu   datas fixas do ano
  janela:MM-DD..MM-DD   período do ano;  ultimo-util:MM,MM   último dia útil dos meses
  vazia   sem data calculável (prazo do contrato, "imediatamente", mensal sem dia fixado)
"""
import argparse
import calendar
import csv
import datetime as dt
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calcular_prazo as prazo  # noqa: E402
import resolver_vigente as rv  # noqa: E402

REFS = pathlib.Path(__file__).resolve().parent.parent / "references"
TSV = REFS / "obrigacoes.tsv"
UNIDADES = {"u": "dias úteis", "c": "dias", "m": "meses", "h": "horas"}


def carregar(path: pathlib.Path = TSV):
    """(linhas, data da conferência)."""
    with open(path, encoding="utf-8") as f:
        cab = f.readline()
        linhas = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    m = re.match(r"# conferido_em: (\d{4}-\d{2}-\d{2})", cab)
    if not m:
        raise SystemExit(f"{path.name}: a primeira linha deve ser '# conferido_em: AAAA-MM-DD'")
    return linhas, dt.date.fromisoformat(m.group(1))


# ---------------------------------------------------------------- datas

def somar_meses(d: dt.date, n: int) -> dt.date:
    total = d.year * 12 + d.month - 1 + n
    ano, mes = divmod(total, 12)
    mes += 1
    return dt.date(ano, mes, min(d.day, calendar.monthrange(ano, mes)[1]))


def uteis_antes(d: dt.date, n: int, cal) -> dt.date:
    """Dia útil que fica n dias úteis antes de d (d não conta)."""
    while n:
        d -= dt.timedelta(days=1)
        if not cal.nao_util(d):
            n -= 1
    return d


def anterior_util(d: dt.date, cal) -> dt.date:
    while cal.nao_util(d):
        d -= dt.timedelta(days=1)
    return d


def fim_do_mes(ano: int, mes: int) -> dt.date:
    return dt.date(ano, mes, calendar.monthrange(ano, mes)[1])


def nesimo_util(ano: int, mes: int, n: int, cal) -> dt.date:
    if n < 0:
        return uteis_antes(fim_do_mes(ano, mes), -n, cal)
    return prazo.vencimento_uteis(dt.date(ano, mes, 1), n, True, cal)


def dia_do_ano(ano: int, md: str) -> dt.date:
    mes, dia = (int(x) for x in md.split("-"))
    return dt.date(ano, mes, dia)


def datas_no_ano(regra: str, ano: int, cal):
    """[(início, fim)] das regras de calendário no ano; lista vazia para regras com marco."""
    tipo, _, arg = regra.partition(":")
    if tipo == "anual":
        m = re.fullmatch(r"(\d{2}):(\d+)u", arg)
        if m:
            d = nesimo_util(ano, int(m.group(1)), int(m.group(2)), cal)
            return [(d, d)]
        return [(d, d) for d in (dia_do_ano(ano, x) for x in arg.split(","))]
    if tipo == "janela":
        a, b = arg.split("..")
        return [(dia_do_ano(ano, a), dia_do_ano(ano, b))]
    if tipo == "ultimo-util":
        return [(d, d) for d in (anterior_util(fim_do_mes(ano, int(m)), cal) for m in arg.split(","))]
    if tipo == "mensal":
        r = []
        for mes in range(1, 13):
            d = (nesimo_util(ano, mes, int(arg[:-1]), cal) if arg.endswith("u") else dt.date(ano, mes, int(arg)))
            r.append((d, d))
        return r
    return []


RELATIVA = re.compile(r"([+-])(\d+)([ucmh])(!?)")


def regra_relativa(regra: str):
    m = RELATIVA.fullmatch(regra)
    return (m.group(1), int(m.group(2)), m.group(3), bool(m.group(4))) if m else None


def vencimento(o: dict, marco: dt.datetime, cal, com_hora: bool = False):
    """Linhas de texto com a data-limite a partir do marco."""
    sinal, n, un, prorroga = regra_relativa(o["regra"])
    dia = marco.date()
    if un == "h":
        if not com_hora:
            return [f"Data-limite: {n} horas antes do horário de início. Informe o marco com hora "
                    "(AAAA-MM-DDTHH:MM) para calcular."]
        lim = marco - dt.timedelta(hours=n)
        return [f"Data-limite: {prazo.fmt(lim.date())}, às {lim:%H:%M}."]
    antes = sinal == "-"
    if un == "u":
        d = uteis_antes(dia, n, cal) if antes else prazo.vencimento_uteis(dia, n, False, cal)
        return [f"Data-limite: {prazo.fmt(d)}."]
    if un == "m":
        d = somar_meses(dia, -n if antes else n)
        linhas = [f"Data-limite: {prazo.fmt(d)}."]
        if o["tolerancia"]:
            t = int(o["tolerancia"].rstrip("m"))
            linhas.append(f"Com a tolerância de {t} {'mês' if t == 1 else 'meses'}: "
                          f"{prazo.fmt(somar_meses(dia, n + t))}.")
    else:
        d = dia + dt.timedelta(days=-n if antes else n)
        linhas = [f"Data-limite: {prazo.fmt(d)}" + (", em dias corridos." if n else ".")]
    motivo = cal.nao_util(d)
    if motivo and prorroga:
        linhas = [f"Data-limite: {prazo.fmt(cal.proximo_util(d))}. O prazo terminaria em {prazo.fmt(d)}, "
                  "sem expediente, e o documento manda prorrogar para o 1º dia útil seguinte."]
    elif motivo and antes:
        linhas.append(f"Cai em dia não útil ({motivo}): para cumprir a antecedência, use {prazo.fmt(anterior_util(d, cal))}.")
    elif motivo:
        linhas.append(f"Cai em dia não útil ({motivo}). O índice não registra regra de prorrogação: "
                      f"por segurança, use {prazo.fmt(anterior_util(d, cal))}.")
    if un == "c" and n and not prorroga:
        alt = uteis_antes(dia, n, cal) if antes else prazo.vencimento_uteis(dia, n, False, cal)
        linhas.append(f"O documento diz só \"dias\". Se a contagem fosse em dias úteis: {prazo.fmt(alt)}.")
    return linhas


# ---------------------------------------------------------------- vigência e citação

def revisoes_rste():
    """{módulo: (rev, vigência)} da tabela de aneel-rste.md."""
    texto = (REFS / "aneel-rste.md").read_text(encoding="utf-8")
    return {m[0]: (m[1], m[2]) for m in
            re.findall(r"^\| (\d) \| [^|]+ \| (rev\d+) \| [^|]+ \| (\d{2}/\d{2}/\d{4}) \|", texto, re.M)}


class Vigencia:
    """Compara a revisão registrada em cada obrigação com os índices da skill."""

    def __init__(self, hoje: dt.date):
        self.hoje = hoje
        self.pr, _ = rv.load()
        self.rste = revisoes_rste()
        self.propdi = json.loads((REFS / rv.PARAMETROS_PROPDI).read_text(encoding="utf-8"))

    def atual(self, o: dict):
        """(revisão vigente no índice, data de vigência, link ou '')."""
        doc = o["documento"]
        if doc.startswith("SM "):
            rev = rv.revisao_vigente(self.pr, doc[3:], o["tipo"], self.hoje)
            linha = next((x for x in self.pr if x["sub"] == doc[3:] and x["tipo"] == o["tipo"] and x["rev"] == rev), None)
            return (rev, f"{rv.parse_date(linha['vigencia']):%d/%m/%Y}", linha["url"]) if linha else (None, "", "")
        if doc.startswith("RSTE Mód. "):
            return (*self.rste.get(doc[-1], (None, "")), "")
        return (self.propdi["revisao"], f"{dt.date.fromisoformat(self.propdi['vigente_desde']):%d/%m/%Y}", "")

    def citacao(self, o: dict) -> str:
        rev, desde, _ = self.atual(o)
        vig = f", vigente desde {desde}" if rev == o["rev"] and desde else ""
        r = o["rev"].removeprefix("rev")
        if o["documento"].startswith("SM "):
            return f"ONS — Submódulo {o['documento'][3:]}, {o['tipo']}, rev. {r}{vig}, {o['local']}"
        return f"ANEEL — {o['documento']}, rev. {r}{vig}, {o['local']}"

    def aviso(self, o: dict) -> str:
        rev, _, _ = self.atual(o)
        if rev == o["rev"]:
            return ""
        return (f"ATENÇÃO: o prazo foi lido na rev. {o['rev'].removeprefix('rev')}, mas o índice indica a rev. "
                f"{(rev or 'não encontrada').removeprefix('rev')} como vigente. Confira o documento antes de usar.")


def aviso_idade(conferido: dt.date, hoje: dt.date) -> str:
    dias = (hoje - conferido).days
    base = f"Índice de obrigações conferido em {conferido:%d/%m/%Y} (há {dias} {'dia' if dias == 1 else 'dias'})."
    if dias > rv.VALIDADE_DIAS:
        return f"ATENÇÃO: {base} Passou de {rv.VALIDADE_DIAS} dias: confira as revisões na página oficial antes de citar."
    return base


# ---------------------------------------------------------------- busca e saída

def procurar(linhas, texto: str):
    """Itens com todas as palavras; se nenhum, os que têm mais palavras em comum."""
    palavras = rv.norm(texto).split()

    def acertos(o):
        alvo = rv.norm(" ".join(o.values()))
        return sum(bool(re.search(r"(?<![a-z0-9])" + re.escape(p), alvo)) for p in palavras)

    pontos = [(acertos(o), o) for o in linhas]
    melhor = max((n for n, _ in pontos), default=0)
    if melhor == len(palavras):
        return [o for n, o in pontos if n == melhor], True
    minimo = max(1, melhor)
    return [o for n, o in pontos if n >= minimo and melhor], False


def imprimir(o, vig, extras=()):
    print(f"[{o['id']}] {o['obrigacao']}")
    print(f"  Prazo: {o['prazo']}")
    print(f"  Responsável no texto: {o['responsavel']}")
    if o["marco"]:
        print(f"  Marco: {o['marco']}")
    for x in extras:
        print(f"  {x}")
    print(f"  Fundamento: {vig.citacao(o)}")
    link = vig.atual(o)[2]
    if link:
        print(f"  {link}")
    if o["obs"]:
        print(f"  Obs.: {o['obs']}")
    aviso = vig.aviso(o)
    if aviso:
        print(f"  {aviso}")
    print()


def linha_calendario(ini, fim, o, vig, cal) -> str:
    quando = prazo.fmt(fim) if ini == fim else f"{ini:%d/%m/%Y} a {fim:%d/%m/%Y}"
    motivo = cal.nao_util(fim)
    extra = f" | não útil: {motivo}" if motivo else ""
    alerta = " | ATENÇÃO: revisão mudou" if vig.aviso(o) else ""
    tipo = f"-{o['tipo']}" if o["tipo"] else ""
    return f"- {quando}: {o['obrigacao']} [{o['id']}; {o['documento']}{tipo}]{extra}{alerta}"


def eventos(linhas, a: dt.date, b: dt.date, cal):
    """Datas de calendário entre a e b: vencimentos no período e janelas abertas nele."""
    r = []
    for o in linhas:
        for ano in range(a.year, b.year + 1):
            r += [(i, f, o) for i, f in datas_no_ano(o["regra"], ano, cal) if f >= a and i <= b]
    return sorted(r, key=lambda x: (x[1], x[0], x[2]["id"]))


def ler_marco(s: str):
    try:
        return dt.datetime.fromisoformat(s), "T" in s or " " in s
    except ValueError:
        raise argparse.ArgumentTypeError(f"marco inválido: {s!r}; use AAAA-MM-DD ou AAAA-MM-DDTHH:MM")


def ler_mes(s: str):
    m = re.fullmatch(r"(\d{4})-(0[1-9]|1[0-2])", s)
    if not m:
        raise argparse.ArgumentTypeError(f"mês inválido: {s!r}; use AAAA-MM")
    return int(m.group(1)), int(m.group(2))


def main():
    ap = argparse.ArgumentParser(description="Obrigações e prazos da transmissora (RSTE, Procedimentos de Rede e PROPDI).")
    ap.add_argument("texto", nargs="*", help="palavras para procurar no índice")
    ap.add_argument("--temas", action="store_true", help="lista os temas")
    ap.add_argument("--tema", help="itens de um tema (parte do nome basta)")
    ap.add_argument("--doc", help='itens de um documento, ex.: "SM 6.4", "RSTE Mód. 4"')
    ap.add_argument("--id", action="append", default=[], help="item do índice, ex.: PE-12 (pode repetir)")
    ap.add_argument("--marco", type=ler_marco, help="data do marco, para calcular a data-limite (AAAA-MM-DD ou com THH:MM)")
    periodo = ap.add_mutually_exclusive_group()
    periodo.add_argument("--mes", type=ler_mes, help="datas do mês AAAA-MM")
    periodo.add_argument("--ano", type=int, help="calendário do ano")
    periodo.add_argument("--proximos", type=int, metavar="DIAS", help="datas dos próximos dias")
    ap.add_argument("--todos", action="store_true", help="inclui prazos do ONS e dos usuários da rede")
    ap.add_argument("--hoje", type=prazo.data, default=dt.date.today(), help="data de referência (padrão: hoje)")
    ap.add_argument("--feriado", type=prazo.data, action="append", default=[], help="feriado estadual ou municipal (pode repetir)")
    ap.add_argument("--pontos-facultativos", action="store_true", help="trata Carnaval, Cinzas e Corpus Christi como não úteis")
    a = ap.parse_args()

    linhas, conferido = carregar()
    cal = prazo.Calendario(a.pontos_facultativos, a.feriado)
    vig = Vigencia(a.hoje)
    print(aviso_idade(conferido, a.hoje))

    if a.temas:
        cont = {}
        for o in linhas:
            cont[o["tema"]] = cont.get(o["tema"], 0) + 1
        for t, n in cont.items():
            print(f"- {t} ({n})")
        return 0

    sel = linhas
    if a.id:
        ids = {x.upper() for x in a.id}
        faltam = ids - {o["id"] for o in linhas}
        if faltam:
            ap.error(f"item não existe no índice: {', '.join(sorted(faltam))}")
        sel = [o for o in linhas if o["id"] in ids]
    elif not a.todos and not a.doc:
        sel = [o for o in linhas if o["quem"] == "T"]
    if a.tema:
        sel = [o for o in sel if rv.norm(a.tema) in rv.norm(o["tema"])]
    if a.doc:
        alvo = rv.norm(a.doc)
        sel = [o for o in sel if re.search(re.escape(alvo) + r"(?![\d.])", rv.norm(o["documento"]))]
    if a.texto:
        sel, exato = procurar(sel, " ".join(a.texto))
        if sel and not exato:
            print("Nenhum item tem todas as palavras; estes são os mais próximos.")
    if not sel:
        print("Nada no índice para essa busca. Isso não quer dizer que não haja prazo: o índice não é exaustivo. "
              "Tente outra palavra, --todos ou --temas, e confira o RS do submódulo.")
        return 1

    if a.mes or a.ano or a.proximos is not None:
        if a.marco:
            ap.error("--marco calcula um item; não combina com --mes, --ano nem --proximos")
        if a.mes:
            ini, fim = dt.date(*a.mes, 1), fim_do_mes(*a.mes)
        elif a.ano:
            ini, fim = dt.date(a.ano, 1, 1), dt.date(a.ano, 12, 31)
        else:
            if a.proximos < 1:
                ap.error("--proximos: informe um número positivo de dias")
            ini, fim = a.hoje, a.hoje + dt.timedelta(days=a.proximos)
        fixas = [o for o in sel if not (a.ano and o["regra"].startswith("mensal:"))]
        print(f"\nPrazos de {ini:%d/%m/%Y} a {fim:%d/%m/%Y}:")
        lista = eventos(fixas, ini, fim, cal)
        for i, f, o in lista:
            print(linha_calendario(i, f, o, vig, cal))
        if not lista:
            print("- nenhum prazo de data fixa no período")
        if a.ano:
            mensais = [o for o in sel if o["regra"].startswith("mensal:")]
            if mensais:
                print("\nTodo mês (datas com --mes AAAA-MM):")
                for o in mensais:
                    print(f"- {o['prazo']}: {o['obrigacao']} [{o['id']}; {o['documento']}{'-' + o['tipo'] if o['tipo'] else ''}]")
        print("\nSó entram prazos de data fixa ou mensais com dia definido. Os que dependem de um evento "
              "(perturbação, intervenção, solicitação) saem com --id e --marco.")
        print("Dias úteis: feriados nacionais" + (" e informados" if a.feriado else "") +
              "; estaduais e municipais só com --feriado.")
        return 0

    if a.marco:
        if any(regra_relativa(o["regra"]) is None for o in sel) and a.id:
            sem = [o["id"] for o in sel if regra_relativa(o["regra"]) is None]
            ap.error(f"{', '.join(sem)}: o prazo não depende de um marco com data (veja a coluna 'prazo' sem --marco)")
        sel = [o for o in sel if regra_relativa(o["regra"])]
        if not sel:
            ap.error("nenhum item da busca tem prazo contado a partir de um marco")
        if len(sel) > 1:
            print("A mesma data de marco foi aplicada a todos os itens abaixo; confira se o marco de cada um é esse.")
    print()
    for o in sel:
        imprimir(o, vig, vencimento(o, a.marco[0], cal, a.marco[1]) if a.marco else ())
    print(f"{len(sel)} {'item' if len(sel) == 1 else 'itens'}. Transcreva o item no documento vigente antes de usá-lo como fundamento.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
