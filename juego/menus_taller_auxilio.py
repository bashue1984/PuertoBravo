"""Asistencia en carretera: diagnóstico, reparación y remolque al taller."""
import random

from . import talleres as T, mecanico_mas as MM
from .talleres import AJ
from .menus import Menu, Opcion
from .i18n import tr


def grua_averias(p):
    """¿Salen coches averiados en el servicio de grúa? Para quien es del oficio: con el contrato de los talleres o con un
    taller tuyo. Para los demás, la grúa retira coches mal aparcados, como siempre."""
    return T.activo(p) and (p.tal_puesto() >= 0 or bool(T.mios(p)))


def taller_destino(p, x, y):
    """Al taller que se remolca: el tuyo de esta localidad si tienes, y si no, el más cercano."""
    ls = [l for l in p.mundo.lugares.values() if l.tipo == "taller" or l.id in T._POR_LUGAR]
    if not ls:
        return None
    mios = [l for l in ls if T.es_mio(p, l)]
    return min(mios or ls, key=lambda l: (l.x - x) ** 2 + (l.y - y) ** 2)


def auxilio_reparado(p, t, retener=None, objetivo=None):
    """La misma liquidación, una vez, también cuando se repara el objetivo real."""
    if p.trabajo is not t or t.get("fase") != "averia":
        return False
    o = t.get("objetivo")
    if (o is None or o.muerto or getattr(o, "_rv_auxilio_cobrado", False)
            or retener is not None and o is not retener or objetivo is not None and o is not objetivo):
        return False
    o._rv_auxilio_cobrado = True
    if o is not retener:
        p.quitar_vehiculo(o)
    t["objetivo"] = None
    p.tal_practicar(AJ("practica_buena") / 2)
    p.decir(AJ.frase("frases_auxilio_arreglado"))
    p._cobrar(int((AJ("paga_auxilio") + AJ("prima_auxilio")) * MM.mult_guardia(p)), tr("Avería arreglada en la carretera"),
              base_pension=int(AJ("paga_auxilio") * MM.mult_guardia(p)))
    p._servicio_nuevo()
    return True


def menu_auxilio(p, t):
    """Has llegado al coche averiado: escuchar, arreglarlo allí o remolcarlo."""
    app = p.app
    a = T.averia(t.get("averia")) or T.AVERIAS[0]
    o = t.get("objetivo")
    estado = {"probado": False}

    def escuchar():
        estado["probado"] = True
        if a["sonido"]:
            p.son(a["sonido"], cat="interfaz", vol=0.8)
            app.decir(AJ.frase("frases_motor_mal"), True)
        else:
            p.son(a["sonido_vista"] or "ralenti_sano", cat="interfaz", vol=0.7)
            app.decir(AJ.frase("frases_motor_bien") + (" " + a["vista"] if a["vista"] else ""), True)

    def arreglar(aid):
        def f():
            app.cerrar(m)
            if aid == a["id"] and a["clase"] == "pequena":
                p.son(T.herramienta(a["herramienta"])["sonido"] if T.herramienta(a["herramienta"]) else "reparar", cat="interfaz", vol=0.8)
                auxilio_reparado(p, t, objetivo=o)
            elif aid == a["id"]:
                p.decir(AJ.frase("frases_auxilio_no"))
                remolcar()
            else:
                p.app.son("error")
                p.decir(tr("Lo intentas, pero no era eso. El conductor se cruza de brazos."))
                abrir()
        return f

    def remolcar():
        if m in app.pila:
            app.cerrar(m)
        if o is not None and not o.muerto:
            p.quitar_vehiculo(o)
        t["objetivo"] = None
        x, y = p.pos()
        dest = taller_destino(p, x, y)
        p.son("grua_cabrestante", cat="interfaz", vol=0.8)
        if dest is None:
            p._cobrar(int(AJ("paga_remolque") * MM.mult_guardia(p)), tr("Coche remolcado"))
            return p._servicio_nuevo()
        t.update(fase="remolcar", lugar=dest, dist=p._dist(dest), texto=tr('Grúa: lleva el coche averiado a {nombre}.').format(nombre=dest.nombre))
        p.decir(AJ.frase("frases_auxilio_enganchado", coche=t.get("modelo", tr("coche")), taller=dest.nombre))
        p.gps_a_lugar(dest, auto=True)

    def abrir():
        nonlocal m
        cand = [a] + [x for x in T.AVERIAS if x["clase"] == "pequena" and x["id"] != a["id"]][:2]
        random.Random(f"auxilio-{id(t)}").shuffle(cand)
        ops = [Opcion(tr("Arrancarlo y escuchar"), escuchar, callado=True, ayuda=tr("Lo que suena te dice qué tiene."))]
        ops += [Opcion(tr("Arreglarlo aquí: {a}").format(a=x["nombre"].lower()), arreglar(x["id"]), callado=True,
                       ayuda=tr("Si es eso y es algo pequeño, lo arreglas en la cuneta y cobras con prima. Lo grande no se arregla aquí.")) for x in cand]
        ops.append(Opcion(tr("Engancharlo y remolcarlo al taller"), remolcar, callado=True,
                          ayuda=tr("Lo llevas al taller más cercano, o al tuyo si tienes: allí lo cobras tú en tu próximo turno.")))
        m = Menu(app, AJ.frase("frases_auxilio", coche=t.get("modelo", tr("coche")), conductor=t.get("conductor", tr("El conductor")), sintoma=a["sintomas"][0].rstrip("»«")), ops)
        app.abrir(m)
    m = None
    abrir()
    return m


def remolque_entregado(p, t):
    """Has dejado en el taller el coche averiado que remolcabas."""
    dest = t["lugar"]
    p.son("grua_cabrestante", cat="interfaz", vol=0.7)
    if T.es_mio(p, dest):
        e = p.tal_mio(dest)
        e["cola"].append(t.get("averia") or T.AVERIAS[0]["id"])
        p.decir(AJ.frase("frases_auxilio_tuyo", coche=t.get("modelo", tr("coche"))))
        p._cobrar(int((AJ("paga_remolque") + t.get("dist", 0) * 0.15 + AJ("remolque_tuyo")) * MM.mult_guardia(p)), tr("Remolque a tu taller"),
                  base_pension=int((AJ("paga_remolque") + t.get("dist", 0) * 0.15) * MM.mult_guardia(p)))
    else:
        p.decir(AJ.frase("frases_auxilio_entregado", coche=t.get("modelo", tr("coche")), taller=dest.nombre))
        p._cobrar(int((AJ("paga_remolque") + t.get("dist", 0) * 0.18) * MM.mult_guardia(p)), tr("Coche remolcado al taller"))
    p._servicio_nuevo()
