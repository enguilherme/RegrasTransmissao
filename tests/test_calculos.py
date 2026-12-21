"""Testes das calculadoras (calcular_pv.py e calcular_prazo.py) e das opções --tema, --status e --vigentes.

No modo próprio, os fatores são fictícios, escolhidos só para conferir a aritmética; no modo RSTE
(TestePVRSTE), são os do Anexo I da Seção 4.3 do Módulo 4, rev02, com os resultados conferidos à mão.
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
indicador = modulo("calcular_indicador")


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


RSTE = ["--rste", "LT-500kV", "--pb", "850000", "--mes", "2026-11"]


class TestePVRSTE(unittest.TestCase):
    """Modo --rste: fatores do Anexo I e regras da Seção 4.3 do Módulo 4 (rev. 2)."""
    # PB 850.000 em novembro: valor por minuto = 850000 / 43200

    def test_parametros_do_anexo_i(self):
        p = json.loads((SCRIPTS.parent / "references" / "parametros_pv_rste.json").read_text(encoding="utf-8"))
        self.assertEqual(p["revisao"], "2")
        self.assertEqual(p["vigente_desde"], "2025-10-30")
        f = p["familias"]
        self.assertEqual((f["LT-500kV"]["ko"], f["LT-500kV"]["kp"]), (150, 10))
        self.assertEqual((f["TR-trifasico"]["ko"], f["TR-trifasico"]["kp"]), (50, 5))
        self.assertEqual((f["CSI"]["ko"], f["CSI"]["kp"]), (50, 2.5))
        self.assertEqual((f["BC"]["ko"], f["BC"]["kp"]), (100, 5))
        self.assertEqual((f["CRE"]["ko"], f["CRE"]["kp"]), (150, 7.5))
        for grupo in ("tipos_pvi", "tipos_pvc"):
            for tipo, t in p[grupo].items():
                if not tipo.startswith("_"):
                    self.assertTrue(t["item"] and t["faixas"], tipo)

    def test_caso_do_eval_com_limite_mensal(self):
        d = pv_json(*RSTE, "--evento", "outros,2026-11-10T08:00,2026-11-10T14:30",
                    "--evento", "programado,2026-11-18T07:00,2026-11-18T15:00")
        self.assertEqual([e["minutos_ponderados"] for e in d["eventos"]], ["45900", "4800"])
        self.assertEqual([e["pv"] for e in d["eventos"]], ["903125.00", "94444.44"])
        self.assertEqual(d["soma"], "997569.44")
        self.assertEqual(d["teto"], "425000.00")
        self.assertEqual(d["pv_mes"], "425000.00")
        self.assertEqual(d["saldo_deslocado"], "572569.44")

    def test_tipos_especiais(self):
        casos = {  # tipo, minutos -> minutos equivalentes (Ko 150, Kp 10)
            ("urgencia", 360): "15600",            # 50 × 300 + 10 × 60 (item 4.2.2)
            ("atraso_programado", 40): "950",      # 15 × 30 + 50 × 10 (item 4.2.3)
            ("outros_energizada", 100): "1000",    # Kp (item 4.2.1)
            ("programado_nao_utilizado", 100): "200",  # 20% de Kp (item 4.2.6)
            ("manutencao_20_a_30h", 600): "600",   # Kp = 1 (item 5.3.3)
        }
        for (tipo, minutos), esperado in casos.items():
            d = pv_json(*RSTE, "--evento", f"{tipo},{minutos}")
            self.assertEqual(d["eventos"][0]["minutos_ponderados"], esperado, tipo)

    def test_grupo_continua_as_faixas(self):
        d = pv_json(*RSTE, "--evento", "outros,200,grupo=A", "--evento", "outros,200,grupo=A")
        self.assertEqual([e["minutos_ponderados"] for e in d["eventos"]], ["30000", "16000"])  # 150×100 + 10×100

    def test_pvc_com_adicional(self):
        d = pv_json("--rste", "CONVERSORA", "--pb", "1000000", "--mes", "2026-11",
                    "--evento", "conv_outras,400,reducao=0.5")
        self.assertEqual(d["eventos"][0]["minutos_ponderados"], "11510")  # 300×(0,025+37,5) + 100×(0,025+2,5)
        self.assertEqual(d["pv_mes"], "266435.19")

    def test_limite_doze_meses(self):
        d = pv_json(*RSTE, "--evento", "outros,60", "--soma-pb-12m", "10200000", "--descontos-12m", "2500000")
        self.assertEqual(d["pv_mes"], "50000.00")
        self.assertTrue(d["limite_12_meses_atingido"])

    def test_fatores_proprios_exigem_fonte(self):
        r = rodar("calcular_pv.py", *RSTE, "--kp", "8", "--evento", "outros,60")
        self.assertEqual(r.returncode, 2)
        self.assertIn("fonte_fatores", r.stderr)
        d = pv_json(*RSTE, "--ko", "120", "--kp", "8", "--fonte-fatores", "Contrato fictício", "--evento", "outros,360")
        self.assertEqual(d["eventos"][0]["minutos_ponderados"], "36480")  # 120×300 + 8×60

    def test_memoria_cita_revisao_e_interpretacao(self):
        out = rodar("calcular_pv.py", *RSTE, "--evento", "urgencia,10").stdout
        self.assertIn("REN ANEEL nº 1.137/2025", out)
        self.assertIn("Anexo I", out)
        self.assertIn("Interpretações adotadas", out)
        self.assertIn("Limites b), c) e d)", out)

    def test_familia_desconhecida_e_tipo_invalido(self):
        self.assertEqual(rodar("calcular_pv.py", "--rste", "LT-999", "--pb", "1", "--mes", "2026-11",
                               "--evento", "outros,1").returncode, 2)
        r = rodar("calcular_pv.py", *RSTE, "--evento", "forcado,10")
        self.assertEqual(r.returncode, 2)
        self.assertIn("tipos disponíveis", r.stderr)

    def test_pva(self):
        out = rodar("calcular_pv.py", "--pva", "75", "--pb", "850000", "--mes", "2026-11").stdout
        self.assertIn("PVA total: R$ 850.000,00", out)   # 60 × 25% × 28.333,33 + 15 × 28.333,33
        self.assertIn("18 parcelas iguais de R$ 47.222,22", out)
        out = rodar("calcular_pv.py", "--pva", "120", "--pb", "850000", "--pb-dia", "1000").stdout
        self.assertIn("90 (limite de 90)", out)
        self.assertIn("PVA total: R$ 45.000,00", out)    # 60 × 250 + 30 × 1000

    def test_regras(self):
        out = rodar("calcular_pv.py", "--regras").stdout
        self.assertIn("LT-500kV", out)
        self.assertIn("2.1.4", out)
        out = rodar("calcular_pv.py", "--regras", "LT-500kV").stdout
        self.assertIn("atraso_programado: K = 15 até 30 min; K = 50 acima de 30 min", out)
        self.assertIn("5.1", out)

    def test_modelo_usa_rste(self):
        modelo = json.loads(rodar("calcular_pv.py", "--modelo").stdout)
        modelo["pagamento_base"] = 850000
        modelo.pop("limites_12_meses")
        r = rodar("calcular_pv.py", "-", "--json", entrada=json.dumps(modelo))
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual(d["modo"], "rste")
        self.assertTrue(d["eventos"][3]["excluido"])


def ind_json(*args):
    r = rodar("calcular_indicador.py", *args, "--json")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def csv_rows():
    return modulo("resolver_vigente").load()[0]


class TesteIndicadores(unittest.TestCase):
    def test_padrao_de_frequencia(self):
        d = ind_json("frequencia", "--rste", "LT-500kV", "--mes", "2027-01",
                     "--evento", "2025-12-20,outros",            # fora da janela
                     "--evento", "2026-03-10,outros",            # conta
                     "--evento", "2026-07-02,urgencia",          # conta (4.2.2 não exclui)
                     "--evento", "2026-09-15,atraso_programado",  # não conta (4.2.3)
                     "--evento", "2026-10-01,outros_energizada",  # não conta (4.2.1)
                     "--evento", "2026-11-05,outros,excluido=item 5.1")
        self.assertEqual(d["padrao"], 2)
        self.assertEqual((d["inicio"], d["fim"]), ("2026-01-01", "2026-12-31"))
        self.assertEqual(d["contados"], 2)
        self.assertIn("no limite", d["situacao"])
        self.assertEqual([e["conta"] for e in d["eventos"]], [False, True, True, False, False, False])

    def test_padrao_ultrapassado_e_janela_com_o_mes(self):
        d = ind_json("frequencia", "--rste", "TR-ate345kV", "--mes", "2027-01", "--incluir-mes",
                     "--evento", "2026-01-15,outros", "--evento", "2027-01-10,religamento_nao_atendido",
                     "--evento", "2027-01-20,outros")
        self.assertEqual((d["inicio"], d["fim"]), ("2026-02-01", "2027-01-31"))
        self.assertEqual(d["contados"], 1)
        d = ind_json("frequencia", "--rste", "TR-ate345kV", "--mes", "2027-01",
                     "--evento", "2026-01-15,outros", "--evento", "2026-06-01,outros")
        self.assertIn("ULTRAPASSOU", d["situacao"])

    def test_familia_sem_padrao_e_padrao_proprio(self):
        d = ind_json("frequencia", "--rste", "MG", "--mes", "2027-01", "--evento", "2026-05-01,outros")
        self.assertIn("não possui", d["situacao"])
        r = rodar("calcular_indicador.py", "frequencia", "--padrao", "4", "--mes", "2027-01")
        self.assertEqual(r.returncode, 2)
        d = ind_json("frequencia", "--padrao", "4", "--fonte", "Contrato fictício", "--mes", "2027-01")
        self.assertEqual(d["padrao"], 4)

    def test_conversora(self):
        d = ind_json("conversora", "--ano", "2026", "--pnom", "3150",
                     "--indisponibilidade", "E1=120@3150+60@1575", "--indisponibilidade", "E2=600@787.5")
        self.assertEqual([x["dei"] for x in d["indisponibilidades"]], ["150", "150"])  # 120 + 30; 150
        self.assertEqual(d["minutos"], "525600")
        self.assertEqual(d["disp"], "99.942922")  # 100 × (1 − 300 / 525600)
        d = ind_json("conversora", "--ano", "2028", "--pnom", "100", "--indisponibilidade", "1440@100")
        self.assertEqual(d["dias"], 366)
        r = rodar("calcular_indicador.py", "conversora", "--pnom", "100", "--indisponibilidade", "10@200")
        self.assertEqual(r.returncode, 2)

    def test_formula(self):
        d = ind_json("formula", "--expr", "100 * (1 - sum(HI) / HP)", "--var", "HI=12.5;3.25",
                     "--var", "HP=8760", "--fonte", "EXEMPLO FICTÍCIO")
        self.assertEqual(d["resultado"], "99.820205")
        d = ind_json("formula", "--expr", "max(X) - min(X) + len(X) + abs(-2) ** 2", "--var", "X=1;5;3",
                     "--fonte", "EXEMPLO FICTÍCIO")
        self.assertEqual(d["resultado"], "11")

    def test_formula_recusa(self):
        casos = [
            (["--expr", "A"], "--fonte"),
            (["--expr", "A", "--var", "A=1", "--fonte", "item …"], "--fonte"),
            (["--expr", "__import__('os').getcwd()", "--fonte", "X"], "não permitido"),
            (["--expr", "A.real", "--var", "A=1", "--fonte", "X"], "não permitido"),
            (["--expr", "A / B", "--var", "A=1", "--var", "B=0", "--fonte", "X"], "divisão por zero"),
            (["--expr", "A + B", "--var", "A=1", "--fonte", "X"], "sem valor"),
            (["--expr", "X * 2", "--var", "X=1;2", "--fonte", "X"], "sum()"),
            (["--expr", "2 ** 1000", "--fonte", "X"], "expoente"),
        ]
        for args, trecho in casos:
            r = rodar("calcular_indicador.py", "formula", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(trecho, r.stderr, args)

    def test_sm92_definicoes(self):
        q = json.loads((SCRIPTS.parent / "references" / "indicadores_sm92.json").read_text(encoding="utf-8"))
        self.assertEqual((q["tipo"], q["revisao"], q["vigente_desde"]), ("IN", "2020.12", "2021-01-01"))
        rev_indice = [r["rev"] for r in csv_rows() if r["sub"] == "9.2" and r["tipo"] == "IN"]
        self.assertIn(q["revisao"], rev_indice)
        i = q["indicadores"]
        self.assertEqual((i["TDFFLT"]["item"], i["TDFFLT"]["equacao"], i["TDFFLT"]["forma"]), ("2.6.2.1", "Eq. 6", "taxa_ext"))
        self.assertEqual((i["DISPLT"]["item"], i["DISPLT"]["forma"]), ("3.3.2.1", "razao_ext"))
        self.assertEqual(i["TMRLT"]["equacao"], "Eq. 25")
        for cod, d in i.items():
            self.assertIn(d["forma"], q["formas"], cod)
            self.assertIn(d["numerador"], d["variaveis"], cod)
            self.assertIn(d["denominador"], d["variaveis"], cod)

    def test_sm92_tdfflt(self):
        d = ind_json("sm92", "TDFFLT", "--ano", "2026",
                     "--elemento", "C1:NDF=2,HD=8700,ext=180", "--elemento", "C2:NDF=1,HD=8650,ext=95")
        self.assertEqual(d["soma_den"], "23877.5")       # 1,8 × 8700 + 0,95 × 8650
        self.assertEqual(d["resultado"], "1.100618")     # 3 ÷ 23877,5 × 8760
        self.assertIn("item 2.6.2.1 (Eq. 6)", d["fonte"])

    def test_sm92_ponderacoes_e_ano_bissexto(self):
        d = ind_json("sm92", "DISPCS", "--ano", "2026",
                     "--elemento", "CS1:HD=8000,P=100", "--elemento", "CS2:HD=8760,P=300")
        self.assertEqual(d["resultado"], "97.83105")     # (100×8000 + 300×8760) ÷ (400 × 8760) × 100
        d = ind_json("sm92", "DISPLT", "--ano", "2028", "--elemento", "C1:HD=8700,ext=200",
                     "--elemento", "C2:HD=8784,HP=8784,ext=100")
        self.assertEqual(d["resultado"], "99.362477")    # HP padrão de 8.784 h em 2028
        d = ind_json("sm92", "TDFTR", "--ano", "2028", "--elemento", "NDF=1,HX=4392")
        self.assertEqual(d["fator"], "8784")
        self.assertEqual(d["resultado"], "2")
        d = ind_json("sm92", "TMRTR", "--elemento", "T1:HIR=30,NDF=2", "--elemento", "T2:HIR=10,NDF=2")
        self.assertEqual(d["resultado"], "10")

    def test_sm92_erros(self):
        casos = [
            (["XYZ", "--elemento", "HD=1"], "desconhecido"),
            (["DISPF", "--elemento", "F1:HD=10"], "faltam HP"),
            (["DISPF", "--elemento", "F1:HD=10,HP=20,XX=1"], "não usada"),
            (["DISPF", "--elemento", "F1:HD=-1,HP=20"], "negativo"),
            (["DMDFF", "--elemento", "F1:HDF=3,NDF=0"], "soma zero"),
            (["DISPF"], "--elemento"),
        ]
        for args, trecho in casos:
            r = rodar("calcular_indicador.py", "sm92", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(trecho, r.stderr, args)
        self.assertIn("TDFFLT", rodar("calcular_indicador.py", "sm92", "--lista").stdout)

    def test_memoria_cita_itens(self):
        out = rodar("calcular_indicador.py", "frequencia", "--rste", "LT-230kV", "--mes", "2027-01",
                    "--evento", "2026-02-01,urgencia").stdout
        self.assertIn("item 2.1.3", out)
        self.assertIn("Anexo I: Linha de Transmissão > 50 km – 230 kV", out)
        self.assertIn("Interpretações adotadas", out)
        out = rodar("calcular_indicador.py", "conversora", "--pnom", "100", "--indisponibilidade", "60@50").stdout
        self.assertIn("item 3.4.1 (Eq. 1)", out)
        self.assertNotIn("DISPa =", out)


def m9(*args):
    return ind_json("modulo9", *args)


def serie(valor, n):
    return ";".join([valor] * n)


class TesteModulo9(unittest.TestCase):
    """Indicadores dos Submódulos 9.1 e 9.3 a 9.7 (IN), com resultados conferidos à mão."""

    def test_revisoes_batem_com_o_indice(self):
        q = json.loads((SCRIPTS.parent / "references" / "indicadores_modulo9.json").read_text(encoding="utf-8"))
        rv = modulo("resolver_vigente")
        rows, hoje = csv_rows(), dt.date(2026, 12, 21)
        for sub, info in q["submodulos"].items():
            self.assertEqual(rv.revisao_vigente(rows, sub, info["tipo"], hoje), info["revisao"], sub)
        for cod, d in q["indicadores"].items():
            self.assertIn(d["sub"], q["submodulos"], cod)
            self.assertTrue(set(d.get("listas", [])) <= set(d["variaveis"]), cod)
            self.assertTrue(set(d.get("padroes", {})) <= set(d["variaveis"]), cod)

    def test_9_1(self):
        self.assertEqual(m9("RMAL", "--var", "NsccMAL=46", "--var", "NtMAL=50")["resultado"], "92")
        self.assertEqual(m9("CCAT", "--var", "TOTALTF=400", "--var", "SOBRETF=6")["resultado"], "98.5")
        d = m9("DTRP", "--mes", "2026-02", "--var", "Nm=95")        # 1 − 95/40.320
        self.assertEqual(d["valores"]["Minutos_mes"], "40320")
        self.assertEqual(d["resultado"], "99.764385")
        self.assertEqual(m9("ATLS", "--var", "A=36", "--var", "B=720")["resultado"], "95")
        self.assertEqual(m9("FREQ", "--var", "Pint=500;250", "--var", "Pmax=10000")["resultado"], "0.075")
        self.assertEqual(m9("DREQ", "--var", "Pint=500;250", "--var", "Tint=30;60",
                            "--var", "Pmax=10000")["resultado"], "3")
        self.assertEqual(m9("ENS", "--var", "Pint=500;250", "--var", "Tint=0.5;1",
                            "--var", "ET=7200000")["resultado"], "0.006944")
        self.assertEqual(m9("COSEP", "--var", "NEQUIP_SEP=12", "--var", "NEQUIP=480")["resultado"], "2.5")

    def test_faixas_ciper_e_sm(self):
        d = m9("CIPER", "--var", "MWCI=150;900;40", "--var", "PS=1000;1500;200")
        self.assertEqual(d["resultado"], ["15", "60", "20"])
        self.assertEqual([x["quantidade"] for x in d["faixas"]["itens"]], [1, 1, 0, 1, 0])
        self.assertTrue(d["faixas"]["valor_no_limite"])
        d = m9("SM", "--var", "MWCI=150;3000", "--var", "TMI=30;45", "--var", "DMAX=10000;20000")
        self.assertEqual(d["resultado"], ["0.45", "6.75"])
        self.assertEqual([x["quantidade"] for x in d["faixas"]["itens"]], [1, 1, 0, 0, 0])

    def test_9_3(self):
        self.assertEqual(m9("SPAC", "--var", "AC=95", "--var", "AI=3", "--var", "RA=2")["resultado"], "95")
        self.assertEqual(m9("ERARS", "--var", "RS=18", "--var", "RI=1", "--var", "FR=1")["resultado"], "90")
        self.assertEqual(m9("RPAA", "--var", "AA=3", "--var", "NRP=120")["resultado"], "0.025")
        self.assertEqual(m9("SEPERACD", "--var", "HC=21")["resultado"], "0.875")
        d = m9("SEPERACM", "--mes", "2026-04", "--estagio", "1",
               "--var", "SEPERACD=" + serie("1", 27) + ";0.5;0.5;0.5")
        self.assertEqual(d["resultado"], "0.95")
        self.assertTrue(d["patamar"]["atende"])
        d = m9("SEPERACM", "--mes", "2026-04", "--estagio", "4",
               "--var", "SEPERACD=" + serie("0.8", 30))
        self.assertFalse(d["patamar"]["atende"])            # 0,80 < 0,85

    def test_9_4_e_9_5(self):
        d = m9("DesvioD", "--var", "V=" + serie("100", 24), "--var", "P=" + serie("98", 12) + ";" + serie("103", 12))
        self.assertEqual(d["resultado"], "2.5")
        self.assertEqual(m9("DESVIOM", "--var", "V=95", "--var", "P=100")["resultado"], "-5")
        self.assertEqual(m9("Iapm", "--var", "MEM=8;9;10", "--var", "MAM=10;10;12",
                            "--var", "MCM=0;1;2")["resultado"], "93.333333")
        self.assertEqual(m9("Idtp", "--var", "HU=10;5", "--var", "HDP=8;4")["resultado"], "25")
        self.assertEqual(m9("Isna", "--var", "MSPA=40", "--var", "MPAO=34")["resultado"], "15")
        self.assertEqual(m9("ECPA", "--var", "NPR_Concluidas=45", "--var", "NPR_Programadas=40",
                            "--var", "NPR_Atrasadas=8", "--var", "NPR_Antecipadas=2")["resultado"], "90")

    def test_9_6(self):
        d = m9("DRSC", "--mes", "2026-04", "--var", "NPRS=200", "--var", "TI=600;1200")
        self.assertEqual(d["valores"]["T"], "43200")
        self.assertEqual(d["resultado"], "99.979167")
        self.assertEqual(m9("DRST", "--var", "TI=262.8;262.8", "--var", "TT=525600")["resultado"], "99.9")
        d = m9("ASST", "--var", "Perda_ASST=90;30", "--var", "DIAS=365")
        self.assertEqual((d["resultado"], d["casas"]), ("99.977169", 2))
        self.assertEqual(m9("FPTELEASST", "--var", "NPerda_TELEASST=" + serie("1", 6) + ";" + serie("2", 6))["resultado"],
                         "1.5")

    def test_9_7(self):
        self.assertEqual(m9("DFP", "--var", "n=12", "--var", "X=3")["resultado"], "99.164927")
        self.assertEqual(m9("DFP", "--var", "n=144")["resultado"], "90")             # X = 0 por padrão
        self.assertEqual(m9("Pst", "--var", "P0_1=2", "--var", "P1=1.5", "--var", "P3=1.2", "--var", "P10=0.9",
                            "--var", "P50=0.5")["resultado"], "0.715814")
        self.assertEqual(m9("Plt", "--var", "Pst=" + serie("0.8", 12))["resultado"], "0.8")
        self.assertEqual(m9("DTHT", "--var", "DTHI=3;4")["resultado"], "5")
        self.assertEqual(m9("DTHI", "--var", "Vh=2;1", "--var", "V1=100")["resultado"], ["2", "1"])
        self.assertEqual(m9("KS95%", "--var", "KD95=1.1;1.3;0.9;1.2;1.0;1.25;1.15")["resultado"], "1.3")

    def test_delega_9_2_ao_sm92(self):
        d = m9("TDFFLT", "--ano", "2026", "--elemento", "C1:NDF=2,HD=8700,ext=180", "--elemento", "C2:NDF=1,HD=8650,ext=95")
        self.assertEqual(d["resultado"], "1.100618")
        self.assertIn("Submódulo 9.2", d["fonte"])

    def test_erros(self):
        casos = [
            (["XYZ"], "desconhecido"),
            (["RMAL", "--var", "NsccMAL=6"], "faltam NtMAL"),
            (["RMAL", "--var", "NsccMAL=60", "--var", "NtMAL=50"], "incoerentes"),
            (["RMAL", "--var", "NsccMAL=6", "--var", "NtMAL=50", "--var", "XX=1"], "não usada"),
            (["RMAL", "--var", "NsccMAL=-1", "--var", "NtMAL=50"], "negativo"),
            (["RMAL", "--var", "NsccMAL=1;2", "--var", "NtMAL=50"], "um valor só"),
            (["DRSC", "--var", "NPRS=2", "--var", "TI=1"], "--mes"),
            (["DesvioD", "--var", "V=1;2", "--var", "P=1;2"], "len(V) == 24"),
            (["DREQ", "--var", "Pint=1;2", "--var", "Tint=1", "--var", "Pmax=10"], "tamanhos diferentes"),
            (["SPAC", "--var", "AC=0", "--var", "AI=0", "--var", "RA=0"], "divisão por zero"),
            (["SEPERACM", "--mes", "2026-04", "--estagio", "9", "--var", "SEPERACD=" + serie("1", 30)], "--estagio"),
            (["TDFFLT", "--var", "NDF=1"], "--elemento"),
        ]
        for args, trecho in casos:
            r = rodar("calcular_indicador.py", "modulo9", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(trecho, r.stderr, args)
        out = rodar("calcular_indicador.py", "modulo9", "--lista").stdout
        for trecho in ("CCAT", "SEPERACM", "DESVIOD", "ECPA", "FPTELEASST", "DTHTS95", "sm92 --lista", "GIE"):
            self.assertIn(trecho, out)

    def test_formula_continua_sem_listas(self):
        r = rodar("calcular_indicador.py", "formula", "--expr", "abs(X)", "--var", "X=1;2", "--fonte", "ONS, teste, item 1")
        self.assertEqual(r.returncode, 2)


def gie(*args):
    return ind_json("gie", *args)


class TesteGIE(unittest.TestCase):
    """Tabelas 3 a 6 do SM 9.1 (item 2.14)."""

    def test_visao_sin(self):
        d = gie("--visao", "SIN", "--carga", "25", "--tempo", "75", "--data", "2026-03-10 19:30",
                "--abrangencia", "30", "--populacao", "22")
        self.assertEqual([f[2] for f in d["fatores"]], ["1", "1", "2", "1", "1"])
        self.assertEqual((d["gie"], d["classe"]), ("6", "Perturbação de grande porte"))

    def test_visao_estado_com_capital(self):
        d = gie("--visao", "estado", "--carga", "85", "--tempo", "300", "--data", "2026-03-14 23:10",
                "--abrangencia", "20", "--capital", "60", "--populacao", "90")
        self.assertEqual([f[2] for f in d["fatores"]], ["2", "2", "1", "1.25", "2"])
        self.assertEqual((d["gie"], d["classe"]), ("8.25", "Distúrbio grave"))

    def test_limites_e_feriado(self):
        # limites superiores entram na faixa: 5% → 0,25; 15 min → 0,25; feriado às 08:00 → 0,50
        d = gie("--visao", "SIN", "--carga", "5", "--tempo", "15", "--data", "2026-12-25 08:00", "--feriado",
                "--abrangencia", "5", "--populacao", "5")
        self.assertEqual([f[2] for f in d["fatores"]], ["0.25", "0.25", "0.5", "0.25", "0.25"])
        self.assertEqual(d["classe"], "Perturbação de efeito restrito")
        d = gie("--visao", "SIN", "--carga", "90", "--tempo", "250", "--data", "2026-03-11 18:00",
                "--abrangencia", "75", "--duas-macro", "--populacao", "85")
        self.assertEqual((d["gie"], d["classe"]), ("10", "Blecaute extremamente grave"))

    def test_erros(self):
        for args, trecho in [(["--visao", "XX"], "--visao"), (["--visao", "SIN", "--carga", "120"], "entre 0 e 100"),
                             (["--visao", "estado", "--carga", "1", "--abrangencia", "1", "--populacao", "1",
                               "--duas-macro"], "visão SIN")]:
            r = rodar("calcular_indicador.py", "gie", "--tempo", "10", "--data", "2026-01-05 10:00", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(trecho, r.stderr, args)


class TesteVTCD(unittest.TestCase):
    def test_classificacao(self):
        d = ind_json("vtcd", "--evento", "B1:0.62@150ms", "--evento", "B2:1.2@2s", "--evento", "B3:0.05@40s",
                     "--evento", "B4:0.95@1s", "--evento", "B5:0.88@5ms", "--evento", "B6:0.1@300ms",
                     "--evento", "B7:1.5@2min")
        tipos = [e["tipo"] for e in d["eventos"]]
        self.assertEqual(tipos, ["AMT", "EMT", "ITT", None, None, "AMT", None])
        self.assertEqual(d["tabelas"]["afundamento"]["(0,60 - 0,70]"]["16,67 ms - 300 ms"], 1)
        self.assertEqual(d["tabelas"]["afundamento"]["[0,10 - 0,20]"]["16,67 ms - 300 ms"], 1)   # 300 ms entra
        self.assertEqual(d["tabelas"]["afundamento"]["< 0,10"]["3 s - 1 min"], 1)
        self.assertEqual(d["tabelas"]["elevacao"]["[1,10 - 1,40]"]["1 s - 3 s"], 1)
        self.assertIn("1 minuto", d["eventos"][6]["motivo"])

    def test_erros(self):
        r = rodar("calcular_indicador.py", "vtcd", "--evento", "0.5")
        self.assertEqual(r.returncode, 2)
        self.assertIn("AMPLITUDE_PU@DURAÇÃO", r.stderr)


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


class TestePROPDI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = modulo("calcular_propdi")
        cls.p = cls.m.carregar()

    def json(self, *args):
        r = rodar("calcular_propdi.py", *args, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_parametros_conferidos(self):
        self.assertEqual((self.p["revisao"], self.p["instrumento"], self.p["vigente_desde"]), ("1", "REN nº 1.074/2023", "2023-10-01"))
        self.assertEqual(self.p["regional"]["percentual_por_sede"]["NE"]["percentual"], "40")
        self.assertEqual(self.p["regional"]["percentual_por_sede"]["SE"]["percentual"], "30")
        self.assertEqual((self.p["saldo"]["meses"], self.p["saldo"]["meses_reduzido"]), (24, 36))
        self.assertNotIn("transmissao", self.p["regional"]["isencao"]["segmentos"])

    def test_regional_transmissora_sudeste(self):
        d = self.json("regional", "--recurso", "2000000", "--sede", "SE", "--segmento", "transmissao", "--aplicado-nnc", "450000")
        self.assertEqual(Decimal(d["minimo_nnc"]), Decimal("600000"))
        self.assertEqual(Decimal(d["falta"]), Decimal("150000"))
        self.assertFalse(d["isento"])

    def test_regional_nordeste_e_isencao(self):
        d = self.json("regional", "--recurso", "1000000", "--sede", "NE", "--segmento", "geracao", "--energia-gwh", "1500")
        self.assertEqual(Decimal(d["minimo_nnc"]), Decimal("400000"))
        d = self.json("regional", "--recurso", "1000000", "--sede", "NE", "--segmento", "distribuicao", "--energia-gwh", "999")
        self.assertTrue(d["isento"])
        self.assertEqual(Decimal(d["minimo_nnc"]), 0)
        # transmissora com pouca energia não é isenta: a isenção não a cita
        d = self.json("regional", "--recurso", "1000000", "--sede", "NE", "--segmento", "transmissao", "--energia-gwh", "10")
        self.assertFalse(d["isento"])

    def test_regional_exige_energia_para_distribuicao(self):
        r = rodar("calcular_propdi.py", "regional", "--recurso", "1", "--sede", "S", "--segmento", "distribuicao")
        self.assertEqual(r.returncode, 2)
        self.assertIn("GWh", r.stderr)

    def test_saldo_24_e_36_meses(self):
        d = self.json("saldo", "--saldo", "9000000", "--obrigacao-total", "7200000", "--segmento", "transmissao")
        self.assertEqual((d["meses"], Decimal(d["excesso"]), d["atende"]), (24, Decimal("1800000"), False))
        d = self.json("saldo", "--saldo", "9000000", "--obrigacao-total", "9500000", "--segmento", "geracao", "--energia-gwh", "300")
        self.assertEqual((d["meses"], d["atende"]), (36, True))

    def test_saldo_mensal_confere_janela(self):
        meses = [f"--mensal={a}-{m:02d}=100" for a in (2025, 2026) for m in range(1, 13)]
        d = self.json("saldo", "--saldo", "2500", "--segmento", "transmissao", "--ano", "2026", *meses)
        self.assertEqual((Decimal(d["limite"]), Decimal(d["excesso"]), d["janela"]), (Decimal("2400"), Decimal("100"), "2025-01 a 2026-12"))
        r = rodar("calcular_propdi.py", "saldo", "--saldo", "1", "--segmento", "transmissao", "--ano", "2026", *meses[1:])
        self.assertEqual(r.returncode, 2)
        self.assertIn("2025-01", r.stderr)

    def test_despesas_limite_5_por_cento(self):
        d = self.json("despesas", "--contratado", "1000000", "--taxa-adm", "50000", "--mobilizacao", "60000")
        taxa, mob = d["itens"]
        self.assertTrue(taxa["atende"])
        self.assertEqual((mob["atende"], Decimal(mob["excesso"])), (False, Decimal("10000")))

    def test_prazos(self):
        d = self.json("prazos", "--inicio", "2025-03-10", "--fechamento-ods", "2027-02-28", "--publicacao-dou", "2027-06-01",
                      "--evento", "2027-05-20", "--ano", "2026")
        por = {x["prazo"]: x for x in d["prazos"]}
        self.assertEqual(por["conclusão do projeto ou ação (duração máxima)"]["data"], "2029-03-09")
        self.assertEqual(por["relatório final e relatório de auditoria"]["corridos"], "2027-04-29")
        self.assertEqual(por["recurso à Diretoria Colegiada"]["corridos"], "2027-06-11")
        self.assertEqual(por["comunicar e convidar a ANEEL para o evento"]["data"], "2027-04-20")
        datas = [x["data"] for x in d["monitoramento"]]
        self.assertEqual(datas, ["2026-05-15", "2026-08-15", "2026-11-15", "2027-02-15", "2027-03-31"])

    def test_mais_meses_fim_de_mes(self):
        self.assertEqual(self.m.mais_meses(dt.date(2024, 1, 31), 1), dt.date(2024, 2, 29))

    def test_ampere(self):
        d = self.json("ampere", "--atributo", "KR1:a=12,m=10,w=0.6", "--atributo", "KR2:a=3,m=4,w=0.4", "--fonte", "PEQuI 2023-2028")
        self.assertEqual(Decimal(d["ampere"]), Decimal("1.02"))

    def test_ampere_recusa_sem_fonte_e_pesos_errados(self):
        r = rodar("calcular_propdi.py", "ampere", "--atributo", "KR1:a=1,m=1,w=1")
        self.assertEqual(r.returncode, 2)
        self.assertIn("PEQuI", r.stderr)
        r = rodar("calcular_propdi.py", "ampere", "--atributo", "KR1:a=1,m=1,w=0.5", "--fonte", "PEQuI X")
        self.assertEqual(r.returncode, 2)
        self.assertIn("soma dos pesos", r.stderr)

    def test_ampara_topsis(self):
        d = self.json("ampara", "--atributos", "patentes:b,receita:b,custo:c", "--pesos", "0.5,0.3,0.2",
                      "--empresa", "A:4,100,50", "--empresa", "B:2,80,30", "--empresa", "C:6,60,70", "--fonte", "PEQuI 2023-2028")
        # conferido à mão (TOPSIS com normalização vetorial)
        esperado = {"C": 0.6864, "A": 0.5387, "B": 0.2649}
        self.assertEqual([e["empresa"] for e in d["empresas"]], ["C", "A", "B"])
        for e in d["empresas"]:
            self.assertAlmostEqual(float(e["ampara"]), esperado[e["empresa"]], places=4)

    def test_ampara_coluna_zerada(self):
        r = rodar("calcular_propdi.py", "ampara", "--atributos", "x:b,y:b", "--pesos", "0.5,0.5",
                  "--empresa", "A:0,1", "--empresa", "B:0,2", "--fonte", "PEQuI X")
        self.assertEqual(r.returncode, 2)

    def test_regras(self):
        out = rodar("calcular_propdi.py", "regras").stdout
        self.assertIn("1184/2026", out)
        self.assertIn("Mód. 5, Seção 5.7, item 150", out)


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
        for nome in ("pr_vigentes.tsv", "aneel-rste.md", "ons-mpo.md", "ons-referencias.md", "parametros_pv_rste.json",
                     "indicadores_sm92.json", "indicadores_modulo9.json", "parametros_propdi.json"):
            self.assertIn(nome, out)
        self.assertNotIn("não informa a data", out)


class TesteAjudaDosScripts(unittest.TestCase):
    """O --help de todo script e subcomando precisa funcionar.

    Um "%" sem escape num texto de ajuda só quebra o --help até o Python 3.14, mas a partir do 3.15 o
    argparse valida a ajuda já no add_argument e o script inteiro deixa de rodar (foi o que derrubou o
    release da v1.3.0). Rodar o --help de tudo pega o erro em qualquer versão.
    """

    def test_help_de_todos_os_scripts_e_subcomandos(self):
        import re
        for script in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=script.name):
                r = rodar(script.name, "--help")
                self.assertEqual(r.returncode, 0, r.stderr)
                m = re.search(r"\{([\w,-]+)\}", r.stdout)
                for sub in (m.group(1).split(",") if m else []):
                    with self.subTest(script=script.name, subcomando=sub):
                        rs = rodar(script.name, sub, "--help")
                        self.assertEqual(rs.returncode, 0, rs.stderr)


if __name__ == "__main__":
    unittest.main()
