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

spec = importlib.util.spec_from_file_location("resolver_vigente", RESOLVER)
resolver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolver)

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
