"""Testes do script resolver_vigente.py e da consistência dos índices.

Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s tests -v
Usa só a biblioteca padrão.
"""
import datetime as dt
import importlib.util
import pathlib
import re
import subprocess
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SKILL = RAIZ / "regulacao-transmissao-aneel-ons"
SCRIPTS = SKILL / "scripts"
RESOLVER = SCRIPTS / "resolver_vigente.py"
GERADOR = SCRIPTS / "gerar_indice_md.py"
ATUALIZAR_PRORET = SCRIPTS / "atualizar_proret.py"

spec = importlib.util.spec_from_file_location("resolver_vigente", RESOLVER)
resolver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolver)

spec = importlib.util.spec_from_file_location("atualizar_proret", ATUALIZAR_PRORET)
atualizar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atualizar)

TIPOS = {"RS", "OP", "PR", "DF", "MT", "CR", "RQ", "IN"}


def rodar(*args):
    return subprocess.run([sys.executable, str(RESOLVER), *args],
                          capture_output=True, text=True, encoding="utf-8")


def status(saida: str, sub: str, tipo: str, rev: str) -> str:
    """Status (VIGENTE/programada/superada) de uma revisão na saída do script."""
    m = re.search(rf"SM {re.escape(sub)} — .*\n  {tipo} \(.*?\) \| rev\. {re.escape(rev)} \| .*\| (\w+)\n", saida)
    if not m:
        raise AssertionError(f"{sub}-{tipo} rev. {rev} não aparece na saída:\n{saida}")
    return m.group(1)


class TesteResolver(unittest.TestCase):
    def test_transicao_glossario_depois_da_nova_vigencia(self):
        out = rodar("1.2", "--data", "2026-12-21").stdout
        self.assertEqual(status(out, "1.2", "PR", "2026.06"), "VIGENTE")
        self.assertEqual(status(out, "1.2", "PR", "2025.02"), "superada")

    def test_transicao_glossario_antes_da_nova_vigencia(self):
        out = rodar("1.2", "--data", "2026-12-18").stdout
        self.assertEqual(status(out, "1.2", "PR", "2025.02"), "VIGENTE")
        self.assertEqual(status(out, "1.2", "PR", "2026.06"), "programada")

    def test_cada_tipo_tem_sua_revisao_vigente(self):
        out = rodar("6.7", "--data", "2026-12-21").stdout
        self.assertEqual(status(out, "6.7", "PR", "2025.06"), "VIGENTE")
        self.assertEqual(status(out, "6.7", "RS", "2026.04*"), "VIGENTE")

    def test_submodulo_nao_pega_prefixo_de_outro(self):
        out = rodar("2.1").stdout
        subs = set(re.findall(r"^SM (\S+) —", out, re.M))
        self.assertEqual(subs, {"2.1"})  # não inclui 2.10, 2.11...

    def test_modulo_inteiro(self):
        out = rodar("9").stdout
        subs = set(re.findall(r"^SM (\S+) —", out, re.M))
        self.assertEqual(subs, {f"9.{i}" for i in range(1, 8)})

    def test_busca_ignora_acentos(self):
        out = rodar("--busca", "protecao").stdout
        self.assertIn("SM 2.11 —", out)

    def test_submodulo_inexistente_sai_com_1(self):
        r = rodar("5.12")
        self.assertEqual(r.returncode, 1)
        self.assertIn("MPO", r.stdout)

    def test_data_invalida_da_mensagem_clara(self):
        r = rodar("6.7", "--data", "21/12/2026")
        self.assertEqual(r.returncode, 2)
        self.assertIn("AAAA-MM-DD", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_saida_mostra_data_do_instantaneo(self):
        self.assertRegex(rodar("6.7").stdout, r"instantâneo de \d{2}/\d{2}/\d{4}")


def bloco_proret(saida: str, sub: str, versao: str) -> str:
    """Linha 'versão … | … | situação' de um submódulo do Proret na saída do script."""
    m = re.search(rf"^Proret Submódulo {re.escape(sub)} — .*\n.*\n  (versão {re.escape(versao)} \|.*)$", saida, re.M)
    if not m:
        raise AssertionError(f"Proret {sub} v{versao} não aparece na saída:\n{saida}")
    return m.group(1)


class TesteProret(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.instantaneo = resolver.load(resolver.PRORET_TSV)

    def test_tsv_tem_instantaneo_e_campos_validos(self):
        self.assertIsNotNone(self.instantaneo)
        situacoes = {"vigente", "programada", "previsto", "cancelado", "revogado", "incorporado"}
        for r in self.rows:
            with self.subTest(sub=r["sub"], versao=r["versao"]):
                self.assertRegex(r["sub"], r"^\d{1,2}\.\d{1,2}A?$")
                self.assertIn(r["situacao"], situacoes)
                if r["situacao"] in ("vigente", "programada"):
                    self.assertRegex(r["versao"], r"^\d+\.\d+C?$")
                    self.assertRegex(r["ato"], r"^(REN|Despacho) nº [\d.]+/\d{4}$")
                if r["situacao"] == "programada":
                    resolver.parse_date(r["vigencia"])
                if r["situacao"] == "vigente":
                    self.assertTrue(r["url"].startswith("https://git.aneel.gov.br/"), r["url"])

    def test_ato_bate_com_o_nome_do_arquivo(self):
        for r in self.rows:
            if r["url"]:
                with self.subTest(sub=r["sub"]):
                    self.assertEqual(atualizar.ato_do_arquivo(r["url"]), r["ato"])
                    self.assertRegex(r["url"], rf"_[Vv]_?{re.escape(r['versao'])}_")

    def test_um_vigente_por_submodulo(self):
        vig = [r["sub"] for r in self.rows if r["situacao"] == "vigente"]
        self.assertEqual(len(vig), len(set(vig)))

    def test_casa_proret(self):
        self.assertTrue(resolver.casa_proret("2.5A", "2.5"))
        self.assertTrue(resolver.casa_proret("2.5", "2.5"))
        self.assertFalse(resolver.casa_proret("2.5", "2.5A"))
        self.assertFalse(resolver.casa_proret("2.10", "2.1"))
        self.assertTrue(resolver.casa_proret("9.8", "9"))
        self.assertFalse(resolver.casa_proret("10.4", "1"))

    def test_transmissao_modulo_9(self):
        out = rodar("--proret", "9", "--data", "2026-12-21").stdout
        self.assertEqual(set(re.findall(r"^Proret Submódulo (\S+) —", out, re.M)), {f"9.{i}" for i in range(1, 9)})
        self.assertIn("versão 1.2 | Despacho nº 3.606/2025", bloco_proret(out, "9.3", "1.2"))
        self.assertTrue(bloco_proret(out, "9.1", "4.4").endswith("VIGENTE"))
        self.assertIn("Despacho nº 1.567/2026", out)  # WACC
        self.assertIn("situação na página: cancelado", out)  # 9.5 e 9.6

    def test_fator_x_antes_e_depois_de_2027(self):
        antes = rodar("--proret", "2.5", "--data", "2026-12-31").stdout
        self.assertTrue(bloco_proret(antes, "2.5", "4.1").endswith("VIGENTE"))
        self.assertTrue(bloco_proret(antes, "2.5", "5.0").endswith("programada"))
        self.assertTrue(bloco_proret(antes, "2.5A", "4.0").endswith("programada"))
        depois = rodar("--proret", "2.5", "--data", "2027-01-01").stdout
        self.assertTrue(bloco_proret(depois, "2.5", "4.1").endswith("superada"))
        self.assertIn("REN nº 1.148/2026 | vigência 01/01/2027 | VIGENTE", bloco_proret(depois, "2.5", "5.0"))
        self.assertTrue(bloco_proret(depois, "2.5A", "4.0").endswith("VIGENTE"))

    def test_data_anterior_ao_instantaneo_avisa(self):
        self.assertIn("Data anterior ao instantâneo", rodar("--proret", "9.3", "--data", "2026-01-01").stdout)

    def test_busca_proret(self):
        out = rodar("--proret", "--busca", "TUST").stdout
        self.assertIn("Proret Submódulo 9.4 —", out)
        self.assertNotIn("SM ", out)  # não mistura com os Procedimentos de Rede

    def test_proret_inexistente_sai_com_1(self):
        self.assertEqual(rodar("--proret", "99.9").returncode, 1)

    def test_tema_resolve_proret(self):
        out = rodar("--tema", "receita anual permitida").stdout
        for sub in ("9.1", "9.2", "9.3", "10.4"):
            self.assertIn(f"Proret Submódulo {sub} —", out)
        out = rodar("--tema", "eficiencia energetica").stdout
        self.assertIn("PROPDI", out)
        self.assertIn("Proret Submódulo 5.6 —", out)

    def test_status_inclui_acervos_da_aneel(self):
        out = rodar("--status").stdout
        for nome in ("proret_vigentes.tsv", "aneel-proret.md", "aneel-propdi.md"):
            self.assertIn(nome, out)


PAGINA_FICTICIA = """<html><body><script>var x = "<a>";</script>
<p>Modificado em 15/12/2026</p>
<h3>Módulo 9: Concessionárias de Transmissão</h3>
<p>Submódulo 9.3 - Reajuste Tarifário Anual: <a href="https://git.aneel.gov.br/x/subm9.3/proret_submod_9.3_V_1.2_adsp20253606.pdf">versão vigente</a>
 | <a href="https://git.aneel.gov.br/x/-/tree/main/subm9.3">todas as versões</a></p>
<p>Outros atos decisórios:</p>
<br/>- Parâmetros do WACC: <a href="https://leis.org/x">Despacho (DSP) nº 1.567/2026</a> |
 <a href="https://git.aneel.gov.br/x/todas_DSP_9.3.pdf">todas as versões</a>
<p>Submódulo 9.5 - Cálculo da TUST: cancelado</p>
<h3>Módulo 2: Revisão Tarifária</h3>
<p>Submódulo 2.5 A - Fator X: <a href="https://git.aneel.gov.br/x/subm2.5A/Proret_Submod_2.5A_V_3.1_aren20241091.pdf">versão vigente</a>
 | <a href="https://git.aneel.gov.br/x/-/tree/main/subm2.5A">todas as versões</a> . OBS.: A versão 4.0 do Submódulo 2.5 A
 terá vigência a partir de 1º/1/2027, de acordo com a REN 1148/2026. Até essa data, considerar a versão 3.1.</p>
<p>Submódulo 2.10 - Rito Covid: <a href="https://git.aneel.gov.br/x/-/tree/main/subm2.10">todas as versões</a>
 | OBS.: este Submódulo foi revogado pelo Despacho 3.312/2026 .</p>
</body></html>"""


class TesteAtualizarProret(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.linhas, cls.modificado = atualizar.extrair(atualizar.texto_com_links(PAGINA_FICTICIA))
        cls.por = {(l["sub"], l["situacao"]): l for l in cls.linhas}

    def test_modificado_em(self):
        self.assertEqual(self.modificado, "15/12/2026")

    def test_vigente_com_ato_e_outros_atos(self):
        l = self.por[("9.3", "vigente")]
        self.assertEqual((l["versao"], l["ato"], l["modulo"]), ("1.2", "Despacho nº 3.606/2025", "Concessionárias de Transmissão"))
        self.assertTrue(l["pasta"].endswith("/subm9.3"))
        self.assertIn("parâmetros do WACC — Despacho nº 1.567/2026 (todas as versões: https://git.aneel.gov.br/", l["notas"])
        self.assertNotIn("leis.org", l["notas"])

    def test_programada_e_situacoes(self):
        l = self.por[("2.5A", "programada")]
        self.assertEqual((l["versao"], l["ato"], l["vigencia"], l["url"]), ("4.0", "REN nº 1.148/2026", "01/01/2027", ""))
        self.assertEqual(self.por[("2.5A", "vigente")]["versao"], "3.1")
        self.assertIn(("9.5", "cancelado"), self.por)
        self.assertEqual(self.por[("2.10", "revogado")]["notas"], "Revogado pelo Despacho nº 3.312/2026")

    def test_ato_do_arquivo(self):
        self.assertEqual(atualizar.ato_do_arquivo("x/Proret_Submod_2.1A_V_2.2_ren20251114.pdf"), "REN nº 1.114/2025")
        self.assertEqual(atualizar.ato_do_arquivo("x/proret_submod_9.1_V_4.4_aren20241096.pdf"), "REN nº 1.096/2024")
        self.assertEqual(atualizar.ato_do_arquivo("x/sem_ato.pdf"), "")

    def test_escrever_gera_tsv_que_o_resolver_le(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            caminho = pathlib.Path(d) / "p.tsv"
            caminho.write_text(atualizar.escrever(self.linhas, self.modificado, dt.date(2026, 12, 21)), encoding="utf-8")
            rows, inst = resolver.load(caminho)
        self.assertEqual(inst, dt.date(2026, 12, 21))
        self.assertEqual(len(rows), len(self.linhas))

    def test_indice_versionado_em_dia_com_o_gerador(self):
        """O TSV do repositório tem o formato que o gerador produz (mesmas colunas, cabeçalho)."""
        texto = resolver.PRORET_TSV.read_text(encoding="utf-8")
        self.assertIn("\t".join(atualizar.CAMPOS), texto)
        self.assertTrue(texto.startswith("# instantaneo: "))


class TesteAvisoInstantaneo(unittest.TestCase):
    base = dt.date(2026, 12, 20)

    def test_indice_recente_sem_atencao(self):
        msg = resolver.aviso_instantaneo(self.base, self.base + dt.timedelta(days=60))
        self.assertFalse(msg.startswith("ATENÇÃO"), msg)

    def test_indice_velho_com_atencao(self):
        msg = resolver.aviso_instantaneo(self.base, self.base + dt.timedelta(days=61))
        self.assertTrue(msg.startswith("ATENÇÃO"), msg)
        self.assertIn("ons.org.br", msg)

    def test_sem_data_com_atencao(self):
        self.assertTrue(resolver.aviso_instantaneo(None, self.base).startswith("ATENÇÃO"))


class TesteFontesOficiais(unittest.TestCase):
    """SKILL.md e README listam os mesmos seis acervos, com as fontes oficiais definidas pelo mantenedor."""
    FONTES = {
        "RSTE": "https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm?ref_type=heads",
        "Proret": "https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/proret?ref_type=heads",
        "PROPDI": "https://leis.org/aneel/lei/resolucao-normativa/2022/1045/resolucao-normativa-n-1045-2022-"
                  "estabelece-os-procedimentos-do-programa-de-pesquisa-desenvolvimento-e-inovacao-propdi-do-"
                  "setor-eletrico/?termo=1045%2F2022",
    }

    @staticmethod
    def tabela(texto):
        """{acervo: fonte} da primeira tabela cujo cabeçalho começa com '| Acervo |'."""
        linhas = texto.split("| Acervo |", 1)[1].splitlines()[2:]
        fontes = {}
        for linha in linhas:
            if not linha.startswith("|"):
                break
            celulas = [c.strip() for c in linha.strip("|").split("|")]
            fontes[celulas[0]] = celulas[1]
        return fontes

    def test_skill_e_readme_iguais(self):
        skill = self.tabela((SKILL / "SKILL.md").read_text(encoding="utf-8"))
        readme = self.tabela((RAIZ / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(len(skill), 6)
        self.assertEqual(sorted(skill.values()), sorted(readme.values()))

    def test_fontes_da_aneel(self):
        skill = self.tabela((SKILL / "SKILL.md").read_text(encoding="utf-8"))
        for sigla, url in self.FONTES.items():
            with self.subTest(acervo=sigla):
                linha = [a for a in skill if f"({sigla}" in a]
                self.assertEqual(len(linha), 1, skill)
                self.assertEqual(skill[linha[0]], url)
        self.assertFalse([a for a in skill if "PROPEE" in a], "o PROPEE está fora dos acervos")
        for nome, url in (("aneel-rste.md", self.FONTES["RSTE"]), ("aneel-proret.md", self.FONTES["Proret"]),
                          ("aneel-propdi.md", self.FONTES["PROPDI"])):
            texto = (SKILL / "references" / nome).read_text(encoding="utf-8")
            self.assertIn(f"Fonte oficial: {url}", texto, nome)


class TesteFormatoDaResposta(unittest.TestCase):
    """O tamanho da resposta direta no SKILL.md e nos critérios dos evals é o mesmo."""

    def test_graders_seguem_o_skill(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"Comece pela resposta direta \((\d+)–(\d+) frases\)", skill)
        self.assertIsNotNone(m, "SKILL.md deve dizer 'Comece pela resposta direta (N–M frases)'")
        self.assertEqual(m.groups(), ("3", "6"))
        esperado = f"resposta direta de {m.group(1)} a {m.group(2)} frases"
        graders = [g for g in (SKILL / "evals").glob("*/graders/*.md")
                   if "resposta direta de" in g.read_text(encoding="utf-8")]
        self.assertTrue(graders)
        for g in graders:
            with self.subTest(grader=str(g.relative_to(SKILL))):
                self.assertIn(esperado, g.read_text(encoding="utf-8"))


class TesteIndice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.instantaneo = resolver.load()

    def test_tsv_tem_data_do_instantaneo(self):
        self.assertIsNotNone(self.instantaneo)

    def test_campos_validos(self):
        for r in self.rows:
            with self.subTest(linha=r):
                self.assertRegex(r["sub"], r"^[1-9]\.\d{1,2}$")
                self.assertIn(r["tipo"], TIPOS)
                self.assertRegex(r["rev"], r"^\d{4}\.\d{2}\*?$")
                self.assertRegex(r["vigencia"], r"^\d{2}/\d{2}/\d{4}( \(Retificado\))?$")
                resolver.parse_date(r["vigencia"])
                self.assertTrue(r["url"].startswith("https://"), r["url"])
                self.assertTrue(r["titulo"].strip())

    def test_sem_linhas_duplicadas(self):
        chaves = [(r["sub"], r["tipo"], r["rev"]) for r in self.rows]
        self.assertEqual(len(chaves), len(set(chaves)))

    def test_submodulos_do_mpo_fora_do_indice(self):
        subs = {r["sub"] for r in self.rows}
        self.assertFalse(subs & {f"5.{i}" for i in range(11, 16)})

    def test_md_em_dia_com_tsv(self):
        r = subprocess.run([sys.executable, str(GERADOR), "--check"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_mapa_de_temas_cita_submodulos_existentes(self):
        subs = {r["sub"] for r in self.rows} | {f"5.{i}" for i in range(11, 16)}
        texto = (SKILL / "references" / "mapa-temas.md").read_text(encoding="utf-8")
        citados = set(re.findall(r"SM (\d+\.\d+)", texto))
        for linha in texto.splitlines():  # coluna "Procedimentos de Rede": "SM 2.12; 2.15; 2.16"
            cols = linha.split("|")
            if len(cols) > 4:
                citados |= set(re.findall(r"(?<![\d.])(\d\.\d{1,2})(?![\d.])", cols[3]))
        self.assertEqual(citados - subs, set())

    def test_exemplo_do_skill_md_bate_com_o_indice(self):
        texto = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"Submódulo (\d+\.\d+) .*?, (\w+), rev\. ([\d.]+), vigente desde (\d{2}/\d{2}/\d{4})", texto)
        self.assertIsNotNone(m)
        sub, tipo, rev, vig = m.groups()
        self.assertTrue(any(r["sub"] == sub and r["tipo"] == tipo and r["rev"] == rev
                            and r["vigencia"].startswith(vig) for r in self.rows))


if __name__ == "__main__":
    unittest.main()
