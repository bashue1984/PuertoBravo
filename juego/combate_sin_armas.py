"""Puños y patadas como estilos del mismo ataque sin armas."""
import math

from . import traje_orbital
from .i18n import tr
from .menus import Menu, Opcion
from .trucos_armas import local


def garantizar(j):
    """La ranura de los puños conserva también la elección de estilo de esa persona."""
    if not isinstance(getattr(j, "armas", None), dict):
        j.armas = {}
    ranura = j.armas.get("punos")
    if not isinstance(ranura, dict):
        ranura = j.armas["punos"] = {"cargador": 0, "reserva": 0}
    ranura.setdefault("cargador", 0)
    ranura.setdefault("reserva", 0)
    if "estilo_sin_arma" in ranura and ranura["estilo_sin_arma"] not in ("punos", "patadas"):
        ranura["estilo_sin_arma"] = "punos"
    return ranura


def estilo(j):
    return garantizar(j).get("estilo_sin_arma", "punos")


def _solo_punos(p):
    mision = getattr(p, "mision", None)
    return bool(mision and mision["def"].get("solo_punos") and not p.truco_gimnasio())


def _perfil(p, ident):
    return next((fila for fila in p.datos.get("combate_sin_armas", [])
                 if isinstance(fila, dict) and fila.get("id") == ident), {})


def _factor(perfil, clave):
    valor = perfil.get(clave, 1.0)
    if isinstance(valor, bool):
        return 1.0
    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError):
        return 1.0
    return valor if math.isfinite(valor) and 0.1 <= valor <= 10.0 else 1.0


def arma(p, base):
    """Superpone el perfil físico conservando punos como identidad nativa desarmada."""
    if base.get("id") != "punos":
        return base
    if estilo(p.j) != "patadas":
        return traje_orbital.punos(p, base)
    if not local(p) or _solo_punos(p):
        return base
    perfil = _perfil(p, "patadas")
    resultado = dict(base)
    resultado["nombre"] = perfil.get("nombre") or tr("Patadas")
    resultado["desc"] = perfil.get("desc") or tr("Golpeas con los pies y sigues sin llevar un arma.")
    for campo in ("dano", "alcance", "cadencia", "precision"):
        resultado[campo] = base[campo] * _factor(perfil, campo + "_factor")
    resultado["precision"] = min(1.0, resultado["precision"])
    resultado["sonido"] = perfil.get("sonido") or base["sonido"]
    return resultado


def permitido(p, ident, *, avisar=False):
    if ident not in ("punos", "patadas"):
        return False
    motivo = ""
    if ident == "patadas":
        if not local(p):
            motivo = tr("Las patadas se eligen en partidas locales. En red se mantienen los puños normales.")
        elif _solo_punos(p):
            motivo = tr("Este combate deportivo solo permite puñetazos.")
    if motivo:
        if avisar:
            p.app.son("error")
            p.decir(motivo, True)
        return False
    return True


def _vigente(p, jugador=None, menu=None):
    app = p.app
    return (getattr(app, "partida", p) is p
            and (jugador is None or p.j is jugador)
            and (menu is None or bool(app.pila and app.pila[-1] is menu)))


def seleccionar(p, ident):
    """Cambia el estilo y usa la selección nativa; nunca ataca por su cuenta."""
    if not _vigente(p) or not permitido(p, ident, avisar=True):
        return False
    garantizar(p.j)["estilo_sin_arma"] = ident
    p.elegir_arma("punos")
    return True


def menu(p, al_elegir=None):
    """Elige manos o pies desde la categoría de armas, sin añadir objetos al inventario."""
    app = p.app
    if not _vigente(p):
        return None
    jugador = p.j
    garantizar(jugador)

    def elegir(ident):
        if not _vigente(p, jugador, m) or not permitido(p, ident, avisar=True):
            return
        app.cerrar(m)
        if al_elegir is not None:
            al_elegir()
        if _vigente(p, jugador):
            seleccionar(p, ident)

    ops = [
        Opcion(tr("Puños: dar puñetazos"), lambda: elegir("punos"),
               ayuda=tr("Usas los puños con el ataque habitual. Siempre están disponibles y no consumen munición.")),
        Opcion(tr("Pies: dar patadas"), lambda: elegir("patadas"),
               ayuda=tr("Usas los pies con el ataque habitual. Las patadas son más fuertes y lentas, con algo más de alcance. "
                        "Conservan la puntería, la defensa propia y los trucos de combate; no compras ningún arma.")),
    ]
    m = Menu(app, tr("Combate sin armas"), ops,
             intro=tr("Elige puños o pies. Después, el control de ataque de siempre realiza ese golpe. "
                      "La elección se guarda con este protagonista."))
    m.i = 1 if estilo(p.j) == "patadas" and permitido(p, "patadas") else 0
    app.abrir(m)
    return m
