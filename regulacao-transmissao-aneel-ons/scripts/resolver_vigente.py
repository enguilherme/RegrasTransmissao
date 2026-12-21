#!/usr/bin/env python3
"""Resolve qual(is) documento(s) dos Procedimentos de Rede do ONS está(ão) vigente(s).

Lê references/pr_vigentes.tsv (instantâneo da página "Vigentes" do ONS) e, para cada
par (submódulo, tipo de documento), escolhe a revisão com a maior data de vigência
que já começou na data de referência. Revisões com vigência futura saem como
"programada"; revisões superadas que ainda aparecem na página saem como "superada".

Uso:
  python3 resolver_vigente.py 6.7            # um submódulo
  python3 resolver_vigente.py 2.11 9.2       # vários
  python3 resolver_vigente.py 7 --data 2026-12-01   # módulo inteiro, em outra data
  python3 resolver_vigente.py --busca proteção      # procura no título
"""
import argparse
import csv
import datetime as dt
import pathlib
import re
import sys
import unicodedata

TSV = pathlib.Path(__file__).resolve().parent.parent / "references" / "pr_vigentes.tsv"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def parse_date(s: str) -> dt.date:
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", s)
    if not m:
        raise ValueError(s)
    d, mth, y = map(int, m.groups())
    return dt.date(y, mth, d)


def load():
    with open(TSV, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def matches(sub: str, query: str) -> bool:
    return sub == query or sub.startswith(query + ".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("submodulos", nargs="*", help="ex.: 6.7, 2.11, 9 (módulo inteiro)")
    ap.add_argument("--data", help="data de referência AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--busca", help="texto a procurar no título do submódulo")
    a = ap.parse_args()
    ref = dt.date.fromisoformat(a.data) if a.data else dt.date.today()
    rows = load()
    if a.busca:
        q = norm(a.busca)
        rows = [r for r in rows if q in norm(r["titulo"])]
    if a.submodulos:
        rows = [r for r in rows if any(matches(r["sub"], s) for s in a.submodulos)]
    if not rows:
        print("Nenhum submódulo encontrado no índice. Confira a página Vigentes do ONS.")
        sys.exit(1)

    groups = {}
    for r in rows:
        groups.setdefault((r["sub"], r["tipo"]), []).append(r)

    def key(k):
        return tuple(int(x) for x in k[0].split(".")), k[1]

    print(f"Data de referência: {ref.isoformat()}  (índice: {TSV.name})\n")
    for k in sorted(groups, key=key):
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
            print(f"SM {d['sub']} — {d['titulo']}\n  {d['tipo']} ({d['tipo_nome']}) | rev. {d['rev']} | "
                  f"vigência {d['vigencia']} | {status}\n  {d['url']}\n")


if __name__ == "__main__":
    main()
