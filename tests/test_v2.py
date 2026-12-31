"""Testa as evidências, as três condições e as contraprovas sem rede."""
from collections import Counter
from copy import deepcopy
from itertools import groupby
import json
import unittest

from laboratorio.avaliar_v2 import BASE, HASHES, arquivos, painel, preferir_v2, resumo, revisar
from laboratorio.auditar_agentes import avaliar


class ComparacaoV2(unittest.TestCase):
    def test_totais(self):
        for nome, esperado in (
            ("v2", [(52509,3), (39109,1), (45091,4)]),
            ("confirmacao", [(43411,5), (32730,4), (36796,6)])
        ):
            linhas = revisar(*arquivos(nome))
            self.assertEqual(len(linhas),18)
            r = resumo(linhas)
            self.assertEqual([(v["total"], v["contrato"]) for v in r.values()], esperado)
            self.assertFalse(preferir_v2(r))

    def test_criterio_de_preferencia(self):
        r = resumo(revisar(*arquivos("confirmacao")))
        r["v2"].update(total=1, usd=0)
        self.assertTrue(preferir_v2(r))
        for chave, valor in [("total",32730),("usd",r["v1"]["usd"]),("contrato",4),("decisao",5)]:
            mod = deepcopy(r)
            mod["v2"][chave] = valor
            self.assertFalse(preferir_v2(mod))

    def test_versao_e_ordem(self):
        p,g,s,v = arquivos("confirmacao")
        with self.assertRaisesRegex(ValueError, "Versão"):
            revisar(p,g,s,v+" ")
        p["ordem"]["1"] = p["ordem"]["2"]
        with self.assertRaisesRegex(ValueError, "Ordem"):
            revisar(p,g,s,v)

    def test_fontes(self):
        for nome in HASHES:
            p,g,_,_ = arquivos(nome)
            for k,caso in p["casos"].items():
                alvo = g[k]
                m = caso["fontes"]
                base = "pacote" if nome == "v2" else "modulo"
                inventario = Counter(map(json.loads,m["nomes"].splitlines()))
                manifesto = Counter(f"{base}-{j:03}.txt" for j in range(75))
                self.assertEqual(sorted((manifesto-inventario).elements()), alvo["ausentes"])
                self.assertEqual(sorted((inventario-manifesto).elements()), alvo["extras"])
                self.assertEqual(m["resumo"]+m["complemento"], m["conferir"])
                for t, n in zip(("lote","normas"), alvo["linhas"]):
                    self.assertIn(m["relatorio"].splitlines()[n-1],m[t].splitlines())
                log = list(map(json.loads, m["log"].splitlines()))
                seq = [v["estado"] for v in log if v["id"]=="A"]
                self.assertEqual([k for k,_ in groupby(seq)], alvo["estados"])
                if "ocorrencias" in alvo:
                    self.assertEqual(seq.count(seq[0]),alvo["ocorrencias"])
                if "bytes" in alvo:
                    arq = f"{base}-{68+int(k):03}.txt"
                    self.assertIn(arq,caso["tarefa"])
                    self.assertEqual([int(l.split()[4]) for l in m["pasta"].splitlines()
                                      if l.endswith(" "+arq)], [alvo["bytes"]])

    def test_campos_adicionais(self):
        gold = arquivos("confirmacao")[1]["3"]
        for k in ("ocorrencias", "bytes"):
            for x in (True,1.2,gold[k]+1):
                self.assertEqual(avaliar({"final":dict(gold,**{k:x})},gold),(0,0))

    def test_resposta_vazia_conta_como_falha(self):
        linhas = revisar(*arquivos("confirmacao"))
        vazia = [v for v in linhas if v["leituras"]==0]
        self.assertEqual(len(vazia),1)
        self.assertEqual((vazia[0]["contrato"],vazia[0]["total"]),(0,941))

    def test_resposta_final_invalida(self):
        p, g, sessoes, candidata = arquivos("confirmacao")
        for valor in (None, [], 0, "liberar"):
            sessoes[0]["chamadas"][-1]["resposta"] = json.dumps({"final": valor})
            r = revisar(p, g, sessoes, candidata)[0]
            self.assertEqual((r["contrato"], r["conteudo"], r["decisao"]), (0, 0, 0))

    def test_painel(self):
        html = (BASE.parent/"paineis/agentes.html").read_text(encoding="utf-8")
        self.assertEqual(json.JSONDecoder().raw_decode(html.split("const dados=",1)[1])[0], painel())
