"""Escribe la expansión «New Calder, 1929» y la comprueba con el mismo revisor del editor.

    .venv\\Scripts\\python.exe componentes_extra\\mod_new_calder\\crear.py

New Calder viene de serie desde la 1.8.3 (data\\mods\\new_calder.json, que es lo que escribe este programa) y además se
publica como componente aparte (componentes_extra\\mod_new_calder), con sus voces y sus traducciones.

New Calder es una ciudad portuaria inventada de la costa este de Estados Unidos, en otoño de 1929, en plena Ley Seca:
ocho barrios (Piccola Irpinia, Saltmarsh, los Muelles del Este, el Centro, el Barrio de los Bravos, Ashford Hill, los
Patios del Ferrocarril y Gull Point), tres bandos con territorio (la Familia Varrone, la Familia Scarano y Los de
Kinnane) y una historia larga con tres ramas, traiciones y seis finales en los que tu bisabuelo o bisabuela acaba
mandando en la ciudad, cada uno a su manera. Se entra desde el presente: la notaria de Puerto Bravo te entrega un baúl
de herencia, y al abrir su diario se viven sus memorias (una salida «a pie», con el mapa marcado con su año, 1929).
El epílogo, de vuelta en el presente, cambia según el final.

El diseño completo está en DISENO.md. Las piezas: comun.py (ayudas), ciudad.py (el mapa y lo demás) e historia_*.py
(las misiones). No entra en la huella del mundo (info.sin_conexion), y en un servidor solo se juega si tiene encendidos los
viajes a otras épocas (info.capacidades: epocas; juego/contenido.py), como escena privada.
Sale con código 1 si el revisor encuentra errores; los avisos se escriben, pero no cuentan como fallo.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ciudad as C                       # noqa: E402
import vidas_familiares as VF             # noqa: E402
from comun import ARCHIVO, MAPA, RAIZ    # noqa: E402

CAPITULOS = {"70": "New Calder: la herencia", "71": "New Calder: el vapor de Puerto Bravo", "72": "New Calder: los Varrone",
             "73": "New Calder: los Scarano", "74": "New Calder: los de Kinnane", "75": "New Calder: el martes negro",
             "76": "New Calder: el jefe de la ciudad", "77": "New Calder: encargos y vida", "78": "New Calder: lo que quedó en el baúl"}


def misiones():
    """Todas las misiones, en el orden de la historia. Cada pieza puede faltar mientras se escribe."""
    m = []
    for nombre in ("historia_llegada", "historia_ramas", "historia_final", "historia_encargos"):
        try:
            mod = __import__(nombre)
        except ModuleNotFoundError as e:
            if e.name != nombre:
                raise
            continue
        m += mod.misiones()
    return m


def new_calder():
    return VF.ampliar({
        "info": {"nombre": "New Calder, 1929", "autor": "Puerto Bravo", "version": "1.0", "sin_conexion": True, "capacidades": ["epocas"],
                 "descripcion": "Una herencia de Estados Unidos: el baúl de tu bisabuelo o bisabuela, que se fue de Puerto Bravo en 1929. Al abrir su diario vives "
                                "sus memorias en New Calder, una ciudad portuaria en plena Ley Seca: ocho barrios, tres familias que se disputan el contrabando "
                                "(los Varrone, los Scarano y los irlandeses de Kinnane), clubs de jazz clandestinos, coches y armas de época, y una historia larga "
                                "con voces, tres bandos, traiciones y seis finales en los que acabas mandando en la ciudad. Lo que pase allí cambia tu herencia "
                                "en el presente. Se juega sin conexión y en un servidor que tenga encendidos los viajes a otras épocas, como escena "
                                "privada."},
        "capitulos": CAPITULOS,
        "mapas": [C.mapa()],
        "lugares": C.lugares_fuera(),
        "misiones": misiones(),
        "armas": C.armas(),
        "vehiculos": C.vehiculos(),
        "bandas": C.bandas(),
        "objetos_valor": C.objetos_valor(),
        "tipos_enemigo": C.tipos_enemigo(),
        "iglesias": C.iglesias(),
        "talleres_mapa": C.talleres_mapa(),
        "carreras": C.carreras(),
        "comidas": C.comidas(),
        "peces": C.peces(),
    })


def escribir(crudo, ruta=ARCHIVO):
    """Completa el transporte, comprueba el mod con el revisor del editor y lo guarda legible. Devuelve (errores, avisos)."""
    import escribir_transporte
    escribir_transporte.completar_mod(crudo)
    from editor import modelo
    mod = modelo.Mod.desde_crudo(crudo)
    if os.path.exists(ruta):
        os.remove(ruta)                          # para que el revisor no lo vea como «otro mod» con los mismos identificadores
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    mod.guardar(ruta, protegido=False)          # en el código fuente queda legible; compilar.bat lo protege
    return errores, avisos


if __name__ == "__main__":
    errores, avisos = escribir(new_calder())
    print(f"{os.path.relpath(ARCHIVO, RAIZ)} ({MAPA}): {len(errores)} errores, {len(avisos)} avisos")
    for e in errores:
        print("   ERROR", e)
    for a in avisos:
        print("   aviso", a)
    sys.exit(1 if errores else 0)
