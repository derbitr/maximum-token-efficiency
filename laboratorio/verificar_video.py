"""Audita o MP4 do ensaio localmente usando FFprobe e FFmpeg."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess

VIDEO = Path(__file__).resolve().parents[1] / "midia" / "RTK-75-arquivos.mp4"


def exigir(ok, mensagem):
    if not ok:
        raise ValueError(mensagem)


def executar(*cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE,
                          encoding="utf-8", timeout=300).stdout


def conferir_tempos(pacotes, base, fps):
    # Os B-frames podem trocar a ordem de decodificação. Usar a ordem de exibição.
    pts = sorted(int(p["pts"]) for p in pacotes)
    passo = Fraction(1, fps) / base
    exigir(len(pts) == 31 * fps, "Total de quadros inesperado.")
    exigir(all(x == i * passo for i, x in enumerate(pts)), "Cadência irregular nos PTS.")
    exigir(all(int(p["duration"]) == passo for p in pacotes), "Duração de quadro irregular.")


def auditar(arquivo, fps):
    exigir(arquivo.is_file(), "MP4 ausente.")
    for exe in ("ffprobe", "ffmpeg"):
        exigir(shutil.which(exe), f"Instale {exe} e confira o PATH.")
    dados = json.loads(executar(
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,width,height,pix_fmt,color_space,avg_frame_rate,time_base,duration,bit_rate"
        ":packet=pts,duration", "-of", "json", str(arquivo.resolve())))
    exigir(len(dados["streams"]) == 1, "O piloto deve ter só a faixa de vídeo.")
    s = dados["streams"][0]
    exigir((s["width"], s["height"]) == (1080, 1350), "Dimensões inesperadas.")
    exigir((s["codec_name"], s["pix_fmt"], s["color_space"]) == ("h264", "yuv420p", "bt709"),
           "Codec, subamostragem ou matriz de cor inesperada.")
    exigir(Fraction(s["avg_frame_rate"]) == fps and Fraction(s["duration"]) == 31,
           "Taxa de quadros ou duração incorreta.")
    conferir_tempos(dados["packets"], Fraction(s["time_base"]), fps)
    # Comparar o conteúdo decodificado de quadros consecutivos, sem conversão de fps.
    tamanho = 1080 * 1350 * 3 // 2  # YUV 4:2:0 de 8 bits
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "3",
           "-i", str(arquivo.resolve()), "-map", "0:v:0", "-vsync", "0",
           "-threads", "1", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"]
    quadros = repetidos = pico = seguidos = 0
    anterior = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=tamanho) as processo:
        while atual := processo.stdout.read(tamanho):
            exigir(len(atual) == tamanho, "Quadro incompleto.")
            seguidos = seguidos + 1 if anterior == atual else 0
            repetidos += int(seguidos > 0)
            pico = max(pico, seguidos)
            anterior = atual
            quadros += 1
        exigir(processo.wait() == 0, "Erro na decodificação.")
    exigir(quadros == 31 * fps, "Decodificação incompleta.")
    return dict(arquivo=arquivo.name, fps=fps, quadros=quadros, segundos=31,
                intervalo_ms=round(1000/fps, 6), pts_regulares=True,
                bitrate_mbps=round(int(s["bit_rate"])/1e6, 3),
                pares_identicos=repetidos, maior_sequencia_de_repeticoes=pico)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arquivo", nargs="?", type=Path, default=VIDEO)
    cli.add_argument("--fps", type=int, choices=(60, 120), default=60)
    args = cli.parse_args()
    try:
        print(json.dumps(auditar(args.arquivo, args.fps), indent=2))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        cli.error(str(exc))
