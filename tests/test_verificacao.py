"""Controles negativos do piloto e dos arquivos entregues."""
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ferramentas import contexto
from laboratorio import cobertura
from laboratorio.verificar import inventario, verificar

BASE = Path(__file__).resolve().parents[1]


class Verificacao(unittest.TestCase):
    def test_pacote_offline(self):
        verificar(BASE)

    def test_tokens_do_complemento_na_documentacao(self):
        original = Path.read_text

        def adulterar(caminho, *args, **kwargs):
            texto = original(caminho, *args, **kwargs)
            if caminho == BASE / "docs/laboratorio.md":
                return texto.replace("| 300 | 25 |", "| 301 | 25 |")
            return texto

        with patch.object(Path, "read_text", adulterar):
            with self.assertRaisesRegex(ValueError, "laboratório / recall"):
                verificar(BASE)

    def test_complemento_adulterado(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            shutil.copytree(BASE / "resultados", raiz / "resultados")
            (raiz / "paineis").mkdir()
            shutil.copyfile(BASE / "paineis/demo.html", raiz / "paineis/demo.html")
            p = raiz / "resultados" / "recall.txt"
            p.write_text(p.read_text().replace("amostra-050", "amostra-051"))
            with self.assertRaisesRegex(ValueError, "recall"):
                verificar(raiz)

    def test_pedaco_de_nome(self):
        for nome in ("copia-amostra-000.md", "amostra-000.md.bak"):
            self.assertFalse(inventario({"amostra-000.md"}, [nome])["exato"])

    def test_repetido(self):
        self.assertFalse(inventario({"amostra-000.md"}, ["amostra-000.md\n"*2])["exato"])

    def test_aviso_falso(self):
        with patch("ferramentas.contexto.executar") as run:
            for texto in ("arquivo rtk recall 12345678]", "[rtk recall 12345678]",
                          "[+1 hidden: rtk recall 12345678]\nmais texto"):
                self.assertEqual(contexto.recuperar(texto, BASE), "")
            run.assert_not_called()

    def test_formato_desconhecido(self):
        with patch("ferramentas.contexto.os.listdir", return_value=["a"]), \
                patch("ferramentas.contexto.executar", return_value="640  a  0B\nlinha extra\n"):
            self.assertEqual(contexto.conferir(BASE), '"a"\n')

    def test_pasta_com_corte(self):
        pasta = BASE / "resultados"
        resumo = (pasta / "rtk.txt").read_text().replace("<ID>", "12345678")
        extra = (pasta / "recall.txt").read_text()
        nomes = (pasta / "simples.txt").read_text().splitlines()
        with patch("ferramentas.contexto.os.listdir", return_value=nomes), \
                patch("ferramentas.contexto.executar", side_effect=[resumo, extra]):
            self.assertEqual(contexto.conferir(BASE), resumo + extra)

    def test_cobertura_com_falha(self):
        registros = [{"exato": True}, {"exato": False}]
        with patch("laboratorio.cobertura.ensaios", return_value=registros), patch("builtins.print") as log:
            with self.assertRaisesRegex(SystemExit, "Falha de cobertura"):
                cobertura.main()
            log.assert_called_once()
