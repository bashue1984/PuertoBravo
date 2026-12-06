# Reglas de código de Puerto Bravo

Reglas para quien cambia el código del juego, del servidor, del panel o del editor, y para los agentes que lo hacen.
Cada regla dice qué hacer y por qué. Las que se pueden comprobar tienen su prueba en `pruebas/`.

## Errores y excepciones

El juego tiene un buen registro de lo que pasa: `juego/registro.py`. Cada sesión deja su carpeta en `data/logs`, con
`sesion.log` y `errores.log`. Un error que nadie registra no se puede arreglar, porque nadie sabe que existe.

1. **Captura las excepciones concretas que esperas.** Si lees un archivo, `OSError` (o `FileNotFoundError` si lo que
   esperas es que no esté) y `ValueError` si el contenido puede venir mal. Si conviertes un número, `ValueError` y
   `TypeError`. Nada más.

2. **Un `except Exception` solo vale en una frontera, y tiene que registrar.** Una frontera es donde un fallo no puede
   tirar lo de alrededor: el bucle principal del juego, el cuerpo de un hilo, lo que se hace con cada mensaje que llega
   del servidor, el cierre del juego, una categoría de la agenda que viene de otra parte. Ahí se captura todo, pero se
   llama a `registro.excepcion(categoria, "qué se estaba haciendo")`, que guarda la traza en `errores.log`. Lo mismo
   vale para `except BaseException` y para un `except:` a secas.

3. **No envuelvas en `try` una llamada a otra parte del juego que siempre está.** Si un método de la partida (de otro
   módulo mezclado en `Partida`) falla, es un fallo de programación: tiene que verse, no esconderse. Un `try` alrededor
   no lo arregla, lo vuelve invisible.

4. **Nunca devuelvas un valor por defecto que parezca una respuesta válida.** Si no se ha podido saber si estás en la
   cárcel, la respuesta no es «no estás en la cárcel». Si el archivo de claves no se puede leer, no es «no hay clave».
   Si la ranura de la partida no se puede leer, no está «vacía». Distingue lo que no existe de lo que no se ha podido
   leer, y dile al jugador lo segundo.

5. **Un archivo del jugador que no se puede leer no se pisa.** Partidas, opciones, claves, identidad: si existe y no
   se puede leer, se guarda aparte (`.bad`, `.danada`) antes de escribir nada encima, se registra y se avisa al jugador
   con una frase entera que diga qué ha pasado y qué puede hacer.

6. **Usa `juego/registro.py`, no `logging`.** El módulo `logging` de Python no tiene manejador en el juego: lo que se
   le manda no llega a ninguna parte.

La prueba `pruebas/test_185_excepciones.py` cuenta, por paquete, los `except Exception` que no registran nada, y falla
si el número sube. Si arreglas alguno, baja también su tope en esa prueba.

## Textos y traducción

1. **Lo que oye o ve el jugador va con `tr("...")`, en español y en frases enteras.** Nada de pegar trozos de frase
   traducidos, ni de recortar o añadir letras a una palabra traducida: cada caso, su frase.

2. **Lo que es protocolo no pasa por `tr()`.** Una cabecera HTTP, un prefijo de un formato de archivo, las palabras que
   escribe el instalador en su registro, un nombre técnico que se compara con otro: si un idioma lo traduce, lo que lo
   lee deja de entenderlo. La prueba `pruebas/test_185_traduccion_protocolo.py` lo vigila en los catálogos.
