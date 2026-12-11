"""Pruebas internas; excluir de la entrega. El oraculo NO es parte de la MT.

Ejecutar: python3 verificar_maquina.py
Un timeout externo puede envolver este proceso; el simulador no tiene tope.
"""

import itertools
import json
import random
import re
from pathlib import Path

import main
from generar_maquina import generar_configuracion


def oraculo(numeros, objetivo):
    alcanzables = {0}
    for numero in numeros:
        alcanzables |= {suma + numero for suma in alcanzables}
    return objetivo in alcanzables


def comprobar(palabra, esperado, configuracion, transiciones):
    obtenido = main.simular(palabra, configuracion, transiciones)
    assert obtenido == esperado, (palabra, esperado, obtenido)


def comprobar_recorrido(palabra, esperado, configuracion, transiciones):
    """Comprueba tambien que una palabra valida llega a un estado terminal.

    Usa primitivas del interprete real; cuenta pasos solo para informar.
    No interrumpe ni altera las decisiones de la maquina.
    """
    cinta = main.crear_cinta(palabra)
    cabezal = 0
    estado = configuracion['estado_inicial']
    terminales = [configuracion['estado_aceptacion'], configuracion['estado_rechazo']]
    pasos = 0
    while estado not in terminales:
        simbolo = cinta.get(cabezal, configuracion['vacio'])
        assert (estado, simbolo) in transiciones, (palabra, estado, simbolo, cabezal)
        estado, cabezal = main.ejecutar_transicion(cinta, cabezal, transiciones[estado, simbolo])
        pasos += 1
    assert (estado == terminales[0]) == esperado, palabra
    return pasos


def verificar():
    ruta = Path(__file__).with_name('transiciones.json')
    configuracion = main.cargar_configuracion(ruta)
    assert configuracion == generar_configuracion(), 'JSON desactualizado'
    main.validar_configuracion(configuracion)
    transiciones = main.preparar_transiciones(configuracion['transiciones'])
    assert all(regla[2] in ['I', 'D'] for regla in transiciones.values())
    casos = 0
    # Todas las listas de hasta 3 ocurrencias, valores 0..3 y objetivos 0..11.
    for longitud in range(4):
        for numeros in itertools.product(range(4), repeat=longitud):
            for objetivo in range(12):
                palabra = ','.join(map(str, numeros)) + ';' + str(objetivo)
                comprobar(palabra, oraculo(numeros, objetivo), configuracion, transiciones)
                casos += 1
    # Datos reproducibles con cifras distintas, varias longitudes y ceros iniciales.
    azar = random.Random(20261202)
    for _ in range(150):
        numeros = [azar.randrange(1000) for _ in range(azar.randrange(1, 6))]
        objetivo = azar.randrange(4000)
        if azar.randrange(2):
            objetivo = sum(n for n in numeros if azar.randrange(2))
        palabra = ','.join(str(n).zfill(azar.randrange(1, 6)) for n in numeros)
        palabra += ';' + str(objetivo).zfill(6)
        comprobar(palabra, oraculo(numeros, objetivo), configuracion, transiciones)
        casos += 1
    especiales = {
        '3,34,4,12,5,2;9': True,
        '99,1;100': True, '1,99;100': True,
        '9999,1;10000': True, '9999,1;10001': False,
        '999,999,999;2997': True,
        '19;9': False, '9;19': False,
        '000,000;0000': True, '000,000;0001': False,
        '1,1;2': True, '1,1;3': False,
        ';0': True, ';000': True, ';1': False,
        '10000000000000000000000000000000000000000000000000;10000000000000000000000000000000000000000000000000': True,
    }
    pasos_maximos = 0
    for palabra, esperado in especiales.items():
        comprobar(palabra, esperado, configuracion, transiciones)
        pasos_maximos = max(pasos_maximos, comprobar_recorrido(palabra, esperado, configuracion, transiciones))
        casos += 1
    # Rechazos sintacticos dentro de Sigma no dependen de un filtro de interfaz.
    malformadas = 0
    patron = re.compile(r'(?:[0-9]+(?:,[0-9]+)*)?;[0-9]+')
    for longitud in range(6):
        for simbolos in itertools.product('0,;', repeat=longitud):
            palabra = ''.join(simbolos)
            if patron.fullmatch(palabra) is None:
                comprobar(palabra, False, configuracion, transiciones)
                malformadas += 1
    for palabra in ['1,;0', ',1;0', '1,,2;0', '1;2;3', ';', '', '123', '1;2,3']:
        comprobar(palabra, False, configuracion, transiciones)
        malformadas += 1
    for palabra in ['-1;0', '1; 1', 'a;0', '1;1#', '１;1']:
        try:
            main.simular(palabra, configuracion, transiciones)
        except ValueError:
            pass
        else:
            raise AssertionError('Se esperaba simbolo fuera de Sigma: ' + palabra)
    print(f'OK: {casos} instancias validas, {malformadas} malformadas y 5 fuera de Sigma.')
    print(f'{len(configuracion["estados"])} estados; {len(transiciones)} reglas; maximo observado en casos especiales: {pasos_maximos} pasos.')


if __name__ == '__main__':
    verificar()
