"""Evaluacion 4: simulador de maquina de Turing y suma de subconjuntos.

Integrantes:
- Eric Cerna Lizama - 22.127.660-4
- Pablo Cofre Gonzalez - 21.918.223-6
- Ignacio Vasquez Rodriguez - 21.954.896-6

Resumen: prueba los subconjuntos con una maquina de Turing de tabla fija.
Cada numero se representa con marcas positivas o negativas en una cinta.
La maquina selecciona elementos y cancela marcas opuestas para comprobar
si la suma coincide con el objetivo. Acepta al encontrar un subconjunto
valido y rechaza cuando termina de probarlos todos. Permite entrada por
teclado o archivo y conserva la carga de otras maquinas desde JSON.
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
        raise ValueError("Los estados de aceptacion y rechazo deben ser distintos")

    if not isinstance(configuracion["transiciones"], dict):
        raise ValueError("Las transiciones deben ser un objeto JSON")
    transiciones = preparar_transiciones(configuracion["transiciones"])
    for (estado, simbolo), instruccion in transiciones.items():
        siguiente, escritura, movimiento = instruccion
        if not all(isinstance(x, str) for x in instruccion):
            raise ValueError("Los tres elementos de una transicion deben ser texto")
        if estado not in estados or siguiente not in estados:
            raise ValueError("Una transicion usa un estado no declarado")
        if simbolo not in cinta:
            raise ValueError("Una transicion lee un simbolo fuera del alfabeto de cinta")
        if escritura != "-" and escritura not in cinta:
            raise ValueError("Una transicion escribe un simbolo fuera del alfabeto de cinta")
        if movimiento not in ["I", "D", "-"]:
            raise ValueError("El movimiento debe ser I, D o -")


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


def ejecutar_maquina(palabra, configuracion, transiciones):
    for simbolo in palabra:
        if simbolo not in configuracion["alfabeto_entrada"]:
            raise ValueError("La palabra contiene simbolos fuera del alfabeto de entrada")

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
    aceptada, cinta = ejecutar_maquina(palabra, configuracion, transiciones)
    return aceptada


def agregar_reglas(transiciones, estado, simbolos, siguiente, escritura, movimiento):
    # Un guion en escritura indica que se conserva el simbolo leido.
    for simbolo in simbolos:
        if escritura == "-":
            nuevo = simbolo
        else:
            nuevo = escritura
        transiciones[str((estado, simbolo))] = [siguiente, nuevo, movimiento]


def maquina_subconjuntos():
    """Tabla fija: selecciona elementos y cancela marcas de signos opuestos."""
    transiciones = {}

    # Se convierten en mayusculas solo las marcas de elementos seleccionados.
    agregar_reglas(transiciones, "inicio", "^", "excluir", "-", "D")
    agregar_reglas(transiciones, "excluir", "pnE", "excluir", "-", "D")
    agregar_reglas(transiciones, "excluir", "M", "incluir", "-", "D")
    agregar_reglas(transiciones, "incluir", "p", "incluir", "P", "D")
    agregar_reglas(transiciones, "incluir", "n", "incluir", "N", "D")
    agregar_reglas(transiciones, "incluir", "M", "incluir", "-", "D")
    agregar_reglas(transiciones, "incluir", "E", "excluir", "-", "D")
    agregar_reglas(transiciones, "excluir", "#", "objetivo", "-", "D")
    agregar_reglas(transiciones, "incluir", "#", "objetivo", "-", "D")

    # El objetivo se codifico con signo contrario: se prueba suma(S') - T = 0.
    agregar_reglas(transiciones, "objetivo", "p", "objetivo", "P", "D")
    agregar_reglas(transiciones, "objetivo", "n", "objetivo", "N", "D")
    agregar_reglas(transiciones, "objetivo", "$", "volver", "-", "I")
    agregar_reglas(transiciones, "volver", "EMpnPN#xy", "volver", "-", "I")
    agregar_reglas(transiciones, "volver", "^", "buscar", "-", "D")

    # Se empareja cada P con una N. x e y indican marcas ya canceladas.
    agregar_reglas(transiciones, "buscar", "EMpn#xy", "buscar", "-", "D")
    agregar_reglas(transiciones, "buscar", "P", "buscar_negativa", "x", "D")
    agregar_reglas(transiciones, "buscar", "N", "buscar_positiva", "y", "D")
    agregar_reglas(transiciones, "buscar", "$", "aceptar", "-", "D")
    agregar_reglas(transiciones, "buscar_negativa", "EMpnP#xy", "buscar_negativa", "-", "D")
    agregar_reglas(transiciones, "buscar_negativa", "N", "volver", "y", "I")
    agregar_reglas(transiciones, "buscar_positiva", "EMpnN#xy", "buscar_positiva", "-", "D")
    agregar_reglas(transiciones, "buscar_positiva", "P", "volver", "x", "I")

    # Si sobra una marca, este subconjunto no sirve. Se restaura la cinta.
    agregar_reglas(transiciones, "buscar_negativa", "$", "limpiar", "-", "I")
    agregar_reglas(transiciones, "buscar_positiva", "$", "limpiar", "-", "I")
    agregar_reglas(transiciones, "limpiar", "Px", "limpiar", "p", "I")
    agregar_reglas(transiciones, "limpiar", "Ny", "limpiar", "n", "I")
    agregar_reglas(transiciones, "limpiar", "EMpn#", "limpiar", "-", "I")
    agregar_reglas(transiciones, "limpiar", "^", "ir_final", "-", "D")
    agregar_reglas(transiciones, "ir_final", "EMpn#", "ir_final", "-", "D")
    agregar_reglas(transiciones, "ir_final", "$", "incrementar", "-", "I")

    # E equivale a no elegir (0) y M a elegir (1). Se avanza al siguiente caso.
    agregar_reglas(transiciones, "incrementar", "pn#", "incrementar", "-", "I")
    agregar_reglas(transiciones, "incrementar", "M", "incrementar", "E", "I")
    agregar_reglas(transiciones, "incrementar", "E", "reiniciar", "M", "I")
    agregar_reglas(transiciones, "incrementar", "^", "rechazar", "-", "D")
    agregar_reglas(transiciones, "reiniciar", "EMpn#", "reiniciar", "-", "I")
    agregar_reglas(transiciones, "reiniciar", "^", "excluir", "-", "D")

    return {
        "alfabeto_cinta": list("^EMpnPN#xy$_"),
        "alfabeto_entrada": list("^Epn#$"),
        "vacio": "_",
        "estados": [
            "inicio", "excluir", "incluir", "objetivo", "volver", "buscar",
            "buscar_negativa", "buscar_positiva", "limpiar", "ir_final",
            "incrementar", "reiniciar", "aceptar", "rechazar"
        ],
        "estado_inicial": "inicio",
        "estado_aceptacion": "aceptar",
        "estado_rechazo": "rechazar",
        "transiciones": transiciones
    }


def leer_instancia(palabra):
    # Ejemplo: 3,34,4,12,5,2;9
    partes = palabra.split(";")
    if len(partes) != 2:
        raise ValueError("Use numeros separados por comas, punto y coma y objetivo: 3,4,5;9")

    conjunto = []
    if partes[0].strip() != "":
        for elemento in partes[0].split(","):
            texto = elemento.strip()
            digitos = texto[1:] if texto.startswith(("-", "+")) else texto
            if not digitos or any(caracter not in "0123456789" for caracter in digitos):
                raise ValueError("Use enteros escritos con digitos")
            numero = int(texto)
            if numero in conjunto:
                raise ValueError("No repita elementos: S es un conjunto")
            conjunto.append(numero)
    texto_objetivo = partes[1].strip()
    digitos_objetivo = texto_objetivo[1:] if texto_objetivo.startswith(("-", "+")) else texto_objetivo
    if not digitos_objetivo or any(caracter not in "0123456789" for caracter in digitos_objetivo):
        raise ValueError("El objetivo debe ser un entero escrito con digitos")
    objetivo = int(texto_objetivo)
    return conjunto, objetivo


def codificar_instancia(conjunto, objetivo):
    # Cada p representa +1 y cada n representa -1.
    # E marca el comienzo de un elemento inicialmente no seleccionado.
    palabra = "^"
    for numero in conjunto:
        palabra += "E"
        if numero >= 0:
            palabra += "p" * numero
        else:
            palabra += "n" * abs(numero)

    palabra += "#"
    # Restamos T: si T es positivo, agregamos marcas negativas y viceversa.
    if objetivo >= 0:
        palabra += "n" * objetivo
    else:
        palabra += "p" * abs(objetivo)
    return palabra + "$"


def resolver_subconjuntos(conjunto, objetivo):
    configuracion = maquina_subconjuntos()
    validar_configuracion(configuracion)
    transiciones = preparar_transiciones(configuracion["transiciones"])
    palabra = codificar_instancia(conjunto, objetivo)
    aceptada, cinta = ejecutar_maquina(palabra, configuracion, transiciones)

    subconjunto = []
    indice = 0
    if aceptada:
        for posicion in range(len(palabra)):
            if palabra[posicion] == "E":
                if cinta.get(posicion) == "M":
                    subconjunto.append(conjunto[indice])
                indice += 1
    return aceptada, subconjunto


def leer_archivo(ruta):
    with open(ruta, "r", encoding="utf-8-sig") as archivo:
        lineas = archivo.read().splitlines()
    if len(lineas) > 1:
        raise ValueError("El archivo debe tener una sola palabra en una sola linea")
    if len(lineas) == 0:
        return ""
    return lineas[0]


def main():
    try:
        print("1. Suma de subconjuntos")
        print("2. Otra maquina de Turing desde JSON")
        modo = input("Seleccione una opcion: ").strip()
        if modo not in ["1", "2"]:
            raise ValueError("Opcion no valida")

        configuracion = None
        if modo == "2":
            ruta = input("Ruta del archivo JSON (Enter para transiciones.json): ").strip()
            if ruta == "":
                ruta = Path(__file__).parent / "transiciones.json"
            configuracion = cargar_configuracion(ruta)
            validar_configuracion(configuracion)

        print("1. Ingresar por teclado")
        print("2. Leer desde un archivo")
        entrada = input("Seleccione una opcion: ").strip()
        ruta_entrada = None
        if entrada == "1":
            if modo == "1":
                print("Formato: 3,34,4,12,5,2;9")
                print("Antes del punto y coma va S, despues va T.")
            palabra = input("Ingrese la palabra: ")
        elif entrada == "2":
            ruta_entrada = Path(input("Ruta del archivo de entrada: ").strip())
            ruta_salida = ruta_entrada.parent / "resultado.txt"
            if ruta_entrada.resolve() == ruta_salida.resolve():
                raise ValueError("El archivo de entrada no puede llamarse resultado.txt")
            palabra = leer_archivo(ruta_entrada)
        else:
            raise ValueError("Opcion no valida")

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
            if aceptada:
                resultado = "Palabra aceptada"
            else:
                resultado = "Palabra rechazada"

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
        print("\nEjecucion interrumpida o memoria insuficiente. No se determino la respuesta.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
