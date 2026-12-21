#!/usr/bin/env python3
"""Regenera references/proret_vigentes.tsv a partir da página de vigência do Proret na ANEEL (gov.br).

Os PDFs ficam no repositório oficial (git.aneel.gov.br, procreg/proret), que guarda todas as versões
mas não diz qual está vigente; a página de vigência diz, e é ela que este script lê.

A página lista, por submódulo, o link "versão vigente", a pasta "todas as versões", observações
(versão com vigência futura, revogação, incorporação) e "Outros atos decisórios". Este script lê o
HTML salvo da página (ou baixa a página, se a rede permitir) e escreve o índice.

Uso (a partir do diretório da skill):
  python3 scripts/atualizar_proret.py pagina_proret.html            # HTML salvo pelo navegador
  python3 scripts/atualizar_proret.py --baixar                      # baixa a página
  python3 scripts/atualizar_proret.py pagina.html --data 2027-02-01 --saida /tmp/proret.tsv
  python3 scripts/atualizar_proret.py pagina.html --check           # só compara com o índice atual

Depois de regenerar, confira o diff, atualize o cabeçalho de references/aneel-proret.md
("Instantâneo levantado em" e as mudanças programadas) e rode os testes.
"""
import argparse
import csv
import datetime as dt
from html.parser import HTMLParser
import io
import pathlib
import re
import sys
import urllib.request

PAGINA = "https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/proret"
TSV = pathlib.Path(__file__).resolve().parent.parent / "references" / "proret_vigentes.tsv"
CAMPOS = ["sub", "modulo", "titulo", "versao", "ato", "vigencia", "situacao", "url", "pasta", "notas"]


class _Texto(HTMLParser):
    """Texto da página com cada link escrito como «texto <url>»."""
    BLOCOS = {"p", "div", "li", "tr", "td", "th", "br", "h1", "h2", "h3", "h4", "h5"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes, self.pular, self.href = [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.pular += 1
        elif tag == "a":
            self.href = dict(attrs).get("href")
        if tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.pular = max(0, self.pular - 1)
        elif tag == "a":
            self.href = None

    def handle_data(self, dado):
        dado = re.sub(r"\s+", " ", dado).strip()  # quebra de linha no meio do HTML não separa blocos
        if self.pular or not dado:
            return
        self.partes.append(f"{dado} <{self.href}> " if self.href and dado else dado + " ")


def texto_com_links(pagina: str) -> str:
    p = _Texto()
    p.feed(pagina)
    linhas = [re.sub(r"\s+", " ", x).strip() for x in "".join(p.partes).splitlines()]
    return "\n".join(x for x in linhas if x)


def ato_do_arquivo(url: str) -> str:
    m = re.search(r"_a?(ren|dsp)(\d{4})(\d+)\.pdf$", url, re.I)
    if not m:
        return ""
    tipo = {"ren": "REN", "dsp": "Despacho"}[m.group(1).lower()]
    return f"{tipo} nº {int(m.group(3)):,}/{m.group(2)}".replace(",", ".")


def nota_situacao(obs: str) -> str:
    """Resume a observação de um submódulo revogado, abrangido ou incorporado."""
    obs = re.sub(r"\s+", " ", obs).strip(" .")
    m = re.search(r"revogado pelo (Despacho|REN) (?:nº )?([\d.]+/\d{4})", obs)
    if m:
        return f"Revogado pelo {m.group(1)} nº {m.group(2)}"
    m = re.search(r"abrangido pelos? (Submódulos? .+)$", obs)
    if m:
        return f"Abrangido pelo{'s' if m.group(1).startswith('Submódulos') else ''} {m.group(1)}"
    m = re.search(r"Incorporado pelo (Submódulo [\d.]+\s*A?)\s*,? de acordo com (?:o )?Art\. (\d+º) da "
                  r"Resolução Normativa \(REN\) ([\d.]+/\d{4})", obs)
    if m:
        return f"Incorporado pelo {m.group(1).strip()} (art. {m.group(2)} da REN nº {m.group(3)})"
    return obs


def numero(n: str) -> str:
    return f"{int(n.replace('.', '')):,}".replace(",", ".")


def extrair(texto: str):
    """Linhas do índice (dicts com CAMPOS) e a data "Modificado em" da página."""
    mod = re.search(r"Modificado em (\d{2}/\d{2}/\d{4})", texto)
    modificado = mod.group(1) if mod else ""
    linhas, modulo, ultimo = [], None, None
    for l in texto.splitlines():
        m = re.match(r"Módulo (\d+): (.+)$", l)
        if m:
            modulo = m.group(2).strip()
            continue
        m = re.match(r"Submódulo (\d+\.\d+)\s*(A?)\s*[-–]\s*(.+?)(?::\s*(.*))?$", l)
        if m:
            sub, titulo, resto = m.group(1) + m.group(2), m.group(3).strip(), m.group(4) or ""
            if titulo.lower() == "cancelado":
                titulo, resto = "(cancelado)", "cancelado"
            vig = re.search(r"versão vigente <([^>]+)>", resto)
            pasta = re.search(r"todas as versões <([^>]+/-/tree/[^>]+)>", resto)
            url = vig.group(1) if vig else ""
            ver = re.search(r"_[Vv]_?(\d+\.\d+C?)_", url)
            if resto.startswith("previsto"):
                sit = "previsto"
            elif resto.startswith("cancelado"):
                sit = "cancelado"
            elif "revogado" in resto:
                sit = "revogado"
            elif not vig:
                sit = "incorporado"
            else:
                sit = "vigente"
            notas = []
            obs = re.search(r"OBS\.?:?\s*(.+)$", resto) or re.search(r"todas as versões <[^>]+>\s*[-|]\s*(.+)$", resto)
            if sit in ("revogado", "incorporado") and obs:
                notas.append(nota_situacao(re.sub(r"\s*<[^>]+>", "", obs.group(1))))
            linha = {"sub": sub, "modulo": modulo or "", "titulo": titulo, "versao": ver.group(1) if ver else "",
                     "ato": ato_do_arquivo(url), "vigencia": "", "situacao": sit, "url": url,
                     "pasta": pasta.group(1) if pasta else "", "notas": " ".join(notas)}
            linhas.append(linha)
            ultimo = linha
            for f in re.finditer(r"versão (\d+\.\d+) do Submódulo [\d.]+\s*A? terá vigência a partir de "
                                 r"(\d{1,2})º?/(\d{1,2})/(\d{4}), de acordo com a REN ?([\d.]+)/(\d{4})", resto):
                linhas.append({**linha, "versao": f.group(1), "ato": f"REN nº {numero(f.group(5))}/{f.group(6)}",
                               "vigencia": f"{int(f.group(2)):02d}/{int(f.group(3)):02d}/{f.group(4)}",
                               "situacao": "programada", "url": "", "notas": ""})
            continue
        # o número do ato costuma ter link para um site de terceiros (leis.org): ignorado de propósito
        m = re.match(r"- (.+?): (Despacho|Resolução Normativa|REN)\s*(?:\(\w+\))? nº ([\d.]+/\d{4})"
                     r"(?: <[^>]+>)?(?: \| todas as versões <([^>]+)>)?", l)
        if m and ultimo is not None:
            desc = m.group(1)[:1].lower() + m.group(1)[1:]
            extra = f"Outros atos: {desc} — {'Despacho' if m.group(2) == 'Despacho' else 'REN'} nº {m.group(3)}"
            if m.group(4):
                extra += f" (todas as versões: {m.group(4)})"
            ultimo["notas"] = (ultimo["notas"] + " " + extra).strip()
    return linhas, modificado


def escrever(linhas, modificado: str, data: dt.date) -> str:
    saida = io.StringIO()
    saida.write(f"# instantaneo: {data.isoformat()}\n")
    saida.write(f"# fonte: {PAGINA} (Modificado em {modificado or '?'})\n")
    saida.write("# vigencia vazia = a página marca como 'versão vigente' sem dizer a data; "
                "ato deduzido do nome do arquivo (aren/adsp + ano + número)\n")
    w = csv.DictWriter(saida, fieldnames=CAMPOS, delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(linhas)
    return saida.getvalue()


def corpo(tsv: str) -> str:
    """Conteúdo sem a linha do instantâneo nem a do "Modificado em", para comparar."""
    return "\n".join(x for x in tsv.splitlines() if not x.startswith(("# instantaneo", "# fonte")))


def main():
    ap = argparse.ArgumentParser(description="Regenera o índice do Proret a partir da página da ANEEL.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("html", nargs="?", help="HTML salvo da página do Proret")
    ap.add_argument("--baixar", action="store_true", help=f"baixa {PAGINA}")
    ap.add_argument("--data", type=dt.date.fromisoformat, default=dt.date.today(), help="data do instantâneo")
    ap.add_argument("--saida", type=pathlib.Path, default=TSV)
    ap.add_argument("--check", action="store_true", help="só compara com o índice atual")
    a = ap.parse_args()
    if a.baixar:
        req = urllib.request.Request(PAGINA, headers={"User-Agent": "Mozilla/5.0"})
        pagina = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    elif a.html:
        pagina = pathlib.Path(a.html).read_text(encoding="utf-8", errors="replace")
    else:
        ap.error("informe o HTML salvo da página ou --baixar")
    linhas, modificado = extrair(texto_com_links(pagina))
    if len(linhas) < 20:
        sys.exit(f"Só {len(linhas)} submódulos encontrados: a página mudou de formato? Nada foi gravado.")
    novo = escrever(linhas, modificado, a.data)
    if a.check:
        igual = corpo(novo) == corpo(TSV.read_text(encoding="utf-8"))
        print("proret_vigentes.tsv está em dia com a página." if igual else
              "proret_vigentes.tsv difere da página: rode sem --check e confira o diff.")
        sys.exit(0 if igual else 1)
    a.saida.write_text(novo, encoding="utf-8")
    print(f"{len(linhas)} linhas gravadas em {a.saida} (página modificada em {modificado or '?'}).")


if __name__ == "__main__":
    main()
