#!/usr/bin/env python3
"""Calcula a Parcela Variável (PVI ou PVRO) de uma função de transmissão e gera a memória de cálculo.

O script não traz fatores, faixas nem teto embutidos: eles mudam com a regulação e
precisam vir do documento vigente (RSTE, Módulo 4) ou ser informados pela pessoa,
sempre com a fonte. O script só executa a conta e mostra cada passo.

Estrutura de cálculo (confira se é a do documento vigente antes de usar):

    valor por minuto = PB ÷ (minutos por dia × D)
    PV do evento     = valor por minuto × fator de redução × Σ (K da faixa × minutos na faixa)
    PV do mês        = Σ PV dos eventos não excluídos, limitada ao teto, se houver

  PB  = pagamento base mensal da função de transmissão
  D   = número de dias do mês de apuração
  K   = fator do tipo de evento; pode variar por faixa de duração
        (ex.: um valor até N minutos e outro acima disso)
  fator de redução = parcela da capacidade afetada (1 = indisponibilidade total;
        use < 1 para restrição operativa, se o documento previr assim)

Uso:
  python3 scripts/calcular_pv.py entrada.json            # memória de cálculo em Markdown
  python3 scripts/calcular_pv.py entrada.json --json     # resultado em JSON
  python3 scripts/calcular_pv.py --modelo > entrada.json # modelo de entrada para preencher
  python3 scripts/calcular_pv.py --pb 100000 --mes 2026-11 \\
      --fator "outros=K1@300,K2" --evento "outros,360" --fonte "RSTE Mód. 4, rev02, item ..."

Formato rápido (sem JSON):
  --fator TIPO=K               um fator para toda a duração
  --fator TIPO=K1@MIN,K2       K1 nos primeiros MIN minutos, K2 no restante (pode encadear mais faixas)
  --acumulo TIPO=mes           as faixas se acumulam no mês, e não por evento (padrão: evento)
  --evento TIPO,MINUTOS[,reducao=F]
  --evento TIPO,INICIO,FIM[,reducao=F]   com INICIO/FIM no formato AAAA-MM-DDTHH:MM
  --teto FRACAO                teto da PV do mês como fração do PB (ex.: 0.5)
"""
import argparse
import calendar
import datetime as dt
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")
MARCADOR = re.compile(r"__|<[^>]*>")  # trechos de modelo ainda não preenchidos

MODELO = {
    "_instrucoes": [
        "Preencha os parâmetros com o que está no documento vigente (RSTE, Módulo 4) e indique a fonte de cada um.",
        "Não use valores de memória. Se a pessoa informou um parâmetro, escreva isso na fonte.",
        "Remova as chaves que começam com '_' se quiser; o script as ignora.",
    ],
    "funcao_transmissao": "LT 500 kV A – B C1",
    "mes_apuracao": "2026-11",
    "pagamento_base": None,
    "fonte_pagamento_base": "informado pela pessoa (ex.: AVC do ONS)",
    "parametros": {
        "fonte": "RSTE, Módulo 4, rev. __, item __",
        "minutos_por_dia": 1440,
        "fatores": {
            "programado": {"faixas": [{"k": None}], "fonte": "item __"},
            "outros": {"faixas": [{"ate_min": None, "k": None}, {"k": None}], "acumulo": "evento", "fonte": "item __"},
        },
        "teto": {"fracao_pb": None, "fonte": "item __ (apague o bloco 'teto' se o documento não fixar teto)"},
    },
    "eventos": [
        {"id": "E1", "tipo": "outros", "inicio": "2026-11-10T08:00", "fim": "2026-11-10T14:00",
         "descricao": "desligamento forçado"},
        {"id": "E2", "tipo": "programado", "duracao_min": 120, "descricao": "intervenção programada"},
        {"id": "E3", "tipo": "programado", "duracao_min": 60, "excluido": True,
         "motivo_exclusao": "ex.: hipótese de exclusão prevista no item __"},
    ],
}


class ErroEntrada(Exception):
    pass


def dec(valor, campo: str) -> Decimal:
    if valor is None or isinstance(valor, bool):
        raise ErroEntrada(f"{campo}: valor ausente")
    try:
        d = Decimal(str(valor))
    except InvalidOperation:
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    if not d.is_finite():
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    return d


def brl(v: Decimal) -> str:
    v = v.quantize(CENTAVO, rounding=ROUND_HALF_UP)
    inteiro, frac = f"{abs(v):,.2f}".split(".")
    return f"{'-' if v < 0 else ''}R$ {inteiro.replace(',', '.')},{frac}"


def num(v: Decimal, casas: int = 2) -> str:
    """Número no padrão brasileiro, sem zeros finais desnecessários."""
    q = Decimal(1).scaleb(-casas)
    s = f"{v.quantize(q, rounding=ROUND_HALF_UP):,.{casas}f}"
    inteiro, _, frac = s.partition(".")
    frac = frac.rstrip("0")
    inteiro = inteiro.replace(",", ".")
    return f"{inteiro},{frac}" if frac else inteiro


def ler_datahora(s: str, campo: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(s)
    except (TypeError, ValueError):
        raise ErroEntrada(f"{campo}: data e hora inválidas ({s!r}); use AAAA-MM-DDTHH:MM")


def validar(entrada: dict) -> dict:
    """Confere a entrada e devolve uma versão normalizada."""
    if not isinstance(entrada, dict):
        raise ErroEntrada("a entrada deve ser um objeto JSON")
    try:
        ano, mes = (int(x) for x in str(entrada.get("mes_apuracao", "")).split("-"))
        dias_mes = calendar.monthrange(ano, mes)[1]
    except (ValueError, calendar.IllegalMonthError):
        raise ErroEntrada("mes_apuracao: use o formato AAAA-MM (ex.: 2026-11)")
    pb = dec(entrada.get("pagamento_base"), "pagamento_base")
    if pb <= 0:
        raise ErroEntrada("pagamento_base deve ser positivo")

    par = entrada.get("parametros")
    if not isinstance(par, dict) or not str(par.get("fonte", "")).strip() or MARCADOR.search(str(par.get("fonte"))):
        raise ErroEntrada("parametros.fonte: informe de onde vieram os parâmetros (documento, revisão e item). "
                          "Leia o Módulo 4 da RSTE vigente antes de calcular; não use valores de memória.")
    minutos_dia = dec(par.get("minutos_por_dia", 1440), "parametros.minutos_por_dia")
    fatores_in = par.get("fatores")
    if not isinstance(fatores_in, dict) or not fatores_in:
        raise ErroEntrada("parametros.fatores: informe ao menos um tipo de evento com seus fatores K")
    fatores = {}
    for tipo, f in fatores_in.items():
        if not isinstance(f, dict) or not isinstance(f.get("faixas"), list) or not f["faixas"]:
            raise ErroEntrada(f"parametros.fatores.{tipo}.faixas: informe a lista de faixas")
        faixas = []
        limite_anterior = Decimal(0)
        for i, fx in enumerate(f["faixas"]):
            ultimo = i == len(f["faixas"]) - 1
            k = dec(fx.get("k"), f"parametros.fatores.{tipo}.faixas[{i}].k")
            if k < 0:
                raise ErroEntrada(f"parametros.fatores.{tipo}.faixas[{i}].k não pode ser negativo")
            ate = fx.get("ate_min")
            if ultimo:
                if ate is not None:
                    raise ErroEntrada(f"parametros.fatores.{tipo}: a última faixa não deve ter 'ate_min' "
                                      "(ela vale para todo o tempo restante)")
                faixas.append((None, k))
            else:
                ate = dec(ate, f"parametros.fatores.{tipo}.faixas[{i}].ate_min")
                if ate <= limite_anterior:
                    raise ErroEntrada(f"parametros.fatores.{tipo}: os limites 'ate_min' devem ser crescentes")
                faixas.append((ate, k))
                limite_anterior = ate
        acumulo = f.get("acumulo", "evento")
        if acumulo not in ("evento", "mes"):
            raise ErroEntrada(f"parametros.fatores.{tipo}.acumulo: use 'evento' ou 'mes'")
        if f.get("fonte") and MARCADOR.search(str(f["fonte"])):
            raise ErroEntrada(f"parametros.fatores.{tipo}.fonte: preencha o item do documento (ou apague a chave)")
        fatores[tipo] = {"faixas": faixas, "acumulo": acumulo, "fonte": f.get("fonte") or par["fonte"]}

    teto = None
    if par.get("teto") not in (None, {}):
        t = par["teto"]
        fr = dec(t.get("fracao_pb"), "parametros.teto.fracao_pb")
        if not 0 < fr:
            raise ErroEntrada("parametros.teto.fracao_pb deve ser positivo")
        if t.get("fonte") and MARCADOR.search(str(t["fonte"])):
            raise ErroEntrada("parametros.teto.fonte: preencha o item do documento (ou apague a chave)")
        teto = {"fracao_pb": fr, "fonte": t.get("fonte") or par["fonte"]}

    inicio_mes = dt.datetime(ano, mes, 1)
    fim_mes = inicio_mes + dt.timedelta(days=dias_mes)
    eventos = []
    avisos = []
    for i, ev in enumerate(entrada.get("eventos") or []):
        rotulo = ev.get("id") or f"E{i + 1}"
        tipo = ev.get("tipo")
        if tipo not in fatores:
            raise ErroEntrada(f"evento {rotulo}: tipo {tipo!r} sem fatores em parametros.fatores "
                              f"(tipos informados: {', '.join(fatores)})")
        red = dec(ev.get("fator_reducao", 1), f"evento {rotulo}: fator_reducao")
        if not 0 < red <= 1:
            raise ErroEntrada(f"evento {rotulo}: fator_reducao deve estar entre 0 (exclusive) e 1")
        inicio = fim = None
        if "duracao_min" in ev:
            minutos = dec(ev["duracao_min"], f"evento {rotulo}: duracao_min")
        elif "inicio" in ev and "fim" in ev:
            inicio = ler_datahora(ev["inicio"], f"evento {rotulo}: inicio")
            fim = ler_datahora(ev["fim"], f"evento {rotulo}: fim")
            if fim <= inicio:
                raise ErroEntrada(f"evento {rotulo}: o fim deve ser posterior ao início")
            ini_c, fim_c = max(inicio, inicio_mes), min(fim, fim_mes)
            if fim_c <= ini_c:
                raise ErroEntrada(f"evento {rotulo}: fora do mês de apuração")
            if (ini_c, fim_c) != (inicio, fim):
                avisos.append(f"Evento {rotulo} atravessa a virada do mês: só a parte dentro de "
                              f"{mes:02d}/{ano} entrou na conta ({ini_c:%d/%m %H:%M} a {fim_c:%d/%m %H:%M}).")
            minutos = Decimal((fim_c - ini_c).total_seconds()) / 60
        else:
            raise ErroEntrada(f"evento {rotulo}: informe 'duracao_min' ou 'inicio' e 'fim'")
        if minutos <= 0:
            raise ErroEntrada(f"evento {rotulo}: duração deve ser positiva")
        eventos.append({"id": rotulo, "tipo": tipo, "minutos": minutos, "reducao": red,
                        "inicio": inicio, "fim": fim, "ordem": i,
                        "excluido": bool(ev.get("excluido")), "motivo": ev.get("motivo_exclusao", ""),
                        "descricao": ev.get("descricao", "")})
    if not eventos:
        raise ErroEntrada("informe ao menos um evento em 'eventos'")
    return {"ft": entrada.get("funcao_transmissao", ""), "ano": ano, "mes": mes, "dias": dias_mes,
            "pb": pb, "fonte_pb": entrada.get("fonte_pagamento_base", "não informada"),
            "fonte": par["fonte"], "minutos_dia": minutos_dia, "fatores": fatores, "teto": teto,
            "eventos": eventos, "avisos": avisos}


def repartir(minutos: Decimal, faixas, ja_usados: Decimal = Decimal(0)):
    """Distribui os minutos de um evento pelas faixas, a partir de 'ja_usados' minutos já consumidos."""
    partes = []
    restante = minutos
    posicao = ja_usados
    inicio_faixa = Decimal(0)
    for ate, k in faixas:
        if restante <= 0:
            break
        if ate is None:
            partes.append((k, restante))
            restante = Decimal(0)
            break
        livre = ate - max(posicao, inicio_faixa)
        if livre > 0:
            usado = min(livre, restante)
            partes.append((k, usado))
            restante -= usado
            posicao += usado
        inicio_faixa = ate
    return partes


def calcular(e: dict) -> dict:
    valor_minuto = e["pb"] / (e["minutos_dia"] * e["dias"])
    usados_mes = {t: Decimal(0) for t in e["fatores"]}
    chave = lambda ev: (ev["inicio"] or dt.datetime.max, ev["ordem"])  # noqa: E731
    resultados = {}
    for ev in sorted(e["eventos"], key=chave):
        if ev["excluido"]:
            continue
        f = e["fatores"][ev["tipo"]]
        base = usados_mes[ev["tipo"]] if f["acumulo"] == "mes" else Decimal(0)
        partes = repartir(ev["minutos"], f["faixas"], base)
        if f["acumulo"] == "mes":
            usados_mes[ev["tipo"]] += ev["minutos"]
        ponderados = sum((k * m for k, m in partes), Decimal(0))
        pv = valor_minuto * ev["reducao"] * ponderados
        resultados[ev["id"]] = {"partes": partes, "ponderados": ponderados, "pv": pv}
    soma = sum((r["pv"] for r in resultados.values()), Decimal(0))
    limite = e["teto"]["fracao_pb"] * e["pb"] if e["teto"] else None
    final = min(soma, limite) if limite is not None else soma
    return {"valor_minuto": valor_minuto, "eventos": resultados, "soma": soma, "limite": limite,
            "final": final.quantize(CENTAVO, rounding=ROUND_HALF_UP)}


def descrever_faixas(faixas) -> str:
    partes, anterior = [], None
    for ate, k in faixas:
        if ate is None:
            partes.append(f"K = {num(k, 4)}" + (f" acima de {num(anterior)} min" if anterior is not None else ""))
        else:
            de = f"de {num(anterior)} " if anterior is not None else ""
            partes.append(f"K = {num(k, 4)} {de}até {num(ate)} min")
            anterior = ate
    return "; ".join(partes)


def periodo(ev) -> str:
    if ev["inicio"]:
        return f"{ev['inicio']:%d/%m %H:%M} – {ev['fim']:%d/%m %H:%M}"
    return "—"


def memoria(e: dict, r: dict) -> str:
    L = ["# Memória de cálculo — Parcela Variável", ""]
    if e["ft"]:
        L.append(f"Função de transmissão: {e['ft']}  ")
    L += [f"Mês de apuração: {e['mes']:02d}/{e['ano']} (D = {e['dias']} dias)", "",
          "## Premissas", "", "| Item | Valor | Fonte |", "|---|---|---|",
          f"| Pagamento base (PB) | {brl(e['pb'])} | {e['fonte_pb']} |",
          f"| Minutos por dia | {num(e['minutos_dia'])} | {e['fonte']} |"]
    for tipo, f in e["fatores"].items():
        ac = " (faixas acumuladas no mês)" if f["acumulo"] == "mes" and len(f["faixas"]) > 1 else ""
        L.append(f"| Fatores — {tipo} | {descrever_faixas(f['faixas'])}{ac} | {f['fonte']} |")
    if e["teto"]:
        L.append(f"| Teto da PV do mês | {num(e['teto']['fracao_pb'] * 100, 4)}% do PB | {e['teto']['fonte']} |")
    L += ["", "## Fórmula aplicada", "",
          "```",
          "valor por minuto = PB ÷ (minutos por dia × D)",
          "PV do evento     = valor por minuto × fator de redução × Σ (K × minutos na faixa)",
          "PV do mês        = Σ PV dos eventos" + (" (limitada ao teto)" if e["teto"] else ""),
          "```", "",
          f"Valor por minuto = {brl(e['pb'])} ÷ ({num(e['minutos_dia'])} × {e['dias']}) = "
          f"R$ {num(r['valor_minuto'], 6)}", "",
          "## Eventos", "",
          "| Evento | Tipo | Período | Minutos | K × minutos | Redução | Minutos ponderados | PV |",
          "|---|---|---|---|---|---|---|---|"]
    for ev in e["eventos"]:
        if ev["excluido"]:
            continue
        res = r["eventos"][ev["id"]]
        kxm = " + ".join(f"{num(k, 4)} × {num(m)}" for k, m in res["partes"])
        L.append(f"| {ev['id']} | {ev['tipo']} | {periodo(ev)} | {num(ev['minutos'])} | {kxm} | "
                 f"{num(ev['reducao'] * 100, 4)}% | {num(res['ponderados'])} | {brl(res['pv'])} |")
    excluidos = [ev for ev in e["eventos"] if ev["excluido"]]
    if excluidos:
        L += ["", "Eventos excluídos da conta:", ""]
        L += [f"- {ev['id']} ({ev['tipo']}, {num(ev['minutos'])} min): {ev['motivo'] or 'motivo não informado'}"
              for ev in excluidos]
    L += ["", "## Resultado", "", f"- Soma dos eventos: {brl(r['soma'])}"]
    if r["limite"] is not None:
        aplicado = "aplicado" if r["soma"] > r["limite"] else "não atingido"
        L.append(f"- Teto: {brl(r['limite'])} ({aplicado})")
    L += [f"- **PV do mês: {brl(r['final'])}**", ""]
    if e["avisos"]:
        L += ["## Avisos", ""] + [f"- {a}" for a in e["avisos"]] + [""]
    L.append("> Conta feita com os parâmetros acima. Confira fórmula, fatores, exclusões e teto no documento "
             "vigente; a classificação de cada evento (programado, outros, excluído) é interpretação a validar.")
    return "\n".join(L)


def como_json(e: dict, r: dict) -> str:
    def s(d):
        return str(d)
    saida = {
        "funcao_transmissao": e["ft"], "mes_apuracao": f"{e['ano']}-{e['mes']:02d}", "dias_mes": e["dias"],
        "pagamento_base": s(e["pb"]), "valor_por_minuto": s(r["valor_minuto"]),
        "eventos": [{"id": ev["id"], "tipo": ev["tipo"], "minutos": s(ev["minutos"]),
                     "excluido": ev["excluido"],
                     **({} if ev["excluido"] else {
                         "minutos_ponderados": s(r["eventos"][ev["id"]]["ponderados"]),
                         "pv": s(r["eventos"][ev["id"]]["pv"].quantize(CENTAVO, rounding=ROUND_HALF_UP))})}
                    for ev in e["eventos"]],
        "soma": s(r["soma"].quantize(CENTAVO, rounding=ROUND_HALF_UP)),
        "teto": s(r["limite"].quantize(CENTAVO, rounding=ROUND_HALF_UP)) if r["limite"] is not None else None,
        "pv_mes": s(r["final"]), "avisos": e["avisos"],
    }
    return json.dumps(saida, ensure_ascii=False, indent=2)


def ler_fator(texto: str):
    try:
        tipo, resto = texto.split("=", 1)
        faixas = []
        for parte in resto.split(","):
            if "@" in parte:
                k, ate = parte.split("@")
                faixas.append({"k": k.strip(), "ate_min": ate.strip()})
            else:
                faixas.append({"k": parte.strip()})
        return tipo.strip(), faixas
    except ValueError:
        raise ErroEntrada(f"--fator {texto!r}: use TIPO=K ou TIPO=K1@MIN,K2")


def ler_evento(texto: str, i: int) -> dict:
    partes = [p.strip() for p in texto.split(",")]
    ev = {"id": f"E{i + 1}"}
    extras = [p for p in partes[1:] if "=" in p]
    valores = [p for p in partes[1:] if "=" not in p]
    ev["tipo"] = partes[0]
    if len(valores) == 1:
        ev["duracao_min"] = valores[0]
    elif len(valores) == 2:
        ev["inicio"], ev["fim"] = valores
    else:
        raise ErroEntrada(f"--evento {texto!r}: use TIPO,MINUTOS ou TIPO,INICIO,FIM")
    for x in extras:
        chave, valor = x.split("=", 1)
        if chave == "reducao":
            ev["fator_reducao"] = valor
        elif chave == "id":
            ev["id"] = valor
        else:
            raise ErroEntrada(f"--evento {texto!r}: opção desconhecida {chave!r}")
    return ev


def entrada_da_linha(a) -> dict:
    fatores = {}
    for f in a.fator or []:
        tipo, faixas = ler_fator(f)
        fatores[tipo] = {"faixas": faixas}
    for ac in a.acumulo or []:
        tipo, _, modo = ac.partition("=")
        if tipo not in fatores:
            raise ErroEntrada(f"--acumulo {ac!r}: tipo sem --fator")
        fatores[tipo]["acumulo"] = modo
    par = {"fonte": a.fonte or "", "fatores": fatores}
    if a.teto:
        par["teto"] = {"fracao_pb": a.teto}
    return {"funcao_transmissao": a.ft or "", "mes_apuracao": a.mes, "pagamento_base": a.pb,
            "fonte_pagamento_base": a.fonte_pb or "informado na linha de comando",
            "parametros": par, "eventos": [ler_evento(t, i) for i, t in enumerate(a.evento or [])]}


def main():
    ap = argparse.ArgumentParser(description="Calcula a Parcela Variável (PVI/PVRO) com memória de cálculo.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("Formato rápido (sem JSON):")[1])
    ap.add_argument("entrada", nargs="?", help="arquivo JSON de entrada ('-' para ler da entrada padrão)")
    ap.add_argument("--json", action="store_true", help="resultado em JSON em vez de Markdown")
    ap.add_argument("--modelo", action="store_true", help="imprime um modelo de entrada JSON")
    g = ap.add_argument_group("formato rápido")
    g.add_argument("--pb", help="pagamento base mensal (R$)")
    g.add_argument("--mes", help="mês de apuração AAAA-MM")
    g.add_argument("--fator", action="append", help="TIPO=K ou TIPO=K1@MIN,K2")
    g.add_argument("--acumulo", action="append", help="TIPO=mes para acumular as faixas no mês")
    g.add_argument("--evento", action="append", help="TIPO,MINUTOS ou TIPO,INICIO,FIM [,reducao=F]")
    g.add_argument("--teto", help="teto como fração do PB")
    g.add_argument("--fonte", help="documento, revisão e item de onde vieram os parâmetros")
    g.add_argument("--fonte-pb", help="de onde veio o pagamento base")
    g.add_argument("--ft", help="nome da função de transmissão")
    a = ap.parse_args()

    if a.modelo:
        print(json.dumps(MODELO, ensure_ascii=False, indent=2))
        return
    try:
        if a.entrada:
            texto = sys.stdin.read() if a.entrada == "-" else open(a.entrada, encoding="utf-8").read()
            try:
                entrada = json.loads(texto)
            except json.JSONDecodeError as ex:
                raise ErroEntrada(f"JSON inválido: {ex}")
        elif a.pb or a.evento:
            entrada = entrada_da_linha(a)
        else:
            ap.error("informe um arquivo JSON, use o formato rápido (--pb, --mes, --fator, --evento, --fonte) "
                     "ou --modelo")
        e = validar(entrada)
    except (ErroEntrada, OSError) as ex:
        print(f"Erro: {ex}", file=sys.stderr)
        sys.exit(2)
    r = calcular(e)
    print(como_json(e, r) if a.json else memoria(e, r))


if __name__ == "__main__":
    main()
