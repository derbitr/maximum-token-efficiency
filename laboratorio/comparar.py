"""Compara o texto retornado pela ferramenta Bash do DSH em tarefas fixas."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

from ferramentas.dados_json import ler_json
from laboratorio.medir import limpar
from laboratorio.verificar import inventario

BASE = Path(__file__).resolve().parents[1]
ROTAS = {
    "integral": ("bruto", "documento", "fluxo"),
    "so_resumo": ("resumo", "documento", "fluxo"),
    "rtk_direto": ("resumo", "documento", "fluxo"),
    "recuperado": ("conferir", "documento", "fluxo"),
    "mais_recorte": ("conferir", "trechos", "fluxo"),
    "com_recall": ("conferir", "trechos", "eventos"),
    "unificado": ("conferir", "trechos", "compacto"),
    "jsonl": ("nomes", "trechos", "compacto"),
    "simples": ("simples", "trechos", "compacto"),
    "nativo": ("simples", "busca", "consecutivos"),
    "nativo_especializado": ("simples", "busca", "colunas"),
}
NOMES = {f"amostra-{i:03d}.md" for i in range(75)}
REGRA = "lote-47 pode seguir para publicacao"
RESSALVA = "lote-47 suspenso ate nova auditoria"


def politica():
    linhas = [f"Linha de acompanhamento numero {i} rotina" for i in range(1, 901)]
    linhas[46] = REGRA
    linhas[870] = RESSALVA
    return "\n".join(linhas) + "\n"


def estados():
    """Dois processos por fase, cada um repete o mesmo estado dez vezes."""
    for fase in ("fila", "teste", "revisao", "teste", "revisao", "bloqueado"):
        for _ in range(5):
            for chave in ("a", "a", "b", "b"):
                yield {"estado": fase, "id": chave}


def preparar(pasta):
    lote = pasta/"lote"
    lote.mkdir()
    for nome in sorted(NOMES):
        (lote/nome).write_bytes(b"Teste\n")
    (pasta/"politica.txt").write_text(politica(), encoding="utf-8")
    with (pasta/"estados.jsonl").open("w", encoding="utf-8") as f:
        for item in estados():
            print(json.dumps(item), file=f)
    with (pasta/"invertido.jsonl").open("w", encoding="utf-8") as f:
        for item in estados():
            print(json.dumps(dict(reversed(list(item.items())))), file=f)
    for nome in ("contexto.py", "dados_json.py"):
        shutil.copyfile(BASE/"ferramentas"/nome, pasta/nome)


def coletar():
    for cmd in ("node", "dsh", "python3", "ls", "rtk", "grep", "awk", "uniq", "cat"):
        if not shutil.which(cmd):
            raise RuntimeError(f"Comando ausente no PATH: {cmd}")
    dsh = Path(shutil.which("dsh")).resolve()
    pacote = ler_json((dsh.parents[1]/"package.json").read_text(encoding="utf-8"))
    if pacote["name"] != "@deepseek-ai/dsh":
        raise RuntimeError("O comando dsh não corresponde ao DeepSeek Harness.")
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        preparar(pasta)
        home = pasta/"home"
        home.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=str(home), LC_ALL="C", TMPDIR=tmp,
                   XDG_CACHE_HOME=str(home/"cache"), XDG_DATA_HOME=str(home/"dados"))
        r = subprocess.run(["node", str(BASE/"experimento/dsh.mjs"), str(dsh)],
                           cwd=pasta, env=env, capture_output=True, timeout=120, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-1200:])
        saidas = ler_json(r.stdout)
        saidas["dsh"] = pacote["version"]
        saidas["rtk"] = subprocess.check_output(["rtk","--version"],cwd=pasta,env=env,text=True).strip()
        for k in ("bruto", "resumo", "conferir"):
            linha = saidas["dados"][k]
            linha["texto"] = limpar(linha["texto"])
        if tmp in json.dumps(saidas):
            raise RuntimeError("Caminho local inesperado no ensaio")
        return saidas


def transicoes(texto):
    anteriores = {}
    mudancas = []
    for linha in texto.splitlines():
        dado = ler_json(linha)
        if not isinstance(dado, dict) or set(dado) != {"id", "estado"}:
            raise ValueError("Evento fora do formato")
        k = dado["id"]
        if not isinstance(k, str) or not k.strip():
            raise ValueError("Identificador de evento inválido")
        if k not in anteriores or anteriores[k] != dado["estado"]:
            mudancas.append((k,dado["estado"]))
        anteriores[k] = dado["estado"]
    return mudancas


def _validar_fontes(dados):
    """Confere o formato das entradas fixas, sem confiar na soma de acertos."""
    t = {}
    for nome, registro in dados.items():
        if not isinstance(registro, dict) or not all(
                isinstance(registro.get(k),str) and registro[k].strip() for k in ("texto","comando")):
            raise ValueError("Registro vazio em " + nome)
        t[nome] = registro["texto"]
    # As duas listagens exatas não admitem linhas extras fora do padrão amostra-NNN.
    if (sorted(t["simples"].splitlines()) != sorted(NOMES)
            or t["nomes"].splitlines() != [json.dumps(n) for n in sorted(NOMES)]):
        raise ValueError("Inventário nominal divergente")
    linhas = t["bruto"].splitlines()
    if (len(linhas) != len(NOMES)+3 or not linhas[0].startswith("total ")
            or linhas[1].split()[-1:] != ["."] or linhas[2].split()[-1:] != [".."]
            or any(not re.fullmatch(r"-\S+\s+\d+\s+user group\s+6\s+\S+\s+\d+\s+\S+\s+amostra-\d{3}\.md",v)
                   for v in linhas[3:])):
        raise ValueError("Formato inesperado da listagem detalhada")
    resumo, completo = (t[k].splitlines() for k in ("resumo","conferir"))
    if (len(resumo) != 52 or len(completo) != 77 or completo[:52] != resumo
            or resumo[-2:] != ["... (25 more)", "[+25 hidden: rtk recall <ID>]"]
            or any(not re.fullmatch(r"[0-7]{3,4}  amostra-\d{3}\.md  6B",v)
                   for v in resumo[:50]+completo[52:])):
        raise ValueError("Resumo e complemento não demonstram o corte de 50 + 25")
    if (dados["complemento"]["comando"] != "rtk recall <ID>"
            or dados["resumo"]["comando"] != "rtk ls -la lote"
            or t["resumo"] + t["complemento"] != t["conferir"]):
        raise ValueError("O RTK direto diverge da listagem conferida")
    linhas = politica().splitlines()
    for nome in ("busca","trechos"):
        esperado = []
        for n in (47,871):
            if nome=="busca" and esperado:
                esperado.append("--")
            for i in range(n-2,n+3):
                sep = "  " if nome=="trechos" else (":" if n==i else "-")
                esperado.append(str(i)+sep+linhas[i-1])
        if t[nome].splitlines() != esperado:
            raise ValueError("Janela de texto divergente em " + nome)
    invertido = "".join(json.dumps(dict(reversed(list(v.items()))))+"\n" for v in estados())
    if t["invertido"] != invertido:
        raise ValueError("A contraprova exige a ordem inversa dos campos")
    if t["teste_compacto"] != t["compacto"]:
        raise ValueError("A ordem dos campos afetou a saída compacta")


def conferir(dados):
    """Cada rota precisa sustentar as três decisões antes da comparação."""
    esperado = [(k,f) for f in ("fila","teste","revisao","teste","revisao","bloqueado")
                for k in ("a","b")]
    if set(dados) != set().union(*ROTAS.values(), ("invertido","teste_colunas","teste_compacto","complemento")):
        raise ValueError("Rotas incompletas ou desconhecidas")
    _validar_fontes(dados)
    if dados["documento"]["texto"] != politica() or dados["fluxo"]["texto"] != "".join(
            json.dumps(item) + "\n" for item in estados()):
        raise ValueError("Fonte sintética divergente")
    resultados = {}
    for rota,(a,b,c) in ROTAS.items():
        nomes, texto, fluxo = (dados[k]["texto"] for k in (a,b,c))
        if rota == "rtk_direto":
            nomes += dados["complemento"]["texto"]
        cobertura = inventario(NOMES, [nomes])
        regra = texto.count(REGRA) == texto.count(RESSALVA) == 1 and texto.index(REGRA) < texto.index(RESSALVA)
        valido = transicoes(fluxo) == esperado
        resultados[rota] = dict(nomes=cobertura["encontrados"], politica_completa=regra,
                                eventos=len(fluxo.splitlines()), mudancas_corretas=valido,
                                completa=cobertura["exato"] and regra and valido)
    return resultados


def contraprova(dados, contar=None):
    esperado = transicoes(dados["fluxo"]["texto"])
    if transicoes(dados["invertido"]["texto"]) != esperado:
        raise ValueError("A inversão mudou o fluxo de referência")
    saida = {}
    for k in ("teste_colunas", "teste_compacto"):
        resultado = transicoes(dados[k]["texto"])
        texto = dados[k]["texto"]
        saida[k] = dict(transicoes=len(resultado), correto=resultado == esperado,
                        linhas=len(texto.splitlines()))
        if contar is not None:
            saida[k]["tokens"] = contar(texto)
    return saida


def analisar(amostra):
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
    def contar(s):
        return len(enc.encode_ordinary(s))
    dados = amostra["dados"]
    linhas = conferir(dados)
    # O ensaio de comandos usou a V1. A versão para instalação pode evoluir.
    skills = {"eficiencia-de-tokens": contar(
        (BASE/"experimento/autonomia/v1.md").read_text(encoding="utf-8"))}
    historico = {p.stem: contar(p.read_text(encoding="utf-8"))
                 for p in sorted((BASE/"docs/historico").glob("*.md"))}
    for nome,partes in ROTAS.items():
        fatias = [contar(dados[k]["texto"]) for k in partes]
        if nome == "rtk_direto":
            fatias[0] += contar(dados["complemento"]["texto"])
            partes = (*partes, "complemento")
        linhas[nome].update(partes=fatias, retorno=sum(fatias),
                            comandos=sum(contar(dados[k]["comando"]) for k in partes))
    return dict(tokenizador=enc.name, tiktoken=tiktoken.__version__, skills=skills, historico=historico, rotas=linhas,
                contraprova=contraprova(dados, contar))


def ler(nome):
    return ler_json((BASE/"resultados"/nome).read_text(encoding="utf-8"))


def _contagem(n):
    return type(n) is int and n > 0


def validar(amostra, relatorio):
    if not isinstance(amostra, dict) or not isinstance(relatorio, dict):
        raise ValueError("Esperados objetos de captura e relatório")
    guias = {p.parent.name for p in (BASE/"skills").glob("*/SKILL.md")}
    custos = relatorio.get("skills")
    if (not isinstance(custos, dict) or set(custos) != guias or guias != {"eficiencia-de-tokens"}
            or not all(map(_contagem,custos.values())) or relatorio.get("tokenizador") != "o200k_base"):
        raise ValueError("Custos das skills ou tokenizador divergentes")
    antigos = relatorio.get("historico")
    if (not isinstance(antigos,dict) or set(antigos) != {
            "economia-de-tokens-e-gestao-de-threads","foco-estrito-e-anti-desvio","rtk-cobertura"}
            or not all(map(_contagem,antigos.values()))):
        raise ValueError("Contagens históricas inválidas")
    por_parte = {}
    linhas = conferir(amostra["dados"])
    if set(linhas) != set(relatorio["rotas"]):
        raise ValueError("Relatório incompleto")
    for nome, evidencias in linhas.items():
        registro = relatorio["rotas"][nome]
        partes = registro.get("partes")
        if (not isinstance(partes,list) or len(partes)!=3 or not all(map(_contagem,partes))
                or not _contagem(registro.get("comandos")) or not _contagem(registro.get("retorno"))):
            raise ValueError("Custo inválido em " + nome)
        for chave, valor in zip(ROTAS[nome],partes):
            if nome == "rtk_direto" and chave == "resumo":
                chave = "conferir"
            if por_parte.setdefault(chave,valor) != valor:
                raise ValueError("A mesma leitura tem contagens diferentes em " + chave)
        if not all(type(registro.get(k)) is type(v) and registro[k] == v for k,v in evidencias.items()):
            raise ValueError("Evidência inconsistente em " + nome)
        if registro["retorno"] != sum(registro["partes"]):
            raise ValueError("Total inconsistente em " + nome)
        if (nome == "so_resumo") == evidencias["completa"]:
            raise ValueError("Cobertura inesperada em " + nome)
    controle = contraprova(amostra["dados"])
    for nome, v in controle.items():
        c = relatorio["contraprova"][nome]
        if (not v["correto"] or not _contagem(c.get("tokens"))
                or not all(type(c.get(k)) is type(x) and c[k]==x for k,x in v.items())):
            raise ValueError("Contraprova inconsistente em " + nome)
    for nome in ("com_recall", "unificado", "simples", "jsonl", "nativo_especializado"):
        if linhas[nome]["eventos"] != 12:
            raise ValueError("O filtro não preservou exatamente as doze mudanças")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modos = cli.add_mutually_exclusive_group()
    modos.add_argument("--coletar",action="store_true",help="Coletar uma nova amostra no terminal")
    modos.add_argument("--recontar",action="store_true",help="Recontar tokens da amostra salva")
    args = cli.parse_args()
    if args.coletar:
        a = coletar()
        r = analisar(a)
        validar(a,r)
        print(json.dumps({"amostra":a,"relatorio":r}, ensure_ascii=False, indent=2))
        return
    a,r = ler("retornos.json"),ler("comparacao.json")
    validar(a,r)
    if args.recontar and analisar(a) != r:
        raise ValueError("Contagens ou versão do tokenizador divergentes")
    print("Rota                      Retorno   Comandos   Nomes   Evidência")
    for nome, linha in r["rotas"].items():
        status = "completa" if linha["completa"] else "parcial"
        print(f"{nome:25} {linha['retorno']:7} {linha['comandos']:10} {linha['nomes']:7}   {status}")
    for k, v in r["contraprova"].items():
        print(k, "com ordem invertida:", v["linhas"], "linhas e", v["transicoes"], "mudanças")
    print("Guias anteriores:", sum(r["historico"].values()), "tokens")
    print("Skill Eficiência de tokens (V1 histórica):", sum(r["skills"].values()), "tokens")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.SubprocessError,
            KeyError, AttributeError, TypeError) as e:
        raise SystemExit(str(e))
