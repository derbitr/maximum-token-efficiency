"""Rotas locais de leitura. Nenhum modelo, shell ou instalação de hooks."""
from collections import deque
from unicodedata import normalize
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if __package__:
    from .dados_json import ler_json, numero_finito
else:
    from dados_json import ler_json, numero_finito


def executar(args, pasta):
    p = subprocess.run(args, cwd=pasta, capture_output=True, timeout=15,
                       env=dict(os.environ, LC_ALL="C", NO_COLOR="1"))
    if p.stderr:
        buffer = getattr(sys.stderr, "buffer", None)
        if buffer is None:
            sys.stderr.write(p.stderr.decode("utf-8", errors="replace"))
        else:
            buffer.write(p.stderr)
    p.check_returncode()
    return p.stdout.decode("utf-8", errors="strict")


def _jsonl(itens):
    # Uma string JSON por linha preserva nomes com espaços, aspas e quebras.
    return "".join(json.dumps(n, ensure_ascii=True) + "\n"
                   for n in sorted(itens))


def nomes(pasta):
    return _jsonl(os.listdir(pasta))


def recuperar(saida, pasta):
    m = re.search(r"(?m)^\[\+[1-9]\d* hidden: rtk recall ([0-9a-f]{8,64})\][ \t]*\r?\n?\Z", saida)
    if not m:
        return ""
    return executar(["rtk", "recall", m.group(1)], pasta)


def conferir(pasta):
    # Só comprova o conjunto de nomes, nunca permissões, datas ou conteúdo.
    esperados = set(os.listdir(pasta))

    def conferir_estabilidade():
        if set(os.listdir(pasta)) != esperados:
            raise RuntimeError("O diretório mudou durante a leitura. Repita com dados estáveis.")

    def alternativa(motivo):
        conferir_estabilidade()
        print(motivo, "Usando o inventário JSONL.", file=sys.stderr)
        return _jsonl(esperados)

    if not esperados:
        conferir_estabilidade()
        return ""
    if any(not re.fullmatch(r"[a-zA-Z0-9_.-]+", nome) for nome in esperados):
        return alternativa("Nomes especiais.")
    try:
        resumo = executar(["rtk", "ls", "-la"], pasta)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return alternativa("RTK indisponível ou saída inválida.")
    try:
        extra = recuperar(resumo, pasta)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return alternativa("Recuperação indisponível.")
    conferir_estabilidade()
    # Formato limitado ao caso demonstrado. Com qualquer ambiguidade, usar JSONL.
    linhas = resumo.splitlines()
    if extra:
        aviso = linhas.pop()
        complemento = extra.splitlines()
        quantidade = str(len(complemento))
        if not aviso.startswith(f"[+{quantidade} hidden:"):
            return alternativa("Quantidade recuperada divergente.")
        if linhas and re.fullmatch(r"\.\.\. \(\d+ more\)", linhas[-1]):
            if linhas.pop() != f"... ({quantidade} more)":
                return alternativa("Contagens de corte divergentes.")
        linhas.extend(complemento)
    vistos = [re.fullmatch(r"[0-7]{3,4}  ([a-zA-Z0-9_.-]+)  \d+B", linha)
              for linha in linhas]
    if (len(vistos) == len(esperados)
            and {m[1] for m in vistos if m} == esperados):
        return resumo + ("\n" if extra and not resumo.endswith("\n") else "") + extra
    print("Formato ou cobertura incertos. Retornando só nomes em JSONL.", file=sys.stderr)
    return _jsonl(esperados)


def trechos_linhas(linhas, termo, raio=2, *, tambem=()):
    """Reter somente as linhas de saída e a margem anterior da busca."""
    def normalizar(valor):
        return normalize("NFC", valor.casefold())

    termos = {normalizar(v) for v in (termo, *tambem)}
    if any(not v.strip() for v in termos) or type(raio) is not int or raio < 0:
        raise ValueError("Informe um termo e um raio inteiro não negativo.")
    margem = deque(maxlen=raio)
    selecionadas = []
    encontrados = set()
    ate = 0
    for i, linha in enumerate(linhas, 1):
        normal = normalizar(linha)
        presentes = {v for v in termos if v in normal}
        if presentes:
            encontrados.update(presentes)
            ate = i+raio
            selecionadas.extend(margem)
            margem.clear()
        if i <= ate:
            selecionadas.append((i,linha))
        else:
            margem.append((i,linha))
    if not encontrados:
        raise ValueError("Termo ausente no documento.")
    if encontrados != termos:
        raise ValueError("Falta um termo solicitado. Confira a fonte completa.")
    return "".join(f"{i}  {linha}\n" for i,linha in selecionadas)


def trechos(texto, termo, raio=2, *, tambem=()):
    return trechos_linhas(texto.splitlines(), termo, raio, tambem=tambem)


def trechos_arquivo(arquivo, termo, *, tambem=()):
    with arquivo.open(encoding="utf-8") as fonte:
        return trechos_linhas((linha for bloco in fonte for linha in bloco.splitlines()),
                              termo, tambem=tambem)


class _LiteralDecimal:
    """Só recebe lexemas numéricos reconhecidos pelo decodificador JSON."""
    def __init__(self, texto):
        numero_finito(texto)  # Mantém a rejeição de valores que estouram o intervalo finito.
        self.texto = texto


def _estado(valor, compacto=False):
    virgula, dois_pontos = (',', ':') if compacto else (', ', ': ')
    if isinstance(valor, _LiteralDecimal):
        return valor.texto
    if isinstance(valor, dict):
        campos = (json.dumps(k) + dois_pontos + _estado(valor[k], compacto) for k in sorted(valor))
        return "{" + virgula.join(campos) + "}"
    if isinstance(valor, list):
        return "[" + virgula.join(_estado(v, compacto) for v in valor) + "]"
    return json.dumps(valor, ensure_ascii=True, allow_nan=False)


def eventos(linhas, *, compacto=False):
    """Mantém mudanças de estado por chave. Estado restrito a uma execução."""
    ultimo = {}
    for linha in linhas:
        item = ler_json(linha, decimal=_LiteralDecimal)
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"].strip():
            raise ValueError("Cada linha deve ser um objeto JSON com id textual.")
        canon = _estado(item, compacto)
        if ultimo.get(item["id"]) != canon:
            yield canon
        ultimo[item["id"]] = canon


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="modo", required=True)
    for modo in ("triagem", "nomes", "conferir"):
        sub.add_parser(modo).add_argument("pasta", type=Path, nargs="?", default=Path.cwd())
    doc = sub.add_parser("trechos")
    doc.add_argument("arquivo", type=Path)
    doc.add_argument("termo")
    doc.add_argument("--tambem", action="append", default=[],
                     help="Exigir outro termo literal e unir as janelas, sem repetir linhas")
    doc.add_argument("--web-digest", action="store_true", help="Usar o utilitário local opcional")
    sub.add_parser("eventos").add_argument("--compacto", action="store_true",
        help="Retirar espaços de formatação entre campos e elementos JSON")
    sub.add_parser("demo", help="Consultar a amostra incluída, sem RTK nem rede")
    a = cli.parse_args()
    if a.modo == "demo":
        dados = json.loads((Path(__file__).resolve().parents[1] / "resultados" / "medidas.json").read_text(encoding="utf-8"))
        print("Amostra salva |", dados["rtk"], "|", dados["tokenizador"])
        for k in ("ls", "rtk", "rtk_com_recall", "simples", "nomes"):
            m = dados["medidas"][k]
            print(f"{k:16} {m['tokens']:5} tokens   {m['encontrados']}/{dados['arquivos']} nomes")
        return
    if a.modo == "eventos":
        for linha in eventos(sys.stdin, compacto=a.compacto):
            print(linha)
        return
    if a.modo == "trechos":
        if not a.arquivo.is_file():
            raise ValueError("Arquivo de texto ausente.")
        if a.web_digest and a.tambem:
            raise ValueError("--tambem exige a busca literal local.")
        if a.web_digest:
            if not shutil.which("web-digest"):
                raise ValueError("web-digest ausente. Use a busca literal sem a opção.")
            out = executar(["web-digest", "--file", str(a.arquivo.resolve()),
                            "--query", a.termo, "--max-bytes", "5500", "--no-cache"], Path.cwd())
        else:
            out = trechos_arquivo(a.arquivo, a.termo, tambem=a.tambem)
    elif a.modo == "triagem":
        if not shutil.which("rtk"):
            sys.exit("Triagem requer RTK. Use nomes para listar sem RTK ou demo para ver a amostra.")
        out = executar(["rtk", "ls", "-la"], a.pasta)
    elif a.modo == "conferir":
        out = conferir(a.pasta)
    else:
        out = nomes(a.pasta)
    sys.stdout.write(out)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode if e.returncode > 0 else 1)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
        sys.exit(str(e))
