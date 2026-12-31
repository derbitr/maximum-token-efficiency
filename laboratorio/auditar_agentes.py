"""Reconstrói as chamadas do piloto OpenDesign sem API, credenciais ou rede."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from ferramentas.dados_json import ler_json

BASE = Path(__file__).resolve().parents[1]
PASTA = BASE / "experimento/autonomia"
CAMPOS = ("entrada", "cache", "saida", "total", "chamadas", "leituras", "conteudo", "contrato")
HASHES = {
    "sessoes": "8c86dfbd822b9d491e6cf70c054c4eb38a684a5b0d9ea764141f5af66b022194",
    "protocolo": "f776b5ad7b380d45d92d36ea88c03d006dad0c32f34f3d1c4025b4ca2f0ce8a9",
    "gabarito": "5640d0d68fa7104e3d084c9aa5ec9af2a6c0919d3295a572d3bbf44926e918b9",
}


def exigir(condicao, erro):
    if not condicao:
        raise ValueError(erro)


def ler(nome):
    texto = (PASTA / (nome + ".json")).read_text(encoding="utf-8")
    if nome in HASHES:
        exigir(sha256(texto.encode()).hexdigest() == HASHES[nome], nome)
    return ler_json(texto)


def custo(entrada, cache, saida):
    """USD de referência da API Wallet por milhão, sem inferir a fatura."""
    exigir(0 <= cache <= entrada and saida >= 0, "Uso inválido")
    return ((entrada-cache)*Decimal("0.06") + cache*Decimal("0.0012")
            + saida*Decimal("0.24")) / 1_000_000


def avaliar(obj, esperado):
    formato = set(obj) == {"final"} and isinstance(obj["final"], dict)
    dados = obj["final"] if formato else obj
    acerto = (set(dados) == set(esperado) and dados["politica"] == esperado["politica"]
              and dados["estados"] == esperado["estados"])
    for k in ("linhas", "ausentes", "extras"):
        valores = dados.get(k)
        tipo = int if k == "linhas" else str
        if (not isinstance(valores, list) or any(type(v) is not tipo for v in valores)
                or sorted(valores) != sorted(esperado[k])):
            acerto = False
    for k in ("bytes", "ocorrencias"):
        if k in esperado and (type(dados.get(k)) is not int or dados[k] != esperado[k]):
            acerto = False
    return int(acerto), int(acerto and formato)


def auditar(p, g, sessoes, candidata=None):
    skill = (BASE/"experimento/autonomia/v1.md").read_text(encoding="utf-8")
    if candidata is None:
        exigir(sha256(skill.encode()).hexdigest() == p["skill_sha256"], "Versão da skill")
        versoes = {"com": skill}
    else:
        versoes = {"v1": skill, "v2": candidata}
        exigir({k: sha256(v.encode()).hexdigest() for k,v in versoes.items()} == p["hashes"],
               "Versão divergente")
    pares = [(i, m) for i, ordem in p["ordem"].items() for m in ordem]
    exigir([(s["caso"], s["modo"]) for s in sessoes] == pares, "Pares ou ordem divergentes")
    for s in sessoes:
        i, modo = s["caso"], s["modo"]
        caso = p["casos"][i]
        sistema = p["sistema"] + ("\n" + versoes[modo] if modo != "sem" else "")
        msgs = [dict(role="system", content=sistema), dict(role="user", content=caso["tarefa"])]
        usos = dict.fromkeys(CAMPOS, 0)
        chamadas = s["chamadas"]
        exigir(1 <= len(chamadas) <= 4, "Sessão incompleta")
        for t, c in enumerate(chamadas, 1):
            corpo = dict(model=p["modelo"], messages=msgs, reasoning_effort=p["esforco"],
                         max_tokens=12000, stream=True)
            serial = json.dumps(corpo, ensure_ascii=False).encode()
            exigir(sha256(serial).hexdigest() == c["pedido_sha256"], "Pedido divergente")
            for k in ("entrada", "cache", "saida", "total"):
                exigir(type(c[k]) is int and c[k] >= 0, "Contagem inválida")
                usos[k] += c[k]
            exigir(c["entrada"] + c["saida"] == c["total"] and c["cache"] <= c["entrada"],
                   "Token duplicado ou ausente")
            usos["chamadas"] += 1
            obj = ler_json(c["resposta"])
            exigir(isinstance(obj, dict), "JSON inválido")
            if t == len(chamadas):
                exigir("final" in obj or t == 4, "Fim prematuro")
                usos["conteudo"], usos["contrato"] = avaliar(obj, g[i])
                break
            exigir("final" not in obj, "Chamada posterior ao fim")
            msgs.append(dict(role="assistant", content=c["resposta"]))
            consultas = obj.get("consultar", [])
            exigir(isinstance(consultas, list) and len(consultas) <= 10, "Consulta inválida")
            dados = [[k, caso["fontes"][k]] for k in consultas]
            usos["leituras"] += len(dados)
            texto = json.dumps(dados, ensure_ascii=False) if dados else "Formato inválido. Use o protocolo em JSON."
            if t == 3:
                texto += "\nAgora entregue o objeto final."
            msgs.append(dict(role="user", content=texto))
        yield dict(caso=i, modo=modo, **usos)


def conferir():
    return list(auditar(ler("protocolo"), ler("gabarito"), ler("sessoes")))


def somar(linhas, modo):
    return {k: sum(v[k] for v in linhas if v["modo"] == modo) for k in CAMPOS}


if __name__ == "__main__":
    linhas = conferir()
    for v in linhas:
        print(v["caso"], v["modo"], v["total"], "conteúdo", v["conteudo"], "contrato", v["contrato"])
    for modo in ("sem", "com"):
        r = somar(linhas, modo)
        print(modo, r, "USD estimado", custo(r["entrada"], r["cache"], r["saida"]))
