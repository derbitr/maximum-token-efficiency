"""Mede somente o texto visível. Todos os dados são sintéticos."""
import argparse
import subprocess
import shutil
import json
import re
import tempfile
from pathlib import Path

from laboratorio.verificar import inventario, documento, ROTAS
from ferramentas.contexto import executar, recuperar, nomes, trechos


def limpar(texto):
    # Substituir dono, grupo e identificador local antes de contar e compartilhar.
    texto = re.sub(r"^([d-]\S+\s+\d+\s+)\S+\s+\S+", r"\1user group", texto, flags=re.M)
    return re.sub(r"(rtk recall )[0-9a-f]{8,64}\]", r"\1<ID>]", texto)


def comparar(total, pasta, preco=None, digest=False):
    if not shutil.which("ls") or not shutil.which("rtk"):
        raise SystemExit("Uma nova medição requer ls e RTK no PATH. Use Linux ou WSL com GNU ls. A amostra está em paineis/demo.html.")
    if any(pasta.iterdir()):
        raise ValueError("Use uma pasta de teste vazia.")
    try:
        import tiktoken
    except ImportError:
        raise SystemExit("Para medir, instale as dependências com python -m pip install -r laboratorio/requirements.txt")
    enc = tiktoken.get_encoding("o200k_base")

    def tokens(s):
        return len(enc.encode_ordinary(s))

    ref = {f"amostra-{n:03d}.md" for n in range(total)}
    for nome in sorted(ref):
        with (pasta/nome).open("xb") as arquivo:
            arquivo.write(b"Teste\n")
    padrao = executar(["ls", "-la"], pasta)
    resumo = executar(["rtk", "ls", "-la"], pasta)
    try:
        volta = recuperar(resumo, pasta)
        falha_recall = False
    except (OSError, subprocess.SubprocessError, UnicodeError):
        volta = ""
        falha_recall = True
    lista = nomes(pasta)
    blocos = {"ls": limpar(padrao), "rtk": limpar(resumo), "recall": limpar(volta),
              "nomes": lista, "simples": executar(["ls", "-1A"], pasta)}
    medidas = {}
    base = tokens(blocos["ls"])
    if not base:
        raise RuntimeError("A listagem de referência está vazia.")
    for tipo, partes in ROTAS.items():
        textos = [blocos[p] for p in partes]
        qtd = sum(map(tokens, textos))
        medidas[tipo] = dict(**inventario(ref, textos), tokens=qtd,
                             reducao_pct=round(100*(1-qtd/base), 2))
        if preco is not None:
            medidas[tipo]["custo_texto_estimado"] = round((qtd/1_000_000)*preco, 10)
    if not all(medidas[k]["exato"] for k in ("ls", "simples", "nomes")):
        raise RuntimeError("Os controles não reproduziram o inventário.")
    rel = dict(arquivos=total, rtk=executar(["rtk", "--version"], pasta).strip(),
               tokenizador="o200k_base", tiktoken=tiktoken.__version__,
               preco_por_milhao=preco, medidas=medidas)
    if falha_recall:
        rel["erro"] = "Recuperação indisponível. Confira a versão e o cache do RTK."
    with tempfile.TemporaryDirectory() as home:
        doc = Path(home)/"exemplo.md"
        texto = documento()
        doc.write_text(texto, encoding="utf-8")
        sa = trechos(texto, "marca_especifica")
        rel["documento"] = {}
        amostras = {"original": texto, "recorte": sa}
        if digest:
            if not shutil.which("web-digest"):
                raise SystemExit("web-digest não encontrado. Repita sem --web-digest.")
            res = executar(["web-digest", "--file", str(doc), "--max-bytes", "5500",
                            "--no-cache", "--query", "marca_especifica"], pasta)
            amostras["web_digest"] = res.replace(str(doc), "exemplo.md").replace(home, "<DIR>")
        for k, v in amostras.items():
            rel["documento"][k] = dict(bytes=len(v.encode()), tokens=tokens(v),
                                       marcador="marca_especifica" in v)
            if k != "original":
                blocos[k] = v
    return rel, blocos


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--arquivos", type=int, default=75)
    cli.add_argument("--saida", type=Path, required=True, help="Nova pasta dos resultados")
    cli.add_argument("--preco-milhao", type=float, help="Tarifa hipotética por milhão de tokens de entrada")
    cli.add_argument("--web-digest", action="store_true")
    a = cli.parse_args()
    if not 1 <= a.arquivos <= 1000 or (a.preco_milhao is not None and not 0 <= a.preco_milhao < float("inf")):
        cli.error("Use de 1 a 1.000 arquivos e uma tarifa finita não negativa.")
    if a.saida.exists():
        cli.error("Escolha uma pasta nova para preservar os resultados anteriores.")
    try:
        with tempfile.TemporaryDirectory() as temp:
            rel, dados = comparar(a.arquivos, Path(temp), a.preco_milhao, a.web_digest)
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as erro:
        cli.error(f"Não foi possível medir ({type(erro).__name__}). Confira dependências e vocabulário.")
    a.saida.mkdir(parents=True)
    for k, s in dados.items():
        (a.saida/(k+".txt")).write_text(s, encoding="utf-8")
    (a.saida/"medidas.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    for nome, med in rel["medidas"].items():
        print(f"{nome:16} {med['tokens']:5} tokens   {med['encontrados']}/{a.arquivos} nomes")
    if "erro" in rel:
        raise SystemExit(rel["erro"] + " Diagnóstico salvo na pasta de saída.")
    if not rel["medidas"]["rtk_com_recall"]["exato"]:
        raise SystemExit("Cobertura incompleta ou duplicada após recall. Diagnóstico salvo na pasta de saída.")
