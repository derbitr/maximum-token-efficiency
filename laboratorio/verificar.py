"""Confere a amostra distribuída sem executar comandos externos."""
import argparse
import re
from pathlib import Path

from ferramentas.dados_json import ler_json

ROTAS = {k: (k,) for k in ("ls", "rtk", "recall", "nomes", "simples")}
ROTAS["rtk_com_recall"] = ("rtk", "recall")


def documento():
    return "# Relatório\n" + "\n".join(
        f"Linha de acompanhamento número {i}" + (" marca_especifica" if i == 473 else " rotina")
        for i in range(900)) + "\n"


def inventario(ref, textos):
    itens = re.findall(r'(?<![^\s"])amostra-[0-9]+\.md(?![^\s"])', "\n".join(textos))
    nomes = set(itens)
    return dict(bytes=sum(len(s.encode()) for s in textos),
                encontrados=len(ref & nomes), ausentes=sorted(ref-nomes),
                extras=sorted(nomes-ref), repetidos=len(itens)-len(nomes),
                exato=nomes == ref and len(itens) == len(ref))


def exigir(ok, campo):
    if not ok:
        raise ValueError("Divergência em " + campo)


def verificar(raiz, enc=None):
    pasta = raiz / "resultados"

    def ler(nome):
        return (pasta / nome).read_text(encoding="utf-8")

    def conferir_textos(textos, dados, nome):
        exigir(sum(len(s.encode()) for s in textos) == dados["bytes"], nome + " / bytes")
        if enc:
            exigir(sum(len(enc.encode_ordinary(s)) for s in textos) == dados["tokens"],
                   nome + " / tokens")

    rel = ler_json(ler("medidas.json"))
    m = rel["medidas"]
    exigir(rel["arquivos"] == 75 and rel["tokenizador"] == "o200k_base", "referência")
    ref = {f"amostra-{i:03d}.md" for i in range(75)}
    exigir(set(m) == set(ROTAS), "rotas")
    for nome, partes in ROTAS.items():
        textos = [ler(k + ".txt") for k in partes]
        conferir_textos(textos, m[nome], nome)
        for campo, valor in inventario(ref, textos).items():
            exigir(m[nome][campo] == valor, nome + " / " + campo)
        reducao = round(100*(1-m[nome]["tokens"]/m["ls"]["tokens"]), 2)
        exigir(m[nome]["reducao_pct"] == reducao, nome + " / percentual")
    exigir(all(m[k]["exato"] for k in ("ls", "rtk_com_recall", "simples", "nomes")), "cobertura")
    exigir(m["rtk_com_recall"]["tokens"] == m["rtk"]["tokens"] + m["recall"]["tokens"], "soma")
    exigir([ler_json(s) for s in ler("nomes.txt").splitlines()] == sorted(ref), "JSONL")
    exigir(ler("simples.txt").splitlines() == sorted(ref), "lista simples")
    registros = ler_json(ler("cobertura.json"))
    exigir([r["arquivos"] for r in registros] == [10, 49, 50, 51, 75, 100, 250], "tamanhos")
    for r in registros:
        exigir(all(type(r[k]) is int and r[k] >= 0 for k in
                   ("arquivos", "visiveis", "recuperados", "total")), "contagens")
        exigir(r["exato"] is True and r["visiveis"] + r["recuperados"] == r["total"] == r["arquivos"],
               "cobertura de " + str(r["arquivos"]))
        if r["arquivos"] == 75:
            exigir(r["visiveis"] == m["rtk"]["encontrados"]
                   and r["recuperados"] == m["recall"]["encontrados"], "amostra de 75")
    for k in ("original", "recorte", "web_digest"):
        texto = documento() if k == "original" else ler(k + ".txt")
        conferir_textos([texto], rel["documento"][k], k)
        exigir("marca_especifica" in texto and rel["documento"][k]["marcador"], k)
    pagina = (raiz / "paineis/demo.html").read_text(encoding="utf-8")
    dados = pagina.partition("const samples=")[2].partition(";")[0]
    exigir(ler_json(dados) == m, "dados da demonstração")
    guia = (raiz / "README.md").read_text(encoding="utf-8")
    links = [(raiz, v) for v in re.findall(r"\]\(([^)]+)\)", guia)]
    for painel in ("demo.html", "agentes.html", "comparativo.html"):
        html = (raiz / "paineis" / painel).read_text(encoding="utf-8")
        links.extend((raiz / "paineis", v) for v in re.findall(r'href="([^"]+)"', html))
    for base, link in links:
        if not link.startswith(("https://", "#")):
            destino = (base / link.partition("#")[0]).resolve()
            exigir(destino.is_relative_to(raiz.resolve()) and destino.is_file(), link)
    exigir(set(re.findall(r'data-key="([^"]+)"', pagina)) == set(m)-{"recall"}, "botões")
    tabela = (raiz / "docs/laboratorio.md").read_text(encoding="utf-8")
    for k, rotulo in [("ls", "ls -la"), ("rtk", "rtk ls -la"),
                      ("recall", "rtk recall, só o complemento"),
                      ("rtk_com_recall", "Resumo + complemento"), ("simples", "ls -1A"),
                      ("nomes", "ferramentas/contexto.py nomes")]:
        qtd = format(m[k]["tokens"], ",").replace(",", ".")
        linha = f"| {rotulo} | {qtd} | {m[k]['encontrados']} |"
        exigir(linha in tabela.replace("`", "").replace("**", ""), "tabela do laboratório / " + k)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokens", action="store_true", help="Recontar os tokens com tiktoken")
    args = cli.parse_args()
    enc = None
    if args.tokens:
        try:
            import tiktoken
        except ImportError:
            cli.error("Para recontar tokens, instale laboratorio/requirements.txt.")
        enc = tiktoken.get_encoding("o200k_base")
    try:
        verificar(Path(__file__).resolve().parents[1], enc)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as erro:
        cli.error(str(erro))
    print("Amostra consistente. 75 nomes, 7 tamanhos e demonstração conferidos.")
    print("Tokens recontados." if enc else "Para recontar os tokens, use --tokens.")
