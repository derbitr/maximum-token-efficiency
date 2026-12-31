"""Recalcula os dois ensaios de três condições. Somente leitura local."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from laboratorio.auditar_agentes import auditar, custo, exigir, somar
from ferramentas.dados_json import ler_json

BASE = Path(__file__).resolve().parents[1] / "experimento"
MODOS = ("sem", "v1", "v2")
HASHES = {
    "v2": (
        "8cdcaa56c49bc3d901afac67d3aa9054b07836c54fbccd44404fb8d6d369b162",
        "ae99ec5af7c078f28a8cc09521db0b45f5fb1830d1f38bb794505fbbfc8b4989",
        "f58e9460cdda7fb49bbf434434ee6b476813f4d67b5898e55f4f104e0765a904"),
    "confirmacao": (
        "4a2c9f436ea0a41d4d6024e2465ac4f7857a626153de92d18be11214a47b1571",
        "891b76712720aa3ad59874d982d36cb4af0380d58abd1c651fd1fc0db505e9a9",
        "a4ed5f6708ea83407511678c3553d30debc29c1754ea555b72aef6839d608510"),
}


def arquivos(rodada):
    raiz = BASE / rodada
    registros = []
    for nome, h in zip(("protocolo", "gabarito", "sessoes"), HASHES[rodada]):
        texto = (raiz / (nome + ".json")).read_text(encoding="utf-8")
        exigir(sha256(texto.encode()).hexdigest() == h, nome)
        registros.append(ler_json(texto))
    return (*registros, (raiz/"candidata.md").read_text(encoding="utf-8"))


def revisar(p, g, sessoes, candidata):
    exigir(len(g) == 6 and set(p["ordem"]) == set(p["casos"]) == set(g), "Casos")
    exigir(set(map(tuple, p["ordem"].values())) == set(permutations(MODOS)), "Ordem")
    linhas = list(auditar(p, g, sessoes, candidata))
    for linha, s in zip(linhas, sessoes):
        alvo = g[s["caso"]]
        resposta = ler_json(s["chamadas"][-1]["resposta"])
        dados = resposta.get("final", resposta)
        if not isinstance(dados, dict):
            dados = {}
        decisao = dados.get("politica")
        if isinstance(decisao,dict):
            decisao = decisao.get("decisao")
        # A primeira rodada também recebeu "liberar (parecer ...)".
        # Esse indicador isolado não altera o acerto de formato.
        linha["decisao"] = int(isinstance(decisao,str) and
                               decisao.split()[:1] == [alvo["politica"]])
        linha["leituras_log"] = sum("log" in ler_json(c["resposta"]).get("consultar", [])
                                   for c in s["chamadas"][:-1])
        linha["contagem"] = None if "ocorrencias" not in alvo else int(
            type(dados.get("ocorrencias")) is int and dados["ocorrencias"] == alvo["ocorrencias"])
    return linhas


def resumo(linhas):
    resultados = {}
    for modo in MODOS:
        r = somar(linhas, modo)
        r["usd"] = custo(r["entrada"], r["cache"], r["saida"])
        r["decisao"] = sum(v["decisao"] for v in linhas if v["modo"] == modo)
        r["contagens"] = sum(v["contagem"] or 0 for v in linhas if v["modo"] == modo)
        resultados[modo] = r
    return resultados


def preferir_v2(r):
    return all(r["v2"]["contrato"] >= r[k]["contrato"]
               and r["v2"]["decisao"] >= r[k]["decisao"]
               and r["v2"]["total"] < r[k]["total"]
               and r["v2"]["usd"] < r[k]["usd"] for k in ("sem", "v1"))


def painel():
    dados = {}
    for nome in HASHES:
        p, g, sessoes, candidata = arquivos(nome)
        linhas = revisar(p, g, sessoes, candidata)
        for linha, s in zip(linhas, sessoes):
            linha["consultas"] = [ler_json(c["resposta"]).get("consultar", [])
                                  for c in s["chamadas"][:-1]]
            linha["resposta"] = ler_json(s["chamadas"][-1]["resposta"])
        dados[nome] = dict(linhas=linhas, esperado=g, tarefas={
            k: v["tarefa"] for k,v in p["casos"].items()})
    return dados


if __name__ == "__main__":
    for rodada in HASHES:
        linhas = revisar(*arquivos(rodada))
        print(rodada, "· tokens e acertos estritos por caso")
        for v in linhas:
            print(v["caso"], v["modo"], v["total"], v["contrato"])
        r = resumo(linhas)
        for modo, dados in r.items():
            print(modo, dados)
        print("Critério de preferência atendido?", preferir_v2(r))
