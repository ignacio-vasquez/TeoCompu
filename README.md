# Evaluacion 4 - Subset Sum (Comparacion de 3 versiones)

Repositorio de trabajo para revisar y comparar tres implementaciones de la Evaluacion 4 (Maquina de Turing para el problema Subset Sum) y decidir cual entregar.

## Versiones incluidas

| Carpeta | Codificacion en cinta | Tamano de la MT | Dominio numerico | Modo generico JSON |
| --- | --- | --- | --- | --- |
| `version-decimal/` | Decimal (digitos `0..9` y separadores) | 115 estados / 4.886 transiciones (en `transiciones.json`) | Enteros no negativos (normaliza ceros iniciales y elimina duplicados) | Carga `transiciones.json` por defecto |
| `version-pablo/` | Unaria con signo (`p` = +1, `n` = -1) | 14 estados / 82 transiciones (en `main.py`) | Enteros con signo (rechaza repetidos en `S`) | Menu con opcion para cargar JSON externo |
| `version-unaria-simple/` | Unaria con signo (`p` = +1, `n` = -1) | 14 estados / 82 transiciones (en `main.py`) | Enteros con signo (rechaza repetidos en `S`) | Menu con opcion para cargar JSON externo |

## Diferencias principales

- **`version-decimal/`**: representa los numeros en decimal sin expandir cada valor a marcas unarias, pero requiere una tabla grande (`transiciones.json`) generada con `generar_maquina.py`. Incluye `verificar_maquina.py` y `pruebas/test_interfaz.py`.
- **`version-pablo/`**: implementa una MT unaria compacta de 14 estados y 82 transiciones (`^EppEp#nnn$`), muy directa para seguir y explicar. Usa `int()` directo para leer los numeros de entrada.
- **`version-unaria-simple/`**: mantiene exactamente la misma arquitectura unaria de 14 estados y 82 transiciones que `version-pablo/`, pero agrega validacion estricta de digitos (`0-9` y signo `+/-` opcional) al leer la entrada y actualiza `leeme.txt` y `respuestas.txt`.

## Como probar cada version

Entrar a la carpeta correspondiente y ejecutar:

```bash
python3 main.py
```

Cada carpeta incluye su propio `leeme.txt` con el formato de entrada, salida por pantalla/archivo y detalles de uso, ademas de `respuestas.txt` con las respuestas teoricas.
