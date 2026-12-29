"""Testes do índice de obrigações, do conferidor de citações e do guia da RSTE.

Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s tests -v
Usa só a biblioteca padrão.
"""
import datetime as dt
import pathlib
import re
import subprocess
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SKILL = RAIZ / "regulacao-transmissao-aneel-ons"
SCRIPTS = SKILL / "scripts"
REFS = SKILL / "references"
sys.path.insert(0, str(SCRIPTS))

import calcular_prazo as prazo  # noqa: E402
import conferir_citacoes as cc  # noqa: E402
import consultar_obrigacoes as co  # noqa: E402
import resolver_vigente as rv  # noqa: E402

HOJE = "2026-12-29"


def rodar(script, *args, entrada=None):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                          capture_output=True, text=True, encoding="utf-8", input=entrada)


def consultar(*args):
    return rodar("consultar_obrigacoes.py", "--hoje", HOJE, *args)


class TesteIndice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.linhas, cls.conferido = co.carregar()

    def test_campos(self):
        ids = [o["id"] for o in self.linhas]
        self.assertEqual(len(ids), len(set(ids)))
        for o in self.linhas:
            with self.subTest(o["id"]):
                self.assertNotIn(None, o)
                self.assertNotIn(None, o.values())
                self.assertIn(o["quem"], "TOA")
                for campo in ("tema", "responsavel", "obrigacao", "prazo", "periodicidade", "documento", "rev", "local"):
                    self.assertTrue(o[campo], campo)
                if o["documento"].startswith("SM "):
                    self.assertTrue(o["tipo"])
                    self.assertRegex(o["local"], r"p\. \d")

    def test_regras_validas(self):
        cal = prazo.Calendario()
        for o in self.linhas:
            with self.subTest(o["id"]):
                regra = o["regra"]
                if not regra:
                    continue
                if co.regra_relativa(regra):
                    self.assertTrue(o["marco"], "regra com marco precisa dizer qual é o marco")
                else:
                    self.assertTrue(co.datas_no_ano(regra, 2027, cal), f"regra desconhecida: {regra}")
                if o["tolerancia"]:
                    self.assertRegex(o["tolerancia"], r"^\d+m$")
                    self.assertRegex(regra, r"^\+\d+m$")

    def test_numero_da_regra_aparece_no_prazo(self):
        """O texto do prazo e a regra calculável não podem divergir."""
        for o in self.linhas:
            r = co.regra_relativa(o["regra"])
            if r and r[1] and r[1] != 1:
                with self.subTest(o["id"]):
                    # "a cada 1 ano" é guardado como 12 meses
                    esperado = "1 ano" if (r[1], r[2]) == (12, "m") and "ano" in o["prazo"] else str(r[1])
                    self.assertRegex(o["prazo"], rf"(?<!\d){esperado}(?!\d)")
                    self.assertEqual(r[2] == "u", bool(re.search(r"dias? út", o["prazo"])))

    def test_revisoes_sao_as_vigentes_na_conferencia(self):
        vig = co.Vigencia(self.conferido)
        for o in self.linhas:
            with self.subTest(o["id"]):
                self.assertEqual(vig.aviso(o), "")

    def test_avisa_quando_a_revisao_muda(self):
        vig = co.Vigencia(self.conferido)
        velho = dict(next(o for o in self.linhas if o["documento"] == "SM 6.4"), rev="2020.12")
        self.assertIn("ATENÇÃO", vig.aviso(velho))
        self.assertNotIn("vigente desde", vig.citacao(velho))

    def test_status_inclui_o_indice(self):
        self.assertIn("obrigacoes.tsv", rodar("resolver_vigente.py", "--status").stdout)
        nome, data, aviso = rv.status_obrigacoes(self.conferido + dt.timedelta(days=61))
        self.assertEqual((nome, data), ("obrigacoes.tsv", self.conferido))
        self.assertIn("ATENÇÃO", aviso)


class TesteDatas(unittest.TestCase):
    """Resultados contados à mão no calendário."""

    def limite(self, ident, marco, *extra):
        r = consultar("--id", ident, "--marco", marco, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_uteis_para_frente(self):
        self.assertIn("Data-limite: 28/01/2027", self.limite("PE-12", "2027-01-04"))

    def test_feriado_local_empurra(self):
        self.assertIn("Data-limite: 29/01/2027", self.limite("PE-12", "2027-01-04", "--feriado", "2027-01-25"))

    def test_uteis_para_tras_com_ano_novo(self):
        self.assertIn("Data-limite: 30/12/2026", self.limite("TL-08", "2027-01-12"))

    def test_horas_antes(self):
        self.assertIn("08/01/2027 (sexta-feira), às 08:00", self.limite("IN-02", "2027-01-10T08:00"))
        self.assertIn("Informe o marco com hora", self.limite("IN-02", "2027-01-10"))

    def test_prorrogacao_so_quando_o_documento_manda(self):
        self.assertIn("Data-limite: 04/01/2027", self.limite("NC-01", "2026-12-18"))
        saida = self.limite("PV-08", "2026-12-23")  # 10 dias: 02/01/2027, sábado
        self.assertIn("Data-limite: 02/01/2027", saida)
        self.assertIn("use 31/12/2026", saida)

    def test_dias_sem_qualificacao_mostra_as_duas_contagens(self):
        saida = self.limite("PV-02", "2027-01-05")
        self.assertIn("05/04/2027", saida)
        self.assertIn("Se a contagem fosse em dias úteis", saida)

    def test_meses_e_tolerancia(self):
        saida = self.limite("MA-08", "2026-10-31")
        self.assertIn("30/04/2027", saida)
        self.assertIn("31/05/2027", saida)
        self.assertEqual(co.somar_meses(dt.date(2027, 3, 31), -1), dt.date(2027, 2, 28))

    def test_antecedencia_em_dia_nao_util_recua(self):
        # 90 dias antes de 01/06/2027 = 03/03/2027 (quarta); 60 dias antes de 05/03/2027 = 04/01/2027
        self.assertIn("Data-limite: 03/03/2027", self.limite("TL-03", "2027-06-01"))
        self.assertIn("use 01/10/2027", self.limite("IN-01", "2027-10-17"))  # 02/10 é sábado

    def test_datas_fixas(self):
        cal = prazo.Calendario()
        datas = lambda regra: [f for _, f in co.datas_no_ano(regra, 2027, cal)]  # noqa: E731
        self.assertEqual(datas("anual:06:5u"), [dt.date(2027, 6, 7)])
        self.assertEqual(datas("ultimo-util:04,08,12"), [dt.date(2027, 4, 30), dt.date(2027, 8, 31), dt.date(2027, 12, 31)])
        self.assertEqual(datas("mensal:-5u")[2], dt.date(2027, 3, 23))  # Sexta-feira Santa em 26/03
        self.assertEqual(datas("mensal:10u")[0], dt.date(2027, 1, 15))
        self.assertEqual(datas("+5u"), [])


class TesteConsulta(unittest.TestCase):
    def test_busca_com_e_sem_acento(self):
        for termo in ("contingência", "contingencia"):
            self.assertIn("[QC-02]", consultar(termo).stdout)

    def test_busca_sem_resultado_nao_conclui_que_nao_ha_prazo(self):
        r = consultar("xyzxyz")
        self.assertEqual(r.returncode, 1)
        self.assertIn("não é exaustivo", r.stdout)

    def test_busca_parcial_avisa(self):
        self.assertIn("mais próximos", consultar("RAF", "inexistente").stdout)

    def test_padrao_mostra_so_a_transmissora(self):
        self.assertNotIn("[PV-11]", consultar("--tema", "Parcela").stdout)
        self.assertIn("[PV-11]", consultar("--tema", "Parcela", "--todos").stdout)

    def test_documento_nao_casa_prefixo(self):
        saida = consultar("--doc", "SM 6.1").stdout
        self.assertNotIn("Submódulo 6.12", saida)
        self.assertNotIn("Submódulo 6.16", saida)

    def test_calendario_do_mes(self):
        saida = consultar("--mes", "2027-03").stdout
        self.assertIn("31/03/2027 (quarta-feira): Atualizar os dados da BDIT", saida)
        self.assertIn("23/03/2027", saida)
        self.assertIn("01/01/2027 a 15/09/2027", saida)
        self.assertNotIn("31/12/2027", saida)

    def test_calendario_do_ano_separa_as_mensais(self):
        saida = consultar("--ano", "2027").stdout
        self.assertIn("Todo mês", saida)
        self.assertIn("31/12/2027 (sexta-feira): Enviar à ANEEL e ao ONS relatório das ações", saida)
        self.assertIn("15/05/2027 (sábado)", saida)

    def test_proximos_atravessa_o_ano(self):
        saida = consultar("--proximos", "20").stdout
        self.assertIn("31/12/2026", saida)
        self.assertIn("05/01/2027", saida)

    def test_erros_de_uso(self):
        for args, trecho in ((["--id", "ZZ-99"], "não existe"), (["--id", "DE-01", "--marco", "2027-01-01"], "não depende"),
                             (["--mes", "2027-13"], "mês inválido"), (["--id", "PE-12", "--marco", "4/1/27"], "marco inválido"),
                             (["--proximos", "0"], "positivo")):
            with self.subTest(args):
                r = consultar(*args)
                self.assertEqual(r.returncode, 2)
                self.assertIn(trecho, r.stderr)


class TesteCitacoes(unittest.TestCase):
    def conferir(self, texto, data=dt.date(2026, 12, 29)):
        return [st for _, st, _ in cc.Conferidor(data).conferir(texto)]

    def test_citacoes_certas(self):
        texto = ("- `ONS — Submódulo 9.2 (Indicadores), IN, rev. 2020.12, vigente desde 01/01/2021, item 2`\n"
                 "- SM 6.7-RS, rev. 2026.04, vigente desde **01/05/2026**\n"
                 "- ANEEL — RSTE Mód. 4, rev. 02, vigente desde 30/10/2025, Seção 4.3, item 4.2\n"
                 "- ANEEL — Proret, Submódulo 9.3, versão 1.2, item 5\n"
                 "- ANEEL — PROPDI (REN nº 1.045/2022, rev. 1 — REN nº 1.074/2023, vigente desde 01/10/2023), Módulo 4")
        self.assertEqual(self.conferir(texto), ["OK"] * 5)

    def test_erros(self):
        for texto in ("SM 6.7, RS, rev. 2025.06, vigente desde 09/06/2025", "SM 6.7, PR, rev. 2025.06, vigente desde 10/06/2025",
                      "SM 77.1", "SM 6.7, IN, rev. 2025.06", "RSTE Mód. 3, rev. 4", "RSTE Mód. 7, rev. 1", "Proret 9.3, versão 1.1"):
            with self.subTest(texto):
                self.assertEqual(self.conferir(texto), ["ERRO"])

    def test_avisos(self):
        for texto in ("SM 6.4, RS, rev. 2021.06", "SM 5.13, rev. 12", "SM 10.4 (ritos do reajuste)", "SM 6.4, rev. 2021.06, vigente desde 02/07/2021"):
            with self.subTest(texto):
                self.assertEqual(self.conferir(texto), ["AVISO"])

    def test_mencao_sem_revisao_nao_gera_ruido(self):
        for texto in ("Veja o SM 8.3 e o Proret 9.7.", "regras da RSTE vigente e indicadores (Módulo 9 do ONS)"):
            with self.subTest(texto):
                self.assertEqual(self.conferir(texto), [])

    def test_modulo_da_rste_nas_duas_ordens(self):
        texto = "PROPDI e Seção 4.3 do Módulo 4 da RSTE (rev02, vigente desde 30/10/2025)"
        self.assertEqual(self.conferir(texto), ["OK"])
        self.assertEqual(self.conferir("RSTE (REN 905/2020), Módulo 3, rev. 05, vigente desde 24/06/2026"), ["OK"])

    def test_repositorio_sem_citacao_errada(self):
        """SKILL.md, README, referências e evals não podem citar revisão fora dos índices."""
        conf = cc.Conferidor(dt.date(2026, 12, 29))
        for p in [SKILL / "SKILL.md", RAIZ / "README.md", *REFS.glob("*.md"), *(SKILL / "evals").rglob("*.*")]:
            erros = [a for a in conf.conferir(p.read_text(encoding="utf-8")) if a[1] == "ERRO"]
            with self.subTest(p.name):
                self.assertEqual(erros, [])

    def test_duas_citacoes_na_mesma_linha(self):
        texto = "SM 6.7, RS, rev. 2026.04, vigente desde 01/05/2026; SM 6.4, RS, rev. 2020.12"
        self.assertEqual(self.conferir(texto), ["OK", "ERRO"])

    def test_versao_programada_vale_na_data(self):
        texto = "Proret 2.5, versão 5.0"
        self.assertEqual(self.conferir(texto), ["ERRO"])
        self.assertEqual(self.conferir(texto, dt.date(2027, 1, 1)), ["OK"])

    def test_linha_de_comando(self):
        r = rodar("conferir_citacoes.py", "-", "--data", HOJE, entrada="SM 6.7, RS, rev. 2025.06\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ERRO", r.stdout)
        self.assertEqual(rodar("conferir_citacoes.py", "nao-existe.md").returncode, 2)

    def test_fundamentos_do_indice_passam_no_conferidor(self):
        linhas, conferido = co.carregar()
        vig = co.Vigencia(conferido)
        texto = "\n".join(vig.citacao(o) for o in linhas)
        achados = cc.Conferidor(conferido).conferir(texto)
        self.assertEqual([a for a in achados if a[1] != "OK"], [])
        self.assertEqual(len(achados), len(linhas))


class TesteReferencias(unittest.TestCase):
    def test_guia_da_rste_na_revisao_vigente(self):
        cab = (REFS / "rste-itens.md").read_text(encoding="utf-8").split("\n## ")[0]
        citadas = dict(re.findall(r"Mód\. (\d) (rev\d+)", cab))
        self.assertEqual(citadas, {m: rev for m, (rev, _) in co.revisoes_rste().items()})

    def test_arquivos_citados_existem(self):
        for nome in ["SKILL.md", *(f"references/{p.name}" for p in REFS.glob("*.md"))]:
            texto = (SKILL / nome).read_text(encoding="utf-8")
            for caminho in set(re.findall(r"\b((?:references|scripts)/[\w-]+\.(?:md|py|json|tsv))", texto)):
                with self.subTest(f"{nome}: {caminho}"):
                    self.assertTrue((SKILL / caminho).exists())

    def test_descricao_cabe_no_limite(self):
        texto = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(re.search(r"^description: (.*)$", texto, re.M).group(1)), 1024)

    def test_contagem_de_evals_no_readme(self):
        n = sum(1 for p in (SKILL / "evals").iterdir() if (p / "case.yaml").exists())
        self.assertIn(f"{n} perguntas reais", (RAIZ / "README.md").read_text(encoding="utf-8"))

    def test_mapa_cita_submodulos_que_existem(self):
        rows, _ = rv.load()
        subs = {x["sub"] for x in rows} | {f"5.{n}" for n in range(11, 16)}  # 5.11 a 5.15 ficam no MPO
        for m in rv.ler_mapa():
            for sub in re.findall(r"(?<![\d.])([1-9]\.\d{1,2})(?![\d.])", m["ons"]):
                with self.subTest(m["tema"][:40]):
                    self.assertIn(sub, subs)


class TesteConversora(unittest.TestCase):
    def test_cancelamento_com_menos_de_5_dias(self):
        r = rodar("calcular_pv.py", "--rste", "CONVERSORA", "--pb", "1000000", "--mes", "2026-11",
                  "--evento", "conv_cancelamento_menos_5_dias,600,reducao=0.5")
        # 1.000.000 / 43.200 × 600 × 20% × (0,025 + 5 × 0,5) = 7.013,89
        self.assertIn("PV do mês: R$ 7.013,89", r.stdout)
        self.assertIn("adotado K = 5", r.stdout)


if __name__ == "__main__":
    unittest.main()
