import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import subprocess
from ferramentas import adaptador
from ferramentas import contexto as c


class Testes(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.pasta = Path(pasta.name)
        self.addCleanup(pasta.cleanup)

    def test_nomes(self):
        itens = ["a b", "ç", ".oculto", "linha\nnova", '"fim"', "-opcao"]
        with patch("ferramentas.contexto.os.listdir", return_value=itens):
            self.assertEqual(list(map(json.loads, c.nomes(self.pasta).splitlines())), sorted(itens))

    def test_nomes_em_disco(self):
        itens = ["a b", "ç", ".oculto", "-opcao"]
        for item in itens:
            (self.pasta/item).touch()
        self.assertEqual(list(map(json.loads, c.nomes(self.pasta).splitlines())), sorted(itens))

    def test_vazio(self):
        self.assertEqual(c.nomes(self.pasta), "")

    def test_recuperar(self):
        with patch("ferramentas.contexto.executar", return_value="resto") as run:
            self.assertEqual(c.recuperar("[+1 hidden: rtk recall 12345678]\n", self.pasta), "resto")
            run.assert_called_once_with(["rtk", "recall", "12345678"], self.pasta)

    def test_sem_id(self):
        with patch("ferramentas.contexto.executar") as run:
            self.assertEqual(c.recuperar("[rtk recall x; comando]", self.pasta), "")
            run.assert_not_called()

    def test_cobertura(self):
        (self.pasta/"a").touch()
        (self.pasta/"b").touch()
        with patch("ferramentas.contexto.executar", side_effect=["640  a  0B\n[+1 hidden: rtk recall 12345678]\n", "640  b  0B\n"]):
            self.assertTrue(c.conferir(self.pasta).endswith("640  b  0B\n"))

    def test_recall_indisponivel(self):
        (self.pasta/"a").touch()
        with patch("ferramentas.contexto.executar", side_effect=["[+1 hidden: rtk recall 12345678]", subprocess.CalledProcessError(1, "rtk")]):
            self.assertEqual(c.conferir(self.pasta), '"a"\n')

    def test_pasta_mudou(self):
        with patch("ferramentas.contexto.executar",return_value=""), patch("ferramentas.contexto.os.listdir",side_effect=[["a"],["b"]]):
            with self.assertRaises(RuntimeError):
                c.conferir(self.pasta)

    def test_repeticao(self):
        estado = ['{"id":"a","v":1}', '{"v":1,"id":"a"}','{"id":"b","v":2}',
                  '{"id":"a","v":2}','{"id":"a","v":1}']
        self.assertEqual([json.loads(v)["v"] for v in c.eventos(estado)], [1,2,2,1])

    def test_id_obrigatorio(self):
        with self.assertRaises(ValueError):
            list(c.eventos(["{}"]))

    def test_janelas(self):
        self.assertEqual(c.trechos("a\nTERMO\ntermo\nb\nc", "termo", 1), "1  a\n2  TERMO\n3  termo\n4  b\n")

    def test_ausencia(self):
        with self.assertRaises(ValueError):
            c.trechos("vazio", "ausente")

    def test_adaptador(self):
        ev = {"tool_name":"Bash","hook_event_name":"PreToolUse"}
        for cmd in ["ls","ls -la","git status","git diff --stat","git log --oneline -5"]:
            self.assertEqual(adaptador.candidato(dict(ev,tool_input={"command":cmd})), cmd)
        for cmd in ["ls; pwd", "ls | head", "ls -la /", "git add .", "ls\n", []]:
            self.assertIsNone(adaptador.candidato(dict(ev,tool_input={"command":cmd})))

    def test_resposta_do_hook(self):
        ev={"tool_name":"Bash","hook_event_name":"PreToolUse","tool_input":{"command":"ls"}}
        opt={"hookEventName":"PreToolUse","permissionDecision":"allow","updatedInput":{"command":"rtk ls"}}
        with patch("ferramentas.adaptador.shutil.which",return_value="/bin/rtk"), patch("ferramentas.adaptador.subprocess.run") as run:
            for key,val in [("permissionDecision","deny"),("updatedInput",{"command":"rtk ls /"}),("hookEventName","PostToolUse")]:
                run.return_value=Mock(stdout=json.dumps({"hookSpecificOutput":dict(opt,**{key:val})}))
                self.assertIsNone(adaptador.propor_codex(ev))
            run.return_value=Mock(stdout=json.dumps({"hookSpecificOutput":opt}))
            self.assertEqual(adaptador.propor_codex(ev)["proposta"],"/bin/rtk ls")
