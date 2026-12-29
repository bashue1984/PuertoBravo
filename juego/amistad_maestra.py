"""Visita social fuera de clase. La relación pertenece al protagonista y no al grimorio."""
from . import ciclo_vida as C, contactos_vivos, encuentros, espiritu_estado, familia_cuidados
from . import equipo_especial, noches, vinculos_encuentros as VE
from .i18n import tr
from .menus import Menu, Opcion

ID = "contacto_maestra_grimorio"


def _disponible(p):
    j = p.j
    if (not noches.activo(p) or not p.vida_sentimental() or not C.adulto(p)
            or espiritu_estado.en_espiritu(p) or equipo_especial.incapacitado(p, j) or p.nivel_deterioro() >= 3
            or ID in j.agresion_social.muertos or ID in ((j.mente or {}).get("relevados") or ())
            or p.sis.agresion_social.le_teme(ID) or not contactos_vivos.social(p, ID)):
        return False
    r = j.relaciones.get(ID)
    if r is None:
        return not any(f.get("id") == ID for f in p.dato_adulto("personas"))
    pers = r.get("contacto")
    return (isinstance(pers, dict) and pers.get("id") == ID and pers.get("maestra_grimorio")
            and not encuentros.retenida(p, pers) and familia_cuidados.social_vivo(p, ID))


def _interes(p):
    r = p.j.relaciones.get(ID, {})
    return (r.get("estado") not in ("ex", "ruptura") and not r.get("ofendido")
            and not p.sis.amistades.solo_amigos(ID) and not r.get("calabazas")
            and p._interes_mutuo(dict(edad=36, genero="m", disponible=True, le_atraen="hm", interes=True)))


def opciones(p, vigente, opcion):
    if not _disponible(p):
        return
    ayuda = tr("Mara es una maestra de magia de 36 años. Lo que decidáis fuera de clase no influye en las lecciones.")
    yield opcion(tr("Hablar con Mara Vidal después de clase"), ayuda, lambda: _visitar(p, vigente, ayuda))


def _visitar(p, vigente, ayuda):
    if not _disponible(p):
        return
    app, j = p.app, p.j
    fase = "saludo"

    def valida(anterior):
        return fase == anterior and vigente(m) and _disponible(p)

    def hablar(anterior, nuevo):
        nonlocal fase
        if not valida(anterior):
            return
        if nuevo in ("invitacion", "privado") and (not _interes(p) or p.sin_consentimiento("Mara Vidal")):
            return
        fase = nuevo
        m.i = 0
        m.al_entrar()

    def guardar(anterior):
        if not valida(anterior) or ID in j.relaciones:
            return
        f = dict(nombre="Mara", apellido="Vidal", edad=36, genero="m", oficio=tr("maestra de magia"),
                 caracter="amable", confianza=encuentros.AJ.entero("numero_confianza"))
        persona = VE.crear_ficha(p, ID, f, *p.pos())
        if not persona:
            p.decir(tr("No encontráis un lugar donde quedar en esta localidad."), True)
            return
        persona["maestra_grimorio"] = True
        C.social(p, ID)
        VE.anotar(p, persona)
        p.son("movil", cat="interfaz", vol=.5)
        m.antes = tr("Mara y tú intercambiáis números. Ya podéis quedar desde Vida social.")
        hablar(anterior, "saludo")

    def ficha():
        if valida("saludo") and ID in j.relaciones:
            p.sis.gente_conocida.abrir_ficha(ID)

    def filas():
        antes = fase
        if fase == "saludo":
            if ID in j.relaciones:
                yield Opcion(tr("Abrir la ficha de Mara en Vida social"), ficha, ayuda=ayuda)
            yield Opcion(tr("Quedar con Mara en vuestro tiempo libre"), lambda: hablar("saludo", "te"), ayuda=ayuda)
        elif fase == "te":
            texto = tr("La clase ha terminado. Mara te invita a tomar un té y a conoceros mejor.")
            yield Opcion(texto, ayuda=texto)
            yield Opcion(tr("Conservar la amistad"), lambda: hablar("te", "amistad"), ayuda=ayuda)
            if _interes(p):
                yield Opcion(tr("Proponer un momento en privado"), lambda: hablar("te", "invitacion"),
                             ayuda=tr("Puedes declinar la invitación en cualquier momento."))
        elif fase == "invitacion":
            texto = tr("¿Nos quedamos un rato a solas? Solo si tú también quieres.")
            yield Opcion(texto, ayuda=texto)
            yield Opcion(tr("Conservar la amistad"), lambda: hablar("invitacion", "amistad"), ayuda=ayuda)
            if _interes(p):
                yield Opcion(tr("Aceptar la invitación"), lambda: hablar("invitacion", "privado"), ayuda=texto)
        else:
            if fase == "amistad":
                texto = tr("Mara te ofrece su amistad. No hay ninguna obligación de aceptar.")
            else:
                texto = tr("Los dos habéis elegido pasar un rato a solas. Al despedirse, Mara te sonríe y te pregunta si te gustaría seguir en contacto.")
            yield Opcion(texto, ayuda=texto)
            if ID not in j.relaciones:
                yield Opcion(tr("Seguir en contacto con Mara"), lambda: guardar(antes), ayuda=ayuda)
            if fase == "privado":
                yield Opcion(tr("Solo una noche"), lambda: app.cerrar(m) if valida("privado") else None,
                             ayuda=tr("Os despedís sin intercambiar números. Escape hace lo mismo. Conservas cualquier contacto anterior."))
        yield Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape."))

    def nombre():
        f = (j.ciclo_vida or {}).get("sociales", {}).get("social:" + ID)
        if f and C.adulto(p, f["cuerpo"]):
            return tr("{nombre}, {edad} años.").format(nombre="Mara Vidal", edad=int(C.edad(p, f["cuerpo"])))
        return tr("Mara Vidal, 36 años")

    m = Menu(app, nombre, filas)
    app.abrir(m)
