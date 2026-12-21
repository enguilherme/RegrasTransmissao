#!/usr/bin/env python3
"""Resolve qual(is) documento(s) dos Procedimentos de Rede do ONS está(ão) vigente(s).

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
"""
import argparse
import csv
import datetime as dt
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


def aviso_instantaneo(instantaneo, hoje: dt.date) -> str:
    """Linha sobre a idade do índice; começa com "ATENÇÃO" quando é preciso conferir a página."""
    if instantaneo is None:
        return (f"ATENÇÃO: o índice não informa a data do instantâneo. Confira a página "
                f"Vigentes antes de citar: {PAGINA_VIGENTES}")
    dias = (hoje - instantaneo).days
    base = f"Índice: instantâneo de {instantaneo:%d/%m/%Y} (há {dias} {'dia' if dias == 1 else 'dias'})."
    if dias > VALIDADE_DIAS:
        return (f"ATENÇÃO: {base} Passou de {VALIDADE_DIAS} dias: confira na página Vigentes "
                f"se há revisão nova antes de citar: {PAGINA_VIGENTES}")
    return base


def data_iso(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"data inválida: {s!r}; use o formato AAAA-MM-DD, ex.: 2026-12-01")


def main():
    if hasattr(signal, "SIGPIPE"):  # saída cortada (ex.: | head) não vira traceback
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    ap = argparse.ArgumentParser(description="Escolhe a revisão vigente dos Procedimentos de Rede do ONS.")
    ap.add_argument("submodulos", nargs="*", help="ex.: 6.7, 2.11, 9 (módulo inteiro)")
    ap.add_argument("--data", type=data_iso, help="data de referência AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--busca", help="texto a procurar no título do submódulo")
    a = ap.parse_args()
    hoje = dt.date.today()
    ref = a.data or hoje
    rows, instantaneo = load()

    if a.busca:
        q = norm(a.busca)
        rows = [r for r in rows if q in norm(r["titulo"])]
    if a.submodulos:
        rows = [r for r in rows if any(matches(r["sub"], s) for s in a.submodulos)]

    print(f"Data de referência: {ref.isoformat()}")
    print(aviso_instantaneo(instantaneo, hoje))
    if instantaneo and ref > instantaneo:
        print("Revisões publicadas depois do instantâneo não aparecem aqui.")
    print()

    if not rows:
        print("Nenhum submódulo encontrado no índice. Os submódulos 5.11 a 5.15 ficam no MPO; "
              f"para os demais, confira a página Vigentes do ONS: {PAGINA_VIGENTES}")
        sys.exit(1)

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
            print(f"SM {d['sub']} — {d['titulo']}\n  {d['tipo']} ({d['tipo_nome']}) | rev. {d['rev']} | "
                  f"vigência {d['vigencia']} | {status}\n  {d['url']}\n")


if __name__ == "__main__":
    main()
