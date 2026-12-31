"""Sugestões de leitura por JSON. Modo Codex opcional."""
import argparse
import json
import shlex
import shutil
import subprocess
import sys

if __package__:
    from .dados_json import ler_json
else:
    from dados_json import ler_json

PERMITIDOS = {"ls", "ls -la", "git status", "git diff --stat", "git log --oneline -5"}


def candidato(evento):
    if not isinstance(evento, dict) or evento.get("tool_name") != "Bash":
        return None
    if evento.get("hook_event_name") != "PreToolUse":
        return None
    entrada = evento.get("tool_input")
    if not isinstance(entrada, dict) or set(entrada) != {"command"}:
        return None
    cmd = entrada["command"]
    return cmd if isinstance(cmd, str) and cmd in PERMITIDOS else None


def propor_codex(evento):
    cmd = candidato(evento)
    rtk = shutil.which("rtk")
    if not cmd or not rtk:
        return None
    p = subprocess.run([rtk, "hook", "codex"], input=json.dumps(evento),
                       capture_output=True, text=True, timeout=3, check=True)
    if not p.stdout.strip():
        return None
    obj = ler_json(p.stdout)
    opt = obj.get("hookSpecificOutput") if isinstance(obj, dict) else None
    if not isinstance(opt, dict) or opt.get("hookEventName") != "PreToolUse":
        return None
    if opt.get("permissionDecision") != "allow":
        return None
    if opt.get("updatedInput") != {"command": "rtk " + cmd}:
        return None
    # Retornar apenas a proposta de leitura. Não conceder autorização ao cliente.
    argv = [rtk, *cmd.split()]
    # A string POSIX é apenas para exibição e compatibilidade com a versão anterior.
    return {"comando_original": cmd, "argv": argv, "proposta": shlex.join(argv)}


def propor(pedido):
    """Interface neutra. Não depende de executáveis nem de dados da sessão."""
    if not isinstance(pedido, dict):
        return None
    if set(pedido) == {"command"}:
        cmd = pedido["command"]
        if not isinstance(cmd, str) or cmd not in PERMITIDOS:
            return None
        argv = cmd.split()
    elif set(pedido) == {"argv"}:
        argv = pedido["argv"]
        if not isinstance(argv, list) or argv not in [cmd.split() for cmd in PERMITIDOS]:
            return None
    else:
        return None
    return {"original": argv, "proposta": ["rtk", *argv], "executado": False}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--codex", action="store_true", help="Consultar o hook do RTK para um evento PreToolUse")
    cli.add_argument("argumentos", nargs=argparse.REMAINDER, help="Sem argumentos, recebe JSON por stdin")
    op = cli.parse_args()
    if op.codex and op.argumentos:
        cli.error("O modo Codex aceita apenas um evento JSON por stdin.")
    try:
        if op.codex:
            saida = propor_codex(ler_json(sys.stdin.read()))
        else:
            saida = propor({"argv": op.argumentos}) if op.argumentos else propor(ler_json(sys.stdin.read()))
        print(json.dumps(saida, ensure_ascii=True))
    except (ValueError, RecursionError, OSError, subprocess.SubprocessError) as erro:
        sys.exit(f"Falha na leitura ou integração ({type(erro).__name__}).")
