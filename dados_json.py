"""Leitura estrita de objetos enviados pelo terminal e pelo hook."""
import json
import math


def _objeto(pares):
    obj = {}
    for chave, valor in pares:
        if chave in obj:
            raise ValueError("Chave JSON repetida.")
        obj[chave] = valor
    return obj


def numero_finito(valor):
    numero = float(valor)
    if not math.isfinite(numero):
        raise ValueError("Número JSON fora do intervalo finito.")
    return numero


def ler_json(texto, *, decimal=numero_finito):
    return json.loads(texto, object_pairs_hook=_objeto,
                      parse_constant=numero_finito, parse_float=decimal)
