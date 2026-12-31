"""Contrato de tempo dos MP4, testável sem FFmpeg."""
from fractions import Fraction
import unittest

from laboratorio.verificar_video import conferir_tempos


class Cadencia(unittest.TestCase):
    def setUp(self):
        self.base = Fraction(1, 60_000)
        self.frames = [{"pts": i*1000, "duration": 1000} for i in range(1860)]

    def test_ordem_de_decodificacao(self):
        conferir_tempos(self.frames[::-1], self.base, 60)

    def test_master(self):
        frames = [{"pts": i*500, "duration": 500} for i in range(3720)]
        conferir_tempos(frames, self.base, 120)

    def test_quadro_faltando(self):
        with self.assertRaisesRegex(ValueError, "Total"):
            conferir_tempos(self.frames[:-1], self.base, 60)

    def test_horario_duplicado(self):
        self.frames[300]["pts"] = self.frames[299]["pts"]
        with self.assertRaisesRegex(ValueError, "PTS"):
            conferir_tempos(self.frames, self.base, 60)

    def test_duracao_incorreta(self):
        self.frames[300]["duration"] += 1
        with self.assertRaisesRegex(ValueError, "Duração"):
            conferir_tempos(self.frames, self.base, 60)
