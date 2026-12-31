"""Confere o exemplo do GitHub e a tabela principal com os registros das sessões."""
import json
import re
import unittest
import xml.etree.ElementTree as ET

from laboratorio.avaliar_v2 import BASE as EXPERIMENTOS, arquivos, resumo, revisar

BASE = EXPERIMENTOS.parent


def ler(nome):
    return (BASE / nome).read_text(encoding="utf-8")


class Documentacao(unittest.TestCase):
    def test_log_e_figura(self):
        protocolo, gabaritos, _, _ = arquivos("confirmacao")
        original = ler("exemplos/lote-93.jsonl")
        fontes = protocolo["casos"]["6"]["fontes"]
        self.assertEqual(original.splitlines(), fontes["log"].splitlines())
        figura = ET.parse(BASE / "midia/lote-93.svg").getroot()
        descricao = figura.findtext("{*}desc")
        self.assertTrue(figura.findtext("{*}title"))
        for dados, vezes in [(original, 5), (fontes["mudancas"], 2)]:
            estados = [e["estado"] for e in map(json.loads, dados.splitlines()) if e["id"] == "A"]
            self.assertEqual(estados.count("A"), vezes)
            self.assertIn(" ".join(estados), descricao)
        self.assertEqual(gabaritos["6"]["ocorrencias"], 5)

    def test_resultados_publicados(self):
        sessoes = revisar(*arquivos("confirmacao"))
        totais = resumo(sessoes)
        inicio = ler("README.md").replace("**", "")
        caso = ler("docs/caso-93.md")
        modos = ("sem", "v1", "v2")
        for titulo, chave, unidade in [
            ("Entregas completas", "contrato", "/6"),
            ("Tokens de entrada e saída", "total", ""),
            ("Chamadas ao modelo", "chamadas", ""),
        ]:
            valores = [f"{totais[m][chave]:,}".replace(",", ".") + unidade for m in modos]
            self.assertIn("| " + " | ".join([titulo, *valores]) + " |", inicio)
        for linha in sessoes:
            if linha["caso"] == "6":
                valor = f"{linha['total']:,}".replace(",", ".")
                self.assertIn(f"| {valor} |", inicio)
                self.assertIn(f"| {valor} |", caso)

    def test_ancoras_e_secoes(self):
        for doc in [BASE / "README.md", *BASE.glob("docs/*.md")]:
            texto = doc.read_text(encoding="utf-8")
            self.assertEqual(texto.count("<details>"), texto.count("</details>"), doc)
            for nome, ancora in re.findall(r"\]\(([^)#:]*)#([^)]+)\)", texto):
                alvo = doc.parent / nome if nome else doc
                titulos = re.findall(r"^#+ (.+)$", alvo.read_text(encoding="utf-8"), re.M)
                self.assertIn(ancora, [re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-")
                                      for t in titulos], doc)
