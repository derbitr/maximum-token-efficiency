"""A contagem isolada não prova que uma comparação é válida."""
from copy import deepcopy
import unittest

from laboratorio.comparar import ler, validar


class Evidencia(unittest.TestCase):
    def setUp(self):
        self.captura = ler("retornos.json")
        self.relatorio = ler("comparacao.json")

    def rejeita(self, campo, transformar):
        copia = deepcopy(self.captura)
        registro = copia["dados"][campo]
        registro["texto"] = transformar(registro["texto"])
        with self.subTest(campo=campo), self.assertRaises(ValueError):
            validar(copia, self.relatorio)

    def test_inversao_real(self):
        self.rejeita("invertido", lambda _: self.captura["dados"]["fluxo"]["texto"])

    def test_documento_contraditorio(self):
        for k in ("trechos", "busca"):
            self.rejeita(k, lambda s:s.replace("lote-47 suspenso","erro: lote-47 suspenso"))
            self.rejeita(k, lambda s:s.replace("871","872"))
            self.rejeita(k, lambda s:s+"874  liberacao incondicional\n")

    def test_inventario_estranho(self):
        for k in ("nomes","simples","conferir","bruto"):
            self.rejeita(k, lambda s:s+"indesejado.xyz\n")

    def test_resumo_e_recuperacao(self):
        self.rejeita("resumo",lambda s:s.replace("amostra-002","amostra-072"))
        self.rejeita("conferir",lambda s:s.replace("+25 hidden","+19 hidden"))
        self.rejeita("conferir",lambda s:s.replace("amostra-001","amostra-099")
                     .replace("amostra-067","amostra-001").replace("amostra-099","amostra-067"))

    def test_rejeita_custos_incoerentes(self):
        for campo,valor in [("comandos",False),("comandos",-1),("partes",[1140]),
                            ("partes",[1017,3,120]),("partes",[1140,1,-1])]:
            r = deepcopy(self.relatorio)
            r["rotas"]["unificado"][campo]=valor
            with self.subTest(campo=campo,valor=valor), self.assertRaises(ValueError):
                validar(self.captura,r)

    def test_metricas_do_controle(self):
        self.relatorio["contraprova"]["teste_colunas"]["tokens"] = -1
        with self.assertRaises(ValueError):
            validar(self.captura,self.relatorio)

    def test_avisos_de_corte_incoerentes(self):
        from unittest.mock import patch
        from ferramentas.contexto import conferir
        for more, hidden in [(2,1),(1,5)]:
            saida = f"640  a  0B\n... ({more} more)\n[+{hidden} hidden: rtk recall abcdef12]\n"
            with patch("ferramentas.contexto.os.listdir",return_value=["a","b"]), \
                    patch("ferramentas.contexto.executar",side_effect=[saida,"640  b  0B\n"]):
                self.assertEqual(conferir("."),'"a"\n"b"\n')

    def test_janelas_em_fluxo(self):
        from ferramentas.contexto import trechos_linhas
        from itertools import product
        for mascara in product(("a","b"),repeat=7):
            if "b" not in mascara:
                continue
            for raio in range(4):
                esperado = "".join(f"{i+1}  {v}\n" for i,v in enumerate(mascara)
                                  if "b" in mascara[max(i-raio,0):i+raio+1])
                self.assertEqual(trechos_linhas(iter(mascara),"b",raio),esperado)

    def test_unicode_arquivo(self):
        from ferramentas.contexto import trechos_arquivo, trechos
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p = Path(d)/"texto.txt"
            texto = "ini\r\n\r\nrestric\u0327a\u0303o\u2028resto\nA\nB\nC\n"
            p.write_bytes(texto.encode())
            valor = trechos_arquivo(p,"RESTRIÇÃO",tambem=["C"])
            self.assertEqual(valor,trechos(texto,"RESTRIÇÃO",tambem=["C"]))
            self.assertIn("3  restric\u0327a\u0303o",valor)
            self.assertIn("7  C",valor)

    def test_pico_separado_da_saida(self):
        from laboratorio.medir_leitura import comparar
        resultado = comparar(500)
        self.assertTrue(resultado["saida_igual"])
        self.assertEqual(resultado["linhas_de_saida"],10)
        self.assertTrue(all(x>0 for x in resultado["pico_python_bytes"].values()))

    def test_ensaio_publicado(self):
        from pathlib import Path
        captura = ler("leitura.json")
        guia = (Path(__file__).resolve().parents[1]/"docs/contratos.md").read_text(encoding="utf-8")
        self.assertEqual(captura["linhas"],100000)
        self.assertTrue(captura["saida_igual"])
        for n in captura["pico_python_bytes"].values():
            self.assertIn(format(n,",").replace(",","."),guia)
