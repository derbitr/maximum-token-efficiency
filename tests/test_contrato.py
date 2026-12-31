"""Executa os exemplos publicados e protege a precisão na rota eventos."""
import json
import re
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from ferramentas.contexto import eventos

BASE = Path(__file__).resolve().parents[1]


class Eventos(unittest.TestCase):
    def test_decimais_proximos(self):
        valores = ["0.1", "0.10000000000000001", "0.1"]
        linhas = ['{"id":"x","v":'+v+'}' for v in valores]
        self.assertEqual([json.loads(t, parse_float=Decimal)["v"] for t in eventos(linhas)],
                         list(map(Decimal, valores)))

    def test_estrutura_e_ordem(self):
        linhas = ['{"id":"x","a":[{"v":0.10,"k":"0.10"},null,true]}',
                  '{"a":[{"k":"0.10","v":0.10},null,true],"id":"x"}',
                  '{"id":"x","a":[{"v":0.10,"k":0.10},null,true]}']
        saida = list(eventos(linhas))
        self.assertEqual(len(saida), 2)
        self.assertIsInstance(json.loads(saida[0])["a"][0]["k"], str)
        self.assertIn('"v": 0.10', saida[1])

    def test_pequeno_e_invalido(self):
        saida = list(eventos(['{"id":"a","v":1e-400}', '{"id":"a","v":0.0}']))
        self.assertEqual(len(saida), 2)
        self.assertEqual(json.loads(saida[0], parse_float=Decimal)["v"], Decimal("1e-400"))
        for valor in ("1e9999", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                list(eventos(['{"id":"a","v":'+valor+'}']))

    def test_id_numerico_recusado(self):
        with self.assertRaises(ValueError):
            list(eventos(['{"id":1.1}']))


class Documentacao(unittest.TestCase):
    def test_exemplos(self):
        guia = (BASE/"docs/contratos.md").read_text(encoding="utf-8")
        exemplos = json.loads(re.search(r'```json\n(.*?)\n```',guia,re.S)[1])
        self.assertEqual({c["codigo"] for c in exemplos}, {0,1})
        for caso in exemplos:
            with self.subTest(caso=caso):
                p = subprocess.run([sys.executable,"-B","-S",str(BASE/"ferramentas/adaptador.py")],
                                   input=caso["entrada"],text=True,capture_output=True,timeout=10)
                self.assertEqual(p.returncode,caso["codigo"])
                if p.returncode:
                    self.assertEqual(p.stdout,"")
                    self.assertIn("Falha na leitura",p.stderr)
                else:
                    self.assertEqual(json.loads(p.stdout),caso["saida"])

    def test_links_locais(self):
        for p in [BASE/"README.md",*BASE.glob("docs/*.md"),*BASE.glob("skills/*/SKILL.md")]:
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding="utf-8")):
                if link.startswith(("https://","#")):
                    continue
                alvo = (p.parent/link.split("#")[0]).resolve()
                self.assertIn(BASE,alvo.parents)
                self.assertTrue(alvo.exists(),link)
