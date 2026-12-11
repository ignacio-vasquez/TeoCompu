"""Evaluación 4: simulador de máquina de Turing y suma de subconjuntos.

Integrantes:
- Eric Cerna Lizama - 22.627.660-4
- Pablo Cofré González - 21.918.223-6
- Ignacio Vásquez Rodríguez - 21.954.896-6

Resumen: simulador determinista de máquina de Turing de una cinta con movimientos
izquierda (I) y derecha (D). Para Subset Sum carga la máquina fija desde
subset_sum.json, codifica el conjunto S y el objetivo T en unario con signo
(p para +1, n para -1), enumera las selecciones posibles (E excluido, M incluido)
y cancela marcas opuestas para decidir si algún subconjunto suma T. También
permite cargar otras máquinas desde archivos JSON y acepta entrada por teclado o
archivo de texto plano.
"""

import json
import sys
from ast import literal_eval
from pathlib import Path


# --- Carga, validación y simulación genérica de la máquina de Turing ---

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
            raise ValueError(f"Clave de transición inválida: {clave}") from None

        if not isinstance(par, tuple) or len(par) != 2:
            raise ValueError(f"La clave debe contener un estado y un símbolo: {clave}")
        if not all(isinstance(elemento, str) for elemento in par):
            raise ValueError(f"El estado y el símbolo deben ser texto: {clave}")
        if not isinstance(instruccion, list) or len(instruccion) != 3:
            raise ValueError(
                f"La transición debe indicar estado, escritura y movimiento: {clave}"
            )
        if par in transiciones:
            raise ValueError(f"Transición repetida: {clave}")

        transiciones[par] = instruccion
    return transiciones


def validar_configuracion(configuracion):
    campos = [
        "alfabeto_cinta", "alfabeto_entrada", "vacio", "estados",
        "estado_inicial", "estado_aceptacion", "estado_rechazo", "transiciones",
    ]
    if not isinstance(configuracion, dict):
        raise ValueError("La configuración debe ser un objeto JSON")
    for campo in campos:
        if campo not in configuracion:
            raise ValueError(f"Falta el campo: {campo}")

    for campo in ["estados", "alfabeto_cinta", "alfabeto_entrada"]:
        valores = configuracion[campo]
        if not isinstance(valores, list):
            raise ValueError(f"El campo {campo} debe ser una lista")
        if not all(isinstance(valor, str) and valor for valor in valores):
            raise ValueError(f"El campo {campo} debe contener textos no vacíos")
        if len(valores) != len(set(valores)):
            raise ValueError(f"El campo {campo} contiene elementos repetidos")

    estados = configuracion["estados"]
    cinta = configuracion["alfabeto_cinta"]
    entrada = configuracion["alfabeto_entrada"]
    if not estados or not cinta:
        raise ValueError("Los estados y el alfabeto de cinta no pueden estar vacíos")
    if any(len(simbolo) != 1 for simbolo in entrada):
        raise ValueError("Cada símbolo de entrada debe tener un carácter")
    if any(simbolo not in cinta for simbolo in entrada):
        raise ValueError("El alfabeto de entrada debe estar incluido en el de cinta")
    for campo in ["vacio", "estado_inicial", "estado_aceptacion", "estado_rechazo"]:
        if not isinstance(configuracion[campo], str):
            raise ValueError(f"El campo {campo} debe ser texto")
    if configuracion["vacio"] not in cinta:
        raise ValueError("El blanco debe pertenecer al alfabeto de cinta")
    if configuracion["vacio"] in entrada:
        raise ValueError("El blanco no puede pertenecer al alfabeto de entrada")
    for campo in ["estado_inicial", "estado_aceptacion", "estado_rechazo"]:
        if configuracion[campo] not in estados:
            raise ValueError(f"El campo {campo} debe indicar un estado declarado")
    if configuracion["estado_aceptacion"] == configuracion["estado_rechazo"]:
        raise ValueError("Los estados de aceptación y rechazo deben ser distintos")

    if not isinstance(configuracion["transiciones"], dict):
        raise ValueError("Las transiciones deben ser un objeto JSON")
    transiciones = preparar_transiciones(configuracion["transiciones"])
    for (estado, simbolo), instruccion in transiciones.items():
        siguiente, escritura, movimiento = instruccion
        if not all(isinstance(elemento, str) for elemento in instruccion):
            raise ValueError("Los tres elementos de una transición deben ser texto")
        if estado not in estados or siguiente not in estados:
            raise ValueError("Una transición usa un estado no declarado")
        if simbolo not in cinta:
            raise ValueError("Una transición lee un símbolo fuera del alfabeto de cinta")
        if escritura != "-" and escritura not in cinta:
            raise ValueError("Una transición escribe un símbolo fuera del alfabeto de cinta")
        if movimiento not in ["I", "D"]:
            raise ValueError("El movimiento debe ser I o D")


def crear_cinta(palabra):
    cinta = {}
    for posicion, simbolo in enumerate(palabra):
        cinta[posicion] = simbolo
    return cinta


def ejecutar_transicion(cinta, cabezal, instruccion):
    siguiente, escritura, movimiento = instruccion

    # En escritura, "-" conserva el símbolo actual de la celda sin reescribir.
    if escritura != "-":
        cinta[cabezal] = escritura

    if movimiento == "D":
        cabezal += 1
    elif movimiento == "I":
        cabezal -= 1
    else:
        raise ValueError(f"Movimiento inválido: {movimiento}")

    return siguiente, cabezal


def ejecutar_maquina(palabra, configuracion, transiciones):
    for simbolo in palabra:
        if simbolo not in configuracion["alfabeto_entrada"]:
            raise ValueError("La palabra contiene símbolos fuera del alfabeto de entrada")

    cinta = crear_cinta(palabra)
    cabezal = 0
    estado = configuracion["estado_inicial"]
    blanco = configuracion["vacio"]

    while estado != configuracion["estado_aceptacion"] and estado != configuracion["estado_rechazo"]:
        simbolo = cinta.get(cabezal, blanco)
        if (estado, simbolo) not in transiciones:
            return False, cinta
        instruccion = transiciones[(estado, simbolo)]
        estado, cabezal = ejecutar_transicion(cinta, cabezal, instruccion)

    return estado == configuracion["estado_aceptacion"], cinta


def simular(palabra, configuracion, transiciones):
    aceptada, _ = ejecutar_maquina(palabra, configuracion, transiciones)
    return aceptada


# --- Preparación, codificación y lectura de resultado para Subset Sum ---

def leer_entero(texto, mensaje_error):
    digitos = texto[1:] if texto.startswith(("-", "+")) else texto
    if not digitos or any(caracter not in "0123456789" for caracter in digitos):
        raise ValueError(mensaje_error)
    return int(texto)


def leer_instancia(palabra):
    partes = palabra.split(";")
    if len(partes) != 2:
        raise ValueError(
            "Use números separados por comas, punto y coma y objetivo: 3,4,5;9"
        )

    conjunto = []
    if partes[0].strip() != "":
        for elemento in partes[0].split(","):
            numero = leer_entero(elemento.strip(), "Use enteros escritos con dígitos")
            if numero in conjunto:
                raise ValueError("No repita elementos: S es un conjunto")
            conjunto.append(numero)

    objetivo = leer_entero(
        partes[1].strip(), "El objetivo debe ser un entero escrito con dígitos"
    )
    return conjunto, objetivo


def codificar_instancia(conjunto, objetivo):
    # Cada p representa +1 y cada n representa -1.
    # E marca el inicio de un elemento inicialmente excluido.
    palabra = "^"
    for numero in conjunto:
        palabra += "E"
        if numero >= 0:
            palabra += "p" * numero
        else:
            palabra += "n" * abs(numero)

    palabra += "#"
    # Se codifica -T para que la máquina compruebe si suma(S') - T = 0.
    if objetivo >= 0:
        palabra += "n" * objetivo
    else:
        palabra += "p" * abs(objetivo)
    return palabra + "$"


def extraer_subconjunto(palabra, cinta, conjunto):
    subconjunto = []
    indice = 0
    for posicion, simbolo in enumerate(palabra):
        if simbolo == "E":
            if cinta.get(posicion) == "M":
                subconjunto.append(conjunto[indice])
            indice += 1
    return subconjunto


def resolver_subconjuntos(conjunto, objetivo, ruta_maquina=None):
    if ruta_maquina is None:
        ruta_maquina = Path(__file__).parent / "subset_sum.json"
    configuracion = cargar_configuracion(ruta_maquina)
    validar_configuracion(configuracion)
    transiciones = preparar_transiciones(configuracion["transiciones"])

    palabra = codificar_instancia(conjunto, objetivo)
    aceptada, cinta = ejecutar_maquina(palabra, configuracion, transiciones)
    subconjunto = extraer_subconjunto(palabra, cinta, conjunto) if aceptada else []
    return aceptada, subconjunto


# --- Entrada, salida y menú principal ---

def leer_archivo(ruta):
    with open(ruta, "r", encoding="utf-8-sig") as archivo:
        lineas = archivo.read().splitlines()
    if len(lineas) > 1:
        raise ValueError("El archivo debe tener una sola palabra en una sola línea")
    if len(lineas) == 0:
        return ""
    return lineas[0]


def main():
    try:
        print("1. Suma de subconjuntos")
        print("2. Otra máquina de Turing desde JSON")
        modo = input("Seleccione una opción: ").strip()
        if modo not in ["1", "2"]:
            raise ValueError("Opción no válida")

        configuracion = None
        if modo == "2":
            ruta = input("Ruta del archivo JSON (Enter para transiciones.json): ").strip()
            if ruta == "":
                ruta = Path(__file__).parent / "transiciones.json"
            configuracion = cargar_configuracion(ruta)
            validar_configuracion(configuracion)

        print("1. Ingresar por teclado")
        print("2. Leer desde un archivo")
        entrada = input("Seleccione una opción: ").strip()
        ruta_entrada = None
        ruta_salida = None

        if entrada == "1":
            if modo == "1":
                print("Formato: 3,34,4,12,5,2;9")
                print("Antes del punto y coma va S; después va T.")
            palabra = input("Ingrese la palabra: ")
        elif entrada == "2":
            ruta_entrada = Path(input("Ruta del archivo de entrada: ").strip())
            ruta_salida = ruta_entrada.parent / "resultado.txt"
            if ruta_entrada.resolve() == ruta_salida.resolve():
                raise ValueError("El archivo de entrada no puede llamarse resultado.txt")
            palabra = leer_archivo(ruta_entrada)
        else:
            raise ValueError("Opción no válida")

        if modo == "1":
            conjunto, objetivo = leer_instancia(palabra)
            aceptada, subconjunto = resolver_subconjuntos(conjunto, objetivo)
            if aceptada:
                resultado = "Verdadero - Palabra aceptada"
                resultado += "\nSubconjunto: " + str(subconjunto)
            else:
                resultado = "Falso - Palabra rechazada"
        else:
            transiciones = preparar_transiciones(configuracion["transiciones"])
            try:
                aceptada = simular(palabra, configuracion, transiciones)
            except ValueError:
                aceptada = False
            resultado = "Palabra aceptada" if aceptada else "Palabra rechazada"

        print(resultado)
        if ruta_entrada is not None:
            with open(ruta_salida, "w", encoding="utf-8") as archivo:
                archivo.write(resultado + "\n")
            print("Respuesta guardada en:", ruta_salida)
        return 0

    except (OSError, ValueError, EOFError) as error:
        print("Error:", error)
        return 1
    except (KeyboardInterrupt, MemoryError):
        print("\nEjecución interrumpida o memoria insuficiente. No se determinó la respuesta.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
