#!/usr/bin/env python3
"""Calcula a Parcela Variável (PVI, PVRO, PVC e PVA) de uma função de transmissão e gera a memória de cálculo.

Dois modos:

1. Regras da RSTE (--rste FAMÍLIA, ou "parametros": {"rste": "FAMÍLIA"} no JSON).
   Usa references/parametros_pv_rste.json, extraído do Módulo 4, Seção 4.3, revisão 2
   (vigente desde 30/10/2025): fatores Ko e Kp do Anexo I, tipos de evento da Seção 4.3
   (programado, outros, urgência, atraso, devolução antecipada, cancelamento, manutenção
   de 20 a 30 h, restrição/PVRO e, para FT – Conversora, os tipos da PVC) e os limites
   do item 4.5. Confira se o Módulo 4 ainda está nessa revisão antes de usar.

2. Parâmetros próprios ("parametros": {"fonte": ..., "fatores": {...}}, ou --fator).
   Para concessões com fatores próprios no contrato ou no edital (item 2.1.4) ou para
   fórmulas de outra revisão. Cada parâmetro precisa de fonte.

Estrutura de cálculo:

    valor por minuto = PB ÷ (minutos por dia × D)
    PV do evento     = valor por minuto × Σ minutos na faixa × (adicional + K da faixa × fator de redução)
    PV do mês        = Σ PV dos eventos não excluídos, limitada pelos limites aplicáveis

  PB = pagamento base mensal da FT; D = dias do mês; K = fator do tipo de evento, que pode
  mudar por faixa de duração; fator de redução = parcela da capacidade afetada (1 = total;
  ROL/ROC na PVRO; P/Pnom na PVC); adicional = 0,025 na PVC (Eq. 5) e 0 nas demais.

Uso:
  python3 scripts/calcular_pv.py --regras LT-500kV        # fatores, tipos de evento, limites e isenções
  python3 scripts/calcular_pv.py --modelo > entrada.json  # modelo de entrada para preencher
  python3 scripts/calcular_pv.py entrada.json [--json]
  python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 \\
      --evento "outros,2026-11-10T08:00,2026-11-10T14:30" --evento "programado,480"
  python3 scripts/calcular_pv.py --pva 75 --pb 850000 --mes 2026-11   # atraso na entrada em operação

Formato rápido (sem JSON):
  --rste FAMÍLIA               regras da RSTE (ver --regras para as famílias)
  --ko K --kp K --fonte-fatores "…"   substitui Ko/Kp do Anexo I (concessão com fatores próprios)
  --fator TIPO=K               (modo próprio) um fator para toda a duração
  --fator TIPO=K1@MIN,K2       (modo próprio) K1 nos primeiros MIN minutos, K2 no restante
  --acumulo TIPO=mes           (modo próprio) as faixas se acumulam no mês, e não por evento
  --evento TIPO,MINUTOS[,reducao=F][,grupo=G][,id=X]
  --evento TIPO,INICIO,FIM[,reducao=F][,grupo=G][,id=X]   INICIO/FIM no formato AAAA-MM-DDTHH:MM
                               grupo: trechos da mesma indisponibilidade continuam a contagem das faixas
  --teto FRAÇÃO                (modo próprio) teto da PV do mês como fração do PB
  --soma-pb-12m, --descontos-12m, --multiconcessao, --rap-12m, --descontos-concessao-12m
                               dados para os limites b), c) e d) do item 4.5 (modo RSTE)
"""
import argparse
import calendar
import datetime as dt
import json
import pathlib
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")
MARCADOR = re.compile(r"__|<[^>]*>")  # trechos de modelo ainda não preenchidos
PARAMETROS_RSTE = pathlib.Path(__file__).resolve().parent.parent / "references" / "parametros_pv_rste.json"

MODELO = {
    "_instrucoes": [
        "Modo RSTE: informe a família da FT em parametros.rste (veja --regras) e use os tipos de evento listados lá.",
        "Modo próprio (fatores do contrato ou de outra revisão): troque 'rste' por 'fonte' e 'fatores'; veja references/calculos.md.",
        "Os blocos 'limites_12_meses' e 'fonte_pagamento_base' são opcionais. Chaves que começam com '_' são ignoradas.",
    ],
    "funcao_transmissao": "LT 500 kV A – B C1",
    "mes_apuracao": "2026-11",
    "pagamento_base": None,
    "fonte_pagamento_base": "informado pela pessoa (ex.: AVC do ONS)",
    "parametros": {"rste": "LT-500kV"},
    "limites_12_meses": {
        "_nota": "Opcional: para conferir os limites b), c) e d) do item 4.5. Apague o bloco se não tiver os dados.",
        "soma_pb": None,
        "descontos": None,
        "multiconcessao": False,
        "rap_concessao": None,
        "descontos_concessao": None,
    },
    "eventos": [
        {"id": "E1", "tipo": "outros", "inicio": "2026-11-10T08:00", "fim": "2026-11-10T14:30",
         "descricao": "desligamento forçado"},
        {"id": "E2", "tipo": "programado", "duracao_min": 480, "descricao": "intervenção programada"},
        {"id": "E3", "tipo": "restricao", "duracao_min": 600, "fator_reducao": 0.3,
         "descricao": "restrição de 30% da capacidade de longa duração"},
        {"id": "E4", "tipo": "programado", "duracao_min": 60, "excluido": True,
         "motivo_exclusao": "ex.: desligamento solicitado pelo ONS (item 5.1)"},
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


def data_br(iso: str) -> str:
    return dt.date.fromisoformat(iso).strftime("%d/%m/%Y")


def ler_datahora(s: str, campo: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(s)
    except (TypeError, ValueError):
        raise ErroEntrada(f"{campo}: data e hora inválidas ({s!r}); use AAAA-MM-DDTHH:MM")


# ---------------------------------------------------------------- regras da RSTE

def carregar_rste(path: pathlib.Path = PARAMETROS_RSTE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def fonte_rste(p: dict, item: str) -> str:
    return (f"RSTE Mód. 4, rev. {p['revisao']} ({p['instrumento']}, vigente desde {data_br(p['vigente_desde'])}), "
            f"Seção 4.3, item {item}")


def resolver_k(expr, ko: Decimal, kp: Decimal) -> Decimal:
    """Converte 'kp', 'ko', '1.5*kp', '0.2*kp' ou um número no valor do fator."""
    if isinstance(expr, (int, float)):
        return Decimal(str(expr))
    m = re.fullmatch(r"\s*(?:([\d.]+)\s*\*\s*)?(ko|kp)\s*", str(expr))
    if not m:
        return dec(expr, "fator")
    base = ko if m.group(2) == "ko" else kp
    return (Decimal(m.group(1)) if m.group(1) else Decimal(1)) * base


def tipos_da_familia(p: dict, familia: str) -> dict:
    return p["tipos_pvc"] if familia == "CONVERSORA" else p["tipos_pvi"]


def parametros_rste(par: dict) -> dict:
    """Monta fatores, fontes, adicional, limites e interpretações a partir do JSON da RSTE."""
    p = carregar_rste()
    familia = par["rste"]
    if familia != "CONVERSORA" and familia not in p["familias"]:
        raise ErroEntrada(f"parametros.rste: família {familia!r} desconhecida. Famílias: "
                          f"{', '.join(list(p['familias']) + ['CONVERSORA'])}")
    if familia == "CONVERSORA":
        ko = kp = Decimal(0)
        fonte_k = "Seção 4.3, item 4.4"
        nome = "FT – Conversora (PVC)"
    else:
        f = p["familias"][familia]
        ko, kp = Decimal(str(f["ko"])), Decimal(str(f["kp"]))
        fonte_k = f"{p['fonte_familias']}: {f['nome']}"
        nome = f["nome"]
    if par.get("ko") is not None or par.get("kp") is not None:
        if familia == "CONVERSORA":
            raise ErroEntrada("parametros: ko/kp não se aplicam à FT – Conversora")
        fonte_prop = str(par.get("fonte_fatores", "")).strip()
        if not fonte_prop or MARCADOR.search(fonte_prop):
            raise ErroEntrada("parametros.fonte_fatores: informe de onde vêm os Ko/Kp próprios "
                              "(ex.: contrato de concessão nº …, cláusula …)")
        if par.get("ko") is not None:
            ko = dec(par["ko"], "parametros.ko")
        if par.get("kp") is not None:
            kp = dec(par["kp"], "parametros.kp")
        fonte_k = f"{fonte_prop} (item 2.1.4: fatores próprios da concessão)"
    adicional = Decimal(str(p["adicional_pvc"])) if familia == "CONVERSORA" else Decimal(0)
    fatores, interpretacoes = {}, {}
    for tipo, t in tipos_da_familia(p, familia).items():
        if tipo.startswith("_"):
            continue
        faixas = []
        for fx in t["faixas"]:
            faixas.append({"k": str(resolver_k(fx["k"], ko, kp)), **({"ate_min": fx["ate_min"]} if "ate_min" in fx else {})})
        fatores[tipo] = {"faixas": faixas, "fonte": fonte_rste(p, t["item"]),
                         "adicional": str(t.get("adicional", adicional)),
                         "descricao": t["descricao"]}
        if t.get("interpretacao"):
            interpretacoes[tipo] = f"{tipo} (item {t['item'].split(' ')[0]}): {t['interpretacao']}"
    lim = p["limites"]
    return {
        "nome_familia": nome, "ko": ko, "kp": kp, "fonte_k": fonte_k, "fatores": fatores,
        "interpretacoes": interpretacoes, "limites": lim, "familia": familia,
        "fonte": fonte_rste(p, "4.2 (Eq. 3), 4.3 (Eq. 4) e 4.4 (Eq. 5)"),
        "teto": {"fracao_pb": Decimal(str(lim["mensal_fracao_pb"])), "fonte": fonte_rste(p, "4.5 a)"),
                 "desloca_saldo": True},
        "revisao": f"RSTE Mód. 4 rev. {p['revisao']}, vigente desde {data_br(p['vigente_desde'])}, "
                   f"parâmetros conferidos em {data_br(p['conferido_em'])}",
    }


# ---------------------------------------------------------------- validação

def validar_fatores(fatores_in: dict, fonte_geral: str) -> dict:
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
        adicional = dec(f.get("adicional", 0), f"parametros.fatores.{tipo}.adicional")
        fatores[tipo] = {"faixas": faixas, "acumulo": acumulo, "fonte": f.get("fonte") or fonte_geral,
                         "adicional": adicional, "descricao": f.get("descricao", "")}
    return fatores


def validar_limites_12m(bloco, pb: Decimal):
    if not bloco:
        return None
    r = {"multiconcessao": bool(bloco.get("multiconcessao"))}
    for chave in ("soma_pb", "descontos", "rap_concessao", "descontos_concessao"):
        v = bloco.get(chave)
        r[chave] = None if v is None else dec(v, f"limites_12_meses.{chave}")
    if (r["soma_pb"] is None) != (r["descontos"] is None):
        raise ErroEntrada("limites_12_meses: informe 'soma_pb' e 'descontos' juntos")
    if (r["rap_concessao"] is None) != (r["descontos_concessao"] is None):
        raise ErroEntrada("limites_12_meses: informe 'rap_concessao' e 'descontos_concessao' juntos")
    if r["soma_pb"] is None and r["rap_concessao"] is None:
        return None
    return r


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
    if not isinstance(par, dict):
        raise ErroEntrada("parametros: informe {'rste': 'FAMÍLIA'} ou {'fonte': …, 'fatores': {…}}")
    rste = None
    if par.get("rste"):
        rste = parametros_rste(par)
        fonte = rste["fonte"]
        fatores = validar_fatores(rste["fatores"], fonte)
        teto = rste["teto"]
        minutos_dia = Decimal(1440)
    else:
        fonte = str(par.get("fonte", "")).strip()
        if not fonte or MARCADOR.search(fonte):
            raise ErroEntrada("parametros.fonte: informe de onde vieram os parâmetros (documento, revisão e item). "
                              "Para as regras da RSTE vigente use parametros.rste (veja --regras); "
                              "não use valores de memória.")
        minutos_dia = dec(par.get("minutos_por_dia", 1440), "parametros.minutos_por_dia")
        if not isinstance(par.get("fatores"), dict) or not par["fatores"]:
            raise ErroEntrada("parametros.fatores: informe ao menos um tipo de evento com seus fatores K")
        fatores = validar_fatores(par["fatores"], fonte)
        teto = None
        if par.get("teto") not in (None, {}):
            t = par["teto"]
            fr = dec(t.get("fracao_pb"), "parametros.teto.fracao_pb")
            if fr <= 0:
                raise ErroEntrada("parametros.teto.fracao_pb deve ser positivo")
            if t.get("fonte") and MARCADOR.search(str(t["fonte"])):
                raise ErroEntrada("parametros.teto.fonte: preencha o item do documento (ou apague a chave)")
            teto = {"fracao_pb": fr, "fonte": t.get("fonte") or fonte, "desloca_saldo": False}

    limites_12m = validar_limites_12m(entrada.get("limites_12_meses"), pb)
    if limites_12m and not rste:
        raise ErroEntrada("limites_12_meses só é usado no modo RSTE (parametros.rste)")

    inicio_mes = dt.datetime(ano, mes, 1)
    fim_mes = inicio_mes + dt.timedelta(days=dias_mes)
    eventos, avisos = [], []
    for i, ev in enumerate(entrada.get("eventos") or []):
        rotulo = ev.get("id") or f"E{i + 1}"
        tipo = ev.get("tipo")
        if tipo not in fatores:
            raise ErroEntrada(f"evento {rotulo}: tipo {tipo!r} sem fatores definidos "
                              f"(tipos disponíveis: {', '.join(fatores)})")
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
                avisos.append(f"Evento {rotulo} atravessa a virada do mês: só a parte dentro de {mes:02d}/{ano} "
                              f"entrou na conta ({ini_c:%d/%m %H:%M} a {fim_c:%d/%m %H:%M}). A RSTE usa o PB do mês "
                              "de início da ocorrência (item 4.2); confira no SM 6.7 como o ONS reparte o evento.")
            minutos = Decimal((fim_c - ini_c).total_seconds()) / 60
        else:
            raise ErroEntrada(f"evento {rotulo}: informe 'duracao_min' ou 'inicio' e 'fim'")
        if minutos <= 0:
            raise ErroEntrada(f"evento {rotulo}: duração deve ser positiva")
        if rste and minutos < 1 and not ev.get("excluido"):
            avisos.append(f"Evento {rotulo} tem menos de 1 minuto: o ONS apura eventos a partir de 1 minuto (item 3.1).")
        eventos.append({"id": rotulo, "tipo": tipo, "minutos": minutos, "reducao": red,
                        "inicio": inicio, "fim": fim, "ordem": i, "grupo": ev.get("grupo"),
                        "excluido": bool(ev.get("excluido")), "motivo": ev.get("motivo_exclusao", ""),
                        "descricao": ev.get("descricao", "")})
    if not eventos:
        raise ErroEntrada("informe ao menos um evento em 'eventos'")
    ids = [e["id"] for e in eventos]
    if len(ids) != len(set(ids)):
        raise ErroEntrada("os eventos precisam ter 'id' diferentes")
    usados = {e["tipo"] for e in eventos if not e["excluido"]}
    interpretacoes = [v for k, v in (rste or {}).get("interpretacoes", {}).items() if k in usados]
    return {"ft": entrada.get("funcao_transmissao", ""), "ano": ano, "mes": mes, "dias": dias_mes,
            "pb": pb, "fonte_pb": entrada.get("fonte_pagamento_base", "não informada"),
            "fonte": fonte, "minutos_dia": minutos_dia, "fatores": fatores, "teto": teto,
            "limites_12m": limites_12m, "rste": rste, "eventos": eventos, "avisos": avisos,
            "interpretacoes": interpretacoes}


# ---------------------------------------------------------------- cálculo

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


def aplicar_limites(e: dict, soma: Decimal) -> dict:
    """Aplica o teto mensal e, no modo RSTE, os limites de 12 meses do item 4.5."""
    pb = e["pb"]
    linhas, final = [], soma
    limite_a = saldo = None
    if e["teto"]:
        limite_a = e["teto"]["fracao_pb"] * pb
        rotulo = "a) 50% do PB no mês" if e["rste"] else "Teto mensal"
        linhas.append({"rotulo": rotulo, "limite": limite_a, "fonte": e["teto"]["fonte"]})
        if soma > limite_a:
            final = limite_a
            if e["teto"].get("desloca_saldo"):
                saldo = soma - limite_a
    l12 = e["limites_12m"]
    atingido_12m = False
    if l12 and e["rste"]:
        lim = e["rste"]["limites"]
        if l12["soma_pb"] is not None:
            fr = Decimal(str(lim["multiconcessao_fracao_pb" if l12["multiconcessao"] else "doze_meses_fracao_pb"]))
            teto_12 = fr * l12["soma_pb"]
            folga = max(teto_12 - l12["descontos"], Decimal(0))
            rot = "c) 50% dos PB em 12 meses (multiconcessão)" if l12["multiconcessao"] else "b) 25% dos PB em 12 meses"
            linhas.append({"rotulo": rot, "limite": teto_12, "ja_descontado": l12["descontos"], "folga": folga,
                           "fonte": fonte_rste(carregar_rste(), "4.5 " + rot[:2])})
            if final > folga:
                final, atingido_12m = folga, True
        if l12["rap_concessao"] is not None:
            teto_d = Decimal(str(lim["concessao_fracao_rap"])) * l12["rap_concessao"]
            folga = max(teto_d - l12["descontos_concessao"], Decimal(0))
            linhas.append({"rotulo": "d) 12,5% da RAP da concessão em 12 meses", "limite": teto_d,
                           "ja_descontado": l12["descontos_concessao"], "folga": folga,
                           "fonte": fonte_rste(carregar_rste(), "4.5 d)")})
            if final > folga:
                final, atingido_12m = folga, True
    return {"linhas": linhas, "final": final.quantize(CENTAVO, rounding=ROUND_HALF_UP),
            "limite_mensal": limite_a, "saldo": saldo, "atingido_12m": atingido_12m}


def calcular(e: dict) -> dict:
    valor_minuto = e["pb"] / (e["minutos_dia"] * e["dias"])
    usados = {}
    chave = lambda ev: (ev["inicio"] or dt.datetime.max, ev["ordem"])  # noqa: E731
    resultados = {}
    for ev in sorted(e["eventos"], key=chave):
        if ev["excluido"]:
            continue
        f = e["fatores"][ev["tipo"]]
        if f["acumulo"] == "mes":
            k_uso = ("mes", ev["tipo"])
        else:
            k_uso = ("grupo", ev["grupo"], ev["tipo"]) if ev["grupo"] else ("evento", ev["id"])
        base = usados.get(k_uso, Decimal(0))
        partes = repartir(ev["minutos"], f["faixas"], base)
        usados[k_uso] = base + ev["minutos"]
        equivalentes = sum((m * (f["adicional"] + k * ev["reducao"]) for k, m in partes), Decimal(0))
        pv = valor_minuto * equivalentes
        resultados[ev["id"]] = {"partes": partes, "equivalentes": equivalentes, "pv": pv}
    soma = sum((r["pv"] for r in resultados.values()), Decimal(0))
    return {"valor_minuto": valor_minuto, "eventos": resultados, "soma": soma, "limites": aplicar_limites(e, soma)}


# ---------------------------------------------------------------- saída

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
    rste = e["rste"]
    tem_adicional = any(f["adicional"] for f in e["fatores"].values())
    L = ["# Memória de cálculo — Parcela Variável", ""]
    if e["ft"]:
        L.append(f"Função de transmissão: {e['ft']}  ")
    if rste:
        L.append(f"Família (Anexo I): {rste['nome_familia']}  ")
    L += [f"Mês de apuração: {e['mes']:02d}/{e['ano']} (D = {e['dias']} dias)", "",
          "## Premissas", "", "| Item | Valor | Fonte |", "|---|---|---|",
          f"| Pagamento base (PB) | {brl(e['pb'])} | {e['fonte_pb']} |",
          f"| Minutos no mês | {num(e['minutos_dia'])} × {e['dias']} = {num(e['minutos_dia'] * e['dias'])} | "
          f"{'item 4.2 (24·60·D)' if rste else e['fonte']} |"]
    if rste and rste["familia"] != "CONVERSORA":
        L.append(f"| Fatores da família | Ko = {num(rste['ko'], 4)}; Kp = {num(rste['kp'], 4)} | {rste['fonte_k']} |")
    usados = []
    for ev in e["eventos"]:
        if not ev["excluido"] and ev["tipo"] not in usados:
            usados.append(ev["tipo"])
    for tipo in usados:
        f = e["fatores"][tipo]
        ac = " (faixas acumuladas no mês)" if f["acumulo"] == "mes" and len(f["faixas"]) > 1 else ""
        ad = f"; adicional {num(f['adicional'], 4)}" if f["adicional"] else ""
        L.append(f"| Tipo {tipo} | {descrever_faixas(f['faixas'])}{ac}{ad} | {f['fonte']} |")
    for linha in r["limites"]["linhas"]:
        L.append(f"| Limite {linha['rotulo']} | {brl(linha['limite'])} | {linha['fonte']} |")
    formula_evento = ("valor por minuto × Σ minutos na faixa × (adicional + K × fator de redução)" if tem_adicional
                      else "valor por minuto × fator de redução × Σ (K × minutos na faixa)")
    L += ["", "## Fórmula aplicada", "", "```",
          "valor por minuto = PB ÷ (24 × 60 × D)" if rste else "valor por minuto = PB ÷ (minutos por dia × D)",
          f"PV do evento     = {formula_evento}",
          "PV do mês        = Σ PV dos eventos" + (" (limitada pelos limites acima)" if r["limites"]["linhas"] else ""),
          "```", "",
          f"Valor por minuto = {brl(e['pb'])} ÷ {num(e['minutos_dia'] * e['dias'])} = R$ {num(r['valor_minuto'], 6)}", "",
          "## Eventos", "",
          "| Evento | Tipo | Período | Minutos | K × minutos | Redução | Minutos equivalentes | PV |",
          "|---|---|---|---|---|---|---|---|"]
    for ev in e["eventos"]:
        if ev["excluido"]:
            continue
        res = r["eventos"][ev["id"]]
        kxm = " + ".join(f"{num(k, 4)} × {num(m)}" for k, m in res["partes"])
        L.append(f"| {ev['id']} | {ev['tipo']} | {periodo(ev)} | {num(ev['minutos'])} | {kxm} | "
                 f"{num(ev['reducao'] * 100, 4)}% | {num(res['equivalentes'])} | {brl(res['pv'])} |")
    if tem_adicional:
        L += ["", "Minutos equivalentes = Σ minutos × (adicional + K × redução)."]
    excluidos = [ev for ev in e["eventos"] if ev["excluido"]]
    if excluidos:
        L += ["", "Eventos excluídos da conta:", ""]
        L += [f"- {ev['id']} ({ev['tipo']}, {num(ev['minutos'])} min): {ev['motivo'] or 'motivo não informado'}"
              for ev in excluidos]
    lim = r["limites"]
    L += ["", "## Resultado", "", f"- Soma dos eventos: {brl(r['soma'])}"]
    for linha in lim["linhas"]:
        if "folga" in linha:
            L.append(f"- Limite {linha['rotulo']}: {brl(linha['limite'])}; já descontado {brl(linha['ja_descontado'])}; "
                     f"folga {brl(linha['folga'])}")
        else:
            situacao = "atingido" if r["soma"] > linha["limite"] else "não atingido"
            L.append(f"- Limite {linha['rotulo']}: {brl(linha['limite'])} ({situacao})")
    L.append(f"- **PV do mês: {brl(lim['final'])}**")
    if lim["saldo"]:
        L.append(f"- Saldo deslocado para os meses seguintes (item 4.5 a): {brl(lim['saldo'])}")
    if lim["atingido_12m"]:
        if rste["familia"] == "CONVERSORA":
            L.append("- Limite de 12 meses atingido: se a FT continuar indisponível, o ONS informa a ANEEL (item 4.5.1) e, "
                     "após 30 dias consecutivos com capacidade reduzida a zero, suspende o PB da FT – Conversora (item 4.5.3).")
        else:
            L.append("- Limite de 12 meses atingido: se a FT continuar indisponível ou restrita, o ONS informa a ANEEL "
                     "(item 4.5.1) e, após 30 dias consecutivos, suspende o PB da FT (item 4.5.2).")
    L.append("")
    if e["interpretacoes"]:
        L += ["## Interpretações adotadas", ""] + [f"- {i}" for i in e["interpretacoes"]] + [""]
    avisos = list(e["avisos"])
    if rste and not lim["linhas"][1:]:
        avisos.append("Limites b), c) e d) do item 4.5 (12 meses) não conferidos: informe limites_12_meses "
                      "(ou --soma-pb-12m/--descontos-12m e --rap-12m/--descontos-concessao-12m).")
    if avisos:
        L += ["## Avisos", ""] + [f"- {a}" for a in avisos] + [""]
    if rste:
        L.append(f"> Parâmetros: {rste['revisao']}. Confira se o Módulo 4 ainda está nessa revisão. A classificação "
                 "de cada evento (tipo, isenção, exclusão) é interpretação a validar com o texto e com a apuração do ONS.")
    else:
        L.append("> Conta feita com os parâmetros acima. Confira fórmula, fatores, exclusões e teto no documento "
                 "vigente; a classificação de cada evento (programado, outros, excluído) é interpretação a validar.")
    return "\n".join(L)


def como_json(e: dict, r: dict) -> str:
    def q(v):
        return None if v is None else str(v.quantize(CENTAVO, rounding=ROUND_HALF_UP))
    lim = r["limites"]
    saida = {
        "funcao_transmissao": e["ft"], "mes_apuracao": f"{e['ano']}-{e['mes']:02d}", "dias_mes": e["dias"],
        "modo": "rste" if e["rste"] else "proprio",
        "familia": e["rste"]["familia"] if e["rste"] else None,
        "pagamento_base": str(e["pb"]), "valor_por_minuto": str(r["valor_minuto"]),
        "eventos": [{"id": ev["id"], "tipo": ev["tipo"], "minutos": str(ev["minutos"]), "excluido": ev["excluido"],
                     **({} if ev["excluido"] else {
                         "minutos_ponderados": format(r["eventos"][ev["id"]]["equivalentes"].normalize(), "f"),
                         "pv": q(r["eventos"][ev["id"]]["pv"])})}
                    for ev in e["eventos"]],
        "soma": q(r["soma"]),
        "teto": q(lim["limite_mensal"]),
        "limites": [{k: (q(v) if isinstance(v, Decimal) else v) for k, v in linha.items()} for linha in lim["linhas"]],
        "pv_mes": str(lim["final"]),
        "saldo_deslocado": q(lim["saldo"]),
        "limite_12_meses_atingido": lim["atingido_12m"],
        "interpretacoes": e["interpretacoes"], "avisos": e["avisos"],
    }
    return json.dumps(saida, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- PVA

def calcular_pva(dias_atraso: int, pb: Decimal, pb_dia: Decimal, base_dia: str) -> str:
    p = carregar_rste()["pva"]
    rste = carregar_rste()
    considerados = min(dias_atraso, p["dias_maximos"])
    d1 = min(considerados, p["dias_faixa_reduzida"])
    d2 = max(considerados - p["dias_faixa_reduzida"], 0)
    v1 = Decimal(d1) * Decimal(str(p["fracao_faixa_reduzida"])) * pb_dia
    v2 = Decimal(d2) * Decimal(str(p["fracao_faixa_cheia"])) * pb_dia
    total = v1 + v2
    parcela = total / p["parcelas"]
    L = ["# Memória de cálculo — PVA (atraso na entrada em operação)", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Pagamento base (PB) | {brl(pb)} | informado |",
         f"| Valor pro rata-dia do PB | R$ {num(pb_dia, 6)} | {base_dia} |",
         f"| Dias de atraso informados | {dias_atraso} | informado |",
         f"| Dias considerados | {considerados} (limite de {p['dias_maximos']}) | {fonte_rste(rste, '4.1 a)')} |", "",
         f"- Dias 1 a {p['dias_faixa_reduzida']}: {d1} × 25% × R$ {num(pb_dia, 6)} = {brl(v1)} ({fonte_rste(rste, '4.1 b)')})",
         f"- Dias 61 a 90: {d2} × 100% × R$ {num(pb_dia, 6)} = {brl(v2)} ({fonte_rste(rste, '4.1 c)')})",
         f"- **PVA total: {brl(total)}**",
         f"- Desconto em {p['parcelas']} parcelas iguais de {brl(parcela)} a partir da entrada em operação comercial "
         f"({fonte_rste(rste, '4.1.1')})", "",
         "> A PVA pode ser recontabilizada se a ANEEL isentar a transmissora do atraso (item 4.1.2). Atraso conta "
         "a partir da zero hora do dia seguinte ao fixado para a entrada em operação comercial (Glossário, Mód. 1)."]
    return "\n".join(L)


# ---------------------------------------------------------------- regras

def listar_regras(familia: str | None) -> str:
    p = carregar_rste()
    L = [f"Parâmetros: {p['documento']}, rev. {p['revisao']} ({p['instrumento']}, vigente desde "
         f"{data_br(p['vigente_desde'])}); conferidos em {data_br(p['conferido_em'])}.", ""]
    if not familia:
        L += ["Famílias (Anexo I) — use em --rste:", ""]
        for cod, f in p["familias"].items():
            pf = f["padrao_frequencia"] if f["padrao_frequencia"] is not None else "não possui"
            ko, kp = num(Decimal(str(f['ko'])), 4), num(Decimal(str(f['kp'])), 4)
            L.append(f"  {cod:<16} Ko = {ko:<5} Kp = {kp:<5} padrão de frequência: {pf} — {f['nome']}")
        L.append(f"  {'CONVERSORA':<16} PVC (Eq. 5, item 4.4) — FT – Conversora")
        L += ["", p["nota_familias"], "", "Para ver os tipos de evento com os fatores já resolvidos: --regras FAMÍLIA"]
    else:
        par = parametros_rste({"rste": familia})
        L.append(f"Família: {familia} — {par['nome_familia']}")
        if familia != "CONVERSORA":
            L.append(f"Ko = {num(par['ko'], 4)}; Kp = {num(par['kp'], 4)}")
        L += ["", "Tipos de evento:"]
        tipos = tipos_da_familia(p, familia)
        for tipo, f in par["fatores"].items():
            fx = validar_fatores({tipo: f}, "")[tipo]["faixas"]
            L.append(f"  {tipo}: {descrever_faixas(fx)}  [item {tipos[tipo]['item']}]")
            L.append(f"      {tipos[tipo]['descricao']}")
        if par["interpretacoes"]:
            L += ["", "Interpretações adotadas:"] + [f"  - {i}" for i in par["interpretacoes"].values()]
    lim = p["limites"]
    L += ["", f"Limites (item {lim['item']}):"] + [f"  {lim[k]}" for k in
                                                 ("mensal_texto", "doze_meses_texto", "multiconcessao_texto", "concessao_texto")]
    L += [f"  {lim['consequencias']}", "", "Isenções da PVI (item 5) — marque o evento como excluído e cite o item:"]
    L += [f"  {i['item']:<5} {i['resumo']}" for i in p["isencoes_pvi"]]
    if familia == "CONVERSORA":
        L += ["", "Isenções da PVC:"] + [f"  {i['item']:<5} {i['resumo']}" for i in p["isencoes_pvc"]]
    L += ["", "Critérios especiais (item 6 e outros) — tratar caso a caso:"]
    L += [f"  {i['item']:<12} {i['resumo']}" for i in p["criterios_especiais"]]
    L += ["", p["regra_pb"], p["liquidacao"]]
    return "\n".join(L)


# ---------------------------------------------------------------- linha de comando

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
    ev = {"id": f"E{i + 1}", "tipo": partes[0]}
    extras = [p for p in partes[1:] if "=" in p]
    valores = [p for p in partes[1:] if "=" not in p]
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
        elif chave in ("id", "grupo"):
            ev[chave] = valor
        else:
            raise ErroEntrada(f"--evento {texto!r}: opção desconhecida {chave!r}")
    return ev


def entrada_da_linha(a) -> dict:
    if a.rste:
        par = {"rste": a.rste}
        if a.ko is not None or a.kp is not None:
            par.update({"ko": a.ko, "kp": a.kp, "fonte_fatores": a.fonte_fatores or ""})
        if a.fator:
            raise ErroEntrada("--fator não combina com --rste; para fatores próprios use --ko/--kp ou o modo próprio")
    else:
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
    entrada = {"funcao_transmissao": a.ft or "", "mes_apuracao": a.mes, "pagamento_base": a.pb,
               "fonte_pagamento_base": a.fonte_pb or "informado na linha de comando",
               "parametros": par, "eventos": [ler_evento(t, i) for i, t in enumerate(a.evento or [])]}
    l12 = {"soma_pb": a.soma_pb_12m, "descontos": a.descontos_12m, "multiconcessao": a.multiconcessao,
           "rap_concessao": a.rap_12m, "descontos_concessao": a.descontos_concessao_12m}
    if any(v not in (None, False) for v in l12.values()):
        entrada["limites_12_meses"] = l12
    return entrada


def main():
    ap = argparse.ArgumentParser(description="Calcula a Parcela Variável (PVI, PVRO, PVC e PVA) com memória de cálculo.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("Formato rápido (sem JSON):")[1])
    ap.add_argument("entrada", nargs="?", help="arquivo JSON de entrada ('-' para ler da entrada padrão)")
    ap.add_argument("--json", action="store_true", help="resultado em JSON em vez de Markdown")
    ap.add_argument("--modelo", action="store_true", help="imprime um modelo de entrada JSON")
    ap.add_argument("--regras", nargs="?", const="", metavar="FAMÍLIA",
                    help="lista famílias, tipos de evento, limites e isenções da RSTE")
    g = ap.add_argument_group("formato rápido")
    g.add_argument("--rste", metavar="FAMÍLIA", help="usa as regras da RSTE para a família (ex.: LT-500kV)")
    g.add_argument("--ko", help="Ko próprio da concessão (item 2.1.4)")
    g.add_argument("--kp", help="Kp próprio da concessão (item 2.1.4)")
    g.add_argument("--fonte-fatores", help="de onde vêm o Ko/Kp próprios")
    g.add_argument("--pb", help="pagamento base mensal (R$)")
    g.add_argument("--mes", help="mês de apuração AAAA-MM")
    g.add_argument("--fator", action="append", help="TIPO=K ou TIPO=K1@MIN,K2 (modo próprio)")
    g.add_argument("--acumulo", action="append", help="TIPO=mes para acumular as faixas no mês (modo próprio)")
    g.add_argument("--evento", action="append", help="TIPO,MINUTOS ou TIPO,INICIO,FIM [,reducao=F][,grupo=G]")
    g.add_argument("--teto", help="teto como fração do PB (modo próprio)")
    g.add_argument("--fonte", help="documento, revisão e item dos parâmetros (modo próprio)")
    g.add_argument("--fonte-pb", help="de onde veio o pagamento base")
    g.add_argument("--ft", help="nome da função de transmissão")
    g.add_argument("--soma-pb-12m", help="soma dos PB da FT nos 12 meses (limite 4.5 b/c)")
    g.add_argument("--descontos-12m", help="PV já descontada da FT nos 12 meses (limite 4.5 b/c)")
    g.add_argument("--multiconcessao", action="store_true", help="FT com equipamentos de mais de uma concessão (4.5 c)")
    g.add_argument("--rap-12m", help="RAP da concessão nos 12 meses (limite 4.5 d)")
    g.add_argument("--descontos-concessao-12m", help="PVI e PVRO já descontadas da concessão nos 12 meses (4.5 d)")
    pva = ap.add_argument_group("PVA (item 4.1)")
    pva.add_argument("--pva", type=int, metavar="DIAS", help="dias de atraso na entrada em operação")
    pva.add_argument("--pb-dia", help="valor pro rata-dia do PB, se já conhecido")
    a = ap.parse_args()

    try:
        if a.regras is not None:
            print(listar_regras(a.regras or None))
            return
        if a.modelo:
            print(json.dumps(MODELO, ensure_ascii=False, indent=2))
            return
        if a.pva is not None:
            if a.pva <= 0:
                raise ErroEntrada("--pva: informe os dias de atraso (número positivo)")
            pb = dec(a.pb, "--pb")
            if a.pb_dia:
                pb_dia, base = dec(a.pb_dia, "--pb-dia"), "informado"
            elif a.mes:
                try:
                    ano, mes = (int(x) for x in a.mes.split("-"))
                    dias = calendar.monthrange(ano, mes)[1]
                except (ValueError, calendar.IllegalMonthError):
                    raise ErroEntrada("--mes: use AAAA-MM")
                pb_dia = pb / dias
                base = (f"PB ÷ {dias} dias de {mes:02d}/{ano}. Interpretação: a RSTE não define o divisor do "
                        "'pro rata-dia'; confira como o ONS calcula (ou informe --pb-dia)")
            else:
                raise ErroEntrada("--pva: informe --mes (para dividir o PB pelos dias do mês) ou --pb-dia")
            print(calcular_pva(a.pva, pb, pb_dia, base))
            return
        if a.entrada:
            texto = sys.stdin.read() if a.entrada == "-" else open(a.entrada, encoding="utf-8").read()
            try:
                entrada = json.loads(texto)
            except json.JSONDecodeError as ex:
                raise ErroEntrada(f"JSON inválido: {ex}")
        elif a.pb or a.evento:
            entrada = entrada_da_linha(a)
        else:
            ap.error("informe um arquivo JSON, use o formato rápido (--rste ou --fator, com --pb, --mes, --evento), "
                     "--pva, --regras ou --modelo")
        e = validar(entrada)
    except (ErroEntrada, OSError) as ex:
        print(f"Erro: {ex}", file=sys.stderr)
        sys.exit(2)
    r = calcular(e)
    print(como_json(e, r) if a.json else memoria(e, r))


if __name__ == "__main__":
    main()
