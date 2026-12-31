"""Testes locais da interface neutra e dos dados de demonstração."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from ferramentas import adaptador
from ferramentas import contexto

BASE = Path(__file__).resolve().parents[1]


class Portabilidade(unittest.TestCase):
    def test_cinco_comandos(self):
        with patch("subprocess.run", side_effect=AssertionError("execução indevida")):
            for cmd in adaptador.PERMITIDOS:
                a = adaptador.propor({"command": cmd})
                self.assertEqual(a, adaptador.propor({"argv": cmd.split()}))
                self.assertEqual(a["proposta"], ["rtk", *cmd.split()])
                self.assertIs(a["executado"], False)

    def test_entradas_invalidas(self):
        for obj in (None, [], {"command": "ls; exit"}, {"command": "git add ."},
                    {"argv":["ls -la"]}, {"argv": [["ls"]]}, {"argv": []},
                    {"command": "ls", "cwd": "/"}):
            self.assertIsNone(adaptador.propor(obj))

    def test_sem_pacotes(self):
        p = subprocess.run([sys.executable,"-S",str(BASE/"ferramentas/contexto.py"),"demo"],
                           capture_output=True, text=True, check=True)
        self.assertIn("50/75",p.stdout)
        self.assertIn("917",p.stdout)

    def test_json_por_stdin(self):
        p = subprocess.run([sys.executable,"-S",str(BASE/"ferramentas/adaptador.py")],
                           input='{"argv":["git","status"]}',capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p.stdout)["proposta"], ["rtk","git","status"])

    def test_sem_rtk(self):
        with patch("ferramentas.contexto.executar", side_effect=FileNotFoundError):
            self.assertEqual(contexto.conferir(BASE/"exemplos"), contexto.nomes(BASE/"exemplos"))

    def test_nomes_ambiguos(self):
        with patch("ferramentas.contexto.os.listdir", return_value=["linha\nnova"]), patch("ferramentas.contexto.executar") as run:
            self.assertEqual(json.loads(contexto.conferir(".")), "linha\nnova")
            run.assert_not_called()

    def test_dados_da_demo(self):
        src = (BASE/"paineis/demo.html").read_text(encoding="utf8")
        dados = json.loads(src.split("const samples=",1)[1].split(";",1)[0])
        self.assertEqual(dados, json.loads((BASE/"resultados/medidas.json").read_text())["medidas"])
        self.assertEqual(dados["rtk"]["tokens"]+dados["recall"]["tokens"],dados["rtk_com_recall"]["tokens"])
        self.assertTrue(dados["rtk_com_recall"]["exato"])

    def test_argumentos_do_hook_com_espacos(self):
        evento = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                  "tool_input": {"command": "git diff --stat"}}
        retorno = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                   "permissionDecision": "allow", "updatedInput": {"command": "rtk git diff --stat"}}}
        for caminho in [r"C:\Program Files\RTK\rtk.exe", "/pasta com espaços/bin/rtk"]:
            with self.subTest(caminho=caminho), patch("ferramentas.adaptador.shutil.which", return_value=caminho), \
                    patch("ferramentas.adaptador.subprocess.run") as executar:
                executar.return_value.stdout = json.dumps(retorno)
                resultado = adaptador.propor_codex(evento)
                self.assertEqual(resultado["argv"], [caminho, "git", "diff", "--stat"])
                executar.assert_called_once()
                self.assertEqual(executar.call_args.args[0], [caminho, "hook", "codex"])

    def test_integracao_sem_ls(self):
        from tests.integracao import Integracao
        with patch("tests.integracao.shutil.which", side_effect=lambda nome: None if nome == "ls" else nome):
            with self.assertRaisesRegex(AssertionError, "Falta ls no PATH"):
                Integracao().setUp()

    def test_uso_sem_laboratorio_ou_pacotes(self):
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as pasta:
            def chamar(*args, entrada=""):
                return subprocess.run([sys.executable, "-B", "-S", *args], input=entrada,
                                      cwd=pasta, timeout=10, text=True, capture_output=True,
                                      check=True).stdout
            for nome in ("dados_json.py", "contexto.py"):
                shutil.copyfile(BASE / "ferramentas" / nome, Path(pasta) / nome)
            nomes = chamar("contexto.py", "nomes", ".")
            self.assertEqual(list(map(json.loads, nomes.splitlines())), ["contexto.py", "dados_json.py"])
            evento = '{"id":"x","estado":"A"}\n'
            self.assertEqual(len(chamar("contexto.py", "eventos", entrada=evento*2).splitlines()), 1)
            self.assertIn("import json", chamar("contexto.py", "trechos", "dados_json.py", "import json"))
            (Path(pasta) / "contexto.py").unlink()
            shutil.copyfile(BASE / "ferramentas/adaptador.py", Path(pasta) / "adaptador.py")
            self.assertEqual(json.loads(chamar("adaptador.py", "git", "status"))["proposta"],
                             ["rtk", "git", "status"])
