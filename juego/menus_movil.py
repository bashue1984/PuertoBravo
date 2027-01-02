"""El móvil y el portátil: sus grupos y su orden, y el menú de viaje.

Sale de juego/menus_juego.py (issue 102, 1.8.5). menus_juego lo vuelve a importar: todo se llama como antes."""
from .i18n import tr
from . import acceso_transporte, estacionamiento, alianza_alienigena
import math
from .menus import Menu, Opcion
from . import epocas as _ep, otras_epocas, seleccion_robo, mision_al_entrar
from . import portatil as _pt
from . import trabajo_campo, servicios_urbanos, menus_fauna, festival, inventario as inv
from . import cartelera_artes
from . import justicia_entrega, contactos_vivos as CV, autobus_fuga
from . import menus_extra as mx
from . import encuentros
from . import menus_infancia_diario as expediente
from . import enlace_personaje, menus_civicos, menus_espiritu, espiritu_estado, visitas_amistad
from . import antiguo_dueno, decisiones_pendientes, menus_campo, menus_clasificaciones, menus_cocina_negocios, menus_gestion_locales, menus_grupo, movil_apartados, perfil_juego, vida_honrada


GRUPOS_MOVIL = ("ahora", "moverse", "tu", "gente", "calle", "ciudad", "final")


def _prefijos_movil():
    """Por temas, cómo empieza cada opción del móvil, en el orden en que van (1.8.4, issue 85). Son los textos enteros con
    que se escriben las opciones, y de cada uno vale lo que va antes del primer hueco: así se reconocen igual en cualquier
    idioma, aunque cambie lo que dicen detrás (Agenda: 1 cosa hoy)."""
    temas = {
        "ahora": (tr("Objetivo actual"), tr("Volver al objetivo: marcarlo en el GPS y en el radar"), tr("Llamar al 112, emergencias"), tr("Misiones disponibles"),
                  tr("Decisiones pendientes"), tr("Diario: lo que ha pasado y repetir misiones"), tr("Agenda: {r}"), tr("Abandonar la misión en curso")),
        "moverse": (tr("Lugares y GPS"), tr("Explorar el mapa con el cursor"), tr("Marcadores personales"), tr("Exploración: "), tr("Dónde está mi vehículo"),
                    tr("Mis vehículos"), estacionamiento.titulo(), tr("Servicios: vehículo, chófer, guardaespaldas, ambulancia y taxi"), tr("Pedir comida a domicilio")),
        "tu": (tr("Inventario"), tr("El campo: granja, cultivos, ganado, caza y pesca"), tr("Propiedades"), tr("Tu perro. "), tr("Habilidades y logros"), tr("Sustancias y mercancía")),
        "gente": (tr("Vida social: relaciones"), tr("Vida sentimental: conocer a alguien, citas, compromiso y boda"), tr("Brava Cita, la aplicación de citas"),
                  tr("Tus conocidos: {len}"), tr("El Muelle, la red social: {n} seguidores")),
        "calle": (tr("Tu carrera: vida honrada y vida delictiva"), tr("Encargos y oficios"), tr("Vida, reputación y consecuencias"), tr("Territorios: guerras de barrio")),
        "ciudad": (tr("Política municipal: "), tr("Barrios"), tr("El agua: {kilos} sacados. Bolsa de basura: {n} de {max}"), tr("Lotería. "),
                   tr("Acrobacias, medallas y buceo"), tr("Clasificaciones")),
        "final": (tr("Jugar con amigos"), tr("Estadísticas")),
    }
    return {g: tuple(t.split("{")[0].strip() for t in lista) for g, lista in temas.items()}


def _grupo_movil(ops, grupo):
    """Apunta el tema de las opciones que un módulo añade al móvil, para las que no se reconocen por su texto."""
    for o in ops:
        o.grupo_movil = grupo
    return ops


def ordenar_movil(lista):
    """El móvil, por temas (1.8.4, issue 85): lo de ahora (objetivo, misiones, agenda), moverse (lugares, GPS, vehículos),
    tú (inventario, propiedades, tu cuerpo y tu cabeza), tu gente, el trabajo y la calle, la ciudad y, al final, jugar con
    amigos y las estadísticas. Cada opción va a su tema por el principio de su texto o por el módulo que la añade; la que
    no se reconoce, al final de la ciudad. Dentro de cada tema, en el orden de los prefijos."""
    pref = _prefijos_movil()

    def clave(par):
        k, o = par
        try:
            t = str(o.texto)
        except Exception:
            t = ""
        for g, lista_g in pref.items():
            for n, x in enumerate(lista_g):
                if len(x) >= 3 and t.startswith(x):
                    o.tema_movil = g                 # su categoría, para el móvil por categorías (por_categorias)
                    return (GRUPOS_MOVIL.index(g), n, k)
        g = getattr(o, "grupo_movil", None) or "ciudad"
        o.tema_movil = g
        return (GRUPOS_MOVIL.index(g), 99, k)
    return [o for _, o in sorted(enumerate(lista), key=clave)]


def _por_localidad(p, obtener, fila, destacar=None):
    """Un solo Intro abre todas las misiones de una localidad, juntas por punto de partida."""
    app = p.app

    def mapa(lugar):
        return lugar.mapa if lugar is not None and lugar.mapa in p.mapas else None

    def nombre(mid):
        return p.mapas[mid].nombre if mid is not None else tr("Localidad no disponible")

    def grupos(misiones):
        sitios = {}
        for m in misiones:
            l = p.lugares.get(m.get("lugar"))
            if destacar and destacar(p, m, l):
                continue
            sitios.setdefault(mapa(l), []).append((m, l))
        if sitios:
            sitios.setdefault(p.mundo.id, [])
        return sitios

    def abrir(mid):
        def opciones():
            sitios = grupos(obtener()[0])
            pares = sitios.get(mid, ())
            orden = sorted(pares, key=lambda par: (par[1].nombre.casefold(), par[1].id) if par[1] else ("", ""))
            lista = []
            for m, l in orden:
                op = fila(m, l)
                op.mision, op.lugar = m, l
                lista.append(op)
            aviso = tr("No hay misiones en esta localidad.")
            return lista or [Opcion(aviso, lambda: app.decir(aviso, True),
                                    ayuda=tr("Vuelve atrás para consultar otra localidad."))]
        app.abrir(Menu(app, nombre(mid), opciones, intro=tr("Misiones ordenadas por lugar de inicio. Pulsa F1 para oír qué hace Intro.")))

    misiones, otras = obtener()
    sitios = grupos(misiones)
    lista = []
    for mid in sorted(sitios, key=lambda x: (x != p.mundo.id, nombre(x).casefold(), x or "")):
        etiqueta = tr("{nombre}. Misiones: {n}.").format(nombre=nombre(mid), n=len(sitios[mid]))
        op = Opcion(etiqueta, lambda mid=mid: abrir(mid), ayuda=tr("Intro abre todas las misiones de esta localidad, juntas por lugar de inicio."))
        op.localidad = mid
        lista.append(op)
    # Las ofertas aplazadas se muestran en Invitaciones, antes de las localidades.
    return lista, otras


MODOS_CATEGORIAS = ("lista", "categorias", "categorias_ahora", "dos_partes")


def _nombres_categorias():
    """El nombre de cada categoría del móvil, con lo que tiene, para que se sepa qué hay dentro sin abrirla."""
    return {"ahora": tr("Lo de ahora: objetivo, misiones, emergencias y agenda"),
            "moverse": tr("Moverte: lugares, GPS, vehículos y servicios"),
            "tu": tr("Tú: inventario, propiedades, el campo, tu cuerpo y tu casa"),
            "gente": tr("Tu gente: vida social, pareja, familia y conocidos"),
            "calle": tr("Trabajo y calle: tu carrera, encargos, consecuencias y territorios"),
            "ciudad": tr("La ciudad: barrios, política, lotería y lo demás"),
            "final": tr("Jugar con amigos, estadísticas y trucos")}


def modo_categorias(p):
    v = p.cfg["movil_categorias"]
    return v if v in MODOS_CATEGORIAS else "lista"


def por_categorias(p, construir, menu_de):
    """El móvil o el portátil por categorías (opción «El móvil, por categorías», issue 254). `construir` da la lista de
    siempre, con las aplicaciones ya en su tema (ordenar_movil); lo que no es una aplicación (las llamadas y avisos de
    arriba, «Aplicaciones de tus aparatos» al final) se queda suelto donde estaba. Con «categorias_ahora», lo de ahora
    (objetivo, misiones, el 112, la agenda) va suelto arriba. Con «dos_partes» solo hay dos: lo tuyo y lo demás (movil_apartados.py). Cada categoría es un submenú; Escape vuelve a las categorías."""
    modo = modo_categorias(p)
    lista = construir()
    if modo == "lista":
        return lista
    app = p.app
    nombres, grupos = _nombres_categorias(), GRUPOS_MOVIL
    if modo == "dos_partes":
        nombres, grupos = movil_apartados.nombres(), movil_apartados.PARTES

    def partir(lista):
        arriba, abajo, temas = [], [], {g: [] for g in grupos}
        for o in lista:
            g = getattr(o, "tema_movil", None)
            if g in GRUPOS_MOVIL and modo == "dos_partes":
                g = movil_apartados.parte(p, o)
            if g not in temas:
                (abajo if any(temas.values()) else arriba).append(o)
            elif modo == "categorias_ahora" and g == "ahora":
                arriba.append(o)
            else:
                temas[g].append(o)
        return arriba, abajo, temas

    def abrir(g):
        sub = None

        def envolver(o):
            hacer = o.accion
            if not callable(hacer) or getattr(o, "_en_categoria", False):
                return o
            o._en_categoria = True

            def f():
                hacer()
                if menu_de() not in app.pila and sub in app.pila:          # la opción ha cerrado el móvil (el 112, el GPS): la categoría también
                    app.cerrar(sub)
            o.accion = f
            return o

        def ops():
            return [envolver(o) for o in partir(construir())[2][g]]
        sub = Menu(app, lambda: nombres[g], ops)
        app.abrir(sub)

    arriba, abajo, temas = partir(lista)

    def nombre(g):
        n = len(temas[g])
        return (tr("{categoria}. 1 aplicación") if n == 1 else tr("{categoria}. {n} aplicaciones")).format(categoria=nombres[g], n=n)
    cats = [Opcion(nombre(g), lambda g=g: abrir(g),
                   ayuda=tr("Una categoría del móvil: Intro la abre, con sus aplicaciones. Escape vuelve a las categorías. Cómo se ordena el móvil, en Opciones, El móvil y el portátil."))
            for g in grupos if temas[g]]
    return arriba + cats + abajo


def movil(p, aparato="movil", enchufe=None):
    """El móvil (M) o el portátil (Mayúsculas M, aparato="portatil"): las mismas aplicaciones, cada una en el aparato que
    elige el jugador (portatil.py, 1.8.4). Lo que se añada aquí o en el opciones_movil de un módulo entra solo en los dos."""
    if espiritu_estado.observador(p):
        return menus_espiritu.movil_observador(p)
    from .menus_juego import lista_lugares, menu_acrobacias, menu_agua  # sigue allí, o se importa allí (issue 102)
    app = p.app
    j = p.j
    if aparato == "movil" and p.sis.movil.sin_bateria():
        return p.decir(p.sis.movil.sin_bateria_txt(), True)      # sin batería no enciende (movil_vivo.py)

    def cerrar_misiones():
        # Conserva la pantalla desde la que se abrió el móvil, incluso en prisión.
        if app.partida is not p or menu not in app.pila:
            return False
        i = app.pila.index(menu)
        pendientes = app.pila[i:]
        if not i or any(not isinstance(x, Menu) for x in pendientes):
            return False
        for x in reversed(pendientes):
            if not app.pila or app.pila[-1] is not x:
                return False
            app.cerrar(x)
        app.teclas.clear()
        return app.partida is p and len(app.pila) == i

    def volver_al_objetivo(mision=None):
        if mision is not None and p.mision is not mision:
            app.decir(tr("No tienes ninguna misión en curso.") if not p.mision else
                      tr("La misión de esa entrada ya no está en curso. Vuelve a abrir Misiones disponibles para ver las actuales."), True)
            return
        if not p.mision and not p.trabajo:
            app.decir(tr("No tienes ninguna misión en curso."), True)
            return
        if cerrar_misiones():
            p.enfocar_objetivo()
            seleccion_robo.marcar_ruta(p, p.gps)

    def misiones():
        def en_curso(ms):
            return Opcion(lambda: tr('En curso: {titulo}. {v}').format(titulo=ms["def"]["titulo"], v=p.objetivo_posicion_txt() or tr('Pulsa Intro para oír qué toca ahora.')),
                          lambda: volver_al_objetivo(ms),
                          ayuda=tr("Es la misión que estás haciendo. Intro vuelve a su objetivo de ahora: lo marca en el GPS, dejando cualquier desvío, y si está cerca lo deja elegido en el radar. "
                                   "Fuera del móvil se hace con Mayúsculas O."))

        def obtener():
            disponibles, otras = _ep.filtrar_misiones(p, p.misiones_disponibles())
            if p.mision:
                activa = p.mision["def"]
                disponibles = [activa] + [m for m in disponibles if m["id"] != activa.get("id")]
            return disponibles, otras

        def fila(m, l, aplazada=False):
            if p.mision and p.mision["def"] is m:
                return en_curso(p.mision)

            def sitio_vigente():
                return (l is not None and l.mapa in p.mapas and p.mapas[l.mapa].lugares.get(l.id) is l
                        and p.lugares.get(m.get("lugar")) is l)

            aviso = tr("Esta misión ya no está disponible. Vuelve a abrir la lista.")
            if not sitio_vigente():
                return Opcion(f"{m['titulo']}. {aviso}", lambda: app.decir(aviso, True))
            donde = p.situar(l.x, l.y, l.nombre) if l.mapa == p.mundo.id else p.nombre_lugar(l)

            def elegir():
                if (not sitio_vigente() or not any(x is m for x in obtener()[0])
                        or (aplazada and (not app.pila or app.pila[-1] is not invitaciones_menu or not mision_al_entrar.aplazada(p, m, l)))
                        or (p.mision and p.mision["def"].get("id") == m["id"])):
                    return app.decir(aviso, True)
                if aplazada:
                    if p.mision:
                        app.son("error")
                        return app.decir(tr("Termina o abandona antes la misión que tienes en curso."), True)
                    if not _ep.comprobar_destino(p, l):
                        return
                    if (menu in app.pila and app.pila.index(menu) > 0 and app.pila[app.pila.index(menu)-1] is p
                            and p.mundo.id == l.mapa and not p.interior and not p.transicion and not p.jus_preso()
                            and p.lugar_al_alcance() is l):
                        if j.veh and abs(j.veh.vel) > 2:
                            return app.decir(tr("Detén el vehículo primero."), True)
                        if cerrar_misiones():
                            p.empezar_mision_aqui(m, l)
                        return
                if m.get("explicacion"):
                    return p.explicacion(m)
                if m.get("tutorial") and m["id"] != "tut01":
                    if p.mision:
                        app.son("error")
                        return app.decir(tr("Termina o abandona antes la misión que tienes en curso."), True)
                    if cerrar_misiones():
                        p.iniciar_mision(m)
                elif cerrar_misiones():
                    # Si el GPS deniega el viaje o no encuentra conexión, conserva el encargo de la ruta anterior.
                    anterior = p.gps
                    p.gps_a_lugar(l, elegido=True)
                    if p.gps is not None and p.gps is not anterior:
                        p.mision_marcada = m["id"]

            if m.get("explicacion"):
                texto = tr("Explicación: {titulo}. {txt}").format(titulo=m["titulo"], txt=p.txt(m["resumen"], m))
                ayuda = tr("Pulsa Intro para leerla ahora. No es una misión: no hay que ir a ningún sitio ni hacer nada. Al llegar al final cuenta como hecha.")
            elif m.get("tutorial") and m["id"] != "tut01":
                texto = tr("Tutorial: {titulo}. {txt} {mision_vehiculo_txt}").format(titulo=m["titulo"], txt=p.txt(m["resumen"], m), mision_vehiculo_txt=p.mision_vehiculo_txt(m)).rstrip()
                ayuda = tr("Pulsa Intro para empezarlo ahora, estés donde estés. Si estás lejos de donde se hace, el tutorial te lleva allí él mismo.")
            else:
                texto = f"{m['titulo']}. {p.txt(m['resumen'], m)} {p.mision_vehiculo_txt(m)}".strip()
                ayuda = tr("Pulsa Intro para marcar el lugar en el GPS.")
            if aplazada:
                texto = tr("Aplazada: {texto}").format(texto=texto)
                ayuda = tr("Intro retoma la misión si estás en la puerta. Desde otro sitio marca la ruta. Al llegar, pulsa Intro para empezarla.")
            return Opcion(f"{texto} {donde}", elegir, ayuda=ayuda)

        def invitaciones():
            lista = autobus_fuga.opciones_movil(p, lambda: invitaciones_menu, cerrar_misiones, invitaciones=True)
            def no_disponible():
                app.decir(tr("La invitación sigue disponible. No puedes viajar ahora."), True)
            if not lista and autobus_fuga.viaje_conocido(p):
                lista.append(Opcion(tr("Autobús a La Gaviota"), no_disponible))
            alianza = alianza_alienigena.estado(p)
            aurora = alianza.get("aurora") or {}
            if aurora.get("ofrecido") or aurora.get("aterrizaje"):
                hogar = alianza_alienigena.hogar_aurora
                viaje = hogar.opciones(p, alianza)
                if not viaje:
                    nombre = tr("Aurora, mundo natal") if hogar.liberada(alianza) else tr("Recuperar Aurora")
                    viaje = [Opcion(nombre, no_disponible)]
                lista.extend(viaje)
            vistos = set()
            for m in obtener()[0]:
                l = p.lugares.get(m.get("lugar"))
                if m["id"] not in vistos and mision_al_entrar.aplazada(p, m, l):
                    op = fila(m, l, aplazada=True)
                    op.mision, op.lugar = m, l
                    lista.append(op)
                    vistos.add(m["id"])
            return lista

        invitaciones_menu = None

        def abrir_invitaciones():
            nonlocal invitaciones_menu
            if app.pila and app.pila[-1] is disponibles_menu and p is app.partida:
                invitaciones_menu = Menu(app, tr("Invitaciones"), lambda: invitaciones() or [
                    Opcion(tr("Volver"), lambda: app.cerrar(invitaciones_menu))])
                app.abrir(invitaciones_menu)

        def ops():
            def aplazada(p, m, l):
                nonlocal hay_invitaciones
                destacada = mision_al_entrar.aplazada(p, m, l)
                hay_invitaciones |= destacada
                return destacada

            aurora = alianza_alienigena.estado(p).get("aurora") or {}
            hay_invitaciones = bool(autobus_fuga.viaje_conocido(p) or aurora.get("ofrecido") or aurora.get("aterrizaje"))
            lista, otras = _por_localidad(p, obtener, fila, destacar=aplazada)
            if hay_invitaciones:
                lista.insert(0, Opcion(tr("Invitaciones"), abrir_invitaciones,
                                       ayuda=tr("Aquí se guardan los viajes que te han ofrecido y las misiones aplazadas.")))
            if p.mision:
                lista.append(en_curso(p.mision))
            if not lista:
                lista.append(Opcion(tr("No hay misiones disponibles ahora mismo"), lambda: app.decir(tr("No tienes ninguna misión en curso."), True),
                                    ayuda=tr("Ahora mismo no te espera ninguna misión. Vuelve a mirar más adelante.")))
            if otras:
                lista.append(Opcion(_ep.otras_epocas_txt(p, otras), ayuda=tr("Las misiones de otra época se ven cuando estás en ella. Se cambia en Opciones, Las épocas.")))
            return lista
        disponibles_menu = Menu(app, tr("Misiones disponibles"), ops, intro=tr("Primero las invitaciones y después las ciudades, empezando por la tuya. Pulsa Intro para abrir un grupo."))
        app.abrir(disponibles_menu)

    def abandonar():
        app.cerrar(menu)
        p.abandonar_mision()

    def taxi():
        if p.sis.mundo_vida.huelga_transporte():                 # huelga de transporte (mundo_vida.py, 1.8.6)
            app.son("error")
            return app.decir(tr("Hoy hay huelga de transporte: no hay taxis."), True)
        if j.estrellas and not acceso_transporte.sede_local(p, "taxi"):
            app.son("error")
            app.decir(tr("Ningún taxista te recoge mientras te busca la policía."), True)
            return
        if p.mision:
            app.son("error")
            app.decir(tr("Durante una misión tienes que llegar por tus medios."), True)
            return
        app.cerrar(menu)
        menu_viaje(p)

    def propiedades():
        ops = []
        for pid in j.propiedades:
            l = p.lugares.get(pid)
            if not l:
                continue
            if l.tipo == "negocio":
                ops.append(Opcion(tr('{nombre_lugar}: negocio, {get} euros al día').format(nombre_lugar=(p.nombre_lugar(l)), get=(l.get('ingresos', 0))),
                                  lambda l=l: antiguo_dueno.ir_con_gps(p, l),
                                  ayuda=tr("Lo que te da este negocio cada medianoche, según cómo lo cobres. Para gestionarlo, ve al negocio: Intro lo marca en el GPS.")))
            elif l.tipo != "casa":
                ops.append(Opcion(p.nombre_lugar(l), lambda l=l: antiguo_dueno.ir_con_gps(p, l),
                                  ayuda=tr("Tienes el título de este lugar. Pulsa Intro para marcarlo en el GPS.")))
            else:
                g = j.garajes.get(pid, [])
                ops.append(Opcion(tr('{nombre_lugar}: casa, {len} de {get} vehículos en el garaje').format(nombre_lugar=(p.nombre_lugar(l)), len=(len(g)), get=(l.get('garaje', 0))),
                                  lambda l=l: antiguo_dueno.ir_con_gps(p, l),
                                  ayuda=tr("Una casa tuya y cuántos vehículos tienes en su garaje. Allí puedes guardar la partida, descansar y meter o sacar vehículos. Intro la marca en el GPS.")))
        ops += antiguo_dueno.opciones_movil(p, tr("Un local que has tomado sin comprarlo. Para llevarlo, ve a él."))      # los locales que has tomado (issue 55) y su antiguo dueño (1.8.3)
        ops += p.sis.locales_perdidos.opciones_movil()           # los que te han quitado, y cómo recuperarlos (locales_perdidos.py)
        for b in j.barcos:
            e = p.lug(b.get("en"))
            ops.append(Opcion(tr('Barco {get}, amarrado en {v}').format(get=(b.get('nombre', b['modelo'])), v=(p.nombre_lugar(e) if e else tr('puerto'))), lambda b=b: p.sis.aspecto_vehiculos.menu_barco(b), ayuda=tr("Uno de tus barcos y el sitio donde está amarrado. Intro dice cómo es por fuera, y ahí puedes escribir tu propia descripción.")))
        for t in p.imperio_resumen():                            # los negocios del crimen (imperio.py)
            ops.append(Opcion(t, ayuda=tr("Un negocio del crimen tuyo y cómo va. Para gestionarlo, ve allí.")))
        ops.append(Opcion(tr('Cuenta del banco: {banco} euros').format(banco=(j.banco)), ayuda=tr("El dinero que tienes en el banco, aparte del que llevas encima. Se ingresa y se saca en los bancos.")))
        if p.negocios_tuyos():
            ops.insert(0, Opcion(lambda: tr('Cómo cobras tus negocios: {cobro_txt}').format(cobro_txt=(p.cobro_txt())), p.cambiar_cobro,
                                 ayuda=tr("Intro cambia entre las tres formas: que te lo traigan en mano cada medianoche, que te lo ingresen en el banco, o ir tú a recogerlo a cada negocio, con un diez por ciento más.")))
        app.abrir(Menu(app, tr("Tus propiedades"), ops))

    def estadisticas():
        s = j.stats
        h, mi = int(s["tiempo"] // 3600), int(s["tiempo"] % 3600 // 60)
        total = len(p.datos["misiones"])
        ops = [tr('Misiones completadas: {len} de {total}').format(len=(len(p.completadas)), total=(total)), tr('Dinero: {dinero} euros. Ganado en total: {dinero_ganado}').format(dinero=(j.dinero), dinero_ganado=(s['dinero_ganado'])),
               tr('Tiempo jugado: {h} horas y {mi} minutos. Día {dia}').format(h=(h), mi=(mi), dia=(p.dia)), tr('Lugares visitados: {len} de {len2}').format(len=(len(j.visitados)), len2=(sum(1 for l in p.lugares.values() if p.mapas[l.mapa].tipo != "recinto"))),
               tr('Barrios y localidades visitados: {len} de {sum}').format(len=(len(j.barrios_vistos)), sum=(sum(len(m.barrios) for m in p.mapas.values() if m.tipo != "recinto"))),
               tr('Objetos de colección: {len} de {total_casetes}').format(len=(len(j.casetes)), total_casetes=(p.total_casetes())),
               tr('Peces pescados: {get}. Servicios de trabajo: {get2}').format(get=(s.get('peces', 0)), get2=(s.get('servicios', 0))),
               tr('Vehículos robados: {vehiculos_robados}. Vendidos al desguace: {vendidos}').format(vehiculos_robados=(s['vehiculos_robados']), vendidos=(s['vendidos'])), tr('Enemigos abatidos: {enemigos}').format(enemigos=(s['enemigos'])),
               tr('Carreras de taxi: {carreras_taxi}. Pizzas entregadas: {pizzas}').format(carreras_taxi=(s['carreras_taxi']), pizzas=(s['pizzas'])), tr('Carreras callejeras ganadas: {len} de {len2}').format(len=(len(s['carreras'])), len2=(len(p.datos['carreras']))),
               tr('Distancia a pie: {int} metros. Al volante: {int2} kilómetros').format(int=(int(s['metros_pie'])), int2=(int(s['metros_coche'] / 1000))),
               tr('Veces en el hospital: {muertes}. Detenciones: {detenciones}').format(muertes=(s['muertes']), detenciones=(s['detenciones']))]
        app.abrir(Menu(app, tr("Estadísticas"), [Opcion(t, ayuda=tr("Un dato de tu partida, que se va poniendo al día mientras juegas. Intro lo vuelve a leer.")) for t in ops]))

    def barrios():
        ops = [Opcion(f"{b['nombre']}{'' if m.nombre == b['nombre'] else ', ' + m.nombre}{'' if b['id'] in j.barrios_vistos else tr(', sin visitar')}. {p.barrio_desc(b, m)}",
                      ayuda=tr("Un barrio o una localidad, y cómo es. Los que todavía no has pisado dicen sin visitar."))
               for m in p.mapas.values() if m.tipo != "recinto" for b in m.barrios]
        app.abrir(Menu(app, tr("Barrios y localidades"), ops))

    def inventario():
        inv.abrir(p)

    def diario():
        """Historia, decisiones y repetición por localidad y lugar de inicio."""
        por_id = {m["id"]: m for m in p.datos["misiones"]}

        def repetir(m):
            def f():
                if p.mision:
                    app.son("error")
                    app.decir(tr("Termina o abandona antes la misión que tienes en curso."), True)
                    return
                l = p.lugares.get(m.get("lugar"))
                if l is None or l.mapa not in p.mapas:
                    app.son("error")
                    app.decir(tr("Esa misión es de un mod que ahora no está cargado."), True)
                    return

                def si():
                    if p.mision or not any(x is m for x in hechas()[0]) or not cerrar_misiones():
                        return
                    p.llevarte_a(l.mapa, l.x, l.y)                 # tu vehículo va contigo y queda aparcado a tu lado
                    p.iniciar_mision(m, repeticion=True)
                saltada = m["id"] in p.saltadas                    # te la saltaste: hacerla ahora sí paga lo pendiente (foro 1121)
                app.abrir(Menu(app, (tr('¿Hacer {titulo}, que te saltaste? Te lleva al lugar donde empieza. Si la acabas, cobras la recompensa pendiente') if saltada
                                     else tr('¿Repetir {titulo}? Te lleva al lugar donde empieza. No cuenta ni da recompensa')).format(titulo=(m['titulo'])),
                               [Opcion(tr("Sí, repetirla"), si, ayuda=tr("Te lleva al sitio donde empieza la misión, con tu vehículo al lado, y empieza al momento. No da recompensa ni cambia la historia.")),
                                Opcion(tr("No"), lambda: app.cerrar())]))
            return f

        def hechas():
            completadas = [por_id[i] for i in reversed(p.completadas) if i in por_id and not (por_id[i].get("adultos") and not app.cfg["adultos"])]
            return _ep.filtrar_misiones(p, completadas)

        def fila(m, l):
            nota = tr(", saltada") if m["id"] in p.saltadas else ""
            donde = p.nombre_lugar(l) if l and l.mapa in p.mapas else tr("Localidad no disponible")
            return Opcion(f"{m['titulo']}{nota}. {donde}. {p.txt(m.get('resumen', ''), m)}", repetir(m),
                          ayuda=tr("Intro para jugar esta misión que te saltaste. Si la acabas, cobras la recompensa que quedó pendiente; la historia no cambia.") if nota
                          else tr("Intro para volver a jugar esta misión. Repetirla no da recompensa ni cambia la historia."))

        def ops_d():
            lista, otras = _por_localidad(p, hechas, fila)
            lista.append(Opcion(p.resumen_historia, ayuda=tr("Por dónde vas en la historia y las decisiones que has tomado.")))
            for clave, valor in p.decisiones.items():
                if isinstance(valor, dict) and valor.get("texto"):
                    renta = int(valor.get("renta", 0))
                    lista.append(Opcion(tr('Decisión: {texto}').format(texto=(valor['texto'])) + (tr('. Te deja {renta} euros cada medianoche').format(renta=(renta)) if renta > 0 else tr('. Te cuesta {v} euros cada medianoche').format(v=(-renta)) if renta < 0 else ""),
                                        ayuda=tr("Algo que decidiste en la historia y, si es el caso, lo que te sigue dando o costando cada medianoche.")))
            if otras:
                lista.append(Opcion(_ep.otras_epocas_txt(p, otras), ayuda=tr("Las misiones de otra época se ven cuando estás en ella. Se cambia en Opciones, Las épocas.")))
            return lista
        app.abrir(Menu(app, tr('Diario. {len} misiones hechas').format(len=len(p.completadas)), ops_d, intro=tr("Elige una localidad para repetir una misión. Después de las localidades están el resumen y tus decisiones.")))

    def ops():
        lista = [Opcion(tr("Objetivo actual"), lambda: app.decir(p.objetivo_txt(), True), ayuda=tr("Dice qué tienes que hacer ahora en la misión o el trabajo en curso, o qué misión te espera si no tienes ninguna.")),
                 Opcion(tr("Llamar al 112, emergencias"), lambda: (app.cerrar(menu), p.llamar_112()),
                        ayuda=tr("Si alguien te sigue o te está atacando, viene una patrulla o avisan a la más cercana. Si ya ha pasado, lo cuentas y toman nota. "
                              "Para que te curen, la ambulancia está en Servicios.")),
                 *decisiones_pendientes.opciones_movil(p),
                 *p.sis.avisos.opciones_movil(Opcion),                  # qué puedo hacer ahora, el parte de la noche y buscar en lo dicho (avisos_juego.py, 1.8.5)
                 Opcion(tr("Policía: denuncias y entrega voluntaria"), lambda: justicia_entrega.menu(p, cerrar_origen=lambda: app.cerrar(menu)),
                        ayuda=tr("Consulta o presenta denuncias y, si te buscan, solicita confesar y rehabilitarte ante un agente disponible. Las sospechas no son condenas y entregarte no borra las multas, la custodia ni los antecedentes. Solo en partidas locales.")),
                 *movil_apartados.negocios(p, menus_gestion_locales.opciones_movil(p)),              # la gestión de stock: políticas, caja común y almacenes (gestion_locales.py)
                 *movil_apartados.negocios(p, menus_cocina_negocios.opciones_movil(p)), *movil_apartados.mias(p.sis.encargos_comida.opciones_movil(Opcion)),      # las cocinas de tus negocios y los encargos de comida
                 *movil_apartados.negocios(p, p.sis.clientela.opciones_movil(Opcion)),               # los avisos de tu plantilla y cómo fue ayer en tus negocios (clientela.py, 1.8.6)
                 *movil_apartados.mias(p.sis.desgaste.opciones_movil(Opcion)),                # las casas y negocios con una avería por arreglar (desgaste.py)
                 *movil_apartados.negocios(p, p.sis.llamar_encargado.opciones_movil(Opcion)),        # llamar a tus encargados y mandarles cosas (llamar_encargado.py)
                 *movil_apartados.negocios(p, p.sis.ataudes_distancia.opciones_movil(Opcion)),       # encargar ataúdes y flores para tu funeraria (ataudes_distancia.py)
                 *p.sis.mercado_precios.opciones_movil(Opcion),         # el mercado: precios, lo que da cada cosa y seguirlos (mercado_precios.py)
                 *movil_apartados.negocios(p, p.sis.banda_negocios.opciones_movil(Opcion)),
                 *movil_apartados.mias(p.sis.banda_viva.opciones_movil(Opcion)),
                 *p.sis.nucleo.opciones_movil(Opcion),
                 *p.sis.socorro.opciones_movil(),
                 *_grupo_movil(visitas_amistad.opciones(p), "gente"),
                 *_grupo_movil(servicios_urbanos.opciones(p), "ciudad"),
                 *_grupo_movil(trabajo_campo.opciones(p), "ciudad"),
                 *_grupo_movil(menus_fauna.opciones(p), "ciudad"),
                 *_grupo_movil(festival.opciones(p), "ciudad"),
                 *_grupo_movil(cartelera_artes.opciones(p), "ciudad"),
                 *movil_apartados.mias(p.sis.metas.opciones_movil(Opcion)),                   # tus metas de vida y los resúmenes (metas.py, issue 141)
                 *movil_apartados.mias(p.sis.familia_prota.opciones_movil(Opcion)),           # tu madre, tus hermanos y tus primos (familia_prota.py, issue 141)
                 *p.sis.oficios_oido.opciones_movil(Opcion),            # los oficios de oído y tu empresa (oficios_oido.py)
                 *p.sis.oficios.opciones_movil(Opcion),                 # trabajos turbios sin sitio fijo (oficios_jugados.py, issue 143)
                 *movil_apartados.mias(p.sis.historia_mas.opciones_movil(Opcion)),            # tu origen, tus relaciones, casos e historias (historia_mas.py, issue 145)
                 *p.sis.sonido_mas.opciones_movil(Opcion),              # enciclopedia de sonidos, grabadora y silbar (sonido_mas.py, issue 144)
                 *p.sis.mundo_vida.opciones_movil(Opcion),              # viajes, granja, salidas, sociedad y catástrofes (mundo_vida.py)
                 *p.sis.vida_mas.opciones_movil(Opcion),                # emitir en directo y tus aficiones (vida_mas.py, issue 144)
                 *p.sis.ciudad_mas.opciones_movil(Opcion),              # comprar por internet (ciudad_mas.py, issue 141)
                 *movil_apartados.negocios(p, p.sis.negocios_vivos.opciones_movil(Opcion)),          # las reseñas de tus negocios (negocios_vivos.py, issue 144)
                 *p.sis.vehiculos_mas.opciones_movil(Opcion),           # la marcha, el localizador, el ancla (vehiculos_mas.py, issue 143)
                 *p.sis.furgon.opciones_movil(Opcion),                  # el furgón blindado robado: abrirlo y la baliza (furgon_blindado.py)
                 *p.sis.bajos_fondos.opciones_movil(Opcion, lambda: lista_lugares(p, solo_bases=True)),  # la clínica clandestina, condenas por otro e infiltrados (bajos_fondos.py, issue 143)
                 *_grupo_movil(p.sis.tratos_hampa.opciones_movil(Opcion), "calle"),      # el infiltrado en la comisaría, el abogado, el casino y los golpes (tratos_hampa.py)
                 *movil_apartados.mias(p.sis.suenos_noche.opciones_movil(Opcion)),            # tu diario de sueños (suenos_noche.py)
                 *p.sis.marli.opciones_movil(Opcion),                   # Marli, la curandera (marli.py)
                 *movil_apartados.mias(vida_honrada.opciones_movil(p, Opcion)),               # tu gente de la oficina, licitaciones, lo que oyes y tu puesto (vida_honrada.py)
                 *p.sis.civica.opciones_movil(Opcion),                  # rescates, juicios y la verdad (vida_civica.py)
                 *movil_apartados.mias(p.sis.estilos.opciones_movil(Opcion)),                 # tu estilo en cada camino: qué te da y qué te cuesta (estilos.py)
                 *p.sis.robo_casas.opciones_movil(Opcion),              # robar en una casa (robo_casas.py, issue 143)              # lo que te piden los tuyos (banda_viva.py, issue 139)          # las sisas de los tuyos en tus negocios (banda_negocios.py, issue 140)
                 Opcion(tr("Misiones disponibles"), misiones, ayuda=tr("Primero las invitaciones y después las ciudades, empezando por la tuya. Pulsa Intro para abrir un grupo.")),
                 Opcion(tr("Diario: lo que ha pasado y repetir misiones"), diario,
                        ayuda=tr("Consulta tu historia y repite misiones por localidad y lugar de inicio.")),
                 Opcion(lambda: tr("Agenda: {r}").format(r=p.agenda_resumen()), lambda: __import__("juego.agenda", fromlist=["x"]).menu_agenda(p),
                        ayuda=tr("Todo lo que tiene día y hora, por orden: tus recordatorios y lo que pone el juego, como quedadas, misas, partidos, funciones, juicios, libros que devolver o cobros. "
                              "Desde ahí añades recordatorios, y en Ideas para ahora tienes qué hacer cerca, si no sabes qué hacer."))]
        if p.mision or p.trabajo:
            lista.insert(1, Opcion(tr("Volver al objetivo: marcarlo en el GPS y en el radar"), volver_al_objetivo,
                                   ayuda=tr("Deja cualquier desvío y vuelve a marcar en el GPS lo que pide ahora la misión o el trabajo. Si está cerca, lo deja elegido en el radar. "
                                         "Fuera del móvil se hace con Mayúsculas O.")))
        if p.mision:
            lista.append(Opcion(tr("Abandonar la misión en curso"), abandonar, ayuda=tr("Dejas la misión a medias y sin recompensa. Más adelante la puedes volver a empezar.")))
        from .pantallas import ExploradorMapa
        lista += [Opcion(tr("Lugares y GPS"), lambda: lista_lugares(p), ayuda=tr("Todos los lugares de la localidad, por grupos y con dónde está cada uno. Intro sobre uno lo marca en el GPS.")),
                  Opcion(tr("Explorar el mapa con el cursor"), lambda: app.abrir(ExploradorMapa(app, p)), ayuda=tr("Recorre la localidad cruce a cruce sin mover al personaje. También se abre con F9.")),
                  Opcion(tr("Marcadores personales"), lambda: mx.marcadores(p),
                         ayuda=tr("Guarda el punto donde estás con su nombre y una nota, ve a cualquiera con el GPS aunque esté en otra localidad, cámbialos, bórralos o pásaselos a un amigo. Salen en el radar y en el explorador de mapa.")),
                  Opcion(lambda: tr("Exploración: ") + (p.expl_resumen() if p.cfg["exploracion"] != "no" else tr("desactivada")),
                         lambda: __import__("juego.orientacion", fromlist=["x"]).menu_exploracion(p),
                         ayuda=tr("Cuántas calles has pisado de cada barrio, en porcentaje, y el tramo sin visitar más cercano, que se marca en el GPS con Intro. "
                               "Con el premio puesto en Opciones, recorrer entero un barrio da dinero.")),
                  Opcion(tr("Dónde está mi vehículo"), lambda: (app.cerrar(menu), p.localizar_vehiculo()),
                         ayuda=tr("Dice dónde dejaste el vehículo del que te bajaste y lo marca en el GPS. Si ibas a otro sitio, al llegar al vehículo el GPS vuelve solo a ese destino. "
                               "Sin abrir el móvil, se hace con Mayúsculas L. Si tienes más vehículos, están todos en Mis vehículos.")),
                  Opcion(lambda: tr("Mis vehículos") + (tr(': {mis_en_calle} en la calle y {mis_en_garajes} en garajes').format(mis_en_calle=(p.mis_en_calle()), mis_en_garajes=(p.mis_en_garajes())) if not p.en_servidor else ""),
                         lambda: __import__("juego.misvehiculos", fromlist=["x"]).menu_mis_vehiculos(p),
                         ayuda=tr("Todos tus vehículos, con su nombre, su modelo, su estado, sus mejoras y dónde está cada uno. Desde ahí marcas cualquiera en el GPS, pides que te lo traigan, "
                               "lo mandas a un garaje o le cambias el nombre. Son tuyos los que compras, los que mejoras en un taller, los que sacas de un garaje y los que bautizas: "
                               "esos no desaparecen aunque te alejes o cojas otro.") + " "
                               + tr("Mientras trabajas, sale también el vehículo del trabajo, como el coche patrulla de tu turno, para saber dónde lo dejaste.")),
                  Opcion(tr("Servicios: vehículo, chófer, guardaespaldas, ambulancia y taxi"), lambda: mx.servicios(p),
                         ayuda=tr("Lo que puedes pedir por teléfono: que te traigan un vehículo de un garaje, un chófer, guardaespaldas, una ambulancia, un taxi o la asistencia en carretera.")),
                  ] + ([Opcion(lambda: tr("Pedir comida a domicilio") + (": " + p.pedido_txt() if j.pedido else ""),
                               lambda: __import__("juego.domicilio", fromlist=["x"]).menu_domicilio(p),
                               ayuda=tr("Solo desde una casa tuya, o en su puerta. Eliges de la carta, pagas el pedido y el envío, y al rato llaman al timbre. "
                                     "Lo que pidas quita el hambre y la sed de la vida realista y da algo de salud. Si no estás en casa cuando llegue, el repartidor espera un rato y se va."))]
                       if (p.casa_aqui() is not None or j.pedido) else []) + p.sis.mascotas.opcion_movil() + [
                  Opcion(lambda: tr("Jugar con amigos") + (tr(': conectado, {v} jugadores').format(v=(len(p.remotos) + 1)) if p.online_activo() else ""),
                         lambda: __import__("juego.menus_online", fromlist=["x"]).amigos(p),
                         ayuda=tr("Abre tu partida para que entren tus amigos, o únete a la de uno. Tu propio juego hace de servidor: no hace falta nada más.")),
                  Opcion(lambda: tr('Tus conocidos: {len}').format(len=(len(CV.agenda(p)))), lambda: __import__("juego.menus_charla", fromlist=["x"]).conocidos(p),
                         ayuda=tr("Llama a tus conocidos y a todo tu núcleo leal, incluso desde otra época.")),
                  Opcion(tr("Edad, salud y familia"), lambda: __import__("juego.ciclo_vida", fromlist=["x"]).menu(p),
                         ayuda=tr("Consulta tu edad, la enfermedad ficticia, tus hijos, la escuela y los cuidados de mayores.")),
                  Opcion(tr("Tu carrera: vida honrada y vida delictiva"), lambda: __import__("juego.menus_vida", fromlist=["x"]).carrera(p),
                         ayuda=tr("Un resumen de tu vida: cómo te ven, lo que has trabajado de forma honrada y lo que has hecho fuera de la ley.")),
                  Opcion(tr("Encargos y oficios"), lambda: __import__("juego.golpes_oficios", fromlist=["x"]).menu_movil(p),
                         ayuda=tr("El detective privado, los recados de los vecinos, tus uniformes, los sitios abandonados que recuperas, el fraude al seguro, "
                                  "los duelos con tus rivales y las carreras ilegales de esta noche. Cada cosa se enciende en Opciones, Golpes, oficios y encargos.")),
                  Opcion(lambda: tr("Vida, reputación y consecuencias") + (tr(': {len} asuntos pendientes').format(len=(len(j.honra.get('asuntos') or []))) if j.honra.get("asuntos") else ""),
                         lambda: __import__("juego.menus_honrado", fromlist=["x"]).menu_vida(p),
                         ayuda=tr("Cómo te ve la ciudad y cómo te ve la calle, y qué ganas o pierdes por ello. Aquí están también tus antecedentes, tu contrato, tus estudios, tus negocios, "
                               "los créditos, las facturas y los impuestos que vienen, los asuntos que esperan una decisión tuya y por dónde vas en el buen camino.")),
                  Opcion(tr("Habilidades y logros"), lambda: mx.progreso(p), ayuda=tr("Tu nivel en cada habilidad, que sube al practicarla, y los logros que llevas conseguidos.")),
                  menus_grupo.entrada(p),                        # directo a tu banda, a tu grupo o a la banda en la que estás
                  Opcion(tr("Territorios: guerras de barrio"), lambda: mx.territorios(p),
                         ayuda=tr("Los barrios de las bandas: conquistarlos, defender los tuyos, reclutar gente y hacer tratos. Cada barrio tuyo te paga cada medianoche.")),
                  Opcion(lambda: tr("Lotería. ") + __import__("juego.loteria", fromlist=["x"]).estado_txt(p), lambda: __import__("juego.loteria", fromlist=["x"]).menu_movil(p),
                         ayuda=tr("El próximo sorteo, tus boletos, comprobar si te ha tocado y los últimos números premiados. El sorteo es cada día a las nueve de la noche.")),
                  ] + ([Opcion(tr("Vida social: relaciones"), lambda: __import__("juego.menus_adultos", fromlist=["x"]).vida_social(p),
                               ayuda=tr("Las personas con las que tienes relación y cómo os va: llamar, escribir, quedar, regalar y lo demás que se hace con cada una.")),
                        Opcion(tr("Sustancias y mercancía"), lambda: __import__("juego.menus_adultos", fromlist=["x"]).menu_sustancias(p),
                               ayuda=tr("Lo que llevas encima para tomar o para vender, los efectos que notas ahora y tu dependencia."))] if p.modo_adulto() else
                       [Opcion(tr("Vida sentimental: conocer a alguien, citas, compromiso y boda"), lambda: __import__("juego.menus_adultos", fromlist=["x"]).vida_social(p),
                               ayuda=tr("Personas a las que puedes conocer, con las que quedar y, si la cosa va bien, ser pareja, prometeros, vivir juntos y casaros. Sin contenido para adultos."))]
                       if p.vida_sentimental() and not p.en_servidor else []) + [
                  Opcion(tr("Inventario"), inventario, ayuda=tr("El mismo inventario de I: armas, tienda de campaña, comida, salud, herramientas y mochila, por categorías.")),
                  *menus_campo.opcion_movil(p),      # el campo: granja, cultivos, ganado, caza y pesca, en una sola entrada
                  *menus_campo.aplicaciones(p),      # la aplicación propia de cada subsistema que la tenga, en su categoría
                  Opcion(tr("Propiedades"), propiedades, ayuda=tr("Tus casas, tus negocios con lo que dan al día, tus barcos y lo que tienes en el banco.")),
                  Opcion(tr("Barrios"), barrios, ayuda=tr("Todos los barrios y localidades del juego, con cómo es cada uno y cuáles te faltan por visitar.")),
                  Opcion(tr("Acrobacias, medallas y buceo"), lambda: menu_acrobacias(p),
                         ayuda=tr("Los saltos con rampa que llevas hechos y los que te faltan, con una pista de dónde están; tus medallas de las escuelas, tus marcas con el paracaídas, "
                               "las carreras aéreas y lo que has sacado de los pecios.")),
                  ] + ([Opcion(lambda: p.limpieza_txt(), lambda: menu_agua(p),
                               ayuda=tr("Cómo está el agua de cada zona, lo que has sacado de cada una y lo que llevas en la bolsa de basura."))] if p.cfg["limpieza_agua"] else []) + \
                  _grupo_movil(__import__("juego.ciudad_viva", fromlist=["x"]).opciones_movil(p, Opcion), "ciudad") +                   _grupo_movil(__import__("juego.tactica", fromlist=["x"]).opciones_movil(p, Opcion), "calle") + _grupo_movil(__import__("juego.menus_crimen", fromlist=["x"]).opciones_movil(p, Opcion), "calle") + _grupo_movil(__import__("juego.mecanico_mas", fromlist=["x"]).opciones_movil(p, Opcion), "calle") +_grupo_movil(__import__("juego.menus_mundo_cuenta", fromlist=["x"]).opciones_movil(p, Opcion), "ciudad") + _grupo_movil(__import__("juego.menus_poder", fromlist=["x"]).opciones_movil(p, Opcion), "gente") +                   _grupo_movil(__import__("juego.menus_vida_prot", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.menus_mente_vida", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.social_foro", fromlist=["x"]).opciones_movil(p, Opcion), "gente") + _grupo_movil(__import__("juego.menus_constructor", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.menus_trucos", fromlist=["x"]).opciones_movil(p, Opcion), "final") + [
                  ] + _grupo_movil(p.sis.esquiva.opciones_movil(p, Opcion), "gente") + movil_apartados.negocios(p, _grupo_movil(p.sis.negocios.opciones_movil(Opcion), "tu")) + [      # la persona que no se deja conquistar (esquiva.py)
                  Opcion(tr("Estadísticas"), estadisticas, ayuda=tr("Las cifras de tu partida: misiones, dinero, tiempo jugado, lugares visitados, distancias y más.")),
                  Opcion(tr("Clasificaciones"), lambda: menus_clasificaciones.en_partida(p),
                         ayuda=tr("Sin conexión, la clasificación de las partidas de este ordenador, con la de ahora; en un servidor, la del servidor, con tu sitio en ella. "
                                  "Cada tabla con lo que mide y su desempate, y la ficha de cada uno con Intro."))]
        if not p.en_servidor and not espiritu_estado.observador(p):
            lista.append(Opcion(estacionamiento.titulo(), lambda: estacionamiento.abrir(p),
                                ayuda=tr("Gestiona el aparcamiento y los permisos de cada barrio. Consulta y paga tus multas.")))
        lista += __import__("juego.retransmisiones", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.seguimiento_remoto", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.desapariciones_noticias", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.combate_interiores", fromlist=["x"]).opciones_movil(p)
        lista.append(expediente.opcion(p, lambda: menu))
        lista += p.sis.historica.opciones_movil()
        lista += p.sis.servicios_mayores.opciones_movil()
        lista += p.sis.emisoras_locales.opciones_movil()
        if espiritu_estado.local(p):
            lista.append(menus_civicos.opcion(p))
            lista.append(otras_epocas.opcion(p))
            lista.extend(enlace_personaje.opciones_movil(p))
        lista.append(menus_espiritu.opcion(p))
        return perfil_juego.sin_lo_apagado(p, ordenar_movil(lista))

    def ops_y_llamada():
        return por_categorias(p, todas, lambda: menu)

    def todas():
        lista = _pt.filtrar(p, ops, aparato, lambda: menu)        # cada aplicación en su aparato, y «Aplicaciones de tus aparatos» (portatil.py, 1.8.4)
        if aparato != "movil":                                    # las llamadas y lo que llega por teléfono, solo en el móvil
            return lista
        lista[0:0] = p.sis.movil.opciones_movil(Opcion, lambda: menu.refrescar(False))      # notificaciones, desconocidos, buzón y ajustes (movil_vivo.py)
        lista[0:0] = p.sis.fiestas_mas.opciones_movil(Opcion, lambda: menu.refrescar(False))      # lo de hoy, que es fiesta (fiestas_mas.py)
        llamada = encuentros.llamada_social(p)
        if llamada and "suena_hasta" in llamada[1]:
            pers, plan = llamada
            texto = tr("Contestar a {n}") if encuentros.ahora(p) < plan["suena_hasta"] else tr("Devolver la llamada a {n}")
            lista.insert(0, Opcion(texto.format(n=pers["nombre"]), lambda: encuentros.atender_invitacion(p, pers, llamada=True),
                                   ayuda=tr("Te invita a salir: te dice el plan y puedes aceptarlo o decirle que mejor otro día.")))
        lista[0:0] = __import__("juego.reserva_policia", fromlist=["x"]).opciones_encargo(p, Opcion, lambda: menu.refrescar(False))      # un encargo especial de la reserva (1.8.3)
        lista[0:0] = __import__("juego.foro_banda", fromlist=["x"]).opciones_movil(p, Opcion, lambda: menu.refrescar(False))      # un robo sin denunciar y, de agente, un soborno (1.8.4)
        lista[0:0] = __import__("juego.policia_golpes", fromlist=["x"]).opciones_movil(p, Opcion, lambda: menu.refrescar(False))      # en un cerco, llamar al negociador (1.8.4, issue 90)
        lista[0:0] = __import__("juego.suplantacion", fromlist=["x"]).opciones_movil(p, Opcion, lambda: menu.refrescar(False))      # tirar la placa robada (1.8.4, foro)
        lista[0:0] = autobus_fuga.opciones_movil(p, lambda: menu, cerrar_misiones)
        return lista
    if aparato == "movil":
        titulo = lambda: tr('Móvil. {hora_txt}. {dinero} euros').format(hora_txt=(p.hora_txt()), dinero=(j.dinero))
    elif aparato == _pt.SOBREMESA:
        titulo = lambda: tr('Ordenador de sobremesa. {hora_txt}. {dinero} euros').format(hora_txt=p.hora_txt(), dinero=j.dinero)
    else:
        titulo = lambda: tr('Portátil. {hora_txt}. {dinero} euros').format(hora_txt=(p.hora_txt()), dinero=(j.dinero))
    menu = _pt.crear_menu(p, aparato, titulo, ops_y_llamada, enchufe)
    app.abrir(menu)
    return menu


def menu_viaje(p):
    from .menus_juego import lista_lugares  # sigue allí, o se importa allí (issue 102)
    app = p.app
    if p.j.veh is not None:                 # foro 964: desde una grúa (o cualquier vehículo) el taxi te llevaba con él y todo
        app.son("error")
        app.decir(tr("Para coger un taxi, bájate antes del vehículo."), True)
        return None

    def viajar(l):
        if p.mundo.id != l.mapa or not _ep.comprobar_destino(p, l):
            return
        x, y = p.pos()
        d = math.hypot(l.x - x, l.y - y)
        coste = int(p.precio("taxi_base", 10) + d * 0.05)
        if not p.pagar(coste):
            return

        def llegar():
            p.teletransportar(l.x, l.y)
            p.pasar_horas(d / 600.0)
            p.app.son("puerta_coche")
            p.decir(tr('El taxi te deja en {nombre} por {coste} euros. Son las {hora_txt}.').format(nombre=(l.nombre), coste=(coste), hora_txt=(p.hora_txt()))
                    + ((" " + charla_taxi) if charla_taxi else ""))
        charla_taxi = p.ru_contexto("frases_taxista")              # el taxista te da conversación por el camino (rumores.py)
        from .pantallas import viajar as trayecto
        trayecto(p.app, max(12.0, min(45.0, d / 14.0)), llegar, destino=l.nombre)
    if p.mundo.tipo == "mar":
        p.app.decir(tr("En mitad del mar no hay taxis."), True)
        return
    lista_lugares(p, viajar, tr("Taxi: ¿a dónde te llevo? El precio depende de la distancia"), otras=False)
