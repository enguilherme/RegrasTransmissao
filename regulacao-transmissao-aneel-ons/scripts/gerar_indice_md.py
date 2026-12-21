#!/usr/bin/env python3
"""Gera a lista de submódulos de references/ons-procedimentos-de-rede.md a partir do TSV.

O TSV (references/pr_vigentes.tsv) é a única fonte de revisão, vigência e link. Este
script reescreve no .md apenas:
  - a data em "Instantâneo levantado em **dd/mm/aaaa**", tirada da linha
    "# instantaneo: AAAA-MM-DD" do TSV;
  - o trecho entre os marcadores INICIO/FIM, com submódulo, título e tipos de documento.
O texto explicativo fora dos marcadores é editado à mão.

Uso:
  python3 scripts/gerar_indice_md.py           # atualiza o .md
  python3 scripts/gerar_indice_md.py --check   # só confere; sai com código 1 se estiver desatualizado
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # funciona de qualquer diretório
from resolver_vigente import TSV, load, sub_key  # noqa: E402

MD = TSV.parent / "ons-procedimentos-de-rede.md"
INICIO = "<!-- INICIO: lista gerada por scripts/gerar_indice_md.py a partir de pr_vigentes.tsv. Não edite à mão. -->"
FIM = "<!-- FIM da lista gerada -->"

MODULOS = {
    1: "Relacionamento com Agentes",
    2: "Critérios e Requisitos",
    3: "Planejamento da Operação",
    4: "Programação da Operação",
    5: "Operação do Sistema",
    6: "Avaliação da Operação",
    7: "Integração de Instalações",
    8: "Administração dos Contratos e Contabilização Financeira",
    9: "Indicadores",
}


def gerar_lista(rows) -> str:
    subs = {}
    for r in rows:
        titulo, tipos = subs.setdefault(r["sub"], (r["titulo"], []))
        if r["tipo"] not in tipos:
            tipos.append(r["tipo"])
    partes = []
    modulo_atual = None
    for sub in sorted(subs, key=sub_key):
        modulo = sub_key(sub)[0]
        if modulo != modulo_atual:
            if modulo not in MODULOS:
                sys.exit(f"Módulo {modulo} sem nome em MODULOS: acrescente-o em {pathlib.Path(__file__).name}")
            partes.append(f"\n### Módulo {modulo} — {MODULOS[modulo]}\n")
            if modulo == 5:
                partes.append("Os submódulos 5.11 a 5.15 estão no MPO (ver `ons-mpo.md`).\n")
            modulo_atual = modulo
        titulo, tipos = subs[sub]
        partes.append(f"- **{sub}** — {titulo} · {', '.join(sorted(tipos))}")
    return "\n".join(partes).strip("\n")


def gerar_md(texto: str, rows, instantaneo) -> str:
    if INICIO not in texto or FIM not in texto:
        sys.exit(f"Marcadores INICIO/FIM não encontrados em {MD.name}")
    antes, resto = texto.split(INICIO, 1)
    _, depois = resto.split(FIM, 1)
    if instantaneo is None:
        sys.exit("O TSV não tem a linha '# instantaneo: AAAA-MM-DD'")
    antes = re.sub(r"Instantâneo levantado em \*\*\d{2}/\d{2}/\d{4}\*\*",
                   f"Instantâneo levantado em **{instantaneo:%d/%m/%Y}**", antes)
    return f"{antes}{INICIO}\n{gerar_lista(rows)}\n{FIM}{depois}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="só confere se o .md está em dia com o TSV")
    a = ap.parse_args()
    rows, instantaneo = load()
    atual = MD.read_text(encoding="utf-8")
    novo = gerar_md(atual, rows, instantaneo)
    if a.check:
        if novo != atual:
            print(f"{MD.name} está desatualizado em relação a {TSV.name}: rode scripts/gerar_indice_md.py")
            sys.exit(1)
        print(f"{MD.name} está em dia com {TSV.name}.")
        return
    if novo == atual:
        print(f"{MD.name} já estava em dia.")
    else:
        MD.write_text(novo, encoding="utf-8")
        print(f"{MD.name} atualizado.")


if __name__ == "__main__":
    main()
