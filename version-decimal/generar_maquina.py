"""Genera una tabla FINITA para Subset Sum decimal, sin recibir instancias.

Cada llamada a regla agrega una transicion literal de una cinta y movimiento
I/D. Los ciclos expanden alfabetos y los 200 casos de suma de dos cifras con
acarreo: no enumeran subconjuntos de una entrada. La MT hace ese trabajo.
Las familias Xd, nd, sd, td, ud y m(s) son simbolos atomicos de una celda.
"""

import json
from pathlib import Path


def generar_configuracion():
    digitos = list('0123456789')
    entrada = digitos + [',', ';']
    marcas_conteo = {s: 'm' + s for s in entrada}
    cinta = entrada + ['_', '#', 'A', 'B']
    for prefijo in ['X', 'n', 's', 't', 'u']:
        cinta += [prefijo + d for d in digitos]
    cinta += list(marcas_conteo.values())
    escritos = [s for s in cinta if s != '_']
    transiciones = {}
    estados = ['qInicio', 'qAceptacion', 'qRechazo']

    def regla(q, s, siguiente, escritura, movimiento):
        clave = repr((q, s))
        if clave in transiciones:
            raise ValueError('Regla duplicada: ' + clave)
        transiciones[clave] = [siguiente, escritura, movimiento]
        for estado in [q, siguiente]:
            if estado not in estados:
                estados.append(estado)

    def recorrer(q, simbolos, direccion):
        for s in simbolos:
            regla(q, s, q, s, direccion)

    def volver(q, destino):
        recorrer(q, escritos, 'I')
        regla(q, '_', destino, '_', 'D')

    def extremo(q, destino):
        recorrer(q, escritos, 'D')
        regla(q, '_', destino, '_', 'I')

    # 1. Validacion completa antes de escribir zonas de trabajo.
    for d in digitos:
        regla('qInicio', d, 'qNumero', d, 'D')
        regla('qExigirNumero', d, 'qNumero', d, 'D')
        regla('qExigirObjetivo', d, 'qObjetivo', d, 'D')
    regla('qInicio', ';', 'qExigirObjetivo', ';', 'D')
    recorrer('qNumero', digitos, 'D')
    regla('qNumero', ',', 'qExigirNumero', ',', 'D')
    regla('qNumero', ';', 'qExigirObjetivo', ';', 'D')
    recorrer('qObjetivo', digitos, 'D')
    regla('qObjetivo', '_', 'qVolverCrearBits', '#', 'I')

    # 2. Un bit por numero: marcar su primera cifra y agregar 0 al final.
    volver('qVolverCrearBits', 'qCrearBit')
    for d in digitos:
        regla('qCrearBit', d, 'qAnexarBit', 'X' + d, 'D')
        regla('qCrearBit', 'X' + d, 'qSaltarNumeroInicial', 'X' + d, 'D')
    recorrer('qSaltarNumeroInicial', digitos, 'D')
    regla('qSaltarNumeroInicial', ',', 'qCrearBit', ',', 'D')
    for q in ['qCrearBit', 'qSaltarNumeroInicial']:
        regla(q, ';', 'qCerrarBits', ';', 'D')
    recorrer('qAnexarBit', escritos, 'D')
    regla('qAnexarBit', '_', 'qVolverCrearBits', '0', 'I')
    recorrer('qCerrarBits', escritos, 'D')
    regla('qCerrarBits', '_', 'qRestaurarInicial', '#', 'I')
    for s in escritos:
        regla('qRestaurarInicial', s, 'qRestaurarInicial', s[1:] if s.startswith('X') else s, 'I')
    regla('qRestaurarInicial', '_', 'qContarEntrada', '_', 'D')

    # 3. N+1 ceros; se cuenta cada simbolo ORIGINAL marcandolo en la cinta.
    for s in entrada:
        regla('qContarEntrada', s, 'qAnexarCero', marcas_conteo[s], 'D')
    recorrer('qContarEntrada', marcas_conteo.values(), 'D')
    regla('qContarEntrada', '#', 'qAnexarExtra', '#', 'D')
    recorrer('qAnexarCero', escritos, 'D')
    regla('qAnexarCero', '_', 'qVolverConteo', '0', 'I')
    volver('qVolverConteo', 'qContarEntrada')
    recorrer('qAnexarExtra', escritos, 'D')
    regla('qAnexarExtra', '_', 'qRestaurarConteo', '0', 'I')
    inversas = {marca: s for s, marca in marcas_conteo.items()}
    for s in escritos:
        regla('qRestaurarConteo', s, 'qRestaurarConteo', inversas.get(s, s), 'I')
    regla('qRestaurarConteo', '_', 'qEvaluarInicial', '_', 'D')

    # 4. La seleccion vacia suma cero. Para T>0 comenzar por 00...01.
    recorrer('qEvaluarInicial', digitos + [','], 'D')
    regla('qEvaluarInicial', ';', 'qObjetivoCero', ';', 'D')
    regla('qObjetivoCero', '0', 'qObjetivoCero', '0', 'D')
    regla('qObjetivoCero', '#', 'qAceptacion', '#', 'D')
    for d in digitos[1:]:
        regla('qObjetivoCero', d, 'qBuscarPrimerSeparador', d, 'D')
    recorrer('qBuscarPrimerSeparador', digitos, 'D')
    regla('qBuscarPrimerSeparador', '#', 'qBuscarFinSeleccion', '#', 'D')
    recorrer('qBuscarFinSeleccion', ['0', '1'], 'D')
    regla('qBuscarFinSeleccion', '#', 'qIncrementar', '#', 'I')
    regla('qIncrementar', '1', 'qIncrementar', '0', 'I')
    regla('qIncrementar', '0', 'qPrepararSuma', '1', 'D')
    regla('qIncrementar', '#', 'qRechazo', '#', 'D')
    recorrer('qPrepararSuma', ['0', '1'], 'D')
    regla('qPrepararSuma', '#', 'qPonerCeros', '#', 'D')
    for d in digitos:
        regla('qPonerCeros', d, 'qPonerCeros', '0', 'D')
    regla('qPonerCeros', '_', 'qRegresarSuma', '_', 'I')
    recorrer('qRegresarSuma', digitos, 'I')
    regla('qRegresarSuma', '#', 'qBuscarInicioBits', '#', 'I')
    recorrer('qBuscarInicioBits', ['0', '1', 'A', 'B'], 'I')
    regla('qBuscarInicioBits', '#', 'qBuscarBit', '#', 'D')
    recorrer('qBuscarBit', ['A', 'B'], 'D')
    regla('qBuscarBit', '0', 'qVolverExcluir', 'A', 'I')
    regla('qBuscarBit', '1', 'qVolverIncluir', 'B', 'I')
    regla('qBuscarBit', '#', 'qCompararInicioBits', '#', 'I')

    # 5. Correspondencia en orden entre bits y numeros pendientes.
    for rama in ['Excluir', 'Incluir']:
        volver('qVolver' + rama, 'qNumero' + rama)
        for d in digitos:
            regla('qNumero' + rama, 'X' + d, 'qSaltar' + rama, 'X' + d, 'D')
            if rama == 'Excluir':
                regla('qNumero' + rama, d, 'qIrBits', 'X' + d, 'D')
            else:
                regla('qNumero' + rama, d, 'qFinNumero', d, 'D')
        recorrer('qSaltar' + rama, digitos, 'D')
        regla('qSaltar' + rama, ',', 'qNumero' + rama, ',', 'D')
    recorrer('qIrBits', [s for s in escritos if s != '#'], 'D')
    regla('qIrBits', '#', 'qBuscarBit', '#', 'D')
    recorrer('qFinNumero', digitos, 'D')
    for s in [',', ';']:
        regla('qFinNumero', s, 'qCifra0', s, 'I')

    # 6. Suma decimal por columnas: el estado guarda cifra y acarreo.
    for acarreo in range(2):
        c = str(acarreo)
        volver('qRegresarColumna' + c, 'qBuscarMarcaNumero' + c)
        recorrer('qBuscarMarcaNumero' + c, digitos + [','] + ['X' + d for d in digitos], 'D')
        for d in digitos:
            regla('qBuscarMarcaNumero' + c, 'n' + d, 'qCifra' + c, 'n' + d, 'I')
            viaje = 'qLlevar' + d + 'c' + c
            columna = 'qSumar' + d + 'c' + c
            regla('qCifra' + c, d, viaje, 'n' + d, 'D')
            extremo(viaje, columna)
            recorrer(columna, ['s' + e for e in digitos], 'I')
            for e in digitos:
                total = int(d) + int(e) + acarreo
                regla(columna, e, 'qRegresarColumna' + str(total // 10), 's' + str(total % 10), 'I')
        for s in [',', '_']:
            # Mover D desde el limite izquierdo evita partir fuera de la cinta.
            regla('qCifra' + c, s, 'qFinSuma' if acarreo == 0 else 'qIrPropagar', s, 'D')
    volver('qFinSuma', 'qMarcarProcesado')
    extremo('qIrPropagar', 'qPropagar')
    recorrer('qPropagar', ['s' + d for d in digitos], 'I')
    regla('qPropagar', '9', 'qPropagar', 's0', 'I')
    for d in digitos[:9]:
        regla('qPropagar', d, 'qFinSuma', 's' + str(int(d) + 1), 'I')
    recorrer('qMarcarProcesado', digitos + [','] + ['X' + d for d in digitos], 'D')
    for d in digitos:
        regla('qMarcarProcesado', 'n' + d, 'qRestaurarSuma', 'X' + d, 'D')
    for s in escritos:
        escritura = s[1:] if s.startswith(('n', 's')) else s
        regla('qRestaurarSuma', s, 'qRestaurarSuma', escritura, 'D')
    regla('qRestaurarSuma', '_', 'qRegresarSuma', '_', 'I')

    # 7. Comparar desde las unidades, marcando ambos lados.
    recorrer('qCompararInicioBits', ['A', 'B'], 'I')
    regla('qCompararInicioBits', '#', 'qCifraObjetivo', '#', 'I')
    recorrer('qCifraObjetivo', ['t' + d for d in digitos], 'I')
    for d in digitos:
        regla('qCifraObjetivo', d, 'qLlevarObjetivo' + d, 't' + d, 'D')
        extremo('qLlevarObjetivo' + d, 'qComparar' + d)
        recorrer('qComparar' + d, ['u' + e for e in digitos], 'I')
        for e in digitos:
            regla('qComparar' + d, e, 'qVolverObjetivo' if d == e else 'qIrInicioRestauracion', 'u' + e, 'I')
    # Desde cualquier cifra de suma: encontrar segundo #, atravesar bits, primer #.
    recorrer('qVolverObjetivo', digitos, 'I')
    regla('qVolverObjetivo', '#', 'qCompararInicioBits', '#', 'I')
    regla('qCifraObjetivo', ';', 'qIrRevisarSuperiores', ';', 'D')
    extremo('qIrRevisarSuperiores', 'qRevisarSuperiores')
    recorrer('qRevisarSuperiores', ['u' + d for d in digitos] + ['0'], 'I')
    regla('qRevisarSuperiores', '#', 'qAceptacion', '#', 'D')
    for d in digitos[1:]:
        regla('qRevisarSuperiores', d, 'qIrInicioRestauracion', d, 'I')

    # 8. Fallo de candidato: restaurar marcas, incrementar y reiniciar suma.
    volver('qIrInicioRestauracion', 'qRestaurarTodo')
    for s in escritos:
        escritura = s
        if s.startswith(('X', 't', 'u')):
            escritura = s[1:]
        elif s in ['A', 'B']:
            escritura = '0' if s == 'A' else '1'
        regla('qRestaurarTodo', s, 'qRestaurarTodo', escritura, 'D')
    regla('qRestaurarTodo', '_', 'qVolverALosBits', '_', 'I')
    recorrer('qVolverALosBits', digitos, 'I')
    regla('qVolverALosBits', '#', 'qIncrementar', '#', 'I')

    return {
        'alfabeto_cinta': cinta,
        'alfabeto_entrada': entrada,
        'vacio': '_',
        'estados': estados,
        'estado_inicial': 'qInicio',
        'estado_aceptacion': 'qAceptacion',
        'estado_rechazo': 'qRechazo',
        'transiciones': transiciones,
    }


def main():
    configuracion = generar_configuracion()
    ruta = Path(__file__).with_name('transiciones.json')
    with open(ruta, 'w', encoding='utf-8') as archivo:
        json.dump(configuracion, archivo, ensure_ascii=False, indent=2)
        archivo.write('\n')
    print(str(len(configuracion['estados'])) + ' estados; ' +
          str(len(configuracion['transiciones'])) + ' transiciones')


if __name__ == '__main__':
    main()
