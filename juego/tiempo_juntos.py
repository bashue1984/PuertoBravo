"""Encuentros cotidianos en persona, sin gastar la charla ni la cita del día."""
from . import encuentros, estres_personas, identidad_prision as IP, nucleo_estado, trucos_tiempo
from .i18n import tr
from .menus import Opcion


def opciones(p, obtener_menu, nombre, *, ident=None, pers=None):
    if not nucleo_estado.local(p):
        return []
    jugador, mundo = p.j, p.mundo
    s = getattr(p, "_combate_interior", None)
    q = None
    if ident is not None:
        pid = IP.clave(ident)
        q = next((a for a in getattr(s, "gente", ()) if getattr(a, "prision_id", None) == ident), None)
        if q is None:
            return []
    else:
        pid = pers["id"]

    def disponible():
        if (p.j is not jugador or p.mundo is not mundo or not nucleo_estado.local(p) or p.transicion
                or p.j.salud <= 0 or getattr(p, "_combate_interior", None) is not s
                or not p.app.pila):
            return False
        if q is None:
            r = p.j.relaciones.get(pid)
            return (r is not None and not p.hielo_ex(r) and not p.sis.agresion_social.rechazo_txt(pid, pers)
                    and encuentros.cara_a_cara(p, pers, estricto=True))
        if (not s.vigente_en(p.app.pila[-1]) or not IP.disponible(p, ident) or q.hostil or q.estado in ("huye", "ataca")
                or IP.expediente(p, ident).get("cuerpo") is not q.ciclo_vida or IP.expediente(p, ident).get("fuga_ayudada")):
            return False
        with s.contexto():
            return s.disponible(q)

    def compartir(comer):
        menu = obtener_menu()
        if not disponible() or p.app.pila[-1] is not menu:
            p.decir(tr("Esa persona no está disponible."), True)
            return
        if comer:
            p.ha_comido(45.)
            if q is not None and p.vida_realista():
                q.hambre = max(0., getattr(q, "hambre", 0.) - 45.)
                q.sed = max(0., getattr(q, "sed", 0.) - 18.)
        if q is not None:
            if pid not in p.j.relaciones:
                p.relacion(pid)["afinidad"] = 0
            p.jus_sumar_confianza(ident, 10)
            with s.contexto():
                estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p, q))
        estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p))
        r = p.relacion(pid)
        if r["afinidad"] < 100:
            p.sumar_afinidad(pid, 10)
        r["ultimo"] = p.dia
        texto = tr("Compartes una comida con {nombre}.") if comer else tr("Pasas un rato con {nombre}.")
        texto = texto.format(nombre=nombre) + tr(" Afinidad {n} de 100.").format(n=r["afinidad"])
        if not (p.truco("velocidad_mundo") and trucos_tiempo.porcentaje(p) == 0):
            p.pasar_horas(.25)
        if p.j is jugador and p.app.pila and p.app.pila[-1] is menu:
            menu.refrescar(False)
            p.decir(texto, True)

    if not disponible():
        return []
    ayuda = tr("Podéis repetirlo para ganar afinidad. En Monteferro también aumenta la confianza. Pasan quince minutos, salvo con el reloj detenido.")
    return [Opcion(tr("Comer con {nombre}").format(nombre=nombre), lambda: compartir(True), ayuda=ayuda),
            Opcion(tr("Pasar tiempo con {nombre}").format(nombre=nombre), lambda: compartir(False), ayuda=ayuda)]
