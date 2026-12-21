"""Testes das calculadoras (calcular_pv.py e calcular_prazo.py) e das opções --tema, --status e --vigentes.

Os fatores usados aqui são fictícios, escolhidos só para conferir a aritmética.
Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s tests -v
"""
import datetime as dt
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "regulacao-transmissao-aneel-ons" / "scripts"


def modulo(nome):
    spec = importlib.util.spec_from_file_location(nome, SCRIPTS / f"{nome}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pv = modulo("calcular_pv")
prazo = modulo("calcular_prazo")


def rodar(script, *args, entrada=None):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], input=entrada,
                          capture_output=True, text=True, encoding="utf-8")


def pv_json(*args):
    r = rodar("calcular_pv.py", *args, "--json")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


BASE = ["--pb", "100000", "--mes", "2026-11", "--fonte", "EXEMPLO FICTÍCIO"]


class TestePV(unittest.TestCase):
    # PB 100.000 em novembro (30 dias): valor por minuto = 100000 / 43200

    def test_faixas_por_evento(self):
        d = pv_json(*BASE, "--fator", "outros=5@300,2", "--evento", "outros,360")
        self.assertEqual(d["eventos"][0]["minutos_ponderados"], "1620")  # 5*300 + 2*60
        self.assertEqual(d["pv_mes"], "3750.00")

    def test_fator_unico_e_periodo(self):
        d = pv_json(*BASE, "--fator", "programado=1", "--evento", "programado,2026-11-03T08:00,2026-11-03T10:00")
        self.assertEqual(d["eventos"][0]["minutos"], "120")
        self.assertEqual(d["pv_mes"], "277.78")

    def test_acumulo_no_mes(self):
        d = pv_json(*BASE, "--fator", "outros=5@300,2", "--acumulo", "outros=mes",
                    "--evento", "outros,200", "--evento", "outros,200")
        self.assertEqual([e["minutos_ponderados"] for e in d["eventos"]], ["1000", "700"])  # 2º: 100*5 + 100*2

    def test_acumulo_por_evento_nao_soma(self):
        d = pv_json(*BASE, "--fator", "outros=5@300,2", "--evento", "outros,200", "--evento", "outros,200")
        self.assertEqual([e["minutos_ponderados"] for e in d["eventos"]], ["1000", "1000"])

    def test_acumulo_no_mes_segue_ordem_cronologica(self):
        d = pv_json(*BASE, "--fator", "outros=5@300,2", "--acumulo", "outros=mes",
                    "--evento", "outros,2026-11-20T00:00,2026-11-20T03:20,id=TARDE",
                    "--evento", "outros,2026-11-05T00:00,2026-11-05T03:20,id=CEDO")
        por_id = {e["id"]: e["minutos_ponderados"] for e in d["eventos"]}
        self.assertEqual(por_id, {"CEDO": "1000", "TARDE": "700"})

    def test_fator_de_reducao(self):
        d = pv_json(*BASE, "--fator", "restricao=2", "--evento", "restricao,600,reducao=0.25")
        # 2*600 = 1200 ponderados; 1200 * 0,25 * 100000/43200 = 694,44
        self.assertEqual(d["pv_mes"], "694.44")

    def test_evento_na_virada_do_mes(self):
        d = pv_json(*BASE, "--fator", "outros=1", "--evento", "outros,2026-11-30T22:00,2026-12-01T03:00")
        self.assertEqual(d["eventos"][0]["minutos"], "120")
        self.assertTrue(any("virada do mês" in a for a in d["avisos"]))

    def test_teto(self):
        d = pv_json(*BASE, "--fator", "outros=5", "--evento", "outros,30000", "--teto", "0.5")
        self.assertEqual(d["teto"], "50000.00")
        self.assertEqual(d["pv_mes"], "50000.00")

    def test_evento_excluido_nao_entra(self):
        entrada = {
            "mes_apuracao": "2026-11", "pagamento_base": 100000,
            "parametros": {"fonte": "EXEMPLO FICTÍCIO", "fatores": {"programado": {"faixas": [{"k": 1}]}}},
            "eventos": [{"id": "A", "tipo": "programado", "duracao_min": 120},
                        {"id": "B", "tipo": "programado", "duracao_min": 999, "excluido": True,
                         "motivo_exclusao": "teste"}],
        }
        r = rodar("calcular_pv.py", "-", "--json", entrada=json.dumps(entrada))
        d = json.loads(r.stdout)
        self.assertEqual(d["pv_mes"], "277.78")
        self.assertTrue(d["eventos"][1]["excluido"])
        md = rodar("calcular_pv.py", "-", entrada=json.dumps(entrada)).stdout
        self.assertIn("B (programado, 999 min): teste", md)

    def test_json_e_linha_de_comando_dao_o_mesmo(self):
        entrada = {
            "mes_apuracao": "2026-11", "pagamento_base": 100000,
            "parametros": {"fonte": "EXEMPLO FICTÍCIO",
                           "fatores": {"outros": {"faixas": [{"ate_min": 300, "k": 5}, {"k": 2}]}}},
            "eventos": [{"tipo": "outros", "duracao_min": 360}],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(entrada, f)
        try:
            d = json.loads(rodar("calcular_pv.py", f.name, "--json").stdout)
        finally:
            pathlib.Path(f.name).unlink()
        self.assertEqual(d["pv_mes"], "3750.00")

    def test_memoria_tem_premissas_e_fonte(self):
        md = rodar("calcular_pv.py", *BASE, "--fator", "outros=5@300,2", "--evento", "outros,360").stdout
        for trecho in ("## Premissas", "EXEMPLO FICTÍCIO", "## Fórmula aplicada", "5 × 300 + 2 × 60",
                       "R$ 3.750,00", "**PV do mês: R$ 3.750,00**"):
            self.assertIn(trecho, md)

    def test_recusa_sem_fonte(self):
        r = rodar("calcular_pv.py", "--pb", "100000", "--mes", "2026-11", "--fator", "outros=5",
                  "--evento", "outros,10")
        self.assertEqual(r.returncode, 2)
        self.assertIn("fonte", r.stderr)

    def test_recusa_fonte_de_modelo_nao_preenchida(self):
        for fonte in ("RSTE, Módulo 4, rev. __, item __", "item <n>"):
            r = rodar("calcular_pv.py", "--pb", "1", "--mes", "2026-11", "--fator", "x=1",
                      "--evento", "x,1", "--fonte", fonte)
            self.assertEqual(r.returncode, 2, fonte)

    def test_recusa_fonte_de_fator_ou_teto_nao_preenchida(self):
        base = {"mes_apuracao": "2026-11", "pagamento_base": 1, "eventos": [{"tipo": "x", "duracao_min": 1}]}
        for par in ({"fonte": "ok", "fatores": {"x": {"faixas": [{"k": 1}], "fonte": "item __"}}},
                    {"fonte": "ok", "fatores": {"x": {"faixas": [{"k": 1}]}},
                     "teto": {"fracao_pb": 0.5, "fonte": "item <n>"}}):
            r = rodar("calcular_pv.py", "-", entrada=json.dumps({**base, "parametros": par}))
            self.assertEqual(r.returncode, 2, par)

    def test_modelo_e_json_valido_e_nao_calcula_sem_preencher(self):
        modelo = rodar("calcular_pv.py", "--modelo").stdout
        json.loads(modelo)
        r = rodar("calcular_pv.py", "-", entrada=modelo)
        self.assertEqual(r.returncode, 2)

    def test_erros_de_entrada(self):
        casos = [
            (["--fator", "outros=5", "--evento", "programado,10"], "sem fatores"),
            (["--fator", "outros=5@300", "--evento", "outros,10"], "última faixa"),
            (["--fator", "outros=5@300,4@200,2", "--evento", "outros,10"], "crescentes"),
            (["--fator", "outros=5", "--evento", "outros,10,reducao=1.5"], "fator_reducao"),
            (["--fator", "outros=5", "--evento", "outros,2026-10-01T00:00,2026-10-02T00:00"], "fora do mês"),
        ]
        for args, trecho in casos:
            r = rodar("calcular_pv.py", *BASE, *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(trecho, r.stderr, args)

    def test_repartir(self):
        faixas = [(Decimal(300), Decimal(5)), (None, Decimal(2))]
        self.assertEqual(pv.repartir(Decimal(360), faixas), [(Decimal(5), Decimal(300)), (Decimal(2), Decimal(60))])
        self.assertEqual(pv.repartir(Decimal(100), faixas, Decimal(250)),
                         [(Decimal(5), Decimal(50)), (Decimal(2), Decimal(50))])
        self.assertEqual(pv.repartir(Decimal(10), faixas, Decimal(400)), [(Decimal(2), Decimal(10))])

    def test_formato_brasileiro(self):
        self.assertEqual(pv.brl(Decimal("1234567.891")), "R$ 1.234.567,89")
        self.assertEqual(pv.num(Decimal("1620")), "1.620")
        self.assertEqual(pv.num(Decimal("2.5")), "2,5")


class TestePrazo(unittest.TestCase):
    cal = prazo.Calendario()

    def test_pascoa(self):
        for ano, dia in [(2024, "2024-03-31"), (2025, "2025-04-20"), (2026, "2026-04-05"), (2027, "2027-03-28")]:
            self.assertEqual(prazo.pascoa(ano).isoformat(), dia)

    def test_feriados(self):
        f2026 = prazo.feriados(2026)
        self.assertIn(dt.date(2026, 4, 3), f2026)  # Sexta-feira Santa
        self.assertIn(dt.date(2026, 11, 20), f2026)
        self.assertNotIn(dt.date(2023, 11, 20), prazo.feriados(2023))
        self.assertNotIn(dt.date(2026, 2, 16), f2026)  # Carnaval só com pontos facultativos
        self.assertIn(dt.date(2026, 2, 16), prazo.feriados(2026, pontos_facultativos=True))

    def test_dias_uteis_pulam_natal_e_fim_de_semana(self):
        v = prazo.vencimento_uteis(dt.date(2026, 12, 21), 5, False, self.cal)
        self.assertEqual(v, dt.date(2026, 12, 29))

    def test_dias_corridos(self):
        self.assertEqual(prazo.vencimento_corridos(dt.date(2026, 12, 21), 90, False), dt.date(2027, 3, 21))
        self.assertEqual(prazo.vencimento_corridos(dt.date(2026, 12, 21), 90, True), dt.date(2027, 3, 20))
        self.assertEqual(self.cal.proximo_util(dt.date(2027, 3, 21)), dt.date(2027, 3, 22))

    def test_incluir_inicio_em_dias_uteis(self):
        self.assertEqual(prazo.vencimento_uteis(dt.date(2026, 12, 21), 1, True, self.cal), dt.date(2026, 12, 21))

    def test_feriado_informado(self):
        cal = prazo.Calendario(extras=[dt.date(2026, 12, 22)])
        self.assertEqual(prazo.vencimento_uteis(dt.date(2026, 12, 21), 1, False, cal), dt.date(2026, 12, 23))

    def test_linha_de_comando(self):
        out = rodar("calcular_prazo.py", "2026-12-21", "90").stdout
        self.assertIn("Em dias corridos: vence em 21/03/2027 (domingo)", out)
        self.assertIn("22/03/2027 (segunda-feira)", out)
        self.assertIn("Em dias úteis: vence em", out)
        self.assertIn("25/12/2026 Natal", out)

    def test_entre_datas(self):
        out = rodar("calcular_prazo.py", "2026-12-21", "--ate", "2027-01-31").stdout
        self.assertIn("Dias corridos: 41", out)
        self.assertIn("Dias úteis: 27", out)

    def test_data_invalida(self):
        r = rodar("calcular_prazo.py", "21/12/2026", "10")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)


class TesteResolverNovasOpcoes(unittest.TestCase):
    def test_tema(self):
        out = rodar("resolver_vigente.py", "--tema", "parcela variavel").stdout
        self.assertIn("Tema: Parcela Variável", out)
        self.assertIn("SM 6.7 —", out)
        self.assertIn("SM 8.3 —", out)
        self.assertNotIn("superada", out)

    def test_tema_inexistente(self):
        self.assertEqual(rodar("resolver_vigente.py", "--tema", "xyzabc").returncode, 1)

    def test_vigentes_esconde_superadas(self):
        out = rodar("resolver_vigente.py", "1.2", "--data", "2026-12-21", "--vigentes").stdout
        self.assertIn("rev. 2026.06", out)
        self.assertNotIn("rev. 2025.02", out)

    def test_status_lista_todos_os_indices(self):
        out = rodar("resolver_vigente.py", "--status").stdout
        for nome in ("pr_vigentes.tsv", "aneel-rste.md", "ons-mpo.md", "ons-referencias.md"):
            self.assertIn(nome, out)
        self.assertNotIn("não informa a data", out)


if __name__ == "__main__":
    unittest.main()
