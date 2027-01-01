"""Vínculos voluntarios en Monteferro. El expediente sigue siendo el único cuerpo de cada persona."""
import math

from . import ciclo_vida, equipo_especial, espiritu_estado, familia_cuidados, identidad_prision as IP
from . import bodas_nucleo, higiene_citas, noches, nucleo_estado
from . import entrenamiento_nucleo as EN
from .aviso_encuentro import Aviso
from .i18n import tr
from .menus import Menu, Opcion


def _turno(p, ident):
    guardias = (f["id"] for f in p.datos.get("prision_prologo", ())
                if f.get("guardia") in ("h", "m") and f.get("nombre") and not f.get("accion"))
    return next((i % 2 for i, clave in enumerate(guardias) if clave == ident), None)


def en_servicio(p, ident):
    """Los dos turnos se relevan a las seis de la mañana y de la tarde."""
    turno = _turno(p, ident)
    return turno is not None and (6 * 60 <= p.reloj % 1440 < 18 * 60) == (turno == 0)


def _disponible(p, escena, ident):
    if (not nucleo_estado.local(p) or not p.vida_sentimental() or not p.app.pila
            or not hasattr(escena, "internos_moviles") or not escena.vigente_en(p.app.pila[-1])
            or escena.parte or not IP.actividad(p) or not IP.disponible(p, ident)
            or not ciclo_vida.adulto(p) or espiritu_estado.en_espiritu(p) or equipo_especial.incapacitado(p, p.j)):
        return None
    r = IP.expediente(p, ident)
    q = next((a for a in escena.gente if a.prision_id == ident), None)
    if (not q or q.hostil or q.muerto or q.salud <= 0 or q.estado in ("huye", "ataca")
            or r.get("fuga_ayudada") or r.get("cuerpo") is not q.ciclo_vida
            or not ciclo_vida.adulto(p, q.ciclo_vida) or not familia_cuidados.romance_permitido(p, q)
            or q.prision_guardia and _turno(p, ident) is None):
        return None
    edad = q.ficha.get("edad", 18)
    if not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18:
        return None
    with escena.contexto():
        return q if escena.disponible(q) else None


def _acepta(p, q):
    """La orientación y los límites expresos prevalecen. Cada cual puede pedir un día a solas."""
    f = q.ficha
    perfil = dict(f, edad=int(ciclo_vida.edad(p, q.ciclo_vida)), genero=q.genero,
                  disponible=f.get("disponible", True), le_atraen=f.get("le_atraen", "hm"),
                  interes=f.get("interes", True))
    return isinstance(perfil["le_atraen"], (str, list, tuple)) and bool(perfil["le_atraen"]) and p._interes_mutuo(perfil)


def _descansa(p, q, ident=None):
    libre = sum(i * ord(c) for i, c in enumerate(ident or q.prision_id, 1)) % 7
    return p.dia % 7 == libre and not nucleo_estado.recuerda_bucle(p, q)


def _pueden_casarse(p, q, pid, r):
    if (r.get("vinculo_penal") != "amor" or r.get("estado") == "ex" or r.get("sep")
            or r.get("compromiso") == "casados" or not bodas_nucleo.permite(p, pid, q)
            or q.ficha.get("solo_amigos") or p.sis.amistades.solo_amigos(pid) or not _acepta(p, q)):
        return False
    pers = r.get("contacto")
    return pers is None or (isinstance(pers, dict) and pers.get("id") == pid and noches.atraccion_contacto(p, pers))


def _contacto(p, q, pid, r, escena=None):
    """La ficha de la agenda conserva el expediente, su afinidad y la misma identidad al salir."""
    from . import vinculos_encuentros
    pers = r.get("contacto")
    if pers is None:
        oficio = tr("Guardia del módulo") if not escena or q.prision_guardia else tr("Persona presa")
        ficha = dict(nombre=q.nombre, apellido="", genero=q.genero, edad=int(ciclo_vida.edad(p, q.ciclo_vida)),
                     oficio=oficio, caracter=q.ficha.get("caracter") or "amable", confianza=r["afinidad"],
                     le_atraen="".join(q.ficha.get("le_atraen", "hm")))
        lugar = escena.l if escena else q
        pers = vinculos_encuentros.crear_ficha(p, pid, ficha, lugar.x, lugar.y)
        if not pers:
            return None
        r["afinidad"] = ficha["confianza"]
        if escena:
            r["lugar_salida_prision"] = pers["lugar"]
            pers["lugar"] = escena.l.id
    q._vida_social_id = q.ficha["contacto_id"] = pid
    miembro = nucleo_estado.ficha(p, q)
    if miembro:
        miembro["social"] = pid
    return pers


def contacto_salida(p, q, pid, relacion):
    """Una pareja que sale sin casarse también puede seguir viéndose en libertad."""
    if (p.vida_sentimental() and relacion.get("vinculo_penal") == "amor"
            and familia_cuidados.romance_permitido(p, q) and ciclo_vida.adulto(p, q)
            and _acepta(p, q) and not relacion.get("solo_amigos") and not q.ficha.get("solo_amigos")):
        _contacto(p, q, pid, relacion)


def _casar(p, escena, q, pid, r):
    """La persona del registro civil se desplaza al encuentro. No hay salida ni permiso judicial."""
    pers = _contacto(p, q, pid, r, escena)
    if not pers:
        return p.decir(tr("Esa persona no está disponible."), True)
    frase = tr("El registro civil recoge vuestros votos. {nombre} y tú ya estáis casados.").format(nombre=q.nombre)
    bodas_nucleo.celebrar(p, pers, frase)
    p.app.pila[-1].refrescar(False)


def _opcion_boda(p, q, ident, actual, escena=None, turno=""):
    pid = IP.clave(ident)
    r = p.j.relaciones.get(pid, {})
    if not _pueden_casarse(p, q, pid, r):
        return []

    def boda(confirmada=False):
        if not actual() or p.j.relaciones.get(pid) is not r or not _pueden_casarse(p, q, pid, r):
            return p.decir(tr("Esa persona no está disponible."), True)
        if escena and q.prision_guardia and en_servicio(p, ident):
            return p.decir(tr("Ahora estoy de servicio.") + turno, True)
        if p.sin_consentimiento(q.nombre):
            return
        if _descansa(p, q, ident):
            return p.decir(tr("{nombre} necesita un día de descanso. Puedes volver a preguntar mañana.").format(nombre=q.nombre), True)
        motivo = p.sep_motivo_boda(pid)
        if motivo:
            return p.decir(motivo, True)
        if confirmada:
            return _casar(p, escena, q, pid, r)

        def confirmar():
            if p.app.pila and p.app.pila[-1] is aviso:
                p.app.cerrar(aviso)
                boda(True)

        ayuda = tr("Celebrar la boda en el módulo.") if escena else tr("Celebrar la boda aquí.")
        aviso = Menu(p.app, tr("¿Aceptas casarte con {nombre} aquí, ante el registro civil?").format(nombre=q.nombre), [
            Opcion(tr("No, volver"), lambda: p.app.cerrar(aviso), ayuda=tr("Conserva la relación.")),
            Opcion(tr("Sí, acepto"), confirmar, ayuda=ayuda)])
        p.app.abrir(aviso)

    if escena:
        texto = tr("Pedir una boda en prisión con {nombre}")
        ayuda = tr("Si ambos aceptáis, una persona del registro civil vendrá al módulo para celebrar la boda. No cambia la condena ni el puesto de trabajo.")
    else:
        texto = tr("Pedir una boda civil con {nombre}")
        ayuda = tr("Si ambos aceptáis, una persona del registro civil vendrá a celebrar vuestra boda aquí.")
    return [Opcion(texto.format(nombre=q.nombre), boda, ayuda=ayuda + turno)]


def boda_fuera(p, q, vigente):
    """Junto a la escolta que dejó su puesto. La llamada a distancia no sirve para firmar."""
    miembro = nucleo_estado.ficha(p, q)
    ident = miembro.get("prision_id") if miembro else None
    if not ident or _turno(p, ident) is None:
        return []

    def presente():
        return (p.vida_sentimental() and not espiritu_estado.en_espiritu(p)
                and q.tipo == "aliado" and nucleo_estado.ficha(p, q) is miembro
                and IP.escolta_voluntaria(p, q) and ciclo_vida.adulto(p, q)
                and familia_cuidados.romance_permitido(p, q)
                and getattr(q, "_vida_social_id", None) in (None, IP.clave(ident))
                and q.ficha.get("contacto_id") in (None, IP.clave(ident)))

    if not presente():
        return []
    return _opcion_boda(p, q, ident, lambda: vigente() and presente())


def opciones(p, ident, vigente, *, solo_privado=False, cita_bano=None):
    escena = getattr(p, "_combate_interior", None)
    q = _disponible(p, escena, ident)
    if q is None:
        return []
    pid = IP.clave(ident)
    r = p.j.relaciones.get(pid, {})
    afinidad = r.get("afinidad", 0)
    estado = r.get("vinculo_penal")
    if estado == "despecho" or (solo_privado and not p.me_atrae(q.genero)):
        return []
    turno = ""
    if q.prision_guardia:
        turno = (tr(" Fuera de servicio de 18:00 a 06:00.") if _turno(p, ident) == 0
                 else tr(" Fuera de servicio de 06:00 a 18:00."))

    def actual():
        return (vigente() and q is _disponible(p, escena, ident)
                and p.j.relaciones.get(pid, {}).get("vinculo_penal") == estado)

    def decir(texto):
        p.decir(texto, True)

    def actualizar(texto):
        p.app.pila[-1].refrescar(False)
        decir(texto)

    def invitar(accion):
        if not actual() or not p.me_atrae(q.genero):
            return decir(tr("Esa persona no está disponible."))
        if q.prision_guardia and en_servicio(p, ident):
            return decir(tr("Ahora estoy de servicio.") + turno)
        vinculo = p.j.relaciones.get(pid, {})
        puntos = vinculo.get("afinidad", 0)
        if accion == "privado":
            if not noches.activo(p):
                return decir(tr("Esa persona no está disponible."))
            if puntos < 25:
                return decir(tr("Necesitáis 25 de afinidad. Podéis comer o pasar tiempo juntos."))
            if q not in escena.posiciones or math.dist(escena.xy, escena.posiciones[q]) > 3.5:
                return decir(tr("Acércate para hacer la propuesta en persona."))
        if accion == "amor" and (estado != "cortejo" or puntos < 45):
            return decir(tr("Esa persona no está disponible."))
        if accion in ("amor", "privado") and p.sin_consentimiento(q.nombre):
            return
        if not _acepta(p, q):
            return decir(tr("{nombre} prefiere no quedar. Respetas su decisión.").format(nombre=q.nombre))
        if _descansa(p, q):
            return decir(tr("{nombre} necesita un día de descanso. Puedes volver a preguntar mañana.").format(nombre=q.nombre))
        if accion == "amor":
            vinculo["vinculo_penal"] = "amor"
            return actualizar(tr("{nombre} y tú decidís empezar una relación.").format(nombre=q.nombre))
        clave = "penal_" + accion
        if vinculo.get("hoy", {}).get(clave) == p.dia and not nucleo_estado.recuerda_bucle(p, q):
            return decir(tr("Ya habéis quedado hoy. Podéis repetir mañana."))
        privado = accion == "privado"
        aviso = Aviso(p, q.nombre, pid, q)
        dia = p.dia

        def valido():
            return (actual() and p.dia == dia and _acepta(p, q) and not _descansa(p, q)
                    and not (q.prision_guardia and en_servicio(p, ident))
                    and (vinculo.get("hoy", {}).get(clave) != p.dia or nucleo_estado.recuerda_bucle(p, q))
                    and (not privado or (noches.activo(p) and p.nivel_deterioro() < 3
                                         and p.j.relaciones.get(pid) is vinculo
                                         and vinculo.get("afinidad", 0) >= 25
                                         and q in escena.posiciones and math.dist(escena.xy, escena.posiciones[q]) <= 3.5)))

        def continuar():
            if not valido():
                return False
            relacion = p.sumar_afinidad(pid, 10 if privado else 20)
            relacion.setdefault("vinculo_penal", "cortejo")
            relacion.setdefault("hoy", {})[clave] = p.dia
            if not aviso.sustituye_aviso_posterior():
                p.celos(pid, "noche" if privado else "cita", nombre=q.nombre)
            texto = (tr("Ambos aceptáis pasar un rato en privado. Guardáis el recuerdo para vosotros.") if privado
                     else tr("Das un paseo con {nombre}. Habláis de lo que os gustaría hacer al salir.").format(nombre=q.nombre))
            if privado and cita_bano:
                texto = cita_bano.inicio(q.nombre, q.ficha, q, pid) + texto
            actualizar(texto + tr(" Afinidad {n} de 100.").format(n=relacion["afinidad"]))
            return True

        def preparar():
            if valido() and not (privado and higiene_citas.ofrecer(p, q, q.nombre, valido, continuar)):
                continuar()

        if not privado or not aviso.preguntar(preparar):
            preparar()

    if solo_privado:
        if not noches.activo(p) or q not in escena.posiciones:
            return []
        rol = tr("Guardia del módulo") if q.prision_guardia else tr("Persona presa")
        texto = tr("{nombre}, {rol}, a {m} metros. Afinidad {n} de 100.").format(
            nombre=q.nombre, rol=rol, m=round(math.dist(escena.xy, escena.posiciones[q]), 1), n=afinidad)
        if nucleo_estado.miembro(p, q):
            texto += " " + tr("Núcleo leal")
        ayuda = tr("Acércate a menos de tres metros y medio. Necesitáis 25 de afinidad y el acuerdo de ambos.")
        return [Opcion(texto + turno, lambda: invitar("privado"), ayuda=ayuda + turno)]

    def terminar():
        def confirmar():
            if not p.app.pila or p.app.pila[-1] is not aviso:
                return
            p.app.cerrar(aviso)
            if not actual() or estado != "amor" or p.j.relaciones[pid]["afinidad"] >= 100:
                return decir(tr("Esa persona no está disponible."))
            p.j.relaciones[pid]["vinculo_penal"] = "despecho"
            actualizar(tr("La relación ha terminado. {nombre} necesita distancia.").format(nombre=q.nombre))

        if not actual() or estado != "amor" or p.j.relaciones[pid]["afinidad"] >= 100:
            return decir(tr("Esa persona no está disponible."))
        aviso = Menu(p.app, tr("¿Quieres terminar tu relación con {nombre}?").format(nombre=q.nombre), [
            Opcion(tr("No, volver"), lambda: p.app.cerrar(aviso), ayuda=tr("Conserva la relación.")),
            Opcion(tr("Sí, terminar la relación"), confirmar, ayuda=tr("La ruptura es definitiva."))])
        p.app.abrir(aviso)

    ayuda = tr("Podéis pasear juntos una vez al día si ambos queréis. No afecta a los favores, la confianza ni la condena.")
    if noches.activo(p):
        ayuda += tr(" Con 25 de afinidad puedes proponer un encuentro privado.")
    ayuda += tr(" Con 45 puedes proponer una relación. Con 100 el vínculo es permanente.")
    texto = tr("Invitar a dar un paseo con {nombre}. Afinidad {n} de 100.").format(nombre=q.nombre, n=afinidad)
    if estado == "amor" and bodas_nucleo.conyuge(p, pid):
        texto += tr(" Tenéis un matrimonio registrado.")
    elif estado == "amor":
        texto += tr(" Tenéis una relación.")
    compatible = p.me_atrae(q.genero)
    filas = [Opcion(texto, lambda: invitar("paseo"), ayuda=ayuda + turno)] if compatible else []
    if compatible and estado == "cortejo" and afinidad >= 45:
        filas.append(Opcion(tr("Proponer una relación"), lambda: invitar("amor"),
                            ayuda=tr("Una relación comienza solo si ambos aceptáis. Rechazar una propuesta no tiene consecuencias.") + turno))
    if compatible and noches.activo(p) and afinidad >= 25:
        filas.append(EN.invitacion(q, Opcion(tr("Proponer un encuentro privado"), lambda: invitar("privado"),
                            ayuda=tr("Acércate a menos de tres metros y medio. Si ambos aceptáis, compartiréis un momento íntimo sin obligación de empezar una relación.") + turno)))
    filas.extend(_opcion_boda(p, q, ident, actual, escena, turno))
    if estado == "amor" and afinidad < 100 and r.get("compromiso") != "casados":
        filas.append(Opcion(tr("Terminar la relación"), terminar,
                            ayuda=tr("Confirma la ruptura definitiva. Si prefieres no quedar hoy, vuelve atrás sin romper.")))
    return filas
