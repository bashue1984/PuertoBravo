"""El guardado de emergencia aparte (1.8.3). Cuando el juego se cierra por un fallo, o se cierra para actualizarse, lo que
llevabas sin guardar se guarda en un archivo aparte, «Recuperado tras un cierre», en vez de escribir encima de la ranura
de la partida: así, quien estaba probando cosas sin querer guardar (trucos, otra vida) no pierde su partida buena. Al
volver al menú principal el juego pregunta si se recupera (pasa a su ranura, con lo que había como copia anterior), se deja
para más tarde o se descarta. Con la opción «Tras un cierre inesperado, guardar aparte» apagada, todo va como antes: a
la ranura de la partida, con su copia anterior."""
from .i18n import tr
import os
import time

from . import cifrado, ficha_mod
from .menus import Menu, Opcion

RANURA = "recuperado"


def activo(app):
    return bool(app.cfg["guardado_emergencia_aparte"])


def _mj():
    from . import menus_juego
    return menus_juego


def leer():
    return _mj().leer_ranura(RANURA)


def borrar():
    for ruta in _mj()._archivos_validos(RANURA):
        try:
            os.remove(ruta)
        except OSError:
            pass


def guardar(p, motivo="fallo"):
    """Guarda aparte la partida tal como está, con la ranura de la que es. No toca ninguna ranura."""
    mj = _mj()
    d = p.sis.suenos_noche.real_para_guardar() or p.a_dict()      # soñando, la partida de verdad (suenos_noche.py)
    d["fecha"] = time.strftime("%d/%m/%Y %H:%M")
    d["resumen"] = tr('{len} misiones, {dinero} euros, día {dia}').format(len=len(d.get("completadas") or []), dinero=d["jugador"].get("dinero", 0), dia=d.get("dia", p.dia)) + (tr(", con trucos") if p.trucos_marcada() else "")
    d["id_partida"] = mj.id_partida(p)
    from . import opciones_dep
    d["opciones_juego"] = opciones_dep.foto(p.cfg)               # sus opciones de juego, como en una ranura (1.8.3)
    d["mods"] = ficha_mod.para_guardar()                         # y sus mods (ficha_mod.py)
    r = getattr(p, "ranura", None)
    d["recuperado_de"] = r if r in mj.NUMERADAS else ""
    d["recuperado_motivo"] = motivo
    d.pop("ranura", None)
    antes = leer()
    if antes and antes.get("id_partida") != d["id_partida"]:
        mj._apartar_anterior(RANURA)                             # lo recuperado de otra partida no se pierde: queda como copia (1.8.3)
    try:
        cifrado.escribir_json(mj._archivo(RANURA), d)
    except OSError:
        return False
    return True


def texto(d=None):
    """Cómo se nombra lo recuperado en los menús."""
    d = d or leer() or {}
    de = d.get("recuperado_de")
    porque = tr("al actualizar el juego") if d.get("recuperado_motivo") == "actualizar" else tr("tras un cierre inesperado")
    return tr("Recuperado {porque}{de}: {resumen}. Guardado el {fecha}").format(
        porque=porque, de=tr(", de la partida de la ranura {r}").format(r=de) if de else "", resumen=d.get("resumen", ""), fecha=d.get("fecha", ""))


def _destino(app, d):
    mj = _mj()
    de = d.get("recuperado_de")
    if de in mj.NUMERADAS:
        return de
    return next((x for x in mj.NUMERADAS if mj.ranura_libre(x)), None)           # una ranura dañada no está libre (issue 119)


def recuperar(app, d, r):
    """Lo recuperado pasa a la ranura r (lo que había queda como copia anterior) y se sigue jugando desde ahí."""
    mj = _mj()
    d = dict(d)
    for k in ("recuperado_de", "recuperado_motivo"):
        d.pop(k, None)
    d["ranura"] = r
    mj._apartar_anterior(r)
    try:
        cifrado.escribir_json(mj._archivo(r), d)
    except OSError:
        app.son("error")
        app.decir(tr("No se pudo recuperar la partida."), True)
        return False
    borrar()
    if mj.cargar(app, r):
        app.decir(tr("Partida recuperada en la ranura {r}. Lo que había en ella queda como copia anterior, en Cargar partida.").format(r=r))
        return True
    return False


def menu(app, al_acabar=None):
    """Qué hacer con lo recuperado: recuperarlo, dejarlo para más tarde o descartarlo."""
    d = leer()
    if not d:
        return None
    r = _destino(app, d)
    cerrar = (lambda: (app.cerrar(m), al_acabar and al_acabar()))

    def si_recuperar():
        if r is None:
            app.son("error")
            app.decir(tr("No queda ninguna ranura libre: guarda o borra antes alguna partida."), True)
            return

        def si():
            app.cerrar(conf)
            app.cerrar(m)
            recuperar(app, d, r)
        conf = Menu(app, tr("Esto pone lo recuperado en la ranura {r}; lo que hay ahora en ella queda como copia anterior y se recupera en Cargar partida. ¿Seguir?").format(r=r), [
            Opcion(tr("Sí, recuperar"), si, ayuda=tr("Sigues jugando desde lo que llevabas cuando se cerró el juego.")),
            Opcion(tr("No, volver"), lambda: app.cerrar(conf), ayuda=tr("No se toca nada."))])
        app.abrir(conf)

    def descartar():
        def si():
            borrar()
            app.cerrar(conf)
            app.cerrar(m)
            app.decir(tr("Descartado. Tus partidas guardadas siguen como estaban."), True)
            if al_acabar:
                al_acabar()
        conf = Menu(app, tr("¿Descartar lo recuperado? Se borra para siempre; tus partidas guardadas no se tocan."), [
            Opcion(tr("No, conservarlo"), lambda: app.cerrar(conf), ayuda=tr("No se borra nada.")),
            Opcion(tr("Sí, descartarlo"), si, ayuda=tr("Lo recuperado se borra y no se puede deshacer."))])
        app.abrir(conf)
    m = Menu(app, tr("El juego se cerró con una partida sin guardar. {t}. Tu ranura no se ha tocado. ¿Qué hacemos?").format(t=texto(d)), [
        Opcion(tr("Recuperarlo y seguir jugando"), si_recuperar,
               ayuda=tr("Pone lo recuperado en la ranura de su partida, o en la primera libre, y sigues jugando desde ahí. Lo que había en la ranura queda como copia anterior. Pide confirmación.")),
        Opcion(tr("Ahora no: preguntar la próxima vez"), cerrar, ayuda=tr("No se toca nada. También lo tienes en Cargar partida.")),
        Opcion(tr("Descartarlo"), descartar, ayuda=tr("Si estabas probando cosas que no querías guardar. Pide confirmación."))])
    app.abrir(m)
    return m


def preguntar_al_empezar(app):
    """En el menú principal, una vez por sesión, si hay algo recuperado."""
    if getattr(app, "_recuperado_preguntado", False) or getattr(app, "partida", None) is not None:
        return
    app._recuperado_preguntado = True
    if leer() is not None:
        menu(app)
