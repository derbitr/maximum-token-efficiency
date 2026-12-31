"""Pico de alocações Python ao localizar dois trechos em arquivo sintético."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gc
import json
import platform
import tracemalloc

from ferramentas.contexto import trechos, trechos_arquivo


def medir(leitura):
    gc.collect()
    tracemalloc.start()
    try:
        saida = leitura()
        pico = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return saida, pico


def comparar(linhas=100_000):
    if type(linhas) is not int or linhas < 20:
        raise ValueError("A amostra precisa de pelo menos 20 linhas")
    with TemporaryDirectory() as pasta:
        p = Path(pasta)/"relatorio.txt"
        with p.open("w",encoding="utf-8",newline="\n") as f:
            for i in range(1,linhas+1):
                caso = "lote-47" if i in (5,linhas-4) else "rotina"
                print(f"Linha de acompanhamento numero {i} {caso}",file=f)
        a, pico_a = medir(lambda:trechos(p.read_text(encoding="utf-8"),"lote-47"))
        b, pico_b = medir(lambda:trechos_arquivo(p,"lote-47"))
        if a != b or len(b.splitlines()) != 10:
            raise ValueError("As janelas não correspondem")
        return dict(python=platform.python_version(), linhas=linhas, bytes_arquivo=p.stat().st_size,
                    saida_igual=True,linhas_de_saida=10,
                    pico_python_bytes={"leitura_inteira":pico_a,"linha_a_linha":pico_b})


if __name__ == "__main__":
    print(json.dumps(comparar(),indent=2))
