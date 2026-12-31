"""Testes offline da passagem entre o RTK, os scripts e a skill pública."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import unittest

from laboratorio.comparar import ler, validar

BASE = Path(__file__).resolve().parents[1]


class Eficiencia(unittest.TestCase):
    def setUp(self):
        self.a = ler("retornos.json")
        self.r = ler("comparacao.json")

    def test_recuperacao_sem_script(self):
        d = self.a["dados"]
        self.assertEqual(d["resumo"]["texto"] + d["complemento"]["texto"],
                         d["conferir"]["texto"])
        self.assertEqual(len(d["complemento"]["texto"].splitlines()), 25)
        self.assertEqual(self.r["rotas"]["rtk_direto"]["partes"], [917, 7205, 1560])
        self.assertTrue(self.r["rotas"]["rtk_direto"]["completa"])

    def test_complemento_falso(self):
        for campo, valor in (("comando", "python3 contexto.py conferir lote"),
                             ("texto", self.a["dados"]["resumo"]["texto"])):
            a = deepcopy(self.a)
            a["dados"]["complemento"][campo] = valor
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                validar(a,self.r)

    def test_uma_skill(self):
        arquivos = list((BASE / "skills").rglob("SKILL.md"))
        self.assertEqual(arquivos, [BASE / "skills/eficiencia-de-tokens/SKILL.md"])
        self.assertEqual(self.r["skills"], {"eficiencia-de-tokens":396})
        self.assertEqual(sum(self.r["historico"].values()),1182)
        self.assertEqual({p.stem for p in (BASE/"docs/historico").glob("*.md")},
                         set(self.r["historico"]))

    def test_instrucao_duplicada(self):
        self.r["skills"].update(self.r["historico"])
        with self.assertRaises(ValueError):
            validar(self.a,self.r)

    def test_retomada_do_exemplo(self):
        def ler_trechos(*opcoes):
            return subprocess.run([sys.executable,"-B","-S","ferramentas/contexto.py","trechos",
                                   "exemplos/politica.txt","lote-47",*opcoes], cwd=BASE,
                                  capture_output=True,text=True,check=True,timeout=10).stdout
        parcial = ler_trechos()
        completa = ler_trechos("--tambem","suspensão global")
        self.assertIn("2  O lote-47",parcial)
        self.assertNotIn("11  Suspensão",parcial)
        for n in (2,11,12):
            fonte = (BASE/"exemplos/politica.txt").read_text(encoding="utf-8").splitlines()
            self.assertIn(f"{n}  {fonte[n-1]}",completa.splitlines())

    def test_custo_de_reuso(self):
        def custo(rota):
            v = self.r["rotas"][rota]
            return v["retorno"] + v["comandos"]
        ganho = custo("nativo") - custo("unificado")
        unica = sum(self.r["skills"].values())
        self.assertEqual([n*ganho-unica for n in (2,3)],[-34,147])
        self.assertEqual(ganho-unica,-215)
        self.assertEqual(7*ganho-sum(self.r["historico"].values()),85)
