#!/usr/bin/env python3
"""Confere as citações de um rascunho de resposta com os índices da skill.

Para cada citação de Submódulo do ONS, módulo da RSTE, submódulo do Proret ou PROPDI,
verifica se o documento existe, se a revisão (ou versão) citada é a vigente e se a data
de vigência bate. Não confere o conteúdo nem o número do item: isso só o texto diz.

Uso:
  python3 scripts/conferir_citacoes.py rascunho.md
  python3 scripts/conferir_citacoes.py - < rascunho.md          # lê da entrada padrão
  python3 scripts/conferir_citacoes.py rascunho.md --data 2026-07-01   # vigência em outra data
Sai com código 1 se houver ERRO. AVISO aponta citação incompleta ou fora dos índices.
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import consultar_obrigacoes as co  # noqa: E402
import resolver_vigente as rv  # noqa: E402

DOC = re.compile(
    r"(?P<proret>Proret\b[^\n;]{0,25}?(?:Subm[óo]dulo\s+|SM\s+|\s)(?P<psub>\d{1,2}\.\d{1,2}(?:\s?A\b)?))"
    r"|(?P<propdi>PROPDI\b)"
    r"|(?P<rste>RSTE\b(?:\s*\([^)\n]*\))?[\s,—–-]*M[óo]d(?:ulo|\.)?\s*(?P<mod>\d)"
    r"|M[óo]d(?:ulo|\.)?\s*(?P<mod2>\d)\s+da\s+RSTE\b)"
    r"|(?P<sm>(?:Subm[óo]dulo|SM)\s+(?P<sub>\d{1,2}\.\d{1,2})(?:\s*[-–]\s*(?P<tcol>RS|OP|PR|DF|MT|CR|RQ|IN)\b)?)")
TIPO = re.compile(r"\b(RS|OP|PR|DF|MT|CR|RQ|IN)\b")
REV = re.compile(r"\brev(?:\.|isão)?\s*(\d{4}\.\d{2}\*?|\d{1,2}\b)", re.I)
VERSAO = re.compile(r"\bv(?:ers[ãa]o|\.)?\s*(\d+(?:\.\d+)*)", re.I)
VIG = re.compile(r"(?:vigente desde|vig[êe]ncia(?: em| desde)?:?)[\s*]*(\d{2}/\d{2}/\d{4})", re.I)

ALCANCE = 300  # caracteres depois do nome do documento em que se procuram tipo, revisão e vigência


def trechos(texto: str):
    """(número da linha, casamento, texto da citação até a próxima citação da mesma linha)."""
    for n, linha in enumerate(texto.splitlines(), 1):
        ms = list(DOC.finditer(linha))
        for i, m in enumerate(ms):
            fim = ms[i + 1].start() if i + 1 < len(ms) else len(linha)
            yield n, m, linha[m.end():fim][:ALCANCE]


class Conferidor:
    def __init__(self, ref: dt.date):
        self.ref = ref
        self.pr, _ = rv.load()
        self.proret, _ = rv.load(rv.PRORET_TSV)
        self.rste = co.revisoes_rste()
        self.propdi = json.loads((co.REFS / rv.PARAMETROS_PROPDI).read_text(encoding="utf-8"))
        self.subs = {x["sub"] for x in self.pr}

    def comparar(self, nome, citada, vigente, vig_citada, vig_certa):
        if citada != vigente:
            return "ERRO", f"{nome}: citada a rev. {citada}; a vigente no índice é a rev. {vigente} ({vig_certa})"
        if vig_citada and vig_certa and vig_citada != vig_certa:
            return "ERRO", f"{nome}, rev. {citada}: citada a vigência {vig_citada}; no índice é {vig_certa}"
        if not vig_citada:
            return "AVISO", f"{nome}, rev. {citada}: revisão certa, mas falta a data de vigência ({vig_certa})"
        return "OK", f"{nome}, rev. {citada}, vigente desde {vig_citada}"

    def submodulo(self, m, resto):
        sub = m["sub"]
        rev, vig = REV.search(resto), VIG.search(resto)
        tipo = m["tcol"] or (t.group(1) if (t := TIPO.search(resto[:rev.start()] if rev else resto)) else None)
        nome = f"SM {sub}" + (f"-{tipo}" if tipo else "")
        if sub not in self.subs:
            if any(x["sub"] == sub for x in self.proret):
                return "AVISO", f"{nome}: não existe nos Procedimentos de Rede; se for do Proret, cite \"Proret, Submódulo {sub}\""
            if re.fullmatch(r"5\.1[1-5]", sub):
                return "AVISO", f"{nome}: documentos do MPO não têm índice; confira a revisão na página do MPO"
            return "ERRO", f"{nome}: submódulo não existe no índice dos Procedimentos de Rede"
        if not rev:
            return None  # menção, não citação completa
        citada = rev.group(1)
        docs = [x for x in self.pr if x["sub"] == sub and (not tipo or x["tipo"] == tipo)]
        if not docs:
            return "ERRO", f"{nome}: o submódulo {sub} não tem documento do tipo {tipo} no índice"
        if not tipo:
            achou = [x["tipo"] for x in docs if rv.revisao_vigente(self.pr, sub, x["tipo"], self.ref) == citada]
            if achou:
                return "AVISO", f"{nome}, rev. {citada}: falta o tipo do documento (vigente em: {', '.join(achou)})"
            return "ERRO", f"{nome}: nenhum documento vigente do submódulo está na rev. {citada}"
        vigente = rv.revisao_vigente(self.pr, sub, tipo, self.ref)
        certa = next((f"{rv.parse_date(x['vigencia']):%d/%m/%Y}" for x in docs if x["rev"] == vigente), "")
        if vigente and citada.rstrip("*") == vigente.rstrip("*"):
            citada = vigente
        return self.comparar(nome, citada, vigente, vig and vig.group(1), certa)

    def modulo_rste(self, m, resto):
        mod = m["mod"] or m["mod2"]
        nome = f"RSTE Mód. {mod}"
        if mod not in self.rste:
            return "ERRO", f"{nome}: a RSTE tem os módulos 1 a 6"
        rev, vig = REV.search(resto), VIG.search(resto)
        if not rev:
            return None
        certa_rev, certa_vig = self.rste[mod]
        return self.comparar(nome, str(int(rev.group(1))) if rev.group(1).isdigit() else rev.group(1),
                             str(int(certa_rev[3:])), vig and vig.group(1), certa_vig)

    def doc_propdi(self, m, resto):
        resto = resto[:120]  # o PROPDI não tem número no nome: revisão distante é de outro documento
        rev, vig = REV.search(resto), VIG.search(resto)
        if not rev:
            return None
        certa = f"{dt.date.fromisoformat(self.propdi['vigente_desde']):%d/%m/%Y}"
        return self.comparar("PROPDI", rev.group(1), self.propdi["revisao"], vig and vig.group(1), certa)

    def doc_proret(self, m, resto):
        sub = re.sub(r"\s", "", m["psub"]).upper()
        nome = f"Proret {sub}"
        docs = [x for x in self.proret if x["sub"] == sub]
        if not docs:
            return "ERRO", f"{nome}: submódulo não existe no índice do Proret"
        v = VERSAO.search(resto)
        if not v:
            return None
        vigente = next((d["versao"] for d, st in rv.situacao_proret(docs, self.ref) if st == "VIGENTE"), None)
        if not vigente:
            return "AVISO", f"{nome}: sem versão vigente no índice"
        if v.group(1) != vigente:
            return "ERRO", f"{nome}: citada a versão {v.group(1)}; a vigente no índice é a {vigente}"
        return "OK", f"{nome}, versão {vigente}"

    def conferir(self, texto: str):
        r = []
        for n, m, resto in trechos(texto):
            metodo = (self.doc_proret if m["proret"] else self.doc_propdi if m["propdi"]
                      else self.modulo_rste if m["rste"] else self.submodulo)
            achado = metodo(m, resto)
            if achado and (n, *achado) not in r:
                r.append((n, *achado))
        return r


def main():
    ap = argparse.ArgumentParser(description="Confere revisão e vigência das citações de um rascunho com os índices.")
    ap.add_argument("arquivo", help="rascunho em texto ou Markdown; '-' lê da entrada padrão")
    ap.add_argument("--data", type=rv.data_iso, default=dt.date.today(), help="data de referência da vigência")
    a = ap.parse_args()
    if a.arquivo == "-":
        texto = sys.stdin.read()
    else:
        try:
            texto = pathlib.Path(a.arquivo).read_text(encoding="utf-8")
        except OSError as e:
            ap.error(f"não foi possível ler {a.arquivo}: {e.strerror}")
    achados = Conferidor(a.data).conferir(texto)
    for n, st, msg in achados:
        print(f"{st:<5} linha {n}: {msg}")
    cont = {s: sum(1 for x in achados if x[1] == s) for s in ("OK", "AVISO", "ERRO")}
    if not achados:
        print("AVISO nenhuma citação com revisão ou versão foi encontrada. Cite documento, revisão e vigência.")
    else:
        print(f"{cont['OK']} certas, {cont['AVISO']} com aviso, {cont['ERRO']} com erro.")
    print("Conferidas só a revisão e a vigência. O número do item e a transcrição precisam do texto vigente.")
    return 1 if cont["ERRO"] else 0


if __name__ == "__main__":
    sys.exit(main())
