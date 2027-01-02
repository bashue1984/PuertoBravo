"""Aplica a la patrulla las mismas reglas del personaje que en la calle."""
from . import pacifismo, proteccion_jugador, trucos_tiempo
from .i18n import tr


class _Corsario:
    """Vista de un enemigo del tablero para los cálculos de Espíritu y crecimiento."""
    tipo = "enemigo"
    hostil = True
    muerto = False

    def __init__(self, salud):
        self.salud = salud


def golpear(s, clave, fuerza=None):
    """Sin fuerza indicada, el efecto derrota al enemigo sin importar su salud."""
    enemigo = s.patrulla[clave]
    vida = enemigo["salud"]
    dano = s.p.truco_golpe(_Corsario(vida), vida if fuerza is None else fuerza)
    # El guardado orbital exige puntos enteros incluso con una bonificación fraccionaria.
    enemigo["salud"] = max(0, vida - round(dano))
    if enemigo["salud"]:
        return s.contacto(clave)
    return (tr("Corsario abatido.") + " " + s.abatir(clave)).strip()


def baja(p):
    p.truco_baja(_Corsario(0))


def contacto(s):
    """Solo al alcance del cuerpo. El radar y el alcance de las armas no cuentan."""
    p = s.p
    if (not s.patrulla or not p.truco("eliminar_al_contacto") or p.rendido or pacifismo.activo(p)
            or p.mision and p.mision.get("def", {}).get("solo_punos")):
        return ""
    return " ".join(golpear(s, k) for k in tuple(s.patrulla) if len(s.ruta(k)) <= 1)


def avanza(s):
    """Una acción del jugador da como máximo una respuesta de la patrulla."""
    ritmo = trucos_tiempo.paso_actividad(s.p, 1.)
    if ritmo >= 1.:
        s.fraccion_patrulla = 0.
        return True
    resto = round(getattr(s, "fraccion_patrulla", 0.) + ritmo, 9)
    s.fraccion_patrulla = resto % 1.
    return resto >= 1.


def impacto(p, d, dano):
    if proteccion_jugador.sin_dano(p):
        return ""
    anterior = d["salud"]
    d["salud"] = max(0, int(proteccion_jugador.limitar_salud(p, anterior - dano)))
    return tr("Impacto, {d}.").format(d=anterior - d["salud"])
