"""Regressões do ensaio com consultas escolhidas pelos agentes."""
from decimal import Decimal
import unittest

from laboratorio.auditar_agentes import auditar, avaliar, conferir, custo, ler, somar


class Agentes(unittest.TestCase):
    def test_totais(self):
        linhas = conferir()
        self.assertEqual(len(linhas), 8)
        for modo, valores in (("sem", (8, 20, 20213, 3, 3)), ("com", (13, 21, 51510, 4, 3))):
            t = somar(linhas, modo)
            self.assertEqual(tuple(t[k] for k in ("chamadas","leituras","total","conteudo","contrato")), valores)

    def test_cache_incluso(self):
        self.assertEqual(custo(16152,1792,4061),Decimal("0.0018383904"))
        self.assertEqual(custo(45511,24320,5999),Decimal("0.002740404"))
        with self.assertRaises(ValueError):
            custo(3,4,10)

    def test_rejeitar_sessao_incompleta(self):
        with self.assertRaises(ValueError):
            list(auditar(ler("protocolo"),ler("gabarito"),ler("sessoes")[:-1]))

    def test_pedido_trocado(self):
        p = ler("protocolo")
        p["casos"]["1"]["fontes"]["nomes"] = "outro"
        with self.assertRaisesRegex(ValueError, "Pedido"):
            list(auditar(p, ler("gabarito"), ler("sessoes")))

    def test_total_duplo(self):
        sessoes = ler("sessoes")
        c = sessoes[0]["chamadas"][1]
        c["total"] += c["cache"]
        with self.assertRaisesRegex(ValueError, "duplicado"):
            list(auditar(ler("protocolo"), ler("gabarito"), sessoes))

    def test_entrega_e_formato(self):
        g = ler("gabarito")["4"]
        self.assertEqual(avaliar(g,g),(1,0))
        self.assertEqual(avaliar({"final":dict(g,linhas=[299,50])},g),(1,1))
        for mudanca in (dict(linhas=[299]),dict(linhas=[299,50,50]),dict(estados=["C","B"])):
            self.assertEqual(avaliar({"final":dict(g,**mudanca)},g),(0,0))
