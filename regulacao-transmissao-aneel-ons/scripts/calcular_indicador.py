#!/usr/bin/env python3
"""Calcula indicadores de desempenho de funções de transmissão, com memória de cálculo.

Subcomandos:

  frequencia   Padrão de frequência de outros desligamentos (RSTE Mód. 4, Seção 4.3, item 2.1.3 e
               Anexo I): conta os outros desligamentos da FT na janela de 12 meses e compara com o
               padrão da família. Eventos de 4.2.1, 4.2.3, 4.2.4 e 4.2.5 não entram na contagem.

  conversora   Duração equivalente da indisponibilidade (DEI, Eq. 1, item 3.4.1) e disponibilidade
               anual (DISPa, Eq. 2, item 3.5) da FT – Conversora.

  sm92         Indicadores do Submódulo 9.2 do ONS (IN, rev. 2020.12): DISPF, DMDFF, FDFF, INDISPPF,
               INDISPFF, TDFFLT, TDFF e os de manutenção (DISP, INDISPMP, INDISPMF, TDF, TFM, TMR por
               tipo de equipamento e LT), a partir dos dados de cada função, equipamento ou circuito.

  modulo9      Indicadores dos Submódulos 9.1, 9.3, 9.4, 9.5, 9.6 e 9.7 do ONS (IN): CCAT, CCAL, DTRP,
               RMAL, RMCS, RRB, RRBCS, ATLS, CIPER, SM, FREQ, DREQ, ENS, COSEP; SPAC…SPAA, RPAC…RPAA,
               SEPAC…SEPAA, SEPERACD, SEPERACM, ERAAC…ERAFR; DesvioD, DesvioM, Iapm, Icanc, Imurg,
               Imemr, Idtp, Isna, Ica, Ico, Iiurg, Iiemr, Ina; ECPA, PCPA; DRSC, QRSC, DRST, ASST,
               TELEASST, FPTELEASST; DFP, Pst, Plt, K, KS95%, DTHI, DTHT, DTHTS95%. Aceita também os
               códigos do 9.2 (com --elemento, como sm92).

  gie          Grau de Impacto de Interrupção de Energia (SM 9.1, item 2.14, Tabelas 3 a 6).

  vtcd         Classifica variações de tensão de curta duração (SM 9.7, Quadro 1 e Tabelas 1 e 2).

  formula      Qualquer outro indicador (ex.: os do Submódulo 9.2 do ONS) a partir da fórmula
               transcrita do documento vigente. Exige --fonte; não traz fórmula embutida.

Os parâmetros da RSTE vêm de references/parametros_pv_rste.json (Módulo 4, rev. 2). Confira se o
Módulo 4 ainda está nessa revisão antes de usar.

Exemplos:
  python3 scripts/calcular_indicador.py frequencia --rste LT-500kV --mes 2027-01 \\
      --evento 2026-03-10,outros --evento 2026-07-02,urgencia --evento 2026-09-15,atraso_programado
  python3 scripts/calcular_indicador.py conversora --ano 2026 --pnom 3150 \\
      --indisponibilidade "E1=120@3150+60@1575" --indisponibilidade "E2=600@787.5"
  python3 scripts/calcular_indicador.py sm92 --lista
  python3 scripts/calcular_indicador.py sm92 TDFFLT --ano 2026 \\
      --elemento "C1:NDF=2,HD=8700,ext=180" --elemento "C2:NDF=1,HD=8650,ext=95"
  python3 scripts/calcular_indicador.py modulo9 --lista
  python3 scripts/calcular_indicador.py modulo9 RMAL --var NsccMAL=46 --var NtMAL=50
  python3 scripts/calcular_indicador.py modulo9 DTRP --mes 2026-02 --var Nm=95
  python3 scripts/calcular_indicador.py gie --visao SIN --carga 25 --tempo 75 \\
      --data "2026-03-10 19:30" --abrangencia 30 --populacao 22
  python3 scripts/calcular_indicador.py vtcd --evento B1:0.62@150ms --evento B2:1.2@2s
  python3 scripts/calcular_indicador.py formula --nome DISP --unidade % \\
      --expr "100 * (1 - sum(HI) / HP)" --var "HI=12.5;3.25" --var HP=8760 \\
      --fonte "ONS, Submódulo 9.2, IN, rev. …, item …"
"""
import argparse
import ast
import calendar
import datetime as dt
import json
import operator
import pathlib
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from calcular_pv import MARCADOR, ErroEntrada, carregar_rste, data_br, fonte_rste, num  # noqa: E402


def dec(valor, campo: str) -> Decimal:
    try:
        d = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, AttributeError):
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    if not d.is_finite():
        raise ErroEntrada(f"{campo}: número inválido ({valor!r})")
    return d


def exigir_fonte(fonte, campo="--fonte"):
    fonte = (fonte or "").strip()
    if not fonte or MARCADOR.search(fonte) or "…" in fonte:
        raise ErroEntrada(f"{campo}: informe documento, revisão e item de onde veio (ex.: \"ONS, Submódulo 9.2, "
                          "IN, rev. 2020.12, item 2\"). Não use fórmula ou parâmetro de memória.")
    return fonte


def rodape(p: dict) -> str:
    return (f"> Parâmetros: RSTE Mód. 4 rev. {p['revisao']}, vigente desde {data_br(p['vigente_desde'])}, "
            f"conferidos em {data_br(p['conferido_em'])}. Confira se o Módulo 4 ainda está nessa revisão. "
            "A apuração oficial é do ONS.")


# ---------------------------------------------------------------- padrão de frequência

def ler_mes(s: str, campo="--mes"):
    try:
        ano, mes = (int(x) for x in s.split("-"))
        calendar.monthrange(ano, mes)
        return ano, mes
    except (ValueError, AttributeError, calendar.IllegalMonthError):
        raise ErroEntrada(f"{campo}: use AAAA-MM (ex.: 2027-01)")


def somar_meses(ano: int, mes: int, n: int):
    i = ano * 12 + (mes - 1) + n
    return i // 12, i % 12 + 1


def janela(ano: int, mes: int, incluir_mes: bool):
    """(início, fim exclusivo) da janela de 12 meses."""
    fim_a, fim_m = (somar_meses(ano, mes, 1) if incluir_mes else (ano, mes))
    ini_a, ini_m = somar_meses(fim_a, fim_m, -12)
    return dt.date(ini_a, ini_m, 1), dt.date(fim_a, fim_m, 1)


def ler_evento_freq(texto: str, i: int) -> dict:
    partes = [x.strip() for x in texto.split(",")]
    if len(partes) < 2:
        raise ErroEntrada(f"--evento {texto!r}: use DATA,TIPO (ex.: 2026-03-10,outros)")
    try:
        data = dt.date.fromisoformat(partes[0][:10])
    except ValueError:
        raise ErroEntrada(f"--evento {texto!r}: data inválida; use AAAA-MM-DD")
    ev = {"id": f"E{i + 1}", "data": data, "tipo": partes[1], "excluido": ""}
    for x in partes[2:]:
        chave, _, valor = x.partition("=")
        if chave == "id":
            ev["id"] = valor
        elif chave == "excluido":
            ev["excluido"] = valor or "motivo não informado"
        else:
            raise ErroEntrada(f"--evento {texto!r}: opção desconhecida {chave!r} (use id= ou excluido=)")
    return ev


def calcular_frequencia(a) -> dict:
    p = carregar_rste()
    regra = p["indicadores"]["padrao_frequencia"]
    ano, mes = ler_mes(a.mes)
    if a.rste:
        if a.rste not in p["familias"]:
            raise ErroEntrada(f"--rste: família {a.rste!r} desconhecida. Famílias: {', '.join(p['familias'])}")
        f = p["familias"][a.rste]
        padrao = f["padrao_frequencia"]
        fonte_padrao = f"{fonte_rste(p, 'Anexo I')}: {f['nome']}".replace("item Anexo I", "Anexo I")
        if a.padrao is not None:
            fonte_padrao = f"{exigir_fonte(a.fonte, '--fonte')} (padrão próprio, item 2.1.4)"
            padrao = int(a.padrao)
        nome = f["nome"]
    else:
        if a.padrao is None:
            raise ErroEntrada("informe --rste FAMÍLIA ou --padrao N com --fonte")
        padrao, nome = int(a.padrao), "FT (padrão informado)"
        fonte_padrao = exigir_fonte(a.fonte)
    ini, fim = janela(ano, mes, a.incluir_mes)
    conhecidos = set(regra["contam"]) | set(regra["nao_contam"]) | {k for k in p["tipos_pvi"] if not k.startswith("_")}
    eventos = []
    for i, t in enumerate(a.evento or []):
        ev = ler_evento_freq(t, i)
        if ev["tipo"] not in conhecidos:
            raise ErroEntrada(f"evento {ev['id']}: tipo {ev['tipo']!r} desconhecido (use {', '.join(sorted(conhecidos))})")
        if not ini <= ev["data"] < fim:
            ev["situacao"], ev["conta"] = "fora da janela", False
        elif ev["excluido"]:
            ev["situacao"], ev["conta"] = f"excluído: {ev['excluido']}", False
        elif ev["tipo"] in regra["contam"]:
            ev["situacao"], ev["conta"] = f"conta (outros desligamentos, item {regra['contam'][ev['tipo']]})", True
        elif ev["tipo"] in regra["nao_contam"]:
            ev["situacao"], ev["conta"] = f"não conta (item {regra['nao_contam'][ev['tipo']]})", False
        else:
            ev["situacao"], ev["conta"] = "não é outros desligamentos", False
        eventos.append(ev)
    eventos.sort(key=lambda e: e["data"])
    n = sum(e["conta"] for e in eventos)
    interpretacoes = [regra["interpretacao_janela"]]
    if any(e["tipo"] == "urgencia" and e["conta"] for e in eventos):
        interpretacoes.append(regra["interpretacao_urgencia"])
    if any(e["excluido"] for e in eventos):
        interpretacoes.append(regra["interpretacao_isencoes"])
    if padrao is None:
        situacao = "a família não possui padrão de frequência no Anexo I"
    elif n > padrao:
        situacao = f"ULTRAPASSOU o padrão ({n} > {padrao}): o ONS deve informar a ANEEL para fins de fiscalização (item 2.1.3)"
    elif n == padrao:
        situacao = f"no limite do padrão ({n} = {padrao}): mais um outro desligamento na janela ultrapassa"
    else:
        situacao = f"dentro do padrão ({n} de {padrao})"
    return {"p": p, "regra": regra, "familia": a.rste, "nome": nome, "padrao": padrao, "fonte_padrao": fonte_padrao,
            "mes": f"{ano}-{mes:02d}", "inicio": ini, "fim": fim - dt.timedelta(days=1), "eventos": eventos,
            "contados": n, "situacao": situacao, "interpretacoes": interpretacoes}


def memoria_frequencia(r: dict) -> str:
    L = ["# Memória de cálculo — Padrão de frequência de outros desligamentos", "",
         f"FT: {r['nome']}" + (f" ({r['familia']})" if r["familia"] else "") + "  ",
         f"Mês de apuração: {r['mes'][5:]}/{r['mes'][:4]}", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Regra | número de outros desligamentos na janela de 12 meses × padrão | "
         f"{fonte_rste(r['p'], r['regra']['item'])} |",
         f"| Padrão de frequência | {r['padrao'] if r['padrao'] is not None else 'não possui'} | {r['fonte_padrao']} |",
         f"| Janela | {r['inicio']:%d/%m/%Y} a {r['fim']:%d/%m/%Y} | item 2.1.3 (ver interpretação) |", "",
         "## Eventos", "", "| Evento | Data | Tipo | Situação |", "|---|---|---|---|"]
    for e in r["eventos"]:
        L.append(f"| {e['id']} | {e['data']:%d/%m/%Y} | {e['tipo']} | {e['situacao']} |")
    if not r["eventos"]:
        L.append("| — | — | — | nenhum evento informado |")
    L += ["", "## Resultado", "", f"- Outros desligamentos contados na janela: **{r['contados']}**",
          f"- Situação: **{r['situacao']}**", "", "## Interpretações adotadas", ""]
    L += [f"- {i}" for i in r["interpretacoes"]] + ["", rodape(r["p"])]
    return "\n".join(L)


# ---------------------------------------------------------------- conversora

def ler_indisponibilidade(texto: str, i: int, pnom: Decimal) -> dict:
    rotulo, sep, resto = texto.partition("=")
    if not sep:
        rotulo, resto = f"I{i + 1}", texto
    trechos = []
    for parte in resto.split("+"):
        minutos, arroba, mw = parte.partition("@")
        if not arroba:
            raise ErroEntrada(f"--indisponibilidade {texto!r}: use MINUTOS@MW[+MINUTOS@MW…]")
        d = dec(minutos, f"indisponibilidade {rotulo}: minutos")
        pj = dec(mw, f"indisponibilidade {rotulo}: MW")
        if d <= 0 or pj <= 0:
            raise ErroEntrada(f"indisponibilidade {rotulo}: minutos e MW devem ser positivos")
        if pj > pnom:
            raise ErroEntrada(f"indisponibilidade {rotulo}: redução de {pj} MW maior que Pnom ({pnom} MW)")
        trechos.append((d, pj))
    dei = sum((d * pj / pnom for d, pj in trechos), Decimal(0))
    return {"id": rotulo.strip(), "trechos": trechos, "dei": dei}


def calcular_conversora(a) -> dict:
    p = carregar_rste()
    pnom = dec(a.pnom, "--pnom")
    if pnom <= 0:
        raise ErroEntrada("--pnom deve ser positivo")
    if not a.indisponibilidade:
        raise ErroEntrada("informe ao menos uma --indisponibilidade")
    ind = [ler_indisponibilidade(t, i, pnom) for i, t in enumerate(a.indisponibilidade)]
    total = sum((x["dei"] for x in ind), Decimal(0))
    r = {"p": p, "regra": p["indicadores"]["conversora"], "pnom": pnom, "indisponibilidades": ind, "soma_dei": total}
    if a.ano:
        dias = 366 if calendar.isleap(a.ano) else 365
        minutos = Decimal(1440 * dias)
        if total > minutos:
            raise ErroEntrada("a soma das DEI passa do número de minutos do ano")
        r.update(ano=a.ano, dias=dias, minutos=minutos, disp=Decimal(100) * (1 - total / minutos))
    return r


def memoria_conversora(r: dict) -> str:
    p, g = r["p"], r["regra"]
    L = ["# Memória de cálculo — FT – Conversora: DEI e disponibilidade anual", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Pnom (capacidade nominal contratada) | {num(r['pnom'])} MW | informado |",
         f"| DEI | {g['texto_dei']} | {fonte_rste(p, g['item_dei'])} |"]
    if "disp" in r:
        L.append(f"| DISPa | {g['texto_disp']} | {fonte_rste(p, g['item_disp'])} |")
    L += ["", "## Indisponibilidades", "", "| Indisponibilidade | Trechos (min × MW ÷ Pnom) | DEI (min) |", "|---|---|---|"]
    for x in r["indisponibilidades"]:
        trechos = " + ".join(f"{num(d)} × {num(pj)} ÷ {num(r['pnom'])}" for d, pj in x["trechos"])
        L.append(f"| {x['id']} | {trechos} | {num(x['dei'], 4)} |")
    L += ["", "## Resultado", "", f"- Soma das DEI: **{num(r['soma_dei'], 4)} min**"]
    if "disp" in r:
        L += [f"- Minutos no ano {r['ano']}: 24 × 60 × {r['dias']} = {num(r['minutos'])}",
              f"- DISPa = 100 × (1 − {num(r['soma_dei'], 4)} ÷ {num(r['minutos'])}) = **{num(r['disp'], 4)}%**"]
    L += ["", "## Observações", "", f"- {g['nota_incremental']} Informe em MW só a redução incremental de cada uma.",
          f"- {g['nota_envio']}", "", rodape(p)]
    return "\n".join(L)


# ---------------------------------------------------------------- fórmula

OPERADORES = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
              ast.Pow: operator.pow}
FUNCOES = {"sum": lambda *a: sum(_achatar(a), Decimal(0)), "min": lambda *a: min(_achatar(a)),
           "max": lambda *a: max(_achatar(a)), "abs": lambda x: abs(x), "len": lambda x: Decimal(len(x))}


def _achatar(args):
    r = []
    for x in args:
        r.extend(x if isinstance(x, list) else [x])
    if not r:
        raise ErroEntrada("função aplicada a uma lista vazia")
    return r


def _operar(op, x, y):
    if isinstance(op, ast.Pow) and abs(y) > 100:
        raise ErroEntrada("--expr: expoente muito grande")
    if isinstance(op, ast.Div) and y == 0:
        raise ErroEntrada("--expr: divisão por zero")
    try:
        return OPERADORES[type(op)](x, y)
    except InvalidOperation:
        raise ErroEntrada("--expr: operação inválida (ex.: raiz de número negativo)")


def avaliar(expr: str, valores: dict, vetorial: bool = False):
    """Avalia a expressão só com números, variáveis, + − × ÷ **, parênteses e sum/min/max/abs/len.

    Com vetorial=True, as operações com listas são feitas elemento a elemento (listas do mesmo tamanho,
    ou lista com número), e abs() aceita lista."""
    try:
        arvore = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ErroEntrada(f"--expr: expressão inválida ({expr!r})")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return Decimal(str(n.value))
        if isinstance(n, ast.Name):
            if n.id not in valores:
                raise ErroEntrada(f"--expr: variável {n.id!r} sem valor (informe --var {n.id}=…)")
            return valores[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            if isinstance(v, list):
                if not vetorial:
                    raise ErroEntrada("--expr: use sum(), min(), max() ou len() para variáveis com vários valores")
                return [-x for x in v] if isinstance(n.op, ast.USub) else v
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp) and type(n.op) in OPERADORES:
            x, y = ev(n.left), ev(n.right)
            lx, ly = isinstance(x, list), isinstance(y, list)
            if lx or ly:
                if not vetorial:
                    raise ErroEntrada("--expr: use sum(), min(), max() ou len() para variáveis com vários valores")
                if lx and ly and len(x) != len(y):
                    raise ErroEntrada(f"listas de tamanhos diferentes ({len(x)} e {len(y)} valores)")
                xs = x if lx else [x] * len(y)
                ys = y if ly else [y] * len(x)
                return [_operar(n.op, a, b) for a, b in zip(xs, ys)]
            return _operar(n.op, x, y)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCOES and not n.keywords:
            args = [ev(a) for a in n.args]
            if n.func.id == "abs" and len(args) == 1 and isinstance(args[0], list):
                if not vetorial:
                    raise ErroEntrada("--expr: abs() de uma lista; use sum(), min() ou max() antes")
                return [abs(v) for v in args[0]]
            return FUNCOES[n.func.id](*args)
        raise ErroEntrada(f"--expr: elemento não permitido ({ast.dump(n)[:40]}…); use números, variáveis, "
                          "+ - * / **, parênteses e sum/min/max/abs/len")

    resultado = ev(arvore)
    if isinstance(resultado, list) and not vetorial:
        raise ErroEntrada("--expr: o resultado é uma lista; aplique sum(), min() ou max()")
    return resultado


def ler_var(texto: str):
    nome, sep, resto = texto.partition("=")
    nome = nome.strip()
    if not sep or not nome.isidentifier():
        raise ErroEntrada(f"--var {texto!r}: use NOME=VALOR ou NOME=V1;V2;V3[:descrição]")
    valor, _, descricao = resto.partition(":")
    itens = [v for v in valor.split(";") if v.strip()]
    if not itens:
        raise ErroEntrada(f"--var {texto!r}: valor ausente")
    numeros = [dec(v, f"--var {nome}") for v in itens]
    return nome, (numeros if ";" in valor else numeros[0]), descricao.strip()


def calcular_formula(a) -> dict:
    fonte = exigir_fonte(a.fonte)
    if not a.expr:
        raise ErroEntrada("informe --expr com a fórmula transcrita do documento")
    valores, descricoes = {}, {}
    for t in a.var or []:
        nome, valor, descricao = ler_var(t)
        valores[nome], descricoes[nome] = valor, descricao
    resultado = avaliar(a.expr, valores)
    return {"nome": a.nome or "Indicador", "expr": a.expr, "fonte": fonte, "valores": valores,
            "descricoes": descricoes, "resultado": resultado, "unidade": a.unidade or "", "casas": a.casas,
            "fonte_dados": a.fonte_dados or "informados pela pessoa"}


def memoria_formula(r: dict) -> str:
    def fmt(v):
        return "; ".join(num(x, 6) for x in v) if isinstance(v, list) else num(v, 6)
    L = [f"# Memória de cálculo — {r['nome']}", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Fórmula | `{r['nome']} = {r['expr']}` | {r['fonte']} |"]
    for nome, v in r["valores"].items():
        desc = f" ({r['descricoes'][nome]})" if r["descricoes"][nome] else ""
        soma = f" (soma {num(sum(v, Decimal(0)), 6)})" if isinstance(v, list) else ""
        L.append(f"| {nome}{desc} | {fmt(v)}{soma} | {r['fonte_dados']} |")
    un = f" {r['unidade']}" if r["unidade"] else ""
    L += ["", "## Resultado", "", f"- **{r['nome']} = {num(r['resultado'], r['casas'])}{un}**", "",
          "> Fórmula e variáveis conforme a fonte acima, transcritas pela pessoa ou pela skill. Confira a definição de "
          "cada variável (unidade, período, eventos que entram ou não) no documento vigente."]
    return "\n".join(L)


# ---------------------------------------------------------------- SM 9.2 (ONS)

INDICADORES_SM92 = pathlib.Path(__file__).resolve().parent.parent / "references" / "indicadores_sm92.json"


def carregar_sm92() -> dict:
    return json.loads(INDICADORES_SM92.read_text(encoding="utf-8"))


def fonte_sm92(q: dict, d: dict) -> str:
    return (f"ONS, Submódulo 9.2, {q['tipo']}, rev. {q['revisao']}, vigente desde {data_br(q['vigente_desde'])}, "
            f"item {d['item']} ({d['equacao']})")


def ler_elemento(texto: str, i: int, permitidas) -> dict:
    rotulo, sep, resto = texto.partition(":")
    if not sep or "=" in rotulo:
        rotulo, resto = f"#{i + 1}", texto
    valores = {}
    for parte in resto.split(","):
        if not parte.strip():
            continue
        nome, igual, valor = parte.partition("=")
        nome = nome.strip()
        if not igual:
            raise ErroEntrada(f"--elemento {texto!r}: use [ID:]VAR=VALOR,VAR=VALOR")
        if nome not in permitidas:
            raise ErroEntrada(f"--elemento {rotulo}: variável {nome!r} não usada neste indicador "
                              f"(use {', '.join(permitidas)})")
        v = dec(valor, f"--elemento {rotulo}: {nome}")
        if v < 0:
            raise ErroEntrada(f"--elemento {rotulo}: {nome} não pode ser negativo")
        valores[nome] = v
    return {"id": rotulo.strip(), "valores": valores}


def calcular_sm92(a) -> dict:
    q = carregar_sm92()
    codigo = (a.indicador or "").upper()
    if codigo not in q["indicadores"]:
        raise ErroEntrada(f"indicador {a.indicador!r} desconhecido; veja a lista com: sm92 --lista")
    d = q["indicadores"][codigo]
    permitidas = list(d["variaveis"])
    notas = list(d.get("notas", []))
    if a.ano:
        horas_ano = Decimal(q["fator_anual"]["bissexto" if calendar.isleap(a.ano) else "normal"])
    else:
        horas_ano = Decimal(q["fator_anual"]["normal"])
    if not a.elemento:
        raise ErroEntrada("informe ao menos um --elemento (função, equipamento ou circuito)")
    elementos = [ler_elemento(t, i, permitidas) for i, t in enumerate(a.elemento)]
    for e in elementos:
        if "HP" in permitidas and "HP" not in e["valores"] and a.ano:
            e["valores"]["HP"] = horas_ano
            e["hp_padrao"] = True
        faltam = [v for v in permitidas if v not in e["valores"]]
        if faltam:
            raise ErroEntrada(f"elemento {e['id']}: faltam {', '.join(faltam)} "
                              f"({'; '.join(f'{v} = {d['variaveis'][v]}' for v in faltam)})")
    if any(e.get("hp_padrao") for e in elementos):
        notas.append(f"HP não informado: adotado {num(horas_ano)} h, o ano {a.ano} inteiro (item 2.1.2.2). "
                     "Para equipamento que entrou em operação no período, informe HP desde a entrada.")
    forma, n, m = d["forma"], d["numerador"], d["denominador"]
    linhas, soma_n, soma_d = [], Decimal(0), Decimal(0)
    for e in elementos:
        v = e["valores"]
        peso = (v["P"] if forma == "razao_P" else v["ext"] / 100 if forma in ("razao_ext", "taxa_ext") else None)
        num_i = v[n] * peso if forma in ("razao_P", "razao_ext") else v[n]
        den_i = v[m] * peso if peso is not None else v[m]
        soma_n += num_i
        soma_d += den_i
        linhas.append({"id": e["id"], "valores": v, "numerador": num_i, "denominador": den_i})
    if soma_d == 0:
        raise ErroEntrada(f"o denominador ({m}) soma zero")
    fator = horas_ano if d["fator"] == "anual" else Decimal(d["fator"])
    if d["fator"] == "anual" and not a.ano:
        notas.append("Sem --ano, adotado o fator de anualização 8.760 (ano não bissexto).")
    return {"q": q, "codigo": codigo, "def": d, "elementos": linhas, "soma_num": soma_n, "soma_den": soma_d,
            "fator": fator, "resultado": soma_n / soma_d * fator, "notas": notas, "ano": a.ano}


def memoria_sm92(r: dict) -> str:
    q, d = r["q"], r["def"]
    forma = q["formas"][d["forma"]]
    peso = {"razao_P": "P × ", "razao_ext": "ext/100 × ", "taxa_ext": "ext/100 × "}.get(d["forma"], "")
    num_rot = f"{peso}{d['numerador']}" if d["forma"] in ("razao_P", "razao_ext") else d["numerador"]
    den_rot = f"{peso}{d['denominador']}"
    L = [f"# Memória de cálculo — {r['codigo']} ({d['nome']})", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Fórmula | {r['codigo']} = {forma.replace('numerador', d['numerador']).replace('denominador', d['denominador'])}"
         f" | {fonte_sm92(q, d)} |"]
    for v, desc in d["variaveis"].items():
        L.append(f"| {v} | {desc} | informado |")
    rot_fator = "fator de anualização" if d["fator"] == "anual" else "fator"
    L += [f"| {rot_fator} | {num(r['fator'])} | {'item 2.1.2.2' if d['fator'] == 'anual' else d['equacao']} |", "",
          "## Elementos", "", f"| Elemento | Dados | {num_rot} | {den_rot} |", "|---|---|---|---|"]
    for e in r["elementos"]:
        dados = "; ".join(f"{k} = {num(v, 4)}" for k, v in e["valores"].items())
        L.append(f"| {e['id']} | {dados} | {num(e['numerador'], 4)} | {num(e['denominador'], 4)} |")
    L += ["", "## Resultado", "",
          f"- Σ {num_rot} = {num(r['soma_num'], 4)}; Σ {den_rot} = {num(r['soma_den'], 4)}",
          f"- {r['codigo']} = {num(r['soma_num'], 4)} ÷ {num(r['soma_den'], 4)} × {num(r['fator'])} = "
          f"**{num(r['resultado'], 4)} {d['unidade']}**", ""]
    if r["notas"]:
        L += ["## Observações do documento e premissas", ""] + [f"- {x}" for x in r["notas"]] + [""]
    L.append(f"> Fórmula do Submódulo 9.2-{q['tipo']}, rev. {q['revisao']}, conferida no PDF em "
             f"{data_br(q['conferido_em'])}; confira se ainda é a revisão vigente (resolver_vigente.py 9.2). "
             "Os valores divulgados pelo ONS são a referência oficial.")
    return "\n".join(L)


def listar_sm92() -> str:
    q = carregar_sm92()
    L = [f"{q['documento']}, {q['tipo']}, rev. {q['revisao']} (vigente desde {data_br(q['vigente_desde'])}); "
         f"conferido em {data_br(q['conferido_em'])}.", ""]
    for cod, d in q["indicadores"].items():
        L.append(f"  {cod:<12} {d['equacao']:<7} item {d['item']:<9} variáveis: {', '.join(d['variaveis'])}  — {d['nome']}")
    L += ["", q["nao_embutidos"]]
    return "\n".join(L)


# ---------------------------------------------------------------- Módulo 9 (ONS): 9.1, 9.3 a 9.7

INDICADORES_M9 = pathlib.Path(__file__).resolve().parent.parent / "references" / "indicadores_modulo9.json"
COMPARA = {"<=": operator.le, "<": operator.lt, "==": operator.eq}


def carregar_m9() -> dict:
    return json.loads(INDICADORES_M9.read_text(encoding="utf-8"))


def fonte_m9(m9: dict, sub: str, item: str, equacao: str) -> str:
    s = m9["submodulos"][sub]
    return (f"ONS, Submódulo {sub}, {s['tipo']}, rev. {s['revisao']}, vigente desde {data_br(s['vigente_desde'])}, "
            f"item {item}{', ' if '(' in item else ' ('}{equacao}{'' if '(' in item else ')'}")


def rodape_m9(m9: dict, sub: str) -> str:
    s = m9["submodulos"][sub]
    return (f"> Fórmula do Submódulo {sub}-{s['tipo']}, rev. {s['revisao']} ({s['instrumento']}), conferida no PDF em "
            f"{data_br(m9['conferido_em'])}; confira se ainda é a revisão vigente (resolver_vigente.py {sub}). "
            "Os valores apurados e divulgados pelo ONS são a referência oficial.")


def achar_m9(m9: dict, codigo: str):
    alvo = (codigo or "").upper().replace("%", "")
    for cod, d in m9["indicadores"].items():
        if alvo in (cod, d["sigla"].upper().replace("%", "")):
            return cod, d
    return None, None


def dias_do_mes(mes: str):
    ano, m = ler_mes(mes)
    return Decimal(calendar.monthrange(ano, m)[1])


def calcular_m9(a) -> dict:
    m9 = carregar_m9()
    cod, d = achar_m9(m9, a.indicador)
    if d is None:
        raise ErroEntrada(f"indicador {a.indicador!r} desconhecido; veja a lista com: modulo9 --lista")
    listas = set(d.get("listas", []))
    valores, origem = {}, {}
    for t in a.var or []:
        nome, valor, _ = ler_var(t)
        if nome not in d["variaveis"]:
            raise ErroEntrada(f"--var {nome}: variável não usada em {d['sigla']} (use {', '.join(d['variaveis'])})")
        if isinstance(valor, list) and nome not in listas:
            raise ErroEntrada(f"--var {nome}: informe um valor só")
        for v in valor if isinstance(valor, list) else [valor]:
            if v < 0:
                raise ErroEntrada(f"--var {nome}: valor negativo")
        valores[nome] = valor if isinstance(valor, list) or nome not in listas else [valor]
        origem[nome] = "informado"
    notas = list(d.get("notas", []))
    for nome, padrao in d.get("padroes", {}).items():
        if nome in valores:
            continue
        if padrao in ("minutos_mes", "dias_mes"):
            if not a.mes:
                continue
            dias = dias_do_mes(a.mes)
            valores[nome] = dias * 1440 if padrao == "minutos_mes" else dias
            origem[nome] = f"padrão (--mes {a.mes}): {m9['padroes_especiais'][padrao]}"
        else:
            valores[nome] = Decimal(padrao)
            origem[nome] = "padrão"
    faltam = [v for v in d["variaveis"] if v not in valores]
    if faltam:
        dica = " (ou --mes AAAA-MM)" if any(v in d.get("padroes", {}) for v in faltam) else ""
        raise ErroEntrada(f"faltam {', '.join(faltam)}{dica}: "
                          + "; ".join(f"{v} = {d['variaveis'][v]}" for v in faltam))
    for esq, op, dir_ in d.get("restricoes", []):
        x, y = avaliar(esq, valores, vetorial=True), avaliar(dir_, valores, vetorial=True)
        if not COMPARA[op](x, y):
            raise ErroEntrada(f"dados incoerentes: é preciso {esq} {op} {dir_} (tem {num(x, 6)} e {num(y, 6)})")
    resultado = avaliar(d["expr"], valores, vetorial=True)
    r = {"codigo": cod, "sigla": d["sigla"], "nome": d["nome"], "sub": d["sub"], "expr": d["expr"],
         "fonte": fonte_m9(m9, d["sub"], d["item"], d["equacao"]), "variaveis": d["variaveis"], "valores": valores,
         "origem": origem, "resultado": resultado, "unidade": d["unidade"], "casas": d.get("casas", 4),
         "notas": notas, "q": m9}
    if "faixas" in d:
        r["faixas"] = classificar_faixas(resultado if isinstance(resultado, list) else [resultado], d["faixas"],
                                         d.get("casas", 4))
    if "patamar" in d:
        pt = d["patamar"]
        if a.estagio:
            minimo = pt["por_estagio"].get(str(a.estagio))
            if minimo is None:
                raise ErroEntrada(f"--estagio {a.estagio}: use {', '.join(pt['por_estagio'])}")
            r["patamar"] = {"estagio": a.estagio, "minimo": Decimal(minimo), "item": pt["item"],
                            "atende": resultado >= Decimal(minimo)}
        else:
            notas.append(f"Patamar mínimo mensal (item {pt['item']}): " + "; ".join(
                f"{e}º estágio {num(Decimal(v), 2)}" for e, v in pt["por_estagio"].items())
                + ". Informe --estagio para comparar.")
    return r


def classificar_faixas(valores, faixas: dict, casas: int) -> dict:
    itens = [{"faixa": rot, "quantidade": 0} for rot, _, _ in faixas["itens"]]
    eventos, limite = [], False
    for i, v in enumerate(valores, 1):
        rotulo = None
        for k, (rot, lo, hi) in enumerate(faixas["itens"]):
            lo_ok = lo is None or v >= Decimal(str(lo))
            hi_ok = hi is None or v < Decimal(str(hi)) or (k == len(faixas["itens"]) - 1 and v == Decimal(str(hi)))
            if lo_ok and hi_ok:
                rotulo = rot
                itens[k]["quantidade"] += 1
                limite = limite or any(x is not None and v == Decimal(str(x)) for x in (lo, hi))
                break
        eventos.append({"evento": i, "valor": v, "faixa": rotulo or "fora das faixas"})
    return {"titulo": faixas["titulo"], "itens": itens, "eventos": eventos, "total": len(valores),
            "valor_no_limite": limite}


def memoria_m9(r: dict) -> str:
    def fmt(v):
        return "; ".join(num(x, 6) for x in v) if isinstance(v, list) else num(v, 6)
    L = [f"# Memória de cálculo — {r['sigla']} ({r['nome']})", "",
         "| Item | Valor | Fonte |", "|---|---|---|",
         f"| Fórmula | `{r['sigla']} = {r['expr']}` | {r['fonte']} |"]
    for nome, desc in r["variaveis"].items():
        v = r["valores"][nome]
        soma = f" (Σ = {num(sum(v, Decimal(0)), 6)}; {len(v)} valores)" if isinstance(v, list) and len(v) > 1 else ""
        L.append(f"| {nome} — {desc} | {fmt(v)}{soma} | {r['origem'][nome]} |")
    un = f" {r['unidade']}" if not r["unidade"].startswith("(") else ""
    L += ["", "## Resultado", ""]
    res = r["resultado"]
    if isinstance(res, list):
        L += [f"- {r['sigla']} de cada valor: " + "; ".join(f"#{i} = **{num(x, r['casas'])}{un}**"
                                                              for i, x in enumerate(res, 1))]
    else:
        L += [f"- **{r['sigla']} = {num(res, r['casas'])}{un}**"]
    if "faixas" in r:
        f = r["faixas"]
        L += ["", f"## {f['titulo']}", "", "| Faixa | Número de perturbações |", "|---|---|"]
        L += [f"| {x['faixa']} | {x['quantidade']} |" for x in f["itens"]] + [f"| TOTAL | {f['total']} |"]
        if f["valor_no_limite"]:
            L += ["", "- Há valor igual a um limite entre faixas: a Tabela não diz em qual entra; aqui entrou na faixa "
                      "que começa nele. Confira."]
    if "patamar" in r:
        pt = r["patamar"]
        L += ["", f"- Patamar mínimo do {pt['estagio']}º estágio (item {pt['item']}): {num(pt['minimo'], 2)} → "
                  f"**{'atende' if pt['atende'] else 'NÃO atende'}**"]
    L.append("")
    if r["notas"]:
        L += ["## Observações do documento e premissas", ""] + [f"- {x}" for x in r["notas"]] + [""]
    L.append(rodape_m9(r["q"], r["sub"]))
    return "\n".join(L)


def listar_m9() -> str:
    m9 = carregar_m9()
    L = [f"Indicadores do Módulo 9 do ONS (IN), conferidos em {data_br(m9['conferido_em'])}.", ""]
    por_sub = {}
    for cod, d in m9["indicadores"].items():
        por_sub.setdefault(d["sub"], []).append((cod, d))
    for sub in sorted(set(por_sub) | {"9.2"}):
        if sub == "9.2":
            L += ["Submódulo 9.2 (rev. 2020.12): DISPF, TDFFLT, DISPLT, TMR… — veja: sm92 --lista; "
                  "modulo9 aceita os mesmos códigos com --elemento.", ""]
            continue
        s = m9["submodulos"][sub]
        L.append(f"{s['documento']} — rev. {s['revisao']}, vigente desde {data_br(s['vigente_desde'])}")
        for cod, d in por_sub[sub]:
            L.append(f"  {cod:<11} {d['equacao']:<11} item {d['item']:<24} variáveis: {', '.join(d['variaveis'])}")
        L.append("")
    L += ["Sem fórmula embutida:"] + [f"  {k}: {v}" for k, v in m9["sem_formula"].items()]
    return "\n".join(L)


# ---------------------------------------------------------------- GIE (SM 9.1, item 2.14)

def pontuar(x: Decimal, faixas, estrito=False):
    for lim, pts, *_ in faixas:
        if lim is None or (x < Decimal(str(lim)) if estrito else x <= Decimal(str(lim))):
            return Decimal(pts)


def ler_hora(h: str) -> int:
    try:
        hh, mm = h.split(":")
        t = int(hh) * 60 + int(mm)
    except ValueError:
        raise ErroEntrada(f"hora inválida ({h!r}); use HH:MM")
    if not 0 <= t < 1440:
        raise ErroEntrada(f"hora inválida ({h!r})")
    return t


def calcular_gie(a) -> dict:
    m9 = carregar_m9()
    g = m9["gie"]
    visao = a.visao.upper()
    if visao not in g["visoes"]:
        raise ErroEntrada("--visao: use SIN ou estado")
    v = g["visoes"][visao]
    pct = {}
    for campo in ("carga", "abrangencia", "populacao", "capital", "polo"):
        bruto = getattr(a, campo)
        if bruto is None:
            continue
        x = dec(bruto, f"--{campo}")
        if not 0 <= x <= 100:
            raise ErroEntrada(f"--{campo}: percentual entre 0 e 100")
        pct[campo] = x
    for campo in ("carga", "abrangencia", "populacao"):
        if campo not in pct:
            raise ErroEntrada(f"informe --{campo} (% {v['base']})")
    tempo = dec(a.tempo, "--tempo")
    if tempo <= 0:
        raise ErroEntrada("--tempo: tempo médio de interrupção em minutos, maior que zero")
    try:
        quando = dt.datetime.strptime(a.data, "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        raise ErroEntrada("--data: use \"AAAA-MM-DD HH:MM\" (início da interrupção)")
    if a.feriado or quando.weekday() == 6:
        dia = "domingo_feriado"
    elif quando.weekday() == 5:
        dia = "sabado"
    else:
        dia = "util"
    minuto = quando.hour * 60 + quando.minute
    nome_dia = {"util": "dia útil", "sabado": "sábado", "domingo_feriado": "domingo ou feriado"}[dia]
    p_periodo = next(Decimal(p) for ini, fim, p in g["faixas_comuns"]["periodo"][dia]
                     if ler_hora(ini) <= minuto < (1440 if fim == "24:00" else ler_hora(fim)))
    notas = list(g["notas"])
    p_abr = pontuar(pct["abrangencia"], v["abrangencia"])
    criterio_abr = f"{num(pct['abrangencia'], 2)}% da área"
    if a.duas_macro:
        if visao != "SIN":
            raise ErroEntrada("--duas-macro só vale para a visão SIN")
        if pct["abrangencia"] > 70:
            p_abr, criterio_abr = Decimal(v["abrangencia_duas_macro"]), f"{criterio_abr}, > 70% das 2 macro-regiões"
    cp = max(pct.get("capital", Decimal(0)), pct.get("polo", Decimal(0)))
    if cp > 0:
        p_cp = pontuar(cp, v["capital_polo"], estrito=True)
        if p_cp > p_abr:
            p_abr, criterio_abr = p_cp, f"{num(cp, 2)}% da capital ou do polo industrial (2.14.3.4)"
    fatores = [
        ("Carga interrompida", f"{num(pct['carga'], 2)}% {v['base']}", pontuar(pct["carga"], v["carga"])),
        ("Tempo médio", f"{num(tempo, 2)} min", pontuar(tempo, g["faixas_comuns"]["tempo"]["limites"])),
        ("Período do dia", f"{quando:%d/%m/%Y %H:%M} ({nome_dia})", p_periodo),
        ("Abrangência", criterio_abr, p_abr),
        ("População", f"{num(pct['populacao'], 2)}% {v['base']}", pontuar(pct["populacao"], v["populacao"])),
    ]
    gie = sum((p for _, _, p in fatores), Decimal(0))
    classe = next(nome for lim, nome in v["classes"] if gie <= Decimal(lim))
    return {"visao": visao, "fatores": fatores, "gie": gie, "classe": classe, "notas": notas,
            "fonte": fonte_m9(m9, g["sub"], g["item"], g["equacao"]) + f", {v['tabela_matriz']} e {v['tabela_classe']}",
            "q": m9}


def memoria_gie(r: dict) -> str:
    L = [f"# Memória de cálculo — GIE, visão {r['visao']}", "",
         "| Fator | Dado | Pontuação |", "|---|---|---|"]
    L += [f"| {f} | {dado} | {format(p, '.2f').replace('.', ',')} |" for f, dado, p in r["fatores"]]
    L += ["", "## Resultado", "", f"- GIE = Σ pontuações = **{r['gie']:.2f}** → **{r['classe']}**".replace(".", ",", 1),
          f"- Fonte: {r['fonte']}", "", "## Observações do documento e premissas", ""]
    L += [f"- {x}" for x in r["notas"]] + ["", rodape_m9(r["q"], "9.1")]
    return "\n".join(L)


# ---------------------------------------------------------------- VTCD (SM 9.7, item 4)

def ler_duracao(t: str, campo: str) -> Decimal:
    t = t.strip().lower()
    for suf, fator in (("ms", Decimal("0.001")), ("min", Decimal(60)), ("s", Decimal(1))):
        if t.endswith(suf):
            return dec(t[: -len(suf)], campo) * fator
    return dec(t, campo)


def classificar_vtcd(amp: Decimal, dur: Decimal, v: dict) -> dict:
    ciclo = Decimal(v["ciclo_ms"]) / 1000
    if dur > 60:
        return {"tipo": None, "motivo": "duração acima de 1 minuto: não é VTCD (Quadro 1)"}
    momentanea = dur <= 3
    if amp < Decimal("0.1"):
        tipo, tabela = ("IMT" if momentanea else "ITT"), "afundamento"
    elif amp < Decimal("0.9"):
        tipo, tabela = ("AMT" if momentanea else "ATT"), "afundamento"
    elif amp > Decimal("1.1"):
        tipo, tabela = ("EMT" if momentanea else "ETT"), "elevacao"
    else:
        return {"tipo": None, "motivo": "amplitude entre 0,9 e 1,1 pu: não é VTCD"}
    if dur < ciclo and tipo != "IMT":
        return {"tipo": None, "motivo": "duração menor que 1 ciclo: não é VTCD (Quadro 1)"}
    linhas = v["afundamento_amplitudes"] if tabela == "afundamento" else v["elevacao_amplitudes"]
    linha = None
    for rot, lo, hi in linhas:
        lo_d, hi_d = (Decimal(lo) if lo else None), (Decimal(hi) if hi else None)
        if lo_d is None and amp < hi_d:
            linha = rot
        elif rot.startswith("[") and lo_d <= amp <= hi_d:
            linha = rot
        elif lo_d is not None and amp > lo_d and (hi_d is None or amp <= hi_d):
            linha = rot
        if linha:
            break
    coluna = None if dur < ciclo else next(rot for rot, lim in v["duracoes"] if dur <= Decimal(lim))
    return {"tipo": tipo, "tabela": tabela, "linha": linha, "coluna": coluna}


def calcular_vtcd(a) -> dict:
    m9 = carregar_m9()
    v = m9["vtcd"]
    if not a.evento:
        raise ErroEntrada("informe ao menos um --evento [ID:]AMPLITUDE_PU@DURAÇÃO (ex.: 0.62@150ms)")
    eventos = []
    for i, t in enumerate(a.evento, 1):
        rotulo, sep, resto = t.partition(":")
        if not sep:
            rotulo, resto = f"#{i}", t
        amp_s, arroba, dur_s = resto.partition("@")
        if not arroba:
            raise ErroEntrada(f"--evento {t!r}: use [ID:]AMPLITUDE_PU@DURAÇÃO (ex.: 0.62@150ms, 1.2@2s)")
        amp, dur = dec(amp_s, f"--evento {rotulo}: amplitude"), ler_duracao(dur_s, f"--evento {rotulo}: duração")
        if amp < 0 or dur <= 0:
            raise ErroEntrada(f"--evento {rotulo}: amplitude ≥ 0 e duração > 0")
        eventos.append({"id": rotulo.strip(), "amplitude_pu": amp, "duracao_s": dur, **classificar_vtcd(amp, dur, v)})
    tabelas = {}
    for nome, linhas in (("afundamento", v["afundamento_amplitudes"]), ("elevacao", v["elevacao_amplitudes"])):
        tabelas[nome] = {rot: {c: 0 for c, _ in v["duracoes"]} for rot, _, _ in linhas}
    for e in eventos:
        if e["tipo"] and e["coluna"]:
            tabelas[e["tabela"]][e["linha"]][e["coluna"]] += 1
    return {"eventos": eventos, "tabelas": tabelas, "notas": v["notas"],
            "fonte": fonte_m9(m9, v["sub"], v["item"], "Quadro 1 e Tabelas 1 e 2"), "q": m9}


def memoria_vtcd(r: dict) -> str:
    nomes = {"IMT": "Interrupção momentânea", "AMT": "Afundamento momentâneo", "EMT": "Elevação momentânea",
             "ITT": "Interrupção temporária", "ATT": "Afundamento temporário", "ETT": "Elevação temporária"}
    L = ["# Classificação de VTCD", "", f"Fonte: {r['fonte']}", "",
         "| Evento | Amplitude (pu) | Duração (s) | Tipo | Célula da tabela |", "|---|---|---|---|---|"]
    for e in r["eventos"]:
        if e["tipo"]:
            cel = f"{'Tab. 1' if e['tabela'] == 'afundamento' else 'Tab. 2'}: {e['linha']} × {e['coluna'] or '< 1 ciclo'}"
            L.append(f"| {e['id']} | {num(e['amplitude_pu'], 4)} | {num(e['duracao_s'], 5)} | "
                     f"{e['tipo']} — {nomes[e['tipo']]} | {cel} |")
        else:
            L.append(f"| {e['id']} | {num(e['amplitude_pu'], 4)} | {num(e['duracao_s'], 5)} | — | {e['motivo']} |")
    for nome, titulo in (("afundamento", "Tabela 1 — afundamentos (e interrupções)"), ("elevacao", "Tabela 2 — elevações")):
        t = r["tabelas"][nome]
        colunas = list(next(iter(t.values())))
        if not any(n for linha in t.values() for n in linha.values()):
            continue
        L += ["", f"## {titulo}", "", "| Amplitude (pu) | " + " | ".join(colunas) + " |",
              "|---|" + "---|" * len(colunas)]
        L += [f"| {rot} | " + " | ".join(str(n) for n in linha.values()) + " |" for rot, linha in t.items()]
    L += ["", "## Observações do documento e premissas", ""] + [f"- {x}" for x in r["notas"]]
    L += ["", rodape_m9(r["q"], "9.7")]
    return "\n".join(L)


# ---------------------------------------------------------------- JSON e linha de comando

def para_json(tipo: str, r: dict) -> str:
    def conv(v):
        if isinstance(v, Decimal):
            return format(v.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP).normalize(), "f")
        if isinstance(v, dt.date):
            return v.isoformat()
        if isinstance(v, list):
            return [conv(x) for x in v]
        if isinstance(v, tuple):
            return [conv(x) for x in v]
        if isinstance(v, dict):
            return {k: conv(x) for k, x in v.items() if k not in ("p", "regra", "q")}
        return v
    saida = {"indicador": tipo, **conv(r)}
    if "q" in r and "def" in r:
        saida["fonte"] = fonte_sm92(r["q"], r["def"])
    if "p" in r:
        saida["parametros"] = f"RSTE Mód. 4 rev. {r['p']['revisao']}, conferidos em {r['p']['conferido_em']}"
    return json.dumps(saida, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser(description="Calcula indicadores de desempenho com memória de cálculo.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("frequencia", help="padrão de frequência de outros desligamentos (RSTE 2.1.3 e Anexo I)")
    f.add_argument("--rste", metavar="FAMÍLIA", help="família do Anexo I (veja calcular_pv.py --regras)")
    f.add_argument("--padrao", type=int, help="padrão próprio (contrato ou edital), com --fonte")
    f.add_argument("--fonte", help="fonte do padrão próprio")
    f.add_argument("--mes", required=True, help="mês de apuração AAAA-MM")
    f.add_argument("--incluir-mes", action="store_true", help="janela móvel de 12 meses terminando no próprio mês")
    f.add_argument("--evento", action="append", help="DATA,TIPO[,id=X][,excluido=motivo]")
    f.add_argument("--json", action="store_true")

    c = sub.add_parser("conversora", help="DEI e disponibilidade anual da FT – Conversora (RSTE 3.4.1 e 3.5)")
    c.add_argument("--pnom", required=True, help="capacidade nominal contratada (MW)")
    c.add_argument("--indisponibilidade", action="append",
                   help="[ID=]MINUTOS@MW[+MINUTOS@MW…]: trechos com a capacidade reduzida em MW")
    c.add_argument("--ano", type=int, help="ano civil, para calcular a DISPa")
    c.add_argument("--json", action="store_true")

    g = sub.add_parser("formula", help="indicador a partir da fórmula do documento vigente (exige --fonte)")
    g.add_argument("--nome", help="nome do indicador (ex.: TDFFLT)")
    g.add_argument("--expr", help="fórmula, ex.: \"100 * NDF / (EXT / 100)\"")
    g.add_argument("--var", action="append", help="NOME=VALOR ou NOME=V1;V2;V3, com :descrição opcional")
    g.add_argument("--fonte", help="documento, tipo, revisão e item da fórmula (obrigatório)")
    g.add_argument("--fonte-dados", help="de onde vieram os valores das variáveis")
    g.add_argument("--unidade", help="unidade do resultado (ex.: %%, desligamentos/100 km/ano)")
    g.add_argument("--casas", type=int, default=4, help="casas decimais do resultado (padrão 4)")
    g.add_argument("--json", action="store_true")
    m = sub.add_parser("sm92", help="indicadores do Submódulo 9.2 do ONS (DISPF, TDFFLT, DISPLT, TMR…)")
    m.add_argument("indicador", nargs="?", help="código do indicador (ex.: TDFFLT); veja --lista")
    m.add_argument("--lista", action="store_true", help="lista os indicadores, equações e variáveis")
    m.add_argument("--elemento", action="append",
                   help="[ID:]VAR=VALOR,VAR=VALOR — uma função, equipamento ou circuito por opção")
    m.add_argument("--ano", type=int, help="ano civil: define 8.760 ou 8.784 h e o HP padrão")
    m.add_argument("--json", action="store_true")

    n = sub.add_parser("modulo9", help="indicadores dos Submódulos 9.1 a 9.7 do ONS (CCAT, SPAC, Iapm, ECPA, DRSC, DFP…)")
    n.add_argument("indicador", nargs="?", help="código do indicador (ex.: RMAL, SEPERACM, DesvioD); veja --lista")
    n.add_argument("--lista", action="store_true", help="lista os indicadores por submódulo, com equações e variáveis")
    n.add_argument("--var", action="append", help="NOME=VALOR ou NOME=V1;V2;V3 (variáveis do indicador)")
    n.add_argument("--mes", help="mês AAAA-MM: preenche minutos ou dias do mês quando a fórmula usa")
    n.add_argument("--estagio", type=int, help="estágio do ERAC, para comparar o SEPERACM com o patamar")
    n.add_argument("--elemento", action="append", help="para os códigos do 9.2 (como em sm92)")
    n.add_argument("--ano", type=int, help="para os códigos do 9.2 (como em sm92)")
    n.add_argument("--json", action="store_true")

    gi = sub.add_parser("gie", help="Grau de Impacto de Interrupção de Energia (SM 9.1, item 2.14)")
    gi.add_argument("--visao", required=True, help="SIN ou estado")
    gi.add_argument("--carga", help="carga interrompida, %% da macro-região (SIN) ou do estado")
    gi.add_argument("--tempo", required=True, help="tempo médio de interrupção (min)")
    gi.add_argument("--data", required=True, help="início da interrupção, \"AAAA-MM-DD HH:MM\"")
    gi.add_argument("--feriado", action="store_true", help="o dia é feriado (pontua como domingo)")
    gi.add_argument("--abrangencia", help="área atingida, %% da macro-região ou do estado")
    gi.add_argument("--capital", help="%% da capital atingida (2.14.3.4)")
    gi.add_argument("--polo", help="%% do polo industrial atingido (2.14.3.4)")
    gi.add_argument("--populacao", help="população atingida, %% da macro-região ou do estado")
    gi.add_argument("--duas-macro", action="store_true", help="SIN: abrangência > 70%% das 2 macro-regiões")
    gi.add_argument("--json", action="store_true")

    vt = sub.add_parser("vtcd", help="classifica VTCD pelo Quadro 1 e Tabelas 1 e 2 do SM 9.7")
    vt.add_argument("--evento", action="append", help="[ID:]AMPLITUDE_PU@DURAÇÃO, ex.: 0.62@150ms, 1.2@2s, 0.05@40s")
    vt.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        if a.cmd == "frequencia":
            r, mem = calcular_frequencia(a), memoria_frequencia
        elif a.cmd == "conversora":
            r, mem = calcular_conversora(a), memoria_conversora
        elif a.cmd == "sm92":
            if a.lista or not a.indicador:
                print(listar_sm92())
                return
            r, mem = calcular_sm92(a), memoria_sm92
        elif a.cmd == "modulo9":
            if a.lista or not a.indicador:
                print(listar_m9())
                return
            if achar_m9(carregar_m9(), a.indicador)[0] is None and a.indicador.upper() in carregar_sm92()["indicadores"]:
                if a.var:
                    raise ErroEntrada(f"{a.indicador.upper()} é do Submódulo 9.2: informe os dados com --elemento "
                                      "(veja sm92 --lista)")
                a.cmd = "sm92"
                r, mem = calcular_sm92(a), memoria_sm92
            else:
                r, mem = calcular_m9(a), memoria_m9
        elif a.cmd == "gie":
            r, mem = calcular_gie(a), memoria_gie
        elif a.cmd == "vtcd":
            r, mem = calcular_vtcd(a), memoria_vtcd
        else:
            r, mem = calcular_formula(a), memoria_formula
    except ErroEntrada as ex:
        print(f"Erro: {ex}", file=sys.stderr)
        sys.exit(2)
    print(para_json(a.cmd, r) if a.json else mem(r))


if __name__ == "__main__":
    main()
