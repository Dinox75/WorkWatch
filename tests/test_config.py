import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from main import MONITORES, main


class ValidacaoTest(unittest.TestCase):
    def verificar(self, texto):
        saida, erros = io.StringIO(), io.StringIO()
        with patch.object(Path, "open", return_value=io.StringIO(texto)):
            with patch("main.importlib.import_module") as importar:
                with redirect_stdout(saida), redirect_stderr(erros):
                    codigo = main(["--validar-config", "arquivo-de-teste.json"])
                importar.assert_not_called()
        return codigo, saida.getvalue(), erros.getvalue()

    def test_lista_modulos_sem_importar_dependencias_ou_ativar_sensores(self):
        config = {nome: {"enabled": nome == "window_tracker", "interval_seconds": 5}
                  for nome in MONITORES}
        codigo, saida, erros = self.verificar(json.dumps(config))
        self.assertEqual(codigo, 0)
        self.assertIn("Módulos ativos: window_tracker.", saida)
        self.assertEqual(erros, "")

    def test_rejeita_intervalo_booleano_e_zero(self):
        for intervalo in (True, 0, -1, float("inf")):
            with self.subTest(intervalo=intervalo):
                config = {nome: {"enabled": True, "interval_seconds": intervalo}
                          for nome in MONITORES}
                codigo, _, erros = self.verificar(json.dumps(config))
                self.assertEqual(codigo, 2)
                self.assertIn("interval_seconds", erros)

    def test_rejeita_json_quebrado(self):
        codigo, _, erros = self.verificar("{")
        self.assertEqual(codigo, 2)
        self.assertIn("Configuração inválida", erros)

    def test_todos_desativados_encerra_sem_importar_monitores(self):
        config = {nome: {"enabled": False} for nome in MONITORES}
        with patch.object(Path, "open", return_value=io.StringIO(json.dumps(config))):
            with patch("main.importlib.import_module") as importar:
                with redirect_stdout(io.StringIO()) as saida:
                    self.assertEqual(main([]), 0)
                importar.assert_not_called()
        self.assertIn("Monitoramento não iniciado", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
