"""Contactos de los sucesos y las citas fuera del club. La relación es la misma en ambos directorios."""
import random
from typing import NamedTuple

from . import amistades, ciclo_vida, contactos_vivos, encuentros, familia_cuidados, familia_origen, locales, noches, nucleo_estado
from .i18n import tr
from .laboratorio import RITMOS
from .menus import Menu, Opcion


def crear_ficha(p, pid, f, x, y):
    """Una ficha por persona, con el sitio público más cercano para quedar."""
    # Un negocio sigue siendo un sitio público aunque cambie su titular. Una vivienda privada, no.
    sitios = {"bar", "taberna", "comida", "pizzeria", "tienda", "ropa", "cine", "gimnasio", "farmacia", "feria", "loteria", "plaza"}
    lugares = [l for l in p.mundo.lugares.values() if not l.d.get("adultos")]
    publicos = [l for l in lugares if l.tipo in sitios or (l.tipo == "negocio"
                and (locales.clase_de(p, l) or {}).get("mostrador") in sitios)]
    if not publicos:
        lugares = [l for l in lugares if l.id not in p.j.propiedades]
    if not lugares:
        return None
    lugar = min(publicos or lugares, key=lambda l: (l.x - x) ** 2 + (l.y - y) ** 2)
    acts = [a["id"] for a in p.dato_adulto("actividades")]
    regalos = [g["id"] for g in p.dato_adulto("regalos")]
    pers = {"id": pid, "nombre": (f["nombre"] + " " + f["apellido"]).strip(), "edad": f["edad"],
            "genero": f["genero"], "oficio": f["oficio"], "caracter": f["caracter"], "lugar": lugar.id,
            "desc": f["oficio"], "gustos": random.sample(acts, min(2, len(acts))), "ritmo": random.choice(RITMOS)}
    if isinstance(f.get("le_atraen"), str):
        pers["le_atraen"] = f["le_atraen"]
    if regalos:
        pers["regalo"] = random.choice(regalos)
    pers.update(noches.gustos_contacto(p))
    r = p.relacion(pid)
    r.update(contacto=pers, afinidad=min(encuentros.AJ.entero("numero_afinidad"), max(5, int(f["confianza"]))))
    return pers


def anotar(p, pers, apuro=None):
    """Conserva la amistad previa aunque aún no hubiera ficha de citas. No emparejar por el nombre."""
    pid = pers["id"]
    registro = (getattr(p.j, "ciclo_vida", None) or {}).get("sociales", {}).get("social:" + pid) or {}
    cuerpo = registro.get("cuerpo", {}).get("id")
    k = next((v for v in p.j.conocidos if v.get("social_id") == pid
              or (apuro and v.get("apuro_id") == apuro) or (cuerpo and v.get("vida_id") == cuerpo)), None)
    if k is None:
        k = {"mapa": p.mundo.id, "dia": p.dia, "ultimo": 0}
        p.j.conocidos.append(k)
        familia_origen.recortar(p.j.conocidos)
    k.update({c: pers[c] for c in ("nombre", "genero", "edad", "oficio", "caracter")})
    k["social_id"] = pid
    if apuro:
        k["apuro_id"] = apuro
    if cuerpo:
        k["vida_id"] = cuerpo


def _disponible(p):
    return (familia_cuidados.local(p) and p.modo_adulto() and p.vida_sentimental()
            and p.j.salud > 0 and not p.transicion and familia_cuidados.jugador_adulto(p))


def despedida(p, q, f):
    """Se ofrece al acabar el encuentro. Ayudar o rechazar una cita no abre este menú."""
    if not f.get("apuro_id") or f.get("contacto_id") or not _disponible(p):
        return
    j, app, mapa = p.j, p.app, p.mundo

    def vigente():
        return (p.j is j and p.mundo is mapa and getattr(q, "ficha", None) is f and not f.get("contacto_id")
                and not nucleo_estado.interlocutor(p, q)
                and _disponible(p) and not getattr(q, "desaparecido", False) and not q.hostil
                and familia_cuidados.romance_permitido(p, q) and p._interes_mutuo(f))

    def terminar(guardar):
        if not app.pila or app.pila[-1] is not menu:
            return
        app.cerrar(menu)
        if guardar and vigente() and not p.sin_consentimiento(f["nombre"]):
            p.intercambiar_numero(q)

    if vigente():
        menu = Menu(app, tr("{n} te pregunta si os volveréis a ver.").format(n=f["nombre"]), [
            Opcion(tr("Seguir en contacto con {n}").format(n=f["nombre"]), lambda: terminar(True),
                   ayuda=tr("Intercambiáis números. En el móvil podrás llamar desde Tus conocidos y proponer citas en Vida social.")),
            Opcion(tr("Solo una noche"), lambda: terminar(False),
                   ayuda=tr("Os despedís sin intercambiar números. Escape hace lo mismo. Conservas cualquier contacto anterior."))])
        app.abrir(menu)


class Acompanante(NamedTuple):
    pid: str
    nombre: str
    genero: str
    edad: int
    etiqueta: str
    nuevo_oficio: str


def plantilla():
    return (Acompanante("contacto_club_vera", "Vera", "m", 68, tr("Vera, 68 años"), tr("florista")),
            Acompanante("contacto_club_simon", "Simón", "h", 71, tr("Simón, 71 años"), tr("librero")),
            Acompanante("contacto_club_mar", "Mar", "m", 34, tr("Mar, 34 años"), ""))


def en_turno(p, a):
    """Una baja o un cambio de oficio se respeta en todas las visitas, incluso después de una ruptura."""
    j, pid = p.j, a.pid
    if pid in j.agresion_social.muertos or pid in ((getattr(j, "mente", None) or {}).get("relevados") or ()):
        return False
    if pid == j.pareja or not contactos_vivos.social(p, pid):
        return False
    r = j.relaciones.get(pid)
    return r is None or (not r.get("dejo_club") and r.get("estado") != "pareja"
                         and bool(r.get("contacto")) and p.persona_social(pid) is not None and not encuentros.retenida(p, r["contacto"]))


def invitar(p, a, lugar):
    if not _disponible(p) or not en_turno(p, a) or p.sin_consentimiento():
        return
    if not a.nuevo_oficio or not p.me_atrae(a.genero):
        p.decir(tr("{n} prefiere separar su trabajo de su vida privada. Os despedís con respeto.").format(n=a.nombre), True)
        return
    if a.pid in p.j.relaciones:
        p.decir(tr("Ya tienes el número de {n}. Puedes proponer una cita desde Vida social.").format(n=a.nombre), True)
        return
    f = dict(nombre=a.nombre, apellido="", edad=a.edad, genero=a.genero, oficio=tr("acompañante del club"),
             caracter="amable", confianza=encuentros.AJ.entero("numero_confianza"))
    pers = crear_ficha(p, a.pid, f, lugar.x, lugar.y)
    if not pers:
        p.decir(tr("No encontráis un lugar donde quedar en esta localidad."), True)
        return
    if getattr(p.j, "ciclo_vida", None) or ciclo_vida.activo(p):
        ciclo_vida.social(p, a.pid)
    anotar(p, pers)
    p.son("movil", cat="interfaz", vol=0.5)
    p.decir(tr("«Me apetece conocerte fuera del trabajo. ¿Tomamos un café?» {n} te da su número. Abre Vida social en el móvil para quedar en {lugar}.").format(
        n=a.nombre, lugar=p.nombre_lugar(p.lugares[pers["lugar"]])), True)


def formar_pareja(p, pid):
    """La decisión se toma al aceptar una relación, nunca por el número de visitas de pago."""
    a = next((a for a in plantilla() if a.pid == pid), None)
    if a is None or not a.nuevo_oficio or not amistades.es_pareja(p, pid):
        return ""
    r = p.j.relaciones[pid]
    if r.get("dejo_club") or not r.get("contacto"):
        return ""
    r["dejo_club"] = True
    r["contacto"].update(oficio=a.nuevo_oficio, desc=a.nuevo_oficio)
    for k in p.j.conocidos:
        if k.get("social_id") == pid:
            k["oficio"] = a.nuevo_oficio
    return tr("«He decidido dejar el club. Empiezo a trabajar de {oficio} y quiero compartir esta nueva etapa contigo».").format(oficio=a.nuevo_oficio)
