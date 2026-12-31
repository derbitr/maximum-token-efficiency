"""Falhas reais reproduzidas sem rede, hook, Git ou instalação do RTK."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ferramentas import adaptador
from ferramentas import contexto
from ferramentas.dados_json import ler_json
from laboratorio import medir

BASE = Path(__file__).resolve().parents[1]


class Regressao(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="teste com espaço ")
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)

    def cli(self, arquivo, *args, entrada=""):
        return subprocess.run([sys.executable, "-S", str(BASE / "ferramentas" / arquivo), *args],
                              cwd=self.pasta, capture_output=True, text=True,
                              input=entrada, timeout=15)

    def test_comando_duplicado(self):
        resposta = self.cli("adaptador.py", entrada='{"command":"git status","command":"ls"}')
        self.assertNotEqual(resposta.returncode, 0)
        self.assertEqual(resposta.stdout, "")
        self.assertNotIn("Traceback", resposta.stderr)

    def test_duplicata_interna_e_numeros_invalidos(self):
        for valor in ('{"obj":{"id":"a","id":"b"}}', 'NaN', 'Infinity', '-Infinity', '1e9999'):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                ler_json(valor)

    def test_evento_ambiguo(self):
        for linha in ('{"id":" "}', '{"id":"a","id":"b"}', '{"id":"c","v":NaN}'):
            with self.assertRaises(ValueError):
                list(contexto.eventos([linha]))

    def test_eventos_do_exemplo(self):
        texto = (BASE / "exemplos/estados.jsonl").read_text(encoding="utf-8")
        resposta = self.cli("contexto.py", "eventos", entrada=texto)
        self.assertEqual(resposta.returncode, 0)
        self.assertEqual([json.loads(s)["estado"] for s in resposta.stdout.splitlines()],
                         ["A", "B", "A"])

    def test_sem_proposta_do_hook(self):
        evento = dict(tool_name="Bash", hook_event_name="PreToolUse",
                      tool_input={"command": "ls"})
        with patch("ferramentas.adaptador.shutil.which", return_value="rtk"), \
                patch("ferramentas.adaptador.subprocess.run", return_value=SimpleNamespace(stdout="")):
            self.assertIsNone(adaptador.propor_codex(evento))

    def test_stderr_textual(self):
        saida = subprocess.CompletedProcess(["x"], 0, b"ok", b"aviso")
        with patch("ferramentas.contexto.subprocess.run", return_value=saida), redirect_stderr(io.StringIO()) as log:
            self.assertEqual(contexto.executar(["x"], self.pasta), "ok")
            self.assertEqual(log.getvalue(), "aviso")
            saida.returncode = 7
            with self.assertRaises(subprocess.CalledProcessError) as erro:
                contexto.executar(["x"], self.pasta)
            self.assertEqual(erro.exception.returncode, 7)

    def test_pasta_vazia(self):
        with patch("ferramentas.contexto.executar") as run, redirect_stderr(io.StringIO()) as log:
            self.assertEqual(contexto.conferir(self.pasta), "")
            self.assertEqual(log.getvalue(), "")
            run.assert_not_called()
        with patch("ferramentas.contexto.os.listdir", side_effect=[[], ["novo"]]):
            with self.assertRaises(RuntimeError):
                contexto.conferir(self.pasta)

    def test_rtk_interrompido(self):
        (self.pasta / "a").touch()
        for erro in (subprocess.TimeoutExpired("rtk", 15), subprocess.CalledProcessError(1, "rtk")):
            with patch("ferramentas.contexto.executar", side_effect=erro), redirect_stderr(io.StringIO()) as log:
                self.assertEqual(contexto.conferir(self.pasta), '"a"\n')
                self.assertIn("JSONL", log.getvalue())

    def test_pasta_muda_na_falha(self):
        with patch("ferramentas.contexto.os.listdir", side_effect=[["a"], ["b"]]), \
                patch("ferramentas.contexto.executar", side_effect=FileNotFoundError):
            with self.assertRaises(RuntimeError):
                contexto.conferir(self.pasta)

    def test_nao_sobrescrever_amostra(self):
        arquivo = self.pasta / "amostra-000.md"
        arquivo.write_bytes(b"existente")
        with patch("laboratorio.medir.shutil.which", return_value="teste"), self.assertRaises(ValueError):
            medir.comparar(1, self.pasta)
        self.assertEqual(arquivo.read_bytes(), b"existente")

    def test_limites_cli(self):
        for campo, valor in [("--arquivos", "0"), ("--arquivos", "1001"),
                             ("--preco-milhao", "nan"), ("--preco-milhao", "-1")]:
            resposta = subprocess.run(
                [sys.executable, "-B", "-S", "-m", "laboratorio.medir",
                 "--saida", str(self.pasta / "medicao"), campo, valor],
                cwd=BASE, capture_output=True, text=True, timeout=15)
            self.assertIn("tarifa finita", resposta.stderr)
            self.assertEqual(resposta.returncode, 2)
            self.assertFalse((self.pasta / "medicao").exists())

    def test_recuperacao_expirada(self):
        falso = SimpleNamespace(__version__="teste",
                                get_encoding=lambda _: SimpleNamespace(encode_ordinary=list))
        with patch.dict(sys.modules, tiktoken=falso), \
                patch("laboratorio.medir.shutil.which", return_value="teste"), \
                patch("laboratorio.medir.recuperar", side_effect=subprocess.TimeoutExpired("rtk", 15)), \
                patch("laboratorio.medir.executar", side_effect=["amostra-000.md\n", "corte\n",
                                                     "amostra-000.md\n", "rtk teste"]):
            rel, textos = medir.comparar(1, self.pasta)
        self.assertIn("erro", rel)
        self.assertFalse(rel["medidas"]["rtk_com_recall"]["exato"])
        self.assertEqual(textos["recall"], "")

    def test_anonimizacao(self):
        texto = "-rw-r--r-- 1 pessoa equipe 6 Jan 01 12:30 amostra-000.md\n"
        texto += "[+1 hidden: rtk recall 12345678]\n"
        saida = medir.limpar(texto)
        self.assertIn("user group", saida)
        self.assertIn("recall <ID>", saida)
        for dado in ("pessoa", "equipe", "12345678"):
            self.assertNotIn(dado, saida)

    def test_guia_na_pasta_errada(self):
        resposta = self.cli("contexto.py", "trechos", "ausente.md", "teste")
        self.assertNotEqual(resposta.returncode, 0)
        self.assertNotIn("Traceback", resposta.stderr)
