"""Exercita o RTK instalado em uma pasta Git temporária, sem instalar hooks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from ferramentas.adaptador import propor, propor_codex
from ferramentas.contexto import conferir


class Integracao(unittest.TestCase):
    def setUp(self):
        for comando in ("rtk", "git", "ls"):
            if not shutil.which(comando):
                self.fail(f"Falta {comando} no PATH. Use Linux ou WSL com GNU ls, Git e RTK.")
        tmp = tempfile.TemporaryDirectory(prefix="rtk teste ")
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name).resolve()

    def executar(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(LC_ALL="C", NO_COLOR="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        return subprocess.run(args, cwd=self.pasta, env=env, check=True, timeout=20,
                              capture_output=True, encoding="utf-8").stdout

    def test_cinco_rotas(self):
        self.executar("git", "init", "-q", "-b", "main", "--template=")
        guia = self.pasta / "guia.md"
        guia.write_bytes(b"linha\n")
        self.executar("git", "add", "guia.md")
        self.executar("git", "-c", "user.name=Teste", "-c", "user.email=teste@localhost",
                      "commit", "-qm", "Primeiro exemplo")
        guia.write_bytes(b"linha\nnovo\n")
        (self.pasta / "rascunho.md").write_bytes(b"texto\n")
        estado = self.executar("git", "status", "--porcelain")
        for cmd, termos in [
            ("ls", ["guia.md", "rascunho.md"]),
            ("ls -la", ["guia.md", "rascunho.md", ".git"]),
            ("git status", ["guia.md", "rascunho.md"]),
            ("git diff --stat", ["guia.md"]),
            ("git log --oneline -5", ["Primeiro exemplo"]),
        ]:
            with self.subTest(comando=cmd):
                sugestao = propor({"command": cmd})
                esperado = ["rtk", *cmd.split()]
                self.assertEqual(sugestao["proposta"], esperado)
                # O teste executa só os casos fixos acima, sem usar texto do hook.
                original = self.executar(*cmd.split())
                resumo = self.executar(*esperado)
                for termo in termos:
                    self.assertIn(termo, original)
                    self.assertIn(termo, resumo)
        self.assertEqual(self.executar("git", "status", "--porcelain"), estado)

    def test_eventos_codex(self):
        casos = Path(__file__).resolve().parents[1] / "resultados" / "propostas.json"
        for caso in json.loads(casos.read_text(encoding="utf-8")):
            with self.subTest(comando=caso["entrada"]):
                evento = dict(session_id="teste", cwd=str(self.pasta),
                              transcript_path=str(self.pasta / "teste.jsonl"),
                              permission_mode="default", tool_use_id="exemplo",
                              tool_name="Bash", hook_event_name="PreToolUse",
                              tool_input={"command": caso["entrada"]})
                resposta = propor_codex(evento)
                self.assertIsNotNone(resposta, "O hook local não propôs uma alteração.")
                self.assertEqual(resposta["comando_original"], caso["entrada"])
                self.assertEqual(resposta["argv"], [shutil.which("rtk"), *caso["entrada"].split()])

    def test_conferir_com_recuperacao(self):
        for i in range(75):
            (self.pasta / f"amostra-{i:03d}.md").write_bytes(b"Teste\n")
        texto = conferir(self.pasta)
        self.assertIn("hidden: rtk recall", texto, "A versão local não reproduziu o corte.")
        for i in range(75):
            self.assertEqual(texto.count(f"amostra-{i:03d}.md"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
