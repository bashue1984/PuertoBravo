"""Menús del ordenador y de la central de alojamiento de la costa."""
from . import discos as D, redes_urbanas as R
from .discos import dia
from .formato import euros
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion


def opcion_centro(p):
    sesion = Sesion(p)
    return Opcion(tr("Centro de datos"), sesion.centro,
                  ayuda=tr("Ve a la costa para instalar tu nube y alquilar espacio a los vecinos. Funciona con electricidad, Internet y refrigeración por agua de mar."))


def opcion_archivos(p, aparato, menu_de):
    sesion = Sesion(p, aparato, menu_de)
    return Opcion(tr("Archivos, accesorios y nube"), sesion.archivos,
                  ayuda=tr("Crea notas, usa tus accesorios y copia archivos entre unidades y servicios en línea. Todo se guarda en esta partida."))


class Sesion:
    def __init__(self, p, aparato=None, menu_de=None):
        self.p, self.app, self.j, self.mundo = p, p.app, p.j, p.mundo
        self.aparato, self.menu_de = aparato, menu_de
        self.epoca = R.era(p)

    def vigente(self):
        p = self.p
        if not (self.app.partida is p and p.j is self.j and p.mundo is self.mundo and D.activo(p)
                and R.era(p) == self.epoca and not p.transicion and p.j.salud > 0):
            return False
        if self.menu_de and self.menu_de() not in self.app.pila:
            return False
        if self.aparato == "sobremesa":
            id_casa = p.j.portatil.get("sobremesa", {}).get("casa")
            casa = p.casa_aqui()
            return (casa is not None and casa.id == id_casa and id_casa in p.j.propiedades
                    and not p.alquilada(id_casa) and R.suministro(p, "luz"))
        if self.aparato == "portatil":
            return bool(p.j.portatil.get("modelo"))
        return not p.jus_preso() and not getattr(p, "_combate_interior", None)

    def abrir(self, titulo, filas):
        if not self.vigente():
            return

        def proteger(accion):
            def elegir():
                if self.vigente() and self.app.pila and self.app.pila[-1] is menu:
                    accion()
            return elegir

        def generar():
            opciones = filas()
            for o in opciones:
                if o.accion:
                    o.accion = proteger(o.accion)
            return opciones
        menu = Menu(self.app, titulo, generar)
        self.app.abrir(menu)

    def avisar(self, texto):
        if texto and self.vigente():
            if self.app.pila and isinstance(self.app.pila[-1], Menu):
                self.app.pila[-1].refrescar(False)
            self.p.decir(texto, True)

    def centro(self):
        p = self.p

        def guiar():
            p.fijar_gps(*R.punto(p, "costa"), tr("Centro de datos"), radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

        def alquilar():
            c = D.centro(p)
            if not c.get("alquilar") and D.fallo(p):
                return self.avisar(D.fallo(p))
            c["alquilar"] = not c.get("alquilar")
            if c["alquilar"]:
                c.pop("revision", None)
            self.avisar(tr("Se aceptan nuevos clientes.") if c["alquilar"] else tr("No se admiten más clientes. Se mantienen las reservas pagadas."))

        def filas():
            c = D.centro(p)
            fichas = D.catalogo(p)
            estado = tr("{estado} Carga térmica de {n} bastidores. Refrigeración para {limite}.").format(
                estado=D.fallo(p) or tr("En servicio."), n=c.get("bastidor", 0), limite=tr("sin límite") if p.truco("refrigeracion_infinita") else 2 * c.get("intercambiador", 0))
            datos = tr("{uso} de {total}. Clientes activos, {n}. Ingresos acumulados, {dinero}.").format(
                uso=D.tamano(D.ocupado(p, D.CENTRO)), total=D.tamano(D.capacidad(p)),
                n=len(D.activos(p)), dinero=euros(c.get("ingresos", 0)))
            lista = [
                Opcion(estado, ayuda=tr("Cada intercambiador enfría dos bastidores. Si el calor supera esa capacidad se detienen todos los servidores. La lluvia no elimina el calor del vertido.")),
                Opcion(datos, ayuda=tr("Tus archivos y las reservas de vecinos comparten espacio. Accede a los archivos desde un ordenador de esta localidad.")),
                Opcion(p.situar(*R.punto(p, "costa"), tr("Parcela costera")), guiar,
                       ayuda=tr("Intro marca la parcela en el GPS. Vuelve a este menú al llegar."))]
            if R.alcance(p, "costa"):
                for k, f in fichas.items():
                    if f["tipo"] != "obra" or k == "toma" and c.get("toma"):
                        continue
                    texto = tr("Construir {nombre}, {precio}").format(
                        nombre=tr(f["nombre"]), precio=euros(0 if R.construir_gratis(p) else f["precio"]))
                    if f["kb"]:
                        texto += ", " + D.tamano(f["kb"])
                    lista.append(Opcion(texto, lambda k=k: self.avisar(D.construir(p, k)),
                                        ayuda=tr("Primero la toma marina, luego un intercambiador por cada dos bastidores. Cada obra tarda dos horas salvo con construcción instantánea.")))
            if c.get("bastidor") and "alojar" in fichas:
                f = fichas["alojar"]
                texto = tr("Cerrar nuevas reservas") if c.get("alquilar") else tr("Alquilar {kb} por {precio} cada treinta días").format(
                    kb=D.tamano(f["kb"]), precio=euros(f["precio"]))
                lista.append(Opcion(texto, alquilar, ayuda=tr("Los vecinos comparan ofertas cada treinta días. Las empresas ajenas reservan diez cuentas. Solo cobras por el espacio reservado.")))
            return lista
        self.abrir(tr("Centro de datos"), filas)

    def crear(self, tipo, nota=""):
        p = self.p
        if not self.vigente():
            return
        if tipo == "nota":
            if not nota.strip():
                return self.avisar(tr("La nota está vacía."))
            archivo = dict(nombre=nota[:32], texto=nota, kb=max(1, (len(nota.encode("utf-8")) + 999) // 1000))
        else:
            if not D.comprado(p, tipo):
                return
            lugar = p.lugar_cercano(500)
            descripcion = p.situar(lugar.x, lugar.y, p.nombre_lugar(lugar)) if lugar else p.mundo.nombre
            fecha = tr("Día {dia}, {hora}").format(dia=R.fecha(p), hora=p.hora_txt())
            nombre = tr("Posición GPS") if tipo == "gps" else tr("Fotografía")
            archivo = dict(nombre=nombre + ". " + fecha, texto=descripcion, kb=D.catalogo(p)[tipo]["kb"])
            if tipo == "gps":
                archivo.update(pos=list(p.pos()), mapa=p.mundo.id, epoca=self.epoca)
        self.app.son("portatil_teclear")
        self.avisar(D.guardar(p, self.aparato, archivo))

    def archivos(self):
        p = self.p

        def nota():
            self.app.abrir(EntradaTexto(self.app, tr("Escribe la nota"), lambda t: self.crear("nota", t), maximo=500,
                                        ayuda=tr("Intro guarda la nota en este equipo. Escape la descarta.")))

        def filas():
            lista = [Opcion(tr("Nueva nota"), nota, ayuda=tr("Escribe hasta quinientos caracteres. Podrás leerlos en cualquier copia."))]
            for k, etiqueta, ayuda in [
                ("gps", tr("Guardar posición GPS"), tr("Abre el archivo en esta localidad para marcar la ruta de vuelta.")),
                ("camara", tr("Hacer una fotografía del entorno"), tr("La imagen conserva la descripción del lugar más cercano."))]:
                if D.comprado(p, k) and k in D.catalogo(p):
                    lista.append(Opcion(etiqueta, lambda k=k: self.crear(k), ayuda=ayuda))
            lista.append(Opcion(tr("Suscripciones de almacenamiento"), self.planes,
                                ayuda=tr("Compara empresas, contrata espacio o cancela una renovación. Las cuotas salen del dinero que llevas.")))
            for k, (nombre, total, velocidad) in D.unidades(p, self.aparato).items():
                texto = tr("{nombre}. {uso} de {total}. {velocidad} kbps").format(
                    nombre=nombre, uso=D.tamano(D.ocupado(p, k)), total=D.tamano(total), velocidad=velocidad)
                lista.append(Opcion(texto, lambda k=k: self.unidad(k),
                                    ayuda=tr("Intro muestra los archivos. Las unidades externas se venden en las tiendas de informática.")))
            return lista
        self.abrir(tr("Archivos, accesorios y nube"), filas)

    def planes(self):
        p = self.p

        def renovar(v):
            v["renovar"] = not v.get("renovar")
            self.avisar(tr("Renovación automática activada.") if v["renovar"] else tr("Renovación cancelada. Conservas el acceso hasta el vencimiento."))

        def filas():
            lista = []
            for clave, v in D.cuenta(p).get("volumenes", {}).items():
                if "plan" not in v or v["hasta"] <= R.fecha(p):
                    continue
                accion = tr("Cancelar renovación") if v["renovar"] else tr("Activar renovación")
                texto = tr("{accion}. {nombre}, vence el día {dia}, {precio}").format(
                    accion=accion, nombre=tr(v["plan"]["nombre"]), dia=v["hasta"], precio=euros(v["plan"]["precio"]))
                lista.append(Opcion(texto, lambda v=v: renovar(v),
                                    ayuda=tr("Al vencer sin renovar, tus copias siguen disponibles para descargar. Para cambiar de tarifa espera a que venza.")))
            for k, f in D.catalogo(p).items():
                if f["tipo"] == "nube":
                    vecinos = sum(1 for c in D.cuenta(p).get("clientes", {}).values()
                                  if c["plan"] == k and c["hasta"] > R.fecha(p))
                    texto = tr("{nombre}. {kb}, {velocidad} kbps. {precio} cada treinta días").format(
                        nombre=tr(f["nombre"]), kb=D.tamano(f["kb"] or None), velocidad=f["kbps"], precio=euros(D.precio_plan(p, f)))
                    if vecinos:
                        texto += tr(". Vecinos con este plan, {n}").format(n=vecinos)
                    lista.append(Opcion(texto, lambda k=k: self.avisar(D.contratar(p, k)),
                                        ayuda=tr("Intro paga el primer período y activa la renovación automática. Puedes tener un plan por empresa. La velocidad también depende de tu conexión.")))
            return lista
        self.abrir(tr("Suscripciones de almacenamiento"), filas)

    def unidad(self, clave):
        p = self.p
        if D.acceso(p, clave):
            return self.avisar(D.acceso(p, clave))

        def filas():
            lista = [Opcion(tr("{nombre}, {kb}").format(nombre=a["nombre"], kb=D.tamano(a["kb"])),
                            lambda n=n: self.archivo(clave, n), ayuda=tr("Intro para leer, copiar o borrar este archivo."))
                     for n, a in D.ficheros(p, clave).items()]
            return lista or [Opcion(tr("Unidad vacía"), ayuda=tr("Crea un archivo en el disco interno y elige copiarlo aquí."))]
        self.abrir(D.unidades(p, self.aparato)[clave][0], filas)

    def archivo(self, clave, numero):
        p = self.p
        a = D.ficheros(p, clave)[numero]

        def leer():
            self.avisar(D.acceso(p, clave) or a["texto"])

        def marcar():
            if D.acceso(p, clave):
                return self.avisar(D.acceso(p, clave))
            if self.mundo.id != a["mapa"] or self.epoca != a["epoca"]:
                return self.avisar(tr("Esta posición pertenece a otro mapa o época."))
            p.fijar_gps(*a["pos"], a["nombre"])
            p.repetir_gps_suave()

        def eliminar():
            if D.acceso(p, clave):
                return self.avisar(D.acceso(p, clave))
            D.ficheros(p, clave).pop(numero, None)
            for _ in range(2):
                self.app.cerrar(self.app.pila[-1])
            self.avisar(tr("Copia borrada."))

        def confirmar():
            self.abrir(a["nombre"], lambda: [Opcion(tr("Confirmar borrado"), eliminar,
                                                     ayuda=tr("Borra solo esta copia. Escape cancela."))])

        def filas():
            lista = [Opcion(tr("Leer archivo"), leer, ayuda=tr("Escucha el contenido o la descripción."))]
            if "pos" in a:
                lista.append(Opcion(tr("Marcar posición en el GPS"), marcar, ayuda=tr("Traza la ruta al lugar guardado.")))
            for destino, (nombre, _, _) in D.unidades(p, self.aparato).items():
                if destino == clave:
                    continue
                motivo, segundos = D.cotizar(p, self.aparato, clave, numero, destino)
                tiempo = motivo or (tr("un segundo") if segundos == 1 else tr("{segundos} segundos").format(segundos=segundos))
                texto = tr("Copiar a {nombre}. {tiempo}").format(nombre=nombre, tiempo=tiempo)
                lista.append(Opcion(texto, lambda d=destino: self.avisar(
                    D.copiar(p, self.aparato, clave, numero, d, self.vigente)),
                    ayuda=tr("Intro avanza el reloj del juego y copia el archivo. Se conserva el original.")))
            lista.append(Opcion(tr("Borrar esta copia"), confirmar, ayuda=tr("Pide confirmación. Las demás copias no se borran.")))
            return lista
        self.abrir(a["nombre"], filas)
