"""Acciones del traje y de las cámaras. Solo cambian el sector que está en pantalla."""
from . import cerraduras_codigo, combate_orbital, magia, pacifismo, programa_llaves, recursos_infinitos as RI, sonidos_orbita, trucos_tiempo
from .i18n import tr
from .menus import Menu, Opcion


def activo(s):
    return s.p.cfg["tecnologia_orbital"] and bool(programa_llaves.reglas(s.p))


def ayuda():
    return tr("X abre la consola. En el laboratorio puedes entrar en animación suspendida.")


def informe(s):
    if not activo(s):
        return ""
    partes = []
    if congelada(s):
        partes.append(tr("Patrulla congelada. Turnos, {n}.").format(n=s.d["hielo"]))
    if s.d.get("eco_aliado"):
        partes.append(tr("Eco aliado en servicio."))
    return " ".join(partes)


def congelada(s):
    n = s.d.get("hielo")
    return bool(s.patrulla and type(n) is int and 0 < n <= 100 and activo(s))


def apoyo(s):
    eco = s.d.get("eco_aliado")
    if eco and activo(s) and _combate(s.p):
        base = programa_llaves.reglas(s.p)["apoyo"]
        if eco is True:
            return base
        if type(eco) is int:
            return max(0, min(eco, base))
    return 0


def _combate(p):
    return not (pacifismo.activo(p) or p.rendido or p.mision and p.mision.get("def", {}).get("solo_punos"))


def _titulo():
    return tr("Consola de la expedición")


def _acciones(s):
    p, d, r = s.p, s.d, programa_llaves.reglas(s.p)
    if not r:
        return
    opciones = [
        ("nova", tr("Nova de vacío"), magia.CATACLISMO, tr("Alcanza a toda la patrulla de este sector.")),
        ("sintesis", tr("Sintetizador de carga"), magia.COSECHA,
         tr("Crea {n} unidades de cada recurso una vez por sector.").format(n=r["cantidad"])),
        ("reparacion", tr("Reparación celular"), magia.CIRCULO,
         tr("Restaura hasta {n} puntos del traje.").format(n=r["cura"])),
        ("eco", tr("Reconstruir un eco"), magia.GUARDIA,
         tr("Un corsario abatido vuelve como aliado. Añade {n} de daño al emisor hasta salir del sector.").format(n=r["apoyo"])),
        ("frio", tr("Criogénesis"), None,
         tr("Inmoviliza la patrulla durante {n} turnos sin causarle daño.").format(n=r["hielo"])),
    ]
    disponibles = magia.disponibles(p)
    for k, nombre, ident, detalle in opciones:
        if k in ("nova", "eco") and not _combate(p):
            continue
        if (k == "sintesis" and d.get("lote_creado")) or (k == "eco" and d.get("eco_aliado")):
            continue
        yield k, nombre, 0 if p.truco("baterias_infinitas") else r[k], detalle, None
        if ident in disponibles:
            a = magia.ficha(p, ident)
            if a:
                nivel = 100 if p.truco("todos_hechizos") else magia.dominio(p, ident)
                efecto = detalle
                if k == "reparacion" and nivel == 100:
                    efecto = tr("Restaura toda la salud del traje.")
                elif nivel < 100:
                    efecto = tr("La potencia aumenta con la práctica. El dominio completo elimina los percances.")
                gratis = p.truco("concentracion_infinita") or p.truco("baterias_infinitas")
                yield (k, a["nombre"], 0 if gratis else a["coste"],
                       tr("Dominio, {n} por ciento.").format(n=nivel) + " " + efecto, ident)


def _usar(s, accion, r, lance=None):
    p, d = s.p, s.d
    if accion in ("nova", "frio") and not s.patrulla:
        return "", tr("Sector despejado.")
    if accion == "nova":
        if lance and not lance.pleno:
            blanco = s.blanco if s.blanco in s.patrulla else next(iter(s.patrulla))
            fuerza = lance.fuerza(magia.ficha(p, magia.CATACLISMO)["fuerza"])
            return "trueno", combate_orbital.golpear(s, blanco, fuerza)
        bajas = list(s.patrulla)
        mensajes = [tr("La nova alcanza a {n} corsarios.").format(n=len(bajas))]
        for clave in bajas:
            mensajes.append(combate_orbital.golpear(s, clave))
        return "trueno", " ".join(filter(None, mensajes))
    if accion == "frio":
        if congelada(s):
            return "", informe(s)
        d["hielo"] = r["hielo"]
        return "teletransporte", tr("El campo de hielo detiene a la patrulla.")
    if accion == "sintesis":
        n = lance.fuerza(r["cantidad"]) if lance else r["cantidad"]
        if not RI.abastecer(p, agua=n, materiales=n, piezas=n):
            return "", tr("Faltan recursos. Recoge o compra un lote.")
        d["lote_creado"] = True
        return "taller_listo", tr("Lote recibido.")
    if accion == "reparacion":
        if d["salud"] >= 100:
            return "", tr("Ya tienes toda la salud.")
        cura = (100 if lance.pleno else lance.fuerza(r["cura"])) if lance else r["cura"]
        d["salud"] = min(100, d["salud"] + cura)
        return "curar", tr("Traje reparado.")
    if accion == "eco":
        if not d.get("baja"):
            return "", tr("Necesitas un corsario abatido. Una tregua no deja ningún eco.")
        d["eco_aliado"] = lance.fuerza(r["apoyo"]) if lance and not lance.pleno else True
        return "teletransporte", tr("Eco aliado en servicio.")
    return "", ""


def abrir(s, camara=False):
    if not activo(s) or not s.vigente() or not s.app.pila or s.app.pila[-1] is not s:
        return
    clave = s.clave
    p, d = s.p, s.d
    r = dict(programa_llaves.reglas(p))

    def vigente():
        return (s.app.pila[-2:] == [s, menu] and s.vigente() and activo(s) and s.clave == clave
                and r == programa_llaves.reglas(p) and (not camara or s.mapa[s.pos] == "5"))

    def ejecutar(op):
        if not vigente() or op not in _acciones(s):
            return
        k, nombre, coste, _, ident = op
        if d["energia"] < coste:
            sonidos_orbita.sonar(s.app, "rechazo")
            return s.anunciar(tr("Necesitas {n} de energía.").format(n=coste))
        lance = magia.intento(p, ident, relato=True) if ident else None
        sonido, texto = _usar(s, k, r, lance)
        if not sonido:
            sonidos_orbita.sonar(s.app, "rechazo")
            return s.anunciar(texto)
        d["energia"] -= coste
        if lance:
            texto += " " + magia.anotar(p, ident, lance, uso_real=True)
        s.app.cerrar(menu)
        s.app.son(sonido, vol=.5)
        s.leer(nombre + ". " + texto)

    def dormir():
        if not vigente() or d.get("reposo"):
            return
        d["reposo"] = True
        s.app.cerrar(menu)
        sonidos_orbita.sonar(s.app, "suspension")
        for _ in range(r["reposo"]):
            s.tripulacion.avanzar(trucos_tiempo.paso_actividad(p, 1.))
            s.turno("", suspendido=True)
        d.update(salud=100, energia=100)
        s.leer(tr("Despiertas de la suspensión. Traje y energía al máximo."))

    filas = [Opcion(s.informe(), lambda: s.leer() if vigente() else None, ayuda=ayuda())]
    if camara and not d.get("reposo"):
        filas.append(Opcion(tr("Entrar en animación suspendida"),
                            dormir, ayuda=tr("Descansas a salvo {n} turnos. La patrulla sigue avanzando. Una vez por sector.").format(n=r["reposo"])))
    for op in _acciones(s):
        texto = tr("{nombre}. Energía, {n}.").format(nombre=op[1], n=op[2])
        filas.append(Opcion(texto, lambda op=op: ejecutar(op), ayuda=op[3]))
    menu = Menu(s.app, tr("Laboratorio de criogénesis") if camara else _titulo(), filas)
    s.app.abrir(menu)


def puerta(s):
    clave = s.clave

    def vigente():
        return (s.vigente() and s in s.app.pila and s.clave == clave and s.mapa[s.pos] == "5" and activo(s))

    def entrar():
        if vigente() and s.app.pila[-1] is s:
            sonidos_orbita.sonar(s.app, "enlace")
            s.d["laboratorio"] = True
            s.visitados.add(5)
            abrir(s, True)

    if not vigente():
        return
    if s.p.cfg["llaves_electronicas"] and not s.d.get("laboratorio"):
        return cerraduras_codigo.abrir(s.p, s.nombre(5), s.mapas[clave]["codigo"], vigente, entrar)
    abrir(s, True)
