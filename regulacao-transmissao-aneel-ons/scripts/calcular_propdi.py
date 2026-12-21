#!/usr/bin/env python3
"""Cálculos do PROPDI (ANEEL, REN 1.045/2022, rev. 1 — REN 1.074/2023), com memória de cálculo.

Parâmetros e itens em references/parametros_propdi.json; resumo dos módulos em references/propdi.md.

Subcomandos (rode a partir do diretório da skill):
  regras                                      parâmetros do PROPDI com o item de cada um
  regional --recurso 2000000 --sede SE --segmento transmissao [--aplicado-nnc 450000]
                                              mínimo para instituições do N/NE/CO (Mód. 2, item 21)
  saldo --saldo 9000000 --obrigacao-total 7200000 --segmento transmissao
  saldo --saldo 9000000 --ano 2026 --mensal 2025-01=300000 … (24 meses)
                                              limite do saldo a aplicar em 31/12 (Mód. 5, itens 150 e 151)
  despesas --contratado 1000000 --taxa-adm 40000 --mobilizacao 60000
                                              limites de 5% (Mód. 5, item 32)
  prazos --inicio 2025-03-10 --fechamento-ods 2027-02-28 --publicacao-dou 2027-06-01 --ano 2026
                                              duração, relatório final, revisão, recurso, GPPDI, monitoramento
  ampere --atributo "KR1:a=12,m=10,w=0.6" --atributo "KR2:a=3,m=4,w=0.4" --fonte "PEQuI 2023-2028, …"
  ampara --atributos "patentes:b,custo:c" --pesos 0.7,0.3 --empresa "A:4,100" --empresa "B:2,80" --fonte "…"
                                              índices do Mód. 4, Seções 4.4.1 e 4.4.2

Todos aceitam --json. Metas, pesos e atributos do AMPERE/AMPARA vêm do PEQuI (fora dos acervos):
o script recusa calcular sem --fonte.
"""
import argparse
import calendar
import datetime as dt
import json
import pathlib
import sys
from decimal import Decimal, InvalidOperation, getcontext

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from calcular_pv import MARCADOR, ErroEntrada, data_br, num  # noqa: E402
from calcular_prazo import Calendario, fmt, vencimento_corridos, vencimento_uteis  # noqa: E402

getcontext().prec = 34
PARAMETROS = pathlib.Path(__file__).resolve().parent.parent / "references" / "parametros_propdi.json"
SEGMENTOS = ("transmissao", "distribuicao", "geracao")


def carregar() -> dict:
    return json.loads(PARAMETROS.read_text(encoding="utf-8"))


def dec(valor, campo: str) -> Decimal:
    try:
        d = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, AttributeError):
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    if not d.is_finite():
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    return d


def positivo(valor, campo: str, zero=True) -> Decimal:
    d = dec(valor, campo)
    if d < 0 or (not zero and d == 0):
        raise ErroEntrada(f"{campo}: precisa ser {'maior ou igual a' if zero else 'maior que'} zero")
    return d


def data_iso(s: str, campo: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        raise ErroEntrada(f"{campo}: use AAAA-MM-DD (ex.: 2027-03-31)")


def exigir_fonte(fonte):
    fonte = (fonte or "").strip()
    if not fonte or MARCADOR.search(fonte) or "…" in fonte:
        raise ErroEntrada("--fonte: informe o PEQuI (ou outro ato) de onde vieram metas, pesos e atributos "
                          "(ex.: \"PEQuI 2023–2028, Anexo X, tabela de KRs\"). Não use parâmetro de memória.")
    return fonte


def reais(v: Decimal) -> str:
    return f"R$ {num(v)}"


def pct(v: Decimal) -> str:
    return f"{num(v * 100, 2)}%"


def rodape(p: dict) -> str:
    return (f"> Parâmetros: PROPDI rev. {p['revisao']} ({p['instrumento']}, vigente desde {data_br(p['vigente_desde'])}), "
            f"conferidos em {data_br(p['conferido_em'])}. {p['nota_numeracao']}")


def mais_meses(d: dt.date, meses: int) -> dt.date:
    m = d.month - 1 + meses
    ano, mes = d.year + m // 12, m % 12 + 1
    return dt.date(ano, mes, min(d.day, calendar.monthrange(ano, mes)[1]))


def precisa_energia(segmento, energia, campo="--energia-gwh"):
    if segmento in ("distribuicao", "geracao") and energia is None:
        raise ErroEntrada(f"{campo}: para {segmento}, informe o mercado próprio (distribuição) ou a energia "
                          "comercializada (geração) em GWh/ano — define a isenção ou o limite reduzido")


# ---------------------------------------------------------------- regras

def regras(p: dict) -> dict:
    return {k: p[k] for k in ("documento", "revisoes", "alteracoes_posteriores", "obrigacao", "regional", "saldo",
                              "despesas", "contrapartida_plano_comunicacao", "prazos", "monitoramento", "ampere", "ampara")}


def md_regras(p: dict) -> str:
    r, pr = p["regional"], p["prazos"]
    linhas = [f"# PROPDI — parâmetros (rev. {p['revisao']}, {p['instrumento']}, vigente desde {data_br(p['vigente_desde'])})", "",
              "| Regra | Valor | Item |", "|---|---|---|",
              f"| Obrigação de investir | % mínimo da ROL \"conforme regulamentos\" (percentual na Lei 9.991/2000) | {p['obrigacao']['item']} |",
              f"| Mínimo legal para instituições do N/NE/CO | {r['minimo_lei']}% dos investimentos | {r['item_lei']} |",
              f"| Empresa sediada no N/NE/CO | 40% do recurso obrigatório | {r['item']} a) |",
              f"| Empresa sediada no S/SE | 30% do recurso obrigatório | {r['item']} b) |",
              f"| Isenção do mínimo regional | {r['isencao']['texto']} (não cita transmissão) | {r['item']} c) |",
              f"| Saldo máximo em 31/12 | obrigação dos {p['saldo']['meses']} meses anteriores | {p['saldo']['item']} |",
              f"| Saldo máximo (< 1.000 GWh/ano, distribuição e geração) | {p['saldo']['meses_reduzido']} meses | {p['saldo']['item_reduzido']} |",
              f"| Taxa de administração da executora | ≤ 5% do valor contratado | {p['despesas']['taxa_administracao']['item']} |",
              f"| Mobilização de infraestrutura da executora | ≤ 5% do valor contratado | {p['despesas']['mobilizacao_infraestrutura']['item']} |",
              f"| Contrapartida do plano de comunicação | ≥ 10% | {p['contrapartida_plano_comunicacao']['item']} |"]
    rotulos = {"duracao_projeto_meses": "Duração máxima do projeto ou ação (meses)", "ods_odi_max_meses": "Abertura a fechamento da ODS/ODI (meses)",
               "relatorio_final_auditoria_dias": "Relatório final e auditoria (dias)", "pedido_revisao_dias": "Pedido de revisão da avaliação (dias)",
               "recurso_dias": "Recurso à Diretoria (dias)", "auditoria_gppdi_dias": "Auditoria da Ação de GPPDI (dias)",
               "aviso_evento_dias": "Aviso à ANEEL antes de evento (dias)", "guarda_documentos_anos": "Guarda de documentos (anos)",
               "sigilo_anos": "Sigilo de informações (anos)"}
    for k, rot in rotulos.items():
        x = pr[k]
        extra = f" + {x['prorrogacao']} de prorrogação" if "prorrogacao" in x else ""
        quando = f" — {x['contagem']}" if "contagem" in x else ""
        linhas.append(f"| {rot} | {x['valor']}{extra}{quando} | {x['item']} |")
    linhas.append(f"| Monitoramento trimestral | 15/05, 15/08, 15/11 e 15/02 | {p['monitoramento']['trimestral']['item']} |")
    linhas.append(f"| Monitoramento anual | 31/03 do ano seguinte | {p['monitoramento']['anual']['item']} |")
    linhas.append(f"| AMPERE | {p['ampere']['formula']} | {p['ampere']['item']} |")
    linhas.append(f"| AMPARA | TOPSIS em 7 passos | {p['ampara']['item']} |")
    for a in p["alteracoes_posteriores"]:
        linhas += ["", f"Alteração posterior: Mód. {a['modulo']}, item {a['item']} — {a['nota']}."]
    return "\n".join(linhas + ["", rodape(p)])


# ---------------------------------------------------------------- mínimo regional

def calcular_regional(p, recurso, sede, segmento, energia=None, aplicado=None) -> dict:
    r = p["regional"]
    recurso = positivo(recurso, "--recurso")
    sede = sede.upper()
    if sede not in r["percentual_por_sede"]:
        raise ErroEntrada("--sede: use N, NE, CO, S ou SE (região da sede da empresa regulada)")
    if segmento not in SEGMENTOS:
        raise ErroEntrada(f"--segmento: use {', '.join(SEGMENTOS)}")
    precisa_energia(segmento, energia)
    limite = dec(r["isencao"]["limite_gwh_ano"], "limite")
    isento = segmento in r["isencao"]["segmentos"] and positivo(energia, "--energia-gwh") < limite
    regra = r["percentual_por_sede"][sede]
    percentual = Decimal(0) if isento else dec(regra["percentual"], "percentual") / 100
    minimo = (recurso * percentual).quantize(Decimal("0.01"))
    out = {"recurso_obrigatorio": str(recurso), "sede": sede, "segmento": segmento, "isento": isento,
           "percentual": str(percentual), "minimo_nnc": str(minimo),
           "item": f"Mód. 2, Seção 2.4.4, {r['isencao']['item'] if isento else regra['item']}"}
    if aplicado is not None:
        aplicado = positivo(aplicado, "--aplicado-nnc")
        out["aplicado_nnc"] = str(aplicado)
        out["falta"] = str(max(Decimal(0), minimo - aplicado))
    return out


def md_regional(p, d) -> str:
    r = p["regional"]
    linhas = ["# PROPDI — mínimo para instituições do N, NE e CO", "", "**Premissas**",
              f"- Recurso obrigatório do Programa de PDI informado: {reais(Decimal(d['recurso_obrigatorio']))}",
              f"- Sede da empresa: {d['sede']}; segmento: {d['segmento']}"]
    if d["isento"]:
        linhas += ["", f"**Resultado:** isenta do percentual mínimo ({d['item']}: {r['isencao']['texto']})."]
    else:
        linhas += ["", f"**Cálculo** — {d['item']}",
                   f"- Mínimo = {reais(Decimal(d['recurso_obrigatorio']))} × {pct(Decimal(d['percentual']))} = "
                   f"**{reais(Decimal(d['minimo_nnc']))}** para instituições de pesquisa sediadas no N, NE ou CO."]
        if d["segmento"] == "transmissao":
            linhas.append(f"- A isenção do {r['isencao']['item']} não cita concessionárias de transmissão: não aplicada.")
    if "aplicado_nnc" in d:
        falta = Decimal(d["falta"])
        linhas.append(f"- Já destinado a executoras do N/NE/CO: {reais(Decimal(d['aplicado_nnc']))} → "
                      + ("mínimo atendido." if falta == 0 else f"faltam **{reais(falta)}**."))
    linhas += ["", f"Também vale o mínimo legal de {r['minimo_lei']}% dos investimentos ({r['item_lei']}). "
               "A base (recurso obrigatório) vem da ROL calculada pelo Proret 5.6; confira o período com a pessoa.",
               "", rodape(p)]
    return "\n".join(linhas)


# ---------------------------------------------------------------- saldo

def calcular_saldo(p, saldo, segmento, energia=None, total=None, ano=None, mensal=()) -> dict:
    s = p["saldo"]
    saldo = positivo(saldo, "--saldo")
    if segmento not in SEGMENTOS:
        raise ErroEntrada(f"--segmento: use {', '.join(SEGMENTOS)}")
    reduzido = False
    if segmento in s["segmentos_reduzido"]:
        precisa_energia(segmento, energia)
        reduzido = positivo(energia, "--energia-gwh") < dec(s["limite_gwh_ano"], "limite")
    meses = s["meses_reduzido"] if reduzido else s["meses"]
    if (total is None) == (not mensal):
        raise ErroEntrada("informe --obrigacao-total ou --mensal AAAA-MM=valor (com --ano), não os dois")
    detalhe = None
    if mensal:
        if ano is None:
            raise ErroEntrada("--ano: informe o ano do 31/12 de apuração para conferir a janela de meses")
        valores = {}
        for item in mensal:
            try:
                chave, v = item.split("=", 1)
                a, m = (int(x) for x in chave.split("-"))
                dt.date(a, m, 1)
            except ValueError:
                raise ErroEntrada(f"--mensal: use AAAA-MM=valor (recebido {item!r})")
            valores[(a, m)] = positivo(v, f"--mensal {chave}")
        janela = []
        a, m = ano, 12
        for _ in range(meses):
            janela.append((a, m))
            a, m = (a, m - 1) if m > 1 else (a - 1, 12)
        faltam = [f"{a}-{m:02d}" for a, m in reversed(janela) if (a, m) not in valores]
        fora = [f"{a}-{m:02d}" for a, m in sorted(valores) if (a, m) not in janela]
        if faltam:
            raise ErroEntrada(f"--mensal: faltam {len(faltam)} meses da janela de {meses} meses até 12/{ano}: {', '.join(faltam)}")
        if fora:
            raise ErroEntrada(f"--mensal: meses fora da janela de {meses} meses até 12/{ano}: {', '.join(fora)}")
        total = sum(valores.values())
        detalhe = f"{janela[-1][0]}-{janela[-1][1]:02d} a {ano}-12"
    else:
        total = positivo(total, "--obrigacao-total")
    excesso = max(Decimal(0), saldo - total)
    return {"saldo": str(saldo), "segmento": segmento, "meses": meses, "reduzido": reduzido,
            "limite": str(total), "janela": detalhe, "excesso": str(excesso), "atende": excesso == 0,
            "item": s["item_reduzido"] if reduzido else s["item"]}


def md_saldo(p, d) -> str:
    janela = f" ({d['janela']})" if d["janela"] else ""
    linhas = ["# PROPDI — limite do saldo a aplicar em 31/12", "", "**Premissas**",
              f"- Saldo a aplicar nas contas de P&D/PDI em 31/12 (informado; metodologia no PPA): {reais(Decimal(d['saldo']))}",
              f"- Segmento: {d['segmento']}" + (" com energia < 1.000 GWh/ano" if d["reduzido"] else ""),
              "", f"**Regra** ({d['item']}): saldo ≤ investimento obrigatório dos {d['meses']} meses anteriores.",
              f"- Limite = obrigação dos {d['meses']} meses{janela} = {reais(Decimal(d['limite']))}",
              ("- **Atende**: saldo dentro do limite." if d["atende"] else
               f"- **Não atende**: excesso de **{reais(Decimal(d['excesso']))}** — sujeito às penalidades da REN nº 846/2019 (item 152).")]
    if d["segmento"] == "transmissao":
        linhas.append("- O limite de 36 meses do item 151 não cita transmissão: usado o de 24 meses.")
    return "\n".join(linhas + ["", rodape(p)])


# ---------------------------------------------------------------- despesas

def calcular_despesas(p, contratado, taxa=None, mobilizacao=None) -> dict:
    contratado = positivo(contratado, "--contratado", zero=False)
    if taxa is None and mobilizacao is None:
        raise ErroEntrada("informe --taxa-adm e/ou --mobilizacao")
    out = {"contratado": str(contratado), "itens": []}
    for nome, valor, chave in (("taxa de administração", taxa, "taxa_administracao"),
                               ("mobilização de infraestrutura existente", mobilizacao, "mobilizacao_infraestrutura")):
        if valor is None:
            continue
        regra = p["despesas"][chave]
        v = positivo(valor, nome)
        limite = (contratado * dec(regra["limite"], "limite") / 100).quantize(Decimal("0.01"))
        out["itens"].append({"despesa": nome, "valor": str(v), "percentual": str(v / contratado), "limite": str(limite),
                             "excesso": str(max(Decimal(0), v - limite)), "atende": v <= limite, "item": regra["item"]})
    return out


def md_despesas(p, d) -> str:
    linhas = ["# PROPDI — limites de taxa de administração e mobilização de infraestrutura", "",
              f"Valor contratado com a executora: {reais(Decimal(d['contratado']))}", "",
              "| Despesa | Valor | % do contratado | Limite (5%) | Situação | Item |", "|---|---|---|---|---|---|"]
    for i in d["itens"]:
        sit = "atende" if i["atende"] else f"excede em {reais(Decimal(i['excesso']))}"
        linhas.append(f"| {i['despesa']} | {reais(Decimal(i['valor']))} | {pct(Decimal(i['percentual']))} | "
                      f"{reais(Decimal(i['limite']))} | {sit} | {i['item']} |")
    linhas += ["", p["despesas"]["nota"], "", rodape(p)]
    return "\n".join(linhas)


# ---------------------------------------------------------------- prazos

def calcular_prazos(p, inicio=None, fechamento=None, avaliacao=None, publicacao=None, fim_pequi=None,
                    evento=None, ano=None, feriados=()) -> dict:
    pr, cal = p["prazos"], Calendario(extras=feriados)
    if not any((inicio, fechamento, avaliacao, publicacao, fim_pequi, evento, ano)):
        raise ErroEntrada("informe ao menos uma data: --inicio, --fechamento-ods, --avaliacao, --publicacao-dou, "
                          "--fim-pequi, --evento ou --ano")
    out = []

    def dias(nome, base, regra, campo):
        b = data_iso(base, campo)
        n = regra["valor"]
        out.append({"prazo": nome, "base": b.isoformat(), "dias": n, "item": regra["item"], "contagem": regra.get("contagem", ""),
                    "corridos": vencimento_corridos(b, n, False).isoformat(),
                    "uteis": vencimento_uteis(b, n, False, cal).isoformat()})

    if inicio:
        b = data_iso(inicio, "--inicio")
        d, o = pr["duracao_projeto_meses"], pr["ods_odi_max_meses"]
        out.append({"prazo": "conclusão do projeto ou ação (duração máxima)", "base": b.isoformat(), "item": d["item"],
                    "meses": d["valor"], "data": (mais_meses(b, d["valor"]) - dt.timedelta(days=1)).isoformat()})
        out.append({"prazo": "conclusão com a prorrogação de 12 meses / fechamento máximo da ODS-ODI", "base": b.isoformat(),
                    "item": o["item"], "meses": o["valor"],
                    "data": (mais_meses(b, o["valor"]) - dt.timedelta(days=1)).isoformat()})
    if fechamento:
        dias("relatório final e relatório de auditoria", fechamento, pr["relatorio_final_auditoria_dias"], "--fechamento-ods")
    if avaliacao:
        dias("pedido de revisão da avaliação", avaliacao, pr["pedido_revisao_dias"], "--avaliacao")
    if publicacao:
        dias("recurso à Diretoria Colegiada", publicacao, pr["recurso_dias"], "--publicacao-dou")
    if fim_pequi:
        dias("auditoria da Ação de GPPDI", fim_pequi, pr["auditoria_gppdi_dias"], "--fim-pequi")
    if evento:
        e = data_iso(evento, "--evento")
        r = pr["aviso_evento_dias"]
        out.append({"prazo": "comunicar e convidar a ANEEL para o evento", "base": e.isoformat(), "item": r["item"],
                    "dias": r["valor"], "data": (e - dt.timedelta(days=r["valor"])).isoformat(), "ate": True})
    cal_mon = []
    if ano:
        try:
            ano = int(ano)
        except ValueError:
            raise ErroEntrada("--ano: use AAAA")
        m = p["monitoramento"]
        for t in m["trimestral"]["datas"]:
            mes, dia = (int(x) for x in t["dia"].split("-"))
            d = dt.date(ano + (1 if t["ano"] == "seguinte" else 0), mes, dia)
            cal_mon.append({"relatorio": f"trimestral — {t['trimestre']}º trimestre de {ano}", "data": d.isoformat(),
                            "item": m["trimestral"]["item"], "nao_util": cal.nao_util(d)})
        d = dt.date(ano + 1, 3, 31)
        cal_mon.append({"relatorio": f"anuais de {ano} ({'; '.join(m['anual']['relatorios'])})", "data": d.isoformat(),
                        "item": m["anual"]["item"], "nao_util": cal.nao_util(d)})
    return {"prazos": out, "monitoramento": cal_mon}


def md_prazos(p, d) -> str:
    linhas = ["# PROPDI — prazos", ""]
    for x in d["prazos"]:
        base = fmt(dt.date.fromisoformat(x["base"]))
        if "meses" in x:
            linhas.append(f"- **{x['prazo']}** ({x['item']}): início {base} + {x['meses']} meses → até "
                          f"**{fmt(dt.date.fromisoformat(x['data']))}**. Interpretação: o último dia é o anterior ao mesmo dia do mês final.")
        elif x.get("ate"):
            linhas.append(f"- **{x['prazo']}** ({x['item']}): evento em {base} → até **{fmt(dt.date.fromisoformat(x['data']))}** "
                          f"({x['dias']} dias corridos antes).")
        else:
            linhas.append(f"- **{x['prazo']}** ({x['item']}; {x['dias']} dias{', ' + x['contagem'] if x['contagem'] else ''}): "
                          f"base {base} → **{fmt(dt.date.fromisoformat(x['corridos']))}** em dias corridos, ou "
                          f"{fmt(dt.date.fromisoformat(x['uteis']))} em dias úteis.")
    if any("corridos" in x for x in d["prazos"]):
        linhas += ["", "O PROPDI não diz se os dias são corridos ou úteis: a contagem em dias corridos (a partir do dia seguinte "
                   "à base) é a leitura literal; a de dias úteis fica como referência. Aponte a dúvida na resposta."]
    if d["monitoramento"]:
        linhas += ["", "**Calendário de monitoramento**", "", "| Relatório | Entrega até | Item |", "|---|---|---|"]
        for m in d["monitoramento"]:
            aviso = f" ⚠ {m['nao_util']}" if m["nao_util"] else ""
            linhas.append(f"| {m['relatorio']} | {fmt(dt.date.fromisoformat(m['data']))}{aviso} | {m['item']} |")
        if any(m["nao_util"] for m in d["monitoramento"]):
            linhas += ["", "O PROPDI não prevê prorrogação quando a data cai em dia não útil: entregue antes."]
    return "\n".join(linhas + ["", rodape(p)])


# ---------------------------------------------------------------- AMPERE

def calcular_ampere(p, atributos, fonte) -> dict:
    fonte = exigir_fonte(fonte)
    if not atributos:
        raise ErroEntrada("--atributo: informe ao menos um, no formato \"NOME:a=VALOR,m=META,w=PESO\"")
    linhas, soma_w, indice = [], Decimal(0), Decimal(0)
    for item in atributos:
        try:
            nome, resto = item.split(":", 1)
            campos = dict(x.split("=", 1) for x in resto.split(","))
            a, m, w = (dec(campos[k], f"{nome}: {k}") for k in ("a", "m", "w"))
        except (ValueError, KeyError):
            raise ErroEntrada(f"--atributo: use \"NOME:a=VALOR,m=META,w=PESO\" (recebido {item!r})")
        if m <= 0:
            raise ErroEntrada(f"{nome}: a meta m precisa ser maior que zero")
        if w < 0 or a < 0:
            raise ErroEntrada(f"{nome}: atributo e peso não podem ser negativos (r_i ≥ 0)")
        r = a / m
        linhas.append({"atributo": nome.strip(), "a": str(a), "m": str(m), "w": str(w), "r": str(r), "wr": str(w * r)})
        soma_w += w
        indice += w * r
    if abs(soma_w - 1) > Decimal("0.0001"):
        raise ErroEntrada(f"a soma dos pesos precisa ser 1 (Mód. 4, item 43); recebida {soma_w}")
    return {"atributos": linhas, "soma_pesos": str(soma_w), "ampere": str(indice), "fonte": fonte,
            "item": p["ampere"]["item"]}


def md_ampere(p, d) -> str:
    linhas = ["# PROPDI — índice AMPERE", "", f"Fórmula ({d['item']}): {p['ampere']['formula']}",
              f"Metas, pesos e atributos: {d['fonte']}", "",
              "| Atributo | a_i | m_i | r_i = a_i/m_i | w_i | w_i·r_i |", "|---|---|---|---|---|---|"]
    for x in d["atributos"]:
        linhas.append(f"| {x['atributo']} | {num(Decimal(x['a']), 4)} | {num(Decimal(x['m']), 4)} | {num(Decimal(x['r']), 4)} | "
                      f"{num(Decimal(x['w']), 4)} | {num(Decimal(x['wr']), 4)} |")
    linhas += ["", f"**AMPERE = {num(Decimal(d['ampere']), 4)}** (Σw = {num(Decimal(d['soma_pesos']), 4)}). "
               "Valor 1 equivale a atingir exatamente as metas ponderadas; o reconhecimento segue o PEQuI (item 53).",
               "", rodape(p)]
    return "\n".join(linhas)


# ---------------------------------------------------------------- AMPARA (TOPSIS)

def calcular_ampara(p, atributos, pesos, empresas, fonte) -> dict:
    fonte = exigir_fonte(fonte)
    try:
        attrs = [(n.strip(), t.strip().lower()) for n, t in (x.split(":") for x in atributos.split(","))]
    except (ValueError, AttributeError):
        raise ErroEntrada("--atributos: use \"nome1:b,nome2:c\" (b = benefício, c = custo)")
    if any(t not in ("b", "c") for _, t in attrs):
        raise ErroEntrada("--atributos: o tipo de cada atributo é b (benefício) ou c (custo)")
    w = [positivo(x, "--pesos") for x in pesos.split(",")]
    if len(w) != len(attrs):
        raise ErroEntrada(f"--pesos: {len(w)} pesos para {len(attrs)} atributos")
    if abs(sum(w) - 1) > Decimal("0.0001"):
        raise ErroEntrada(f"--pesos: a soma precisa ser 1; recebida {sum(w)}")
    if len(empresas) < 2:
        raise ErroEntrada("--empresa: informe ao menos duas empresas da mesma faixa de ROL e segmento (item 46)")
    nomes, a = [], []
    for e in empresas:
        try:
            nome, vals = e.split(":", 1)
            linha = [positivo(v, f"{nome}") for v in vals.split(",")]
        except ValueError:
            raise ErroEntrada(f"--empresa: use \"NOME:v1,v2,…\" (recebido {e!r})")
        if len(linha) != len(attrs):
            raise ErroEntrada(f"{nome}: {len(linha)} valores para {len(attrs)} atributos")
        nomes.append(nome.strip())
        a.append(linha)
    n, m = len(attrs), len(a)
    normas = [sum(a[i][j] ** 2 for i in range(m)).sqrt() for j in range(n)]
    if any(x == 0 for x in normas):
        raise ErroEntrada("um atributo vale zero para todas as empresas: a normalização (Eq. 3) não se aplica")
    r = [[a[i][j] / normas[j] for j in range(n)] for i in range(m)]
    v = [[w[j] * r[i][j] for j in range(n)] for i in range(m)]
    col = [[v[i][j] for i in range(m)] for j in range(n)]
    sip = [max(c) if t == "b" else min(c) for c, (_, t) in zip(col, attrs)]
    sin = [min(c) if t == "b" else max(c) for c, (_, t) in zip(col, attrs)]
    res = []
    for i in range(m):
        dmais = sum((v[i][j] - sip[j]) ** 2 for j in range(n)).sqrt()
        dmenos = sum((v[i][j] - sin[j]) ** 2 for j in range(n)).sqrt()
        if dmais + dmenos == 0:
            raise ErroEntrada("todas as empresas têm os mesmos valores: a proximidade relativa (Eq. 8) não se define")
        res.append({"empresa": nomes[i], "a": [str(x) for x in a[i]], "r": [str(x) for x in r[i]], "v": [str(x) for x in v[i]],
                    "d_mais": str(dmais), "d_menos": str(dmenos), "ampara": str(dmenos / (dmais + dmenos))})
    ordem = sorted(res, key=lambda x: Decimal(x["ampara"]), reverse=True)
    for k, x in enumerate(ordem, 1):
        x["posicao"] = k
    return {"atributos": [{"nome": nm, "tipo": "benefício" if t == "b" else "custo", "peso": str(w[j])}
                          for j, (nm, t) in enumerate(attrs)],
            "sip": [str(x) for x in sip], "sin": [str(x) for x in sin], "empresas": ordem, "fonte": fonte,
            "item": p["ampara"]["item"]}


def md_ampara(p, d) -> str:
    nomes = [x["nome"] for x in d["atributos"]]
    f4 = lambda s: num(Decimal(s), 4)  # noqa: E731
    linhas = ["# PROPDI — índice AMPARA (TOPSIS)", "", f"Método: {d['item']}. Atributos, pesos e grupo: {d['fonte']}", "",
              "Atributos: " + "; ".join(f"{x['nome']} ({x['tipo']}, w = {f4(x['peso'])})" for x in d["atributos"]), "",
              "**Passos 2 e 3 — matriz normalizada e ponderada (v_ij = w_j · a_ij / raiz(Σ a²))**", "",
              "| Empresa | " + " | ".join(nomes) + " |", "|---" * (len(nomes) + 1) + "|"]
    for e in d["empresas"]:
        linhas.append(f"| {e['empresa']} | " + " | ".join(f4(x) for x in e["v"]) + " |")
    linhas.append("| **SIP-O** | " + " | ".join(f4(x) for x in d["sip"]) + " |")
    linhas.append("| **SIN-I** | " + " | ".join(f4(x) for x in d["sin"]) + " |")
    linhas += ["", "**Passos 5 a 7 — distâncias, proximidade relativa C* = D− / (D+ + D−) e ordenação**", "",
               "| Posição | Empresa | D+ | D− | AMPARA (C*) |", "|---|---|---|---|---|"]
    for e in d["empresas"]:
        linhas.append(f"| {e['posicao']} | {e['empresa']} | {f4(e['d_mais'])} | {f4(e['d_menos'])} | **{f4(e['ampara'])}** |")
    linhas += ["", p["ampara"]["nota"], "", rodape(p)]
    return "\n".join(linhas)


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="Cálculos do PROPDI (ANEEL) com memória de cálculo.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("regras", help="parâmetros com o item de cada um")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("regional", help="mínimo para instituições do N/NE/CO (Mód. 2, item 21)")
    s.add_argument("--recurso", required=True, help="recurso obrigatório do Programa de PDI no período (R$)")
    s.add_argument("--sede", required=True, help="região da sede: N, NE, CO, S ou SE")
    s.add_argument("--segmento", required=True, choices=SEGMENTOS)
    s.add_argument("--energia-gwh", help="mercado próprio (distribuição) ou energia comercializada (geração), GWh/ano")
    s.add_argument("--aplicado-nnc", help="valor já destinado a executoras do N/NE/CO (R$)")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("saldo", help="limite do saldo a aplicar em 31/12 (Mód. 5, itens 150 e 151)")
    s.add_argument("--saldo", required=True)
    s.add_argument("--segmento", required=True, choices=SEGMENTOS)
    s.add_argument("--energia-gwh")
    s.add_argument("--obrigacao-total", help="soma do investimento obrigatório dos 24 (ou 36) meses anteriores")
    s.add_argument("--ano", type=int, help="ano do 31/12 de apuração (com --mensal)")
    s.add_argument("--mensal", action="append", default=[], help="AAAA-MM=valor da obrigação do mês (repita)")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("despesas", help="limites de 5%% de taxa de administração e mobilização (Mód. 5, item 32)")
    s.add_argument("--contratado", required=True)
    s.add_argument("--taxa-adm")
    s.add_argument("--mobilizacao")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("prazos", help="duração, relatório final, revisão, recurso, GPPDI, eventos e monitoramento")
    s.add_argument("--inicio", help="abertura da ODS/ODI (início da execução)")
    s.add_argument("--fechamento-ods", help="fechamento da ODS/ODI")
    s.add_argument("--avaliacao", help="data da avaliação a contestar (marco do pedido de revisão: interpretação)")
    s.add_argument("--publicacao-dou", help="publicação do Despacho no DOU (recurso)")
    s.add_argument("--fim-pequi", help="fim da vigência do PEQuI (auditoria da GPPDI)")
    s.add_argument("--evento", help="data de seminário, workshop ou inauguração")
    s.add_argument("--ano", help="ano dos relatórios de monitoramento")
    s.add_argument("--feriado", action="append", default=[], help="feriado estadual ou municipal AAAA-MM-DD (repita)")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("ampere", help="índice AMPERE (Mód. 4, Seção 4.4.1)")
    s.add_argument("--atributo", action="append", default=[], help="NOME:a=VALOR,m=META,w=PESO (repita)")
    s.add_argument("--fonte", help="PEQuI de onde vêm metas e pesos")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("ampara", help="índice AMPARA por TOPSIS (Mód. 4, Seção 4.4.2)")
    s.add_argument("--atributos", required=True, help="nome1:b,nome2:c (b = benefício, c = custo)")
    s.add_argument("--pesos", required=True, help="w1,w2,… (soma 1)")
    s.add_argument("--empresa", action="append", default=[], help="NOME:v1,v2,… (repita)")
    s.add_argument("--fonte", help="PEQuI de onde vêm atributos e pesos")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = carregar()
    try:
        if a.cmd == "regras":
            d, texto = regras(p), md_regras(p)
        elif a.cmd == "regional":
            d = calcular_regional(p, a.recurso, a.sede, a.segmento, a.energia_gwh, a.aplicado_nnc)
            texto = md_regional(p, d)
        elif a.cmd == "saldo":
            d = calcular_saldo(p, a.saldo, a.segmento, a.energia_gwh, a.obrigacao_total, a.ano, a.mensal)
            texto = md_saldo(p, d)
        elif a.cmd == "despesas":
            d = calcular_despesas(p, a.contratado, a.taxa_adm, a.mobilizacao)
            texto = md_despesas(p, d)
        elif a.cmd == "prazos":
            extras = [data_iso(x, "--feriado") for x in a.feriado]
            d = calcular_prazos(p, a.inicio, a.fechamento_ods, a.avaliacao, a.publicacao_dou, a.fim_pequi, a.evento, a.ano, extras)
            texto = md_prazos(p, d)
        elif a.cmd == "ampere":
            d = calcular_ampere(p, a.atributo, a.fonte)
            texto = md_ampere(p, d)
        else:
            d = calcular_ampara(p, a.atributos, a.pesos, a.empresa, a.fonte)
            texto = md_ampara(p, d)
    except ErroEntrada as e:
        print(f"Erro: {e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(d, ensure_ascii=False, indent=2, default=str) if a.json else texto)


if __name__ == "__main__":
    main()
