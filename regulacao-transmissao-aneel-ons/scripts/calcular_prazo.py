#!/usr/bin/env python3
"""Conta prazos em dias corridos e em dias úteis, com os feriados nacionais do Brasil.

Serve para quando um documento fixa um prazo em dias ("90 dias", "5 dias úteis") e é
preciso saber em que data ele vence, ou quantos dias há entre duas datas. Quando o
documento não diz se os dias são úteis ou corridos, o script mostra as duas contagens
para a resposta apontar a diferença em vez de presumir.

Regra padrão de contagem: exclui o dia do início e inclui o do vencimento (use
--incluir-inicio se o documento mandar contar o próprio dia). A regra de contagem e a
eventual prorrogação para o próximo dia útil vêm do documento que fixa o prazo.

Dias não úteis: sábados, domingos e feriados nacionais (Confraternização Universal,
Sexta-feira Santa, Tiradentes, Dia do Trabalho, Independência, Nossa Senhora Aparecida,
Finados, Proclamação da República, Consciência Negra a partir de 2024 e Natal).
Pontos facultativos federais (Carnaval, Quarta-feira de Cinzas e Corpus Christi) só
entram com --pontos-facultativos. Feriados estaduais e municipais: --feriado AAAA-MM-DD.

Uso:
  python3 scripts/calcular_prazo.py 2026-12-21 90             # vencimento em dias corridos e úteis
  python3 scripts/calcular_prazo.py 2026-12-21 5 --uteis      # só dias úteis
  python3 scripts/calcular_prazo.py 2026-12-21 --ate 2027-01-31   # dias entre duas datas
  python3 scripts/calcular_prazo.py --feriados 2027           # lista os feriados do ano
"""
import argparse
import datetime as dt
import sys

DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
               "sexta-feira", "sábado", "domingo"]

FIXOS = [
    (1, 1, "Confraternização Universal"),
    (4, 21, "Tiradentes"),
    (5, 1, "Dia do Trabalho"),
    (9, 7, "Independência do Brasil"),
    (10, 12, "Nossa Senhora Aparecida"),
    (11, 2, "Finados"),
    (11, 15, "Proclamação da República"),
    (12, 25, "Natal"),
]


def pascoa(ano: int) -> dt.date:
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher, calendário gregoriano)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mes = (h + m - 7 * n + 114) // 31
    dia = (h + m - 7 * n + 114) % 31 + 1
    return dt.date(ano, mes, dia)


def feriados(ano: int, pontos_facultativos: bool = False) -> dict:
    """Datas não úteis do ano (além de fins de semana), com o nome."""
    r = {dt.date(ano, m, d): nome for m, d, nome in FIXOS}
    if ano >= 2024:
        r[dt.date(ano, 11, 20)] = "Dia Nacional de Zumbi e da Consciência Negra"
    p = pascoa(ano)
    r[p - dt.timedelta(days=2)] = "Sexta-feira Santa"
    if pontos_facultativos:
        r[p - dt.timedelta(days=48)] = "Carnaval (ponto facultativo)"
        r[p - dt.timedelta(days=47)] = "Carnaval (ponto facultativo)"
        r[p - dt.timedelta(days=46)] = "Quarta-feira de Cinzas (ponto facultativo)"
        r[p + dt.timedelta(days=60)] = "Corpus Christi (ponto facultativo)"
    return dict(sorted(r.items()))


class Calendario:
    def __init__(self, pontos_facultativos=False, extras=()):
        self.pf = pontos_facultativos
        self.extras = {d: "feriado informado" for d in extras}
        self._cache = {}

    def nao_util(self, d: dt.date):
        """Motivo de d não ser dia útil, ou None se for útil."""
        if d.weekday() >= 5:
            return DIAS_SEMANA[d.weekday()]
        if d.year not in self._cache:
            self._cache[d.year] = feriados(d.year, self.pf)
        return self._cache[d.year].get(d) or self.extras.get(d)

    def proximo_util(self, d: dt.date) -> dt.date:
        while self.nao_util(d):
            d += dt.timedelta(days=1)
        return d


def fmt(d: dt.date) -> str:
    return f"{d:%d/%m/%Y} ({DIAS_SEMANA[d.weekday()]})"


def vencimento_corridos(inicio: dt.date, dias: int, incluir_inicio: bool) -> dt.date:
    return inicio + dt.timedelta(days=dias - 1 if incluir_inicio else dias)


def vencimento_uteis(inicio: dt.date, dias: int, incluir_inicio: bool, cal: Calendario) -> dt.date:
    d = inicio if incluir_inicio else inicio + dt.timedelta(days=1)
    contados = 0
    while True:
        if not cal.nao_util(d):
            contados += 1
            if contados == dias:
                return d
        d += dt.timedelta(days=1)


def feriados_no_periodo(a: dt.date, b: dt.date, cal: Calendario):
    """Feriados (não fins de semana) entre a e b, inclusive."""
    d, r = a, []
    while d <= b:
        motivo = cal.nao_util(d)
        if motivo and d.weekday() < 5:
            r.append((d, motivo))
        d += dt.timedelta(days=1)
    return r


def data(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"data inválida: {s!r}; use AAAA-MM-DD")


def main():
    ap = argparse.ArgumentParser(description="Conta prazos em dias corridos e úteis (feriados nacionais do Brasil).")
    ap.add_argument("inicio", nargs="?", type=data, help="data de início AAAA-MM-DD (ex.: data da ciência)")
    ap.add_argument("dias", nargs="?", type=int, help="prazo em dias")
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--uteis", action="store_true", help="só a contagem em dias úteis")
    modo.add_argument("--corridos", action="store_true", help="só a contagem em dias corridos")
    ap.add_argument("--ate", type=data, help="em vez de um prazo, conta os dias entre o início e esta data")
    ap.add_argument("--incluir-inicio", action="store_true", help="conta o próprio dia do início")
    ap.add_argument("--pontos-facultativos", action="store_true",
                    help="trata Carnaval, Quarta-feira de Cinzas e Corpus Christi como não úteis")
    ap.add_argument("--feriado", type=data, action="append", default=[],
                    help="feriado estadual ou municipal (pode repetir)")
    ap.add_argument("--feriados", type=int, metavar="ANO", help="lista os feriados nacionais do ano")
    a = ap.parse_args()
    cal = Calendario(a.pontos_facultativos, a.feriado)

    if a.feriados:
        print(f"Feriados nacionais de {a.feriados}" + (" e pontos facultativos" if a.pontos_facultativos else "") + ":")
        for d, nome in feriados(a.feriados, a.pontos_facultativos).items():
            print(f"  {fmt(d)} — {nome}")
        return
    if not a.inicio:
        ap.error("informe a data de início")

    regra = "o dia do início entra na contagem" if a.incluir_inicio else "o dia do início é excluído da contagem"
    print(f"Início: {fmt(a.inicio)} — {regra}")
    if a.ate:
        if a.ate < a.inicio:
            ap.error("--ate deve ser posterior ao início")
        primeiro = a.inicio if a.incluir_inicio else a.inicio + dt.timedelta(days=1)
        corridos = (a.ate - primeiro).days + 1
        uteis = sum(1 for i in range(corridos) if not cal.nao_util(primeiro + dt.timedelta(days=i)))
        print(f"Até: {fmt(a.ate)}")
        print(f"- Dias corridos: {corridos}")
        print(f"- Dias úteis: {uteis}")
        fim_periodo = a.ate
    else:
        if a.dias is None or a.dias <= 0:
            ap.error("informe o prazo em dias (número positivo) ou use --ate")
        print(f"Prazo: {a.dias} dias")
        fim_periodo = a.inicio
        if not a.uteis:
            v = vencimento_corridos(a.inicio, a.dias, a.incluir_inicio)
            linha = f"- Em dias corridos: vence em {fmt(v)}."
            motivo = cal.nao_util(v)
            if motivo:
                linha += (f" Cai em dia não útil ({motivo}); se o documento prorrogar para o próximo dia útil, "
                          f"vai para {fmt(cal.proximo_util(v))}.")
            print(linha)
            fim_periodo = max(fim_periodo, v)
        if not a.corridos:
            v = vencimento_uteis(a.inicio, a.dias, a.incluir_inicio, cal)
            print(f"- Em dias úteis: vence em {fmt(v)}.")
            fim_periodo = max(fim_periodo, v)

    lista = feriados_no_periodo(a.inicio, fim_periodo, cal)
    if lista:
        print("Feriados no período: " + "; ".join(f"{d:%d/%m/%Y} {nome}" for d, nome in lista))
    extras = " e pontos facultativos" if a.pontos_facultativos else ""
    extras += " e feriados informados" if a.feriado else ""
    print(f"Não úteis considerados: sábados, domingos, feriados nacionais{extras}. "
          "Feriados estaduais ou municipais só entram com --feriado.")
    print("A regra de contagem (dias úteis ou corridos, dia do início, prorrogação) vem do documento que fixa o prazo; "
          "se ele não disser, aponte a ambiguidade.")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
