"""Pruebas de las mejoras de 27/11: ficha de acceso sin contraseñas, IP fijada, alertas sostenidas persistidas."""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import server  # noqa: E402


class FichaAcceso(unittest.TestCase):
    def test_descarta_claves_que_no_son_usuario_metodo_o_nota(self):
        ficha = server.ficha_acceso({"usuario": "ana", "metodo": "SSH", "password": "NO", "clave": "NO"})
        self.assertEqual(ficha, {"usuario": "ana", "metodo": "SSH"})
        self.assertNotIn("password", str(server.ficha_acceso({"password": "x"})))

    def test_no_acepta_valores_que_no_son_objeto(self):
        self.assertIsNone(server.ficha_acceso("malo"))
        self.assertIsNone(server.ficha_acceso(None))

    def test_validate_config_conserva_la_ficha_limpia(self):
        out = server.validate_config({"maquinas": {"SecSrv01": {"acceso": {"metodo": "SSH", "clave": "x"}}}})
        self.assertEqual(out["maquinas"]["SecSrv01"]["acceso"], {"metodo": "SSH"})


class IpFijada(unittest.TestCase):
    def test_ip_valida_se_conserva(self):
        out = server.validate_config({"maquinas": {"wazuh-server": {"ip": "192.168.56.20"}}})
        self.assertEqual(out["maquinas"]["wazuh-server"]["ip"], "192.168.56.20")

    def test_ip_invalida_se_rechaza(self):
        with self.assertRaises(ValueError):
            server.validate_config({"maquinas": {"x": {"ip": "no-es-ip"}}})


class AlertasSostenidas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.patch = mock.patch.object(server, "DATA_DIR", self.tmp)
        self.patch.start()
        server._high_since.clear()
        server._high_loaded = False

    def tearDown(self):
        self.patch.stop()
        server._high_since.clear()
        server._high_loaded = False

    def test_el_desde_sobrevive_a_un_reinicio(self):
        now = datetime.now(timezone.utc)
        server.sustained("mem", 95, 90, 5, now)
        # Simula reinicio del servidor: se borra la memoria y se vuelve a leer el archivo.
        server._high_since.clear()
        server._high_loaded = False
        later = now + timedelta(minutes=6)
        self.assertIsNotNone(server.sustained("mem", 95, 90, 5, later))

    def test_bajar_del_umbral_borra_el_contador(self):
        now = datetime.now(timezone.utc)
        server.sustained("cpu", 95, 90, 5, now)
        server.sustained("cpu", 10, 90, 5, now)
        self.assertNotIn("cpu", server._high_since)


if __name__ == "__main__":
    unittest.main()
