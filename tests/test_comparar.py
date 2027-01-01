"""Contraprovas do comparativo com o Harness. Sem DSH, RTK ou rede."""
from pathlib import Path
import json
import unittest
from laboratorio.comparar import ler, validar, transicoes, ROTAS
from ferramentas.contexto import eventos, trechos

BASE = Path(__file__).resolve().parents[1]


class Comparativo(unittest.TestCase):
    def setUp(self):
        self.amostra = ler("retornos.json")
        self.relatorio = ler("comparacao.json")
        self.dados = self.amostra["dados"]

    def test_resultados(self):
        validar(self.amostra, self.relatorio)
        r = self.relatorio["rotas"]
        self.assertEqual(len(ROTAS),11)
        self.assertEqual([k for k,v in r.items() if not v["completa"]],["so_resumo"])
        self.assertEqual(r["so_resumo"]["nomes"],50)
        self.assertEqual(r["unificado"]["eventos"],12)
        self.assertEqual(r["unificado"]["partes"],[917,103,120])

    def test_recuperacao_parcial_ou_incorreta(self):
        for chave, origem in [("conferir","resumo"), ("conferir","nomes"),
                              ("compacto","fluxo"), ("trechos","resumo")]:
            with self.subTest(chave=chave,origem=origem):
                anterior = self.dados[chave]
                self.dados[chave] = self.dados[origem]
                with self.assertRaises(ValueError):
                    validar(self.amostra, self.relatorio)
                self.dados[chave] = anterior

    def test_duplicata_em_vez_de_arquivo(self):
        d = self.dados["conferir"]
        d["texto"] = d["texto"].replace("amostra-074.md","amostra-073.md")
        with self.assertRaises(ValueError):
            validar(self.amostra, self.relatorio)

    def test_primeiro_estado_nulo(self):
        linha = '{"id":"a","estado":null}'
        self.assertEqual(transicoes(linha + "\n" + linha), [("a", None)])
        for ident in ([], None, "", "   "):
            with self.subTest(ident=ident), self.assertRaises(ValueError):
                transicoes(json.dumps({"id": ident, "estado": "fila"}))

    def test_repeticao_na_rota_com_recuperacao(self):
        for fonte, rota in (("eventos", "com_recall"), ("colunas", "nativo_especializado")):
            with self.subTest(rota=rota):
                amostra, relatorio = ler("retornos.json"), ler("comparacao.json")
                registro = amostra["dados"][fonte]
                registro["texto"] += registro["texto"].splitlines()[-1] + "\n"
                relatorio["rotas"][rota]["eventos"] += 1
                with self.assertRaisesRegex(ValueError, "doze mudanças"):
                    validar(amostra, relatorio)

    def test_transicao_perdida(self):
        d = self.dados["compacto"]
        linhas = d["texto"].splitlines()
        linhas[6] = linhas[4]
        d["texto"] = "\n".join(linhas)
        with self.assertRaises(ValueError):
            validar(self.amostra, self.relatorio)

    def test_reordena_campos(self):
        def texto(nome):
            return self.dados[nome]["texto"]
        for fonte, saida in (("fluxo","compacto"), ("invertido","teste_compacto")):
            recalculado = "\n".join(eventos(texto(fonte).splitlines(),compacto=True))+"\n"
            self.assertEqual(recalculado,texto(saida))
            self.assertEqual(transicoes(texto(fonte)),transicoes(recalculado))
        self.assertEqual(texto("compacto"),texto("teste_compacto"))
        self.assertEqual(len(texto("teste_colunas").splitlines()),60)

    def test_preserva_espacos_e_decimais(self):
        valores = ['{"id":"k  um","v":["a, b: c", 0.10000000000000001]}',
                   '{"v":["a, b: c",0.10000000000000001],"id":"k  um"}']
        self.assertEqual(list(eventos(valores,compacto=True)),
                         ['{"id":"k  um","v":["a, b: c",0.10000000000000001]}'])

    def test_excecao_distante(self):
        doc = (BASE/"exemplos/politica.txt").read_text(encoding="utf-8")
        self.assertNotIn("Suspensão",trechos(doc,"lote-47"))
        resposta = trechos(doc,"lote-47",tambem=["SUSPENSÃO GLOBAL"])
        self.assertIn("11  Suspensão",resposta)
        self.assertIn("2  O lote-47",resposta)
        for termo in [" ", "inexistente"]:
            with self.assertRaises(ValueError):
                trechos(doc,"lote-47",tambem=[termo])

    def test_janelas_sobrepostas(self):
        s = trechos("A\nB\nC\nD","B",tambem=["C","C"])
        self.assertEqual(s,"1  A\n2  B\n3  C\n4  D\n")

    def test_comparativo_e_documentacao(self):
        html = (BASE/"paineis/comparativo.html").read_text(encoding="utf-8")
        embutido = json.JSONDecoder().raw_decode(html.split("const rel=",1)[1])[0]
        self.assertEqual(embutido,self.relatorio)
        a,b = [self.relatorio["rotas"][k] for k in ("integral","unificado")]
        custo = sum(self.relatorio["skills"].values())
        x,y = a["retorno"]+a["comandos"],b["retorno"]+b["comandos"]+custo
        diferencas = [x0 - x1 for x0, x1 in zip(a["partes"], b["partes"], strict=True)]
        self.assertEqual(sum(diferencas), a["retorno"] - b["retorno"])
        inicio = (BASE / "README.md").read_text(encoding="utf-8")
        for n in [*diferencas, sum(diferencas)]:
            self.assertIn(format(n, ",").replace(",", "."), inicio)
        for arquivo in ("README.md","docs/harness.md"):
            guia = (BASE/arquivo).read_text(encoding="utf-8")
            for n in (x,y,a["retorno"],b["retorno"]):
                self.assertIn(format(n,",").replace(",","."),guia)
            for proporcao in (y/x,b["retorno"]/a["retorno"]):
                self.assertIn(format(1-proporcao,".2%").replace(".",","),guia)
