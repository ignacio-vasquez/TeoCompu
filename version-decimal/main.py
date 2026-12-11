"""Evaluacion 4: simulador de maquina de Turing para Subset Sum.

Integrantes:
- Eric Cerna Lizama - 22.127.660-4
- Pablo Cofre Gonzalez - 21.918.223-6
- Ignacio Vasquez Rodriguez - 21.954.896-6

Resumen: carga una MT desde JSON y ejecuta sus transiciones sobre una cinta,
sin tope de pasos. Lee por teclado o archivo y muestra aceptacion o rechazo.
Con entrada por archivo tambien guarda el resultado. La configuracion incluida
enumera subconjuntos y calcula sus sumas mediante movimientos y escrituras.
"""

import json
import sys
from ast import literal_eval
from pathlib import Path


def comprobar_claves(pares):
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ValueError(f"Clave repetida en el JSON: {clave}")
        objeto[clave] = valor
    return objeto


def cargar_configuracion(ruta):
    with open(ruta, "r", encoding="utf-8") as archivo:
        configuracion = json.load(archivo, object_pairs_hook=comprobar_claves)
    return configuracion


def preparar_transiciones(transiciones_json):
    transiciones = {}
    for clave, instruccion in transiciones_json.items():
        try:
            par = literal_eval(clave)
        except (ValueError, SyntaxError):
            raise ValueError(f"Clave de transicion invalida: {clave}") from None

        if not isinstance(par, tuple) or len(par) != 2:
            raise ValueError(f"La clave debe contener un estado y un simbolo: {clave}")
        if not all(isinstance(elemento, str) for elemento in par):
            raise ValueError(f"El estado y el simbolo deben ser texto: {clave}")
        if not isinstance(instruccion, list) or len(instruccion) != 3:
            raise ValueError(f"La transicion debe indicar estado, escritura y movimiento: {clave}")
        if par in transiciones:
            raise ValueError(f"Transicion repetida: {clave}")

        transiciones[par] = instruccion
    return transiciones


def validar_configuracion(configuracion):
    campos = [
        "alfabeto_cinta", "alfabeto_entrada", "vacio", "estados",
        "estado_inicial", "estado_aceptacion", "estado_rechazo", "transiciones",
    ]
    if not isinstance(configuracion, dict):
        raise ValueError("La configuracion debe ser un objeto JSON")
    for campo in campos:
        if campo not in configuracion:
            raise ValueError(f"Falta el campo: {campo}")

    for campo in ["estados", "alfabeto_cinta", "alfabeto_entrada"]:
        valores = configuracion[campo]
        if not isinstance(valores, list):
            raise ValueError(f"El campo {campo} debe ser una lista")
        if not all(isinstance(valor, str) and valor for valor in valores):
            raise ValueError(f"El campo {campo} debe contener textos no vacios")
        if len(valores) != len(set(valores)):
            raise ValueError(f"El campo {campo} contiene elementos repetidos")

    estados = configuracion["estados"]
    cinta = configuracion["alfabeto_cinta"]
    entrada = configuracion["alfabeto_entrada"]
    if not estados or not cinta:
        raise ValueError("Los estados y el alfabeto de cinta no pueden estar vacios")
    if any(len(simbolo) != 1 for simbolo in entrada):
        raise ValueError("Cada simbolo de entrada debe tener un caracter")
    if any(simbolo not in cinta for simbolo in entrada):
        raise ValueError("El alfabeto de entrada debe estar incluido en el de cinta")
    if configuracion["vacio"] not in cinta:
        raise ValueError("El blanco debe pertenecer al alfabeto de cinta")
    if configuracion["vacio"] in entrada:
        raise ValueError("El blanco no puede pertenecer al alfabeto de entrada")
    for campo in ["estado_inicial", "estado_aceptacion", "estado_rechazo"]:
        if configuracion[campo] not in estados:
            raise ValueError(f"El campo {campo} debe indicar un estado declarado")
    if configuracion["estado_aceptacion"] == configuracion["estado_rechazo"]:
        raise ValueError("Los estados de aceptacion y rechazo deben ser distintos")

    if not isinstance(configuracion["transiciones"], dict):
        raise ValueError("Las transiciones deben ser un objeto JSON")
    transiciones = preparar_transiciones(configuracion["transiciones"])
    for (estado, simbolo), instruccion in transiciones.items():
        siguiente, escritura, movimiento = instruccion
        if estado not in estados or siguiente not in estados:
            raise ValueError("Una transicion usa un estado no declarado")
        if simbolo not in cinta:
            raise ValueError("Una transicion lee un simbolo fuera del alfabeto de cinta")
        if escritura != "-" and escritura not in cinta:
            raise ValueError("Una transicion escribe un simbolo fuera del alfabeto de cinta")
        if movimiento not in ["I", "D"]:
            raise ValueError("El movimiento debe ser I o D")


def crear_cinta(palabra):
    cinta = {}
    for posicion, simbolo in enumerate(palabra):
        cinta[posicion] = simbolo
    return cinta


def ejecutar_transicion(cinta, cabezal, instruccion):
    siguiente, escritura, movimiento = instruccion

    if escritura != "-":
        cinta[cabezal] = escritura

    if movimiento == "D":
        cabezal += 1
    elif movimiento == "I":
        cabezal -= 1

    return siguiente, cabezal


def simular(palabra, configuracion, transiciones):
    if any(simbolo not in configuracion["alfabeto_entrada"] for simbolo in palabra):
        raise ValueError("La palabra contiene simbolos fuera del alfabeto de entrada")

    cinta = crear_cinta(palabra)
    cabezal = 0
    estado = configuracion["estado_inicial"]
    blanco = configuracion["vacio"]

    while estado not in [configuracion["estado_aceptacion"], configuracion["estado_rechazo"]]:
        simbolo = cinta.get(cabezal, blanco)
        instruccion = transiciones.get((estado, simbolo))
        if instruccion is None:
            return False
        estado, cabezal = ejecutar_transicion(cinta, cabezal, instruccion)

    return estado == configuracion["estado_aceptacion"]


def normalizar_entrada(palabra):
    """Representa S como conjunto. No calcula sumas ni decide pertenencia."""
    partes = palabra.split(';')
    if len(partes) != 2:
        raise ValueError('Use el formato 3,4,5;9')
    texto_conjunto, objetivo = partes
    numeros = []
    if texto_conjunto:
        numeros = texto_conjunto.split(',')
    valores = numeros + [objetivo]
    for valor in valores:
        if not valor or any(digito not in '0123456789' for digito in valor):
            raise ValueError('Se esperan enteros no negativos, sin espacios')
    conjunto = []
    for numero in numeros:
        numero = numero.lstrip('0') or '0'
        if numero not in conjunto:
            conjunto.append(numero)
    objetivo = objetivo.lstrip('0') or '0'
    return ','.join(conjunto) + ';' + objetivo


def leer_opciones(argumentos):
    opciones = {}
    posicion = 0
    while posicion < len(argumentos):
        opcion = argumentos[posicion]
        if opcion not in ['--entrada', '--salida', '--configuracion']:
            raise ValueError(f'Opcion desconocida: {opcion}. Use --ayuda')
        if opcion in opciones:
            raise ValueError(f'Opcion repetida: {opcion}')
        if posicion + 1 >= len(argumentos):
            raise ValueError(f'Falta la ruta para {opcion}')
        opciones[opcion] = Path(argumentos[posicion + 1])
        posicion += 2
    return opciones


def leer_palabra_archivo(ruta):
    # splitlines permite LF o CRLF y un salto de linea final.
    texto = ruta.read_text(encoding='utf-8-sig')
    lineas = texto.splitlines()
    if len(lineas) != 1:
        raise ValueError('El archivo debe contener una sola linea con una palabra')
    return lineas[0]


def main(argumentos=None):
    if argumentos is None:
        argumentos = sys.argv[1:]
    if argumentos == ['--ayuda']:
        print('Teclado: python3 main.py')
        print('Archivo: python3 main.py --entrada entrada.txt --salida salida.txt')
        print('Otra MT: python3 main.py --configuracion otra_maquina.json')
        print('Formato Subset Sum: 3,34,4,12,5,2;9. Conjunto vacio: ;0')
        return 0

    try:
        opciones = leer_opciones(argumentos)
        ruta = opciones.get('--configuracion', Path(__file__).resolve().parent / 'transiciones.json')
        entrada = opciones.get('--entrada')
        salida = opciones.get('--salida')
        if entrada is not None and salida is None:
            salida = entrada.parent / 'salida.txt'
        if salida is not None:
            protegidos = [ruta.resolve(), Path(__file__).resolve()]
            if entrada is not None:
                protegidos.append(entrada.resolve())
            if salida.resolve() in protegidos:
                raise ValueError('La salida debe ser distinta de la entrada, la configuracion y main.py')
        configuracion = cargar_configuracion(ruta)
        validar_configuracion(configuracion)
        transiciones = preparar_transiciones(configuracion['transiciones'])
    except (OSError, ValueError) as error:
        print(f'Error de configuracion u opciones: {error}', file=sys.stderr)
        return 1

    try:
        if entrada is None:
            palabra = input('Ingrese la palabra: ')
        else:
            palabra = leer_palabra_archivo(entrada)
    except (OSError, ValueError, EOFError) as error:
        print(f'Error de entrada: {error or "No se recibio una palabra"}', file=sys.stderr)
        return 1

    try:
        if '--configuracion' not in opciones:
            palabra = normalizar_entrada(palabra)
        aceptada = simular(palabra, configuracion, transiciones)
    except ValueError:
        aceptada = False

    resultado = 'Palabra aceptada' if aceptada else 'Palabra rechazada'
    if salida is not None:
        try:
            salida.write_text(resultado + '\n', encoding='utf-8')
        except OSError as error:
            print(f'Error de salida: {error}', file=sys.stderr)
            return 1
    print(resultado)
    return 0


if __name__ == '__main__':
    sys.exit(main())
