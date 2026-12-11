"""Pruebas internas; no se incluyen en la entrega."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('evaluacion4_main', BASE / 'main.py')
programa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(programa)


class Interfaz(unittest.TestCase):
    def test_normalizar_conjunto_sin_resolverlo(self):
        self.assertTrue(hasattr(programa, 'normalizar_entrada'), 'Falta normalizar_entrada')
        for original, esperado in [('03,3,04;007', '3,4;7'), (';0', ';0'), ('000,0;000', '0;0'), ('3,34,4,12,5,2;9', '3,34,4,12,5,2;9')]:
            self.assertEqual(programa.normalizar_entrada(original), esperado)
        for palabra in ['', '3,,4;7', '3;7;0', '-3;0', '3; 3', '3;', ',;0', '٣;3', '3,;0']:
            with self.assertRaises(ValueError, msg=palabra):
                programa.normalizar_entrada(palabra)

    def ejecutar(self, args, entrada=None):
        return subprocess.run([sys.executable, str(BASE / 'main.py')] + args, input=entrada, text=True, capture_output=True, timeout=10)

    def test_archivo_y_maquina_generica(self):
        with tempfile.TemporaryDirectory() as temporal:
            carpeta = Path(temporal)
            config = carpeta / 'maquina.json'
            datos = dict(alfabeto_cinta=['a', '_'], alfabeto_entrada=['a'], vacio='_', estados=['q', 'si', 'no'], estado_inicial='q', estado_aceptacion='si', estado_rechazo='no', transiciones={"('q', 'a')": ['si', 'a', 'D']})
            config.write_text(json.dumps(datos))
            entrada = carpeta / 'entrada.txt'
            salida = carpeta / 'salida.txt'
            entrada.write_text('a\n')
            args = ['--configuracion', str(config), '--entrada', str(entrada), '--salida', str(salida)]
            resultado = self.ejecutar(args)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(resultado.stdout, 'Palabra aceptada\n')
            self.assertEqual(salida.read_text(), 'Palabra aceptada\n')
            entrada.write_text('a\na\n')
            resultado = self.ejecutar(args)
            self.assertEqual(resultado.returncode, 1)
            self.assertIn('una sola linea', resultado.stderr)
            entrada.write_text('a\n')
            resultado = self.ejecutar(['--configuracion', str(config), '--entrada', str(entrada), '--salida', str(entrada)])
            self.assertEqual(resultado.returncode, 1)
            self.assertEqual(entrada.read_text(), 'a\n')

    def test_ayuda_y_argumentos_invalidos(self):
        resultado = self.ejecutar(['--ayuda'])
        self.assertEqual(resultado.returncode, 0)
        self.assertIn('--entrada', resultado.stdout)
        resultado = self.ejecutar(['--desconocido'])
        self.assertEqual(resultado.returncode, 1)
        self.assertIn('Error', resultado.stderr)


if __name__ == '__main__':
    unittest.main()
