"""Repete o ensaio em sete tamanhos e escreve o JSON em stdout."""
import json
import tempfile
from pathlib import Path


def ensaios():
    from laboratorio.medir import comparar
    registros = []
    for n in (10, 49, 50, 51, 75, 100, 250):
        with tempfile.TemporaryDirectory() as pasta:
            dados, _ = comparar(n, Path(pasta))
        m = dados["medidas"]
        tudo = m["rtk_com_recall"]
        registros.append(dict(arquivos=n, visiveis=m["rtk"]["encontrados"],
                              recuperados=m["recall"]["encontrados"],
                              total=tudo["encontrados"], exato=tudo["exato"] and "erro" not in dados))
    return registros


def main():
    registros = ensaios()
    print(json.dumps(registros, indent=2))
    if not all(r["exato"] for r in registros):
        raise SystemExit("Falha de cobertura após recall. Consulte o JSON acima.")


if __name__ == "__main__":
    main()
