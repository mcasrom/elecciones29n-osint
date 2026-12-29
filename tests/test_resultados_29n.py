import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "data" / "resultados_29n.json"


class Resultados29NTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(RES.read_text(encoding="utf-8"))

    def test_porcentajes_calculados_con_votos_validos(self):
        validos = self.data["votos_validos"]
        self.assertGreater(validos, sum(self.data["votos"].values()))
        esperados = {"PP": 32.53, "PSOE": 28.87, "VOX": 16.10}
        for party, expected in esperados.items():
            actual = 100.0 * self.data["votos"][party] / validos
            self.assertLessEqual(abs(actual - expected), 0.02, (party, actual, expected))

    def test_diputados_suman_350_y_ajuste_escrutinio_general(self):
        self.assertEqual(sum(self.data["diputados"].values()), 350)
        self.assertEqual(self.data["diputados"]["PSOE"], 117)
        self.assertEqual(self.data["diputados"]["BNG"], 2)

    def test_importacion_incluye_fa_y_marcas_de_frente_amplio(self):
        votes = self.data["votos"]
        for party in ("FA", "Compromís-EUPV-Podem-ERPV", "Adelante Andalucía", "EH Bildu", "BNG"):
            self.assertIn(party, votes)


if __name__ == "__main__":
    unittest.main()
