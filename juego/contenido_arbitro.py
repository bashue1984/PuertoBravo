"""Del lado del juego, lo que arbitra el servidor del combate de lo que hay sin conexión y lo que repite de los caballos
(issue 154): lo que se le pide y lo que contesta. Lo usa p.sis.contenido (contenido_red.py); el servidor, arbitro.py.

- Las heridas entre jugadores: el servidor manda dónde cae el golpe en el «herido» de siempre (heridas.py lo aplica) y, a
  quien pega, dónde ha dado («herida»).
- Los destrozos de los coches del tráfico común: el servidor cuenta cómo van («destrozo») y, la primera vez, tira el dado de
  cómo reacciona quien conduce; caos.py lo hace sonar.
- Las peleas con las bandas de la calle: se apuntan al empezar («guerra», op empieza) y al acabar (op fin); el servidor
  contesta si la da por buena y el premio (guerra_ok, guerra_no, guerra_fin).
- Las apuestas a los caballos: caballos_semilla, caballo_apostar y caballo_estado, con las respuestas caballo_ok y
  caballo_no.

Sin conexión, o con un servidor que no lo arbitra (contenido.arbitra, contenido.repite), no se usa nada de esto.
"""
from . import caos, registro
from .i18n import tr, tr_servidor

MENSAJES = ("herida", "destrozo", "caballo_ok", "caballo_no", "guerra_ok", "guerra_no", "guerra_fin")


def mensaje(sis, m):
    """Lo que contesta el servidor de esto. sis es p.sis.contenido. Devuelve si era suyo."""
    p, que = sis.p, m.get("que")
    if que not in MENSAJES:
        return False
    if que == "herida":
        p.sis.heridas.dada(m)
    elif que == "destrozo":
        caos.destrozo_servidor(p, m, m.get("de") == (getattr(p, "sv", None) or {}).get("id"))
    elif que == "caballo_ok":
        sis.caballo = {"estado": "ok", "bid": int(m.get("bid") or 0), "semilla": str(m.get("semilla", ""))}
    elif que == "caballo_no":
        sis.caballo = {"estado": "no", "motivo": tr_servidor(str(m.get("motivo") or ""))}
        if m.get("por") == "sid":                              # la semilla de la casa ya no vale: se pide otra
            sis.olvidar_azar("caballos")
    elif que == "guerra_no":
        g = getattr(p, "guerra", None)
        if g and g.get("tipo") == "pelea":
            g["sv"] = False                                      # no la ha apuntado: al retirarla no se le dice nada
            p.guerra_retirada(callar=True)
        p.app.son("error")
        p.decir(tr_servidor(str(m.get("motivo") or "")) or tr("El servidor no deja empezar la pelea."), True)
    elif que == "guerra_fin":
        pelea_resultado(p, str(m.get("res", "")), max(0, int(m.get("premio") or 0)))
    return True


# ------------------------------------------------------------------ las peleas con las bandas
def pelea_empieza(p):
    """Acaba de empezar una pelea buscada (guerra.buscar_pelea): en un servidor, se le dice para que la apunte."""
    g = getattr(p, "guerra", None)
    if not g or not getattr(p, "en_servidor", False):
        return False
    g["sv"] = p.sis.contenido.enviar("guerra", op="empieza", tandas=int(g.get("total", 1)), banda=str(g.get("banda", ""))[:40],
                                     barrio=str(g.get("nombre", ""))[:40])
    return g["sv"]


def pelea_fin(p, g, res):
    """Se ha acabado: el resultado lo da por bueno el servidor (guerra_fin). Devuelve si se le ha dicho."""
    if not g or not g.get("sv") or not getattr(p, "en_servidor", False):
        return False
    g["sv"] = False
    return p.sis.contenido.enviar("guerra", op="fin", res=res)


def pelea_resultado(p, res, premio):
    """Lo que dice el servidor de una pelea ganada: si la da por buena, la fama del día y el premio, si lo hay."""
    if res == "gana":
        j = p.j
        if j.stats.get("pelea_dia") != p.dia:                    # la fama, una vez al día, como sin conexión
            j.stats["pelea_dia"] = p.dia
            p.cambiar_reputacion(1)
        if premio:
            p.dar_dinero(premio, tr("Lo que se han dejado en la huida"))
        p.decir(tr("El servidor da por buena la pelea."), False)
    elif res == "no_vale":
        p.app.son("error")
        p.decir(tr("El servidor no da por buena la pelea: ha acabado demasiado deprisa. No cuenta para nada."), True)
    else:
        registro.info("red", "Una pelea con una banda acaba sin premio", res=res[:12])
