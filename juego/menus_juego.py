"""Menús del juego: principal, pausa, opciones, móvil, lugares, tiendas, casino y guardado."""
from .i18n import tr
import json
import math
import os
import random
import shutil
import time

import zlib

from . import NOMBRE, VERSION, ayuda, cifrado, i18n, packs, rutas
from . import mundo as M
from .config import OPCIONES
from .combate import ayuda_arma, ficha_corta
from .menus import Dialogo, Menu, Opcion

NUMERADAS = [str(n) for n in range(1, 11)]                # las ranuras de las partidas: diez, una por partida
RANURAS = ["auto", "rapido"] + NUMERADAS                  # «auto» y «rapido», los archivos compartidos de antes de la 1.7.4
NOMBRE_RANURA = {"auto": tr("Guardado automático"), "rapido": tr("Guardado rápido")}


# ====================================================================== guardado
# Desde la 1.7.4 la ranura es la partida (Opciones, Partidas guardadas): cada partida recuerda en qué ranura está y quién
# es (id_partida), y el guardado automático, el rápido, el de un cierre inesperado y el de antes de actualizar van a esa
# ranura, nunca a la de otra partida. Antes de escribir encima, lo que había se aparta a data/partidas/anteriores, para
# poder volver a ello desde Cargar partida. Una partida que aún no tiene ranura toma la primera libre al guardarse; si no
# queda ninguna, usa los archivos compartidos de siempre. Con la opción apagada, todo va como antes.
CARPETA = "partidas"
ANTERIORES = "anteriores"


def _archivo(ranura, ext=None, anterior=False):
    """Archivo de una ranura. En el juego compilado las partidas van protegidas y con extensión propia."""
    ext = ext or (rutas.EXT_PARTIDA if cifrado.COMPILADO else ".json")
    carpeta = rutas.carpeta_data(CARPETA)
    if anterior:
        carpeta = os.path.join(carpeta, ANTERIORES)
    return os.path.join(carpeta, f"partida_{ranura}{ext}")


def _archivos_validos(ranura, anterior=False):
    """Los archivos de una ranura que el juego acepta. En el juego compilado solo valen las partidas protegidas:
    una partida legible, escrita o retocada a mano, no se carga."""
    posibles = [r for r in (_archivo(ranura, rutas.EXT_PARTIDA, anterior), _archivo(ranura, ".json", anterior)) if os.path.exists(r)]
    if cifrado.COMPILADO:
        posibles = [r for r in posibles if cifrado.esta_cifrado(r)]
    return posibles


def leer_ranura(ranura, anterior=False):
    """Lee la ranura, o su copia anterior. En el código fuente, si hay una partida con cada extensión, vale la más reciente."""
    for ruta in sorted(_archivos_validos(ranura, anterior), key=os.path.getmtime, reverse=True):
        try:
            return cifrado.leer_json(ruta)
        except (OSError, ValueError, zlib.error):
            continue
    return None


def _apartar_anterior(ranura):
    """Antes de escribir encima de una ranura, lo que había pasa a ser su copia anterior."""
    actuales = _archivos_validos(ranura)
    if not actuales:
        return
    origen = max(actuales, key=os.path.getmtime)
    destino = _archivo(ranura, os.path.splitext(origen)[1], anterior=True)
    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        for viejo in _archivos_validos(ranura, anterior=True):
            os.remove(viejo)
        shutil.copy2(origen, destino)
    except OSError:
        pass                                             # sin copia anterior, se guarda igual


def id_partida(p):
    """Quién es esta partida: se crea al guardarla por primera vez y viaja con ella en cada guardado."""
    if not getattr(p, "id_partida", None):
        p.id_partida = "%016x" % random.getrandbits(64)
    return p.id_partida


def escribir_ranura(p, ranura):
    if getattr(p, "en_servidor", False):                 # en un servidor, el personaje se guarda en el servidor
        return p.sv_guardar(ya=True)
    d = p.a_dict()
    d["fecha"] = time.strftime("%d/%m/%Y %H:%M")
    d["resumen"] = tr('{len} misiones, {dinero} euros, día {dia}').format(len=(len(p.completadas)), dinero=(p.j.dinero), dia=(p.dia)) + (tr(", con trucos") if p.trucos_marcada() else "")
    d["id_partida"] = id_partida(p)
    from . import opciones_dep
    d["opciones_juego"] = opciones_dep.foto(p.cfg)           # las opciones de juego con las que se guarda (1.8.3)
    ranura = str(ranura)
    if ranura in NUMERADAS:
        d["ranura"] = ranura
        _apartar_anterior(ranura)
    try:
        cifrado.escribir_json(_archivo(ranura), d)          # en el juego compilado la partida queda protegida
    except OSError:
        return False
    if ranura in NUMERADAS:
        p.ranura = ranura                                # desde ahora, esta partida es la de esta ranura
    p.opciones_guardadas = dict(d["opciones_juego"])     # lo guardado ya lleva las opciones de ahora (1.8.3)
    return True


def por_ranura(app):
    return bool(app.cfg["guardado_por_ranura"])


def _libre_o_nuestra(p, r):
    d = leer_ranura(r)
    # libre, de esta misma partida, o de antes de la 1.7.4 (sin identidad): si la cargaste de ahí, es tuya
    return d is None or not d.get("id_partida") or d.get("id_partida") == getattr(p, "id_partida", None)


def ranura_para(p, compartida, callar=False):
    """Dónde va un guardado automático o rápido. Con la opción de serie, a la ranura de esta partida; si aún no tiene, o
    en la suya ya hay otra partida, a la primera libre; y si no queda ninguna, al archivo compartido de siempre."""
    if not por_ranura(p.app):
        return compartida
    r = getattr(p, "ranura", None)
    if r in NUMERADAS and _libre_o_nuestra(p, r):
        return r
    libre = next((x for x in NUMERADAS if leer_ranura(x) is None), None)
    if libre is not None:
        if not callar:
            p.decir(tr('Esta partida se guarda desde ahora en la ranura {r}.').format(r=libre))
        return libre
    if not callar and not getattr(p, "aviso_sin_ranura", False):
        p.aviso_sin_ranura = True
        p.decir(tr("No queda ninguna ranura libre: el guardado automático y el rápido de esta partida van a sus archivos de siempre hasta que la guardes en una ranura."))
    return compartida


def guardar_por_si_acaso(p, motivo="fallo"):
    """El guardado de un cierre inesperado y el de antes de actualizar. Desde la 1.8.3, de serie, va aparte («Recuperado tras
    un cierre», recuperado.py) y no pisa la ranura: devuelve "aparte". Con esa opción apagada, o en un servidor, como antes:
    a la ranura de la partida, con su copia anterior."""
    from . import recuperado
    if recuperado.activo(p.app) and not getattr(p, "en_servidor", False):
        return "aparte" if recuperado.guardar(p, motivo) else False
    return escribir_ranura(p, ranura_para(p, "auto", callar=True))


def texto_ranura(ranura, p=None, anterior=False):
    d = leer_ranura(ranura, anterior)
    nombre = NOMBRE_RANURA.get(ranura, tr('Ranura {ranura}').format(ranura=(ranura)))
    if anterior:
        nombre = tr('Copia anterior de la ranura {ranura}').format(ranura=ranura)
    elif p is not None and getattr(p, "ranura", None) == ranura:
        nombre = tr('{nombre}, la de esta partida').format(nombre=nombre)
    if not d:
        return tr('{nombre}: vacía').format(nombre=(nombre))
    return tr('{nombre}: {get}. {get2}. Guardada el {get3}').format(nombre=(nombre), get=(d.get('resumen', '')), get2=(d.get('lugar', '')), get3=(d.get('fecha', '')))


def mas_reciente():
    mejor = None
    for r in RANURAS:
        tiempos = [os.path.getmtime(a) for a in _archivos_validos(r)]
        if not tiempos or leer_ranura(r) is None:      # una partida estropeada o manipulada no cuenta
            continue
        t = max(tiempos)
        if mejor is None or t > mejor[0]:
            mejor = (t, r)
    return mejor[1] if mejor else None


def cargar(app, ranura, anterior=False):
    """Carga una ranura (o su copia anterior) y deja la partida unida a ella: sus guardados irán ahí."""
    d = leer_ranura(ranura, anterior)
    if not d:
        app.son("error")
        app.decir(tr("Esa ranura está vacía."), True)
        return False
    antes = app.partida
    app.empezar_partida(d)
    p = app.partida
    if p is None or p is antes:                              # no se ha podido cargar (una partida de una versión más nueva)
        return False
    p.ranura = ranura if ranura in NUMERADAS else (d.get("ranura") if d.get("ranura") in NUMERADAS else None)
    from . import opciones_dep
    opciones_dep.al_cargar(p, d)                             # si sus opciones de juego eran otras, se dice o se ponen (1.8.3)
    return True


def autoguardar(p):
    from . import guardar_escaso
    if not guardar_escaso.permitido(p)[0]:                   # con el modo exigente, solo se guarda durmiendo (1.8.3)
        return
    if escribir_ranura(p, ranura_para(p, "auto")):
        p.decir(tr("Partida guardada automáticamente."))


def guardado_rapido(p):
    from . import guardar_escaso
    ok, motivo = guardar_escaso.permitido(p)
    if not ok:                                               # con el modo exigente, solo se guarda durmiendo (1.8.3)
        p.app.son("error")
        p.decir(motivo, True)
        return
    if p.mision:
        p.app.son("error")
        p.decir(tr("No se puede guardar durante una misión."), True)
    elif p.j.estrellas:
        p.app.son("error")
        p.decir(tr("No se puede guardar mientras te busca la policía."), True)
    elif escribir_ranura(p, ranura_para(p, "rapido")):
        p.app.son("guardado")
        p.decir(tr("Guardado rápido hecho."), True)


def menu_guardar(p):
    app = p.app
    from . import guardar_escaso
    ok, motivo = guardar_escaso.permitido(p)
    if not ok:                                               # con el modo exigente, solo se guarda durmiendo (1.8.3)
        app.son("error")
        p.decir(motivo, True)
        return
    if p.mision:
        app.son("error")
        p.decir(tr("No se puede guardar durante una misión."), True)
        return

    def hacer(r):
        def f():
            if escribir_ranura(p, r):
                app.son("guardado")
                app.cerrar(m)
                app.decir(tr('Partida guardada en la ranura {r}.').format(r=(r)), True)
            else:
                app.son("error")
                app.decir(tr("No se pudo guardar la partida."), True)
        return f
    ayuda = (tr("Guarda aquí la partida tal como está ahora. Desde entonces, su guardado automático y el rápido van también a esta ranura. Si tenía otra partida, la sustituye; "
                "lo que había queda como copia anterior, y se recupera en Cargar partida.") if por_ranura(app) else
             tr("Guarda aquí la partida tal como está ahora. Si la ranura ya tenía una partida, la sustituye."))
    m = Menu(app, tr("Guardar partida. Elige una ranura"), lambda: [Opcion(texto_ranura(r, p), hacer(r), ayuda=ayuda) for r in NUMERADAS])
    app.abrir(m)


def menu_cargar(app):
    def hacer(r, anterior=False):
        return lambda: cargar(app, r, anterior)

    def ops():
        lista = [Opcion(texto_ranura(r), hacer(r), ayuda=tr("Carga la partida guardada en esta ranura y sigues desde ahí. Si estabas jugando, lo que no hayas guardado se pierde."))
                 for r in RANURAS if r in NUMERADAS or leer_ranura(r) is not None]        # los compartidos de antes, solo si los hay
        from . import recuperado
        if recuperado.leer() is not None:                    # lo guardado aparte en un cierre inesperado o al actualizar (1.8.3)
            lista.insert(0, Opcion(lambda: recuperado.texto(), lambda: recuperado.menu(app),
                                   ayuda=tr("Lo que llevabas sin guardar cuando el juego se cerró. Tu ranura no se ha tocado: aquí eliges si lo recuperas o lo descartas.")))
        for r in NUMERADAS:
            if leer_ranura(r, anterior=True) is not None:
                lista.append(Opcion(texto_ranura(r, anterior=True), hacer(r, True),
                                    ayuda=tr("Lo que había en esta ranura antes de su último guardado. Si lo cargas, sigues desde ahí, en la misma ranura; al volver a guardar, "
                                          "lo que hay ahora pasa a ser la copia anterior.")))
        return lista
    app.abrir(Menu(app, tr("Cargar partida"), ops))


# Lo que pasa de una partida a la siguiente al empezar de nuevo conservando lo ganado.
CONSERVA = ("dinero", "banco", "armas", "arma", "objetos", "mochila", "mochila_grande", "vestuario", "calzado", "hab", "logros", "propiedades", "garajes", "barcos", "salud_max", "ropa", "casetes", "stats",
            "bolsa", "negocios", "personaje", "nombre", "apellido", "genero", "perro", "conocidos", "cobro_negocios", "voz", "nombre_dicho")


def partida_mas(app):
    """Nueva partida conservando lo ganado en una partida guardada."""
    from .partida import PartidaMasNueva, migrar

    def empezar(r):
        def f():
            try:
                d = migrar(leer_ranura(r))
            except (PartidaMasNueva, TypeError):
                app.son("error")
                app.decir(tr("Esa partida no se puede leer con esta versión del juego."), True)
                return
            viejo = d.get("jugador", {})
            app.empezar_partida(None, personaje=viejo.get("personaje"))
            p = app.partida
            for k in CONSERVA:
                if k in viejo and hasattr(p.j, k):
                    setattr(p.j, k, viejo[k])
            p.j.ciclo = int(viejo.get("ciclo", 0)) + 1
            __import__("juego.genero", fromlist=["x"]).poner(p.j.genero)
            if p.j.personaje == "propio":
                from . import registro
                registro.ocultar(p.j.nombre)
                registro.ocultar(p.j.apellido)
            p.j.salud = p.j.salud_max
            if p.j.arma not in p.j.armas:
                p.j.arma = "punos"
            if p.j.perro and p.mundo.tipo != "mar" and p.perro() is None:
                p.crear_perro()                                  # tu perro viene contigo a la partida nueva (1.8.3)
            conserva = p.truco_conservar(viejo)                  # con el truco de la partida de la que vienes, también los estudios (trucos.py)
            app.decir(tr('Empiezas de nuevo con lo que tenías: {dinero} euros, {len} armas y {len2} propiedades. Es tu vuelta número {v}: los enemigos de las misiones aguantan algo más.').format(dinero=(p.j.dinero), len=(len(p.j.armas)), len2=(len(p.j.propiedades)), v=(p.j.ciclo + 1)) + (" " + conserva if conserva else ""))
        return f
    ops = [Opcion(texto_ranura(r), empezar(r), ayuda=tr("Empiezas la historia desde el principio con el dinero, las armas, las propiedades y lo demás que tenías en esta partida. La partida guardada no se toca.")) for r in RANURAS if leer_ranura(r) is not None]
    from . import herencia_personaje
    app.abrir(Menu(app, tr("Nueva partida conservando lo ganado. Elige de qué partida guardada"),
                  (ops or [Opcion(tr("No hay ninguna partida guardada"), ayuda=tr("Para esto hace falta una partida guardada. Guarda una desde el menú de pausa o en una casa tuya y vuelve aquí."))])
                  + [herencia_personaje.opcion_preferencias(app)]))


# ====================================================================== principal
def principal(app):
    def ops():
        lista = []
        r = mas_reciente()
        if r:
            lista.append(Opcion(tr("Continuar"), lambda: cargar(app, r), ayuda=tr("Carga la partida guardada más reciente.")))
        lista += [
            Opcion(tr("Nueva partida"), lambda: __import__("juego.menus_vida", fromlist=["x"]).elegir_personaje(app),
                   ayuda=tr("Eliges con qué personaje juegas y empiezas la historia desde el principio. Tus partidas guardadas no se tocan.")),
            Opcion(tr("Cargar partida"), lambda: menu_cargar(app), ayuda=tr("Elige una de tus partidas guardadas: cada ranura es una partida, y debajo están las copias anteriores de cada una.")),
            Opcion(tr("Nueva partida conservando lo ganado"), lambda: partida_mas(app),
                   ayuda=tr("Empiezas la historia desde el principio, pero con el dinero, las armas, las habilidades, las casas, los vehículos y los barcos de una partida guardada. "
                         "Los enemigos de las misiones aguantan algo más cada vez. La partida guardada no se toca.")),
            Opcion(tr("Jugar en un servidor"), lambda: __import__("juego.menus_enlinea", fromlist=["x"]).servidores(app),
                   ayuda=tr("Un servidor es un mundo que no se apaga, con jugadores de verdad: puedes hacer todo lo que haces jugando por tu cuenta, y además encontrarte con los demás, "
                         "comerciar, formar bandas, pelear por los barrios o hacer misiones en grupo. Tu personaje se guarda en el servidor.")),
            Opcion(tr("Jugar con amigos"), lambda: app.decir(tr("Para jugar con amigos, empieza o carga tu partida, abre el móvil con la tecla M y entra en Jugar con amigos. "
                                                        "Desde ahí puedes abrir tu partida, con o sin contraseña, y darles tu dirección, o unirte a la de un amigo."), True),
                   ayuda=tr("El propio juego monta el servidor en tu ordenador. No hace falta ningún programa más.")),
            Opcion(tr("Aprender los sonidos del juego"), lambda: sonidos(app),
                   ayuda=tr("Escucha cada sonido del juego con su explicación: primero los más importantes y después todos, por grupos, con un buscador.")),
            Opcion(tr("Opciones"), lambda: opciones(app), ayuda=tr("Sonido, voz, movimiento, orientación, dificultad, teclas, mando y el resto de ajustes, por secciones. Los cambios se guardan al salir.")),
            Opcion(tr("Ayuda: lista de teclas"), lambda: ayuda_teclas(app, "todo"),
                   ayuda=tr("Todas las teclas del juego, a pie, al volante y en cualquier momento, y los botones del mando. Si has cambiado alguna tecla, dice la tuya.")),
            Opcion(tr("Abrir el manual"), lambda: abrir_manual(app), ayuda=tr("Abre el manual completo del juego en tu navegador. El juego sigue abierto detrás.")),
            Opcion(tr("Comunidad de jugadores, no oficial"), lambda: __import__("juego.comunidad", fromlist=["x"]).menu(app),
                   ayuda=tr("Grupos de mensajería, foros, servidores y otros sitios que crean y llevan los propios jugadores. No es oficial: el autor solo les da visibilidad.")),
            Opcion(tr("Acerca de"), lambda: acerca(app), ayuda=tr("La versión que tienes, quién ha hecho el juego, dónde avisar de un fallo y cómo invitarle a un café.")),
            Opcion(tr("Salir"), app.salir, ayuda=tr("Cierra el juego.")),
        ]
        return lista
    app.abrir(Menu(app, tr('{NOMBRE}. Menú principal').format(NOMBRE=(NOMBRE)), ops, escapable=False,
                   intro=tr("Usa las flechas arriba y abajo para moverte y pulsa Intro para elegir")))
    __import__("juego.recuperado", fromlist=["x"]).preguntar_al_empezar(app)      # si el juego se cerró con una partida sin guardar (1.8.3)
    __import__("juego.asistente", fromlist=["x"]).al_empezar(app)                  # el asistente del primer arranque y el informe tras un fallo (1.8.3)


def acerca(app):
    """Versión, autor, licencia, enlaces y la invitación a un café."""
    from . import ANIO, AUTOR, CAFE, FALLOS, MASTODON, VERSION, WEB

    def abrir(url, que):
        def hacer():
            try:
                os.startfile(url)
                app.decir(tr('Abriendo {que} en tu navegador.').format(que=(que)), True)
            except (OSError, AttributeError):
                app.son("error")
                app.decir(tr('No se pudo abrir el navegador. La dirección es {url}').format(url=(url)), True)
        return hacer
    m = Menu(app, tr('Acerca de {NOMBRE}').format(NOMBRE=(NOMBRE)), [
        Opcion(tr('{NOMBRE}, versión {VERSION}').format(NOMBRE=(NOMBRE), VERSION=(VERSION)), ayuda=tr("La versión que tienes instalada. Las versiones nuevas se buscan en Opciones, Actualizaciones.")),
        Opcion(tr('Hecho por {AUTOR}').format(AUTOR=(AUTOR)), ayuda=tr("Más abajo están la página del proyecto, dónde avisar de un fallo y el perfil del autor en Mastodon.")),
        Opcion(tr('Copyright {ANIO}, {AUTOR}. Software libre con licencia MIT: puedes usarlo, modificarlo y repartirlo').format(ANIO=(ANIO), AUTOR=(AUTOR)),
               ayuda=tr("El texto completo de la licencia está en la página del proyecto.")),
        Opcion(tr("Un audiojuego de mundo abierto, en español, pensado desde el principio para jugarse sin ver la pantalla"),
               ayuda=tr("Todo se juega de oído, con tu lector de pantalla o con la voz de Windows, y con el teclado o con un mando.")),
        Opcion(tr("Invítame a un café si te gusta mi trabajo"), abrir(CAFE, tr("la página de donaciones de PayPal")),
               ayuda=tr("El juego es gratis y lo seguirá siendo. Si te ha hecho pasar un buen rato y quieres agradecerlo, Intro abre la página de donaciones en el navegador.")),
        Opcion(tr("Página del proyecto en GitHub"), abrir(WEB, tr("la página del proyecto")), ayuda=tr("La descripción completa, el código fuente y todas las versiones.")),
        Opcion(tr("Avisar de un fallo o proponer una mejora"), abrir(FALLOS, tr("la página de incidencias")),
               ayuda=tr("En Opciones, Registro para informar de fallos, se explica qué carpeta adjuntar.")),
        Opcion(tr("Mastodon del autor"), abrir(MASTODON, tr("el perfil de Mastodon")), ayuda=tr("Abre en tu navegador el perfil del autor en Mastodon.")),
        Opcion(tr("Novedades de esta versión"), abrir(i18n.doc("novedades"), tr("las novedades")),
               ayuda=tr("Abre en tu navegador lo que ha cambiado en cada versión del juego, empezando por la última.")),
        Opcion(tr("Agradecimientos: a quienes prueban el juego y avisan de los fallos. Los sonidos son mejorables y toda ayuda con ellos es bienvenida"),
               ayuda=tr("La guía cambiar sonidos, en la carpeta data, docs, explica cómo sustituir cualquier sonido o montar un pack completo.")),
        Opcion(tr("Componentes: las voces de las escenas están generadas por ordenador con Phonon 40m, un modelo de voz de Gradium con licencia "
               "Creative Commons de reconocimiento y uso no comercial. El modelo local de inteligencia artificial, si lo instalas, funciona con llama punto c p p"),
               ayuda=tr("El texto de la licencia de Phonon va con el juego, en el archivo LICENCIA Phonon Gradium, y en la carpeta data, phonon.")),
        Opcion(tr("Volver"), lambda: app.cerrar(m)),
    ])
    app.abrir(m)


def _canciones_txt(app):
    try:
        n = sum(1 for f in os.listdir(app.radio.usuario) if f.lower().endswith(rutas.EXT_AUDIO))
    except OSError:
        n = 0
    return tr("está vacía") if n == 0 else tr("tiene una canción") if n == 1 else tr('tiene {n} canciones').format(n=(n))


def abrir_mi_musica(app):
    """Abre en el Explorador la carpeta de la emisora Mi música, creándola si falta."""
    ruta = app.radio.usuario
    try:
        os.makedirs(ruta, exist_ok=True)
        os.startfile(ruta)
        app.decir(tr('Carpeta de mi música abierta en el Explorador de Windows. Ahora {_canciones_txt}. Copia en ella tus canciones y sintoniza Mi música en la radio de un vehículo.').format(_canciones_txt=(_canciones_txt(app))), True)
    except (OSError, AttributeError):
        app.son("error")
        app.decir(tr('No he podido abrir la carpeta. Está en {ruta}').format(ruta=(ruta)), True)


def mi_musica(app):
    """Cómo poner tu propia música, paso a paso y sin nombrar carpetas internas: la carpeta la abre el juego."""
    md = getattr(app, "mando", None)
    con_mando = md is not None and md.conectado
    pasos = [
        tr("Uno. Elige más abajo Abrir la carpeta de mi música. Se abre una ventana de Windows con una carpeta: es la de tus canciones. El juego sigue abierto detrás."),
        tr("Dos. Copia ahí tus canciones, como en cualquier carpeta: búscalas en tu ordenador, cópialas con Control C y pégalas en esa ventana con Control V. "
        "Valen archivos mp3, ogg, flac y wav. También puedes pegar carpetas enteras."),
        tr("Tres. Vuelve al juego con Alt y Tabulador. No hace falta cerrarlo ni reiniciarlo."),
        tr("Cuatro. Sube a cualquier vehículo y cambia de emisora, ") + (tr("con la combinación del mando que dice la ayuda, ") if con_mando else tr("con la R, "))
        + tr("hasta oír Mi música. Dentro de Mi música, la misma tecla pasa a la canción siguiente. Si tienes el reproductor con auriculares, también suena a pie."),
        tr("Tus canciones no salen de tu ordenador: en un servidor en línea nadie las oye, y las actualizaciones del juego no las tocan."),
    ]
    ops = [Opcion(t.rstrip("."), ayuda=tr("Es un paso de la explicación: Intro lo vuelve a leer. La opción que abre la carpeta está después del último paso.")) for t in pasos]               # el menú pone el punto
    ops.append(Opcion(lambda: tr('Abrir la carpeta de mi música: {_canciones_txt}').format(_canciones_txt=(_canciones_txt(app))), lambda: abrir_mi_musica(app),
                      ayuda=tr("Abre la carpeta en el Explorador de Windows, y la crea si no existe. Al volver a este menú dice cuántas canciones hay.")))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, tr("Mi música: cómo poner tus canciones en la radio. Son cuatro pasos: recórrelos con las flechas"), ops)
    app.abrir(m)


def abrir_manual(app):
    ruta = i18n.doc("manual")
    try:
        os.startfile(ruta)
        app.decir(tr("Abriendo el manual en tu navegador."), True)
    except (OSError, AttributeError):
        app.son("error")
        app.decir(tr("No se encontró el manual. Está en la carpeta data, docs."), True)


def grupos_de_sonidos(nombres):
    """Los sonidos, repartidos en los grupos del catálogo: [(título, [sonido, ...]), ...], cada grupo por orden alfabético del
    nombre que se dice. Es la misma clasificación para Aprender los sonidos, para el volumen de cada sonido y para la guía.
    Ninguno se queda fuera: el que no esté en el catálogo va a «Otros sonidos». Las canciones de la radio y la música no entran."""
    from . import catalogo_sonidos as cat
    return cat.clasificar(nombres)


def sonidos_aprender(nombres):
    """Lo que enseña Aprender los sonidos: [(título del grupo, [(sonido, texto), ...]), ...]. Primero los más importantes,
    en el orden en que conviene aprenderlos, y después todos, por grupos, cada uno con su nombre y su explicación."""
    from . import catalogo_sonidos as cat
    return ([(tr("Los más importantes"), [(s, cat.texto_aprender(s, suelto=True)) for s in cat.importantes(nombres)])]
            + [(titulo, [(s, cat.texto_aprender(s)) for s in lista]) for titulo, lista in cat.clasificar(nombres)])


def _n_sonidos(n):
    return tr("1 sonido") if n == 1 else tr('{n} sonidos').format(n=(n))


def buscar_sonido(app, mostrar):
    """Pide una palabra y enseña los sonidos que la tienen en el nombre o en la explicación, sin contar tildes ni mayúsculas.
    mostrar(texto, [(sonido, título de su grupo), ...]) abre la lista. Con mando se escribe con la rueda de letras."""
    from . import catalogo_sonidos as cat
    from .menus import EntradaTexto

    def hecho(texto):
        texto = (texto or "").strip()
        if not texto:
            app.decir(tr("No has escrito nada."), True)
            return
        hallados = cat.buscar(texto, app.mez.sonidos)
        if not hallados:
            app.son("error")
            app.decir(tr('Ningún sonido tiene {texto} en el nombre ni en la explicación. Prueba con otra palabra, o con menos letras.').format(texto=(texto)), True)
            return
        mostrar(texto, hallados)
    app.abrir(EntradaTexto(app, tr("Buscar un sonido. Escribe parte de su nombre o de lo que significa"), hecho, maximo=40,
                           ayuda=tr("Vale una palabra o un trozo: por ejemplo sirena, puerta o policía. Da igual escribirlo con tildes o sin ellas, y en mayúsculas o en minúsculas. "
                                 "Con varias palabras, salen los sonidos que las tienen todas.")))


MUESTRA_PACK = "_pack_muestra"                # la muestra que suena al elegir pack con las flechas, sin cargarlo entero (1.8.4)
MUESTRA_APRENDER = "_aprender_muestra"        # el nombre con el que suena el sonido de otro pack en Aprender los sonidos


def pack_aprender(cfg):
    """El pack que se escucha en Aprender los sonidos (1.8.4): el id de un pack, o "" para los de serie. Con «actual», o si
    el que elegiste ya no está instalado, el que usas en el juego."""
    from . import packs
    elegido = cfg["aprender_pack"]
    if elegido == "actual" or (elegido and not packs.instalado(elegido)):
        return pack_usado(cfg)
    return elegido


def pack_usado(cfg):
    """El pack que usas en el juego, o "" si son los de serie (o el elegido ya no está instalado)."""
    from . import packs
    return cfg["pack_sonidos"] if packs.instalado(cfg["pack_sonidos"]) else ""


def nombre_pack_aprender(app):
    """«Realista, pack normal...», «los de serie»; y si es el que usas, lo dice."""
    from . import packs
    cfg = app.cfg
    p = pack_aprender(cfg)
    if not p:
        txt = tr("los de serie")
    else:
        pk = next((x for x in packs.listar() if x["id"] == p), None)
        txt = tr("{nombre}, {clase}").format(nombre=pk["nombre"], clase=packs.clase_txt(pk["clase"])) if pk else p
    usas = pack_usado(cfg)
    if cfg["aprender_pack"] == "actual":
        return tr("{pack}, el que usas en el juego").format(pack=txt)
    return txt + (tr(", el que usas en el juego") if p == usas else tr(", no es el que usas"))


def sonidos(app):
    """Aprender los sonidos: todos los del juego. Primero los más importantes y después todos, por grupos, y un buscador.
    Arriba se elige de qué pack se escuchan (1.8.4, foro 861), sin cambiar el que usas; con uno extendido, sus sonidos de
    más van en un grupo propio; y con Usar este pack en el juego te quedas con él."""
    from . import packs
    cfg = app.cfg

    def tocar(s):
        def hacer():
            p = pack_aprender(cfg)
            usas = pack_usado(cfg)
            if p == usas and s in app.mez.sonidos:
                app.mez.sonar(s, cat="interfaz", vol=0.9)                # el del pack que usas: tal como suena en el juego
                return
            d, del_pack = packs.muestra(p, s, cfg)
            if d is None:
                d = packs.muestra_de_serie(s, cfg) if p != usas else None
            if d is None:
                if s in app.mez.sonidos:
                    app.mez.sonar(s, cat="interfaz", vol=0.9)
                else:
                    app.son("menu_borde")
                return
            app.mez.registrar(MUESTRA_APRENDER, d)
            app.mez.sonar(MUESTRA_APRENDER, cat="interfaz", vol=0.9)
            if p and not del_pack:
                app.decir(tr("Este pack no lo trae: suena el de serie."), False)
        return hacer

    def lista_(titulo, pares, intro=tr("Pulsa Intro sobre cada elemento para escuchar su sonido. Una letra salta al siguiente que empieza por ella")):
        m = Menu(app, f"{titulo}, {_n_sonidos(len(pares))}", [Opcion(texto, tocar(s), callado=True, ayuda=tr("Intro lo hace sonar otra vez, del pack que has elegido arriba en Aprender los sonidos. Su volumen se ajusta en Opciones, Sonido y música, Ajustar el volumen de cada sonido.")) for s, texto in pares] + [Opcion(tr("Volver"), lambda: app.cerrar(m))],      # solo suena el sonido que se está aprendiendo
                 intro=intro)
        app.abrir(m)

    def hallados(texto, lista):
        from . import catalogo_sonidos as cat
        lista_(tr('Sonidos con {texto}').format(texto=(texto)), [(s, tr('{nombre}, del grupo {titulo}. {describir}').format(nombre=(cat.nombre(s)), titulo=(titulo), describir=(cat.describir(s)))) for s, titulo in lista],
               intro=tr("Pulsa Intro sobre cada uno para escucharlo"))

    def cambiar(d):
        ids = ["actual", ""] + [pk["id"] for pk in packs.listar()]
        actual = cfg["aprender_pack"] if cfg["aprender_pack"] in ids else "actual"
        cfg["aprender_pack"] = ids[(ids.index(actual) + d) % len(ids)]
        cfg.guardar()
        principal_.refrescar(False)                  # el menú lee después la opción: el pack, su clase y si es el que usas

    def usar():
        p = pack_aprender(cfg)
        if p == cfg["pack_sonidos"]:
            app.decir(tr("Ya es el pack que usas en el juego."), True)
            return
        cfg["pack_sonidos"] = p
        cfg["aprender_pack"] = "actual"
        app.recargar_sonidos()
        cfg.guardar()
        app.son("guardado")
        principal_.refrescar(False)
        c = (app.info_sonidos or {}).get("clase")
        app.decir(tr("Hecho: ahora usas {pack} en el juego.").format(pack=nombre_pack_aprender(app).split(",")[0])
                  + (" " + packs.clase_txt(c) + tr(". Sus opciones están en Opciones, Sonido y música, debajo de Pack de sonidos.") if p and c and c["tipo"] == "extendido" else ""), True)

    juego = packs.sonidos_del_juego()

    def del_juego():
        """Los sonidos que se aprenden por grupos: los del juego y los de los mods; los extendidos del pack, aparte."""
        return [s for s in app.mez.sonidos if s != MUESTRA_APRENDER and (s in juego or not packs.extra(s, juego))]

    def ops():
        partes = sonidos_aprender(del_juego())
        r = [Opcion(lambda: tr("Escuchar los sonidos de: {pack}").format(pack=nombre_pack_aprender(app)), ajuste=cambiar,
                    ayuda=tr("Con las flechas izquierda y derecha eliges de qué pack escuchas los sonidos aquí: el que usas en el juego, los de serie o cualquier pack instalado. "
                             "No cambia el pack del juego, así puedes comparar cómo suena cada sonido en cada pack antes de elegir. Si un pack no trae un sonido, suena el de serie y se dice. "
                             "Con un pack extendido aparece abajo el grupo de sus sonidos extendidos. Se recuerda para la próxima vez."))]
        r += [Opcion(f"{titulo}: {_n_sonidos(len(lista))}", (lambda titulo=titulo, lista=lista: lista_(titulo, lista)),
                     ayuda=tr("Los que más se oyen y más ayudan a orientarse, en el orden en que conviene aprenderlos.") if k == 0
                     else tr("Dentro, los sonidos van por orden alfabético de su nombre."))
              for k, (titulo, lista) in enumerate(partes)]
        r.insert(2, Opcion(tr("Buscar un sonido"), lambda: buscar_sonido(app, hallados),
                           ayuda=tr("Escribe parte del nombre de un sonido o de lo que significa, y te salen los que coinciden, cada uno con su grupo. No hace falta poner las tildes.")))
        from . import catalogo_sonidos as cat
        ext = packs.extendidos_de(pack_aprender(cfg))
        if ext:
            que = {"lejos": tr("oído de lejos"), "interior": tr("oído desde dentro de un local")}
            pares = [(n, tr("{nombre}, {como}. {describir}").format(nombre=cat.nombre(b), como=que[k], describir=cat.describir(b)) if b
                      else tr("Pitido de oídos {n}. Lo que se oye tras un estallido muy cercano, si está activado en Opciones, Sonido y música.").format(n=n.rsplit("_", 1)[-1]))
                     for n, k, b in ext]
            r.append(Opcion(tr("Sonidos extendidos de este pack: {n}").format(n=_n_sonidos(len(pares))), lambda pares=pares: lista_(tr("Sonidos extendidos de este pack"), pares),
                            ayuda=tr("Lo que trae de más un pack extendido: disparos y explosiones oídos de lejos y desde dentro de un local, y pitidos de oídos. El juego los usa solos, según sus opciones de Opciones, Sonido y música.")))
        if pack_aprender(cfg) != pack_usado(cfg):
            r.append(Opcion(tr("Usar este pack en el juego"), usar,
                            ayuda=tr("Pone en el juego el pack que estás escuchando aquí, igual que en Opciones, Sonido y música, Pack de sonidos. Se puede cambiar cuando quieras.")))
        return r + [Opcion(tr("Volver"), lambda: app.cerrar(principal_))]

    total = sum(len(lista) for _, lista in sonidos_aprender(del_juego())[1:])
    principal_ = Menu(app, tr("Aprender los sonidos"), ops,
                      intro=tr('El juego tiene {total} sonidos. Arriba eliges de qué pack los escuchas; después están los más importantes, Buscar un sonido y todos, por grupos y en orden alfabético. Pulsa Intro para entrar en un grupo').format(total=(total)))
    app.abrir(principal_)


def opciones_teclado(app):
    """Cambiar con qué tecla se hace cada función del juego."""
    from . import teclado
    cfg = app.cfg

    def cambiar(funcion, que):
        def abrir():
            def elegida(k):
                desplazada = teclado.cambiar(cfg, funcion, k)
                cfg.guardar()
                app.son("guardado")
                extra = tr(' Lo que hacía {nombre} pasa a {nombre2}.').format(nombre=(teclado.nombre(k)), nombre2=(teclado.nombre(teclado.tecla_de(cfg, desplazada)))) if desplazada is not None else ""
                app.decir(tr('Hecho: {v}, con {nombre}.{extra}').format(v=(que.split(':')[0].split('.')[0]), nombre=(teclado.nombre(k)), extra=(extra)), True)
            app.abrir(teclado.Captura(app, tr('Tecla nueva para: {v}').format(v=(que.split('.')[0])), elegida))
        return abrir

    def restablecer():
        teclado.restablecer(cfg)
        cfg.guardar()
        app.decir(tr("Teclas originales restablecidas."), True)

    def ops():
        def en_menus(_d=1):
            cfg["teclas_menus"] = not cfg["teclas_menus"]
            cfg.guardar()
        lista = [Opcion(lambda: tr('Teclas cambiadas: {len}').format(len=(len(teclado.cambios(cfg)))),
                        ayuda=tr("Cuántas funciones tienes ahora con una tecla distinta de la original. Debajo, cada función dice con qué tecla va.")),
                 Opcion(lambda: tr('Usar también las teclas cambiadas en los menús y los diálogos: {v}').format(v=(tr('sí') if cfg['teclas_menus'] else tr('no'))), ajuste=en_menus,
                        ayuda=tr("Con sí, si has puesto el movimiento en otras teclas, los menús también se recorren con ellas. Sirve, por ejemplo, si tu lector de pantalla se queda con las flechas. "
                              "Al escribir un texto las teclas son siempre las normales. Si te lías, Restablecer las teclas originales lo deja todo como estaba."))]
        for k, ctx, que in teclado.funciones():
            actual = teclado.tecla_de(cfg, k)
            marca = tr(', ahora con {nombre}').format(nombre=(teclado.nombre(actual))) if actual != k else ""
            lista.append(Opcion(f"{ctx}. {teclado.nombre(k).capitalize()}{marca}: {que}", cambiar(k, que),
                                ayuda=tr("Intro, y después pulsa la tecla que quieres usar. Las dos teclas se intercambian, así que ninguna función se queda sin tecla.")))
        lista.append(Opcion(tr("Restablecer las teclas originales"), restablecer, ayuda=tr("Devuelve todas las funciones a su tecla de siempre y lo guarda al momento.")))
        return lista
    app.abrir(Menu(app, tr("Teclado: cambiar las teclas"), ops, al_cerrar=cfg.guardar,
                   intro=tr("Elige una función y pulsa Intro. No se pueden cambiar Escape, Intro, F1, F12, la Mayúsculas derecha ni las teclas de control y alt")))


def ayuda_teclas(app, contexto):
    grupos = {"pie": ["pie", "general"], "coche": ["coche", "general"], "todo": ["general", "pie", "coche"]}[contexto]
    titulos = {"general": tr("En cualquier momento"), "pie": tr("A pie"), "coche": tr("Al volante")}
    from . import teclado
    ops = [Opcion(tr('Tecla cambiada. {c}.').format(c=(c)), ayuda=tr("Una tecla que has cambiado tú. Se cambia o se restablece en Opciones, Teclado: cambiar las teclas.")) for c in teclado.cambios(app.cfg)]
    for g in grupos:
        for tecla, que in ayuda.TECLAS[g]:
            k = teclado._codigo(tecla)
            if k is not None and teclado.tecla_de(app.cfg, k) != k:
                tecla = teclado.nombre(teclado.tecla_de(app.cfg, k)).capitalize()        # la ayuda dice la tecla que has puesto tú
            ops.append(Opcion(f"{titulos[g]}. {tecla}: {que}.", ayuda=tr("Solo informa: Intro lo vuelve a leer. Las teclas se cambian en Opciones, Teclado: cambiar las teclas.")))
    from . import mando as mando_                            # los nombres de los botones, con la nomenclatura elegida (1.8.4)
    if contexto == "todo":                                   # la cabina del tren y del tranvía tiene sus propias teclas
        ops += [Opcion(tr("En la cabina de un tren o de un tranvía. {tecla}: {que}.").format(tecla=tecla, que=que), ayuda=tr("Solo informa. Estas teclas valen dentro de la cabina y no se cambian."))
                for tecla, que in ayuda.TECLAS_CABINA]
    if contexto == "todo":                                       # los juegos del tiempo libre (1.8.0): dentro de cada uno, F1 las dice
        for g, lista in ayuda.TECLAS_OCIO.items():
            for tecla, que in lista:
                ops.append(Opcion(f"{ayuda.TITULOS_OCIO.get(g, g)}. {tecla}: {que}.", ayuda=tr("Dentro de cada juego del tiempo libre, F1 dice sus teclas. Con el mando, la cruceta son las flechas, {a} es Intro y {b}, Escape.").format(a=mando_.boton_txt("a"), b=mando_.boton_txt("b"))))
    if contexto == "todo":                                       # el juicio y las escenas de la cárcel (1.8.1)
        ops += [Opcion(tr("En el juicio y en las escenas de la cárcel. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("El juez de guardia, el juicio, el ingreso, las peleas, las visitas y la fuga. Dentro, F1 dice estas teclas. La vida en la cárcel es un menú, con sus teclas de siempre."))
                for tecla, que in ayuda.TECLAS_JUSTICIA]
    if contexto == "todo":                                       # los juegos de la consola de casa (issue 60)
        ops += [Opcion(tr("En un juego de la consola. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("La consola se compra desde el salón de casa. Dentro de cada juego, F1 dice estas teclas."))
                for tecla, que in ayuda.TECLAS_CONSOLA]
    if contexto == "todo":                                       # las ceremonias de la iglesia (1.8.1): la misa, la confesión, la boda...
        ops += [Opcion(tr("En una ceremonia de la iglesia. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("La misa, la confesión, la boda, la procesión, el coro, los bautizos y los funerales. Dentro, F1 dice estas teclas. Con el mando, {a} es Intro y {b}, Escape.").format(a=mando_.boton_txt("a"), b=mando_.boton_txt("b")))
                for tecla, que in ayuda.TECLAS_CEREMONIA]
        ops += [Opcion(tr("En un partido, una clase, un examen o un audiolibro. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("El fútbol en el estadio o por la radio, las clases y los exámenes de la universidad y los libros de la biblioteca. Dentro, F1 dice estas teclas."))
                for tecla, que in ayuda.TECLAS_ESCENA]
        ops += [Opcion(tr("En la mina, el campo y el ferry. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("Los turnos de la mina, las faenas del campo y los trabajos del ferry. Dentro, F1 dice las teclas de cada uno."))
                for tecla, que in ayuda.TECLAS_FAENA]
        ops += [Opcion(tr("En un turno en el taller. {tecla}: {que}.").format(tecla=tecla, que=que),
                       ayuda=tr("El oficio de mecánico, tu propio taller, las mejoras que montas tú y las restauraciones. Dentro, F1 dice estas teclas."))
                for tecla, que in ayuda.TECLAS_TALLER]
    md = app.mando
    if md.conectado or contexto == "todo":
        lineas = [Opcion(t, ayuda=tr("Lo que hace este botón del mando. Los botones se reasignan en Opciones, Mando.")) for t in md.lineas_ayuda({"pie": ("pie", "menu"), "coche": ("coche", "menu"), "todo": ("pie", "coche", "menu")}[contexto])]
        ops = lineas + ops if md.conectado else ops + lineas
    app.abrir(Menu(app, tr("Ayuda de teclas y botones"), ops, intro=tr("Recorre la lista con las flechas. Escape para volver")))


class MenuVolumenes(Menu):
    """Un menú de sonidos con su volumen: además de lo de cualquier menú, Suprimir devuelve el sonido elegido a su volumen de serie."""

    def tecla(self, ev):
        import pygame
        if ev.key == pygame.K_DELETE:
            quitar = getattr(self.opciones[self.i], "restablecer", None) if self.opciones else None
            if quitar:
                quitar()
            else:
                self.app.son("menu_borde")
            return
        super().tecla(ev)


def volumen_sonidos(app):
    """El volumen de cada sonido, por los mismos grupos que Aprender los sonidos: Intro escucha y las flechas ajustan ese sonido.
    Se puede buscar un sonido, ver los que están cambiados y restablecer uno, un grupo o todos."""
    from . import catalogo_sonidos as cat
    cfg = app.cfg

    def tocar(s):
        return lambda: app.mez.sonar(s, cat="interfaz", vol=0.9)

    def cambiados(nombres):
        return [s for s in nombres if packs.cambiado(cfg, s)]

    def quitar(nombres):
        """Devuelve esos sonidos a su volumen de serie y guarda. Dice cuántos estaban cambiados."""
        n, recargar = packs.restablecer(app.mez, cfg, nombres)
        if recargar:
            app.recargar_sonidos()
        cfg.guardar()
        return n

    def op(s, prefijo=None):
        def aj(d):
            packs.ajustar(app.mez, cfg, s, d)
            tocar(s)()

        def texto():
            pct = int(round(packs.factor(cfg, s) * 100))
            return tr('{v}: {pct} por ciento').format(v=(prefijo or cat.nombre(s)), pct=(pct)) + (tr(", cambiado") if pct != 100 else "")

        def restablecer():
            if quitar([s]):
                tocar(s)()
                app.decir(tr('{nombre} vuelve al 100 por ciento.').format(nombre=(cat.nombre(s))), True)
            else:
                app.son("menu_borde")
                app.decir(tr('{nombre} ya está al 100 por ciento.').format(nombre=(cat.nombre(s))), True)
        o = Opcion(texto, tocar(s), ajuste=aj, callado=True,
                   ayuda=tr('Archivo {s}. {describir} Intro lo hace sonar. Izquierda y derecha lo bajan o lo suben, del 30 al 200 por ciento. Suprimir lo devuelve al 100.').format(s=(s), describir=(cat.describir(s))))
        o.restablecer = restablecer
        return o

    def lista_(titulo, nombres, prefijos=None, que=tr("este grupo")):
        def restablecer():
            n = quitar(nombres)
            if n:
                app.son("guardado")
            app.decir(tr('{_n_sonidos} de {que} vuelven a su volumen de serie.').format(_n_sonidos=(_n_sonidos(n)), que=(que)) if n > 1 else tr('Un sonido de {que} vuelve a su volumen de serie.').format(que=(que)) if n
                      else tr('En {que} no hay ningún sonido cambiado.').format(que=(que)), True)

        def titulo_():
            n = len(cambiados(nombres))
            return f"{titulo}, {_n_sonidos(len(nombres))}" + (tr(', cambiados: {n}').format(n=(n)) if n else "")
        m = MenuVolumenes(app, titulo_, [op(s, (prefijos or {}).get(s)) for s in nombres]
                          + [Opcion(lambda: tr('Restablecer {que}. Cambiados: {len}').format(que=(que), len=(len(cambiados(nombres)))), restablecer,
                                    ayuda=tr("Devuelve al 100 por ciento todos los sonidos de esta lista. Los demás no se tocan.")),
                             Opcion(tr("Volver"), lambda: app.cerrar(m))],
                          al_cerrar=cfg.guardar, intro=tr("Intro para escuchar. Izquierda y derecha para ajustar. Suprimir devuelve ese sonido al 100 por ciento"))
        app.abrir(m)

    def hallados(texto, lista):
        lista_(tr('Sonidos con {texto}').format(texto=(texto)), [s for s, _ in lista], {s: tr('{nombre}, del grupo {titulo}').format(nombre=(cat.nombre(s)), titulo=(titulo)) for s, titulo in lista}, que=tr("esta búsqueda"))

    def ver_cambiados():
        """Los que no están a su volumen de serie, de todos los grupos: Intro devuelve uno al 100 por ciento."""
        def uno(s, titulo):
            def hacer():
                quitar([s])
                tocar(s)()
                if cambiados(app.mez.sonidos):
                    m.refrescar(False)
                    app.decir(tr('{nombre} vuelve al 100 por ciento. {texto}').format(nombre=(cat.nombre(s)), texto=(m.opciones[m.i].texto)), True)
                else:
                    app.cerrar(m)
                    app.decir(tr('{nombre} vuelve al 100 por ciento. Ya no queda ningún sonido cambiado.').format(nombre=(cat.nombre(s))), True)
            return Opcion(lambda: tr('Restablecer {nombre}, del grupo {titulo}: está al {int} por ciento').format(nombre=(cat.nombre(s)), titulo=(titulo), int=(int(round(packs.factor(cfg, s) * 100)))), hacer, callado=True,
                          ayuda=tr('Archivo {s}. {describir} Intro lo devuelve al 100 por ciento y lo hace sonar. Para ajustarlo de otra forma, búscalo en su grupo.').format(s=(s), describir=(cat.describir(s))))

        def ops():
            return ([uno(s, titulo) for titulo, lista in grupos for s in cambiados(lista)]
                    + [Opcion(tr("Restablecerlos todos"), lambda: (app.cerrar(m), restablecer_todos()),
                              ayuda=tr("Devuelve al 100 por ciento todos los sonidos cambiados, de todos los grupos, y cierra esta lista.")), Opcion(tr("Volver"), lambda: app.cerrar(m))])
        if not cambiados(app.mez.sonidos):
            app.son("menu_borde")
            app.decir(tr("No tienes ningún sonido cambiado: todos están a su volumen de serie."), True)
            return
        m = Menu(app, lambda: tr('Sonidos cambiados, {_n_sonidos}').format(_n_sonidos=(_n_sonidos(len(cambiados(app.mez.sonidos))))), ops, al_cerrar=cfg.guardar,
                 intro=tr("Pulsa Intro sobre uno para devolverlo a su volumen de serie"))
        app.abrir(m)
    grupos = grupos_de_sonidos(app.mez.sonidos)

    def restablecer_todos():
        n = len(cambiados(app.mez.sonidos))
        cfg["vol_sonidos"].clear()
        cfg.guardar()
        app.recargar_sonidos()
        app.decir(tr("Todos los sonidos vuelven a su volumen normal.") if n else tr("Ningún sonido estaba cambiado: todos siguen a su volumen normal."), True)

    def grupo_txt(titulo, v):
        def texto():
            n = len(cambiados(v))
            return f"{titulo}: {_n_sonidos(len(v))}" + (tr(', cambiados: {n}').format(n=(n)) if n else "")
        return texto
    ops = [Opcion(tr("Buscar un sonido"), lambda: buscar_sonido(app, hallados),
                  ayuda=tr("Escribe parte del nombre de un sonido o de lo que significa, y te salen los que coinciden, cada uno con su grupo y su volumen, listos para ajustar. No hace falta poner las tildes.")),
           Opcion(lambda: tr('Sonidos cambiados: {len}').format(len=(len(cambiados(app.mez.sonidos)))), ver_cambiados,
                  ayuda=tr("La lista de los sonidos que no están a su volumen de serie, de todos los grupos. Dentro, Intro devuelve uno al 100 por ciento."))]
    ops += [Opcion(grupo_txt(titulo, v), (lambda titulo=titulo, v=v: lista_(titulo, v)),
                   ayuda=tr("Dentro, los sonidos van por orden alfabético de su nombre. Una letra salta al siguiente que empieza por ella.")) for titulo, v in grupos]
    ops.append(Opcion(lambda: tr('Restablecer todos. Tienes {_n_sonidos} {v}').format(_n_sonidos=(_n_sonidos(len(cambiados(app.mez.sonidos)))), v=(tr('ajustado') if len(cambiados(app.mez.sonidos)) == 1 else tr('ajustados'))), restablecer_todos,
                      ayuda=tr("Devuelve todos los sonidos del juego al 100 por ciento.")))
    principal_ = Menu(app, tr("Ajustar el volumen de cada sonido"), ops + [Opcion(tr("Volver"), lambda: app.cerrar(principal_))], al_cerrar=cfg.guardar,
                      intro=tr("Los sonidos están por los mismos grupos que en Aprender los sonidos. Cada uno se ajusta del 30 al 200 por ciento de su volumen de serie, "
                            "y encima se aplican los volúmenes generales de efectos, de ambiente y de avisos. Pulsa Intro para entrar en un grupo"))
    app.abrir(principal_)


# ======================================================================= opciones
def menu_sucesos(app):
    """Opciones, Qué sucesos callejeros salen (issue 41): cada suceso de los datos, con sí o no. Se guarda en
    sucesos_apagados, por su id, así que vale también para los de los mods."""
    cfg = app.cfg
    sucesos = [s for s in (getattr(app, "datos", None) or {}).get("sucesos") or [] if isinstance(s, dict) and s.get("id")]

    def opcion(s):
        def aj(d):
            apagados = [x for x in cfg["sucesos_apagados"] if x != s["id"]]
            if s["id"] not in cfg["sucesos_apagados"]:
                apagados.append(s["id"])
            cfg["sucesos_apagados"] = apagados
        ayuda_ = str(s.get("ayuda") or "") or (tr("Con enemigos: hay que pelear.") if s.get("violento") else tr("Sin enemigos."))
        if s.get("mapas"):
            ayuda_ += " " + tr("Solo sale en algunas localidades.")
        return Opcion(lambda: f"{s.get('nombre', s['id'])}: {tr('no') if s['id'] in cfg['sucesos_apagados'] else tr('sí')}", ajuste=aj, ayuda=ayuda_)
    ops = [opcion(s) for s in sucesos] or [Opcion(tr("No hay sucesos callejeros en los datos."))]
    m = Menu(app, tr("Qué sucesos callejeros salen"), ops + [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de opciones. También sirve Escape."))],
             al_cerrar=cfg.guardar, intro=tr("Cambia cada uno con las flechas izquierda y derecha. Con no, ese suceso no sale nunca. Los sucesos solo salen con la opción Sucesos callejeros al azar en sí"))
    app.abrir(m)


def opciones_pantalla(app, lista_p, si_no):
    """La ventana para baja visión (1.8.3, baja_vision.py): se aplica al momento."""
    from . import baja_vision

    def aplicar():
        baja_vision.aplicar_ventana(app)
        app._dibujar()
    return [
        lista_p("vista_letra", tr("Tamaño de la letra"), {"normal": tr("normal"), "grande": tr("grande"), "muy_grande": tr("muy grande"), "enorme": tr("enorme")},
                tr("El tamaño del texto de la ventana, que es lo último que ha dicho el juego. Enorme es más de tres veces el normal. Se aplica al momento. Cámbialo con las flechas izquierda y derecha."),
                muestra=aplicar),
        lista_p("vista_colores", tr("Colores"), {"clasico": tr("los de siempre, blanco sobre negro"), "amarillo_negro": tr("amarillo sobre negro"),
                                                 "blanco_azul": tr("blanco sobre azul"), "negro_blanco": tr("negro sobre blanco, claro"), "blanco_negro": tr("blanco sobre negro, de alto contraste")},
                tr("La combinación de colores del texto y del fondo. Se aplica al momento. Cámbialo con las flechas izquierda y derecha."), muestra=aplicar),
        lista_p("vista_ventana", tr("Tamaño de la ventana"), {"normal": tr("normal"), "grande": tr("grande, y se puede agrandar o maximizar"), "completa": tr("pantalla completa")},
                tr("Normal es la ventana de siempre. Grande se puede agrandar arrastrando el borde o maximizar. Pantalla completa ocupa toda la pantalla. Se aplica al momento. Cámbialo con las flechas izquierda y derecha."),
                muestra=aplicar),
        si_no("vista_estado", tr("Línea de estado en la ventana"),
              tr("Con sí, abajo en la ventana se ve siempre tu salud, tu dinero, la búsqueda de la policía, la hora y adónde va el GPS. Solo se ve: no se lee."), al_cambiar=aplicar),
    ]


def _clave(o, clave):
    """Apunta en la opción qué opción de la configuración cambia: así se pueden recorrer (asistente.py, Lo que has cambiado)."""
    o.clave = clave
    return o


def opciones(app, abrir=True, construir=False):
    """Opciones organizadas por secciones. Cada sección termina con «Volver». Las opciones que dependen de otra no se ven
    cuando no tienen efecto (1.8.3, opciones_dep.py): cada constructor acepta depende=. Con abrir=False devuelve el menú
    sin abrirlo, con su registro de opciones (para el buscador y las opciones de juego de cada partida). Con construir, devuelve la lista de secciones (cada opción con o.clave y cada sección con o.hijas), para «Lo que has cambiado» (asistente.py)."""
    cfg = app.cfg
    from . import opciones_dep as dep
    from . import vida_sigue as VSG
    reg = dep.Registro(cfg)
    D = dep.Depende
    nombres = {"brujula": tr("brújula, cada flecha va a un punto cardinal"), "giro": tr("con giros, izquierda y derecha giran"),
               "asistida": tr("asistida, el coche sigue el carril solo"), "libre": tr("libre, tú llevas el volante"),
               "completa": tr("completa, apunta sola al enemigo más cercano"), "manual": tr("manual, hay que encararse al enemigo"),
               "a_mano": tr("a mano, girando la mira con el clic que te guía"),
               "facil": tr("fácil"), "normal": tr("normal"), "dificil": tr("difícil"),
               "cardinal": tr("puntos cardinales"), "reloj": tr("horas del reloj"), "relativa": tr("delante, derecha, detrás, izquierda"),
               "todos": tr("todo el mundo"), "mujeres": tr("las mujeres"), "hombres": tr("los hombres"), "x": tr("prefiero no decirlo"), "h": tr("hombre"), "m": tr("mujer"),
               "nada": tr("nunca"), "pocas": tr("pocas veces"), "algunas": tr("de vez en cuando"), "muchas": tr("a menudo"),
               "apagado": tr("apagado, nadie intenta quitártelos"), "tranquilo": tr("tranquilo, pocos asaltos y con mucho plazo"), "duro": tr("duro, asaltos seguidos y con poco plazo"),
               "no": tr("no, te esperan los mismos vayas con quien vayas"), "moderado": tr("moderado, algo más de oposición si vas acompañado"),
               "fuerte": tr("fuerte, bastante más oposición si vas acompañado"),
               "suave": tr("suave, se nota sin agobiar"), "exigente": tr("exigente, todo pesa más"),
               "ambos": tr("con su nombre y su número: lunes, día 22"), "numero": tr("con su número: día 22"), "nombre": tr("con su nombre: lunes"),
               "alfabetico": tr("en orden alfabético"), "cercania": tr("de más cerca a más lejos")}
    from .honrado import AJ as HON
    from .reconquista import AJ as REC
    from .agente import AJ as POL
    from . import vehiculos_calle as VCA                  # los segundos de la salida de los atascos (1.8.4)
    from .duracion_dia import AJ as DIA
    OPCIONES.setdefault("detalle_voz", ["poco", "normal", "mucho"])
    nombres.update({"poco": tr("poco, sin recordar las teclas"), "mucho": tr("mucho, con la explicación de cada opción")})

    def numero(clave, nombre, minimo, maximo, paso, ayuda_=None, depende=None):
        def aj(d):
            cfg[clave] = max(minimo, min(maximo, cfg[clave] + paso * d))
            app.aplicar_volumenes()
            if cfg["voz_sapi"]:
                app.decir(f"{nombre}: {cfg[clave]}", True)
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {cfg[clave]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)
    canal = {"vol_efectos": "efectos", "vol_ambiente": "ambiente", "vol_musica": "musica", "vol_interfaz": "interfaz", "vol_ambiente_musical": "musica"}

    def vol(clave, nombre, ayuda_=tr("Cámbialo con las flechas izquierda y derecha."), depende=None):
        def aj(d):
            cfg[clave] = round(max(0.0, min(1.0, cfg[clave] + 0.1 * d)), 1)
            app.aplicar_volumenes()
            muestras = {"vol_vehiculos": "claxon", "vol_dialogo": "dialogo", "vol_combate": "disparo_pistola"}
            if clave in muestras:
                app.mez.sonar(muestras[clave], vol=.45)
                return
            app.mez.sonar("baliza" if clave not in ("vol_musica", "vol_ambiente_musical") else "menu_ok", cat=canal.get(clave, "interfaz"))
        return _clave(dep.marcar(Opcion(lambda: tr('{nombre}: {int} por ciento').format(nombre=(nombre), int=(int(cfg[clave] * 100))), ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def lista(clave, nombre, ayuda_=None, depende=None):
        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {nombres[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def lista_p(clave, nombre, propios, ayuda_=None, muestra=None, depende=None):
        """Una opción de varias, cada una con su nombre (1.8.3: el aguante, la respiración y las caídas de la moto)."""
        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
            if muestra:
                muestra()
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {propios[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def muestra_respiracion():
        v = cfg["respiracion_volumen"]
        if v != "apagada":
            app.mez.sonar("respiracion_agitada", cat="interfaz", vol={"baja": 0.4, "alta": 1.0}.get(v, 0.7))

    def lista_c(clave, nombre, ayuda_=None, depende=None):
        propios = {"apagado": tr("apagado, todo como en versiones anteriores"), "suave": tr("suave, se nota sin agobiar"), "normal": tr("normal"), "exigente": tr("exigente, todo pesa más")}

        def aj(d):
            ops = OPCIONES[clave]
            cfg[clave] = ops[(ops.index(cfg[clave]) + d) % len(ops)]
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {propios[cfg[clave]]}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def si_no(clave, nombre, ayuda_=None, al_cambiar=None, depende=None):
        def aj(d):
            cfg[clave] = not cfg[clave]
            if al_cambiar:
                al_cambiar()
        return _clave(dep.marcar(Opcion(lambda: f"{nombre}: {tr('sí') if cfg[clave] else tr('no')}", ajuste=aj, ayuda=ayuda_), clave, nombre, depende), clave)

    def estilo_piloto():
        from .conduccion import ESTILOS_PILOTO
        propios = {"normal": tr("normal, a velocidad de ciudad"), "prisa": tr("con prisa, pero para en los semáforos"),
                   "mucha_prisa": tr("con mucha prisa, sin parar en los semáforos"),
                   "temerario": tr("temerario, a toda velocidad y sin frenar por nada")}

        def aj(d):
            ops = list(ESTILOS_PILOTO)
            actual = cfg["piloto_estilo"] if cfg["piloto_estilo"] in ops else "normal"
            cfg["piloto_estilo"] = ops[(ops.index(actual) + d) % len(ops)]
        return dep.marcar(Opcion(lambda: tr("Cómo conduce el piloto del GPS") + ": " + propios.get(cfg["piloto_estilo"], propios["normal"]), ajuste=aj,
                      ayuda=tr("Normal: va a velocidad de ciudad, para en los semáforos y se detiene al llegar. Con prisa: corre más, como en un trabajo contra el reloj, "
                               "pero sigue parando en rojo. Con mucha prisa: va a todo lo que da el vehículo y no para en los semáforos, para huir de la policía o llegar a tiempo; "
                               "frena solo lo justo para tomar las curvas y para no chocar con el de delante. Temerario: a toda la velocidad del vehículo, sin parar en los semáforos "
                               "y sin frenar por el que va delante, así que choca a menudo; solo frena para las curvas. Si no te busca la policía, correr así te puede costar multas. "
                               "Al volante se cambia también con Mayúsculas Y.")), "piloto_estilo", tr("Cómo conduce el piloto del GPS"))

    def idioma_voces(depende=None):
        """Idioma de las voces grabadas (1.8.3): automático o uno fijo de los que haya grabados."""
        from . import i18n, voces

        def ops():
            return [voces.AUTO] + voces.idiomas_grabados()

        def aj(d):
            lista_ = ops()
            actual = cfg["voces_idioma"] if cfg["voces_idioma"] in lista_ else voces.AUTO
            cfg["voces_idioma"] = lista_[(lista_.index(actual) + d) % len(lista_)]
            voces.refrescar()
            if getattr(app, "partida", None) is not None:      # con un personaje propio, sus frases en el idioma nuevo
                try:
                    __import__("juego.vozgen", fromlist=["x"]).al_jugar(app.partida)
                except Exception:
                    pass

        def texto():
            v = cfg["voces_idioma"]
            if v == voces.AUTO or v not in ops():
                que = tr("automático, el del juego y, si no hay, el inglés")
            else:
                que = i18n.nombre_en(v)
            return tr("Idioma de las voces grabadas") + ": " + que
        return dep.marcar(Opcion(texto, ajuste=aj,
                      ayuda=tr("Las voces de las escenas están grabadas en unos pocos idiomas: español, inglés y polaco en casi todas las historias. "
                               "Con automático, que es lo de serie, suenan en el idioma del juego y, si una historia no lo tiene grabado, en inglés, y si tampoco, en español. "
                               "O elige uno fijo de los que hay: cada historia y cada mod suena en ese idioma si lo tiene, y si no, en el siguiente que tenga (el del juego, el inglés o el español). "
                               "El texto en pantalla y lo que lee tu lector siguen en el idioma del juego. Las frases que se generan para tu propio personaje van en el mismo idioma, si el generador lo tiene. "
                               "Cámbialo con las flechas izquierda y derecha.")), "voces_idioma", tr("Idioma de las voces grabadas"), depende)

    def seccion(titulo, ops, ayuda_=None):
        reg.seccion(titulo, ops)

        def abrir():
            volver = Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al menú de opciones. También sirve Escape."))
            volver.es_volver = True
            m = dep.MenuSeccion(app, titulo, ops + [volver], reg,
                                al_cerrar=cfg.guardar, intro=tr("Cambia cada opción con las flechas izquierda y derecha. F1 explica la opción"))
            app.abrir(m)
        o = Opcion(titulo, abrir, ayuda=ayuda_)
        o.hijas = ops                                         # para recorrer las opciones sin abrirlas (asistente.py)
        return o

    def nombre_pack():
        actual = cfg["pack_sonidos"]
        if not actual:
            return tr("por defecto")
        for pk in packs.listar():
            if pk["id"] == actual:
                return tr('{nombre}, {n} sonidos, {clase}').format(nombre=(pk['nombre']), n=(pk['n']), clase=packs.clase_txt(pk["clase"]))
        return tr('{actual}, no instalado').format(actual=(actual))

    def cambiar_pack(d):
        ids = [""] + [pk["id"] for pk in packs.listar()]
        actual = cfg["pack_sonidos"] if cfg["pack_sonidos"] in ids else ""
        cfg["pack_sonidos"] = ids[(ids.index(actual) + d) % len(ids)]
        cfg.guardar()
        if len(ids) == 1:
            app.recargar_sonidos()
            app.decir(tr("No hay ningún pack instalado. Copia la carpeta de un pack dentro de data, sonidos."), True)
            return
        if cfg["pack_cambio"] == "al_momento":
            app.recargar_sonidos()
            app.mez.sonar("puerta_coche", cat="interfaz", vol=0.8)      # una muestra, para oír el cambio
            c = (app.info_sonidos or {}).get("clase")
        else:
            # Recorrer la lista con las flechas no carga un pack entero en cada pulsación: en un equipo modesto eran
            # segundos de espera por cada una (foro, 1.8.4). Se carga al pararte en uno; mientras, suena su muestra.
            app.recargar_sonidos_luego()
            p = cfg["pack_sonidos"]
            muestra = packs.muestra(p, "puerta_coche", cfg)[0] if p else None
            if muestra is None:
                muestra = packs.muestra_de_serie("puerta_coche", cfg)
            if muestra is not None:
                app.mez.registrar(MUESTRA_PACK, muestra)
                app.mez.sonar(MUESTRA_PACK, cat="interfaz", vol=0.8)
                app.mez.sonidos.pop(MUESTRA_PACK, None)                  # suena igual; así no sale en las listas de sonidos
            else:
                app.mez.sonar("puerta_coche", cat="interfaz", vol=0.8)
            c = next((pk["clase"] for pk in packs.listar() if pk["id"] == p), None)
        if cfg["pack_sonidos"] and c:                                      # el juego dice qué clase de pack es (1.8.3)
            app.decir(packs.clase_txt(c) + (tr(". Sus opciones están justo debajo") if c["tipo"] == "extendido" else ""), False)

    def adultos(d):
        from . import menus_adultos
        menus_adultos.alternar_modo(app)

    def mando():
        from . import menus_extra
        menus_extra.opciones_mando(app)

    from . import i18n

    def idioma_txt():
        if cfg["idioma"] == "auto":                       # cada idioma, en el tuyo y en el suyo: «vietnamita (Tiếng Việt)»
            t = tr('Idioma: automático, el de tu sistema ({nombre})').format(nombre=i18n.idioma_en(i18n.elegir("auto")))
        else:
            t = tr('Idioma: {nombre}').format(nombre=i18n.nombre_en(cfg["idioma"]))
        return t + (tr(". Se aplica al volver a abrir el juego") if i18n.elegir(cfg["idioma"]) != i18n.actual() else "")

    def cambiar_idioma(d):
        ops = ["auto"] + list(i18n.disponibles())
        actual = cfg["idioma"] if cfg["idioma"] in ops else "auto"
        cfg["idioma"] = ops[(ops.index(actual) + d) % len(ops)]
        cfg.guardar()

    SAPI = D("voz_sapi", cuando=lambda c: c["voz_sapi"] or bool(getattr(getattr(app, "voz", None), "sapi", False)))     # o sin lector de pantalla
    ENVOLVENTE = D("motor_sonido", "sonido_mono", cuando=lambda c: c["motor_sonido"] == "envolvente" and not c["sonido_mono"])
    CLASICO = D("motor_sonido", "sonido_mono", cuando=lambda c: c["motor_sonido"] != "envolvente" or c["sonido_mono"])
    ASISTIDA = D("conduccion", cuando=lambda c: c["conduccion"] == "asistida")
    LIBRE = D("conduccion", cuando=lambda c: c["conduccion"] == "libre")
    CON_POLICIA = D("sin_policia", cuando=lambda c: not c["sin_policia"])
    SENTIMENTAL = D("adultos", "pareja_familiar", cuando=lambda c: c["adultos"] or c["pareja_familiar"], cadena=False)
    buscar_op = Opcion(tr("Buscar una opción"), lambda: dep.menu_buscar(app, reg),
                       ayuda=tr("Escribe una palabra, como hambre, policía o radio, y salen las opciones de todas las secciones que la tienen en su nombre o en su explicación. "
                                "Cada una se cambia allí mismo y dice en qué sección está. Encuentra también las que ahora no se ven porque no tienen efecto."))
    secciones = [
        Opcion(idioma_txt, ajuste=cambiar_idioma,
               ayuda=tr("Cámbialo con las flechas izquierda y derecha. Automático usa el idioma de tu sistema: si es español, el juego va en español; "
                        "si no, en ese idioma si está instalado, y si no, en inglés. El cambio se aplica al volver a abrir el juego. "
                        "Los idiomas nuevos se instalan desde Opciones, Actualizaciones, Componentes, o copiando su carpeta en data, idiomas.")),
        buscar_op,
        si_no("opciones_todas", tr("Mostrar también las opciones que ahora no tienen efecto"),
              tr("Muchas opciones solo tienen efecto según cómo tengas otra: la respiración al cansarte, si te cansas al correr; la guía del policía, si puedes trabajar de policía; "
                 "las del contenido para adultos, si está activado. Con no, que es lo de serie, esas opciones no se ven mientras no tienen efecto, y aparecen al momento "
                 "en cuanto cambias la opción de la que dependen; el menú dice cuántas aparecen o se ocultan, y no pierden lo que tenías elegido. "
                 "Con sí, se ven todas, y las que ahora no tienen efecto lo dicen. La ayuda F1 de cada opción dice de cuál depende o cuáles dependen de ella.")),
        *__import__("juego.asistente", fromlist=["x"]).entradas_opciones(app),     # el asistente, los perfiles y tus opciones (1.8.3), tras el idioma
        seccion(tr("Voz"), [
            si_no("voz_sapi", tr("Usar la voz de Windows en lugar del lector de pantalla"),
                  tr("Con sí, el juego habla con la voz de Windows, que se ajusta justo debajo. Con no, habla tu lector de pantalla, y si no tienes ninguno abierto, la voz de Windows. Se aplica al momento."), al_cambiar=lambda: app.voz.cambiar(cfg["voz_sapi"])),
            numero("voz_velocidad", tr("Velocidad de la voz de Windows"), -10, 10, 1, tr("De menos diez a diez. Solo afecta a la voz de Windows; si usas un lector de pantalla, la velocidad se cambia en el lector."), depende=SAPI),
            numero("voz_tono", tr("Tono de la voz de Windows"), -10, 10, 1, tr("De menos diez, más grave, a diez, más agudo. Solo afecta a la voz de Windows."), depende=SAPI),
            numero("voz_volumen", tr("Volumen de la voz de Windows"), 0, 100, 10, tr("De cero a cien. Solo afecta a la voz de Windows."), depende=SAPI),
            lista("detalle_voz", tr("Cuánto explica el juego al hablar"),
                  tr("Con poco, se quitan las frases que solo recuerdan qué tecla pulsar. Con mucho, en los menús se lee además la explicación de cada opción, sin tener que pulsar F1. Normal es lo de siempre.")),
            si_no("menu_posicion", tr("Decir la posición en los menús, por ejemplo 3 de 9"),
                  tr("Al moverte por un menú, después de cada opción dice cuál es y cuántas hay.")),
            si_no("callar_sin_foco", tr("Callar mientras el juego está en segundo plano"),
                  tr("Con sí, que es como viene, cuando cambias a otra ventana el juego deja de hablar, para no interrumpir a tu lector de pantalla en lo que estés haciendo. "
                  "Lo que pase mientras tanto va al historial: al volver, lo repasas con Re Pág. Los sonidos siguen. Con no, habla aunque estés en otra ventana, como antes.")),
            si_no("historial_al_final", tr("Al llegar un mensaje nuevo, el historial salta al final"),
                  tr("El historial de mensajes se repasa con Re Pág y Av Pág; Control Re Pág va al primero y Control Av Pág al último. Con sí, cada mensaje nuevo te lleva al final, "
                  "como siempre. Con no, si estás repasando, sigues donde estabas aunque lleguen mensajes, y vas al último con Control Av Pág.")),
            si_no("historial_menus", tr("Guardar en el historial lo que se lee al moverse por los menús"),
                  tr("Con no, el historial guarda lo que pasa y no se repite: diálogos, conversaciones, compras, pagos y avisos. Lo que se lee al abrir un menú o al moverte por sus opciones "
                  "no entra, porque se vuelve a oír volviendo a él. Con sí, entra todo, como antes.")),
            si_no("voces_grabadas", tr("Voces en las escenas"),
                  ayuda_=tr("Con sí, las escenas de las misiones suenan con una voz distinta para cada personaje, en lugar de leerlas tu lector de pantalla, y el texto sigue saliendo en braille. "
                         "Te llaman por el nombre del personaje con el que juegas y te hablan en masculino o en femenino, según hayas elegido. La frase que no tenga voz la dice tu lector. "
                         "Con no, todo lo dice tu lector de pantalla o, si no usas lector, la voz de Windows.")),
            idioma_voces(depende="voces_grabadas"),
            lista_p("voces_subtitulos", tr("Con las voces grabadas, que tu lector lea también el texto"),
                    {"no": tr("no"), "otro_idioma": tr("solo si la voz va en otro idioma"), "siempre": tr("siempre")},
                    tr("Como unos subtítulos leídos. Con no, que es lo de serie, la frase que tiene voz grabada solo suena con esa voz, y el texto va al braille y al historial. "
                       "Con solo si la voz va en otro idioma, cuando la escena suena en un idioma distinto del juego, por ejemplo el doblaje en inglés jugando en vietnamita, "
                       "tu lector lee además la frase en el idioma del juego, a la vez que la voz. Con siempre, la lee también cuando la voz va en tu idioma. "
                       "Con el idioma de las voces en automático, la voz va en otro idioma cuando una historia no está grabada en el del juego."), depende="voces_grabadas"),
            si_no("voces_seguidas", tr("Reproducir los diálogos seguidos hasta el final"),
                  ayuda_=tr("Como una película. Con sí, que es lo de serie, en una escena con voces grabadas cada frase empieza sola al acabar la anterior, sin el sonido "
                         "de aviso de cada frase; y si usas la voz de Windows en lugar del lector, también las frases sin grabar. Cada frase va igual al braille, al historial "
                         "y a la pantalla. Intro o flecha abajo pasan a la siguiente, flecha arriba la repite, flecha izquierda vuelve a la anterior, Espacio para o sigue, "
                         "F1 para y dice las teclas, y Escape salta la escena entera. Una frase sin voz grabada que lee tu lector de pantalla espera a que pulses Intro, "
                         "porque el juego no sabe cuándo acaba de hablar tu lector. Con no, cada frase se pasa a mano, como antes."), depende="voces_grabadas"),
            si_no("voces_propias", tr("Generar las voces de tu propio personaje"),
                  ayuda_=tr("Solo cuenta si juegas con un personaje hecho por ti. Con sí, las frases de la historia que dicen tu nombre se generan en tu ordenador, con las voces de los personajes, la primera vez que juegas con ese nombre: "
                         "unos segundos de espera al empezar y el resto mientras juegas. Con no, o si tu equipo no puede con el generador, esas frases las dice tu lector de pantalla. ") + __import__("juego.vozgen", fromlist=["x"]).motivo(),
                  depende="voces_grabadas"),
        ], tr("Con qué voz habla el juego.")),
        seccion(tr("Pantalla para baja visión"), opciones_pantalla(app, lista_p, si_no),
                tr("Para quien ve algo: el tamaño de la letra, los colores, el tamaño de la ventana y una línea de estado. Quien juega solo con el lector no nota nada.")),
        seccion(tr("Sonido y música"), [
            vol("vol_maestro", tr("Volumen general"), tr("Sube o baja a la vez todo el sonido del juego, de diez en diez. La voz de tu lector de pantalla no cambia. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_efectos", tr("Volumen de efectos"), tr("Los sonidos de lo que pasa a tu alrededor: motores, pasos, disparos, puertas y golpes. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_ambiente", tr("Volumen del ambiente"), tr("El fondo de cada sitio: la ciudad, el mar, los pájaros, la lluvia, los truenos y las campanas. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_vehiculos", tr("Volumen de vehículos")),
            vol("vol_combate", tr("Volumen de combate")),
            vol("vol_dialogo", tr("Volumen de diálogo grabado")),
            vol("vol_interfaz", tr("Volumen de avisos y balizas"), tr("Los sonidos de los menús, del dinero, de los mensajes y de las misiones, y las balizas. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_senales", tr("Volumen de las señales de ayuda"), tr("Baliza del GPS, radar, tono de puntería, sensor de proximidad, semáforos y el sonido propio de cada lugar. "
                "Se aplica además del volumen de su grupo: bájalo si las señales te tapan lo demás, o baja lo demás y deja este al máximo. Cámbialo con las flechas izquierda y derecha.")),
            vol("vol_musica", tr("Volumen de la radio y la música"), tr("La radio de los vehículos, el reproductor con auriculares y la música de ambiente. Al cambiarlo suena una muestra. Cámbialo con las flechas izquierda y derecha.")),
            lista_p("musica_igualar", tr("Igualar el volumen de la música"),
                    {"no": tr("no, como antes"), "suave": tr("suave"), "normal": tr("normal"), "fuerte": tr("fuerte")},
                    tr("Para que todas las canciones de la radio, de Mi música y de la música de ambiente suenen igual de fuertes. Con suave, cada canción se lleva al mismo volumen "
                       "tal como se oye, y los golpes más fuertes se redondean en vez de bajar la canción entera. Con normal, que es lo de serie, además se acercan un poco los "
                       "pasajes flojos y los fuertes de una misma canción. Con fuerte, se acercan mucho: todo suena casi al mismo volumen, como en una radio de coche. "
                       "Con no, como antes de esta versión: solo se iguala el nivel medio, y una canción con golpes muy fuertes puede quedar más baja. "
                       "Se aplica desde la canción siguiente. No cambia los archivos de tu música."),
                    muestra=lambda: __import__("juego.musica", fromlist=["x"]).poner_igualar(cfg["musica_igualar"])),
            si_no("musica_ambiente", tr("Música de ambiente"), tr("Música de fondo que cambia con la situación. Se calla sola cuando pones la radio en un vehículo y vuelve cuando la apagas o te bajas.")),
            vol("vol_ambiente_musical", tr("Volumen de la música de ambiente"), tr("Respecto a la radio. Cámbialo con las flechas izquierda y derecha."), depende="musica_ambiente"),
            Opcion(lambda: tr('La radio, al bajarte del vehículo: {v}').format(v=(tr('se queda en pausa y sigue luego por donde iba') if cfg['radio_pausa'] else tr('sigue sonando sin ti, como una emisora de verdad'))),
                   ajuste=lambda d: (cfg.__setitem__("radio_pausa", not cfg["radio_pausa"]), setattr(app.radio, "pausa", bool(cfg["radio_pausa"]))),
                   ayuda=tr("Vale para todas las emisoras y para Mi música. En pausa: al bajarte, la canción se detiene, y al subir a cualquier vehículo sigue justo donde se quedó; "
                         "cada emisora recuerda la suya, así que al volver a una que dejaste, sigue con su canción. Sin pausa: la emisora sigue su curso aunque no la oigas, "
                         "y al volver te la encuentras más adelante. Las canciones de menos de un minuto y medio empiezan siempre desde el principio.")),
            si_no("radio_coches", tr("En un servidor, oír la radio de los vehículos de otros jugadores"),
                  tr("Con sí, cuando tienes cerca el vehículo de otro jugador que lleva puesta una emisora del juego, la oyes floja y apagada, desde donde está su vehículo, "
                  "y se pierde al alejarte. Solo suena si tú no llevas tu propia radio puesta, y solo una a la vez. Nunca se oye la música propia de nadie: de «Mi música» "
                  "no sale nada de tu ordenador, solo se cuenta qué emisora del juego llevas. Con no, no oyes la radio de nadie; los demás siguen oyendo la tuya.")),
            Opcion(tr("Mi música: cómo poner tus canciones en la radio, paso a paso"), lambda: mi_musica(app),
                   ayuda=tr("Los cuatro pasos para oír tu propia música en la radio de los vehículos, y la opción que abre la carpeta donde se copian las canciones.")),
            Opcion(lambda: tr('Abrir la carpeta de mi música: {_canciones_txt}').format(_canciones_txt=(_canciones_txt(app))), lambda: abrir_mi_musica(app),
                   ayuda=tr("Abre en el Explorador de Windows la carpeta donde se copian tus canciones, y la crea si no existe. Lo que copies ahí, en mp3, ogg, flac o wav, "
                         "suena en la emisora Mi música, que está en la radio de cualquier vehículo: se cambia de emisora con la R. No hace falta cerrar el juego: "
                         "al volver a sintonizar Mi música ya están las canciones nuevas.")),
            si_no("atenuar_al_hablar", tr("Bajar el ambiente y la música mientras habla la voz"),
                  tr("Cada vez que el juego dice algo, el sonido de fondo y la música bajan un momento para que se entienda mejor. Los efectos importantes, como motores, pasos y disparos, no bajan."),
                  al_cambiar=app.aplicar_volumenes),
            si_no("sonido_mono", tr("Sonido mono, lo mismo por los dos oídos"),
                  tr("Para quien oye por un solo oído o usa un solo auricular. Se pierde la sensación de izquierda y derecha: oriéntate con el radar, el escáner y el GPS hablado."),
                  al_cambiar=app.aplicar_volumenes),
            si_no("pasos_alternos", tr("Tus pasos, uno a cada lado"),
                  tr("Con sí, que es como viene, tus pasos suenan uno un poco a la izquierda y el siguiente un poco a la derecha, como los dos pies. "
                  "Con no, todos suenan al centro, delante de ti. Vale con los dos motores de sonido.")),
            Opcion(lambda: tr('Cambio de marchas al acelerar: {v}').format(v={"marchas": tr("con marchas, como un coche de verdad"), "sin_golpe": tr("con marchas, sin el golpe de la palanca"),
                                                                              "continuo": tr("automático suave, sin marchas")}.get(cfg["sonido_marchas"], tr("con marchas, como un coche de verdad"))),
                   ajuste=lambda d: cfg.__setitem__("sonido_marchas", OPCIONES["sonido_marchas"][(OPCIONES["sonido_marchas"].index(cfg["sonido_marchas"]) + d) % 3]),
                   ayuda=tr("Al acelerar, tu vehículo mete las marchas como uno de verdad: el motor sube de vueltas, suena el golpe de la palanca y baja, varias veces, hasta que llega a la velocidad que lleva. "
                         "No es que algo vaya mal: es el cambio de marchas, y al frenar las baja. Con marchas, sin el golpe de la palanca, el motor sube y baja igual pero no suena el golpe. "
                         "Con automático suave no hay marchas: el motor sube de tono poco a poco con la velocidad, sin subidas ni bajadas. Solo cambia cómo suena: el vehículo va igual. Las flechas izquierda y derecha lo cambian.")),
            si_no("tinnitus", tr("Oído amortiguado tras disparos y explosiones"),
                  tr("Los impactos cercanos apagan brevemente los sonidos del mundo. Las voces y las señales de orientación siguen claras."),
                  al_cambiar=app.aplicar_volumenes),
            dep.marcar(Opcion(lambda: tr('Motor de sonido: {v}').format(v=(tr('envolvente, binaural') if cfg['motor_sonido'] == 'envolvente' else tr('clásico'))) +
                   (tr(". Se aplicará al volver a abrir el juego") if (cfg["motor_sonido"] == "envolvente") != bool(getattr(app.mez, "envolvente", False)) else ""),
                   ajuste=lambda d: cfg.__setitem__("motor_sonido", "clasico" if cfg["motor_sonido"] == "envolvente" else "envolvente"),
                   ayuda=tr("El motor envolvente usa sonido binaural: con auriculares se distingue si algo suena delante o detrás, y no solo a izquierda o derecha. "
                         "Además mezcla el sonido fuera del programa, así que no da tirones cuando hay muchos sonidos a la vez. El clásico es el de siempre. "
                         "El cambio se aplica al cerrar y volver a abrir el juego. En ordenadores con procesador antiguo, y con el sonido mono activado, se usa siempre el clásico.")),
                       "motor_sonido", tr("Motor de sonido")),
            si_no("eco_lugares", tr("Eco según el lugar, solo con el motor envolvente"),
                  tr("Con el motor envolvente, los sonidos del mundo llevan el eco del sitio donde estás: poco en el campo y en la playa, algo en la calle, más entre naves, largo en la montaña y corto y cercano dentro de un local. "
                  "Además, lo que vuela suena por encima, y si vuelas tú, la ciudad suena por debajo. Con el motor clásico esta opción no hace nada."),
                  al_cambiar=app.aplicar_volumenes, depende=ENVOLVENTE),
            Opcion(lambda: _salida_txt(app), ajuste=lambda d: _cambiar_salida(app, "salida_sonido", d),
                   ayuda=tr("Por dónde suena el juego. De serie, la salida de Windows: si conectas o quitas los auriculares, o cambias la salida en Windows, el juego se va con ella, "
                         "y si se corta, vuelve a sonar solo en cuanto hay otra. También puedes elegir una con las flechas izquierda y derecha: el cambio es al momento, y suena una muestra "
                         "por la nueva. Si la elegida se desconecta, el juego suena por la de Windows hasta que vuelva. La voz de tu lector de pantalla sale por donde la tenga puesta él.")),
            dep.marcar(Opcion(lambda: _salida_extra_txt(app), ajuste=lambda d: _cambiar_salida(app, "salida_extra", d),
                   ayuda=tr("Además de la salida de arriba, el mismo sonido del juego por otra a la vez: por ejemplo un cable de audio virtual que recoja un programa de grabación "
                         "o de retransmisión, o unos segundos auriculares. Para grabar o emitir sin cambiar por dónde lo oyes tú. Solo con el motor clásico: con el envolvente, "
                         "los programas como OBS pueden recoger el sonido del juego directamente, con la captura de audio de una aplicación.")),
                       "salida_extra", tr("Segunda salida, para grabar o retransmitir"), CLASICO),
            dep.marcar(Opcion(lambda: tr('Sonido holgado, para equipos donde el audio da chasquidos o cortes: {v}').format(v=(tr('sí') if cfg['sonido_holgado'] else tr('no'))) +
                   (tr(". Se aplicará al volver a abrir el juego") if bool(cfg["sonido_holgado"]) != bool(getattr(app.mez, "holgado", False)) and not getattr(app.mez, "envolvente", False) else ""),
                   ajuste=lambda d: cfg.__setitem__("sonido_holgado", not cfg["sonido_holgado"]),
                   ayuda=tr("Con el motor clásico, el juego prepara el sonido en trozos más grandes. Los sonidos llegan unas centésimas de segundo más tarde, "
                         "pero dejan de oírse chasquidos, cortes o tartamudeos en ordenadores justos de potencia o con tarjetas de sonido delicadas. "
                         "Pruébalo si el audio te da tirones; otra solución es el motor envolvente. El cambio se aplica al cerrar y volver a abrir el juego.")),
                       "sonido_holgado", tr("Sonido holgado, para equipos donde el audio da chasquidos o cortes"), CLASICO),
            lista_p("sonidos_a_la_vez", tr("Sonidos a la vez"),
                    {"normal": tr("normal"), "reducido": tr("reducido, para equipos modestos"), "minimo": tr("mínimo, para equipos muy justos")},
                    tr("Cuántos sonidos pueden sonar a la vez. Con un tiroteo grande, muchos vehículos, ambulancias y bomberos juntos, un ordenador modesto no da abasto "
                       "y el sonido se entrecorta. Con normal, que es lo de serie, hasta unos cincuenta. Con reducido, unos treinta, y con mínimo, unos veinte; "
                       "con el motor clásico, además, solo se mezclan los más fuertes de cada momento. Siempre tienen prioridad las señales para orientarte, "
                       "los avisos, las voces, los disparos, las explosiones y las sirenas; lo primero que se deja de oír es el ambiente y lo que suena más flojo o más lejos. "
                       "Se aplica al momento."), muestra=lambda: app.mez.poner_limite(cfg["sonidos_a_la_vez"])),
            dep.marcar(Opcion(lambda: tr('Pack de sonidos: {nombre_pack}').format(nombre_pack=(nombre_pack())), ajuste=cambiar_pack,
                   ayuda=tr("Elige con las flechas izquierda y derecha entre los sonidos por defecto y los packs, que son las subcarpetas de data, sonidos. Se aplica al momento. Los sonidos que el pack no trae siguen sonando con el original. "
                         "El juego dice si el pack es normal, con los sonidos del juego, o extendido: uno que trae además disparos y explosiones oídos de lejos o desde dentro de un local, "
                         "y pitidos de oídos. Con un pack extendido aparecen debajo sus opciones; con uno normal o con los de serie no se ven.")),
                       "pack_sonidos", tr("Pack de sonidos")),
            lista_p("pack_cambio", tr("Al elegir pack con las flechas, se carga"),
                    {"al_pararse": tr("al pararte en uno"), "al_momento": tr("en cada pulsación")},
                    tr("Cargar un pack entero lleva unos segundos en un ordenador modesto. Con al pararte en uno, que es lo de serie, al recorrer la lista con las flechas "
                       "suena solo una muestra de cada pack, y el que elijas se carga cuando te paras en él menos de un segundo; el juego dice entonces que está cargado. "
                       "Con en cada pulsación, como antes: cada pack se carga al momento, aunque solo estés pasando por él.")),
            si_no("pack_extendido", tr("Usar los sonidos extendidos del pack"),
                  tr("Solo con un pack extendido. Con sí, que es lo de serie, el juego usa lo que el pack trae de más: los disparos y las explosiones oídos de lejos, "
                     "los oídos desde dentro de un local y los pitidos de oídos, cada cosa según sus opciones de debajo. Con no, el pack suena como uno normal."),
                  depende=D("pack_sonidos", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]))),
            si_no("pack_ext_lejos", tr("Disparos y explosiones oídos de lejos"),
                  tr("Con sí, que es lo de serie, a partir de cierta distancia un disparo o una explosión suena con su versión lejana: sin el chasquido de cerca, "
                     "solo el estampido que rueda por la calle y sin agudos, como de verdad. Con no, suena el de cerca, más bajo."),
                  depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            numero("pack_ext_lejos_m", tr("Metros a partir de los que suena de lejos"), 60, 300, 20,
                   tr("La distancia, en metros, desde la que un disparo o una explosión suena con su versión lejana. De 60 a 300; de serie, 120."),
                   depende=D("pack_ext_lejos", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"] and c["pack_ext_lejos"])),
            si_no("pack_ext_interior", tr("Disparos y explosiones oídos desde dentro de un local"),
                  tr("Con sí, que es lo de serie, si estás dentro de un local y fuera hay tiros o una explosión, suenan con su versión oída a través del muro y la ventana: "
                     "graves, apagados y con el eco corto de la habitación. Con no, suenan como en la calle."),
                  depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            lista_p("pack_ext_pitido", tr("Pitido de oídos tras un estallido cercano"),
                    {"normal": tr("normal"), "solo_muy_cerca": tr("solo muy cerca"), "a_menudo": tr("a menudo"), "no": tr("no")},
                    tr("Tras un disparo o una explosión muy cerca de ti, suena uno de los pitidos de oídos del pack: un tono agudo y limpio que se apaga en unos segundos, "
                       "al centro y sin eco. Con normal, que es lo de serie, con un estallido cercano; con solo muy cerca, solo si es casi encima; con a menudo, también algo más lejos; "
                       "con no, nunca. Suena uno a la vez. Va aparte de Oído amortiguado, que apaga el mundo un momento."),
                    depende=D("pack_extendido", cuando=lambda c: packs.es_extendido(c["pack_sonidos"]) and c["pack_extendido"])),
            si_no("igualar_volumen", tr("Igualar el volumen de los sonidos cambiados"), tr("Lleva cada sonido de un pack, o que hayas sustituido a mano, al mismo nivel que tenía el original, para que ninguno quede demasiado fuerte ni demasiado flojo."), al_cambiar=app.recargar_sonidos),
            Opcion(tr("Ajustar el volumen de cada sonido"), lambda: volumen_sonidos(app), ayuda=tr("Todos los sonidos del juego, por los mismos grupos que en Aprender los sonidos, y con un buscador. Intro los hace sonar y las flechas izquierda y derecha suben o bajan ese sonido en concreto, del 30 al 200 por ciento. Se suma a los volúmenes generales de arriba: primero se aplica el de cada sonido y encima el de efectos, ambiente o avisos. Dice cuántos tienes cambiados y deja restablecer uno, un grupo o todos.")),
        ], tr("Volúmenes, música de ambiente y packs de sonidos.")),
        Opcion(tr("Teclado: cambiar las teclas"), lambda: opciones_teclado(app),
               ayuda=tr("Elige con qué tecla se hace cada cosa mientras juegas. Sirve si tu teclado es distinto, si juegas con una mano o si alguna tecla choca con tu lector de pantalla.")),
        Opcion(tr("Mando"), mando, ayuda=tr("Mandos de Xbox y PlayStation: ver qué hace cada botón, reasignarlos y activar la vibración.")),
        seccion(tr("Movimiento y conducción"), [
            lista("movimiento", tr("Movimiento a pie"), tr("En modo brújula el oído mira siempre al norte. Con giros, el sonido gira contigo.")),
            si_no("correr_alternar", tr("Correr con una pulsación, sin mantener la tecla"),
                  tr("Con sí, una pulsación de Mayúsculas te pone a correr y otra te devuelve al paso, sin tener que mantenerla. Con no, corres mientras la mantienes pulsada.")),
            lista_p("aguante_correr", tr("Aguante al correr"),
                    {"normal": tr("normal"), "poco": tr("poco, te cansas enseguida"), "mucho": tr("mucho, aguantas corriendo largo rato"), "sin": tr("sin cansancio, corres sin límite como antes")},
                    tr("Corriendo con Mayúsculas se gasta el aliento, y andando o parad[o|a] se recupera. Cuando se acaba pasas a andar sol[o|a], el juego lo dice y se oye tu respiración agitada; "
                       "cuando te recuperas, lo dice y puedes volver a correr. Con normal, que es lo de serie, aguantas corriendo cerca de un minuto, más con la habilidad de resistencia, "
                       "en forma o huyendo de la policía, y menos con kilos de más o con una lesión. Con poco te cansas antes y te recuperas más despacio; con mucho, al revés. "
                       "Con sin cansancio se corre como siempre, sin límite. La V dice el aliento que te queda. Caminar solo con la U sigue funcionando: si te cansas, anda en vez de correr.")),
            lista_p("respiracion_volumen", tr("Volumen de la respiración al cansarte"),
                    {"normal": tr("normal"), "baja": tr("baja, más suave"), "alta": tr("alta, más fuerte"), "apagada": tr("apagada, sin respiración")},
                    tr("Cómo de fuerte se oye tu respiración agitada cuando te falta el aliento. Suena desde tu personaje, más fuerte cuanto más cansad[o|a] estás. Con apagada no suena, "
                       "y el juego sigue diciendo con palabras cuándo te cansas y cuándo te recuperas. Al cambiarla se oye una muestra."), muestra=muestra_respiracion,
                    depende=D("aguante_correr", cuando=lambda c: c["aguante_correr"] != "sin")),
            lista_p("respiracion_frecuencia", tr("Frecuencia de la respiración al cansarte"),
                    {"normal": tr("normal"), "lenta": tr("lenta, se oye menos a menudo"), "rapida": tr("rápida, se oye más a menudo")},
                    tr("Cada cuánto se repite tu respiración agitada mientras te falta el aliento: normal, más espaciada o más seguida."),
                    depende=D("respiracion_volumen", cuando=lambda c: c["respiracion_volumen"] != "apagada")),
            si_no("paseo_esperar", tr("Caminando solo, esperar a que pasen los vehículos y el tren"),
                  tr("Con sí, que es lo de serie, cuando caminas solo con la U hasta el destino del GPS, antes de cruzar una calzada o una vía te paras en la acera "
                  "a que pase el coche o el tren que viene, y sigues cuando no hay peligro. Nunca te para encima de una vía ni en medio de la calzada: si ya estás en ella, terminas de cruzar. "
                  "Si te busca la policía, no se para nunca. Con no, sigues andando sin esperar, y tienes que estar atent[o|a] tú al tráfico.")),
            lista("conduccion", tr("Conducción"), tr("También se cambia durante el juego con F2.")),
            si_no("frenada_auto", tr("Frenada automática ante el tráfico"), tr("En conducción asistida, el coche frena solo para no chocar con el vehículo de delante. Mantén A para adelantarlo."), depende=ASISTIDA),
            si_no("crucero", tr("Mantener la velocidad con una tecla"),
                  tr("En conducción asistida, la tecla Fin deja el coche a la velocidad que llevas, sin mantener la flecha arriba, y otra pulsación la suelta. "
                     "Mayúsculas Fin la fija al límite de la ciudad, y con la velocidad fija, Mayúsculas flecha arriba y Mayúsculas flecha abajo la suben y la bajan de diez en diez. "
                     "Frenar la suelta; acelerar no: al soltar la flecha arriba se queda fija la nueva. La frenada automática sigue frenando por el que va delante. Con no, la tecla Fin no hace nada.")),
            si_no("motor_al_subir", tr("Arrancar el motor al subir"), tr("Con sí, como viene, el motor arranca solo al subir. Con no, subes con el motor apagado y lo arrancas tú con Mayúsculas E; un coche forzado, sin llave, tarda un momento en arrancar porque hay que hacerle el puente. Un vehículo que dejaste apagado sigue apagado al volver, con sí o con no, y uno que le quitas a su conductor sigue en marcha.")),
            si_no("sonar", tr("Sensor de proximidad al volante"), tr("Al volante, pita cuando tienes un obstáculo cerca: más agudo cuanto más cerca, y por el lado en que está. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["sonar"] and app.mez.sonar("sonar", cat="interfaz", vol=0.6)),
            lista_p("volante_carril", tr("Conducción libre: el carril de oído"),
                    {"no": tr("no"), "motor": tr("el motor se va hacia el borde"), "tono": tr("un toque desde el borde")},
                    tr("Solo en conducción libre, yendo por una calle. Con el motor se va hacia el borde, el sonido de tu motor se desplaza hacia el lado del carril al que te acercas: "
                       "a la derecha, el bordillo; a la izquierda, la línea del centro; y del todo a la izquierda si invades el carril contrario. En el centro del carril suena en medio. "
                       "Con un toque desde el borde, el motor no se mueve y suena un toque corto desde ese lado, más seguido cuanto más te desvías. Con no, que es lo de serie, nada de esto. "
                       "En los cruces y en diagonal no suena. Cámbialo con las flechas izquierda y derecha; los números, en el editor de mods."),
                    muestra=lambda: cfg["volante_carril"] == "tono" and app.mez.sonar("tono_carril", cat="interfaz", pan=0.8, vol=0.6), depende=LIBRE),
            si_no("volante_cuenta", tr("Conducción libre: cuenta atrás antes de cada giro del GPS"),
                  tr("Con sí, que es lo de serie, en conducción libre y con un destino en el GPS, antes de cada giro suenan tres pitidos por el lado hacia el que hay que girar, "
                     "el último más agudo: gira justo después del último. La primera vez el juego lo explica. Con no, solo te guían la voz del GPS y la baliza. "
                     "Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["volante_cuenta"] and app.mez.sonar("tono_cuenta_giro", cat="interfaz", pan=0.7, vol=0.6, tono=1.5), depende=LIBRE),
            si_no("volante_frenada", tr("Conducción libre: tono de frenada"),
                  tr("Con sí, que es lo de serie, en conducción libre suena un tono cuando hay que frenar para tomar la próxima curva del GPS o para parar en el semáforo en rojo de delante: "
                     "cuanto más hay que frenar, más agudo y más seguido. Si no suena, vas bien. Con no, no suena. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["volante_frenada"] and app.mez.sonar("tono_frenada", cat="interfaz", vol=0.5, tono=1.6), depende=LIBRE),
            lista_p("copiloto", tr("Copiloto en las carreras y las persecuciones"),
                    {"no": tr("no"), "poco": tr("poco, solo las curvas cerradas y los peligros"), "normal": tr("normal, las curvas y los peligros"),
                     "mucho": tr("mucho, también las curvas suaves, las que van seguidas y los semáforos en rojo")},
                    tr("En una carrera, cuando te busca la policía o cuando persigues a alguien que huye, y conduciendo tú, alguien te canta lo que viene por la ruta del GPS: "
                       "«derecha cerrada en cincuenta», «izquierda en cien, y luego derecha». También los peligros: un control o unos pinchos de la policía, un coche parado delante, "
                       "el final de la calle si no llevas destino. Si va contigo tu pareja o quien te acompaña, lo dice con su nombre; si no, alguien de tu banda que vaya en el vehículo, "
                       "y si no, un copiloto sin nombre. Con el piloto del GPS al volante calla. Vale en conducción asistida y libre, y también en un servidor en línea. "
                       "Lo de serie es normal. Cámbialo con las flechas izquierda y derecha; las frases, en el editor de mods.")),
            si_no("puertas_pasajeros", tr("Puertas de los pasajeros"),
                  tr("Con sí, que es lo de serie, cuando alguien sube o baja de tu vehículo se oye su puerta, desde su asiento y un momento después de la tuya, uno detrás de otro: los de tu banda, "
                     "tus guardaespaldas, tu perro, el chófer cuando se baja y te deja el coche, los clientes del taxi, los heridos de la ambulancia, los viajeros del autobús, "
                     "y tus amigos o los jugadores que suben contigo en línea. En una moto, una bici o un quad no hay puerta: suena el subir y el bajar. "
                     "Con no, solo suenan tu puerta y la de quien te acompaña de la vida social, como antes.")),
            si_no("combustible", tr("Combustible: los vehículos gastan y hay que repostar"),
                  tr("Cada coche, moto o camión tiene su depósito y gasta al rodar, más cuanto más deprisa. Avisa al entrar en reserva; con el depósito vacío, el motor se para. "
                  "Se reposta en las gasolineras sin bajarte del vehículo, con un bidón comprado en ellas o llamando a la asistencia en carretera desde el móvil, en Servicios. "
                  "La tecla V te dice cuánto queda. En las partidas locales también gastan los barcos con motor, los vehículos de las misiones y los de otros conductores, incluida la policía. "
                  "Bicicletas y trenes eléctricos no consumen gasolina; las aeronaves usan su opción propia de combustible. Los NPC sin combustible paran para recibir asistencia. "
                  "Los trucos personales de combustible solo eximen al vehículo que ocupas. Esta opción viene apagada.")),
            si_no("averias", tr("Averías: pinchazos y revisiones"),
                  tr("Cada vehículo cuenta los kilómetros que recorre. De tarde en tarde pincha una rueda de carretera: se oye, y el coche no pasa de media velocidad hasta que la cambias, "
                  "con una de repuesto desde el móvil, en un taller o llamando a la asistencia. Cada cierto número de kilómetros toca revisión en un taller; si no la pasas, los frenos van a peor. "
                  "La tecla V, al volante, dice los kilómetros y lo que le pasa. En las partidas locales también se desgastan los vehículos de otros conductores y los de trabajos. "
                  "Barcos, aeronaves y ferrocarriles necesitan mantenimiento, sin pinchazos ficticios; una revisión muy atrasada puede detener su motor. Los NPC paran para recibir asistencia. "
                  "El truco de vehículo indestructible solo protege y repara el vehículo que ocupas. Esta opción viene apagada.")),
            lista_p("robo_vehiculos", tr("Te pueden robar el vehículo aparcado en la calle"),
                    {"moderado": tr("sí, con riesgo moderado"), "bajo": tr("sí, con riesgo bajo"), "alto": tr("sí, con riesgo alto"), "no": tr("no")},
                    tr("Un vehículo tuyo aparcado en la calle, fuera de un garaje o de un aparcamiento vigilado, puede desaparecer. El riesgo depende del barrio, de la hora "
                       "(de noche, más), de lo que vale, de tu fama en la calle y de tus enemigos: una banda que va a por ti puede llevárselo por represalia. Los aparcamientos "
                       "vigilados son los de los hoteles, el aeropuerto, los hospitales, la estación, el casino, los concesionarios y las comisarías: allí no lo toca nadie, "
                       "a cambio de una cuota cada medianoche. En el taller se montan la alarma, el inmovilizador y el localizador GPS. Si te lo roban, te enteras por la alarma, "
                       "por el localizador o al volver, y eliges: denunciarlo, y la policía lo busca unos días (si no aparece, el seguro paga una parte), o buscarlo por tu cuenta "
                       "en una misión. Si no haces nada, a los pocos días lo despiezan. Con riesgo moderado, que es lo de serie, pasa de vez en cuando; con bajo, menos de la mitad; "
                       "con alto, más del doble; con no, nunca, como antes, y el taller no ofrece la seguridad. El primer día de la partida no pasa. No en un servidor en línea "
                       "ni en New Calder, en 1929.")),
            lista_p("robo_vehiculos_recuperar", tr("Recuperar tu vehículo robado"),
                    {"mixto": tr("unas veces a las buenas y otras a las malas"), "pacifico": tr("siempre a las buenas"), "duro": tr("siempre a las malas, y más difícil")},
                    tr("Qué te encuentras cuando vas a por tu vehículo robado. Con unas veces a las buenas y otras a las malas, que es lo de serie, a veces lo han dejado "
                       "tirado; otras te espera quien se lo llevó, con navaja o pistola, o su banda, y si era una represalia, unos cuantos de los que van a por ti. "
                       "Con siempre a las buenas, basta con ir a por él. Con siempre a las malas, siempre hay pelea, con uno más."),
                    depende=D("robo_vehiculos", cuando=lambda c: c["robo_vehiculos"] != "no")),
            si_no("normas_trafico", tr("Normas de tráfico: multas y carné por puntos"),
                  tr("Saltarte un semáforo en rojo o ir muy por encima del límite cuesta una multa y puntos del carné, pero solo si te ve la policía. "
                  "Sin puntos te retiran el carné, y conducir delante de un agente pasa a ser un delito. Los puntos se recuperan con un curso en una academia. "
                  "Con la sirena puesta, o cuando ya te buscan, no hay multas. Los semáforos cuentan en conducción asistida. La tecla V dice los puntos que te quedan."),
                  depende=CON_POLICIA),
            si_no("piloto_gps", tr("Piloto del GPS, el coche va solo hasta el destino"),
                  tr("Con un destino marcado en el GPS y en conducción asistida, el coche conduce solo: acelera, frena, gira, espera en los semáforos y se detiene al llegar. "
                  "Con cualquier flecha o el espacio mandas tú. Se activa también con la tecla Y al volante."), depende=ASISTIDA),
            estilo_piloto(),
            si_no("piloto_trabajos", tr("En los trabajos, el piloto sigue solo al destino siguiente"),
                  tr("Con sí, que es lo de serie, trabajando de taxista, en la ambulancia, en el autobús, en la grúa o de reparto, cuando el piloto del GPS llega y el trabajo marca el destino siguiente, "
                  "por ejemplo adonde quiere ir el cliente que acaba de subir, el piloto sigue solo hasta allí, y al llegar cobras. Con no, se para y espera a que pulses la Y, como al acabar un paso de una misión. "
                  "En las carreras el piloto nunca se para en los puntos de control."), depende="piloto_gps"),
            si_no("ambulancia_camilla", tr("En la ambulancia, la camilla con la X"),
                  tr("Con sí, que es lo de serie, trabajando en la ambulancia, al llegar junto al herido paras y despliegas la camilla con la X; los sanitarios lo suben y, "
                  "con otra X, recoges la camilla con él dentro. En urgencias, lo mismo para bajarlo. Cada paso suena y se dice. Con no, el herido sube y baja solo al pararte, como antes.")),
            si_no("piloto_carreras_sin_parar", tr("En las carreras, el piloto no para en los semáforos"),
                  tr("Con sí, que es lo de serie, cuando corres una carrera, de una misión o en el sitio de carreras, el piloto del GPS va a toda velocidad y no espera en rojo, "
                  "como los rivales, aunque lo tengas en modo normal; lo dice al empezar. Con no, en las carreras también manda el modo que elijas con Mayúsculas Y, "
                  "y en normal o con prisa para en los semáforos, aunque así es más fácil perder. Fuera de las carreras manda siempre tu modo, también en las misiones contra el reloj."),
                  depende="piloto_gps"),
            lista_p("detector_aviso", tr("El detector de radares avisa"),
                    {"todo": tr("con pitido y voz"), "pitido": tr("solo con el pitido"), "voz": tr("solo con la voz"), "no": tr("no, apagado")},
                    tr("El detector de radares es una mejora del taller: con el vehículo en marcha, si hay policía cerca, pita más rápido y más agudo cuanto más cerca está, "
                       "por el lado en que está, y de vez en cuando la voz dice dónde. Con pitido y voz, que es lo de serie, avisa de las dos formas; solo con el pitido "
                       "o solo con la voz, de una; con no, el detector se queda apagado en todos tus vehículos, sin quitarlo del taller.")),
            lista_p("atascos_salida", tr("Salir de los atascos"),
                    {"normal": tr("sí, a los {s} segundos").format(s=VCA.AJ.entero("atasco_normal")),
                     "rapido": tr("enseguida, a los {s} segundos").format(s=VCA.AJ.entero("atasco_rapido")),
                     "paciente": tr("con paciencia, a los {s} segundos").format(s=VCA.AJ.entero("atasco_paciente")), "no": tr("no, como antes")},
                    tr("Cuando el coche en el que vas lo lleva otro (tu pareja, tu chófer o el piloto del GPS) y se queda parado sin un semáforo en rojo delante, "
                       "primero pita; si sigue igual, el coche que estorba se aparta, y si no se puede apartar, como uno tuyo o una patrulla, quien conduce lo rodea. "
                       "Los coches del tráfico atascados dan media vuelta, y los que están lejos se van. Con sí, que es lo de serie, a los {n} segundos parado; "
                       "enseguida, a los {r}; con paciencia, a los {pa}. Con no, se espera como antes: el tráfico atascado solo se va pasado un buen rato. "
                       "Los segundos se cambian en el editor de mods.").format(n=VCA.AJ.entero("atasco_normal"), r=VCA.AJ.entero("atasco_rapido"), pa=VCA.AJ.entero("atasco_paciente"))),
            si_no("motos_calle", tr("Las motos nuevas también por la calle"),
                  tr("Con sí, que es lo de serie, las motos que llegan en la 1.8.3 (la deportiva Rayo Negro, la custom Bisonte, la trail Lince, el ciclomotor Hormiga de reparto y la eléctrica Voltio) "
                     "circulan en el tráfico y aparecen aparcadas por los barrios. Con no, solo se compran en las tiendas de motos y no salen por la calle.")),
            lista_p("caidas_moto", tr("Caerse de la moto al chocar"),
                    {"normal": tr("normal"), "leve": tr("leve, menos daño y sin lesiones"), "realista": tr("realista, más daño y más lesiones"), "sin": tr("sin caída, como en un coche")},
                    tr("Al chocar en moto, bici, quad o scooter a cierta velocidad, contra un vehículo o una pared, sales despedid[o|a] y caes al suelo fuera del vehículo; pierdes salud según lo rápido que fueras "
                       "y, con los atropellos realistas puestos, puedes romperte algo o hacerte una herida. Se oye la caída y el vehículo se queda en el suelo, de lado: acércate y pulsa F para levantarlo y subir. "
                       "Con el casco, que se compra en las tiendas de motos y te pones solo al subir, el golpe hace mucho menos daño. Pasa igual si conduce el piloto del GPS. "
                       "Con leve hace falta ir más rápido para caerte, el golpe duele la mitad y no te lesionas; con realista basta con menos velocidad, duele más y te lesionas más a menudo. "
                       "Con sin caída, un choque en moto es como en un coche, como antes.")),
            si_no("astillero", tr("El astillero: mejoras para tu barco"),
                  tr("Con sí, que es lo de serie, en las náuticas de Puerto Bravo, San Lucero y Cala Brava hay astillero: a tu barco, amarrado en esa localidad, le montas casco "
                  "reforzado (aguanta más golpes), motor (más velocidad y aceleración), hélice (acelera mucho mejor), depósito mayor, sonar (pescando desde tu barco, pican antes "
                  "y salen peces mejores), luces (de noche, las balizas del mar se oyen desde más lejos) y bodega con nevera (el pescado vale más). Cada mejora tiene su precio y su "
                  "sonido, va con el barco y sale en su ficha técnica. Si además juegas con combustible, tu barco gasta gasóleo en el mar: se llena en el astillero, se reposta en "
                  "los muelles y, si te quedas seco, Salvamento te remolca desde el móvil, en Servicios, la asistencia. Con no, los barcos van de serie, como antes, y no gastan. "
                  "En un servidor en línea no hay astillero.")),
            si_no("viajes_trayecto", tr("Viajes en taxi y en autobús con trayecto"),
                  tr("Con sí, al coger un taxi o un autobús se oye el viaje durante un rato: el motor, la calzada y la radio. Dura entre doce segundos y un minuto según la distancia, y con Intro llegas ya. Con no, llegas al momento.")),
            si_no("vuelo_real", tr("Vuelo real: altura, y travesías de verdad entre localidades"),
                  tr("Con sí, un helicóptero o una avioneta despegan, tienen altura, que se sube con la D y se baja con la A, y aterrizan con la F; y al salir volando de una localidad, o con Intro en un helipuerto o un aeropuerto, "
                  "se hace una travesía de verdad hasta otra, con rumbo, altitud, viento, torre y aproximación. Hay piloto automático y se puede acelerar. Con no, es como antes: se vuela siempre a la misma altura y "
                  "se cambia de localidad de un salto desde un helipuerto. La explicación entera está en cualquier helipuerto o aeropuerto, en Cómo funciona volar.")),
            lista_p("vuelo_descenso", tr("Descent with F"),
                    {"seguro": tr("aterrizaje seguro"), "caida": tr("caída libre"), "hiperimpulso": tr("Hyperdrive")},
                    tr("Safe landing descends physically. Free fall uses gravity and can cause injury, destruction or fire. Hyperdrive lands instantly only with a purchased portable unit and a vehicle or jetpack. Landing permissions and separate protection options still apply. Without the equipment, safe descent is used; an existing free fall continues.")),
            si_no("vuelo_asistido", tr("Aterrizaje asistido en las travesías"),
                  tr("Con sí, al acercarte al campo de destino el aparato baja y se encara solo, aunque pilotes a mano. Con no, lo haces tú: bajas a la altitud que dice la torre y mantienes en el centro los chasquidos de alineación; "
                  "si entras alto o torcido, la torre te manda dar otra vuelta, y a la segunda te guía ella. Se cambia también durante el vuelo, en el menú de vuelo."), depende="vuelo_real"),
            si_no("vuelo_combustible", tr("Las aeronaves gastan combustible"),
                  tr("Con el vuelo real. Con sí, cada aparato tiene su depósito; el juego avisa en la reserva, y si se acaba, el motor se para y planeas. Se reposta aterrizado en un helipuerto, un aeropuerto o un aeródromo, con Intro, "
                  "en Repostar; en tu hangar; o desde el móvil, en Mis vehículos, donde te lo traen. Las gasolineras no sirven para lo que vuela. "
                  "Con no, el depósito no se gasta nunca, y sigues pilotando igual: despegue, altura, aterrizaje y travesías. Lo único que quita el pilotaje es el vuelo real. "
                  "En las partidas locales también gastan combustible las aeronaves de otros pilotos, incluida la policía. Sin combustible descienden antes de recibir asistencia. "
                  "El truco de combustible infinito solo protege la aeronave que controlas."), depende="vuelo_real"),
        ], tr("Cómo caminas y cómo conduces.")),
        seccion(tr("Orientación y avisos"), [
            lista("direcciones", tr("Formato de las direcciones"), tr("Cómo se dicen las direcciones del radar y del GPS.")),
            si_no("gps_voz", tr("Indicaciones habladas del GPS"),
                  tr("Con sí, mientras sigues un destino marcado en el GPS, el juego te dice cuándo y hacia dónde girar. Con no, no dice nada por el camino y solo te guía la baliza, si la tienes activada.")),
            si_no("baliza", tr("Baliza sonora del GPS"), tr("Un toque que suena desde la dirección que tienes que seguir. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza"] and app.mez.sonar("baliza", cat="interfaz", vol=0.8)),
            si_no("baliza_frente", tr("La baliza del GPS se afina al quedar de frente"),
                  tr("Con sí, que es lo de serie, cuando el punto al que te lleva la baliza queda delante de ti, justo después del toque de la baliza suena un segundo tono, limpio y agudo: "
                     "basta con girar hasta oírlo y seguir recto. Delante es hacia donde caminas o te has girado a pie, y hacia donde va el morro al volante. "
                     "El ángulo que cuenta como de frente está en el editor de mods. Con no, la baliza suena como siempre. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_frente"] and app.mez.sonar("baliza_frente", cat="interfaz", vol=0.7), depende="baliza"),
            lista_p("cuatro_lados", tr("Lo que tienes a los cuatro lados, con Mayúsculas K"),
                    {"uno_a_uno": tr("uno a uno, cada uno desde su lado"), "de_golpe": tr("todo en una frase, más deprisa")},
                    tr("Mayúsculas K, o en el mando el menú de acciones, dice lo más importante que tienes delante, a la derecha, detrás y a la izquierda, con su distancia: "
                       "un enemigo antes que un portal, tu destino, tu vehículo, los tuyos, un objeto, un lugar o tu marcador. Delante es hacia donde caminas o conduces. "
                       "Con uno a uno, que es lo de serie, cada lado se dice por separado y suena un toque desde ese lado; con todo en una frase, se dice de corrido y los toques van seguidos. "
                       "No es el escáner de W, A, S y D, que mira la calle en una dirección, ni el Tabulador, que es una lista. Lo que pesa cada cosa está en el editor de mods.")),
            lista_p("exploracion", tr("Cuánto has explorado de cada barrio"),
                    {"premio": tr("contarlo, con premio al recorrer un barrio entero"), "premio_toque": tr("con premio, y un toque suave en cada calle nueva"),
                     "contar": tr("solo contarlo, sin premio"), "no": tr("no")},
                    tr("El juego recuerda los tramos de calle que pisas, a pie o al volante. En el móvil, en Exploración, se oye el porcentaje de cada barrio y el tramo sin visitar más cercano, "
                       "que se marca en el GPS con Intro. Con premio, que es lo de serie, al recorrer entero un barrio suena una fanfarria y te llevas un dinero; hay también dos logros. "
                       "Con un toque suave, además suena un toque cada vez que pisas una calle nueva. Con solo contarlo, no hay premio. Con no, no se cuenta nada. "
                       "En un servidor en línea se cuenta, pero no hay premio en dinero.")),
            lista_p("protector_bordes", tr("Protector de bordes: el muelle, la orilla, la vía y el andén"),
                    {"impedir": tr("avisar e impedir caer"), "avisar": tr("solo avisar"), "no": tr("no")},
                    tr("A pie, al acercarte al borde del muelle o a la orilla, donde empieza el agua, suena un aviso desde el borde, el mando vibra y se dice a cuántos metros está. "
                       "También al acercarte a la vía del tren, al borde del andén y a la vía del tranvía cuando viene uno. Con avisar e impedir, que es lo de serie, no te deja caer al agua "
                       "ni meterte en la vía con el tren o el tranvía encima: si de verdad quieres, empuja hacia allí varias veces seguidas, soltando y volviendo a pulsar la flecha. "
                       "Con solo avisar, avisa, pero si sigues andando te caes. Con no, no avisa y te puedes caer. Caer al agua te deja en el mar, nadando, cerca del muelle: nada hasta él para salir. "
                       "Caminando solo, con la U, el personaje ya espera por su cuenta. Las distancias y las veces, en el editor de mods.")),
            lista_p("botin_suena", tr("El botín suena desde el suelo"),
                    {"todo": tr("todo, cada cosa con su sonido"), "dinero": tr("solo el dinero y los objetos de valor"), "armas": tr("solo las armas y la munición"), "no": tr("no suena")},
                    tr("Lo que sueltan los enemigos al caer suena en bucle desde donde está, con un sonido para cada tipo: el dinero y los objetos de valor, las armas y la munición. "
                       "Con todo, que es lo de serie, suena todo; con solo el dinero o solo las armas, lo demás calla; con no suena, el botín no suena, aunque sigue en el radar. "
                       "Se recoge al pasar por encima o con Intro, según la opción de recoger al pasar. Al cambiarlo se oye una muestra."),
                    muestra=lambda: cfg["botin_suena"] != "no" and app.mez.sonar({"armas": "loc_botin_arma"}.get(cfg["botin_suena"], "loc_botin_dinero"), cat="interfaz", vol=0.6)),
            si_no("balizas_varias", tr("Varias balizas a la vez"),
                  tr("El GPS tiene un solo destino, a propósito, y así sigue. Con sí, además suenan otras balizas, cada una con su timbre: tu casa de esta localidad, el marcador que elijas "
                     "como baliza en Marcadores personales y quien va contigo, que es tu acompañante, los de tu banda o un amigo en línea. Cada una se quita aparte justo debajo. "
                     "Suenan más despacio que la del GPS y callan cuando estás encima. Con no, que es lo de serie, solo suena la del GPS. Al activarla se oyen sus timbres."),
                  al_cambiar=lambda: cfg["balizas_varias"] and [app.mez.sonar(s, cat="interfaz", vol=0.6) for s in ("baliza_casa", "baliza_marcador", "baliza_companero")]),
            si_no("baliza_casa", tr("Baliza de tu casa"), tr("Con varias balizas, suena tu casa de esta localidad, la más cercana si tienes varias. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_casa"] and app.mez.sonar("baliza_casa", cat="interfaz", vol=0.6), depende="balizas_varias"),
            si_no("baliza_marcador", tr("Baliza de tu marcador elegido"),
                  tr("Con varias balizas, suena el marcador que elijas como baliza en el móvil, Marcadores personales, si está en esta localidad. Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_marcador"] and app.mez.sonar("baliza_marcador", cat="interfaz", vol=0.6), depende="balizas_varias"),
            si_no("baliza_companero", tr("Baliza de quien va contigo"),
                  tr("Con varias balizas, suena quien va contigo: tu acompañante de la vida social, los de tu banda (primero los que te esperan) o, si no, un amigo en línea. "
                     "Al activarla se oye una muestra."),
                  al_cambiar=lambda: cfg["baliza_companero"] and app.mez.sonar("baliza_companero", cat="interfaz", vol=0.6), depende="balizas_varias"),
            lista_p("agenda_avisos", tr("Recordatorios de la agenda"),
                    {"normal": tr("un rato antes y a la hora"), "pronto": tr("con más antelación y a la hora"), "solo_tuyos": tr("solo tus recordatorios"), "nada": tr("ninguno")},
                    tr("La agenda está en el móvil y junta lo que tiene día y hora: tus recordatorios y lo que pone el juego, como quedadas, misas, partidos, funciones, juicios, libros que devolver o cobros. "
                       "Con un rato antes y a la hora, avisa con su sonido media hora antes y al llegar la hora; con más antelación, hora y media antes. Lo que solo tiene día se avisa por la mañana. "
                       "Solo tus recordatorios calla lo del juego, y ninguno no avisa de nada: la agenda sigue en el móvil. Cámbialo con las flechas izquierda y derecha."),
                    muestra=lambda: cfg["agenda_avisos"] != "nada" and app.mez.sonar("agenda_aviso", cat="interfaz")),
            si_no("agenda_al_cargar", tr("Decir lo pendiente al cargar la partida"),
                  tr("Con sí, al cargar una partida, después de dónde estás, la hora y el objetivo, se dice cuántas cosas te quedan hoy en la agenda y cuál es la primera.")),
            si_no("anunciar_lugares", tr("Anunciar los lugares al llegar a su puerta"),
                  tr("Con sí, al llegar a la puerta de un lugar se dice cuál es y, si allí empieza una misión, que puedes empezarla con Intro. Con no, no se dice nada al llegar.")),
            si_no("anunciar_cruces", tr("Anunciar los cruces"),
                  tr("Con sí, a pie suena un toque al llegar a un cruce y se dice dónde estás; al volante se avisa del cruce que viene y de con qué calle es. Con no, los cruces no se anuncian.")),
            si_no("anunciar_barrios", tr("Anunciar los cambios de barrio"),
                  tr("Con sí, cada vez que pasas a otro barrio se dice su nombre. Con no, no se dice, y la tecla N te dice dónde estás cuando quieras.")),
            si_no("describir_zonas", tr("Describir cada barrio la primera vez que entras"),
                  tr("La primera vez que pisas un barrio, además de su nombre, el juego dice cómo es. Las demás veces solo dice el nombre. La tecla N lo repite cuando quieras."), depende="anunciar_barrios"),
            si_no("anunciar_superficie", tr("Anunciar los cambios de suelo"), tr("Dice acera, calzada, césped o arena cada vez que cambia el suelo que pisas.")),
            si_no("localizador", tr("Sonido propio de cada lugar cercano"), tr("Cada tipo de lugar suena de una manera cuando pasas cerca. Al activarlo se oye una muestra, la de un bar. En el menú principal, Aprender los sonidos los tiene todos."),
                  al_cambiar=lambda: cfg["localizador"] and app.mez.sonar("lugar_bar", cat="interfaz", vol=0.8)),
            si_no("semaforos", tr("Semáforos acústicos en los cruces"), tr("A pie, en los cruces con semáforo se oye si puedes cruzar. Al activarlo se oye una muestra."),
                  al_cambiar=lambda: cfg["semaforos"] and app.mez.sonar("semaforo_pio", cat="interfaz", vol=0.8)),
            si_no("semaforos_coche", tr("Semáforos al conducir"),
                  tr("Con sí, cuando conduces tú, sin el piloto del GPS, se dice si el semáforo del próximo cruce está en rojo o en verde, con un sonido para cada uno, "
                     "y si cambia mientras te acercas o esperas. Vale en conducción asistida y en la libre, yendo recto por una calle. Al activarlo se oye una muestra, la del rojo."),
                  al_cambiar=lambda: cfg["semaforos_coche"] and app.mez.sonar("semaforo_rojo", cat="interfaz", vol=0.8)),
            lista("orden_lugares", tr("Orden de la lista de lugares"),
                  tr("Cómo se ordenan los lugares en la lista del móvil, la L: en orden alfabético, que es como viene, o de más cerca a más lejos, para encontrar enseguida "
                     "la gasolinera, el taller o el hospital más próximos. Dentro de la lista, el Tabulador, o el botón Vista, Crear o Share del mando, cambia de uno a otro.")),
            lista("dia_semana", tr("Cómo se dicen los días"),
                  tr("Con la T y en los avisos del día. Con su nombre y su número, que es como viene; solo con el número, como antes; o solo con el nombre. "
                  "La partida empieza en lunes, y los locales que cierran algún día, con los horarios activados, cierran según el día de la semana.")),
        ], tr("GPS, baliza, anuncios y sonidos de orientación.")),
        seccion(tr("Combate y dificultad"), [
            lista("dificultad", tr("Dificultad"), tr("Cambia el daño que recibes.")),
            lista("punteria", tr("Ayuda de puntería"),
                  tr("Completa: al disparar se apunta sola al enemigo más cercano que esté a tu alcance. Manual: tienes que estar encarado hacia el enemigo para darle. "
                     "A mano, para quien quiera reto: sin fijado; con un arma de fuego en la mano y a pie, la A y la D, o la palanca derecha a los lados, giran la mira poco a poco, "
                     "y un clic suena más deprisa y más agudo cuanto más cerca está la mira del enemigo; en el blanco suena un doble toque, y entonces disparas. "
                     "Si no hay nadie delante de la mira, la bala se pierde. Mientras apuntas a mano, la A y la D no hacen de escáner. Al caminar, la mira vuelve hacia donde caminas. "
                     "Al volante sigue el fijado con la Q. Lo de serie es completa.")),
            lista_p("avisos_amenaza", tr("Aviso del golpe que viene y de que te apuntan"),
                    {"todo": tr("los golpes y quien te apunta"), "todo_voz": tr("los golpes y quien te apunta, diciendo desde dónde"), "golpes": tr("solo los golpes"), "no": tr("no")},
                    tr("Justo antes de que un enemigo te dé un golpe cuerpo a cuerpo suena un silbido desde donde está y el mando vibra: agáchate en ese momento, con la X o el botón de agacharte, "
                       "y lo esquivas. Cuando un enemigo te encañona, antes de disparar, suena un aviso desde donde está el tirador. Con los golpes y quien te apunta, que es lo de serie, suenan los dos; "
                       "diciendo desde dónde, además se dice hacia dónde está quien te apunta, como mucho cada pocos segundos; con solo los golpes, solo el silbido; con no, nada y no se puede esquivar. "
                       "Los segundos, en el editor de mods. Al cambiarlo se oye una muestra."),
                    muestra=lambda: cfg["avisos_amenaza"] != "no" and app.mez.sonar("tono_golpe", cat="interfaz", vol=0.7)),
            si_no("invulnerable", tr("Asistencia: no recibir daño"), tr("Para explorar sin preocuparte de nada.")),
            si_no("sin_policia", tr("Asistencia: sin policía"), tr("Los delitos no cuentan y nadie te persigue.")),
            si_no("aviso_acierto", tr("Aviso al dar en el blanco"), tr("Cada vez que aciertas a un enemigo o a un vehículo suena un toque agudo y el mando da un golpe corto. Al fijar un objetivo con la Q, el mando también avisa."),
                  al_cambiar=lambda: cfg["aviso_acierto"] and app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=2.0)),
            si_no("acierto_segun_vida", tr("El acierto suena según la vida que le queda"),
                  tr("Con el aviso al dar en el blanco puesto, el toque suena más agudo cuanto menos vida le queda a quien le das: grave si está entero y muy agudo si está a punto de caer. Al activarlo se oyen los dos extremos."),
                  al_cambiar=lambda: cfg["acierto_segun_vida"] and (app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=1.5), app.mez.sonar("tono_objetivo", cat="interfaz", vol=0.45, tono=3.2))),
            lista_p("fijado_estado", tr("Decir cómo va el enemigo fijado"),
                    {"normal": tr("al fijarlo y cada vez que cambia"), "poco": tr("solo al fijarlo"), "nada": tr("solo con la tecla Inicio")},
                    tr("Si está entero, tocado, malherido, a punto de caer o huyendo. Al fijarlo con la Q se dice; con la opción de serie, también cada vez que cambia. "
                       "La tecla Inicio lo dice siempre, con los metros a los que está. Cámbialo con las flechas izquierda y derecha.")),
            si_no("disparo_alterno", tr("Disparo automático con una pulsación"),
                  tr("Con un arma automática, una pulsación de Espacio, o de Control al volante, empieza a disparar en ráfaga sin mantenerla, y otra pulsación para. "
                     "También para al cambiar de arma, al subir o bajar del vehículo y al quedarte sin munición. Con no, se mantiene pulsada, como siempre.")),
            si_no("fuego_amigo", tr("Fuego amigo: puedes herir a tu perro, a tus guardaespaldas y a tu banda"),
                  tr("Con sí, que es lo realista, tus balas y tus explosivos les hacen daño: el perro te coge miedo hasta que hagáis las paces, y tu gente aguanta dos avisos antes de volverse contra ti. "
                  "Con no, no se les puede apuntar ni herir, ni por accidente.")),
            lista_p("aliados_policia", tr("Tus aliados y la policía"),
                    {"defensa": tr("solo se defienden si la policía os dispara"), "nunca": tr("nunca disparan a la policía si no se lo ordenas"),
                     "siempre": tr("disparan a la policía como a cualquier enemigo, como antes")},
                    tr("Cámbialo con las flechas. Qué hacen tu banda y tus guardaespaldas cuando te busca la policía. Con «solo se defienden», que es lo de serie, no disparan a los agentes "
                       "salvo que la policía os esté disparando, y la búsqueda que te cae es solo una parte. Con «nunca», no lo hacen por su cuenta. Con «siempre», disparan a cualquier "
                       "agente que te busque y la búsqueda te cae entera. En cualquier caso, si en el vehículo les ordenas con Mayúsculas J que disparen también a la policía, lo hacen, "
                       "y te cuenta como si lo hicieras tú. Cada vez que disparan a un agente, el juego lo dice.")),
            lista("escolta_misiones", tr("Las misiones se ajustan a tu escolta"),
                  tr("Con toda tu banda y dos guardaespaldas, las misiones se hacían solas. Con esta opción, cuando llegas a una misión con gente a tu lado, te esperan algunos enemigos más, "
                  "que aguantan más y apuntan mejor, según cuántos lleves. El primero de los tuyos no cuenta, y hay un tope para que ninguna misión se vuelva imposible. "
                  "Moderado, que es lo de serie: como mucho la mitad más de enemigos. Fuerte: como mucho el doble. No: te esperan siempre los mismos. "
                  "No cuenta en los tutoriales ni en un servidor en línea. El juego te avisa cuando la oposición sube por tu escolta.")),
            si_no("ayuda_persecucion", tr("Ayuda en las persecuciones"),
                  tr("Para las misiones en las que hay que perseguir un vehículo o seguir a alguien a pie. Con sí, que es lo de serie, el juego te dice más a menudo por dónde va, "
                  "con la calle y hacia dónde tira, y te canta cada giro; quien huye afloja antes si te quedas atrás, tienes algo más de tiempo cuando hay un límite, "
                  "y a pie se tarda un poco más en perder de vista a quien sigues. Es una ayuda suave: la persecución sigue habiendo que hacerla. "
                  "Con no, todo va como siempre: menos avisos y sin esas ventajas. No cuenta en un servidor en línea.")),
            lista_p("mision_fallida_margen", tr("Al fallar una misión, el Espacio espera un momento"),
                    {"no": tr("no, elige al momento, como antes"), "corto": tr("un momento corto"), "normal": tr("un momento"), "largo": tr("un momento largo")},
                    tr("Si fallas una misión en pleno tiroteo, el menú de la misión fallida sale mientras sigues pulsando Espacio para disparar. Con esta opción, el Espacio no elige nada "
                       "durante un momento después de abrirse ese menú, para que no elijas sin querer; Intro y las flechas funcionan siempre. Con un momento, que es lo de serie, "
                       "son {n} segundos; con un momento corto, {c}; con uno largo, {l}; con no, el Espacio elige al momento, como antes. "
                       "Además, saltarte una misión siempre pide confirmarlo y nunca es la primera opción. Las cifras se cambian en el editor de mods.").format(
                        **__import__("juego.accesibilidad", fromlist=["x"]).margenes_txt())),
            *__import__("juego.mision_al_entrar", fromlist=["x"]).opciones(lista_p),      # preguntar si haces la misión o solo entras (1.8.4, foro)
            *__import__("juego.accesibilidad", fromlist=["x"]).opciones(app, Opcion),     # la velocidad del juego, el tiempo de más y los reflejos (1.8.3)
            si_no("guardias_robo", tr("Los guardias reaccionan al robo"),
                  tr("Para las misiones de sigilo en las que llegas sin que te oigan hasta algo que vigilan y lo coges. Con no, que es lo de serie, al cogerlo el paso queda hecho "
                  "y los vigilantes siguen con su ronda, como siempre: estas misiones están pensadas para no pelear, y la historia de algunas lo cuenta así. "
                  "Con sí, al cogerlo suena la alarma y los vigilantes que quedan van a por ti, armados: el paso no se da por hecho hasta que les das esquinazo, "
                  "alejándote de todos, o no queda ninguno en pie. Tabulador te dice cuántos te persiguen y a qué distancia.")),
            si_no("mod_enemigos", tr("Modificador: enemigos más duros"), tr("Los enemigos de las misiones aguantan la mitad más. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa.")),
            si_no("mod_policia", tr("Modificador: policía más severa"), tr("Cada delito cuenta la mitad más, así que la búsqueda sube antes. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa."), depende=CON_POLICIA),
            si_no("mod_dinero", tr("Modificador: misiones peor pagadas"), tr("Las misiones pagan la mitad. Cada modificador activo te hace ganar experiencia un veinticinco por ciento más deprisa.")),
            si_no("vida_realista", tr("Vida realista: hambre, sed, sueño e higiene"), tr("Hay que comer, beber, dormir y lavarse. Con hambre, con sed o con sueño vas más despacio y apuntas peor, y si los ignoras pierdes salud. "
                  "Se bebe en bares, tiendas y en tu cocina; la ducha, en tu casa o en un hotel. Ir sucio baja el ánimo. La tecla V te dice cómo estás, y Mayúsculas V, solo eso. "
                  "Además de comer fuera o pedir a domicilio, puedes hacer la compra en las tiendas de comida, guardarla en la cocina de tu casa y cocinar: es lo que más alimenta y lo más barato. "
                  "En las partidas locales los NPC también tienen necesidades, gastan su propio dinero y buscan comida, bebida, descanso o aseo cuando su trabajo y el combate lo permiten. "
                  "Los pasajeros reales conservan sus necesidades sin abandonar el vehículo. Los trucos personales no satisfacen las necesidades de los demás.")),
            _clave(Opcion(lambda: tr("Velocidad de envejecimiento: {n} días de edad por día del calendario").format(n=cfg["velocidad_edad"]),
                   ajuste=lambda d: __import__("juego.ciclo_vida", fromlist=["x"]).cambiar_velocidad(app, d),
                   ayuda=tr("Con vida realista, 1 equivale a un año de edad por año del calendario. Puedes elegir 0,1, 1, 12, 365 o 3650. El día de la marmota detiene el envejecimiento normal. La muerte natural permite continuar como un hijo real adulto; sin hijos empieza Nueva partida conservando lo ganado con tus preferencias guardadas.")), "velocidad_edad"),
            si_no("brotes_ficticios", tr("Brotes de enfermedades ficticias"),
                  tr("En la simulación local puede aparecer fiebre brava. La enfermedad es inventada; los enfermos pueden recuperarse, recibir cuidados o morir. Los trucos de inmunidad y de inmortalidad solo protegen al jugador.")),
            si_no("brotes_delictivos", tr("Plagas ficticias provocadas por criminales"),
                  tr("Permite acciones criminales abstractas del jugador y de los NPC para iniciar brotes. La opción Edad, salud y familia del teléfono permite hacerlo por 5000 euros; los testigos pueden denunciar al responsable.")),
            *__import__("juego.cafeina", fromlist=["x"]).opciones(lista_p, D),      # el café y las bebidas energéticas contra el sueño (1.8.4, foro)
            *__import__("juego.caos", fromlist=["x"]).opciones(lista_p, si_no, D),      # atacar a la gente y destrozar vehículos, con consecuencias (1.8.4, issue 92)
        ], tr("Dificultad, puntería y asistencias.")),
        seccion(tr("La calle: gente, policía y bandas"), [
            si_no("sucesos", tr("Sucesos callejeros al azar"), tr("Atracos, pandilleros y maletines perdidos que aparecen de vez en cuando por la calle.")),
            dep.marcar(Opcion(tr("Qué sucesos callejeros salen"), lambda: menu_sucesos(app),
                              ayuda=tr("Cada suceso, del juego y de tus mods, con sí o no: por ejemplo, los maletines sí y los atracos no. Algunas localidades solo admiten unos cuantos.")),
                       None, tr("Qué sucesos callejeros salen"), "sucesos"),
            si_no("defensa_propia", tr("Defensa propia: defenderte de quien te ataca primero no es delito"),
                  tr("Con sí, responder a una persona que te atacó primero sin provocación es defensa propia, también si es policía o participa en una misión. Se aplica al combate cuerpo a cuerpo, a los disparos devueltos, a los explosivos y al fuego contra ese agresor. "
                  "Herir a otras personas inocentes o dañar bienes sigue teniendo sus consecuencias; no borra delitos anteriores. Atacar primero no se convierte en defensa propia. Con no, se aplican las reglas ordinarias de delitos.")),
            si_no("frases_reacciones", tr("Decir cuándo la gente huye o se aparta"),
                  tr("Los gritos y las quejas de la gente, con voz de hombre o de mujer, se oyen siempre. Con sí, además el juego dice con palabras quién sale corriendo o se aparta y hacia dónde, "
                  "como mucho una vez cada pocos segundos; si son varios, lo dice de una vez. Con no, solo se oyen.")),
            lista("charla_peatones", tr("Gente que habla al pasar"),
                  tr("Al pasar a pie o despacio junto a dos personas, a veces se oye lo que van diciendo: una frase suelta y, a veces, la respuesta. Nunca en mitad de una persecución, de una pelea o de una escena. "
                  "Elige cuánto: nunca, pocas veces, que es una cada dos o tres minutos como mucho, de vez en cuando, o a menudo.")),
            si_no("gente_actua", tr("La gente con la que hablas también actúa"),
                  tr("Con sí, después de hablar contigo una persona puede hacer algo por su cuenta, según su carácter y la confianza que te tenga: acompañarte un rato si le has caído bien, "
                  "darte un puñetazo si insistes después de haberla ofendido, o denunciarte si la insultas. Lo decide el juego, sin inteligencia artificial. "
                  "Con no, la gente solo habla, como antes. Pedir un favor y proponer a alguien que se una a tu banda están siempre en la conversación, porque eso lo eliges tú.")),
            si_no("soltar_municion", tr("Los enemigos caídos sueltan munición"),
                  tr("Con sí, un enemigo que llevaba un arma de fuego igual que una de las tuyas deja a veces en el suelo munición de esa arma. Se recoge sola al pasar a pie por encima, como el dinero, "
                  "y se oye un cargador. Con no, solo sueltan dinero, como antes.")),
            si_no("recoger_al_pasar", tr("Recoger al pasar por encima lo que hay en el suelo"),
                  tr("Con sí, que es como viene, el dinero, la munición, las armas y los objetos de valor que sueltan los enemigos se recogen solos al pasar a pie por encima. "
                  "Con no, se recogen con Intro al lado, y nada se te mete en la mochila sin querer. Lo que suelta alguien que te ha atacado cuenta como robado: "
                  "en la casa de empeños dan menos por ello, y si te detienen, te lo quitan; al recogerlo, el juego lo dice.")),
            si_no("soltar_armas", tr("Dificultad: los enemigos caídos sueltan a veces su arma"),
                  tr("Con sí, un enemigo caído deja a veces en el suelo el arma que llevaba, si tú no la tienes: te la quedas al pasar por encima. Hace el juego más fácil y la armería menos necesaria, "
                  "por eso viene apagada. En un servidor en línea no cuenta.")),
            si_no("atropellos_realistas", tr("Atropellos realistas: según la masa y la velocidad del vehículo"),
                  tr("Con sí, que es lo de serie, cuenta qué te arrolla y a qué velocidad. Un tren, un tranvía, un camión o un autobús lanzados te matan casi siempre; un coche rápido puede matarte; "
                  "una moto o una bicicleta te dejan malherido. Puedes quedarte con una pierna rota, que te hace cojear y no te deja correr, un brazo roto, que te hace apuntar peor, "
                  "costillas rotas o una herida que sangra hasta que la taponas con un botiquín. Todo se cura solo con los días, o en un hospital pagando. La tecla V dice lo que tienes. "
                  "Con no, un atropello solo quita algo de salud, como antes. Los números, las clases de vehículo y las lesiones están en los datos y en el editor de mods. "
                  "En las partidas locales los NPC también sufren impactos, lesiones y hemorragias según la masa y la velocidad reales. Tus protecciones personales no se extienden a todos los peatones.")),
            si_no("coches_obstaculo", tr("A pie, los vehículos parados no se atraviesan"),
                  tr("Con sí, que es lo de serie, un coche aparcado o parado es un obstáculo, como una pared: si andas contra él suena el golpe contra la chapa y no pasas; rodéalo. "
                  "Antes de llegar suena un aviso corto desde el coche, y el escáner, con W, A, S y D, también lo avisa. Los que circulan te atropellan, como siempre. Caminando solo, con la U, el personaje los rodea por su cuenta. "
                  "Con no, se pasa a través de los coches, como antes.")),
            si_no("bomberos_acuden", tr("Bomberos que acuden a los incendios"),
                  tr("Con sí, que es lo de serie, cuando un vehículo revienta sus restos se quedan ardiendo un rato, y un local que arde también: se oye el fuego y quema si te acercas. "
                  "Al poco llega un camión de bomberos con su sirena, apaga el fuego con la manguera y se va. Si conduces un camión de bomberos, la X abre la manguera, "
                  "y puedes apagarlo tú, o salvar un coche en llamas antes de que explote. Las llamas también dañan a los NPC y vehículos locales que alcanzan, respetando su altura. "
                  "Tus protecciones personales no hacen invulnerables a los demás. Con no, los restos desaparecen como antes. Solo jugando en solitario.")),
            si_no("bomberos_manguera", tr("De bombero, el fuego lo apagas tú con la manguera"),
                  tr("Con sí, que es lo de serie, en el trabajo de bombero el fuego al que acudes no se apaga solo al llegar: sigue hasta que abres la manguera con la X y lo apagas. "
                  "Y si vas al volante de un camión de bomberos, los fuegos de la calle son tuyos: te llega el aviso, no se apagan solos y el camión de la calle no sale. "
                  "Con no, como antes: basta con pararte junto al incendio unos segundos. Solo jugando en solitario.")),
            si_no("ambulancias", tr("Ambulancias que acuden cuando hay heridos"),
                  tr("Con sí, un rato después de un tiroteo o de un atropello llega una ambulancia con la sirena, se arrima a la acera, los sanitarios atienden y se va. Es ambiente: no te persigue, no te atropella y no cambia nada. "
                  "Solo jugando en solitario.")),
            si_no("patrullas_calle", tr("Patrullas de policía circulando por la calle"),
                  tr("Con sí, algún coche patrulla hace su ronda por las calles aunque nadie te busque, como en los servidores en línea. Ven los delitos que cometas cerca, y con las normas de tráfico activadas "
                  "son quienes ponen las multas. Si te atacan y hay una cerca, acude. Con no, la policía solo aparece cuando te busca. En un servidor con policía común las lleva el servidor."), depende=CON_POLICIA),
            si_no("multas", tr("Multa o soborno cuando te cogen por poco"),
                  tr("Con uno o dos niveles de búsqueda y dinero suficiente, cuando un agente te coge puedes pagar la multa en el acto, intentar sobornarle o dejarte detener. Con no, te detienen siempre, como antes."), depende=CON_POLICIA),
            lista_p("busqueda_laboratorio", tr("Si arde un laboratorio tuyo sin ti"),
                    {"relacionan": tr("te buscan solo si te relacionan con él"), "nunca": tr("nunca te buscan por eso"), "siempre": tr("te buscan siempre, como antes")},
                    tr("Cámbialo con las flechas. Cuando uno de los tuyos cocina en un laboratorio y se le quema estando tú en otra parte, el juego cuenta lo que ha pasado y que la policía investiga. "
                       "Con «si te relacionan», que es lo de serie, la búsqueda solo te cae a veces, más si el cocinero no te es leal. Con «nunca», no te cae. Con «siempre», te cae siempre, como antes. "
                       "Si estás allí mismo, te pueden ver como en cualquier delito.")),
            si_no("controles_pinchos", tr("Controles de carretera y bandas de pinchos"),
                  tr("Con sí, que es lo de serie, cuando te buscan mucho y vas en un vehículo la policía se adelanta mirando hacia dónde vas: corta la calle por delante con patrullas cruzadas, "
                  "y lo avisa el juego con los metros y el nombre de la calle; el control suena desde donde está. Puedes desviarte antes de llegar o romperlo a toda velocidad, "
                  "pero te hace daño y sube la búsqueda. Otras veces una patrulla tira una banda de pinchos en tu carril: cámbiate de carril o gira; si la pisas, revienta una rueda, "
                  "el coche frena peor y no pasa de media velocidad. Los neumáticos reforzados del taller aguantan mejor. Con no, nada de esto. En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("perros_policia", tr("Perros policía"),
                  tr("Con sí, que es lo de serie, si vas a pie y te buscan mucho, la policía suelta un perro: se le oye ladrar y acercarse. Si te alcanza te muerde, vas más despacio un rato "
                  "y a veces te tira al suelo. Se le despista subiendo a un vehículo, entrando en un edificio, metiéndote en el agua o corriendo lejos hasta que se cansa; "
                  "si llevas pienso, a veces se para a comérselo. Herirle es delito. En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("unidades_especiales", tr("Unidades especiales con el nivel de búsqueda más alto"),
                  tr("Con sí, que es lo de serie, al nivel más alto llegan furgones blindados con agentes muy armados, en el mar te persiguen lanchas de la policía, "
                  "y la policía corta con controles las carreteras que salen de la localidad: para salir hay que romperlos o despistarlos antes. Con no, el nivel más alto es como antes. "
                  "En un servidor con policía común no sale."), depende=CON_POLICIA),
            si_no("radio_policia", tr("Radio de la policía, con un escáner o en una patrulla robada"),
                  tr("Con sí, que es lo de serie, si llevas un escáner de frecuencias, que se compra en algunas tiendas y bazares, o vas en un coche de la policía robado, cuando te buscan oyes la radio de la policía: "
                  "un chasquido de la emisora y el lector dice lo que hablan. Describen tu vehículo y su color o tu ropa, hacia dónde vas y por qué calle, y avisan de los controles, los pinchos, los refuerzos "
                  "y de cuando te pierden. Sirve para saber dónde te buscan. Funciona también en un servidor en línea, salvo lo que lleva allí el servidor."), depende=CON_POLICIA),
            si_no("helicoptero_policia", tr("Helicóptero de la policía con el nivel de búsqueda más alto"),
                  tr("Con sí, al llegar al nivel 5 acude un helicóptero: se le oye llegar y dar vueltas por encima de ti, y te habla por el altavoz. Mientras te tenga localizado no puedes despistar a la policía. "
                  "Te pierde si te pegas a una fachada unos segundos o entras en un edificio, y no te reconoce si cambias de vehículo sin que te vea. Se le puede derribar con un rifle o un explosivo, "
                  "pero entonces la policía tarda el doble en olvidarte y el helicóptero se paga al ser detenido. Hace el nivel 5 bastante más difícil: por eso viene apagado. "
                  "En un servidor con policía común no sale."), depende=CON_POLICIA),
            *__import__("juego.policia_golpes", fromlist=["x"]).opciones(lista_p, si_no, D, depende=CON_POLICIA),      # la policía en los golpes (1.8.4, issue 90)
            *__import__("juego.suplantacion", fromlist=["x"]).opciones(lista_p, si_no, D, depende=CON_POLICIA),      # el disfraz de policía y la placa de un agente muerto (1.8.4, foro)
            si_no("oficio_policia", tr("Modo: poder trabajar de policía"),
                  tr("Con sí, en las comisarías puedes ingresar en la policía y, ya de agente, empezar un turno: te dan un coche patrulla y la emisora te pasa avisos de robos, peleas, "
                  "conductores temerarios y persecuciones. Los resuelves dando el alto, reduciendo, deteniendo o multando, cobras por cada uno y asciendes. De servicio, la fuerza contra los sospechosos no es delito; "
                  "cualquier otro delito te cuesta un apercibimiento o la placa. Con no, que es lo de siempre, nada de esto aparece. Solo jugando en solitario.")),
            si_no("policia_guia", tr("De servicio, guía para parar a un conductor"),
                  tr("Con sí, que es lo de serie, mientras sigues a un conductor temerario el juego te dice a cuántos metros va, cuándo ya le llevas detrás con la sirena, que se está dando cuenta, "
                  "si se te aleja y, cuando para, dónde te espera y cuándo estás a su lado para pulsar Intro; y un pitido sale de su coche, más rápido cuanto más cerca. "
                  "Con no, solo te lo dice la O cuando la pulsas. Con el oficio de policía apagado no hace nada. "
                  "Vale también cuando alguien de un aviso huye a pie: el pitido sale de él mientras le sigues."), depende="oficio_policia"),
            lista_p("policia_tope", tr("De agente, al llegar al tope de apercibimientos"),
                    {"expulsion": tr("expulsión, pierdes la placa"), "suspension": tr("suspensión de empleo y sueldo unos días"),
                     "curso": tr("suspensión más corta y un curso de reciclaje")},
                    tr("Qué pasa cuando, de agente, llegas al tope de apercibimientos por faltas estando de servicio. Con expulsión, lo de antes: te quitan la placa, "
                       "no puedes volver a ingresar en unos días y empiezas desde agente en prácticas. Con suspensión de empleo y sueldo, que es lo de serie, no puedes entrar de servicio "
                       "los días que elijas debajo; luego vuelves con tu rango y tu historial, y sin apercibimientos. Con suspensión más corta y un curso, la suspensión dura la mitad, "
                       "pero para volver tienes que hacer un curso de reciclaje de unas horas en cualquier comisaría. Un delito muy grave de servicio te quita la placa sin más, según «De agente, el rigor de asuntos internos». "
                       "Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_suspension_dias", tr("Días de suspensión"),
                    {1: tr("1 día"), 2: tr("2 días"), 3: tr("3 días"), 5: tr("5 días"), 7: tr("7 días"), 14: tr("14 días")},
                    tr("Cuántos días dura la suspensión de empleo y sueldo al llegar al tope de apercibimientos: 1, 2, 3, 5, 7 o 14. De serie, 3. Con el curso de reciclaje, "
                       "la mitad, redondeando hacia arriba. Solo se ve si al llegar al tope no te expulsan."),
                    depende=D("policia_tope", "oficio_policia", cuando=lambda c: c["oficio_policia"] and c["policia_tope"] != "expulsion")),
            lista_p("policia_caducan", tr("De agente, los apercibimientos caducan"),
                    {"nunca": tr("nunca, se quedan para siempre"), "lento": tr("despacio"), "normal": tr("normal"), "rapido": tr("deprisa")},
                    tr("Si los apercibimientos se borran con el tiempo. Con nunca, lo de antes: se acumulan hasta el tope. Con despacio, se borra uno cada {sl} avisos resueltos sin faltas "
                       "o cada {dl} días sin ninguna falta; con normal, que es lo de serie, cada {sn} avisos o cada {dn} días; con deprisa, cada {sr} avisos o cada {dr} días. "
                       "Lo que pase antes. Las cifras se cambian en el editor de mods.").format(
                        sl=POL.entero("caduca_servicios_lento"), dl=POL.entero("caduca_dias_lento"), sn=POL.entero("caduca_servicios_normal"),
                        dn=POL.entero("caduca_dias_normal"), sr=POL.entero("caduca_servicios_rapido"), dr=POL.entero("caduca_dias_rapido")), depende="oficio_policia"),
            lista_p("policia_rigor", tr("De agente, el rigor de asuntos internos"),
                    {"normal": tr("normal"), "estricto": tr("estricto"), "tolerante": tr("tolerante")},
                    tr("Cómo se toma asuntos internos lo que haces estando de servicio. Defenderte de quien te ataca, aunque no sea del aviso, y parar a los sospechosos nunca es falta. "
                       "Con normal, que es lo de serie, un mismo lance cuenta como una sola falta, aunque dispares varias veces; solo te quitan la placa sin más por algo muy grave, "
                       "como matar a alguien de la calle o agredir a otro agente. Con estricto, como antes: cada falta cuenta aparte y cualquier delito serio te quita la placa. "
                       "Con tolerante, nada te quita la placa de golpe, todo se queda en apercibimientos, y de los excesos en un aviso solo cuenta abatir a quien se había rendido o no se resistía; "
                       "parar a golpes a un conductor que no huía o detenerle cuando paró te lo dicen, pero no te lo apuntan. "
                       "Al cerrar un aviso con un exceso, el juego te dice siempre qué hiciste de más. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("avisos_suben", tr("De agente, los avisos suben de dificultad y de paga"),
                    {"normal": tr("sí, poco a poco"), "suave": tr("sí, pero más despacio"), "no": tr("no, todos iguales")},
                    tr("Cada pocos avisos resueltos sube tu nivel: los avisos pagan más, dan menos tiempo para llegar y, en los robos, hay más atracadores. Al subir, la emisora te lo dice. "
                       "Con sí, poco a poco, que es lo de serie, como está en los datos; con más despacio, la mitad de rápido; con no, todos los avisos son iguales, como antes. "
                       "Las cifras se cambian en el editor de mods."), depende="oficio_policia"),
            si_no("policia_bandas", tr("De agente, operaciones contra las bandas"),
                  tr("Con sí, que es lo de serie, en cualquier comisaría tienes la unidad contra las bandas: con rango, te infiltras en una banda para sacar información, "
                     "entras en uno de sus puntos en una redada, que la debilita en su territorio, y, sabiendo bastante de ellos, detienes a su cabecilla: la banda queda "
                     "desarticulada unos días, sus barrios están más tranquilos y no va a por ti ni a por los tuyos. Cada operación es una misión, se paga, cuenta para "
                     "ascender y solo hay una al día. En ellas, disparar a los de la banda no es delito. Con no, no hay unidad. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_sobornos", tr("De agente, sobornos y compañeros corruptos"),
                    {"normal": tr("normal"), "pocos": tr("pocos"), "muchos": tr("muchos"), "nunca": tr("nunca")},
                    tr("Con rango, de vez en cuando una banda te ofrece dinero por mirar hacia otro lado: arriba del móvil lo aceptas, y asuntos internos se puede enterar, "
                       "o lo denuncias, y te gratifican. Más arriba en el escalafón puedes descubrir a un compañero corrupto que avisa a una banda antes de tus redadas: "
                       "en la unidad contra las bandas le denuncias, le sigues para reunir pruebas o te callas y cobras tu parte. Con normal, que es lo de serie, pasa de vez en cuando; "
                       "con pocos, menos; con muchos, más; con nunca, no pasa. Solo jugando en solitario."), depende="oficio_policia"),
            lista_p("policia_represalias", tr("De agente, represalias contra ti y los tuyos"),
                    {"normal": tr("normal"), "pocas": tr("pocas"), "muchas": tr("muchas"), "nunca": tr("nunca")},
                    tr("Al subir de rango, al golpear a una banda en una operación o al denunciar a quien te soborna, la banda puede devolvértela: te avisan y, al rato, "
                       "una emboscada en la calle; o se llevan tu coche aparcado; o van a por tu pareja o tus hijos, con la amenaza de «Tu familia en peligro», si la tienes "
                       "activada; o el compañero corrupto que sabe que le vigilas te denuncia con pruebas falsas. Una banda desarticulada no puede. "
                       "Con normal, que es lo de serie, a veces; con pocas, menos; con muchas, casi siempre tras un golpe fuerte; con nunca, no hay represalias. Solo jugando en solitario."),
                    depende="oficio_policia"),
            si_no("agente_especial", tr("Agente especial de reserva"),
                  tr("Con sí, que es lo de serie, si eres agente con rango suficiente, o vives honradamente y te llevas bien con la policía, en la comisaría puedes pasar a la reserva "
                     "como agente especial. De vez en cuando te llega al móvil un encargo especial: seguir a alguien, vigilar un sitio, detener a un fugitivo o proteger a un testigo. "
                     "Arriba del móvil lo aceptas o lo rechazas; caduca a las pocas horas. Cada encargo cumplido se paga y te acerca a la placa siguiente, que paga más. "
                     "Con no, no hay reserva. En un servidor en línea no hay.")),
            lista_p("encargos_especiales", tr("Cuántos encargos especiales"),
                    {"normal": tr("normal"), "pocos": tr("pocos"), "muchos": tr("muchos")},
                    tr("Cada cuánto te llega un encargo de la reserva: normal, que es lo de serie, pocos o muchos. Solo de día."),
                    depende="agente_especial"),
            si_no("caza_pistas", tr("Cazarrecompensas: pistas de los vecinos y rastro"),
                  tr("Con sí, que es lo de serie, cuando buscas a alguien del tablón de recompensas, mientras recorres la zona que marca el GPS los vecinos te dan pistas cada poco y la zona se estrecha "
                  "hasta dar con él; y cerca de su escondite oyes su rastro y te avisan. Con no, tienes que buscarle por la zona tú solo, y preguntar a la gente con la J. Vale también en un servidor en línea.")),
            si_no("guerra_calle", tr("Modo: guerra de barrios en la calle"),
                  tr("Con no, que es lo de siempre, los barrios se conquistan y se defienden desde el móvil, en Territorios. Con sí, cada barrio de las ciudades es de una banda y los suyos andan por sus calles. "
                  "Un barrio se conquista yendo allí: al tumbar a dos de los suyos, o plantándoles cara desde el móvil cuando ya estás dentro, la banda viene a por ti en tres oleadas. Tu propia banda acude a ayudarte. "
                  "No hay que salir del barrio hasta acabar. Y cuando ataquen un barrio tuyo, lo defiendes entrando en él. En un servidor en línea no cuenta: allí los barrios son de las bandas de los jugadores.")),
            lista("reconquista", tr("Las bandas intentan reconquistar tus barrios"),
                  tr('Jugando sin conexión, conquistar no es el final: cuando tienes todos los barrios de una ciudad, o muchos sin tenerlos todos, las bandas vencidas se rehacen y, pasados unos días de calma, intentan recuperarlos. Te avisan del asalto y tienes unas horas para ir a defender el barrio en persona o para enviar a tu gente desde el móvil; si no haces nada, lo pierdes. Te preparas en el móvil, en Territorios, Defensa de tus barrios: guardias, refuerzos, informantes, treguas y golpes a sus escondites. Elige cuánto aprietan: apagado, y nadie te los disputa de esta manera; tranquilo, con pocos asaltos y {entero} horas para responder; normal, que es lo de serie, con {entero2} horas; o duro, con asaltos más seguidos, más fuertes y {entero3} horas. Nunca hay dos asaltos a la vez. En un servidor en línea y jugando con amigos no ocurre.').format(entero=(REC.entero('plazo_tranquilo')), entero2=(REC.entero('plazo_normal')), entero3=(REC.entero('plazo_duro')))),
            lista_p("testigos", tr("Los testigos"),
                    {"momento": tr("denuncian al momento"), "corren": tr("corren a denunciar"), "no": tr("no denuncian")},
                    tr("Qué hace la gente de la calle que te ve cometer un delito. Con denuncian al momento, que es lo de serie, todo como siempre: la búsqueda sube en el "
                       "acto. Con corren a denunciar, quien lo ha visto grita «¡Policía!» y sale "
                       "corriendo: se oyen sus pasos alejarse, el juego dice hacia qué calle ha salido y el Tabulador lo encuentra. Tienes unos segundos para alcanzarlo; a su "
                       "lado se para, y con Intro (o el menú de acciones, con mando) eliges asustarlo, pagarle o dejarlo ir. Si llega a una patrulla o pasan los segundos, te "
                       "denuncia y la búsqueda sube como siempre. Si en el barrio te tienen respeto, por tu fama, porque es tuyo o porque los grupos de la ciudad te aprecian, "
                       "alguno ni corre. Con un agente, una patrulla o un coche camuflado cerca no hay carrera: te ven ellos. Con no denuncian, solo cuenta lo que ve la policía. En un servidor en línea es siempre al momento."), depende=CON_POLICIA),
            lista_p("rivales", tr("Rivales que te recuerdan"),
                    {"normal": tr("normal"), "muchos": tr("muchos"), "pocos": tr("pocos"), "nunca": tr("nunca")},
                    tr("Un pandillero, un sicario o un policía corrupto al que hieres y que sale vivo del encuentro puede volverse tu rival: con su nombre, su voz y un apodo "
                       "que nace de cómo acabó, como el Cojo si le atropellaste. Vuelve más tarde, en un tiroteo de barrio, en un golpe, de noche por la calle o en el patio "
                       "de la cárcel: suena su sintonía y te dice una frase sobre lo que pasó. Si lo vences de verdad, se acaba; si se te vuelve a escapar, su fama crece. En "
                       "el móvil, La calle y la policía, Quién te la tiene jurada, está lo que se sabe de cada uno. Con normal, que es lo de serie, se te queda casi la mitad de "
                       "los que escapan, y como mucho cuatro a la vez; con muchos, más y hasta siete; con pocos, menos y hasta dos; con nunca, no hay rivales. En un servidor "
                       "en línea no hay rivales.")),
            lista_p("pruebas_crimen", tr("Pruebas del crimen"),
                    {"grandes": tr("solo los golpes grandes"), "todo": tr("todo"), "no": tr("no")},
                    tr("Con solo los golpes grandes, que es lo de serie, los homicidios, los atracos a bancos y los golpes preparados dejan pruebas: tus huellas si no llevas "
                       "guantes (se compran en la ferretería), los casquillos si has disparado, la grabación de la cámara si el local la tiene y el vehículo que llevabas. Con "
                       "todo, también los atracos a locales y por la calle, los disparos, los atropellos y los robos de coches. Al rato la policía las encuentra, y su radio lo "
                       "cuenta si la oyes. Antes puedes limpiar: recoger los casquillos con Intro, y desde el móvil, en La calle y la policía, quemar el coche o sobornar al "
                       "dueño del local. Con el juicio y la cárcel, lo que encuentra la policía va a tu causa y pesa como un testigo; sin pruebas ni testigos, el juicio sale "
                       "mucho mejor. Sin el juicio, sube la vigilancia de fondo. Con no, nada de esto, como antes. En un servidor en línea no hay pruebas.")),
            lista_p("rumores_calle", tr("Rumores de la calle"),
                    {"normal": tr("normal"), "muchos": tr("muchos"), "pocos": tr("pocos"), "nunca": tr("nunca")},
                    tr("Lo que haces se cuenta por la calle, y cada barrio lo cuenta a su manera: unos exageran, otros lo suavizan. Se oye en la charla de la gente al pasar, "
                       "cuando preguntas qué se cuenta, en la peluquería, en el taxi y en El Muelle; cuanta más gente conoces, más te enteras, y se olvida con los días. "
                       "También corren chismes de las bandas, que puedes vender a otra banda, y lo que se dice de ti se puede desmentir, en el móvil, en La calle y la policía. "
                       "Y si hieres o matas a alguien con familia, días después puede aparecer un familiar buscándote, o negarse a atenderte donde trabaja. Con normal, que es "
                       "lo de serie, se habla de casi todo lo que haces; con muchos, de todo y se olvida más despacio; con pocos, de menos y se olvida antes; con nunca, no hay "
                       "rumores ni familiares. En un servidor en línea no hay rumores.")),
            lista_p("conspiraciones", tr("Conspiraciones de las bandas"),
                    {"normal": tr("normal"), "muchas": tr("muchas"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Si tienes barrios, locales tomados o negocios, una banda puede pasar unos días preparando un golpe contra uno. Con informantes, o con el barrio de tu "
                       "parte, te llegan pistas, y en el móvil, en La calle y la policía, Lo que traman las bandas, puedes adelantarte asaltando su escondite, sobornar a uno o "
                       "poner una trampa. Si no haces nada, el golpe llega: atacan tu barrio, van a por tu local o destrozan tu negocio. Y si cae el jefe de una banda, su "
                       "barrio entra en guerra de sucesión unos días: tiros a lo lejos, los receptadores de allí pagan menos y al final manda alguien que te recuerda. Con "
                       "normal, que es lo de serie, pasa de vez en cuando; con muchas, más; con pocas, menos; con nunca, no hay. Nunca a la vez que un asalto de la reconquista; "
                       "con la reconquista en marcha, el golpe es contra tus locales o tus negocios. Va con los sucesos callejeros: si los quitas, no hay conspiraciones. "
                       "En un servidor en línea no hay conspiraciones."), depende="sucesos"),
            lista_p("familia_peligro", tr("Tu familia en peligro"),
                    {"normal": tr("normal"), "a_menudo": tr("a menudo"), "pocas": tr("pocas veces"), "nunca": tr("nunca")},
                    tr("Tu vida en la calle pone en peligro a los tuyos: a tu pareja, viva contigo o no, y, con la opción de abajo, a tus hijos. El riesgo crece con tu fama, "
                       "con las bandas a las que has quitado barrios o con las que estás enfrentad[o|a], con las conspiraciones, los rivales que te la tienen jurada, "
                       "las venganzas de los poderosos y tu búsqueda; lo bajan una tregua, dejar la calle unos días, vivir en otra localidad o poner a alguien de tu gente a "
                       "proteger la casa. Primero llegan avisos, cada vez más claros: una llamada en silencio, un coche que sigue a tu pareja, un sobre bajo la puerta, alguien "
                       "rondando la casa; con informantes te enteras antes. En el móvil, La calle y la policía, Los tuyos en peligro, ves quién os amenaza y por qué, y puedes "
                       "proteger la casa, mandar a tu familia fuera unos días, hablar con ellos o pedir una tregua, adelantarte asaltando su escondite o denunciar. Si no lo "
                       "paras, se llevan a alguien y te llaman, con su voz por la línea: piden un rescate con un plazo en horas. Puedes pagar en mano, de noche, en el sitio que "
                       "te digan y con el dinero encima; negociar una vez; rescatarle en una misión, encontrándole por su voz y desatándole con Intro; o llamar a la policía. "
                       "Si se acaba el plazo, le sueltan asustado pero sin daño, y tu pareja puede dejarte. Nunca hay nada violento ni morboso. Con normal, que es lo de "
                       "serie, pasa si das motivos; con a menudo, más; con pocas veces, menos; con nunca, no pasa. Necesita relaciones: el contenido para adultos o la vida "
                       "sentimental apta para todos. Nunca en New Calder, durante una misión o en la cárcel. En un servidor en línea no pasa."), depende=SENTIMENTAL),
            si_no("secuestro_hijos", tr("Tu familia en peligro: también tus hijos"),
                  tr("Con sí, cuando alguien va a por los tuyos puede ir también a por tus hijos que viven contigo, si son niños o adolescentes; nunca a por un bebé. "
                     "A la salida del colegio, y un hijo está siempre bien tratado y, en el rescate, en un cuarto aparte, lejos de los tiros. Con no, que es lo de serie, "
                     "solo tu pareja corre peligro, aunque los servicios sociales sigan atentos a lo que pasa en tu casa. Necesita Tener hijos y Tu familia en peligro. "
                     "En un servidor en línea no pasa."),
                  depende=D("tener_hijos", "familia_peligro", cuando=lambda c: c["tener_hijos"] and c["familia_peligro"] != "nunca" and (c["adultos"] or c["pareja_familiar"]),
                            cadena=False)),
            lista_p("vigilancia_fondo", tr("Vigilancia de fondo"),
                    {"normal": tr("normal"), "fuerte": tr("fuerte"), "suave": tr("suave"), "no": tr("no")},
                    tr("Cuánto se fija en ti la policía aunque no te busque, distinto del nivel de búsqueda. Sube si mueves mucha mercancía, con los delitos que nadie ve y con "
                       "los sucesos graves. Con ella alta se oyen sirenas a lo lejos, porque pasan más patrullas por tu zona, y aparece un coche camuflado aparcado cerca, con "
                       "el motor al ralentí, que sale en el Tabulador: lo que hagas delante lo ve la policía. Baja cada día, más si no haces nada, o sobornando desde el móvil. "
                       "La V la dice con palabras cuando se fijan en ti. Con normal, que es lo de serie, sube a su ritmo; con fuerte, más deprisa; con suave, a la mitad; con no, "
                       "no hay vigilancia de fondo. En un servidor en línea no la hay."), depende=CON_POLICIA),
            si_no("grupos_ciudad", tr("Grupos de la ciudad"),
                  tr("Con sí, que es lo de serie, los pescadores, los moteros, los estudiantes, los feligreses, los comerciantes y los taxistas tienen cada uno sus barrios y "
                     "su opinión de ti, según lo que haces, sobre todo en su barrio. Al entrar en su zona te dicen lo que piensan; si te aprecian te saludan, te cobran menos "
                     "en sus comercios, te fían, no corren a denunciarte y te avisan de la policía cuando te buscan; si no, te dan la espalda y te cobran más. En el móvil, "
                     "en La calle y la policía, puedes hacerle un favor a un grupo, aunque a su rival no le guste. Con no, nada de esto. En un servidor en línea no hay grupos.")),
            si_no("secretos_favores", tr("Secretos y favores de los poderosos"),
                  tr("Con sí, que es lo de serie, la alcaldesa, los concejales, el comisario, la jueza, el inspector de sanidad y la jefa del puerto tienen cada uno su precio, "
                     "su miedo, su carácter y sus secretos. En el móvil, Lo que sé de la gente, los descubres siguiéndoles a pie, grabándoles con el móvil (dos misiones cortas de "
                     "oído) o pagando a un informante; y con un secreto eliges: chantajear, y te deben un favor que gastas cuando quieras (que dejen de buscarte, cerrar una "
                     "inspección de tus negocios, hacer desaparecer las pruebas, ayuda en el juicio, las licencias en regla o votos en el pleno); venderlo a la prensa, y cae o "
                     "queda tocado; o callar para siempre. Según su carácter, a quien chantajeas puede denunciarte en el acto o vengarse días después. También se compra un "
                     "favor con un soborno. Y al revés: alguien que te vio cometer un delito, o que tiene una prueba que la policía no ha encontrado, puede llamarte para "
                     "pedirte dinero o un recado. Con no, nada de esto. En un servidor en línea no hay secretos ni favores.")),
            lista_p("politica_municipal", tr("Política municipal: elecciones y pleno"),
                    {"efectos": tr("con efectos, y puedes intervenir"), "noticias": tr("solo noticias"), "no": tr("no")},
                    tr("Cada cierto tiempo hay elecciones a la alcaldía, con dos o tres candidatos y su programa: la mano dura, el turismo, el puerto o la continuidad. Quien gana "
                       "cambia la ciudad de verdad: más o menos patrullas, impuestos y facturas, la hora de cierre de los bares, cámaras en el puerto, el precio de las "
                       "licencias y el de las tiendas; y algunos cargos cambian de persona. Entre elecciones, el pleno vota ordenanzas con su efecto. La radio de noticias, "
                       "El Muelle y el periódico lo cuentan, y el recuento se oye a medianoche. Con efectos, que es lo de serie, además puedes intervenir desde el móvil, en "
                       "Política municipal: financiar a un candidato, comprar votos, destapar un escándalo con un secreto, hacer de interventor en el recuento y presionar o "
                       "sobornar a los concejales en el pleno. Con solo noticias, la ciudad cambia igual pero no puedes intervenir. Con no, no hay elecciones ni efectos. "
                       "Presionar con favores y destapar escándalos va con la opción Secretos y favores. En un servidor en línea no hay política municipal.")),
            si_no("detenidos_banda", tr("Sacar a los tuyos cuando los detienen"),
                  tr("Con sí, que es lo de serie, cuando detienen a uno de tu banda te llega un aviso al móvil con la comisaría, la fianza y el día del traslado a Monteferro. "
                  "En Tu banda, en los tuyos detenidos, decides: pagar la fianza en persona en el mostrador de esa comisaría, mandarle un abogado (el de pago le saca al día "
                  "siguiente; el de oficio, gratis, acorta la espera), esperar a que salga solo, o ir a por él: el día del traslado, cortarle el paso al furgón; antes, entrar en "
                  "la comisaría. Son misiones jugadas, con agentes armados y la policía detrás. Sacarle sube su lealtad y la de toda la banda, más a tiros; dejarle tirado las "
                  "baja, y quien sale muy quemado se va. Con no, una detención es unos días fuera y vuelve solo, como antes. En un servidor en línea, la banda la lleva el servidor.")),
            si_no("funerales_banda", tr("Despedir a los tuyos que caen"),
                  tr("Con sí, que es lo de serie, cuando cae uno de tu banda (defendiendo un barrio, en una pelea o en un asalto), en el cementerio la funeraria le organiza el "
                  "entierro: el coche fúnebre, las campanas, los tuyos, unas palabras que eliges, las flores y la tierra, por partes y con sonido. Despedirle sube tu ánimo y la "
                  "lealtad de la banda; si pasan los días y nadie le despide, la banda lo nota. Con no, quien cae se va sin más, como antes. En un servidor en línea no hay.")),
            si_no("precio_proteccion", tr("Poner el precio de la protección en tus barrios"),
                  tr("Con sí, que es lo de serie, en el móvil, en Territorios, eliges cuánto cobras de protección en tus barrios: bajo, normal, alto, abusivo o una cantidad exacta, "
                     "en cada barrio o en todos a la vez. Cobrar poco sube la lealtad del barrio y de tu banda; cobrar mucho da más dinero, pero llegan las quejas, cierran negocios, "
                     "alguno te denuncia, otra banda se puede aliar con el barrio y, si aprietas demasiado, el barrio se rebela. Cada día te cuenta lo que ha pasado. "
                     "Con no, se cobra lo de siempre, sin elegir. En un servidor en línea los barrios los lleva el servidor y no se elige.")),
            lista_p("proteccion_consecuencias", tr("Consecuencias del precio de la protección"),
                    {"normales": tr("normales"), "suaves": tr("suaves, se nota poco"), "duras": tr("duras, el barrio lo nota mucho"), "ninguna": tr("ninguna, solo cambia lo que cobras")},
                    tr("Cuánto pesa en el barrio lo que cobras de protección: quejas, negocios que cierran, denuncias, alianzas con otra banda y lealtad. Con normales, que es lo de serie, "
                       "como está en los datos; con suaves, la mitad; con duras, bastante más; con ninguna, solo cambia el dinero. Las cifras se cambian en el editor de mods."), depende="precio_proteccion"),
            si_no("proteccion_revueltas", tr("Revueltas en los barrios"),
                  tr("Con sí, que es lo de serie, si cobras un precio abusivo y la lealtad del barrio cae muy baja, el barrio se rebela: no paga ese día, tu fama baja y el barrio puede "
                     "acabar en manos de quien lo quiera. Con no, no hay revueltas, aunque sigue habiendo quejas y cierres."),
                  depende=D("proteccion_consecuencias", "precio_proteccion", cuando=lambda c: c["precio_proteccion"] and c["proteccion_consecuencias"] != "ninguna")),
            si_no("prestar_vehiculos", tr("Prestar un vehículo a los tuyos para llevar mercancía"),
                  tr("Con sí, que es lo de serie, en Tu banda puedes prestar a uno de los tuyos un coche, una lancha, un helicóptero o una avioneta tuyos para que lleve mercancía de tus armarios "
                     "a otra localidad y la venda allí. Te dice antes lo que cabe, lo que puedes ganar y el riesgo; vuelve al día siguiente con el dinero, o no: puede caer en un control "
                     "de policía, tener un accidente o, si es poco leal, escaparse con todo. Necesita el modo adulto y la banda con capo. Con no, no se puede. En un servidor en línea no hay.")),
            lista_p("prestamo_riesgo", tr("Riesgo del viaje con mercancía"),
                    {"normal": tr("normal"), "bajo": tr("bajo, menos controles y accidentes"), "alto": tr("alto, más controles y accidentes")},
                    tr("Cuántos controles de policía y accidentes hay en los viajes con mercancía de los tuyos. Con normal, que es lo de serie, lo que dicen los datos; con bajo, la mitad; "
                       "con alto, bastante más."), depende="prestar_vehiculos"),
            si_no("prestamo_fugas", tr("El poco leal se puede escapar con el vehículo"),
                  tr("Con sí, que es lo de serie, si prestas un vehículo a alguien de tu banda con poca lealtad, puede no volver: se queda con el vehículo y la mercancía y deja la banda. "
                     "Con no, nadie se escapa."), depende="prestar_vehiculos"),
            si_no("tareas_en_grupo", tr("Dar tareas a varios de tu banda a la vez"),
                  tr("Con sí, que es lo de serie, en Tu banda aparece Tareas a varios a la vez: eliges la tarea y luego una lista de casillas con los tuyos; con Espacio o Intro marcas "
                     "y desmarcas, y el lector dice si cada casilla está marcada. Arriba hay filtros: todos, sin tarea, con tarea, con esa tarea o con otra; y marcar o desmarcar a todos. "
                     "También sirve para quitar la tarea a varios. Con no, se cambia de uno en uno, como antes.")),
            lista_p("tareas_grupo_orden", tr("Orden de la lista de casillas"),
                    {"rango": tr("por rango"), "nombre": tr("por nombre"), "lealtad": tr("por lealtad"), "tarea": tr("por tarea")},
                    tr("Cómo se ordenan los tuyos en la lista de casillas: por rango, que es lo de serie, por nombre, por lealtad o por la tarea que tienen."),
                    depende="tareas_en_grupo"),
            si_no("tareas_grupo_confirmar", tr("Confirmar antes de cambiar la tarea a varios"),
                  tr("Con sí, que es lo de serie, antes de cambiar la tarea a los marcados te pregunta si estás seguro y te dice cuántos son. Con no, se hace al momento."), depende="tareas_en_grupo"),
            si_no("antiguo_dueno", tr("Tener a raya al antiguo dueño de un local tomado"),
                  tr("Con sí, que es lo de serie, en cada local que has tomado, desde el móvil en Propiedades o en el propio local, puedes ocuparte de su antiguo dueño: hacerle una visita "
                     "y amenazarle, pagarle por su silencio, darle un susto, ofrecerle trabajo o una parte del negocio, o ir a por sus pandilleros en una misión. Cada dueño tiene su carácter "
                     "y reacciona a su manera, y el rencor que te guarda baja o sube. Con no, el dueño solo guarda rencor, como antes. En un servidor en línea no hay.")),
            lista_p("antiguo_dueno_denuncias", tr("El antiguo dueño te denuncia"),
                    {"normal": tr("normal"), "pocas": tr("pocas veces"), "muchas": tr("a menudo"), "nunca": tr("nunca")},
                    tr("Cuántas veces denuncia a la policía el antiguo dueño cuando le amenazas o le asustas: normal, que es lo de serie, pocas veces, a menudo o nunca. "
                       "Una denuncia es una multa y búsqueda."), depende="antiguo_dueno"),
            si_no("limpieza_agua", tr("El agua limpia: la basura que pescas, la limpieza y el agua que mejora o empeora"),
                  tr("Con sí, que es lo de serie, lo que sacas con la caña y no es un pez, como una bota vieja o un neumático, va a una bolsa de basura que se deja en un contenedor del puerto o de la lonja: "
                  "la cooperativa paga un poco o, si no cobras, sube tu prestigio. En el puerto, en la lonja, en los muelles y en los puntos de pesca hay trabajo de limpieza, pagado o de voluntario. "
                  "Cada zona de agua tiene lo limpia que está: cuanto más limpia, menos basura y más peces buenos; si nadie limpia, empeora un poco cada día. La radio lo cuenta. "
                  "Con no, todo es como antes: la basura no vale nada y desaparece. En un servidor en línea la basura y la limpieza no se pagan: se hacen de voluntario.")),
            si_no("contaminadores", tr("Gente que tira basura al agua"),
                  tr("Con sí, que es lo de serie, a veces un barco o un camión tira basura cerca del agua donde estás: lo puedes denunciar a la policía, por una recompensa, o encargarte tú. "
                  "Va con los sucesos callejeros y con el agua limpia: si quitas uno de los dos, no sale. Solo jugando en solitario: en un servidor en línea y con amigos no ocurre."),
                  depende=("sucesos", "limpieza_agua")),
        ], tr("Cómo reacciona la gente, qué hace la policía cuando no te busca, cómo se pelea por los barrios y el oficio de policía.")),
        seccion(tr("Vida, reputación y consecuencias"), [
            lista_c("consecuencias", tr("Nivel de consecuencias"),
                    tr('Cuánto pesa en el mundo cómo te ven los vecinos y la calle. Apagado: todo como en versiones anteriores; el prestigio solo cuenta en la paga, el banco y la policía. Suave, que es lo de serie: en las tiendas te rebajan si te aprecian, hasta un {entero} por ciento, y te fían; donde te evitan te cobran algo más; los vecinos a veces encubren una falta pequeña; un negocio atendido rinde más y uno abandonado, algo menos; sin fama ni escolta, alguna banda puede pedir dinero a tu negocio; y si llevas doble vida, lo que se va sabiendo puede acabar en el periódico. Normal: lo mismo con toda su fuerza, y con mala fama o antecedentes la policía te para de vez en cuando. Exigente: todo pesa la mitad más y, donde te evitan, hay comercios que no te atienden. Lo que eliges tú, como un contrato fijo, un título, un crédito o mejorar un negocio, está siempre, con cualquier nivel. En un servidor en línea no cuenta.').format(entero=(HON.entero('rebaja_ejemplar')))),
            si_no("impuestos_facturas", tr("Impuestos y facturas"),
                  tr('Con sí, cada {entero} días te cobran la luz y el agua de tus casas, su contribución y un impuesto sobre lo que han dado tus negocios, y de vez en cuando pasa una inspección por alguno. Son cantidades pequeñas, se avisan {entero2} días antes, se cobran solas y se pueden consultar en el móvil. Si no llega el dinero, queda a deber con recargo; a los {entero3} impagos te embargan parte de lo que ganes hasta saldarlo, pero nunca te quitan nada de golpe. Una partida ya empezada tiene {entero4} días de gracia. Con no, no hay facturas, impuestos ni inspecciones, como antes.').format(entero=(HON.entero('cobro_dias')), entero2=(HON.entero('aviso_dias')), entero3=(HON.entero('impagos_embargo')), entero4=(HON.entero('gracia_dias')))),
            si_no("antecedentes", tr("Antecedentes penales"),
                  tr('Con sí, cada detención y cada multa que pagas a un agente queda en tu ficha, más grave cuanto más te buscaban. Los antecedentes cierran los empleos de confianza, el ingreso en la policía y, si son graves, los créditos; y cada delito cuenta algo más mientras estés fichado. Caducan solos: a los {entero} días los leves, a los {entero2} los medios y a los {entero3} los graves, y se atenúan con servicios a la comunidad o con un abogado. Lo que hiciste antes de esta versión no cuenta. Con no, no se apunta nada, como antes.').format(entero=(HON.entero('caduca_leve')), entero2=(HON.entero('caduca_media')), entero3=(HON.entero('caduca_grave')))),
            *__import__("juego.venta_casa", fromlist=["x"]).opciones(lista_p),      # vender tus casas (1.8.4, foro)
            *__import__("juego.inquilinos_trato", fromlist=["x"]).opciones(lista_p),      # el trato con quien vive en tus casas alquiladas (1.8.4, foro)
            si_no("justicia_carcel", tr("El juicio y la cárcel"),
                  tr("Con sí, una detención grave, con nivel de búsqueda tres o más, no acaba en una noche de calabozo: el juez de guardia, un abogado que eliges (y el que ya tengas contratado), "
                  "la fianza para esperar fuera o la prisión provisional, y un juicio que se vive por partes, con la acusación, las pruebas de lo que de verdad hiciste, los testigos "
                  "(a los que puedes comprar o asustar, si te arriesgas), declararte culpable o inocente y la sentencia. Si no vas al juicio, te buscan. La condena se cumple en la "
                  "Prisión de Monteferro, donde el tiempo corre más deprisa y se vive: el patio, el comedor, el taller que paga, presos con nombre, bandas, peleas, visitas, "
                  "redención por buena conducta y la fuga. Al salir, los contactos de la cárcel y lo que pesa en las entrevistas de trabajo. Con no, que es lo de serie, la detención "
                  "es la de siempre. En un servidor en línea no hay juicio ni cárcel: allí la detención la lleva el servidor.")),
            si_no("contactos_carcel", tr("Llamar a tus contactos de la cárcel"),
                  tr("Con sí, que es lo de serie, a los presos que te dejaron su contacto, además de pedirles un encargo o que entren en tu banda, les puedes llamar para charlar "
                     "(te cuentan su vida fuera, una vez al día; a veces te pillan de mal humor y la confianza baja) y quedar con ellos en la taberna o el bar más cercano: "
                     "si llegas en unas horas, pasáis un rato y sube mucho la confianza; si no, plantón. Al hablar, alguno te pide dinero prestado, que te devuelve con algo más "
                     "o no, o te da un soplo: una bolsa sin vigilar en un sitio de la ciudad, si llegas antes que otros. Si pasas muchos días sin dar señales, la confianza se enfría. "
                     "Se hace en el móvil, en Vida, reputación y consecuencias, El juicio y la cárcel, Tus contactos. Con no, solo encargos y banda, como antes. "
                     "En un servidor en línea no hay juicio ni cárcel."),
                  depende=D("justicia_carcel", cuando=lambda c: c["justicia_carcel"])),
            lista_p("contactos_carcel_favores", tr("Favores y soplos de tus contactos de la cárcel"),
                    {"normal": tr("de vez en cuando"), "pocas": tr("pocas veces"), "a_menudo": tr("a menudo"), "nunca": tr("nunca")},
                    tr("Cada cuánto, al llamarles o al quedar, te piden un favor (dinero prestado) o te dan un soplo. Con de vez en cuando, que es lo de serie, una de cada cuatro "
                       "veces más o menos cada cosa; con pocas veces, menos de la mitad de eso; con a menudo, el doble; con nunca, solo charláis. Los números están en los datos."),
                    depende=D("contactos_carcel", cuando=lambda c: c["contactos_carcel"])),
            dep.marcar(Opcion(lambda: tr("Horarios: ") + {"apagado": tr("no, todo abre siempre y cada persona está siempre en su sitio, como antes"),
                                           "gente": tr("la gente: cada persona de tu vida social está en su sitio en sus horas, y libra un día a la semana"),
                                           "todo": tr("la gente y los locales: además, cada local abre y cierra a sus horas y cierra algún día")}[cfg["horarios"]],
                   ajuste=lambda d: cfg.__setitem__("horarios", OPCIONES["horarios"][(OPCIONES["horarios"].index(cfg["horarios"]) + d) % 3]),
                   ayuda=tr("Cámbialo con las flechas. Con horarios, la ficha de cada persona dice cuándo está en su sitio y qué día libra; fuera de esas horas, llámale o proponle quedar. "
                         "Con los locales, al llegar a uno cerrado el juego dice cuándo abre. Lo que pide una misión o un trabajo en curso está siempre abierto, y tus casas y negocios también. "
                         "El primer día de la partida es lunes.")), "horarios", tr("Horarios")),
            si_no("cuerpo_cambia", tr("Un cuerpo que cambia: peso y forma física"),
                  tr("Con sí, comer mucho y moverte poco te hace ganar peso, más lento a pie y más cansado en el agua; andar, nadar y el gimnasio te ponen en forma, más rápido y "
                     "con más pegada en los golpes. La ropa te aprieta o te queda holgada, la gente lo comenta y en casa te pesas en la báscula. Con no, que es lo de serie, "
                     "el cuerpo no cambia. En un servidor en línea el cuerpo cambia, pero no la velocidad ni los golpes, para que sea justo.")),
            si_no("aspecto_personal", tr("Tu aspecto: peluquería, barbería, estética y tatuajes"),
                  tr("Con sí, que es lo de serie, en las tiendas de ropa te cortan el pelo y te arreglan la barba, en los bazares de la playa y oriental te tatúas (por zonas, "
                     "con su dolor, y para siempre salvo con el láser de la Clínica La Colina), y el pelo y la barba crecen con los días. La estética es para todos: "
                     "depilación, uñas y maquillaje en el salón de belleza de Las Torres, en la peluquería de Modas Carmela y en la clínica, o gratis en casa; el vello vuelve "
                     "con los días como la barba crece (en las protagonistas, como la barba en los protagonistas), las uñas se estropean y el maquillaje dura el día. La gente lo nota: los peatones, tu "
                     "pareja, tu banda y quien te entrevista para un contrato fijo lo comentan; según el estilo, impones más en la calle o das mejor o peor impresión en la "
                     "entrevista. En el baño de casa te afeitas, te depilas, te arreglas las uñas, te maquillas y te miras al espejo. Con no, nada de esto. En un servidor en línea se hace igual, y los demás oyen tu aspecto con Mayúsculas J.")),
            si_no("varios_protagonistas", tr("Varios protagonistas en la misma partida"),
                  tr("Con sí, que es lo de serie, desde el móvil, en Protagonistas, puedes empezar hasta dos vidas más en la misma partida, cada una con su dinero, sus casas, sus "
                     "vehículos y su historia, y cambiar de una a otra. El reloj, el día y la ciudad son los mismos: a las que no llevas te las encuentras por la calle, les hablas con la J, "
                     "os pasáis dinero y hacéis algún trabajo juntos. Cada vida nueva se hace a tu gusto con el creador del principio o es un personaje de la lista; "
                     "a una hecha a tu gusto le cambias después el nombre y la voz, y una vida que no es la primera se puede quitar de la partida. "
                     "Con no, solo llevas una y las demás quedan guardadas. En un servidor en línea no se cambia de protagonista.")),
            lista_p("barrios_otras_vidas", tr("Los barrios de la banda de tu otra vida"),
                    {"respetar": tr("se respetan: no se conquistan"), "rivales": tr("se pelean como los de cualquier otra banda")},
                    tr("Cámbialo con las flechas. Con varios protagonistas, cada uno puede tener su banda. Un barrio de la banda de tu otra vida se dice suyo en la N, el mapa y el móvil. "
                       "Con «se respetan», que es lo de serie, no lo puedes conquistar ni comprar: el juego te dice que es de tu otra vida. Con «se pelean», es un barrio más: "
                       "con la guerra en la calle andan los suyos por él, se conquista como cualquiera, y tu otra vida lo pierde y se entera al volver a ella.")),
            si_no("preguntar_cambio_protagonista", tr("Preguntar antes de cambiar de protagonista"),
                  tr("Cambiar de protagonista o empezar otra vida nunca guarda tu partida por su cuenta. Con sí, que es lo de serie, antes de cambiar el juego te dice "
                     "cuándo guardaste por última vez y te pregunta si cambias sin guardar, si guardas antes en la ranura de la partida, con lo que había quedando como copia "
                     "anterior que se recupera en Cargar partida, o si lo dejas. Con no, cambias al momento sin guardar, y el juego te dice igualmente lo que queda sin guardar. "
                     "Al quitar una vida de la partida, que siempre se confirma, con sí también puedes elegir guardar ya sin ella; con no, se quita sin guardar. "
                     "En un servidor en línea no se cambia de protagonista."), depende="varios_protagonistas"),
            si_no("pareja_familiar", tr("Vida sentimental apta para todos"),
                  tr("Con sí, aunque el contenido para adultos esté desactivado, en el móvil aparece Vida sentimental: personas a las que conocer, citas, regalos, ser pareja, prometeros, "
                  "vivir juntos y una boda sencilla. Sin nada de contenido para adultos. Con no, las relaciones solo existen con el contenido para adultos activado, como antes."),
                  depende=D("adultos", cuando=lambda c: not c["adultos"])),
            si_no("vida_en_persona", tr("La vida social se vive en persona"),
                  tr("Con sí, las personas de tu vida social se tratan cara a cara: una cita, un regalo en mano, un beso, la noche o pedir salir, donde está esa persona, "
                  "en vuestra casa si vivís juntos, o mientras va contigo. Desde el móvil se llama, se escribe, se queda en un sitio a una hora, se manda un regalo a domicilio, "
                  "se da dinero y se rompe. Una cita se vive yendo juntos al sitio. Con no, todo se hace desde el móvil, como antes."), depende=SENTIMENTAL),
            si_no("citas_interactivas", tr("Citas interactivas"),
                  tr("Con sí, al llegar a una cita eliges cómo pasar el rato y, si el plan cuesta algo, si pagas tú o a medias. Hasta que pagas no pasa nada: "
                  "con Escape te vas sin gastar y el plan sigue en pie. Con no, que es lo de serie, la cita se cuenta sola, como antes. Solo jugando en solitario."), depende=SENTIMENTAL),
            si_no("separacion_divorcio", tr("Separación y divorcio realistas"),
                  tr("Con sí, que es lo de serie, si estáis casados y rompéis (tu pareja descubre que la engañas, lo dejas tú o la relación se apaga), no se borra la boda: "
                  "os separáis y seguís casados. Podéis reconciliaros, o pedir el divorcio con un abogado, de mutuo acuerdo o contencioso, y firmarlo en los juzgados, "
                  "con su coste, el reparto según vuestro régimen económico (gananciales de serie) y, a veces, una pensión. Hasta el divorcio no puedes volver a casarte. "
                  "Con no, una ruptura es como antes, como si no os hubierais casado. En un servidor en línea, como antes."), depende=SENTIMENTAL),
            *__import__("juego.pareja_se_entera", fromlist=["x"]).opciones(lista_p, D),      # cómo se entera tu pareja (1.8.4, foro)
            lista_p("mudanza_pareja", tr("Mudarte a casa de tu pareja"),
                    {"ambos": tr("también te lo pide tu pareja"), "tu": tr("solo si se lo pides tú"), "no": tr("no")},
                    tr("Cada persona con la que puedes tener pareja tiene su casa: un piso o una casa, suya o de alquiler, en su barrio; y hay quien no tiene casa que ofrecer, "
                       "porque vive con sus padres o comparte piso. Con también te lo pide tu pareja, que es lo de serie, a veces te pide ella que te mudes a su casa, según su "
                       "carácter, cómo os va, las citas y si ya vivís juntos o no; y tú se lo puedes pedir desde su ficha en Vida social o desde su menú en casa: Mudarme a tu casa. "
                       "Contestas que sí, pides unos días para pensarlo o dices que no. Si ya vive contigo en una casa tuya, os vais los dos a la suya. "
                       "Su casa sale entonces en tus listas de sitios y en el GPS, en Mis casas y negocios: allí te recibe, cocináis, dormís y se guarda la partida, y vuestros hijos viven allí. "
                       "No es tuya: no se vende ni se alquila, no tienes armario ni garaje, no te escondes de la policía y no la amueblas a tu gusto, aunque le puedes regalar un mueble. "
                       "Tus casas siguen siendo tuyas, y las puedes alquilar mientras vives con ella. Cada semana pagas tu parte de los gastos y hay sus normas de la casa. "
                       "Si os separáis, lo dejáis o te echa, eres tú quien se va: vuelves a una casa tuya, o a ninguna, y vuestros hijos se quedan en su casa. "
                       "Con solo si se lo pides tú, tu pareja no lo saca nunca. Con no, nadie se muda a casa de nadie; si ya vivías allí, sigues hasta que te vayas, sin gastos ni normas. "
                       "Hace falta poder vivir en pareja: la opción Vida en pareja del contenido para adultos, o estar prometidos o casados. "
                       "En un servidor en línea no existe, y en una localidad de otra época tampoco."), depende=SENTIMENTAL),
            lista_p("mudanza_normas", tr("Las normas de la casa de tu pareja"),
                    {"normales": tr("normales"), "suaves": tr("suaves"), "estrictas": tr("estrictas"), "ninguna": tr("ninguna")},
                    tr("Si vives en casa de tu pareja, tiene sus normas según su carácter: nada de armas a la vista, nada de sustancias en casa, que la policía no venga a buscarte, "
                       "nada de traer a nadie sin avisar, avisar si no vienes a dormir o no llegar de madrugada. Si incumples una, se enfada y la relación baja; "
                       "si se repite, te avisa, y a la siguiente te pide que te vayas. Con los días sin incumplir ninguna, se le pasa. "
                       "Con normales, que es lo de serie, dos normas y te echa a la tercera falta; con suaves, una norma y a la quinta; con estrictas, tres normas y a la segunda. "
                       "Con ninguna, no hay normas. Los números están en los datos. Solo jugando en solitario."),
                    depende=D("mudanza_pareja", cuando=lambda c: c["mudanza_pareja"] != "no")),
            lista_p("mudanza_gastos", tr("Tu parte de los gastos de la casa de tu pareja"),
                    {"mitad": tr("la mitad"), "poco": tr("una parte pequeña"), "nada": tr("nada")},
                    tr("Si vives en casa de tu pareja, cada semana pagas tu parte de su alquiler o su hipoteca y de las facturas, de lo que llevas y, si no llega, del banco. "
                       "Si no te llega, lo paga tu pareja, pero se nota en la relación. Con la mitad, que es lo de serie, pagas la mitad; con una parte pequeña, una cuarta parte; "
                       "con nada, no pagas. Cuánto cuesta cada vivienda está en los datos. Solo jugando en solitario."),
                    depende=D("mudanza_pareja", cuando=lambda c: c["mudanza_pareja"] != "no")),
            si_no("tener_hijos", tr("Tener hijos"),
                  tr("Con sí, una pareja que vive junta puede tener hijos, igual si eres protagonista hombre o mujer y sea cual sea el sexo de tu pareja. Se decide entre los dos, "
                     "en la ficha de tu pareja: cada persona tiene su opinión según su carácter y cómo os va, y a veces lo saca ella. Por embarazo, con sus visitas al hospital y el "
                     "parto vivido allí por partes, o por adopción, que sirve a cualquier pareja: la solicitud en los servicios sociales del Ayuntamiento, la visita a casa, la espera "
                     "y conocer al niño o a la niña. El nombre lo eliges tú. Tu hijo crece de bebé a niño, adolescente y adulto; en casa le cuidas, le das de comer, juegas, le lees un "
                     "cuento, le llevas al colegio y le recoges, le llevas al médico y celebras su cumpleaños, y criar cuesta dinero cada semana. Si no le haces caso, lo nota, y tu pareja "
                     "también. Si os separáis, la custodia y la pensión de alimentos. Si en tu casa hay peligro por tu vida delictiva, intervienen los servicios sociales. Con no, que es "
                     "lo de serie, no hay hijos; si ya los tienes, quedan en pausa. En un servidor en línea no hay hijos.")),
            lista_p("familia_ritmo", tr("Ritmo de la familia"),
                    {"normal": tr("normal"), "rapido": tr("rápido, la mitad de días"), "lento": tr("lento, el doble de días")},
                    tr("Cuántos días del juego duran el embarazo, la espera de la adopción y cada etapa de tus hijos. Con normal, que es lo de serie, el embarazo dura unos nueve días, "
                       "un bebé lo es unos cuatro, la niñez unos diez y la adolescencia unos seis; luego es adulto. Con rápido, la mitad; con lento, el doble. Los días exactos están en los datos."),
                    depende=D("tener_hijos")),
            lista_p("familia_cuidados", tr("Cuánto te necesitan tus hijos"),
                    {"normal": tr("normal"), "poco": tr("poco, se apañan con menos"), "mucho": tr("mucho, te necesitan a menudo"), "nada": tr("nada, sin descuidos ni servicios sociales")},
                    tr("Cada día que vive contigo, tu hijo necesita que le cuides; si no, está triste, te quiere menos y tu pareja te lo reprocha. Con normal, que es lo de serie, basta con "
                       "estar a su lado cada día o dos; con poco, se apaña con menos; con mucho, te necesita más a menudo. Con nada, nunca le falta nada y los servicios sociales no "
                       "intervienen: los momentos con él siguen ahí, y criar sigue costando."),
                    depende=D("tener_hijos")),
            lista_p("hijos_noches", tr("Buscar un hijo en la noche con tu pareja"),
                    {"noches": tr("se decide en cada noche"), "aparte": tr("llega solo con los días")},
                    tr("Con el contenido para adultos y tener hijos activados. Con se decide en cada noche, que es lo de serie, al pasar la noche con tu pareja elegís antes de "
                       "empezar si intentáis tener un hijo o si usáis protección, que gasta un preservativo; si aún no lo habíais hablado, se lo puedes proponer allí mismo, y "
                       "tu pareja puede decir que no. El embarazo solo puede llegar tras una noche en la que lo intentasteis, y la noticia llega a medianoche. "
                       "Con llega solo con los días, como antes: basta con decidir buscar un bebé en la ficha de tu pareja, y cada medianoche hay una posibilidad. "
                       "Sin contenido para adultos, siempre es como llega solo con los días."),
                    depende=D("adultos", "tener_hijos", cuando=lambda c: c["adultos"] and c["tener_hijos"])),
            lista_p("salidas_hijos", tr("Salidas en familia"),
                    {"normal": tr("normal"), "tranquilas": tr("tranquilas, sin nada por el camino"), "movidas": tr("movidas, casi siempre pasa algo"), "no": tr("no")},
                    tr("Con tus hijos se sale como con la pareja: dar un paseo, ir al parque, al cine, comer fuera, a la feria, a un museo, a la bolera o a unas pistas, "
                       "cada plan para las edades que le van, y nunca de copas. Se sale con un hijo, desde su ficha, o con todos los que están hoy contigo, desde Tu familia; "
                       "tu pareja, si vive con vosotros, puede venir. Por el camino puede pasar algo en lo que decides tú. Cuesta lo suyo, lleva su tiempo y os acerca: "
                       "el cariño de tus hijos, la afinidad con tu pareja y cómo crecen. Con normal, que es lo de serie, a veces pasa algo por el camino; con tranquilas, "
                       "nunca; con movidas, casi siempre; con no, no hay salidas."),
                    depende=D("tener_hijos")),
            lista_p("hijos_adultos", tr("La vida de tus hijos adultos"),
                    {"normal": tr("normal"), "tranquila": tr("tranquila, menos problemas"), "agitada": tr("agitada, más problemas y cambios"), "no": tr("no, solo hablar")},
                    tr("Con un hijo o una hija ya mayor, además de hablar, sabes de su vida (estudios o trabajo, pareja y problemas), le aconsejas, pasáis un rato juntos y le "
                       "ayudas con dinero, con tus contactos o con un puesto en uno de tus negocios. Su vida avanza con los días, y el camino que coge depende de cómo le "
                       "criaste, de lo que te quiere y del azar. Con normal, que es lo de serie, cambia cada pocos días y a veces tiene problemas; con tranquila, menos "
                       "problemas y menos mal camino; con agitada, más, y cambia más deprisa; con no, solo se habla con él o con ella, como antes."),
                    depende=D("tener_hijos")),
            si_no("red_social_movil", tr("La red social y la aplicación de citas del móvil"),
                  tr("Con sí, que es lo de serie, en el móvil está El Muelle, la red social de la ciudad: cotilleos, pistas de lo que pasa de verdad y lo que se dice de lo que has hecho; "
                     "publicas, ganas seguidores, fama o prestigio, y presumir de un delito lo lee también la policía. Y Brava Cita, para conocer gente: perfiles, coincidencias, "
                     "chat y quedar, que acaba en tu vida social (solo si hay relaciones, y lo atrevido solo con el contenido para adultos). Con no, nada de esto. En un servidor "
                     "en línea El Muelle solo se lee y no hay aplicación de citas.")),
            lista_p("citas_vuelven", tr("Brava Cita: cuándo vuelven los perfiles que pasaste"),
                    {"normal": tr("a los pocos días"), "pronto": tr("al día siguiente"), "tarde": tr("al cabo de una semana"), "nunca": tr("nunca")},
                    tr("Los perfiles a los que dijiste No me interesa, o con los que no hubo coincidencia, vuelven a salir pasado un tiempo, por si cambias de idea o "
                       "la próxima vez sale bien. Con a los pocos días, que es lo de serie, a los tres días (el número está en los datos); con al día siguiente, al día "
                       "siguiente; con al cabo de una semana, a los siete días; con nunca, no vuelven. Los perfiles que te enseña cada día siguen siendo los que te atraen "
                       "y a los que puedes atraer."),
                    depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            lista_p("mascotas_perdidas", tr("Mascotas perdidas"),
                    {"normal": tr("de vez en cuando"), "a_menudo": tr("a menudo"), "poco": tr("pocas veces"), "nunca": tr("nunca")},
                    tr("Algunas mañanas alguien pide ayuda en El Muelle: se le ha perdido el gato o el perro por un barrio de la ciudad. En El Muelle, Se busca, aceptas "
                       "buscarlo: el GPS te lleva a donde lo vieron, y a partir de ahí se le encuentra por el oído, porque maúlla o ladra de vez en cuando en su sitio, o con "
                       "el Tabulador. Con Intro, a su lado, lo coges; a veces se asusta y se escapa unos metros. Si llevas a tu perro, avisa cuando lo huele. Luego se lo "
                       "llevas a quien lo perdió y te da la recompensa, y sube un poco tu prestigio. Si tardas más de un día, lo encuentra por su cuenta. Con de vez en "
                       "cuando, que es lo de serie, pasa algunos días; con a menudo, más; con pocas veces, menos; con nunca, no pasa. Necesita la red social del móvil. "
                       "En un servidor en línea no hay mascotas perdidas."),
                    depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            lista_p("perro_defensa", tr("Tu perro te defiende"),
                    {"guardianes": tr("solo los perros guardianes"), "todos": tr("todos los perros"), "no": tr("no")},
                    tr("En el menú de tu perro, con Mayúsculas Y, está la orden Ataca a quien me está agrediendo: se lanza contra quien te ataca cerca de ti, le muerde según "
                       "la fuerza de su raza, corre según su velocidad y le entorpece al disparar. A alguien de la calle solo lo derriba y lo espanta, y nunca va contra la policía. "
                       "Hace falta que lo hayas adiestrado y que se fíe de ti; cuanto más leal es su raza, menos confianza necesita. Con solo los perros guardianes, que es lo de "
                       "serie, lo hacen las razas de protección alta, como el pastor alemán, el rottweiler, el dóberman o el mastín; con todos los perros, cualquiera; con no, "
                       "ninguno, y la orden no sale.")),
            lista_p("perro_adiestramiento", tr("Adiestrar a tu perro"),
                    {"normal": tr("normal"), "rapido": tr("aprende deprisa"), "lento": tr("aprende despacio"), "sin": tr("no hace falta: ya sabe todas las órdenes")},
                    tr("En el menú de tu perro, Adiestrar es una sesión de una hora, unas pocas al día; en la protectora, el adiestrador da clases que enseñan más. Cada raza "
                       "aprende según su inteligencia, y con el adiestramiento aprende órdenes nuevas, como atacar a quien te agrede. Con normal, que es lo de serie, hacen falta "
                       "unas cuantas sesiones; con aprende deprisa, la mitad; con aprende despacio, el doble; con no hace falta, tu perro ya sabe todo desde que lo adoptas.")),
            lista_p("llevar_conocidos", tr("Quién te puede llevar en coche"),
                    {"amigos": tr("tu pareja y tus amistades"), "pareja": tr("solo tu pareja"), "conocidos": tr("cualquier conocido de tu vida social"), "no": tr("nadie")},
                    tr("En la ficha de una persona de Vida social le pides que te lleve a donde elijas, o al destino de tu GPS: en su coche (si estáis juntos, lo tiene aparcado "
                       "al lado; si no, viene a buscarte y toca el claxon) o en el tuyo (le das las llaves; tu coche tiene que estar cerca). Subes de pasajero con la F, "
                       "conduce el piloto del GPS y te da conversación por el camino. En el móvil o en su ficha le pides que pare o que te lleve a otro sitio; al bajarte se "
                       "despide. Puede decirte que no, según vuestra relación, la hora (de madrugada, cuesta más) y si te busca la policía. A quien no conoces no se le pide. "
                       "Con tu pareja y tus amistades, que es lo de serie, se lo puedes pedir a tu pareja y a quien tenga bastante confianza contigo; con solo tu pareja, "
                       "solo a ella; con cualquier conocido, también a quien tenga poca; con nadie, no se puede. Hace falta la vida sentimental. En un servidor en línea no existe."),
                    depende=SENTIMENTAL),
            lista_p("llevar_confianza", tr("La confianza que hace falta para que te lleven"),
                    {"normal": tr("normal"), "baja": tr("baja, te llevan antes"), "alta": tr("alta, cuesta más")},
                    tr("La relación que hace falta con alguien que no es tu pareja para pedirle que te lleve. Con normal, que es lo de serie, la que dicen los datos; con baja, "
                       "algo más de la mitad; con alta, la mitad más. Tu pareja siempre puede."),
                    depende=D("llevar_conocidos", cuando=lambda c: c["llevar_conocidos"] not in ("no", "pareja"))),
            lista_p("llevar_charla", tr("La charla cuando te llevan en coche"),
                    {"normal": tr("de vez en cuando"), "poca": tr("poca"), "mucha": tr("mucha"), "no": tr("en silencio")},
                    tr("Cada cuánto te da conversación quien te lleva: cómo le ha ido el día, la música, el tráfico, la ciudad de noche o la lluvia; tu pareja, además, sus "
                       "cosas. Con de vez en cuando, que es lo de serie, cada medio minuto o así; con poca, cada minuto y pico; con mucha, cada veinte segundos; en silencio, nada."),
                    depende=D("llevar_conocidos", cuando=lambda c: c["llevar_conocidos"] != "no")),
            si_no("prestar_coche", tr("Tu pareja te presta su coche"),
                  tr("Con sí, que es lo de serie, cuando la relación va muy en serio (mucha confianza y unas cuantas citas), en la ficha de tu pareja, en persona, le pides su "
                     "coche. Puede decir que sí o que no: según lo que os queréis, la hora y si la última vez se lo devolviste mal. Si dice que sí, te da las llaves y su coche "
                     "está aparcado al lado. No es tuyo: se lo devuelves en su ficha, con el coche cerca, antes del plazo. Si tiene golpes, está sin gasolina, llegas tarde o "
                     "con la policía detrás, se enfada y la relación baja; si está como lo dejó, os acerca. Si te lo roban o lo destrozas, se enfada mucho y le pagas buena "
                     "parte de lo que vale. Al revés, a veces te pide uno de los coches de tus garajes unos días. Hace falta la vida sentimental. En un servidor en línea no existe."),
                  depende=SENTIMENTAL),
            lista_p("prestar_coche_plazo", tr("Cuánto tiempo te deja su coche"),
                    {"normal": tr("medio día"), "corto": tr("unas horas"), "largo": tr("un día entero")},
                    tr("El plazo para devolverle el coche a tu pareja. Con medio día, que es lo de serie, diez horas del juego; con unas horas, cuatro; con un día entero, "
                       "veinticuatro. Dos horas antes te lo recuerda. Los números están en los datos."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            lista_p("prestar_coche_enfado", tr("Cuánto se enfada si le devuelves mal el coche"),
                    {"normal": tr("normal"), "suave": tr("poco"), "fuerte": tr("mucho")},
                    tr("Lo que baja la relación por cada cosa que no le gusta al devolverle el coche: golpes, sin gasolina, tarde o con la policía detrás, y si lo pierdes. "
                       "Con normal, que es lo de serie, lo de los datos; con poco, la mitad; con mucho, casi el doble."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            lista_p("prestar_coche_pide", tr("Tu pareja te pide tu coche"),
                    {"normal": tr("de vez en cuando"), "pocas": tr("pocas veces"), "a_menudo": tr("a menudo"), "nunca": tr("nunca")},
                    tr("A veces, a medianoche, tu pareja te escribe para pedirte uno de los coches de tus garajes unos días. Se lo dejas o no en su ficha, ese mismo día. "
                       "Dejárselo os acerca y te lo devuelve al garaje, casi siempre bien; decirle que no le sienta algo mal. Con de vez en cuando, que es lo de serie, alguna "
                       "vez al mes del juego; con pocas veces, menos; con a menudo, el doble; con nunca, no te lo pide."),
                    depende=D("prestar_coche", cuando=lambda c: c["prestar_coche"])),
            si_no("suenos_gente", tr("Los sueños de la gente"),
                  tr("Con sí, que es lo de serie, cada persona de tu vida social tiene sus sueños (tener su propio bar, una moto para ir a trabajar, estudiar, un viaje, quitarse "
                     "las deudas...). Cuando hay algo de confianza te lo cuenta, en su ficha, con lo que lleva ahorrado. Ahorra cada día y con el tiempo lo consigue sola; "
                     "pero la puedes ayudar: con dinero (una parte o todo lo que falta, o pagándole los estudios o el viaje), regalándole un negocio tuyo del tipo que pide "
                     "(como al cederlo: hace falta la opción de ceder negocios) o un vehículo de tus garajes. Decide ella si lo acepta, según su orgullo, lo que os queréis y lo "
                     "mucho que le das. Al cumplirse os acerca mucho, te sube el ánimo y el prestigio, su ficha lo cuenta y, si le diste un negocio, al entrar te saluda y te "
                     "invita. Luego tiene otro sueño. Hace falta la vida sentimental. En un servidor en línea no existe."),
                  depende=SENTIMENTAL),
            lista_p("suenos_orgullo", tr("Lo que les cuesta aceptar tu ayuda"),
                    {"normal": tr("normal"), "facil": tr("poco, la aceptan casi siempre"), "dificil": tr("mucho, son muy orgullosos")},
                    tr("Cuánto pesa el orgullo de cada cual al ofrecerle ayuda para su sueño. Siempre cuesta menos cuanto más os queréis y si es tu pareja, y más cuanto más le "
                       "das. Con normal, que es lo de serie, lo de los datos; con poco, menos de la mitad; con mucho, la mitad más."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            lista_p("suenos_plazo", tr("Cuánto tarda en cumplirse un sueño pagado"),
                    {"unos_dias": tr("unos días"), "al_momento": tr("al momento"), "una_semana": tr("una semana")},
                    tr("Cuando le das todo el dinero que le falta para su sueño, lo que tarda en hacerse realidad. Con unos días, que es lo de serie, de dos a cuatro días del juego "
                       "de papeleo y preparativos, y luego te escribe para contártelo; con una semana, siete; con al momento, se cumple en el acto, como antes. "
                       "Si se lo das sin estar con esa persona, es una transferencia, y lo que te dice llega por el móvil. Los días exactos están en los datos."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            lista_p("suenos_nuevos", tr("Cada cuánto tienen un sueño nuevo"),
                    {"normal": tr("a los pocos días"), "rapido": tr("enseguida"), "lento": tr("al cabo de un mes"), "nunca": tr("nunca, un sueño por persona")},
                    tr("Cuando alguien cumple su sueño, al cabo de un tiempo tiene otro, a corto o a largo plazo. Con a los pocos días, que es lo de serie, doce días del juego; "
                       "con enseguida, cuatro; con al cabo de un mes, treinta; con nunca, no tiene más."),
                    depende=D("suenos_gente", cuando=lambda c: c["suenos_gente"])),
            si_no("dormir_calle", tr("Dormir en la calle"),
                  tr("Con sí, que es lo de serie, en el móvil, Dormir aquí, cuando no tienes casa o no llegas: pasas la noche o echas una cabezada donde estés. El sitio sale "
                     "de lo que tienes cerca: el asiento de atrás de tu coche (parado), el cajero de un banco, un portal, los escalones de una iglesia, la arena de la playa o un "
                     "banco de la calle; cada uno abriga y deja descansar a su manera, y nunca como una cama. Al despertar, según el sitio, el barrio (los de una banda, más), "
                     "la hora, el tiempo y el riesgo de la opción, te pueden vaciar los bolsillos, despertar la policía (una multa o que circules; si te buscan, te detienen) "
                     "o calar la lluvia o el frío del invierno, que bajan la salud y el ánimo; y a veces alguien te deja una manta. Con no, solo se duerme en casa, en un hotel "
                     "o en la cárcel. En un servidor en línea no se puede: el reloj es de todos.")),
            lista_p("dormir_calle_riesgo", tr("El riesgo de dormir en la calle"),
                    {"normal": tr("normal"), "bajo": tr("bajo"), "alto": tr("alto")},
                    tr("Cuánto más o menos fácil es que te roben o te despierte la policía al dormir en la calle. Con normal, que es lo de serie, lo de los datos; con bajo, "
                       "la mitad; con alto, casi el doble. La lluvia, el frío y la manta no cambian."),
                    depende=D("dormir_calle", cuando=lambda c: c["dormir_calle"])),
            lista_p("dormir_calle_donde", tr("Dónde se puede dormir fuera de casa"),
                    {"todo": tr("en la calle y en tu coche"), "calle": tr("solo en la calle"), "coche": tr("solo en tu coche")},
                    tr("Con en la calle y en tu coche, que es lo de serie, donde estés: si estás dentro de un coche tuyo parado, en el asiento de atrás; si no, en la calle. "
                       "Con solo en la calle, en el coche no. Con solo en tu coche, hay que estar dentro de un coche tuyo parado."),
                    depende=D("dormir_calle", cuando=lambda c: c["dormir_calle"])),
            lista_p("voces_interiores", tr("Voces interiores"),
                    {"clave": tr("en momentos clave"), "siempre": tr("siempre"), "no": tr("no")},
                    tr("Voces de tu cabeza, cada una ligada a una habilidad o a un rasgo tuyo: la de la calle (tu fama), la del miedo (tu estrés), la del corazón (tus hijos "
                       "y tu pareja), la de la conciencia (tu prestigio) y la del pulso (tu puntería). Se anuncian con su sonido suave y su nombre. Al hablar con alguien de la "
                       "calle, a veces esconde algo (miente, lleva algo en el bolsillo, está triste, en un apuro o nerviosa): la voz que lo nota lo susurra y, si es fuerte en ti, "
                       "aparece en la conversación una respuesta más con efecto de verdad. También hablan con la policía detrás, en un tiroteo, en una cita, con tus hijos y en una "
                       "crisis. Y las ideas que surgen de lo vivido se hacen tuyas en el móvil, en Pensamientos: tardan unos días y dejan una ventaja y un lastre. Con en momentos "
                       "clave, que es lo de serie, hablan de vez en cuando; con siempre, más a menudo; con no, ni voces ni pensamientos. En un servidor en línea no hay voces.")),
            lista_p("estres", tr("Estrés"),
                    {"suave": tr("suave"), "fuerte": tr("fuerte"), "no": tr("no")},
                    tr("El estrés sube con lo duro (tiros, persecuciones, detenciones, la cárcel, una ruptura, un funeral, las facturas) y baja con el tiempo, la familia y los "
                       "desahogos: una copa, el gimnasio, la iglesia, una cita. No se dice con números: se oye en un latido y una respiración sutiles y en frases. Si pasa de "
                       "cierto punto, llega una crisis y eliges cómo afrontarla: una copa, el gimnasio, la iglesia, llamar a alguien, salir al mar o pedir hora en terapia, en "
                       "la Clínica La Colina. Lo que eliges a menudo se queda como hábito, con su ventaja y su lastre. Una crisis puede dejarte las manos temblando (apuntas peor "
                       "unos días), insomnio o, a veces, sangre fría. Con suave, que es lo de serie, sube despacio; con fuerte, más deprisa; con no, no hay estrés. En un servidor "
                       "en línea no hay estrés.")),
            si_no("diario_personal", tr("Diario personal"),
                  tr("Con sí, que es lo de serie, cada noche se escribe solo una entrada en tu diario, con lo que piensas de tu día: cambia de tono con tu estrés, tu fama, "
                     "tu pareja, tus hijos y lo que ha pasado. Se lee en el móvil, por días. Con no, no se escribe. En un servidor en línea no hay diario.")),
            si_no("gustos_cumples", tr("Gustos y cumpleaños"),
                  tr("Con sí, que es lo de serie, cada amistad y cada persona de tu vida social tiene gustos y disgustos que descubres hablando, y su cumpleaños, que se avisa "
                     "la víspera. En el móvil, Gustos y cumpleaños de tu gente. Regalar lo que le gusta vale el doble, y en su cumpleaños, mucho más; lo que no soporta, resta. "
                     "En su ficha, Hablarle de algo: una chispa si le encanta, un frenazo si no. Con no, nada de esto. En un servidor en línea no hay gustos ni cumpleaños.")),
            lista_p("ropa_olor", tr("Ropa sucia y olor"),
                    {"suave": tr("suave"), "realista": tr("realista"), "no": tr("no")},
                    tr("La ropa que llevas se mancha (barro al andar por el campo con lluvia, grasa en el taller, sangre de cerca, comida) y se gasta con los días. La gente "
                       "lo comenta y te coge menos confianza, y, en realista, una mancha de sangre puede delatarte ante un policía cercano. Se lava en casa, con Poner la lavadora, o en la "
                       "Lavandería Burbuja, pagando. Con la vida realista y oliendo mal, en un paso de sigilo los vigilantes te huelen antes de descubrirte, salvo con perfume, "
                       "que venden en la droguería del súper y sube el trato unas horas. Con suave, que es lo de serie, se mancha y se gasta la mitad; con realista, del todo; "
                       "con no, la ropa no se mancha. En un servidor en línea no cuenta.")),
            lista_p("envejecer", tr("Envejecer"),
                    {"despacio": tr("despacio"), "normal": tr("normal"), "no": tr("no")},
                    tr("Tu protagonista cumple años con los días: despacio, que es lo de serie, uno cada {a} días; normal, uno cada {b}; con no, no envejece. Con la edad "
                       "llegan frases y efectos suaves (a partir de los {m}, algo más despacio a pie), que nunca impiden jugar. Tu edad se oye en el móvil, en Cómo estás. "
                       "En un servidor en línea no se envejece.").format(a=VSG.AJV.entero("despacio_dias"), b=VSG.AJV.entero("normal_dias"), m=VSG.AJV.entero("mayor"))),
            si_no("muerte_permanente", tr("Muerte permanente"),
                  tr("Con no, que es lo de serie, al morir despiertas en el hospital, como siempre. Con sí, la muerte es para siempre: se lee tu testamento, que se hace en "
                     "la notaría, junto al Ayuntamiento, y sigues jugando como tu hija o tu hijo adulto, o como quien elegiste para seguir tu historia, con el apellido, lo "
                     "que te dejó, las deudas y los enemigos. Quien hereda es otra persona: empieza con su propia salud, su edad y su aspecto, sin las heridas, las "
                     "adicciones ni los antecedentes de quien murió, y deja de estar por la ciudad como alguien aparte; quien murió queda como recuerdo y se vive el duelo "
                     "unos días. Si no hay nadie, la partida acaba con el resumen de tu vida. En un servidor en línea no hay muerte permanente."),
                  al_cambiar=lambda: app.decir(tr("Atención: muerte permanente activada. Si mueres, no despiertas en el hospital: sigue tu heredero o, si no hay "
                                                   "nadie, la partida termina para siempre.") if cfg["muerte_permanente"] else
                                               tr("Muerte permanente desactivada: al morir, despiertas en el hospital."), True)),
            lista_p("muerte_permanente_relevo", tr("Al morir con muerte permanente"),
                    {"preguntar": tr("preguntar"), "heredero": tr("seguir con el heredero")},
                    tr("Qué pasa al morir con la muerte permanente. Con preguntar, que es lo de serie, tras la lectura del testamento eliges en un menú: seguir como tu "
                       "heredero, si lo hay, empezar una partida nueva o terminar aquí con el resumen de tu vida. Con seguir con el heredero, la historia sigue "
                       "directamente con quien hereda, sin preguntar; si no hay nadie, la partida termina con el resumen de tu vida."),
                    depende=D("muerte_permanente", cuando=lambda c: c["muerte_permanente"])),
            si_no("fans_prensa", tr("Fans y prensa del corazón"),
                  tr("Con sí, que es lo de serie, cuando tienes muchos seguidores en El Muelle hay gente que te para por la calle para hacerse una foto o pedirte un "
                     "autógrafo, y la prensa del corazón publica en El Muelle titulares de tus citas. Con no, nada de esto. Necesita la red social del móvil. En un servidor "
                     "en línea no hay fans."),
                  depende=D("red_social_movil", cuando=lambda c: c["red_social_movil"])),
            si_no("trabajos_mundo", tr("Trabajos de la mina, el campo y el ferry"),
                  tr("Con sí, que es lo de serie, se trabaja donde el mundo ya lo cuenta. En la Mina La Esperanza de Monteferro, turnos de mañana, tarde y noche: la jaula, las galerías de oído, "
                  "los barrenos, la pega, el pico y las vagonetas, con el entibado que cruje, el grisú, el cansancio y los accidentes; es el trabajo mejor pagado, y mejora cuando la mina pasa a la cooperativa de los mineros. "
                  "En la cooperativa de Villaseca, los jornales del tío Anselmo según la estación y el tiempo (arar y cosechar con el tractor, varear la aceituna, vendimiar y cargar sacos) "
                  "y una parcela alquilada para sembrar, cuidar y vender tu cosecha. Y el ferry a Isla Tortuga: billete y travesía de pasajero, de marinero o, con la licencia, de patrón. "
                  "Cada sitio tiene su contrato fijo. Con no, la mina, la cooperativa y la terminal del ferry son lo que eran. En un servidor en línea solo se viaja en el ferry de pasajero.")),
            si_no("vida_talleres", tr("El oficio de mecánico y tu taller"),
                  tr("Con sí, que es lo de serie, en los talleres se trabaja de mecánico jugando el turno: los coches llegan de uno en uno, el cliente cuenta la avería con sus palabras "
                  "y la encuentras tú, de oído (arrancando, en una prueba por la calle), con la máquina de diagnosis o mirando; la reparación se hace paso a paso, con el elevador "
                  "y la herramienta y la pieza buenas, elegidas de oído; entre coches hay teléfono, pedidos y compañeros; y clientes con prisa, tacaños, desconfiados, mayores o "
                  "pandilleros. Paga base y prima, un contrato fijo de los talleres, y tu mano con la mecánica sube y abarata tus reparaciones. La grúa trae coches averiados "
                  "de la carretera. En tu propio taller, el dinero es tuyo: mecánicos, máquinas, piezas, precios y fama, tus mejoras de tuneo montadas por ti, coches restaurados "
                  "y, de noche, el desguace clandestino con su riesgo de redada. El turno rápido de ayudante sigue estando. Con no, los talleres son lo que eran. En un servidor "
                  "en línea se trabaja de mecánico con su nómina, pero tu propio taller es solo sin conexión.")),
            si_no("taller_avisos", tr("Avisos de avería de otros jugadores, de mecánico"),
                  tr("Solo en un servidor en línea de la versión 1.8.1 o posterior. Con sí, que es lo de serie, mientras estás de turno en un taller o trabajando con la grúa te "
                  "llegan, con su sonido, los avisos de los jugadores que piden un mecánico desde el móvil con el coche averiado: aceptas uno con la A en el taller o desde el móvil, "
                  "en Servicios, el GPS te lleva hasta el coche y allí lo arreglas o lo remolcas a un taller, y el servidor te paga. Con no, no te llegan; los coches de otros "
                  "jugadores que llegan a tu taller y trabajar junto a otro mecánico siguen igual.")),
            lista_p("taller_formas", tr("Más formas de trabajar de mecánico"),
                    {"todas": tr("todas"), "de_dia": tr("todas menos la noche"), "solo_turno": tr("solo el turno de siempre")},
                    tr("Con todas, que es lo de serie, en un taller ajeno, además del turno de siempre, hay medio turno (pocos coches y media paga), horas extra con la O al "
                       "acabar los coches (uno más, pagado aparte, si no estás muy cansad[o|a]), turno de noche en los talleres que abren de noche (menos coches, mejor paga y "
                       "averías urgentes, y la grúa de guardia, que de noche paga más) y trabajos sueltos sin turno, cobrados por trabajo. Con tu propia caja de herramientas, "
                       "las llamadas al móvil para ir a domicilio y las chapuzas de los vecinos. Con todas menos la noche, igual pero sin turno de noche ni guardias. Con solo "
                       "el turno de siempre, nada de esto, como en versiones anteriores. En un servidor en línea funciona igual y el servidor comprueba la paga."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"])),
            lista_p("taller_domicilio", tr("Llamadas de mecánico a domicilio"),
                    {"normal": tr("normales"), "a_menudo": tr("a menudo"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Con tu caja de herramientas comprada, te llaman al móvil para ir a domicilio: un coche que no arranca en un aparcamiento, una batería en la carretera "
                       "de la playa, un tractor atascado en el barro. Vas con una furgoneta y solo trabajas con lo que llevas en tu caja. Con normales, que es lo de serie, "
                       "de vez en cuando; con a menudo, el doble; con pocas, alguna; con nunca, no te llaman."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            lista_p("taller_chapuzas", tr("Chapuzas de los vecinos"),
                    {"normal": tr("normales"), "a_menudo": tr("a menudo"), "pocas": tr("pocas"), "nunca": tr("nunca")},
                    tr("Con tu caja de herramientas, los vecinos te piden arreglos pequeños, más baratos que en un taller y cobrados en mano. Bien hechos te dan prestigio en "
                       "el barrio; si los fastidias, se sabe. Con normales, que es lo de serie, de vez en cuando; con a menudo, el doble; con pocas, alguna; con nunca, ninguna."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            lista_p("taller_orden", tr("Orden de las herramientas en el taller"),
                    {"normal": tr("normal"), "estricto": tr("estricto"), "relajado": tr("relajado"), "no": tr("no cuenta")},
                    tr("Al acabar el turno el jefe revisa el banco: lo que queda fuera de su sitio, o una herramienta olvidada dentro del motor, baja la nota, una herramienta "
                       "perdida se descuenta de la paga y tenerlo todo en orden da un plus. Con la G devuelves la herramienta de la mano a su sitio y con la B la dejas o la "
                       "coges del banco. Con normal, que es lo de serie, así; con estricto, lo de fuera pesa más; con relajado, menos; con no cuenta, el jefe no revisa nada "
                       "y las herramientas no se quedan en el banco."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"])),
            lista_p("taller_desgaste", tr("Desgaste de las herramientas de tu caja"),
                    {"normal": tr("normal"), "rapido": tr("rápido"), "lento": tr("lento"), "no": tr("no se gastan")},
                    tr("Las herramientas que compras para tu caja se gastan con el uso y acaban rompiéndose; las de gama mejor aguantan más y ahorran tiempo. Avisa cuando a "
                       "una le queda poco. Con normal, que es lo de serie, así; con rápido, duran la mitad; con lento, el doble; con no se gastan, duran siempre."),
                    depende=D("vida_talleres", cuando=lambda c: c["vida_talleres"] and c["taller_formas"] != "solo_turno")),
            si_no("mercado_negro", tr("Mercado negro: encargos de suministro, receptadores y reventa por barrio"),
                  tr("Con sí, que es lo de serie, en el móvil hay una sección Mercado negro. Cada día, unos contactos piden una cantidad de una mercancía con un plazo: tú decides si asaltas "
                     "el local que la guarda, si la compras o si la produces en un sitio tuyo, y la entregas en persona. Tras unos cuantos coches robados te llaman los receptadores: "
                     "cada desguace busca hoy unos modelos y paga una prima por ellos. Y lo que se paga por la mercancía cambia cada día y en cada barrio, también lo de las sustancias "
                     "con el contenido para adultos. Con no, nada de esto aparece y los precios son los de siempre. En un servidor en línea no hay mercado negro: el dinero lo arbitra el servidor.")),
            lista_p("precios_receptador", tr("Precios del receptador"),
                    {"semana": tr("con su semana"), "fijos": tr("fijos")},
                    tr("Con su semana, que es lo de serie, cada receptador (cada desguace y lo que se paga por la mercancía en cada barrio) sigue un patrón semanal que no se "
                       "dice: unas semanas paga al azar, otras va bajando y otras tiene un pico, pequeño o grande. El de la semana que viene depende del de esta, así que se "
                       "aprende; y por los rumores de la calle, la peluquería, el taxi o El Muelle te enteras de qué días paga más. Lo que has oído sale en el móvil, en Mercado "
                       "negro. Con fijos, los precios cambian cada día como antes, sin forma. Necesita el mercado negro. En un servidor en línea no hay mercado negro."),
                    depende="mercado_negro"),
            si_no("ceder_negocios", tr("Poder ceder tus negocios y devolverlos a como estaban"),
                  tr("Con sí, que es lo de serie, en el menú de cada negocio tuyo (comprado, tomado o del crimen) aparece Ceder el negocio: renuncias a él sin desmantelarlo, "
                  "con su gente en sus puestos y tus mejoras, y vuelve a su dueño de antes, a la banda de antes o a quienes lo llevan. Dejas de cobrarlo y de pagar impuestos por él; "
                  "a cambio ganas prestigio y fama en la calle, la gente lo recuerda y, si lo llevaste el tiempo suficiente, te pagan por la marca que dejaste. "
                  "En un servidor en línea vuelve a estar en venta, sin dinero, y el prestigio sale de cuánto tiempo fue tuyo allí. Con no, no aparece.")),
            si_no("coches_a_la_vista", tr("Coches aparcados con algo dentro"),
                  tr("Con sí, que es lo de serie, en algunos coches aparcados se ve algo de valor desde la ventanilla, como un portátil o una cámara, que te llevas si robas el coche "
                     "o rompiendo la ventanilla; alguno tiene la puerta sin el seguro echado, y otros algún golpe. Cada plaza cambia cada día. Mirar por la ventanilla, con Mayúsculas I, "
                     "dice además el modelo, el color, cómo está y si tiene alarma, con esta opción o sin ella. Con no, los coches aparcados son como antes. En un servidor en línea "
                     "no hay nada que coger dentro.")),
            si_no("espectaculos", tr("Teatro y conciertos"),
                  tr("Con sí, que es lo de serie, en el Teatro Principal de San Lucero, el Cine Avenida, el Cine de verano, el Cine Minero y la Taberna La Sirena hay cartelera: "
                  "comedia, drama y musical; conciertos de pop, rock, flamenco, música clásica y ópera, cada uno sus días y a su hora. En la taquilla compras la entrada para ti o también para tu "
                  "pareja, quien va contigo o un amigo, y la función se vive por partes y con sonido: el público, el telón o la orquesta que afina, cada parte con su música, las "
                  "risas o los aplausos, el intermedio y el final, con la ovación y a veces un bis. Intro adelanta, N repite, Tabulador dice el momento y Escape sale. Sube el ánimo "
                  "y acerca a quien va contigo. Ir al teatro y a un concierto son además planes de Vida social: se queda para una función de la cartelera y cuenta como una cita. "
                  "Con no, los cines ponen su película como siempre. En un servidor en línea la entrada es gratis.")),
            si_no("vida_estadio", tr("El estadio y el Atlético Bravo"),
                  tr("Con sí, que es lo de serie, el Atlético Bravo juega su liga: una jornada cada pocos días, con su clasificación, y al final de la temporada los primeros "
                     "suben de categoría y los últimos bajan. Los partidos de casa se viven en el Estadio Municipal, por partes y con su sonido (el público, los cánticos, "
                     "el silbato y los goles), solo o con tu pareja o un amigo; los de fuera se oyen por la radio en una casa de apuestas. Se apuesta al resultado en la "
                     "taquilla o en una casa de apuestas, y la radio y el periódico cuentan cómo va el equipo. Con no, el estadio es un monumento, como antes. "
                     "En un servidor en línea de la versión 1.8.1 o posterior la temporada la lleva el servidor, la misma para todos, y las apuestas las cobra y "
                     "las paga él; en uno anterior la entrada es gratis y no se apuesta.")),
            si_no("vida_universidad", tr("La universidad"),
                  tr("Con sí, que es lo de serie, en la Universidad de San Lucero te matriculas en una carrera (empresa, ingeniería, enfermería, derecho o turismo), vas a "
                     "clase, estudias y te examinas, con compañeros, becas y alguna fiesta. El grado cuenta como los títulos de academia a los que equivale, paga más en su "
                     "contrato fijo, acerca los ascensos y abre trabajos de titulado en la Oficina de empleo. Con no, la universidad es un monumento, como antes, y los "
                     "grados que tengas no cuentan. En un servidor en línea de la versión 1.8.1 o posterior se estudia igual y tu progreso va con tu personaje; "
                     "en uno anterior no hay matrícula ni clases.")),
            lista_p("lecciones_clase", tr("Lecciones por clase en la universidad"),
                    {2: tr("dos"), 3: tr("tres"), 4: tr("cuatro")},
                    tr("Cuántas lecciones explica el profesor en cada clase de la universidad. Cada asignatura tiene sus propios temas y no se repite ninguno hasta "
                       "haberlos oído todos. Con tres, que es lo de serie, la clase dura lo de siempre; con cuatro, se escucha más; con dos, va más deprisa."),
                    depende=D("vida_universidad")),
            lista_p("combates_gimnasio", tr("Lo que dan los combates del gimnasio"),
                    {"deporte": tr("deporte: prestigio y forma física"), "calle": tr("fama en la calle, como antes")},
                    tr("El boxeo y las artes marciales mixtas del gimnasio son deporte reglado: con guantes, árbitro y médico, en el ring del club. Con deporte, que es lo de "
                       "serie, ganar da reconocimiento entre los vecinos y forma física, no fama en la calle, que es de las peleas sin reglas de las misiones y los mods. "
                       "Con fama en la calle, como antes de la versión 1.8.4. El premio en dinero es igual con las dos.")),
            si_no("vida_biblioteca", tr("La biblioteca"),
                  tr("Con sí, que es lo de serie, en la Biblioteca Municipal se escuchan audiolibros por capítulos, leídos por el lector de pantalla, que pasan el rato y suben "
                     "el ánimo; y se estudian libros que se notan en el juego: mecánica, cocina, primeros auxilios, idiomas, pesca y conducción. Con el carné, gratis, te "
                     "llevas libros en préstamo y los escuchas desde el móvil; si los devuelves tarde, multa. Con no, la biblioteca es un monumento, como antes, y lo "
                     "aprendido en los libros no cuenta. En un servidor en línea de la versión 1.8.1 o posterior hay carné, préstamos y multas como sin conexión; "
                     "en uno anterior solo se escucha y se estudia en la sala.")),
            si_no("vida_museos", tr("Los museos y el cementerio"),
                  tr("Con sí, que es lo de serie, el Museo del Mar y el Museo de la Ciencia se visitan sala por sala con su audioguía, con el planetario y con quien vaya "
                  "contigo, como una cita; en la sala del pirata Tuerto hay pistas de su tesoro; se puede trabajar de conservador, con visitas guiadas, conservación, "
                  "guardias de noche, exposiciones, tasaciones y ascensos; lo que encuentras buceando se dona o se vende al museo; y en el Cementerio de la Alameda "
                  "está la tumba de tu padre, con sus flores y sus recuerdos, que llegan según avanza la historia. Para quien va por el lado oscuro, un golpe al museo "
                  "con ayuda desde dentro. Con no, son monumentos, como antes. En un servidor en línea se visitan sin pagar; en uno de la versión 1.8.1 o posterior "
                  "se trabaja de conservador y se vende al museo, pero el golpe es solo sin conexión.")),
            si_no("vida_iglesias", tr("La vida en las iglesias"),
                  tr("Con sí, que es lo de serie, en las iglesias se entra: la misa a sus horas, más los domingos, vivida por partes y con su sonido (las campanas, el órgano, "
                  "las lecturas, la homilía, la colecta, la paz, la comunión y la bendición); la confesión, que cuenta lo que de verdad has hecho y nunca te denuncia; "
                  "velas, rezos y donativos; las fiestas del patrón con su procesión por las calles; el coro; los bautizos y funerales de los vecinos; y la boda por la iglesia "
                  "si estáis prometidos. Para quien va por el lado oscuro, forzar el cepillo y una congregación de puerta abierta que blanquea donativos. "
                  "Con no, las iglesias son monumentos con su campana, como antes. En un servidor en línea no hay colecta, donativos, boda, cepillo ni congregación.")),
            si_no("boda_iglesia_casados", tr("Boda por la iglesia también para quien ya está casado por lo civil"),
                  tr("Con sí, que es lo de serie, si os casasteis con la boda sencilla podéis celebrar después vuestra boda religiosa: se habla con el sacerdote de cualquier iglesia, "
                  "se fija el día y se vive con su ceremonia aparte, la entrada, la homilía, los votos y los anillos. Seguís casados como estabais; sube el ánimo y la relación. "
                  "Con no, quien ya está casado no puede, como antes.")),
            lista_p("confesion_misa", tr("Confesarte cuando está a punto de empezar la misa"),
                    {"esperar": tr("el sacerdote te pide que vuelvas al terminar"), "libre": tr("te confiesa igual")},
                    tr("La confesión lleva su rato. Con el sacerdote te pide que vuelvas al terminar, que es lo de serie, si la misa está a punto de empezar o ya ha "
                       "empezado, el sacerdote te dice que ahora no puede y que vuelvas después: así no te quedas sin misa. Cuánto antes, está en los datos. Con te "
                       "confiesa igual, como antes: te confiesas y, si al salir ya ha empezado, te has perdido la misa."),
                    depende=D("vida_iglesias", cuando=lambda c: c["vida_iglesias"])),
        ], tr("Ser buena persona, delincuente o las dos cosas: cuánto pesan el prestigio y la fama, los impuestos, los antecedentes y las relaciones.")),
        seccion(tr("Golpes, oficios y encargos"), __import__("juego.golpes_oficios", fromlist=["x"]).opciones(lista_p, si_no, D),
                tr("Preparar el golpe escuchando, disfraces y uniformes, duelos a navaja, el detective privado, los sitios abandonados, el fraude al seguro, "
                   "los recados de los vecinos, los rituales del oficio, las asignaturas sueltas y las carreras ilegales.")),
        seccion(tr("La alcaldía: ser alcalde o alcaldesa"), __import__("juego.alcaldia", fromlist=["x"]).opciones(lista_p, si_no, D),
                tr("Presentarte a las elecciones de cualquier localidad y gobernarla: la campaña, el despacho, el presupuesto, el pleno, las obras, las crisis, "
                   "la corrupción y tomar el ayuntamiento sin elecciones. Cuánto cuesta la campaña, cada cuánto hay crisis y asuntos, y el riesgo de la corrupción.")),
        seccion(tr("Las épocas: viajar en el tiempo"), __import__("juego.epocas", fromlist=["x"]).opciones(lista_p, si_no, D),
                tr("Para las localidades de otra época, como New Calder en 1929: lo que llevas encima al cruzar, lo que dice la gente de lo que no es de su época, "
                   "lo que pagan los coleccionistas en el presente y lo que te cuenta el diario al llegar.")),
        seccion(tr("Modo constructor: construir lo tuyo"), __import__("juego.constructor", fromlist=["x"]).opciones(lista_p, si_no, D),
                tr("Comprar o alquilar una parcela, dibujar el plano de oído, el permiso de obra y el inspector, construir con una constructora, con obreros o con tus manos, "
                   "y usar lo construido: vivir, alquilar pisos, abrir un negocio o esconder a tu banda. Cuánto viene el inspector, lo que tardan las obras y los precios.")),
        seccion(tr("El móvil y el portátil"), __import__("juego.portatil", fromlist=["x"]).opciones(lista_p, si_no, D),
                tr("Qué aplicaciones van en el móvil y cuáles en el ordenador portátil al empezar, la batería del portátil y si te lo pueden robar.")),
        seccion(tr("Juegos de mesa, karaoke y torneos"), [
            si_no("mesa_brisca", tr("Brisca"),
                  tr("Con sí, que es lo de serie, en los bares, las tabernas y los casinos se juega a la brisca, a dos o a cuatro por parejas, y en casa con tu familia. "
                     "Es de baraja española: tres cartas, la muestra que dice el triunfo y gana quien pasa de sesenta puntos. Con no, la brisca no sale.")),
            si_no("mesa_tute", tr("Tute"),
                  tr("Con sí, que es lo de serie, se juega al tute a dos en los bares, las tabernas, los casinos y en casa, con sus cantes de veinte y de cuarenta y el arrastre al acabarse el mazo. "
                     "Con no, el tute no sale.")),
            si_no("mesa_mus", tr("Mus"),
                  tr("Con sí, que es lo de serie, se juega al mus a cuatro, por parejas, en los bares, las tabernas y los casinos: el mus, la grande, la chica, los pares, el juego, "
                     "los envites y el órdago. Con no, el mus no sale.")),
            si_no("mesa_parchis", tr("Parchís"),
                  tr("Con sí, que es lo de serie, se juega al parchís, de dos a cuatro, en los bares, los casinos y en casa: el dado, comer, las barreras y la meta. Con no, el parchís no sale.")),
            si_no("mesa_ajedrez", tr("Ajedrez"),
                  tr("Con sí, que es lo de serie, se juega al ajedrez en los casinos, las tabernas y en casa, con el tablero recorrido de oído con las flechas y cada jugada dicha, "
                     "como caballo de g1 a f3. Con no, el ajedrez no sale.")),
            lista_p("mesa_dificultad", tr("Nivel de los rivales de mesa"),
                    {"rival": tr("el de cada rival"), "facil": tr("todos fáciles"), "normal": tr("todos normales"), "dificil": tr("todos difíciles")},
                    tr("Cada rival de los juegos de mesa tiene su nivel: fácil se equivoca a menudo, normal de vez en cuando y difícil casi nunca, y en el ajedrez piensa más jugadas. "
                       "Con el de cada rival, que es lo de serie, juega cada uno con el suyo: lo dice al retarle. Con los otros valores, todos juegan con ese nivel, "
                       "también tu pareja, tus hijos y tus amigos en casa y los rivales de los torneos."),
                    depende=D("mesa_brisca", "mesa_tute", "mesa_mus", "mesa_parchis", "mesa_ajedrez", cuando=lambda c: any(c[k] for k in ("mesa_brisca", "mesa_tute", "mesa_mus", "mesa_parchis", "mesa_ajedrez")), cadena=False)),
            si_no("mesa_apuestas", tr("Apostar dinero en los juegos de mesa"),
                  tr("Con sí, que es lo de serie, en los bares, las tabernas y los casinos se puede apostar antes de cada partida: cada uno pone lo mismo y quien gana se lo lleva; "
                     "en un empate cada uno recupera lo suyo, y si la dejas a medias lo pierdes. En casa y en los torneos nunca se apuesta. Con no, se juega siempre sin dinero."),
                  depende=D("mesa_brisca", "mesa_tute", "mesa_mus", "mesa_parchis", "mesa_ajedrez", cuando=lambda c: any(c[k] for k in ("mesa_brisca", "mesa_tute", "mesa_mus", "mesa_parchis", "mesa_ajedrez")), cadena=False)),
            si_no("mus_senas", tr("Mus: tu compañero te dice sus señas"),
                  tr("En el mus, los compañeros se avisan por señas de lo mejor que llevan: dos reyes, duples, la treinta y una. Con sí, que es lo de serie, al empezar los lances "
                     "el juego te dice la seña que te hace tu compañero, y está en el menú de la partida. Con no, juegas sin saber lo que lleva."),
                  depende=D("mesa_mus", cuando=lambda c: c["mesa_mus"])),
            si_no("karaoke", tr("Karaoke en los bares"),
                  tr("Con sí, que es lo de serie, en los bares que tienen karaoke se canta: suena la base de una canción inventada y, a cada nota que suena a la izquierda, en el centro o a la derecha, "
                     "pulsas a tiempo la flecha de ese lado, arriba para el centro. Al final, aplausos o abucheos; sube el ánimo y la relación con quien va contigo. Con los minijuegos de reflejos "
                     "resueltos solos, se canta sola con un resultado medio; con la velocidad del juego más baja, la base va más despacio. Con no, no hay karaoke.")),
            lista_p("torneos", tr("Torneos"),
                    {"normal": tr("de vez en cuando"), "pocos": tr("pocos"), "muchos": tr("muchos"), "no": tr("no")},
                    tr("Torneos de mus, tute, brisca, parchís, ajedrez, billar, dardos y pesca, cada uno en su sitio, a su hora y cada cierto número de días. La radio los anuncia por la mañana "
                       "del día que toca y el tablón de los bares, las tabernas y los casinos dice los próximos, los campeones y tus récords; te inscribes allí, y el día y a la hora, "
                       "en el sitio, juegas las rondas a eliminatoria contra rivales cada vez más fuertes. El campeón y el finalista se llevan su premio. Con de vez en cuando, que es lo de serie, "
                       "cada torneo se celebra cada semana o cada dos; con pocos, la mitad de veces; con muchos, el doble; con no, no hay torneos. En un servidor en línea no hay torneos.")),
        ], tr("Brisca, tute, mus, parchís y ajedrez, el karaoke de los bares y los torneos con calendario.")),
        seccion(tr("El tiempo, las noticias y las fiestas"), [
            lista_p("narrador_sucesos", tr("Cómo vienen los sucesos"),
                    {"como_hoy": tr("como siempre"), "tranquilo": tr("tranquilo"), "escalada": tr("en escalada"), "loco": tr("loco, azar puro")},
                    tr("El ritmo de los sucesos callejeros: atracos, peleas, maletines perdidos y los demás. Con como siempre, que es lo de serie, salen como hasta ahora. "
                       "Con tranquilo, salen pocos y muy espaciados, y menos de los violentos. Con en escalada, la tensión sube y baja en una curva de unas horas del reloj del juego: "
                       "en lo alto salen más seguidos y más atracos y peleas, en lo bajo más objetos perdidos, y al final de cada curva hay un respiro sin sucesos. "
                       "Con loco, azar puro: a veces dos seguidos y a veces nada en mucho rato. En un servidor en línea funciona igual."),
                    depende=D("sucesos", cuando=lambda c: c["sucesos"])),
            si_no("narrador_buenos_dias", tr("Buenos días del narrador"),
                  tr("Con sí, que es lo de serie, cada narrador menos el de como siempre te da los buenos días por la mañana, a las ocho, con su frase y su sonido. Con no, se calla."),
                  depende=D("narrador_sucesos", cuando=lambda c: c["narrador_sucesos"] != "como_hoy")),
            lista_p("calma_peligro", tr("Calma después del peligro"),
                    {"corta": tr("corta"), "larga": tr("larga"), "no": tr("no")},
                    tr("Después de una persecución larga o de un tiroteo, durante un rato no sale ningún suceso callejero nuevo, para que el oído descanse: suena un respiro y se dice. "
                       "Con corta, que es lo de serie, media hora del reloj del juego, más o menos un minuto de verdad; con larga, algo más de una hora; con no, como antes. "
                       "Los minutos, y cuánto tiene que durar la persecución o cuántos enemigos tienen que caer, están en los datos. En un servidor en línea funciona igual.")),
            si_no("periodico_manana", tr("El periódico de la mañana"),
                  tr("Con sí, que es lo de serie, cada medianoche sale el Diario de Puerto Bravo con lo que pasó ayer: tus delitos que alguien vio, con tu descripción y nunca tu nombre, "
                     "los tiroteos, los atracos, las carreras, las bodas y los nacimientos, el fútbol, el día de los comercios, el tiempo, las fiestas y lo que se dice en la calle. "
                     "A veces exagera o se equivoca de barrio. Se compra en el quiosco del periódico o en el móvil y se lee por secciones. Las noticias tienen efecto: si dice que la policía "
                     "vigilará un barrio, allí hay más patrullas unos días; unas rebajas llevan más gente a ese barrio. En la redacción pagas para tapar lo tuyo de mañana o airear algo contra otro, "
                     "y hasta puedes comprar el periódico. Con no, el quiosco es como antes. En un servidor en línea no hay periódico de la mañana.")),
            si_no("tertulia_radio", tr("Tertulia de la radio"),
                  tr("Con sí, que es lo de serie, de noche, de las diez a las dos, la emisora de noticias emite una tertulia: llaman oyentes de la ciudad y opinan de lo que ha pasado, "
                     "de tu fama, del tiempo y de las fiestas. Desde el móvil, a esas horas, puedes llamar tú y elegir qué decir, una vez por noche; lo que dices cambia un poco tu fama o tu prestigio. "
                     "Con no, de noche se oyen las noticias de siempre. En un servidor en línea no hay tertulia.")),
            si_no("cronica_ciudad", tr("La crónica de Puerto Bravo"),
                  tr("Con sí, que es lo de serie, se escribe sola una crónica con lo importante de la partida: las misiones que cierras, lo que llegas a ser, los temporales, las fiestas y las portadas. "
                     "Se lee año a año en la biblioteca, en los museos y en el móvil, con el título que mejor describe tu vida, que también queda escrito al cambiar de protagonista. "
                     "Con no, no se escribe. En un servidor en línea no hay crónica.")),
            lista_p("duracion_dia", tr("Duración del día"),
                    {"normal": tr("normal, {n} minutos").format(n=DIA.entero("normal")), "corto": tr("corto, {n} minutos").format(n=DIA.entero("corto")),
                     "largo": tr("largo, {n} minutos").format(n=DIA.entero("largo")), "muy_largo": tr("muy largo, {n} minutos").format(n=DIA.entero("muy_largo")),
                     "a_tu_gusto": tr("a tu gusto")},
                    tr("Cuántos minutos reales dura un día entero del juego. Normal, que es lo de serie, {n} minutos; corto, {c}; largo, {l}; muy largo, {m}; o a tu gusto, con los minutos que ").format(
                        n=DIA.entero("normal"), c=DIA.entero("corto"), l=DIA.entero("largo"), m=DIA.entero("muy_largo")) + tr(
                       "elijas debajo. Con el día más largo las horas pasan más despacio: tienes más tiempo para todo, pero el hambre, el sueño, las tiendas y los encargos siguen las horas "
                       "del juego. En un servidor en línea manda el reloj del servidor, igual para todos, y esta opción no cuenta.")),
            numero("duracion_dia_minutos", tr("Minutos que dura el día a tu gusto"), 20, 240, 4,
                   tr("Con la duración del día a tu gusto, cuántos minutos reales dura un día del juego: de 20 a 240, de 4 en 4. De serie, 60. Cámbialo con las flechas izquierda y derecha. "
                      "En un servidor en línea manda el reloj del servidor."),
                   depende=D("duracion_dia", cuando=lambda c: c["duracion_dia"] == "a_tu_gusto")),
            lista_p("tiempo_variado", tr("Tiempo variado"),
                    {"como_hoy": tr("como siempre, solo lluvia"), "variado": tr("variado"), "muy_variado": tr("muy variado")},
                    tr("Con como siempre, que es lo de serie, solo llueve o no, como hasta ahora. Con variado, cada hora puede cambiar el tiempo según la estación: lluvia; niebla, en la que "
                       "la policía y los testigos ven menos y el ferry hace sonar la sirena; levante, viento fuerte que nota la pesca, el golf, el paracaídas y el vuelo; y calor, con más sed "
                       "con la vida realista y la gente a la sombra a mediodía. Con muy variado, cambia más a menudo y dura menos. Cada tiempo tiene su sonido y su anuncio, y la T lo dice. "
                       "En un servidor en línea el tiempo es el de siempre.")),
            si_no("temporales", tr("Temporales y gota fría"),
                  tr("Con sí, que es lo de serie, el tiempo variado trae también temporal en la costa, con olas contra el espigón, el ferry cerrado y el mar que golpea tu barco, "
                     "y gota fría, con las calles inundadas unas horas: el coche se cala en los charcos, tu garaje puede coger agua y el seguro lo paga, o lo hinchas a tu riesgo, "
                     "y el agua arrastra género de las tiendas, que se puede coger. Con no, nada de esto."),
                  depende=D("tiempo_variado", cuando=lambda c: c["tiempo_variado"] != "como_hoy")),
            si_no("niebla_radar", tr("La niebla acorta el radar y el escáner"),
                  tr("Con sí, con niebla el radar del Tabulador y el escáner de las letras encuentran a la gente, los vehículos y los objetos más cerca, como si de verdad se viera menos. "
                     "Los lugares se siguen encontrando igual. Con no, que es lo de serie, no cambian."),
                  depende=D("tiempo_variado", cuando=lambda c: c["tiempo_variado"] != "como_hoy")),
            si_no("estaciones_ciudad", tr("Estaciones del año"),
                  tr("Con sí, que es lo de serie, toda la ciudad sigue el calendario de las estaciones del campo y la caza: en verano hay turistas, más gente, más carteristas entre el gentío, "
                     "más policía, la playa llena y la comida algo más cara; en invierno la costa se queda vacía. Al cambiar de estación se anuncia, y la T la dice. Cuántos días dura cada "
                     "estación está en los datos. Con no, la ciudad es igual todo el año. En un servidor en línea no hay estaciones en la ciudad.")),
            si_no("fiestas_calendario", tr("Fiestas del calendario"),
                  tr("Con sí, que es lo de serie, cada localidad tiene sus fiestas con fecha: San Juan con hogueras en la playa, la Virgen del Carmen con la procesión de barcos, el Carnaval, "
                     "la Nochevieja con las campanadas, los Reyes, la feria y la fiesta mayor de cada pueblo, que coincide con la de su iglesia. Se anuncian días antes por la radio o con una carta, "
                     "están en la agenda del móvil, y durante sus horas suenan alrededor de su sitio, hay más gente, más controles y carteristas, y en algunas puedes montar un puesto desde el móvil, "
                     "en El tiempo, las estaciones y las fiestas. Con no, no hay fiestas del calendario. En un servidor en línea tampoco.")),
            *__import__("juego.nochevieja", fromlist=["x"]).opciones(lista_p, D),     # la Nochevieja vivida en la plaza con los tuyos (1.8.4, foro)
        ], tr("El narrador de los sucesos, la calma después del peligro, el periódico, la tertulia, la crónica, el tiempo, las estaciones y las fiestas.")),
        Opcion(tr("Personas e inteligencia artificial"), lambda: __import__("juego.menus_charla", fromlist=["x"]).opciones_ia(app),
               ayuda=tr("Cómo contestan las personas de la calle cuando les escribes lo que quieres: con el motor del juego o con una inteligencia artificial.")),
        seccion(tr("Partidas guardadas"), [
            __import__("juego.herencia_personaje", fromlist=["x"]).opcion_preferencias(app),
            __import__("juego.saved_games", fromlist=["x"]).menu_option(app),
            si_no("guardado_por_ranura", tr("Cada partida en su ranura, con su guardado automático y el rápido"),
                  tr("Con sí, que es como viene, cada partida es la de su ranura: el guardado automático, el rápido y el de un cierre inesperado van a la ranura de la partida que juegas, "
                  "y nunca pisan la de otro personaje. Una partida nueva toma la primera ranura libre al guardarse. Antes de escribir encima, lo que había queda como copia anterior, "
                  "y en Cargar partida puedes volver a ella. Con no, como antes de la versión 1.7.4: el guardado automático y el rápido van a dos archivos que comparten todas las partidas.")),
            si_no("guardado_emergencia_aparte", tr("Tras un cierre inesperado o al actualizar, guardar aparte sin pisar tu ranura"),
                  tr("Con sí, que es lo de serie, si el juego se cierra por un fallo o para actualizarse mientras juegas, lo que llevabas sin guardar se guarda aparte, "
                  "como Recuperado tras un cierre, y tu ranura queda como estaba. Al volver al menú principal el juego te pregunta si lo recuperas, que lo pone en su ranura "
                  "con lo que había como copia anterior, si lo dejas para más tarde, que también está en Cargar partida, o si lo descartas, por ejemplo si estabas probando "
                  "trucos que no querías guardar. Con no, como antes: va directo a la ranura de la partida, con su copia anterior.")),
            lista_p("modo_guardar", tr("Guardar la partida"),
                    {"libre": tr("libre, cuando quieras"),
                     "casa": tr("solo durmiendo en una casa tuya. Atención: sin guardar desde la pausa, rápido ni automático"),
                     "casa_sitios": tr("solo durmiendo en casa, en un hotel o en tu tienda. Atención: sin guardar desde la pausa, rápido ni automático")},
                    tr("Un modo exigente, para quien quiera que cada riesgo cuente. Con libre, que es lo de serie, guardas cuando quieras: desde la pausa, con F5, en tus casas, "
                       "y se guarda sola al acabar las misiones. Con solo durmiendo en una casa tuya, la partida solo se guarda al dormir en una casa tuya: al despertar se guarda sola "
                       "en la ranura de la partida; no hay guardado desde la pausa, ni rápido con F5, ni automático tras las misiones, así que si te pasa algo vuelves a lo último que guardaste. "
                       "Con solo durmiendo en casa, en un hotel o en tu tienda, también cuenta dormir en los hoteles, los hostales y las pensiones (los sitios de los datos) y en la tienda de campaña. "
                       "Nunca se quita la recuperación tras un cierre inesperado del juego o al actualizar: eso sigue funcionando con cualquier valor. "
                       "En un servidor en línea tu personaje lo guarda el servidor y esta opción no cuenta.")),
            lista_p("opciones_partida", tr("Al cargar una partida, sus opciones de juego"),
                    {"avisar": tr("avisar si son otras que las de ahora"), "recuperar": tr("ponerlas, para jugarla como la dejaste"), "no": tr("no decir nada")},
                    tr("Las opciones son tuyas y valen para todas tus partidas, pero cada partida guarda además las opciones de juego que tenías al guardarla: "
                       "la dificultad, la vida realista con el hambre y la sed, la policía, el combustible y las demás de Combate y dificultad, Movimiento y conducción, "
                       "La calle y Vida, reputación y consecuencias. Las de voz, sonido y orientación no. Con avisar, que es lo de serie, al cargarla el juego te dice cuáles "
                       "son distintas de las de ahora, y las pones cuando quieras con la opción de debajo. Con ponerlas, se ponen solas al cargarla y te dice cuáles ha cambiado. "
                       "Con no decir nada, juegas con las de ahora sin aviso. Una partida guardada antes de la versión 1.8.3 no tiene las suyas.")),
            dep.marcar(Opcion(lambda: tr("Usar las opciones de juego de esta partida: {n} distintas").format(n=len(dep.pendientes(app))),
                              lambda: dep.usar_las_de_la_partida(app),
                              ayuda=tr("Pone las opciones de juego que tenía la partida que juegas cuando la guardaste, y dice cuáles cambia. Solo se ve con una partida cargada "
                                       "cuyas opciones de juego son distintas de las de ahora.")),
                       None, tr("Usar las opciones de juego de esta partida"), D(cuando=lambda c: bool(dep.pendientes(app)))),
        ], tr("Dónde se guarda cada partida.")),
        seccion(tr("Contenido para adultos"), [
            dep.marcar(Opcion(lambda: tr('Contenido para mayores de 18 años: {v}').format(v=(tr('activado') if cfg['adultos'] else tr('desactivado'))), ajuste=adultos,
                   ayuda=tr("Añade relaciones sentimentales y sexuales, ligar con cualquiera, aventuras, compañía de pago, drogas y trapicheo, contado de forma sensual pero sin escenas explícitas. Todo tiene consecuencias en el ánimo, la salud, la reputación y las relaciones. Desactivado, nada de eso aparece en el juego.")),
                       "adultos", tr("Contenido para mayores de 18 años")),
            lista("atraccion", tr("Me atraen"), tr("Con quién puedes coquetear, sea cual sea tu protagonista: no depende de si juegas con un hombre o con una mujer. "
                                                   "Con «hombres», en Vida social, en Brava Cita, en la calle y en la pista del club te salen hombres para ligar, tantos como mujeres con «mujeres»; "
                                                   "con «todos», unos y otras. A quien no te atrae se le trata como amistad: podéis quedar, tomar algo o salir, pero sin coqueteo. "
                                                   "Si con una protagonista quieres ligar con hombres, pon aquí «hombres» o «todos»."), depende=SENTIMENTAL),
            si_no("social_solo_atrae", tr("En Vida social, solo quien me atrae"),
                  tr("Con no, que es lo de serie, en Vida social sale todo el mundo y quien no te atrae es una amistad, para tomar algo o salir. "
                  "Con sí, solo sale quien te atrae según Me atraen: a quien no, ni se le ve, ni te llama ni te invita, aunque ya os conocierais. Tu pareja y quien vive contigo salen siempre. "
                  "A quien no te interese también lo puedes quitar de tu móvil, sea quien sea."), depende=SENTIMENTAL),
            lista("mi_genero", tr("Soy"), tr("Sirve para saber a quién le puedes gustar: a la gente de la calle y de la pista del club le gustan unos los hombres, otros las mujeres y otros los dos, "
                                             "y en Brava Cita cada perfil dice a quién busca. Si prefieres no decirlo, en la calle le puedes gustar a cualquiera, y en Brava Cita cuenta "
                                             "el de tu protagonista. No cambia quién te atrae a ti: eso es Me atraen."), depende=SENTIMENTAL),
            si_no("pareja_convive", tr("Vida en pareja: poder pedirle a tu pareja que se venga a vivir contigo"),
                  tr("Con sí, en la ficha de tu pareja aparece la opción de pedirle que se mude a una de tus casas. Cada persona decide: unas aceptan cuando la relación va bien, y otras no dejan su casa por nadie. "
                  "Si acepta, te la encuentras en casa, cocina para los dos o te pide que cocines tú, te pide cosas de vez en cuando y nota si no apareces. Puedes pedirle que se vaya. "
                  "Con no, que es como viene, cada uno sigue en su casa. Los planes nuevos en pareja no dependen de esta opción. Solo jugando en solitario."), depende="adultos"),
            si_no("noche_por_pasos", tr("La noche con alguien, paso a paso"),
                  tr("Con sí, cuando pasas la noche con alguien decides tú qué haces en cada momento y la otra persona responde. Fijarte en lo que quiere, y parar si te lo pide, es lo que hace que salga bien. "
                  "Se sigue contando de forma sensual, sin escenas explícitas. Con no, la noche se cuenta en un par de frases, como antes."), depende="adultos"),
            si_no("escenas_directas", tr("Escenas privadas con lenguaje directo"),
                  tr("Con sí, antes de la noche la otra persona te propone pasarla juntos y tú dices que sí o que no; luego hay un momento a solas, que con cada persona de tu vida social puede ser uno de sus relatos, "
                  "y se cuenta con un lenguaje más directo, siempre consentido y sin descripciones gráficas. Puedes pedir una pausa o terminar cuando quieras, y si te pide preservativo y no llevas, lo dejáis para otro día. "
                  "Con la noche paso a paso, también se juega. Con no, que es como viene, la noche se cuenta como siempre. Solo jugando en solitario."), depende="adultos"),
            si_no("minijuego_laboratorio", tr("El laboratorio, con su minijuego"),
                  tr("Con sí, cada tanda del laboratorio clandestino se juega: un minijuego de oído en el que mantienes un tono igualado a otro, y cuanto mejor lo haces, más unidades sacas. "
                  "Con no, la tanda sale al momento, normal, y sin peligro de que arda. El material, el olor que pueden notar los vecinos y lo demás siguen igual."), depende="adultos"),
        ], tr("Activa o desactiva los temas para mayores de 18 años.")),
        __import__("juego.menus_trucos", fromlist=["x"]).seccion_opciones(seccion, si_no),
        Opcion(tr("Mods: activar o desactivar"), lambda: __import__("juego.gestor_mods", fromlist=["x"]).menu(app),
               ayuda=tr("La lista de mods instalados, cada uno con si está activado o no. Intro lo cambia. Los cambios se notan al volver a abrir el juego. "
                        "Los mods nuevos se instalan en Actualizaciones, Componentes, o se hacen con el editor de mods.")),
        seccion(tr("Jugar en línea"), [
            si_no("reconectar", tr("En un servidor, esperar y volver a entrar solo si se corta o se reinicia"),
                  tr("Con sí, cuando el servidor en el que juegas se reinicia para actualizarse, o se corta la conexión, el juego no te devuelve al menú: se queda esperando, "
                  "con tu partida tal cual, prueba a entrar cada pocos segundos y, cuando el servidor vuelve, sigues donde estabas: mismo sitio, mismo vehículo, "
                  "misma salud, mismas armas y misma misión. Entra con tu identidad de siempre, sin pedirte nada. Escape deja de esperar. "
                  "Con no, como antes: vuelves al menú principal y entras tú a mano.")),
            numero("reconectar_minutos", tr("Minutos que se espera como mucho a que vuelva el servidor"), 1, 120, 1,
                   tr("De 1 a 120. Pasado ese tiempo sin que el servidor vuelva, el juego deja de intentarlo, lo dice y sale al menú principal. De serie, 10."), depende="reconectar"),
            lista_p("notas_jugadores", tr("En un servidor, notas de otros jugadores"),
                    {"todas": tr("oír todas"), "valoradas": tr("solo las valoradas como útiles"), "nunca": tr("no oírlas")},
                    tr("En un servidor que las tiene, los jugadores dejan notas habladas donde están, hechas con frases de una lista, como Cuidado: policía o Buen escondite. "
                       "Al pasar cerca de una suena un papel y se oye. Se dejan, se escuchan y se valoran como útiles o no en el menú En línea, La calle. "
                       "Con oír todas, que es lo de serie, se oyen al pasar; con solo las valoradas, solo las que otros jugadores han valorado como útiles; con no oírlas, "
                       "no suena ninguna al pasar, aunque las puedes repasar en el menú. Sin conexión no hay notas.")),
            si_no("ecos_caidas", tr("En un servidor, ecos de los que caen"),
                  tr("Con sí, que es lo de serie, al pasar por donde ha caído otro jugador hace poco suena un eco y se oye qué le pasó: si le tumbó otro jugador, la policía, el agua "
                  "o un accidente. Duran unos minutos. Con no, no suenan al pasar, aunque se pueden repasar en el menú En línea, La calle. Depende de que el servidor tenga los ecos.")),
            lista_p("radio_pirata", tr("En un servidor, la radio pirata"),
                    {"completa": tr("completa"), "corta": tr("corta"), "nunca": tr("callada")},
                    tr("La radio pirata del servidor lee cada lunes del juego el boletín económico, con cómo cambian los precios del mercado negro, y anuncia los sucesos de temporada "
                       "que lanza quien lleva el servidor, y cómo acaban. Con completa, que es lo de serie, se oye entera, con su sintonía; con corta, solo lo que cambia, en una frase; "
                       "con callada, no se oye, aunque el boletín y el suceso en marcha se pueden repasar en el menú En línea, La calle. Los sucesos tienen efecto igual.")),
        ], tr("Qué hace el juego cuando el servidor en el que juegas se reinicia o se corta la conexión, y lo que se oye de la calle entre jugadores.")),
        Opcion(tr("Actualizaciones"), lambda: __import__("juego.menus_actualizar", fromlist=["x"]).opciones(app),
               ayuda=tr("Buscar una versión nueva del juego e instalarla, y elegir de dónde se actualiza: el servidor del juego, GitHub, los dos o una dirección tuya.")),
        Opcion(tr("Registro para informar de fallos"), lambda: __import__("juego.menus_registro", fromlist=["x"]).opciones(app),
               ayuda=tr("El juego anota lo que pasa en cada sesión para poder encontrar los fallos. Aquí ves dónde está, qué contiene y cómo enviarlo.")),
    ]
    if construir:
        return secciones

    def restablecer():
        def si():
            cfg.restablecer()
            cfg.guardar()
            app.aplicar_volumenes()
            try:
                app.recargar_sonidos()
            except Exception:
                pass
            app.cerrar(c)
            principal_.refrescar(False)
            app.son("guardado")
            app.decir(tr("Opciones restablecidas como vienen de serie. Se conservan tu idioma, tus servidores y tu nombre en la red. Algún cambio, como el motor de sonido, se nota al volver a abrir el juego."), True)
        c = Menu(app, tr("¿Restablecer todas las opciones como vienen de serie?"),
                 [Opcion(tr("No, dejarlas como están"), lambda: app.cerrar(c), ayuda=tr("No cambia nada.")),
                  Opcion(tr("Sí, restablecerlas"), si, ayuda=tr("Todas las opciones vuelven a como vienen de serie, también las teclas y los volúmenes de cada sonido. "
                                                             "Se conservan tu idioma, tus servidores guardados, tu nombre en la red y tus datos de la inteligencia artificial. Tus partidas no se tocan."))])
        app.abrir(c)
    principal_ = Menu(app, tr("Opciones"), secciones + [Opcion(tr("Restablecer todas las opciones de serie"), restablecer,
                                                              ayuda=tr("Deja todas las opciones como vienen con el juego, después de preguntarte. Se conservan tu idioma, tus servidores y tu nombre en la red.")),
                                                       Opcion(tr("Volver"), lambda: app.cerrar(principal_), ayuda=tr("Cierra las opciones. También sirve Escape."))],
                      al_cerrar=cfg.guardar, intro=tr("Las opciones están agrupadas por secciones. Pulsa Intro para entrar en una"))
    reg.preparar(secciones)
    principal_.registro = reg
    if abrir:
        app.abrir(principal_)
    return principal_


# ========================================================================== intro
def intro(p):
    app = p.app

    def empezar():
        bar = p.mundo.lugares["bar_gaviota"]
        p.decir(tr('Estás en la {describir}. {situar}. Camina con las flechas y pulsa Intro ante la puerta. Pulsa F1 para ver las teclas.').format(describir=(p.mundo.describir(p.j.x, p.j.y)), situar=(p.situar(bar.x, bar.y, bar.nombre))))
        p.gps_a_lugar(bar, callar=True)

    def tras_intro():
        def con():
            app.cerrar(m)
            app.abrir(Dialogo(app, ayuda.TUTORIAL, empezar))

        def sin():
            app.cerrar(m)
            empezar()
        m = Menu(app, tr("¿Quieres escuchar el tutorial?"), [Opcion(tr("Sí, explícame cómo se juega"), con, ayuda=tr("Un narrador te explica cómo se juega: el sonido, el movimiento y las teclas básicas. Se puede saltar con Escape.")),
                                                          Opcion(tr("No, ya sé jugar"), sin, ayuda=tr("Empiezas a jugar al momento, con el GPS marcando el bar donde empieza la historia. Las teclas están siempre en F1."))], escapable=False)
        app.abrir(m)
    app.abrir(Dialogo(app, [(q, p.txt(t)) for q, t in ayuda.INTRO], tras_intro))


# ========================================================================== pausa
def pausa(p):
    app = p.app

    def salir():
        def si():
            app.volver_al_menu()
        app.abrir(Menu(app, tr("¿Salir al menú principal? Se perderá lo que no hayas guardado"), [Opcion(tr("No, seguir jugando"), lambda: app.cerrar()), Opcion(tr("Sí, salir"), si, ayuda=tr("Vuelves al menú principal. Lo que no hayas guardado se pierde."))]))
    ops = [
        Opcion(tr("Reanudar"), lambda: app.cerrar()),
        Opcion(tr("Objetivo actual"), lambda: app.decir(p.objetivo_txt(), True), ayuda=tr("Dice qué tienes que hacer ahora en la misión o el trabajo en curso, o qué misión te espera si no tienes ninguna.")),
        Opcion(tr("Guardar partida"), lambda: menu_guardar(p), ayuda=tr("Elige una de las diez ranuras para guardar la partida tal como está. Durante una misión no se puede.")),
        Opcion(tr("Cargar partida"), lambda: menu_cargar(app), ayuda=tr("Elige una de tus partidas guardadas y sigues desde ahí. Lo que no hayas guardado de esta partida se pierde.")),
        Opcion(tr("Opciones"), lambda: opciones(app), ayuda=tr("Sonido, voz, movimiento, orientación, dificultad, teclas, mando y el resto de ajustes, por secciones. Los cambios se guardan al salir.")),
        Opcion(tr("Ayuda de teclas"), lambda: ayuda_teclas(app, "todo"), ayuda=tr("Todas las teclas del juego, a pie, al volante y en cualquier momento, y los botones del mando. Si has cambiado alguna tecla, dice la tuya.")),
        Opcion(tr("Aprender las teclas: cada tecla dice lo que hace, sin hacerlo"), lambda: __import__("juego.aprender_teclas", fromlist=["x"]).abrir(p, desde_pausa=True),
               ayuda=tr("Vuelves al juego en un modo en el que cada tecla que pulsas dice lo que hace ahí, a pie o al volante, sin hacerlo, con tus teclas cambiadas. "
                        "Escape, o Control F1 otra vez, sale. Jugando se entra también con Control F1.")),
        Opcion(tr("Aprender los sonidos"), lambda: sonidos(app), ayuda=tr("Escucha cada sonido del juego con su explicación: primero los más importantes y después todos, por grupos, con un buscador.")),
        Opcion(tr("Mi música: poner tus canciones en la radio"), lambda: mi_musica(app),
               ayuda=tr("Los cuatro pasos para oír tu propia música en la radio de los vehículos, y la opción que abre la carpeta donde se copian las canciones.")),
        Opcion(tr("Abrir el manual"), lambda: abrir_manual(app), ayuda=tr("Abre el manual completo del juego en tu navegador. El juego sigue abierto detrás.")),
        Opcion(tr("Salir al menú principal"), salir, ayuda=tr("Antes de salir te pregunta. Lo que no hayas guardado se pierde.")),
    ]
    app.abrir(Menu(app, tr("Pausa"), ops))


# ========================================================================== móvil
GRUPOS = [(tr("Todos los lugares"), None), (tr("Mis casas y negocios"), "propio"), (tr("Sin visitar"), "nuevo"),
          (tr("Tiendas y comida"), ("tienda", "comida", "pizzeria", "farmacia", "bar")), (tr("Armerías"), ("armeria",)),
          (tr("Talleres y desguace"), ("taller", "desguace")), (tr("Casas y negocios en venta"), "venta"),
          (tr("Servicios: hospital, comisaría y taxi"), ("hospital", "comisaria", "taxi", "periodico")),
          (tr("Ocio: casino y carreras"), ("casino", "carrera")), (tr("Tiempo libre: bolera, deporte, apuestas y caza"), ("bolera", "club_deportivo", "apuestas", "coto")),
          (tr("Monumentos y sitios de interés"), ("monumento",))]


GRUPOS += [(tr("Viajes: carreteras, autobuses y embarcaderos"), ("salida", "estacion", "embarcadero", "muelle", "nautica")),
           (tr("Bancos, gimnasios, cines y otros servicios"), ("banco", "gimnasio", "cine", "hotel", "ropa", "loteria", "empenos", "joyeria", "concesionario", "pescaderia", "taberna", "pesca")),
           (tr("Negocios del crimen: nave, almacén y taller"), ("exportacion", "contrabando", "taller_armas")),
           (tr("Obras: parcelas, urbanismo y materiales"), ("solar", "urbanismo", "inmobiliaria", "materiales", "obra_ajena", "edificio_ajeno"))]      # constructor.py, issue 91


def _salida_txt(app):
    from . import salidas
    elegida = app.cfg["salida_sonido"]
    if not elegida:
        ahora = salidas.por_defecto()
        return tr('Salida de sonido: la de Windows{v}').format(v=(tr(', ahora {nombre}').format(nombre=ahora) if ahora else ""))
    if not salidas.presente(elegida):
        return tr('Salida de sonido: {nombre}, desconectada: suena por la de Windows hasta que vuelva').format(nombre=elegida)
    return tr('Salida de sonido: {nombre}').format(nombre=elegida)


def _salida_extra_txt(app):
    extra = app.cfg["salida_extra"]
    t = tr('Segunda salida, para grabar o retransmitir: {nombre}').format(nombre=(extra or tr("ninguna")))
    if extra and getattr(app.mez, "envolvente", False):
        t += tr(". Solo funciona con el motor clásico")
    return t


def _cambiar_salida(app, clave, d):
    """Pasa a la salida siguiente o a la anterior y la pone al momento: la elegida, la de Windows o, la segunda, ninguna."""
    from . import salidas
    lista = [""] + [n for n in salidas.disponibles() if clave == "salida_sonido" or not salidas.coincide(n, app.cfg["salida_sonido"] or salidas.por_defecto())]
    actual = app.cfg[clave]
    i = next((k for k, n in enumerate(lista) if n and salidas.coincide(actual, n)), 0)
    app.cfg[clave] = lista[(i + d) % len(lista)]
    try:
        app.mez.poner_salida(app.cfg["salida_sonido"], extra=app.cfg["salida_extra"])
    except Exception:
        pass
    app.son("menu_ok")                                   # la muestra, ya por la salida nueva


def lista_lugares(p, al_elegir=None, titulo=None, mapa=None, otras=True):
    from . import encuentros, mando as mando_
    app = p.app
    mundo = mapa or p.mundo
    titulo = titulo or tr('Lugares de {nombre}').format(nombre=(mundo.nombre))

    def otras_localidades():
        ops = [Opcion(f"{m.nombre}. {p.desc_localidad(m)}", (lambda m=m: lista_lugares(p, al_elegir, None, m, False)),
                      ayuda=tr("Abre la lista de lugares de esa localidad. Al elegir uno, el GPS te lleva primero hasta la carretera, la estación o el embarcadero que va allí."))
               for m in p.mapas.values() if m.id != p.mundo.id and m.tipo != "recinto"]
        app.abrir(Menu(app, tr("Otras localidades"), ops, intro=tr("El GPS te guiará hasta la carretera, la estación o el embarcadero que lleva allí")))

    aqui = mundo is p.mundo                                      # en otra localidad la distancia no dice nada: siempre alfabético

    def por_cercania():
        return aqui and p.cfg["orden_lugares"] == "cercania"

    def orden_txt():
        return tr("De más cerca a más lejos") if por_cercania() else tr("En orden alfabético")

    def ordenados():
        if por_cercania():
            x, y = p.pos()
            return sorted(mundo.lugares.values(), key=lambda l: (math.hypot(l.x - x, l.y - y), l.nombre.lower()))
        return sorted(mundo.lugares.values(), key=lambda l: l.nombre.lower())

    class MenuLugares(Menu):
        """Un grupo de la lista: el Tabulador, o el botón Vista del mando, cambia el orden y lo deja apuntado en Opciones."""
        botones_mando = mando_.MENU_LUGARES                  # con mando, el gatillo derecho es la F2: el horario (1.8.4)
        textos_mando = True                                  # y lo que dice nombra los botones, no las teclas

        def tecla(self, ev):
            import pygame
            if ev.key == pygame.K_F2:                                # el horario del local, sin ir hasta allí (issue 44)
                l = getattr(self.opciones[self.i], "lugar", None) if self.opciones else None
                horario = encuentros.horario_consulta(p, l)
                if horario is None:
                    app.son("error")
                    _dice_menu_l(tr("Sin horario: con los horarios de los locales apagados, todo abre siempre.") if encuentros.modo(p) != "todo"
                                 else tr("Este sitio no tiene horario: abre siempre."))
                else:
                    _dice_menu_l(horario)
                return
            if ev.key != pygame.K_TAB:
                return super().tecla(ev)
            if not aqui:
                app.son("error")
                _dice_menu_l(tr("Los lugares de otra localidad van siempre en orden alfabético: desde aquí, la distancia no dice nada."))
                return
            p.cfg["orden_lugares"] = "alfabetico" if p.cfg["orden_lugares"] == "cercania" else "cercania"
            app.son("menu_ajuste")
            self.i = 0
            self.refrescar(False)
            primero = self.opciones[0].texto if self.opciones else ""
            _dice_menu_l(f"{orden_txt()}. {primero}")

    def _dice_menu_l(texto):
        app.decir_menu(texto)

    def abrir_grupo(nombre, filtro):
        def ops():
            lista = []
            for l in ordenados():
                if filtro == "propio" and l.id not in p.j.propiedades and l.tipo != "casa_pareja":     # y la casa de tu pareja que conoces (mudanza.py)
                    continue
                if filtro == "nuevo" and l.id in p.j.visitados:
                    continue
                if filtro == "venta" and (l.tipo not in ("casa", "negocio") or l.id in p.j.propiedades):    # lo tuyo ya no está en venta
                    continue
                if isinstance(filtro, tuple) and l.tipo not in filtro:
                    continue
                marca = "" if l.id in p.j.visitados else tr(", sin visitar")

                def ir(l=l):
                    while len(app.pila) > 1 and app.pila[-1] is not p:
                        app.pila.pop()
                    app.teclas.clear()
                    if al_elegir:
                        al_elegir(l)
                    else:
                        p.gps_a_lugar(l)
                texto = p.situar(l.x, l.y, l.nombre) if l.mapa == p.mundo.id else l.nombre
                horario = encuentros.horario_consulta(p, l)
                op = Opcion(texto + marca, ir, ayuda=(f"{l.desc} {horario}" if horario else l.desc))
                op.lugar = l
                lista.append(op)
            return lista or [Opcion(tr("No hay ningún lugar en esta lista"), ayuda=tr("En este grupo no hay nada ahora mismo. Prueba con otro grupo o con Todos los lugares."))]
        mg = MenuLugares(app, nombre, ops, intro=orden_txt() + tr(". Pulsa una letra para saltar, Intro para elegir, F1 para la descripción y Tabulador para cambiar el orden"))
        app.abrir(mg)
    grupos = [Opcion(n, (lambda n=n, f=f: abrir_grupo(n, f)),
                     ayuda=tr("Los lugares de este grupo, con dónde está cada uno, en orden alfabético o de más cerca a más lejos, según Opciones, Orientación y avisos. "
                              "Dentro, el Tabulador cambia el orden. Sobre un lugar, F1 dice cómo es.")) for n, f in GRUPOS]
    if al_elegir is None and mapa is None and (p.mision or p.trabajo):
        def al_objetivo():
            while len(app.pila) > 1 and app.pila[-1] is not p:
                app.pila.pop()
            app.teclas.clear()
            p.enfocar_objetivo()
        grupos.insert(0, Opcion(lambda: tr("Objetivo de la misión. ") + (p.objetivo_posicion_txt() or tr("Pulsa Intro para oír qué toca ahora.")), al_objetivo,
                                ayuda=tr("El sitio, el vehículo o la persona que pide ahora la misión o el trabajo, con su nombre tal como sale en el mapa. Intro lo marca en el GPS, dejando cualquier desvío. "
                                      "Sin abrir esta lista se hace con Mayúsculas O.")))
    if otras and len(p.mapas) > 1:
        grupos.append(Opcion(tr("Otras localidades"), otras_localidades,
                              ayuda=tr("Las demás localidades del juego, cada una con sus lugares. El GPS te guía hasta la salida que lleva a la que elijas.")))
    mp = Menu(app, titulo, grupos)
    mp.textos_mando = True                                   # con mando, lo que dice nombra los botones (1.8.4)
    app.abrir(mp)


GRUPOS_MOVIL = ("ahora", "moverse", "tu", "gente", "calle", "ciudad", "final")


def _prefijos_movil():
    """Por temas, cómo empieza cada opción del móvil, en el orden en que van (1.8.4, issue 85). Son los textos enteros con
    que se escriben las opciones, y de cada uno vale lo que va antes del primer hueco: así se reconocen igual en cualquier
    idioma, aunque cambie lo que dicen detrás (Agenda: 1 cosa hoy)."""
    temas = {
        "ahora": (tr("Objetivo actual"), tr("Volver al objetivo: marcarlo en el GPS y en el radar"), tr("Llamar al 112, emergencias"), tr("Misiones disponibles"),
                  tr("Diario: lo que ha pasado y repetir misiones"), tr("Agenda: {r}"), tr("Abandonar la misión en curso")),
        "moverse": (tr("Lugares y GPS"), tr("Explorar el mapa con el cursor"), tr("Marcadores personales"), tr("Exploración: "), tr("Dónde está mi vehículo"),
                    tr("Mis vehículos"), tr("Servicios: vehículo, chófer, guardaespaldas, ambulancia y taxi"), tr("Pedir comida a domicilio")),
        "tu": (tr("Inventario"), tr("Propiedades"), tr("Tu perro. "), tr("Habilidades y logros"), tr("Sustancias y mercancía")),
        "gente": (tr("Vida social: relaciones"), tr("Vida sentimental: conocer a alguien, citas, compromiso y boda"), tr("Brava Cita, la aplicación de citas"),
                  tr("Tus conocidos: {len}"), tr("El Muelle, la red social: {n} seguidores")),
        "calle": (tr("Tu carrera: vida honrada y vida delictiva"), tr("Encargos y oficios"), tr("Vida, reputación y consecuencias"), tr("Territorios: guerras de barrio")),
        "ciudad": (tr("Política municipal: "), tr("Barrios"), tr("El agua: {kilos} sacados. Bolsa de basura: {n} de {max}"), tr("Lotería. "),
                   tr("Acrobacias, medallas y buceo")),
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
                    return (GRUPOS_MOVIL.index(g), n, k)
        g = getattr(o, "grupo_movil", None) or "ciudad"
        return (GRUPOS_MOVIL.index(g), 99, k)
    return [o for _, o in sorted(enumerate(lista), key=clave)]


def movil(p, aparato="movil", enchufe=None):
    """El móvil (M) o el portátil (Mayúsculas M, aparato="portatil"): las mismas aplicaciones, cada una en el aparato que
    elige el jugador (portatil.py, 1.8.4). Lo que se añada aquí o en el opciones_movil de un módulo entra solo en los dos."""
    app = p.app
    j = p.j
    from . import portatil as _pt

    def volver_al_objetivo():
        while app.pila and app.pila[-1] is not p:
            app.cerrar(app.pila[-1])
        p.enfocar_objetivo()

    def misiones():
        def ops():
            lista = []
            en_curso = p.mision["def"] if p.mision else None
            if en_curso is not None:                             # la que estás haciendo: Intro guía a lo que toca ahora, no a donde empezó
                lista.append(Opcion(lambda: tr('En curso: {titulo}. {v}').format(titulo=(en_curso['titulo']), v=(p.objetivo_posicion_txt() or tr('Pulsa Intro para oír qué toca ahora.'))), volver_al_objetivo,
                                    ayuda=tr("Es la misión que estás haciendo. Intro vuelve a su objetivo de ahora: lo marca en el GPS, dejando cualquier desvío, y si está cerca lo deja elegido en el radar. "
                                          "Fuera del móvil se hace con Mayúsculas O.")))
            from . import epocas as _ep
            disponibles, otras = _ep.filtrar_misiones(p, p.misiones_disponibles())      # solo las de tu época, con la opción (1.8.4)
            for m in disponibles:
                if en_curso is not None and m.get("id") == en_curso.get("id"):
                    continue
                l = p.lugares[m["lugar"]]

                def ir(l=l, m=m):
                    app.cerrar(mm)
                    app.cerrar(menu)
                    p.mision_marcada = m["id"]               # si en ese sitio empiezan varias, Intro empieza esta
                    p.gps_a_lugar(l)
                donde = p.situar(l.x, l.y, l.nombre) if l.mapa == p.mundo.id else p.nombre_lugar(l)
                if m.get("explicacion"):                         # no es una misión: se lee aquí mismo
                    lista.append(Opcion(tr('Explicación: {titulo}. {txt}').format(titulo=(m['titulo']), txt=(p.txt(m['resumen']))), (lambda m=m: p.explicacion(m)),
                                        ayuda=tr("Pulsa Intro para leerla ahora. No es una misión: no hay que ir a ningún sitio ni hacer nada. Al llegar al final cuenta como hecha.")))
                    continue
                if m.get("tutorial") and m["id"] != "tut01":
                    def empezar(m=m):
                        if p.mision:
                            app.son("error")
                            app.decir(tr("Termina o abandona antes la misión que tienes en curso."), True)
                            return
                        while app.pila and app.pila[-1] is not p:
                            app.cerrar(app.pila[-1])
                        p.iniciar_mision(m)
                    lista.append(Opcion(tr('Tutorial: {titulo}. {txt} {mision_vehiculo_txt}').format(titulo=(m['titulo']), txt=(p.txt(m['resumen'])), mision_vehiculo_txt=(p.mision_vehiculo_txt(m))).rstrip(), empezar, ayuda=tr("Pulsa Intro para empezarlo ahora, estés donde estés. Si estás lejos de donde se hace, el tutorial te lleva allí él mismo.")))
                    continue
                lista.append(Opcion(f"{m['titulo']}. {p.txt(m['resumen'])} {p.mision_vehiculo_txt(m)} {donde}".replace("  ", " "), ir, ayuda=tr("Pulsa Intro para marcar el lugar en el GPS.")))
            if not lista:
                lista.append(Opcion(tr("No hay misiones disponibles ahora mismo"), ayuda=tr("Ahora mismo no te espera ninguna misión. Vuelve a mirar más adelante.")))
            if otras:
                lista.append(Opcion(_ep.otras_epocas_txt(p, otras), ayuda=tr("Las misiones de otra época se ven cuando estás en ella. Se cambia en Opciones, Las épocas.")))
            return lista
        mm = Menu(app, tr("Misiones disponibles"), ops, intro=tr("Intro marca en el GPS el lugar donde empieza") + (tr(". La primera es la que tienes en curso: Intro vuelve a su objetivo de ahora") if p.mision else ""))
        app.abrir(mm)

    def abandonar():
        app.cerrar(menu)
        p.abandonar_mision()

    def taxi():
        if j.estrellas:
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
                                  ayuda=tr("Lo que te da este negocio cada medianoche, según cómo lo cobres. Para gestionarlo, ve al negocio.")))
            else:
                g = j.garajes.get(pid, [])
                ops.append(Opcion(tr('{nombre_lugar}: casa, {len} de {get} vehículos en el garaje').format(nombre_lugar=(p.nombre_lugar(l)), len=(len(g)), get=(l.get('garaje', 0))),
                                  ayuda=tr("Una casa tuya y cuántos vehículos tienes en su garaje. Allí puedes guardar la partida, descansar y meter o sacar vehículos.")))
        ops += __import__("juego.antiguo_dueno", fromlist=["x"]).opciones_movil(p, tr("Un local que has tomado sin comprarlo. Para llevarlo, ve a él."))      # los locales que has tomado (issue 55) y su antiguo dueño (1.8.3)
        for b in j.barcos:
            e = p.lug(b.get("en"))
            ops.append(Opcion(tr('Barco {get}, amarrado en {v}').format(get=(b.get('nombre', b['modelo'])), v=(p.nombre_lugar(e) if e else tr('puerto'))), ayuda=tr("Uno de tus barcos y el sitio donde está amarrado.")))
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
        from . import inventario as inv
        inv.abrir(p)

    def diario():
        """Lo que ha pasado en la historia, de lo último a lo primero. Desde aquí se repite cualquier misión ya hecha."""
        por_id = {m["id"]: m for m in p.datos["misiones"]}

        def repetir(m):
            def f():
                if p.mision:
                    app.son("error")
                    app.decir(tr("Termina o abandona antes la misión que tienes en curso."), True)
                    return
                l = p.lugares.get(m["lugar"])
                if l is None:
                    app.son("error")
                    app.decir(tr("Esa misión es de un mod que ahora no está cargado."), True)
                    return

                def si():
                    while app.pila and app.pila[-1] is not p:
                        app.cerrar(app.pila[-1])
                    p.llevarte_a(l.mapa, l.x, l.y)                 # tu vehículo va contigo y queda aparcado a tu lado
                    p.iniciar_mision(m, repeticion=True)
                app.abrir(Menu(app, tr('¿Repetir {titulo}? Te lleva al lugar donde empieza. No cuenta ni da recompensa').format(titulo=(m['titulo'])),
                               [Opcion(tr("Sí, repetirla"), si, ayuda=tr("Te lleva al sitio donde empieza la misión, con tu vehículo al lado, y empieza al momento. No da recompensa ni cambia la historia.")),
                                Opcion(tr("No"), lambda: app.cerrar())]))
            return f

        def ops_d():
            lista = [Opcion(p.resumen_historia, ayuda=tr("Por dónde vas en la historia. Debajo están tus decisiones y las misiones que has hecho."))]
            for clave, valor in p.decisiones.items():
                if isinstance(valor, dict) and valor.get("texto"):
                    renta = int(valor.get("renta", 0))
                    lista.append(Opcion(tr('Decisión: {texto}').format(texto=(valor['texto'])) + (tr('. Te deja {renta} euros cada medianoche').format(renta=(renta)) if renta > 0 else tr('. Te cuesta {v} euros cada medianoche').format(v=(-renta)) if renta < 0 else ""),
                                        ayuda=tr("Algo que decidiste en la historia y, si es el caso, lo que te sigue dando o costando cada medianoche.")))
            from . import epocas as _ep
            hechas = [por_id[i] for i in reversed(p.completadas) if i in por_id and not (por_id[i].get("adultos") and not app.cfg["adultos"])]
            hechas, otras = _ep.filtrar_misiones(p, hechas)          # solo las de tu época, con la opción (1.8.4)
            for m in hechas:
                nota = tr(", saltada") if m["id"] in p.saltadas else ""
                lista.append(Opcion(f"{m['titulo']}{nota}. {p.txt(m.get('resumen', ''))}", repetir(m), ayuda=tr("Intro para volver a jugar esta misión. Repetirla no da recompensa ni cambia la historia.")))
            if otras:
                lista.append(Opcion(_ep.otras_epocas_txt(p, otras), ayuda=tr("Las misiones de otra época se ven cuando estás en ella. Se cambia en Opciones, Las épocas.")))
            return lista
        app.abrir(Menu(app, tr('Diario. {len} misiones hechas').format(len=(len(p.completadas))), ops_d, intro=tr("Arriba, por dónde vas. Debajo, lo que has hecho, de lo último a lo primero. Intro repite una misión")))

    def ops():
        from . import justicia_entrega
        lista = [Opcion(tr("Objetivo actual"), lambda: app.decir(p.objetivo_txt(), True), ayuda=tr("Dice qué tienes que hacer ahora en la misión o el trabajo en curso, o qué misión te espera si no tienes ninguna.")),
                 Opcion(tr("Llamar al 112, emergencias"), lambda: (app.cerrar(menu), p.llamar_112()),
                        ayuda=tr("Si alguien te sigue o te está atacando, viene una patrulla o avisan a la más cercana. Si ya ha pasado, lo cuentas y toman nota. "
                              "Para que te curen, la ambulancia está en Servicios.")),
                 Opcion(tr("Policía: denuncias y entrega voluntaria"), lambda: justicia_entrega.menu(p, cerrar_origen=lambda: app.cerrar(menu)),
                        ayuda=tr("Consulta o presenta denuncias y, si te buscan, solicita confesar y rehabilitarte ante un agente disponible. Las sospechas no son condenas y entregarte no borra las multas, la custodia ni los antecedentes. Solo en partidas locales.")),
                 Opcion(tr("Misiones disponibles"), misiones, ayuda=tr("Las misiones que puedes hacer ahora, con dónde empieza cada una. Intro marca el sitio en el GPS.")),
                 Opcion(tr("Diario: lo que ha pasado y repetir misiones"), diario,
                        ayuda=tr("Un resumen de por dónde vas en la historia y la lista de las misiones que has hecho. Desde ahí puedes repetir cualquiera.")),
                 Opcion(lambda: tr("Agenda: {r}").format(r=p.agenda_resumen()), lambda: __import__("juego.agenda", fromlist=["x"]).menu_agenda(p),
                        ayuda=tr("Todo lo que tiene día y hora, por orden: tus recordatorios y lo que pone el juego, como quedadas, misas, partidos, funciones, juicios, libros que devolver o cobros. "
                              "Desde ahí añades recordatorios, y en Ideas para ahora tienes qué hacer cerca, si no sabes qué hacer."))]
        if p.mision or p.trabajo:
            lista.insert(1, Opcion(tr("Volver al objetivo: marcarlo en el GPS y en el radar"), volver_al_objetivo,
                                   ayuda=tr("Deja cualquier desvío y vuelve a marcar en el GPS lo que pide ahora la misión o el trabajo. Si está cerca, lo deja elegido en el radar. "
                                         "Fuera del móvil se hace con Mayúsculas O.")))
        if p.mision:
            lista.append(Opcion(tr("Abandonar la misión en curso"), abandonar, ayuda=tr("Dejas la misión a medias y sin recompensa. Más adelante la puedes volver a empezar.")))
        from . import menus_extra as mx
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
                               "esos no desaparecen aunque te alejes o cojas otro.")),
                  Opcion(tr("Servicios: vehículo, chófer, guardaespaldas, ambulancia y taxi"), lambda: mx.servicios(p),
                         ayuda=tr("Lo que puedes pedir por teléfono: que te traigan un vehículo de un garaje, un chófer, guardaespaldas, una ambulancia, un taxi o la asistencia en carretera.")),
                  ] + ([Opcion(lambda: tr("Pedir comida a domicilio") + (": " + p.pedido_txt() if j.pedido else ""),
                               lambda: __import__("juego.domicilio", fromlist=["x"]).menu_domicilio(p),
                               ayuda=tr("Solo desde una casa tuya, o en su puerta. Eliges de la carta, pagas el pedido y el envío, y al rato llaman al timbre. "
                                     "Lo que pidas quita el hambre y la sed de la vida realista y da algo de salud. Si no estás en casa cuando llegue, el repartidor espera un rato y se va."))]
                       if (p.casa_aqui() is not None or j.pedido) else []) + ([Opcion(lambda: tr("Tu perro. ") + p.perro_txt(), lambda: mx.menu_perro(p), ayuda=tr("Acariciarlo, darle de comer, mandarlo a casa o llamarlo. A pie también se abre con Mayúsculas Y."))] if j.perro else []) + [
                  Opcion(lambda: tr("Jugar con amigos") + (tr(': conectado, {v} jugadores').format(v=(len(p.remotos) + 1)) if p.online_activo() else ""),
                         lambda: __import__("juego.menus_online", fromlist=["x"]).amigos(p),
                         ayuda=tr("Abre tu partida para que entren tus amigos, o únete a la de uno. Tu propio juego hace de servidor: no hace falta nada más.")),
                  Opcion(lambda: tr('Tus conocidos: {len}').format(len=(len(j.conocidos))), lambda: __import__("juego.menus_charla", fromlist=["x"]).conocidos(p),
                         ayuda=tr("La gente de la calle que te ha dado su número. Hablas con cualquiera con la tecla J.")),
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
                  Opcion(tr("Propiedades"), propiedades, ayuda=tr("Tus casas, tus negocios con lo que dan al día, tus barcos y lo que tienes en el banco.")),
                  Opcion(tr("Barrios"), barrios, ayuda=tr("Todos los barrios y localidades del juego, con cómo es cada uno y cuáles te faltan por visitar.")),
                  Opcion(tr("Acrobacias, medallas y buceo"), lambda: menu_acrobacias(p),
                         ayuda=tr("Los saltos con rampa que llevas hechos y los que te faltan, con una pista de dónde están; tus medallas de las escuelas, tus marcas con el paracaídas, "
                               "las carreras aéreas y lo que has sacado de los pecios.")),
                  ] + ([Opcion(lambda: p.limpieza_txt(), lambda: menu_agua(p),
                               ayuda=tr("Cómo está el agua de cada zona, lo que has sacado de cada una y lo que llevas en la bolsa de basura."))] if p.cfg["limpieza_agua"] else []) + \
                  _grupo_movil(__import__("juego.ciudad_viva", fromlist=["x"]).opciones_movil(p, Opcion), "ciudad") +                   _grupo_movil(__import__("juego.tactica", fromlist=["x"]).opciones_movil(p, Opcion), "calle") + _grupo_movil(__import__("juego.menus_crimen", fromlist=["x"]).opciones_movil(p, Opcion), "calle") + _grupo_movil(__import__("juego.mecanico_mas", fromlist=["x"]).opciones_movil(p, Opcion), "calle") +_grupo_movil(__import__("juego.menus_mundo_cuenta", fromlist=["x"]).opciones_movil(p, Opcion), "ciudad") + _grupo_movil(__import__("juego.menus_poder", fromlist=["x"]).opciones_movil(p, Opcion), "gente") +                   _grupo_movil(__import__("juego.menus_vida_prot", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.menus_mente_vida", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.social_foro", fromlist=["x"]).opciones_movil(p, Opcion), "gente") + _grupo_movil(__import__("juego.menus_constructor", fromlist=["x"]).opciones_movil(p, Opcion), "tu") + _grupo_movil(__import__("juego.menus_trucos", fromlist=["x"]).opciones_movil(p, Opcion), "final") + [
                  Opcion(tr("Estadísticas"), estadisticas, ayuda=tr("Las cifras de tu partida: misiones, dinero, tiempo jugado, lugares visitados, distancias y más."))]
        lista += __import__("juego.retransmisiones", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.seguimiento_remoto", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.desapariciones_noticias", fromlist=["x"]).opciones_movil(p)
        lista += __import__("juego.combate_interiores", fromlist=["x"]).opciones_movil(p)
        return ordenar_movil(lista)
    def ops_y_llamada():
        lista = _pt.filtrar(p, ops, aparato, lambda: menu)        # cada aplicación en su aparato, y «Aplicaciones de tus aparatos» (portatil.py, 1.8.4)
        if aparato != "movil":                                    # las llamadas y lo que llega por teléfono, solo en el móvil
            return lista
        from . import encuentros                                  # te han llamado para invitarte a salir (1.7.7)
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
        return lista
    if aparato == "movil":
        titulo = lambda: tr('Móvil. {hora_txt}. {dinero} euros').format(hora_txt=(p.hora_txt()), dinero=(j.dinero))
    else:
        titulo = lambda: tr('Portátil. {hora_txt}. {dinero} euros').format(hora_txt=(p.hora_txt()), dinero=(j.dinero))
    menu = _pt.crear_menu(p, aparato, titulo, ops_y_llamada, enchufe)
    app.abrir(menu)
    return menu


def menu_viaje(p):
    app = p.app

    def viajar(l):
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


def menu_armas(p, al_elegir=None):
    app = p.app
    j = p.j

    def elegir(ident):
        def f():
            app.cerrar(m)
            if al_elegir is not None:
                al_elegir()
            p.elegir_arma(ident)
        return f
    ops = []
    for ident in p.orden_armas:
        if ident in j.armas:
            a = p.armas_d[ident]
            t = a["nombre"]
            if a.get("vigilancia"):
                from .combate import municion_txt
                t += ", " + municion_txt(a, j.armas[ident])
            elif a["tipo"] in ("fuego", "explosivo"):
                t += tr(', {v} disparos').format(v=(j.armas[ident]['cargador'] + j.armas[ident]['reserva']))
            elif a["tipo"] == "defensa":
                from .combate import municion_txt
                t += ", " + municion_txt(a, j.armas[ident])
            ops.append(Opcion(t + ", " + ficha_corta(a) + (tr(", en la mano") if ident == j.arma else ""), elegir(ident), ayuda=ayuda_arma(a)))
    m = Menu(app, tr("Tus armas"), ops, intro=tr("Intro para empuñar. F1 describe el arma: daño, alcance, cadencia y precisión"))
    m.i = next((k for k, i in enumerate([i for i in p.orden_armas if i in j.armas]) if i == j.arma), 0)
    app.abrir(m)


# ========================================================================= lugares
def _ampliar_edificio(p, l, menu):
    if not isinstance(menu, Menu):
        return
    from . import rehabilitacion, combate_interiores
    rehabilitacion.opciones_lugar(p, l, menu)
    combate_interiores.con_menu(p, l, menu)
    from . import ciclo_vida, familia_cuidados
    ciclo_vida.opciones_lugar(p, l, menu)
    if not getattr(menu, "_familia_cuidados_anadido", False):
        menu._familia_cuidados_anadido = True
        from .menus import ampliar_menu
        ampliar_menu(menu, "familia_cuidados", lambda: familia_cuidados.opciones_lugar(p, l))


def lugar(p, l, *, ampliar_sin_menu=False):
    app = p.app
    j = p.j
    from . import movilidad_personal
    if movilidad_personal.activo(p) and l.tipo != "salida":
        if l.tipo in ("helipuerto", "aeropuerto") and not ampliar_sin_menu:
            # Airborne visitors can choose their own air route, but cannot
            # enter a ground hangar, passenger aircraft or lesson from above.
            app.abrir(Menu(app, l.nombre, movilidad_personal.opciones_vuelo(p, l),
                           intro=tr("Personal flight routes. Land with F to use ground services.")))
        else:
            movilidad_personal.requiere_aterrizar(p)
        return
    if not p.lugar_abierto(l):
        app.son("error")
        app.decir(tr('{nombre}. Está cerrado: aquí todavía no te conocen.').format(nombre=(l.nombre)), True)
        return
    if p.entrada_vetada(l):                                      # lo atracaste hace poco: no te abren, o llaman a la policía
        return
    portero = p.portero_no_deja(l)                               # oliendo mal, en el club o el casino no entras (necesidades.py)
    if portero:
        app.son("error")
        app.decir(f"{l.nombre}. {portero}", True)
        return
    from . import encuentros
    abierto, cerrado_txt = encuentros.local_abierto(p, l)        # con los horarios de los locales, cada uno abre a sus horas
    if not abierto:
        app.son("error")
        app.decir(cerrado_txt, True)
        return
    if p.hon_negativa(l):                                        # con el nivel exigente, donde te evitan hay comercios que no te atienden
        return
    en_coche = j.veh is not None
    from .combustible import tiene_surtidor
    if en_coche and tiene_surtidor(l) and p.gasta(j.veh):
        pass                                                     # en una gasolinera se reposta sin bajarse
    elif en_coche and not p.truco_en_vehiculo_al_sitio() and l.tipo not in ("taller", "desguace", "casa", "casa_pareja", "carrera", "salida", "muelle", "estacion", "embarcadero", "pesca", "monumento", "helipuerto", "tesoro", "aeropuerto", "tranvia", "tren",
                                     "exportacion", "escondite", "solar", "materiales", "obra_ajena"):      # al solar, al almacén y a la obra, con la furgoneta (constructor.py)
        app.decir(tr('{nombre}. Bájate del vehículo con F para entrar.').format(nombre=(l.nombre)), True)
        return
    if en_coche and abs(j.veh.vel) > 3 and not p.truco_en_vehiculo_al_sitio():
        app.decir(tr("Detén el vehículo primero."), True)
        return
    if ampliar_sin_menu:
        from . import combate_interiores
        motivo = combate_interiores.motivo_puerta(p, l)
        if motivo:
            app.son("error")
            app.decir(motivo, True)
            return
    from . import trucos_justicia
    if trucos_justicia.abrir(p, l):
        if app.pila:
            _ampliar_edificio(p, l, app.pila[-1])
        return
    p.entrar_bajo_techo(l)                                       # si te sigue el helicóptero de la policía, al entrar deja de verte
    from . import menus_lugares as ml
    f = {"casa": _casa, "casa_pareja": _casa, "armeria": _armeria, "tienda": _tienda, "farmacia": _farmacia, "comida": _comida,
         "pizzeria": _comida, "hospital": _hospital, "comisaria": _comisaria, "taller": _taller,
         "desguace": _desguace, "casino": _casino, "bar": _bar, "negocio": _negocio, "taxi": _taxi,
         "carrera": _carrera, "periodico": _periodico, "salida": ml.salida, "estacion": ml.estacion,
         "embarcadero": ml.embarcadero, "muelle": ml.muelle, "pesca": ml.punto_pesca, "nautica": ml.nautica,
         "concesionario": ml.concesionario, "banco": ml.banco, "loteria": ml.loteria, "empenos": ml.empenos,
         "pescaderia": ml.pescaderia, "gimnasio": ml.gimnasio, "ropa": ml.ropa, "cine": ml.cine,
         "hotel": ml.hotel, "taberna": ml.taberna, "tranvia": ml.tranvia, "tren": ml.tren, "aeropuerto": ml.aeropuerto}.get(l.tipo)
    if l.tipo in ("helipuerto", "protectora", "feria", "tesoro"):
        from . import menus_extra as mx
        f = {"helipuerto": mx.helipuerto, "protectora": mx.protectora, "feria": mx.feria, "tesoro": mx.tesoro}[l.tipo]
    if l.tipo in ("club", "proveedor"):
        from . import menus_adultos as ma
        f = {"club": ma.club, "proveedor": ma.proveedor}[l.tipo]
    if l.tipo in ("empleo", "academia", "ong"):
        from . import menus_vida as mv
        f = {"empleo": mv.empleo, "academia": mv.academia, "ong": mv.ong}[l.tipo]
    if l.tipo in ("exportacion", "contrabando", "taller_armas", "escondite"):          # los negocios del crimen (imperio.py)
        from . import menus_imperio as mi
        f = {"exportacion": mi.exportacion, "contrabando": mi.contrabando, "taller_armas": mi.taller_armas, "escondite": mi.escondite}[l.tipo]
    from . import iglesias
    if f is None and iglesias.es_suyo(p, l):                     # una iglesia o la congregación (iglesias.py, menus_iglesia.py)
        from . import menus_iglesia
        f = menus_iglesia.menu_lugar
    from . import ciudad_viva
    if f is None and ciudad_viva.es_suyo(p, l):                  # el estadio, la universidad o la biblioteca (ciudad_viva.py, 1.8.1)
        f = ciudad_viva.menu_lugar
    from . import trabajos_mundo
    if f is None and trabajos_mundo.es_suyo(p, l):               # la mina, la cooperativa del campo o la terminal del ferry (issue 68)
        from . import menus_trabajos_mundo
        f = menus_trabajos_mundo.menu_lugar
    from . import museos
    if f is None and museos.es_suyo(p, l):                       # un museo o el cementerio (museos.py, menus_museo.py)
        from . import menus_museo
        f = menus_museo.menu_lugar
    from . import constructor
    if f is None and constructor.es_suyo(p, l):                  # urbanismo, inmobiliaria, almacén de materiales, la obra de otros y tu solar (constructor.py, issue 91)
        from . import menus_constructor
        f = menus_constructor.menu_lugar
    from . import joyeria
    if f is None and joyeria.es_suyo(p, l):                      # una joyería: tasar, vender, comprar, encargar, tallar y el taller (joyeria.py, 1.8.4)
        from . import menus_joyeria
        f = menus_joyeria.menu_lugar
    if f is None and not en_coche and p.alc_es_despacho(l):      # el ayuntamiento: el registro, tu despacho, y lo que ya había (alcaldia.py, 1.8.4, issue 87)
        from . import menus_alcaldia
        f = menus_alcaldia.menu_lugar
    from . import justicia
    if f is None and justicia.es_juzgado(p, l):                   # los juzgados: tu juicio, o entregarte (justicia.py, menus_justicia.py)
        from . import menus_justicia
        f = menus_justicia.menu_juzgado
    from . import menus_mejoras
    if f is None and not en_coche and menus_mejoras.tiene_menu(p, l):     # los juzgados con un divorcio pendiente, sin el juicio y la cárcel (divorcio.py)
        f = menus_mejoras.menu_lugar
    from . import menus_familia
    if f is None and not en_coche and menus_familia.tiene_menu(p, l):     # los servicios sociales con una adopción a medias (familia.py)
        f = menus_familia.menu_lugar
    from . import menus_mente_vida
    if f is None and not en_coche and menus_mente_vida.tiene_menu(p, l):  # la notaría: el testamento (vida_sigue.py, 1.8.3)
        f = menus_mente_vida.menu_lugar
    from . import acrobacias
    if f is None and not en_coche and l.id in acrobacias.SALTOS_EDIFICIO:     # un sitio alto desde el que se salta en paracaídas (issue 58)
        f = acrobacias.menu_edificio
    if f is None and not en_coche and __import__("juego.nochevieja", fromlist=["x"]).es_suyo(p, l):     # la plaza en Nochevieja (nochevieja.py, 1.8.4, foro)
        f = __import__("juego.nochevieja", fromlist=["x"]).menu_lugar
    if f is None and p.vida_realista() and p.tiene_fuente(l):        # en un parque o una plaza hay una fuente (necesidades.py)
        m = _menu_lugar(p, l, [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer.")), Opcion(tr("Beber agua de la fuente"), lambda: app.decir(p.beber_en_fuente(), True),
                                                                ayuda=tr("Gratis. Quita la sed, con la vida realista."))])
        _ampliar_edificio(p, l, m)
        return
    if f is None:
        from . import ocio
        if not en_coche and ocio.menu_lugar(p, l):              # la bolera, el club deportivo, el hipódromo, el coto o el campo de golf (1.8.0)
            if app.pila:
                _ampliar_edificio(p, l, app.pila[-1])
            return
        from . import rehabilitacion, combate_interiores
        if ampliar_sin_menu and rehabilitacion.local(p) and (rehabilitacion.ficha(l) or combate_interiores.es_edificio(l)):
            m = _menu_lugar(p, l, [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))])
            _ampliar_edificio(p, l, m)
            return
        app.decir(f"{l.nombre}. {l.desc}", True)
        return
    if p.acompanante and l.tipo in ("casa", "casa_pareja"):  # llegar juntos a casa: antes de que te reciba nadie (issue 29)
        from . import sistemas
        sistemas.visita_con_acompanante(p, l)
    if not en_coche and l.tipo not in ("salida", "muelle", "embarcadero", "estacion", "pesca", "tesoro", "helipuerto", "carrera", "taxi", "tranvia", "tren", "aeropuerto", "escondite"):
        p.entrar_interior(l)
    f(p, l)
    if app.pila and app.pila[-1] is p:
        p.salir_interior(silencio=True)
        from . import rehabilitacion, combate_interiores
        if (ampliar_sin_menu and combate_interiores.permitido(p, l)
                and (rehabilitacion.ficha(l) or combate_interiores.es_edificio(l))):
            # La actividad original puede limitarse a una descripción. Las
            # obras y la gestión del inmueble conservan su propio menú.
            m = _menu_lugar(p, l, [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))])
            _ampliar_edificio(p, l, m)
    elif not en_coche and app.pila and isinstance(app.pila[-1], Menu):
        from . import atracos, sistemas
        sistemas.con_recorrido(p, l, app.pila[-1], Opcion)
        atracos.con_atraco(p, l, app.pila[-1], Opcion)           # todo local con caja en los datos se puede atracar
        if p.vida_realista() and p.tiene_fuente(l):              # y si tiene fuente, se bebe (necesidades.py)
            app.pila[-1].opciones.insert(max(0, len(app.pila[-1].opciones) - 1),
                                         Opcion(tr("Beber agua de la fuente"), lambda: app.decir(p.beber_en_fuente(), True), ayuda=tr("Gratis. Quita la sed, con la vida realista.")))
        from . import menus_capo
        menus_capo.opciones_lugar(p, l, app.pila[-1])            # cajero, fichas del casino y gestor (capo.py)
        from . import menus_imperio
        menus_imperio.opciones_lugar(p, l, app.pila[-1])         # sabotear los camiones o el local de una empresa de la bolsa (imperio.py)
        if f is not acrobacias.menu_edificio:
            acrobacias.con_salto(p, l, app.pila[-1], Opcion)     # desde lo alto de un hotel, por ejemplo, se salta en paracaídas
        from . import locales
        locales.opciones_lugar(p, l, app.pila[-1])               # trabajar de dependiente, y tomar un local o llevarlo (issue 55)
        from . import tactica
        tactica.opciones_lugar(p, l, app.pila[-1])               # el encargo de suministro: entregar, comprar, asaltar o producir (tactica.py)
        from . import menus_vida_prot
        menus_vida_prot.opciones_lugar(p, l, app.pila[-1])       # la peluquería, la barbería, los tatuajes y el láser (issue 60)
        menus_mejoras.opciones_lugar(p, l, app.pila[-1])         # ceder un negocio tuyo (issue 74) y el divorcio en los juzgados (1.8.2)
        menus_familia.opciones_lugar(p, l, app.pila[-1])         # el embarazo, el parto y el médico en el hospital; la adopción (familia.py)
        menus_mente_vida.opciones_lugar(p, l, app.pila[-1])      # la terapia, la lavandería y la lavadora de casa (mente.py, vida_sigue.py, 1.8.3)
        __import__("juego.menus_constructor", fromlist=["x"]).opciones_lugar(p, l, app.pila[-1])     # lo que construiste: obras, averías, seguro y cuarto secreto (issue 91)
        __import__("juego.nochevieja", fromlist=["x"]).opciones_lugar(p, l, app.pila[-1])     # en Nochevieja, vivirla en la plaza con los tuyos (1.8.4, foro)
    # el menú del local: lo de abajo se le añade solo si sigue arriba (una cita interactiva abre el suyo encima)
    menu_local = app.pila[-1] if not en_coche and app.pila and isinstance(app.pila[-1], Menu) and app.pila[-1] is not p else None
    if p.acompanante:
        from . import sistemas
        sistemas.visita_con_acompanante(p, l)
        if p.acompanante and menu_local is not None and app.pila[-1] is menu_local:
            sistemas.con_acompanante_en_local(p, l, menu_local, Opcion)       # invitarle a algo o regalarle un décimo
    if l.tipo in ("bar", "taberna") and menu_local is not None and app.pila[-1] is menu_local:
        from . import sistemas
        sistemas.con_cartas(p, menu_local, Menu, Opcion)
    if menu_local is not None and app.pila[-1] is menu_local:
        from . import ocio
        ocio.con_ocio(p, l, menu_local)                          # billar, dardos, pulsos, póquer, licencias y la venta de la caza (1.8.0)
        from . import ocio_mesa
        ocio_mesa.con_mesa(p, l, menu_local)                     # brisca, tute, mus, parchís, ajedrez, el karaoke y el tablón de los torneos (1.8.3)
        _ampliar_edificio(p, l, menu_local)
    elif en_coche and app.pila and isinstance(app.pila[-1], Menu):
        _ampliar_edificio(p, l, app.pila[-1])


def menu_acrobacias(p):
    """El móvil: saltos con rampa, medallas de las escuelas, paracaidismo, carreras aéreas y pecios (issue 58)."""
    from . import acrobacias, escuelas, pecios
    app, j = p.app, p.j

    def saltos():
        ops = [Opcion(r["nombre"] + (tr(": hecho") if r["id"] in j.saltos else tr(". Pista: {pista}").format(pista=r["pista"]) if r["pista"] else tr(": sin hacer")),
                      ayuda=tr("Un salto con rampa. Los que te faltan dicen dónde buscarlos.")) for r in acrobacias.RAMPAS]
        app.abrir(Menu(app, p.saltos_txt(), ops or [Opcion(tr("No hay saltos"), ayuda=tr("En estos datos no hay rampas."))]))

    def retos():
        ops = [Opcion(tr("{nombre}: {m}").format(nombre=r["nombre"], m=escuelas.medalla_txt((j.retos.get(r["id"]) or {}).get("m"))),
                      ayuda=tr("Un reto de la escuela de vuelo o de la de navegación. Se hacen en los aeropuertos y helipuertos, y en los embarcaderos.")) for r in escuelas.RETOS]
        app.abrir(Menu(app, p.medallas_txt(), ops or [Opcion(tr("No hay retos"), ayuda=tr("En estos datos no hay retos."))]))

    def dianas():
        ops = [Opcion(tr("{nombre}: tu mejor marca, {n} puntos").format(nombre=d["nombre"], n=int(j.paracaidismo.get(d["id"], 0))),
                      ayuda=tr("Una diana para tomar tierra con el paracaídas.")) for d in acrobacias.DIANAS]
        app.abrir(Menu(app, tr("Paracaídas: llevas {n}").format(n=j.paracaidas), ops or [Opcion(tr("No hay dianas"), ayuda=tr("En estos datos no hay dianas."))]))

    def hallazgos():
        ops = []
        for pe in pecios.PECIOS:
            n = sum(1 for c in pe["cosas"] if pe["id"] + ":" + c["id"] in j.pecios)
            ops.append(Opcion(tr("{nombre}: {n} de {t}").format(nombre=pe["nombre"], n=n, t=len(pe["cosas"])),
                              ayuda=", ".join(c["nombre"] for c in pe["cosas"] if pe["id"] + ":" + c["id"] in j.pecios) or tr("Aún no has sacado nada de este pecio.")))
        app.abrir(Menu(app, p.pecios_txt(), ops or [Opcion(tr("No hay pecios"), ayuda=tr("En estos datos no hay pecios."))]))
    aire = [c for c in p.datos["carreras"] if c.get("tipo") == "aire"]
    app.abrir(Menu(app, tr("Acrobacias, medallas y buceo"), [
        Opcion(lambda: p.saltos_txt(), saltos, ayuda=tr("La lista de los saltos con rampa: los hechos y, de los que faltan, una pista.")),
        Opcion(lambda: p.medallas_txt(), retos, ayuda=tr("Tu mejor medalla en cada reto de las escuelas.")),
        Opcion(lambda: tr("Paracaídas: llevas {n}. Saltos hechos: {s}").format(n=j.paracaidas, s=j.stats.get("saltos_paracaidas", 0)), dianas, ayuda=tr("Tus mejores marcas en cada diana.")),
        Opcion(lambda: tr("Carreras aéreas ganadas: {n} de {t}").format(n=sum(1 for c in aire if c["id"] in j.stats["carreras"]), t=len(aire)), ayuda=tr("Se corren desde los aeropuertos y los helipuertos.")),
        Opcion(lambda: p.pecios_txt() + (tr(". Tienes el equipo de buceo con propulsor") if j.equipo_buceo else tr(". El equipo de buceo con propulsor se compra en las tiendas náuticas")), hallazgos,
               ayuda=tr("Lo que has sacado de cada pecio del fondo del mar."))]))


def menu_agua(p):
    """El móvil: cómo está el agua de cada zona, lo que has sacado de ella y la bolsa de basura (issue 67)."""
    from . import limpieza as L
    app = p.app
    d = p.limpieza_estado()
    zonas = list(L.ZONAS) + [p.limpieza_zona_id(i) for i in d["zonas"] if ":" in i]
    ops = [Opcion(tr("Bolsa de basura: ") + (", ".join(x.get("n", "") for x in d["bolsa"]) if d["bolsa"] else tr("vacía")),
                  ayuda=tr("Lo que has sacado con la caña y no es un pez. Se deja en un contenedor del puerto o de la lonja: la cooperativa paga un poco o, si no cobras, sube tu prestigio."))]
    for z in [z for z in zonas if z]:
        kg = L._num(d["kilos"].get(z["id"]), 0.0)
        ops.append(Opcion(tr("{zona}: {estado}. Has sacado {kilos}").format(zona=z["nombre"][:1].upper() + z["nombre"][1:], estado=L.estado_txt(p.limpieza_valor(z)), kilos=L.kilos_txt(kg)),
                          ayuda=tr("Cuanto más limpia está, menos basura sacas pescando y más peces buenos pican. Si nadie limpia, empeora un poco cada día.")))
    app.abrir(Menu(app, p.limpieza_txt(), ops))


def _menu_lugar(p, l, ops, intro=None):
    ops = __import__("juego.golpes_oficios", fromlist=["x"]).con_lugar(p, l, ops)      # uniformes, retos a navaja, sitios, materiales, asignaturas (1.8.3)
    m = Menu(p.app, lambda: tr('{nombre}. Tienes {dinero} euros').format(nombre=(l.nombre), dinero=(p.j.dinero)), ops, intro=intro)
    p.app.abrir(m)
    return m


def _comprar_comida(p, c, factor=1.0):
    """Comer o beber en el local. Lo de una carta (vida.json, cartas) dice en los datos cuánta hambre y cuánta sed quita;
    lo de la lista general de comidas, solo la salud, y el hambre la quita el comer."""
    de_carta = "hambre" in c or "sed" in c
    bebida = c.get("tipo") == "bebida"

    def f():
        precio = int(c["precio"] * factor)
        j = p.j
        if de_carta:
            apetece = p.vida_realista() and ((j.hambre >= 15 and c.get("hambre", 0) > 0) or (j.sed >= 15 and c.get("sed", 0) > 0))
        else:
            apetece = p.vida_realista() and j.hambre >= 15           # con vida realista se come por hambre, aunque la salud esté entera
        from . import cafeina
        apetece = apetece or (cafeina.unidades(c) > 0 and cafeina.activo(p))     # un café se toma sin sed (cafeina.py, 1.8.4)
        if j.salud >= j.salud_max and not apetece:
            if not p.vida_realista():
                p.app.decir(tr("No tienes hambre: tu salud está al máximo."), True)
            elif bebida:
                p.app.decir(tr("Ahora no tienes sed. La tecla V te dice cómo vas de hambre, de sed y de sueño."), True)
            else:
                p.app.decir(tr("Ahora no tienes hambre. La tecla V te dice cómo vas de hambre y de sueño."), True)
            return
        if p.pagar(precio):
            j.salud = min(j.salud_max, j.salud + c.get("salud", 0))
            if de_carta:
                p.mez.sonar("beber" if bebida else "comer", cat="interfaz")      # sin el hambre de serie de p.son: la dicen los datos
                p.tomar(c.get("hambre", 0), c.get("sed", 0))
            else:
                p.son("comer", cat="interfaz")
            cafe = cafeina.tomar(p, c)                           # el café, el té o la bebida energética (cafeina.py, 1.8.4)
            p.app.decir(tr('{nombre}. Salud {int}.{hambre}').format(nombre=(c['nombre']), int=(int(j.salud)), hambre=(p.necesidades_txt())) + cafe, True)
    return f


def carta_de(p, l):
    """Los platos y bebidas de la carta de un local (su campo «carta», de la sección cartas de vida.json), o None si no
    tiene: entonces sirve la lista general de comidas, como siempre."""
    cid = l.get("carta")
    if not cid:
        return None
    carta = next((c for c in p.datos.get("cartas", []) if isinstance(c, dict) and c.get("id") == cid), None)
    platos = [x for x in (carta or {}).get("platos", []) if isinstance(x, dict) and x.get("nombre") and x.get("precio") is not None]
    return platos or None


def _que_quita(p, c):
    """Lo que hace un plato de la carta, para su ayuda: cuánta hambre y sed quita y cuánta salud da."""
    partes = []
    if p.vida_realista():
        for clave, nombre in (("hambre", tr("hambre")), ("sed", tr("sed"))):
            v = int(c.get(clave, 0) or 0)
            if v:
                partes.append(tr("le quita {v} de 100 a tu {nombre}").format(v=v, nombre=nombre))
    if c.get("salud"):
        partes.append(tr("te da {v} de salud").format(v=int(c["salud"])))
    txt = (c.get("desc", "") + " ") if c.get("desc") else ""
    return txt + (tr("Se toma al momento: ") + ", ".join(partes) + "." if partes else tr("Se toma al momento.")) + __import__("juego.cafeina", fromlist=["x"]).ayuda_txt(p, c)


def opciones_carta(p, l, factor=1.0):
    """Las opciones del menú para pedir lo de la carta del local."""
    return [Opcion(lambda c=c: tr('{nombre}: {int} euros').format(nombre=(c['nombre']), int=(int(c['precio'] * factor))), _comprar_comida(p, c, factor),
                   ayuda=_que_quita(p, c)) for c in (carta_de(p, l) or [])]


def opcion_pedir_carta(p, l):
    """En un bar o una taberna con carta: pedir algo de comer o de beber, en un submenú."""
    if not carta_de(p, l):
        return []
    factor = p.mercado("comida", l.id)

    def abrir():
        mm = Menu(p.app, lambda: tr('La carta de {nombre}. Tienes {dinero} euros').format(nombre=(l.nombre), dinero=(p.j.dinero)),
                  opciones_carta(p, l, factor) + _agua(p) + [Opcion(tr("Volver"), lambda: p.app.cerrar(mm))])
        p.app.abrir(mm)
    return [Opcion(tr("Pedir de la carta: algo de comer o de beber"), abrir, ayuda=tr("Lo que sirven aquí, con su precio. Cada cosa dice cuánta hambre y cuánta sed quita con la vida realista, y cuánta salud da."))]


# Las protecciones que se venden en la armería además del chaleco están en los datos (vida.json, protecciones).
def _proteccion(p, nombre, precio, tope):
    if p.j.blindaje >= tope:
        p.app.decir(tr("Ya llevas una protección igual o mejor, en perfecto estado."), True)
    elif p.pagar(precio):
        p.j.blindaje = float(tope)
        p.son("dinero", cat="interfaz")
        p.app.decir(tr('{nombre} puest[o|a]. Blindaje {tope}.').format(nombre=(nombre), tope=(tope)).replace("[o|a]", "a" if nombre.endswith("a") else "o"), True)


def _comprar_walkman(p):
    o = next((x for x in p.datos["objetos"] if x["id"] == "walkman"), {"nombre": tr("Reproductor con auriculares"), "precio": 75, "desc": ""})

    def f():
        if p.j.objetos.get("walkman"):
            p.app.decir(tr("Ya tienes uno. Se enciende con Mayúsculas R, a pie."), True)
        elif p.pagar(o["precio"]):
            p.j.objetos["walkman"] = 1
            p.son("dinero", cat="interfaz")
            p.app.decir(tr('{nombre} comprado. A pie, Mayúsculas R lo enciende y cambia de emisora.').format(nombre=(o['nombre'])), True)
    return Opcion(lambda: tr('{nombre}: {precio} euros').format(nombre=(o['nombre']), precio=(o['precio'])) + (tr(". Ya lo tienes") if p.j.objetos.get("walkman") else ""), f, ayuda=o.get("desc", ""))


def _comprar_escaner(p):
    """El escáner de frecuencias de la policía (issue 56): con él, cuando te buscan, oyes la radio de la policía."""
    o = next((x for x in p.datos["objetos"] if x["id"] == "escaner"), {"nombre": tr("Escáner de frecuencias de la policía"), "precio": 450, "desc": ""})

    def f():
        if p.j.objetos.get("escaner"):
            p.app.decir(tr("Ya tienes uno. Cuando te busque la policía, oirás lo que dicen."), True)
        elif p.pagar(o["precio"]):
            p.j.objetos["escaner"] = 1
            p.son("dinero", cat="interfaz")
            p.app.decir(tr('{nombre} comprado. Cuando te busque la policía, oirás su radio: la emisora suena y el juego dice lo que hablan.').format(nombre=(o['nombre']))
                        + ("" if p.cfg["radio_policia"] else tr(" Ahora mismo la radio de la policía está quitada en Opciones, La calle.")), True)
    return Opcion(lambda: tr('{nombre}: {precio} euros').format(nombre=(o['nombre']), precio=(o['precio'])) + (tr(". Ya lo tienes") if p.j.objetos.get("escaner") else ""), f, ayuda=o.get("desc", ""))


def _comprar_objeto(p, ident):
    o = next(x for x in p.datos["objetos"] if x["id"] == ident)

    def f():
        if ident == "chaleco":
            if p.j.blindaje >= 100:
                p.app.decir(tr("Ya llevas una protección igual o mejor, en perfecto estado."), True)
            elif p.pagar(o["precio"]):
                p.j.blindaje = 100.0
                p.son("dinero", cat="interfaz")
                p.app.decir(tr("Chaleco puesto. Blindaje 100."), True)
        elif p.pagar(o["precio"]):
            p.j.objetos[ident] = p.j.objetos.get(ident, 0) + 1
            p.son("dinero", cat="interfaz")
            p.app.decir(tr('{nombre} comprado. Tienes {v}.').format(nombre=(o['nombre']), v=(p.j.objetos[ident])), True)
    return Opcion(lambda: tr('{nombre}: {precio} euros').format(nombre=(o['nombre']), precio=(o['precio'])), f, ayuda=o["desc"])


def _casa(p, l):
    app = p.app
    j = p.j
    from . import mudanza
    ajena = l.tipo == mudanza.TIPO                           # la casa de tu pareja (mudanza.py, issue 83): no es tuya
    if ajena and not mudanza.es_hogar(p, l):                 # no vives allí: la puerta, y lo de mudarte
        mudanza.menu_visita(p, l, _menu_lugar)
        return
    aviso = p.mud_al_entrar(l) if ajena else ""             # sus normas de la casa: lo que se ve al llegar
    if ajena and not mudanza.es_hogar(p, l):                 # y si era la última, te ha echado
        return
    if l.id not in j.propiedades and not ajena:
        precio = int(l.get("precio", 0))

        dueno = p.sv_dueno(l)
        if dueno:                                            # en un servidor: ya es de otro jugador
            oferta = p.sv_oferta(l)
            _menu_lugar(p, l, [Opcion(tr('Esta vivienda es de {dueno}, otro jugador. ').format(dueno=(dueno)) + (tr('La vende por {oferta} euros').format(oferta=(oferta)) if oferta else tr("No está en venta")),
                               ayuda=tr("En un servidor, cada vivienda es de un solo jugador. Si su dueño la vende, aquí sale el precio."))]
                        + ([Opcion(tr('Comprársela por {oferta} euros').format(oferta=(oferta)), lambda: p.red.enviar({"t": "prop_adquirir", "lugar": l.id}),
                                   ayuda=tr("Se lo pides al servidor: si tienes el dinero y sigue en venta, la vivienda pasa a ser tuya."))] if oferta else [])
                        + [Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio."))])
            return

        otro = p.vp_dueno_casa(l)                            # es de otro de tus protagonistas (vida_protagonista.py)
        if otro:
            _menu_lugar(p, l, [Opcion(tr("Esta casa es de {n}, otro de tus protagonistas. No está en venta.").format(n=otro),
                                      ayuda=tr("Para entrar en ella, cambia a su vida desde el móvil, en Protagonistas.")),
                               Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio."))])
            return

        def comprar():
            if p.pagar(precio):
                j.propiedades.append(l.id)
                p.sv_comprado(l)
                app.cerrar(m)
                app.son("mision_ok")
                app.decir(tr('¡{nombre} es tuya! Aquí puedes guardar la partida, descansar y dejar {get} vehículos.').format(nombre=(l.nombre), get=(l.get('garaje', 0))), True)
        m = _menu_lugar(p, l, [Opcion(tr('Comprar por {precio} euros').format(precio=(precio)), comprar, ayuda=l.desc)] + __import__("juego.menus_honrado", fromlist=["x"]).opcion_hipoteca(p, l, lambda: app.cerrar(m))
                        + [Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio."))], tr("Esta vivienda está en venta"))
        return
    if p.alquilada(l.id):                                    # vive un inquilino: solo se ve el contrato y se puede recuperar
        from . import alquiler
        alquiler.menu_alquilada(p, l, Menu, Opcion, _menu_lugar)
        return
    garaje = [] if ajena else j.garajes.setdefault(l.id, [])     # en casa de tu pareja no tienes garaje

    def descansar():
        if j.estrellas:
            app.son("error")
            app.decir(tr("No puedes descansar con la policía en la puerta."), True)
            return
        p.pasar_horas(8, dormir=True)
        j.salud = j.salud_max
        p.son("pasan_horas", cat="interfaz")
        from . import sistemas
        app.decir(tr('Duermes ocho horas. Salud al máximo.{al_dormir_en_casa} Son las {hora_txt} del día {dia}.').format(al_dormir_en_casa=(sistemas.al_dormir_en_casa(p, l)), hora_txt=(p.hora_txt()), dia=(p.dia)), True)
        from . import guardar_escaso
        guardado = guardar_escaso.al_dormir(p, l)                # con el modo exigente de guardar, dormir en casa guarda (1.8.3)
        if guardado:
            app.decir(guardado.strip())
        if l.id == j.convive_casa and j.convive:                 # has dormido en casa, con quien vive contigo
            j.convive_hoy["visto"] = p.dia
            p.peticion_cumplida("dormir")

    def esconderse():
        p.pasar_horas(3)
        p._fin_persecucion()
        p.son("pasan_horas", cat="interfaz")
        app.decir(tr('Te quedas tres horas con las persianas bajadas. La policía deja de buscarte. Son las {hora_txt}.').format(hora_txt=(p.hora_txt())), True)
        m.refrescar(False)

    def guardar_veh(v=None):
        v = v or j.veh
        if v is None or v.muerto:
            return
        if v.tag:
            app.son("error")
            app.decir(p.motivo_ajeno(v), True)
            return
        if v.modelo.get("vuela"):
            app.son("error")
            app.decir(tr("Una aeronave no cabe en el garaje de una casa: se guarda en un hangar, en un helipuerto, un aeropuerto o un aeródromo."), True)
            return
        if len(garaje) >= int(l.get("garaje", 0)):
            app.son("error")
            app.decir(tr("El garaje está lleno."), True)
            return
        garaje.append(p._ficha_garaje(v))
        if p.chofer and p.chofer.get("veh") is v:
            p.despedir_chofer(callar=True)
        if j.veh is v:
            p.salir_vehiculo(forzado=True)
            j.x, j.y = l.x, l.y
        p.quitar_vehiculo(v)
        p.ultimo_veh = None
        p.son_puerta(v)
        app.decir(tr('{nombre} guardado en el garaje.').format(nombre=(v.nombre)), True)
        m.refrescar(False)

    def sacar(k):
        def f():
            d = garaje.pop(k)
            x, y, di = p.mundo.plaza_junto_a(l)
            v = p._veh_de_dict(dict(d, rumbo=di * 90.0), x, y)
            app.cerrar(m)
            app.decir(tr('{nombre} te espera en la calle. {situar}.').format(nombre=(v.nombre), situar=(p.situar(x, y, tr('Está')))), True)
            p.hacer_mio(v)                                      # lo que sale de tu garaje es tuyo: ya no se pierde en la calle
        return f

    def nombres():
        """Ponerle nombre al vehículo que traes, al que has dejado cerca o a los del garaje."""
        from .misvehiculos import nombre_completo

        def ops_n():
            cosas = ([j.veh] if j.veh and not j.veh.tag else []) + ([p.tu_vehiculo(90)] if not j.veh and p.tu_vehiculo(90) is not None else [])
            lista = [Opcion(tr('{nombre_completo}, en la calle').format(nombre_completo=(nombre_completo(p, v.nombre, v.modelo['id']))), lambda v=v: p.renombrar_vehiculo(v, lambda: mn.refrescar(False)),
                            ayuda=tr("Intro y escribes el nombre. Si lo dejas en blanco, vuelve a llamarse como su modelo.")) for v in cosas]
            lista += [Opcion(tr('{nombre_completo}, en el garaje').format(nombre_completo=(nombre_completo(p, d.get('nombre'), d['modelo']))), lambda d=d: p.renombrar_vehiculo(d, lambda: mn.refrescar(False)),
                             ayuda=tr("Intro y escribes el nombre. Si lo dejas en blanco, vuelve a llamarse como su modelo.")) for d in garaje]
            return lista or [Opcion(tr("No hay ningún vehículo aquí al que ponerle nombre"),
                                    ayuda=tr("Ven con el vehículo, déjalo aparcado cerca o guárdalo en el garaje, y vuelve a entrar."))]
        mn = Menu(app, tr("A qué vehículo le pones nombre"), ops_n)
        app.abrir(mn)

    def ops():
        lista = []
        if not p.mision:
            lista.append(Opcion(tr("Guardar la partida"), lambda: menu_guardar(p), ayuda=tr("Elige una de las diez ranuras para guardar la partida tal como está.")))
        if j.veh and not ajena:
            lista.append(Opcion(tr('Meter {nombre} en el garaje').format(nombre=(j.veh.nombre)), guardar_veh,
                                ayuda=tr("Guardas el vehículo en el que has venido y te quedas a pie en la puerta. No caben las aeronaves ni los vehículos que no puedes quedarte, y nada si el garaje está lleno.")))
        elif not j.veh:
            # el del que te has bajado, uno tuyo aparcado o el que te ha traído tu chófer y te espera aquí al lado
            cerca, metros = p.vehiculo_tuyo_cerca(90) if not ajena else (None, 0)
            if cerca is not None and metros <= 90:
                lista.append(Opcion(tr('Meter en el garaje {nombre}, que has dejado a {int} metros').format(nombre=(cerca.nombre), int=(int(metros))), lambda: guardar_veh(cerca),
                                    ayuda=tr("Guarda el vehículo del que te has bajado, sin tener que volver a por él.")))
            elif cerca is not None and int(l.get("garaje", 0)):
                lista.append(Opcion(tr('Tu vehículo, {nombre}, está aparcado a {metros}: acércalo a menos de 90 metros para meterlo en el garaje').format(nombre=cerca.nombre, metros=M.metros(metros)),
                                    ayuda=tr("Desde aquí no se puede guardar: tráelo más cerca, o mándalo desde el móvil, en Mis vehículos o en Servicios.")))
            lista.append(Opcion(tr("Descansar ocho horas y recuperar la salud"), descansar,
                                ayuda=tr("Pasan ocho horas y la salud se llena. No se puede mientras te busca la policía.")))
            if 0 < j.estrellas <= 2 and not ajena:                # en casa de tu pareja no te escondes (mudanza.py)
                lista.append(Opcion(tr("Esconderte hasta que la policía deje de buscarte"), esconderse,
                                    ayuda=tr("Pasan tres horas con las persianas bajadas y la policía deja de buscarte. Solo sale con uno o dos niveles de búsqueda.")))
        for k, d in enumerate(garaje):
            lista.append(Opcion(tr('Sacar del garaje: {get}').format(get=(d.get('nombre', d['modelo']))), sacar(k),
                                ayuda=tr("El vehículo sale a la calle, aparcado junto a la casa. Sigue siendo tuyo: no se pierde aunque te alejes.")))
        if garaje or j.veh or p.tu_vehiculo(90) is not None:
            lista.append(Opcion(tr("Ponerle nombre a un vehículo"), nombres,
                                ayuda=tr("Bautiza el vehículo que traes o cualquiera de los del garaje. El juego dirá ese nombre al subir, al localizarlo y en las listas.")))
        if not ajena:
            lista.append(Opcion(tr('Garaje: {len} de {get} plazas ocupadas').format(len=(len(garaje)), get=(l.get('garaje', 0))),
                            ayuda=tr("Para guardar un vehículo, ven con él hasta la puerta y pulsa Intro sin bajarte, o déjalo aparcado cerca y entra: la opción de meterlo sale en este menú. "
                                  "También puedes mandarlo desde el móvil, en Mis vehículos o en Servicios. Para sacar uno, elige Sacar del garaje. "
                                  "Lo que sacas de aquí sigue siendo tuyo en la calle: no desaparece, y lo tienes en el móvil, en Mis vehículos.")))
        if j.perro and j.perro_en_casa:
            lista.append(Opcion(tr('{perro} te espera en casa: llévatelo contigo').format(perro=(j.perro)), lambda: (p.llamar_perro(), m.refrescar(False)),
                                ayuda=tr("Sale de casa y vuelve a ir contigo.")))
        elif j.perro and p.perro() is not None:
            lista.append(Opcion(tr('Dejar a {perro} en casa').format(perro=(j.perro)), lambda: (p.mandar_perro_a_casa(l), m.refrescar(False)), ayuda=tr("Se queda aquí, con comida y agua, hasta que vuelvas a por él o lo llames desde el móvil.")))
        from . import convivencia, domicilio, laboratorio, sistemas
        lista += convivencia.opciones_casa(p, l, Menu, Opcion)
        lista += mudanza.opciones_casa(p, l)                     # en casa de tu pareja: un mueble de regalo, tus cosas e irte (issue 83)
        lista += __import__("juego.menus_familia", fromlist=["x"]).opciones_casa(p, l)     # tus hijos en casa (familia.py)
        lista += __import__("juego.ocio_mesa", fromlist=["x"]).opciones_casa(p, l)         # juegos de mesa con tu pareja, tus hijos o un amigo (1.8.3)
        if not ajena:
            lista += __import__("juego.epocas", fromlist=["x"]).opciones_casa(p, l, Opcion)    # el baúl de la herencia, si te lo has llevado a casa (1.8.4)
        if not p.domicilio_motivo() or j.pedido:
            lista.append(Opcion(lambda: tr("Pedir comida a domicilio") + (": " + p.pedido_txt() if j.pedido else ""), lambda: domicilio.menu_domicilio(p),
                                ayuda=tr("Eliges de la carta, pagas el pedido y el envío, y al rato llaman al timbre. Quita el hambre y la sed de la vida realista y da algo de salud. "
                                      "Mientras estás en este menú el tiempo no corre: sal a la puerta y espera cerca.")))
        from . import menus_cocina
        lista += menus_cocina.opcion_casa(p, l)
        puestos = len(sistemas.muebles_de(j, l))
        cuantos = sum(1 for mu in sistemas.MUEBLES if mu[1] != "garaje" or int(l.get("garaje", 0)))
        if not ajena:                                            # su casa la amuebla tu pareja: se le regala (mudanza.py)
            lista.append(Opcion(tr('Amueblar la casa: {puestos} de {cuantos} cosas puestas').format(puestos=(puestos), cuantos=(cuantos)), lambda: sistemas.menu_muebles(p, l, Menu, Opcion),
                            ayuda=tr("Un sofá, una cocina nueva, una cama de las buenas, una bañera, plantas y cuadros, y un banco de herramientas si la casa tiene garaje. "
                                  "Cada cosa mejora lo que haces en su habitación al recorrer la casa por dentro, o lo que descansas al dormir.")))
        lista += laboratorio.opciones_casa(p, l, Menu, Opcion)
        from . import mochila, vestuario
        lista.append(Opcion(lambda: tr('Vestirte: {aspecto_txt}').format(aspecto_txt=(p.aspecto_txt())), lambda: vestuario.menu_vestirte(p, l),
                            ayuda=tr("Tu ropa, tu calzado y tus complementos: todo lo que has comprado alguna vez. Te lo pones sin pagar. "
                                  "Cambiarte de ropa despista a la policía si te busca poco y no hay agentes cerca.")))
        if not ajena:                                            # en su casa no tienes armario tuyo (mudanza.py)
            lista.append(Opcion(lambda: tr('Armario: {almacen_txt}').format(almacen_txt=(p.almacen_txt(l.id))), lambda: mochila.menu_armario(p, l),
                            ayuda=tr("Guarda aquí objetos de la mochila, mercancía y armas, y sácalos cuando los necesites. "
                                  "Lo que está en casa no te lo quita la policía ni se pierde si te tumban.")))
        from . import alquiler
        lista += alquiler.opciones_casa(p, l, Menu, Opcion, lambda: app.cerrar(m))
        lista += __import__("juego.venta_casa", fromlist=["x"]).opciones_casa(p, l, Menu, Opcion, lambda: app.cerrar(m))     # venderla y mudarte a otra (1.8.4, foro)
        lista += __import__("juego.menus_enlinea", fromlist=["x"]).opciones_propiedad(p, l)
        if not j.veh:
            lista.append(Opcion(tr("Recorrer la casa por dentro"), recorrer,
                                ayuda=tr("Entras y vas de una habitación a otra con las flechas: salón, cocina, baño, dormitorio y garaje. En cada una, Intro hace lo suyo. "
                                      "En la cocina se guarda la compra, se abre la nevera y la despensa, y se cocina.")))
        return lista

    def recorrer():
        from . import sistemas
        app.son("puerta_entrar")
        app.abrir(sistemas.Interior(p, l, {"descansar": descansar, "garaje": lambda: app.decir(
            tr('Garaje: {len} de {get} plazas ocupadas').format(len=(len(garaje)), get=(l.get('garaje', 0))) + ("." if not garaje else ": " + ", ".join(d.get("nombre", d["modelo"]) for d in garaje) + ".") +
            tr(" Para sacar un vehículo, usa el menú de la casa."), True)}))
    m = _menu_lugar(p, l, ops, " ".join(x for x in (aviso, p.saludo_de_casa(l)) if x) or None)


SIN_SILENCIADOR = ("escopeta", "escopeta_combate", "ametralladora", "minigun", "lanzacohetes", "ballesta")


def donde_se_vende(a):
    """El tipo de local donde se compra un arma: lo dicen sus datos. Si no dicen nada, en la armería."""
    return a.get("donde") or "armeria"


def se_vende_en(a, tipo):
    """¿Se vende esa arma en ese tipo de local? En el suyo («donde») y en los de «tambien_en», como el espray de defensa,
    que está en las farmacias y en algunas tiendas."""
    otros = a.get("tambien_en") if isinstance(a.get("tambien_en"), list) else []
    return tipo == donde_se_vende(a) or tipo in otros


def armas_en_venta(p, l, factor=1.0, con_arma=False):
    """Las armas que se venden en un local que no es una armería (una tienda, una casa de empeños), y su munición."""
    j = p.j

    def comprar(a):
        def f():
            if a["id"] not in j.armas:
                if p.pagar(int(a["precio"] * factor)):
                    p.dar_arma(a["id"], a.get("balas", 0))
                    p.son("dinero", cat="interfaz")
            elif a["tipo"] == "defensa":                         # un espray nuevo: el viejo, a la basura, y otra vez todas las pulverizaciones
                from .defensa import cargas, carga_txt
                if j.armas[a["id"]]["cargador"] >= cargas(a):
                    p.app.decir(tr('Tu {nombre} está lleno: {v}.').format(nombre=(a['nombre'].lower()), v=(carga_txt(cargas(a)))), True)
                elif p.pagar(int(a["precio"] * factor)):
                    j.armas[a["id"]]["cargador"] = cargas(a)
                    p.son("dinero", cat="interfaz")
                    p.app.decir(tr('Compras otro espray: {v}.').format(v=(carga_txt(cargas(a)))), True)
            elif a["tipo"] == "cuerpo":
                p.app.decir(tr('Ya tienes {nombre}.').format(nombre=(a['nombre'])), True)
            elif p.pagar(int(a.get("precio_balas", 0) * factor)):
                j.armas[a["id"]]["reserva"] += a.get("balas", 0)
                p.son("recarga", cat="interfaz")
                p.app.decir(tr('Munición comprada. Reserva: {reserva} balas.').format(reserva=(j.armas[a['id']]['reserva'])), True)
        return f

    def texto(a):
        def f():
            if a["id"] not in j.armas:
                return tr('{nombre}: {int} euros. {capitalize}').format(nombre=(a['nombre']), int=(int(a['precio'] * factor)), capitalize=(ficha_corta(a).capitalize()))
            if a["tipo"] == "defensa":
                from .defensa import carga_txt
                return tr('Otro {nombre}, lleno: {int} euros. Al tuyo le quedan {v}').format(nombre=(a['nombre'].lower()), int=(int(a['precio'] * factor)), v=(carga_txt(j.armas[a['id']]['cargador'])))
            if a["tipo"] == "cuerpo":
                return tr('{nombre}: ya la tienes').format(nombre=(a['nombre']))
            return tr('Munición para {nombre}, {get} balas: {int} euros. Tienes {reserva} de reserva').format(nombre=(a['nombre']), get=(a.get('balas', 0)), int=(int(a.get('precio_balas', 0) * factor)), reserva=(j.armas[a['id']]['reserva']))
        return f
    from . import epocas
    lista = [(a, Opcion(texto(a), comprar(a), ayuda=ayuda_arma(a))) for a in p.datos["armas"] if a.get("precio", 0) > 0 and se_vende_en(a, l.tipo)
             and (a["id"] in j.armas or epocas.se_vende_aqui(p, a, "arma"))]          # cada local, lo de su época (1.8.4)
    return lista if con_arma else [o for a, o in lista]


def _armeria(p, l):
    app = p.app
    j = p.j
    factor = float(l.get("descuento", 1.0)) * p.mercado("armas", l.id)

    def comprar(a):
        def f():
            from . import equipo_especial
            if (a.get("especial") or a.get("vigilancia")) and not equipo_especial.local(p):
                return
            if a["id"] not in j.armas:
                if p.pagar(int(a["precio"] * factor)):
                    p.dar_arma(a["id"], a.get("balas", 0))
                    p.son("dinero", cat="interfaz")
                    m.refrescar(False)
            else:
                if p.pagar(int(a["precio_balas"] * factor)):
                    j.armas[a["id"]]["reserva"] += a["balas"]
                    p.son("recarga", cat="interfaz")
                    if a.get("especial") or a.get("vigilancia"):
                        from .combate import unidad
                        app.decir(tr("Munición comprada. Reserva: {cantidad} {unidad}.").format(cantidad=j.armas[a["id"]]["reserva"],unidad=unidad(a,j.armas[a["id"]]["reserva"])),True)
                    else:
                        app.decir(tr('Munición comprada. Reserva: {reserva} balas.').format(reserva=(j.armas[a['id']]['reserva'])), True)
        return f

    def mejorar(a, cual, precio):
        def f():
            if p.pagar(int(precio * factor)):
                j.armas[a["id"]][cual] = True
                p.son("recarga", cat="interfaz")
                app.decir(tr('{v} montado en {nombre}.').format(v=(tr('Silenciador') if cual == 'silenciador' else tr('Cargador ampliado')), nombre=(a['nombre'])), True)
                m.refrescar(False)
        return f

    def ops():
        lista = []
        for a in p.datos["armas"]:
            if a["precio"] <= 0:
                continue
            if a["id"] not in j.armas:
                if not se_vende_en(a, "armeria"):                # esa se compra en otro tipo de local; aquí, solo su munición
                    continue
                if not __import__("juego.epocas", fromlist=["x"]).se_vende_aqui(p, a, "arma"):      # cada armería, lo de su época (1.8.4)
                    continue
                lista.append(Opcion(tr('{nombre}: {int} euros. {capitalize}').format(nombre=(a['nombre']), int=(int(a['precio'] * factor)), capitalize=(ficha_corta(a).capitalize())), comprar(a), ayuda=ayuda_arma(a)))
            elif a["tipo"] in ("fuego", "explosivo"):
                from .combate import unidad
                lista.append(Opcion(tr('Munición para {nombre}, {balas} {unidad}: {int} euros. Tienes {reserva} de reserva').format(nombre=(a['nombre']), balas=(a['balas']), unidad=(unidad(a, a['balas'])), int=(int(a['precio_balas'] * factor)), reserva=(j.armas[a['id']]['reserva'])), comprar(a), ayuda=ayuda_arma(a)))
        for a in p.datos["armas"]:                              # mejoras para las armas de fuego que ya tienes
            if a["id"] in j.armas and a["tipo"] == "fuego":
                mio = j.armas[a["id"]]
                if not mio.get("silenciador") and a.get("ruido", 2) > 0 and a["id"] not in SIN_SILENCIADOR and not a.get("sin_silenciador"):
                    lista.append(Opcion(tr('Silenciador para {nombre}: {int} euros').format(nombre=(a['nombre']), int=(int(p.precio('silenciador', 900) * factor))), mejorar(a, "silenciador", p.precio("silenciador", 900)),
                                        ayuda=tr("Los disparos dejan de oírse desde lejos: la gente no huye y nadie llama a la policía por el ruido. Lo que hagas a la vista de alguien se sigue viendo. Se pierde con el arma si te detienen.")))
                if not mio.get("ampliado") and a.get("cargador", 0) > 1:
                    lista.append(Opcion(tr('Cargador ampliado para {nombre}, de {cargador} a {int} balas: {int2} euros').format(nombre=(a['nombre']), cargador=(a['cargador']), int=(int(a['cargador'] * 1.5)), int2=(int(p.precio('cargador_ampliado', 600) * factor))), mejorar(a, "ampliado", p.precio("cargador_ampliado", 600)),
                                        ayuda=tr("Caben la mitad más de balas, así que recargas menos veces. Se pierde con el arma si te detienen.")))
        lista.append(_comprar_objeto(p, "chaleco"))
        for pr in p.datos.get("protecciones", []):
            lista.append(Opcion(tr('{nombre}: {int} euros').format(nombre=(pr['nombre']), int=(int(pr['precio'] * factor))),
                                (lambda pr=pr: _proteccion(p, pr["nombre"], int(pr["precio"] * factor), int(pr.get("blindaje", 100)))), ayuda=pr.get("desc", "")))
        lista.append(_comprar_objeto(p, "ganzua"))
        from . import equipo_especial
        lista += equipo_especial.opciones_tienda(p)
        lista += equipo_especial.opciones_armas(p,comprar,factor)
        from . import vigilancia_armas
        lista += vigilancia_armas.opciones_armas(p, comprar, factor)
        lista += __import__("juego.trucos_mundo", fromlist=["x"]).armeria(p, Opcion, comprar, factor, lambda: m.refrescar(False))      # las minas, el lanzallamas y el extintor (trucos)
        lista.append(Opcion(tr('Galería de tiro: {precio} euros la tanda').format(precio=(p.precio('galeria_tiro', 20))), tiro, ayuda=tr("Diez dianas que suenan a la izquierda, al centro o a la derecha. Mejora tu puntería y da premio con siete aciertos.")))
        return lista

    def tiro():
        if p.pagar(p.precio("galeria_tiro", 20)):
            from .pantallas import TiroAlBlanco
            while len(app.pila) > 1 and app.pila[-1] is not p:
                app.pila.pop()
            app.abrir(TiroAlBlanco(app, p))
    m = _menu_lugar(p, l, ops, tr("F1 describe cada arma"))


def tiene_surtidor_rueda(p, l):
    """Las gasolineras venden ruedas de repuesto cuando las averías están activadas."""
    from . import combustible as C
    return C.tiene_surtidor(l) and p.averias_activas()


def _surtidor(p, l):
    """Las opciones del surtidor de una gasolinera, con el combustible activado."""
    from . import combustible as C
    if not (C.tiene_surtidor(l) and p.combustible_activo()):
        return []
    app = p.app
    pl = C.precio_litro(l)

    def echar(litros):
        def f():
            v = p.vehiculo_para_repostar()
            if v is None or C.deposito(v.modelo) <= 0:
                app.son("error")
                app.decir(tr("No tienes aquí ningún vehículo que reposte. Ven con él, o déjalo aparcado al lado."), True)
                return
            n = p.repostar(v, litros, precio=pl)
            if n:
                app.decir(tr('{int} litros a {nombre}: {max} euros.{combustible_txt}').format(int=(int(round(n))), nombre=(v.nombre), max=(max(1, int(round(n * pl)))), combustible_txt=(p.combustible_txt(v))), True)
            elif C.capacidad(v) - p.litros(v) < 0.5:
                app.decir(tr("El depósito ya está lleno."), True)
        return f

    def bidon():
        if p.pagar(C.PRECIO_BIDON):
            p.j.objetos["bidon"] = p.j.objetos.get("bidon", 0) + 1
            p.son("dinero", cat="interfaz")
            app.decir(tr('Bidón de gasolina comprado. Llevas {bidon}.').format(bidon=(p.j.objetos['bidon'])), True)

    def cuanto():
        v = p.vehiculo_para_repostar()
        if v is None or C.deposito(v.modelo) <= 0:
            return tr("Llenar el depósito: ven con tu vehículo o déjalo aparcado al lado")
        hueco = C.capacidad(v) - p.litros(v)
        return tr('Llenar el depósito de {nombre}: {int} litros, {int2} euros').format(nombre=(v.nombre), int=(int(round(hueco))), int2=(int(round(hueco * pl))))
    return [Opcion(cuanto, echar(None), ayuda=tr("Llena el depósito del vehículo que llevas o del que has dejado aparcado al lado. Se paga al momento.")),
            Opcion(tr('Echar diez litros: {int} euros').format(int=(int(round(10 * pl)))), echar(10),
                   ayuda=tr("Echa diez litros al vehículo que llevas o al que has dejado aparcado al lado, o lo que quepa si falta menos. Se paga al momento.")),
            Opcion(lambda: tr('Bidón de gasolina de {LITROS_BIDON} litros: {PRECIO_BIDON} euros. Llevas {get}').format(LITROS_BIDON=(C.LITROS_BIDON), PRECIO_BIDON=(C.PRECIO_BIDON), get=(p.j.objetos.get('bidon', 0))), bidon,
                   ayuda=tr("Para llevarlo encima. Si te quedas tirado, se lo echas al depósito desde el móvil, en Servicios."))]


def _tienda(p, l):
    app = p.app
    j = p.j

    def atracar():
        p.atracar_local(l)                                       # el mismo atraco que el de cualquier local con caja (atracos.py)
    factor = p.mercado("comida", l.id)
    ops = _surtidor(p, l) + _agua(p)
    if tiene_surtidor_rueda(p, l):
        from . import realismo as R

        def repuesto():
            if p.pagar(int(R.aj("precio_rueda"))):
                j.objetos["rueda"] = j.objetos.get("rueda", 0) + 1
                p.son("dinero", cat="interfaz")
                app.decir(tr('Rueda de repuesto comprada. Llevas {rueda}.').format(rueda=(j.objetos['rueda'])), True)
        ops.append(Opcion(lambda: tr('Rueda de repuesto: {int} euros. Llevas {get}').format(int=(int(R.aj('precio_rueda'))), get=(j.objetos.get('rueda', 0))), repuesto,
                          ayuda=tr("Si pinchas, la cambias tú desde el móvil, en Servicios, con el vehículo parado.")))
    ops += [Opcion(lambda c=c: tr('{nombre}, recupera {salud} de salud: {int} euros').format(nombre=(c['nombre']), salud=(c['salud']), int=(int(c['precio'] * factor))), _comprar_comida(p, c, factor),
                  ayuda=tr("Comes al momento y recuperas esa salud. Con la salud al máximo no comes, salvo que tengas hambre con la vida realista.")) for c in p.datos["comidas"][:3:2]]
    from . import menus_cocina
    ops += menus_cocina.opcion_rapida(p, l)                      # la comida para casa: lo mismo que en los pasillos, sin pasear
    vende = l.get("vende")                                      # lo que vende además de comida; sin el campo, de todo, como siempre
    hay = (lambda ident: True) if not isinstance(vende, list) else (lambda ident: ident in vende)
    ops += ([_comprar_objeto(p, "botiquin")] if hay("botiquin") else []) + ([_comprar_objeto(p, "ganzua")] if hay("ganzua") else []) \
        + ([_comprar_walkman(p)] if hay("walkman") else []) + ([_comprar_escaner(p)] if hay("escaner") else []) + [o for a, o in armas_en_venta(p, l, con_arma=True) if hay(a["id"])] \
        + ([_comprar_objeto(p, "pienso")] if p.j.perro and hay("pienso") else []) \
        + [_comprar_objeto(p, o["id"]) for o in p.datos["objetos"] if isinstance(vende, list) and o["id"] in vende
           and o["id"] not in ("botiquin", "ganzua", "walkman", "escaner", "pienso")] \
        + __import__("juego.portatil", fromlist=["x"]).opciones_tienda(p, l) \
        + [__import__("juego.loteria", fromlist=["x"]).opcion_en_local(p, l), Opcion(tr("Atracar la tienda"), atracar, ayuda=tr("Necesitas un arma de fuego en la mano. La policía te buscará, y la tienda te recuerda: durante unos días no te dejan entrar."))]
    from . import equipo_especial
    ops += equipo_especial.opciones_tienda(p)
    m = _menu_lugar(p, l, ops)


def _salud_intima(p):
    """Opciones de farmacias y hospitales del contenido para adultos."""
    if not p.modo_adulto():
        return []
    art = p.articulo_intimo("preservativos") or p.articulos_intimos()[0]       # la tienda íntima está en los datos (noches.json)
    return [Opcion(lambda: tr('{nombre}: {precio} euros. Llevas {get}').format(nombre=(art['nombre']), precio=(art['precio']), get=(p.j.intimos.get('preservativos', 0))), lambda: p.comprar_articulo(art), ayuda=art["desc"]),
            Opcion(tr('Prueba de salud sexual, gratis. El tratamiento, si hace falta, {precio} euros').format(precio=(p.precio('tratamiento_its', 120))), p.prueba_y_tratamiento,
                   ayuda=tr("La prueba es gratis. Si da positivo, pagas el tratamiento en el acto y te curas en unos días."))]


def _farmacia(p, l):
    _menu_lugar(p, l, [_comprar_objeto(p, "botiquin")] + armas_en_venta(p, l) + _salud_intima(p))      # y el espray de defensa


def _agua(p):
    """Con la vida realista, en cualquier sitio donde se come o se compra se puede beber agua."""
    if not p.vida_realista():
        return []

    def f():
        if p.j.sed < 15:
            p.app.decir(tr("Ahora no tienes sed."), True)
        elif p.pagar(p.precio("agua", 1)):
            p.son("beber", cat="interfaz")
            p.app.decir(tr("Una botella de agua fresca.") + p.necesidades_txt(), True)
    return [Opcion(tr('Botella de agua: {precio} euros').format(precio=(p.precio('agua', 1))), f, ayuda=tr("Quita la sed. La comida también quita algo, pero menos."))]


def _comida(p, l):
    factor = (3.0 if l.get("caro") else 1.0) * p.mercado("comida", l.id)
    if carta_de(p, l):                                           # su propia carta: helados en la heladería, pizzas en la pizzería...
        ops = opciones_carta(p, l, factor)
    else:
        ops = [Opcion(lambda c=c: tr('{nombre}, recupera {salud} de salud: {int} euros').format(nombre=(c['nombre']), salud=(c['salud']), int=(int(c['precio'] * factor))), _comprar_comida(p, c, factor),
                      ayuda=tr("Comes al momento y recuperas esa salud. Con la salud al máximo no comes, salvo que tengas hambre con la vida realista.")) for c in p.datos["comidas"]]
    ops += _agua(p)
    if l.tipo == "pizzeria":
        def trabajar():
            p.app.cerrar(m)
            p.empezar_pizzas()
        ops.append(Opcion(tr("Trabajar repartiendo pizzas"), trabajar, ayuda=tr("Cuatro entregas contrarreloj. Cuanto antes llegues, más propina.")))
    ops += p.opciones_vehiculo_oficio(l, Opcion, lambda: p.app.cerrar(m))     # la furgoneta de los helados de la heladería (1.8.3, trabajos.py)
    m = _menu_lugar(p, l, ops)


def _hospital(p, l):
    j = p.j

    def curar():
        falta = int(j.salud_max - j.salud)
        if falta <= 0:
            p.app.decir(tr("Estás como una rosa. No necesitas nada."), True)
        elif p.pagar(falta * p.precio("cura_punto", 2)):
            j.salud = j.salud_max
            p.son("curar", cat="interfaz")
            p.app.decir(tr("Te curan. Salud al máximo."), True)
    ops = [Opcion(lambda: tr('Que te curen: {v} euros. Salud actual {int}').format(v=(max(0, int(j.salud_max - j.salud)) * p.precio('cura_punto', 2)), int=(int(j.salud))), curar,
                  ayuda=tr("Te dejan la salud al máximo. Pagas por cada punto que te falta; si no te falta ninguno, no pagas nada.")), _comprar_objeto(p, "botiquin")]
    ops[1:1] = p.vc_opciones_hospital(Opcion)                    # un hueso roto o una herida de un atropello (vehiculos_calle.py)
    if p.modo_adulto():
        from . import menus_adultos as ma
        ops.append(Opcion(tr('Desintoxicación: {precio} euros y dos días en la clínica').format(precio=(p.precio('desintoxicacion', 800))), lambda: ma.desintoxicar(p), ayuda=tr("Elimina todas tus dependencias.")))
        ops += _salud_intima(p)
    _menu_lugar(p, l, ops)


def _comisaria(p, l):
    j = p.j

    def sobornar():
        if not j.estrellas:
            p.app.decir(tr("No te busca nadie."), True)
            return
        if p.pagar(p.precio("soborno_estrella", 400) * j.estrellas):
            p._fin_persecucion()
            p.app.decir(tr("Un sobre cambia de manos y tu expediente desaparece. Ya no te buscan."), True)
    from . import agente, recompensas
    m = _menu_lugar(p, l, lambda: [Opcion(lambda: tr('Pagar un soborno para que dejen de buscarte: {v} euros').format(v=(p.precio('soborno_estrella', 400) * j.estrellas)), sobornar,
                                          ayuda=tr("Pagas por cada nivel de búsqueda que tienes y la policía deja de buscarte al momento. Si no te busca nadie, no pagas.")),
                                   Opcion(lambda: tr('Tu historial: {detenciones} detenciones').format(detenciones=(j.stats['detenciones'])), ayuda=tr("Cuántas veces te han detenido en toda la partida.")),
                                   Opcion(lambda: tr("Antecedentes penales. ") + p.hon_antecedentes_txt(), lambda: __import__("juego.menus_honrado", fromlist=["x"]).menu_antecedentes(p, l),
                                          ayuda=tr("Lo que consta en tu ficha, cuándo caduca y cómo atenuarlo: servicios a la comunidad o un abogado."))] + agente.opciones_comisaria(p, l, Menu, Opcion, lambda: m.refrescar(False))
                    + recompensas.opciones_comisaria(p, l, Menu, Opcion, lambda: m.refrescar(False))
                    + __import__("juego.detenidos", fromlist=["x"]).opciones_comisaria(p, l, Menu, Opcion, lambda: m.refrescar(False))
                    + __import__("juego.trucos_mundo", fromlist=["x"]).opciones_comisaria(p, Opcion, lambda: m.refrescar(False))
                    + __import__("juego.grabaciones", fromlist=["x"]).opciones_comisaria(p, l, Opcion)      # la licencia de detective y las grabaciones del oficio de policía (1.8.3)
                    + __import__("juego.reserva_policia", fromlist=["x"]).opciones_comisaria(p, l, Menu, Opcion, lambda: m.refrescar(False))      # agente especial de reserva (1.8.3)
                    + __import__("juego.foro_banda", fromlist=["x"]).opciones_comisaria(p, Opcion)      # tus vehículos robados y la unidad contra las bandas (1.8.4)
                    + __import__("juego.policia_golpes", fromlist=["x"]).opciones_comisaria(p, l, Opcion, lambda: m.refrescar(False)))      # tu vehículo en el depósito tras un golpe (1.8.4, issue 90)


def _taller(p, l):
    app = p.app
    j = p.j
    aparcado = None
    if not j.veh:                                                # a pie: el tuyo, o el de tu chófer, aparcado aquí al lado también vale
        c = getattr(p, "chofer", None)
        cerca = [u for u in (p.tu_vehiculo(30), c.get("veh") if c else None)
                 if u is not None and not u.muerto and u.ardiendo < 0 and u.dist(l.x, l.y) < 30 and not u.modelo.get("vuela")]
        aparcado = cerca[0] if cerca else None
    from . import talleres
    if not j.veh and aparcado is None and talleres.es_taller(p, l):          # el oficio de mecánico y tu taller (issue 72, menus_taller.py)
        from . import menus_taller
        menus_taller.menu_pie(p, l)
        return
    if not j.veh and aparcado is None:
        if p.local_atracable(l):                                 # a pie no hay nada que reparar, pero la caja está ahí
            _menu_lugar(p, l, [Opcion(tr("Ven con un vehículo para repararlo, pintarlo o mejorarlo"),
                                      ayuda=tr("A pie no hay nada que reparar. Vuelve conduciendo el vehículo y párate en la puerta."))])
        else:
            app.decir(tr('{nombre}. Ven con un vehículo para repararlo o pintarlo.').format(nombre=(l.nombre)), True)
        return
    v = j.veh or aparcado

    def coste():
        from .biblioteca import factor_taller                    # si sabes mecánica, te cobran menos (biblioteca.py)
        return int((p.precio("reparacion_base", 40) + (1 - v.salud / v.salud_max) * max(300, v.modelo["valor"]) * 0.3) * factor_taller(p))

    def reparar():
        reventada = getattr(v, "reventada", False) and getattr(v, "pinchada", False)
        if v.salud >= v.salud_max and not reventada:
            app.decir(tr("El vehículo está perfecto."), True)
        elif p.pagar(coste()):
            if reventada:                                        # una rueda reventada a tiros se cambia al reparar (tuneo.py)
                v.pinchada = v.reventada = False
            v.salud = v.salud_max
            p.son("reparar", cat="interfaz")
            app.decir(tr("Vehículo reparado al 100 por ciento."), True)

    def pintar():
        x, y = p.pos()
        if any(e.tipo == "policia" and not e.muerto and e.dist(x, y) < 45 for e in p.personas) or any(p.es_patrulla(o) and o.dist(x, y) < 45 for o in p.vehiculos):
            app.son("error")
            app.decir(tr("¡Tienes a la policía encima! Despístalos un poco antes de pintar."), True)
            return
        if p.pagar(p.precio("pintura", 300)):
            p.son("pintura", cat="interfaz")
            p._fin_persecucion()
            v.color = None                                       # de otro color: la radio de la policía ya no lo describe igual
            app.decir(tr("Pintura nueva y matrículas nuevas. La policía ya no busca este vehículo."), True)
    from . import realismo as R
    from . import sistemas

    def rueda():
        if not getattr(v, "pinchada", False):
            app.decir(tr("No tiene ninguna rueda pinchada."), True)
        elif p.pagar(int(R.aj("precio_cambio_rueda"))):
            v.pinchada = False
            v.pinchos = False
            v.reventada = False
            p.son("reparar", cat="interfaz")
            app.decir(tr("Rueda cambiada. Vuelve a rodar bien."), True)

    def revision():
        if p.pagar(int(R.aj("precio_revision"))):
            p.pasar_revision(v)
            p.son("reparar", cat="interfaz")
            app.decir(tr('Revisión pasada: aceite, frenos y ruedas. {nombre} queda como debe.').format(nombre=(v.nombre)), True)

    def nombre():
        if v.tag:
            app.son("error")
            app.decir(p.motivo_ajeno(v), True)
        else:
            p.renombrar_vehiculo(v)

    def repuesto():
        if p.pagar(int(R.aj("precio_rueda"))):
            j.objetos["rueda"] = j.objetos.get("rueda", 0) + 1
            p.son("dinero", cat="interfaz")
            app.decir(tr('Rueda de repuesto comprada. Llevas {rueda}.').format(rueda=(j.objetos['rueda'])), True)
    averias = [Opcion(lambda: tr('Cambiar la rueda pinchada: {int} euros').format(int=(int(R.aj('precio_cambio_rueda')))) if getattr(v, "pinchada", False) else tr("Ruedas: ninguna pinchada"), rueda,
                      ayuda=tr("Si tu vehículo tiene una rueda pinchada, te la cambian y vuelve a rodar bien. Si no, no pagas nada.")),
               Opcion(lambda: tr('Pasar la revisión: {int} euros. Lleva {int2} kilómetros').format(int=(int(R.aj('precio_revision'))), int2=(int(getattr(v, 'km', 0)))) + (tr(". Le toca") if getattr(v, "revision_debida", False) else ""), revision,
                      ayuda=tr("Aceite, frenos y ruedas. Si le toca y no la pasas, los frenos van perdiendo. Arregla también un pinchazo.")),
               Opcion(lambda: tr('Rueda de repuesto: {int} euros. Llevas {get}').format(int=(int(R.aj('precio_rueda'))), get=(j.objetos.get('rueda', 0))), repuesto,
                      ayuda=tr("Para llevarla encima. Si pinchas, la cambias tú desde el móvil, en Servicios, con el vehículo parado."))] if p.averias_activas() else         [Opcion(lambda: tr('Cambiar la rueda que reventaron los pinchos de la policía: {int} euros').format(int=(int(R.aj('precio_cambio_rueda')))), rueda,
                ayuda=tr("Te cambian la rueda que pisó la banda de pinchos y el vehículo vuelve a correr y a frenar como siempre."))] if getattr(v, "pinchos", False) and getattr(v, "pinchada", False) else []
    _menu_lugar(p, l, [Opcion(lambda: (tr('{nombre}, aparcado aquí al lado. ').format(nombre=v.nombre) if aparcado is not None else "")
                              + tr('Reparar {nombre}: {coste} euros. Estado {int} por ciento').format(nombre=(v.nombre), coste=(coste()), int=(int(100 * v.salud / v.salud_max))), reparar,
                              ayuda=tr("Lo dejan al 100 por ciento. Cuanto más dañado está y más vale, más cuesta.")),
                       Opcion(tr('Pintar y cambiar matrículas: {precio} euros. Elimina la búsqueda policial').format(precio=(p.precio('pintura', 300))), pintar,
                              ayuda=tr("Pintura y matrículas nuevas: la policía deja de buscarte y de buscar este vehículo. No se puede con agentes o una patrulla cerca."))] + averias + sistemas.opciones_taller(p, v, Opcion) +
                [Opcion(lambda: tr('Ponerle nombre: se llama {nombre}').format(nombre=(v.nombre)), nombre,
                        ayuda=tr("Bautiza este vehículo, gratis. El juego dirá ese nombre al subir, al localizarlo y en las listas, y el vehículo queda a tu nombre: ya no se pierde en la calle.")),
                 Opcion(lambda: sistemas.resumen(v) + p.averias_txt(v) + ("" if p.puede_ser_mio(v) or p.en_servidor else ". " + p.motivo_ajeno(v) if v.tag else ""),
                        ayuda=tr("Las mejoras que lleva este vehículo y sus averías, si tiene. Intro lo vuelve a leer."))]
                + _taller_oficio(p, l, v, aparcado is not None))


def _taller_oficio(p, l, v, a_pie):
    """Lo del oficio de mecánico en el menú de reparar (issue 72): en tu taller, repararlo o mejorarlo tú y, de noche, el
    desguace clandestino; y a pie, con tu vehículo en la puerta, también trabajar aquí."""
    from . import talleres
    # en un servidor (1.8.1, taller_red.py): que te lo arregle otro jugador de turno aquí, o que se diga que no hay nadie
    red = p.tlr_opciones_taller(l, v) if (l.tipo == "taller" or l.id in talleres._POR_LUGAR) else []
    if not talleres.es_taller(p, l):
        return red
    from . import menus_taller
    return red + menus_taller.opciones_vehiculo(p, l, v) + (menus_taller.opciones_pie(p, l, con_vehiculo=True) if a_pie else [])


def _desguace(p, l):
    app = p.app
    j = p.j
    from . import desguace
    radio = desguace.AJ("radio_aparcado")
    aparcado, metros = (None, None) if j.veh else p.vehiculo_tuyo_cerca(radio)
    if not j.veh and (aparcado is None or metros > radio):
        def encargo():
            if p.mision or p.trabajo:
                app.son("error")
                app.decir(tr("Termina antes lo que tienes entre manos."), True)
            else:
                p.empezar_encargo_coche(l)
        if aparcado is not None:                                 # el tuyo está aparcado, pero lejos: cuánto falta
            vender_txt = tr('Tu vehículo, {nombre}, está aparcado a {metros}: para venderlo, acércalo a menos de {radio} metros de la puerta, o entra montado en él').format(
                nombre=aparcado.nombre, metros=M.metros(metros), radio=int(radio))
        else:
            vender_txt = tr("Para vender un vehículo, ven montado en él o déjalo aparcado junto a la puerta")
        _menu_lugar(p, l, [Opcion(tr("Pedir un encargo de coche"), encargo, ayuda=tr("Te piden un modelo concreto: róbalo donde te digan y tráelo en buen estado. Se puede repetir siempre que quieras.")),
                           Opcion(vender_txt,
                                  ayuda=tr('Aquí compran vehículos para despiece. Vuelve montado en el que quieras vender, o déjalo aparcado a menos de {radio} metros de la puerta y entra a pie, y te dicen cuánto dan.').format(radio=int(radio)))]
                   + __import__("juego.trucos_mundo", fromlist=["x"]).opciones_mercado(p, l, Opcion, lambda: app.cerrar()))      # el mercado de segunda mano (trucos)
        return
    v = j.veh or aparcado

    def precio():
        return p.precio_receptador(v, desguace.precio(p, v), l)       # si hoy lo busca el receptador de este desguace, con su prima (tactica.py)

    def vender():
        if v.tag:
            app.son("error")
            app.decir(p.motivo_ajeno(v), True)
            return
        if desguace.cupo_lleno(p, l):
            app.son("error")
            app.decir(desguace.frase_lleno(), True)
            return
        dicho = desguace.comentario(p, v)
        n = precio()
        if n <= 0:
            app.son("error")
            app.decir(desguace.por_que_no(v), True)
            return
        app.cerrar(m)
        if p.chofer and p.chofer.get("veh") is v:
            p.despedir_chofer(callar=True)
        if j.veh is v:
            p.salir_vehiculo(forzado=True)
        p.quitar_vehiculo(v)
        if getattr(p, "ultimo_veh", None) is v:
            p.ultimo_veh = None
        j.x, j.y = l.x, l.y
        j.stats["vendidos"] += 1
        prima = p.prima_receptador(v, l)
        desguace.apuntar_venta(p, l, v)
        if dicho:
            p.decir(dicho)
        if prima:
            p.receptador_vendido(v, l)
        p.dar_dinero(n, tr('Vendes {nombre}').format(nombre=(v.nombre)))
    def texto():
        n = precio()
        if n <= 0:
            return tr('{nombre}: aquí no lo compran. {motivo}').format(nombre=(v.nombre), motivo=(desguace.por_que_no(v)))
        extra = desguace.gastado_en_mejoras(v) and not desguace.robado(v)
        return tr('Vender {nombre} por {precio} euros').format(nombre=(v.nombre), precio=(n)) +             (tr(', aparcado a {metros}').format(metros=M.metros(v.dist(*p.pos()))) if v is not j.veh else "") + (tr(", con parte de lo que pagaste en mejoras") if extra else "") +             (tr(", con la prima del receptador: hoy busca este modelo") if p.prima_receptador(v, l) else "")
    m = _menu_lugar(p, l, [Opcion(texto, vender,
                                  ayuda=tr("Te pagan al momento y el vehículo desaparece. Dan más cuanto más vale y mejor está, y menos si es robado o si ya les has vendido otros del mismo modelo. "
                                           "De uno tuyo, comprado o mejorado en un taller, te devuelven además parte de lo que pagaste en mejoras. Un autobús, un barco o una aeronave se pagan como chatarra; "
                                           "un vehículo oficial o uno alquilado no se compran. Cada desguace compra unos pocos al día."))]
                   + __import__("juego.trucos_mundo", fromlist=["x"]).opciones_mercado(p, l, Opcion, lambda: app.cerrar(m)))      # el mercado de segunda mano (trucos)


def _negocio(p, l):
    app = p.app
    j = p.j
    precio = int(l.get("precio", 0))
    ingresos = int(l.get("ingresos", 0))
    if l.id in j.propiedades:
        mm = _menu_lugar(p, l, lambda: [
            Opcion(lambda: tr('Es tuyo. Da {ingreso_negocio} euros cada día, a medianoche').format(ingreso_negocio=(p.ingreso_negocio(l))),
                   ayuda=tr("Lo que te da este negocio cada medianoche, según cómo lo cobres. Puede subir o bajar según lo atiendas.")),
            Opcion(lambda: tr('Forma de cobro de todos tus negocios: {cobro_txt}').format(cobro_txt=(p.cobro_txt())), lambda: (p.cambiar_cobro(), mm.refrescar(False)),
                   ayuda=tr("Intro cambia entre las tres formas: que te lo traigan en mano cada medianoche, que te lo ingresen en el banco, o venir tú a recogerlo, con un diez por ciento más.")),
        ] + ([Opcion(lambda: tr('Recoger la caja: {int} euros').format(int=(int(j.cajas.get(l.id, 0)))), lambda: (p.recoger_caja(l), mm.refrescar(False)),
                     ayuda=tr("Te llevas lo que hay en la caja, con un diez por ciento más por venir en persona. En la caja caben siete días."))] if j.cobro_negocios == "recoger" else [])
            + __import__("juego.menus_honrado", fromlist=["x"]).opciones_negocio(p, l, lambda: mm.refrescar(False))
            + __import__("juego.menus_imperio", fromlist=["x"]).opciones_discoteca(p, l, lambda: mm.refrescar(False))
            + __import__("juego.locales", fromlist=["x"]).opciones_negocio(p, l, lambda: mm.refrescar(False))
            + __import__("juego.menus_enlinea", fromlist=["x"]).opciones_propiedad(p, l))
        return

    dueno = p.sv_dueno(l)
    if dueno:                                                # en un servidor: el negocio es de otro jugador, y se le puede atracar
        oferta = p.sv_oferta(l)
        _menu_lugar(p, l, [
            Opcion(tr('Este negocio es de {dueno}, otro jugador. ').format(dueno=(dueno)) + (tr('Lo vende por {oferta} euros').format(oferta=(oferta)) if oferta else tr("No está en venta")),
                   ayuda=tr("En un servidor, cada negocio es de un solo jugador. Si su dueño lo vende, aquí sale el precio.")),
        ] + ([Opcion(tr('Comprárselo por {oferta} euros').format(oferta=(oferta)), lambda: p.sv_sin_sitio_negocio(l) or p.red.enviar({"t": "prop_adquirir", "lugar": l.id}),
                    ayuda=tr("Se lo pides al servidor: si tienes el dinero y sigue en venta, el negocio pasa a ser tuyo."))] if oferta else [])
            + ([Opcion(tr('Quedarte con él a la fuerza: le pagas {n} euros').format(n=p.sv_forzosa(l)), lambda: p.sv_forzar_negocio(l),
                       ayuda=tr('Aunque {dueno} no lo venda, el servidor te deja quedártelo pagándole más de lo que vale. No vale con los negocios de tu banda ni de una banda aliada, ni con uno que ha cambiado de dueño hace muy poco: {dias} días.').format(dueno=dueno, dias=int(p.sv["info"].get("forzosa_dias") or 0)))]
               if p.sv_forzosa(l) else []) + [
            Opcion(tr("Atracar el negocio"), lambda: (__import__("juego.menus_extra", fromlist=["x"])._volver_al_juego(p), p.sv_robar_negocio(l)),
                   ayuda=tr('Con un arma en la mano. Salta la alarma, a {dueno} y a su banda les llega el aviso, y tienes que aguantar en la puerta veinte segundos, a pie y sin alejarte. Si lo consigues te llevas la caja del día, {ingresos} euros, que a él se le descuentan a medianoche. A cada negocio solo se le puede vaciar la caja una vez al día.').format(dueno=(dueno), ingresos=(ingresos))),
            Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio."))])
        return

    def comprar():
        if p.sv_sin_sitio_negocio(l):
            return
        if p.pagar(precio):
            j.propiedades.append(l.id)
            p.sv_comprado(l)
            app.cerrar(m)
            app.son("mision_ok")
            app.decir(tr('¡{nombre} es tuyo! Ganarás {ingresos} euros cada día.').format(nombre=(l.nombre), ingresos=(ingresos)), True)
    m = _menu_lugar(p, l, [Opcion(tr('Comprar el negocio por {precio} euros. Da {ingresos} euros al día').format(precio=(precio), ingresos=(ingresos)), comprar, ayuda=l.desc)]
                    + p.truco_opciones_negocio(l, Opcion, lambda: app.cerrar(m))      # a plazos y sin entrada, con el truco (trucos_mundo.py)
                    + ([] if p.sv_sin_sitio_negocio(l, callar=True) else __import__("juego.menus_honrado", fromlist=["x"]).opcion_hipoteca(p, l, lambda: app.cerrar(m))))


def _taxi(p, l):
    app = p.app

    def alquilar():
        if p.pagar(p.precio("alquiler_taxi", 40)):
            x, y, d = p.mundo.plaza_junto_a(l)
            v = p.crear_vehiculo("taxi", x, y, d, None)
            v.propio = True
            v.alquilado = True                                   # no es tuyo para venderlo en un desguace
            app.cerrar(m)
            app.decir(tr('Tienes un taxi en la calle. {situar}. Sube con F y pulsa J para empezar a hacer carreras.').format(situar=(p.situar(x, y, tr('Está')))), True)

    def viajar():
        if p.j.estrellas or p.mision:
            app.son("error")
            app.decir(tr("Ahora mismo ningún taxista quiere llevarte."), True)
            return
        app.cerrar(m)
        menu_viaje(p)
    m = _menu_lugar(p, l, [Opcion(tr("Que te lleven a otro lugar"), viajar,
                                  ayuda=tr("Eliges el destino y el taxi te lleva. El precio depende de la distancia, y pasa el tiempo del viaje. No te llevan si te busca la policía ni durante una misión.")),
                           Opcion(tr('Alquilar un taxi para trabajar de taxista: {precio} euros').format(precio=(p.precio('alquiler_taxi', 40))), alquilar,
                                  ayuda=tr("Te dejan un taxi aparcado en la calle. Súbete con F y pulsa J para empezar a hacer carreras y cobrar por cada una."))])


def _carrera(p, l):
    app = p.app
    if not p.j.veh:
        app.decir(tr('{nombre}. Ven con un vehículo si quieres correr.').format(nombre=(l.nombre)), True)
        return

    def correr(c):
        def f():
            app.cerrar(m)
            p.empezar_carrera(c)
        return f
    ops = [Opcion(tr('{nombre}: premio de {premio} euros, {tiempo} segundos').format(nombre=(c['nombre']), premio=(c['premio']), tiempo=(c['tiempo'])) + (tr(", ya ganada") if c["id"] in p.j.stats["carreras"] else ""), correr(c),
                  ayuda=tr("Empieza al momento: pasa por los puntos de control antes de que se acabe el tiempo. La primera vez que la ganas cobras el premio entero; las siguientes, un tercio."))
           for c in p.datos["carreras"] if c.get("mapa", "puerto_bravo") == p.mundo.id and c.get("tipo") != "aire"]      # las aéreas, en los campos (escuelas.py)
    m = _menu_lugar(p, l, ops or [Opcion(tr("Hoy no hay carreras"), ayuda=tr("En esta localidad no se corre ninguna carrera."))])


def _periodico(p, l):
    if p.pe_activo():                                             # el Diario de Puerto Bravo de cada mañana y la redacción (periodico.py, 1.8.3)
        return __import__("juego.menus_mundo_cuenta", fromlist=["x"]).menu_quiosco(p, l, _portada_txt(p, l), _portada)
    if p.truco("noticias_mundo"):                                 # con el truco, el periódico de hoy con lo que pasa en tu partida (trucos_mundo.py)
        return __import__("juego.trucos_mundo", fromlist=["x"]).menu_periodico(p, l, _portada)
    _portada(p, l)


def _portada(p, l):
    p.app.decir(_portada_txt(p, l), True)


def _portada_txt(p, l):
    n = len(p.completadas)
    titulares = [tr("Hoy en El Faro: el Ayuntamiento promete arreglar el reloj de la plaza por decimoquinta vez."),
                 tr("Hoy en El Faro: suben los robos de coches en el Barrio Viejo."),
                 tr("Hoy en El Faro: tiroteo en el puerto, la policía no encuentra testigos."),
                 tr("Hoy en El Faro: ¿quién paga a Los Calaveras? Una investigación de Marta Salgado."),
                 tr("Hoy en El Faro: el empresario Octavio Belmonte niega cualquier relación con el crimen organizado."),
                 tr("Hoy en El Faro: atraco millonario en el Casino Belmonte."),
                 tr("Hoy en El Faro: el comisario Varela, detenido. Las grabaciones que hunden a Belmonte."),
                 tr("Hoy en El Faro: Puerto Bravo respira. Belmonte, a disposición judicial.")]
    deportes = p.est_titular() if hasattr(p, "est_titular") else ""          # el Atlético Bravo (estadio.py)
    from . import desapariciones_noticias
    desapariciones = desapariciones_noticias.titulares(p, 2)
    return f"{l.nombre}. {titulares[min(len(titulares) - 1, n * len(titulares) // 21)]}" + (" " + deportes if deportes else "") + (" " + desapariciones[0] if desapariciones else "")


def _bar(p, l):
    app = p.app
    j = p.j

    def beber():
        if p.pagar(p.precio("cana_tapa", 4)):
            p.ha_bebido(50)
            j.salud = min(j.salud_max, j.salud + 10)
            p.son("comer", cat="interfaz")
            app.decir(tr('Una caña y una tapa. Salud {int}.').format(int=(int(j.salud))), True)

    def hablar():
        app.decir(tr("Encarna: ") + p.objetivo_txt(sugerir=True), True)
    from . import loteria
    ops = [Opcion(tr('Tomar una caña con tapa: {precio} euros').format(precio=(p.precio('cana_tapa', 4))), beber, ayuda=tr("Recuperas diez de salud y, con la vida realista, se te quita casi toda la sed."))] + opcion_pedir_carta(p, l) + [
           Opcion(tr("Hablar con Encarna"), hablar, ayuda=tr("Encarna te dice qué tienes que hacer ahora o por dónde deberías pasarte.")), loteria.opcion_en_local(p, l)]
    if p.modo_adulto():
        ops.insert(1, Opcion(tr('Tomar una copa: {precio} euros').format(precio=(p.precio('copa_bar', 6))), lambda: p.consumir("alcohol", de_inventario=False) if p.pagar(p.precio("copa_bar", 6)) else None, ayuda=tr("Alcohol: sube el ánimo, pero caminas torcido y apuntas peor.")))
    _menu_lugar(p, l, ops)


# ========================================================================== casino
def _casino(p, l):
    app = p.app
    from . import menus_extra as mx
    _menu_lugar(p, l, [Opcion(tr("Máquina tragaperras"), lambda: _tragaperras(p), ayuda=tr("Apuestas 5, 25 o 100 euros por tirada. Tres símbolos iguales multiplican la apuesta, más cuanto mejor es el símbolo, y dos iguales la doblan.")),
                       Opcion(tr("Mesa de blackjack"), lambda: _blackjack(p), ayuda=tr("Apuestas 20, 100 o 500 euros y juegas contra la banca a acercarte a 21 sin pasarte.")),
                       Opcion(tr("Ruleta"), lambda: mx.ruleta(p), ayuda=tr("Apuestas al rojo o al negro, a par o impar, a una docena o a un solo número. Con el cero pierdes."))])


def _tragaperras(p):
    app = p.app
    simbolos = ["cereza", "limón", "campana", "herradura", "siete"]
    premios = {"cereza": 5, "limón": 8, "campana": 15, "herradura": 30, "siete": 100}

    def tirar(apuesta):
        def f():
            if not p.pagar(apuesta):
                return
            r = [random.choices(simbolos, weights=[30, 26, 20, 14, 10])[0] for _ in range(3)]
            p.son("lugar_casino", cat="interfaz", vol=0.5)
            txt = ", ".join(r) + ". "
            from . import trucos_juegos
            practica = trucos_juegos.resultado(p, "tragaperras", len(set(r)) < 3, apuesta)
            if r[0] == r[1] == r[2]:
                g = apuesta * premios[r[0]]
                p.dar_dinero(g)
                txt += tr('¡Premio! Ganas {g} euros.').format(g=(g))
            elif r[0] == r[1] or r[1] == r[2] or r[0] == r[2]:
                g = apuesta * 2
                p.dar_dinero(g)
                txt += tr('Pareja. Ganas {g} euros.').format(g=(g))
            else:
                txt += practica or tr("Nada.")
            app.decir(txt + tr(' Tienes {dinero} euros.').format(dinero=(p.j.dinero)), True)
        return f
    app.abrir(Menu(app, tr("Tragaperras. Elige la apuesta"), [Opcion(tr('Tirar por {a} euros').format(a=(a)), tirar(a),
                                                                ayuda=tr("Pagas la tirada y salen tres símbolos. Tres iguales dan de 5 a 100 veces la apuesta, según el símbolo; el mejor es el siete. Dos iguales dan el doble. Si no, pierdes la apuesta.")) for a in (5, 25, 100)]))


def _blackjack(p):
    app = p.app
    e = {"fase": "apuesta", "apuesta": 0, "yo": [], "banca": []}
    nombres = {1: "as", 11: "jota", 12: "reina", 13: "rey"}

    def carta():
        return random.randint(1, 13)

    def nom(c):
        return nombres.get(c, str(c))

    def total(mano):
        t = sum(min(c, 10) for c in mano)
        if 1 in mano and t + 10 <= 21:
            t += 10
        return t

    def fin(resultado):
        if e["fase"] != "juego":
            return
        a = e["apuesta"]
        from . import trucos_juegos
        practica = trucos_juegos.resultado(p, "blackjack", None if resultado == "empate" else resultado in ("gana", "blackjack"), a)
        tb = total(e["banca"])
        txt = tr('La banca tiene {join}: {tb}. ').format(join=(', '.join(nom(c) for c in e['banca'])), tb=(tb))
        if resultado == "gana":
            p.dar_dinero(a * 2)
            txt += tr('¡Ganas {a} euros!').format(a=(a))
        elif resultado == "blackjack":
            p.dar_dinero(int(a * 2.5))
            txt += tr('¡Blackjack! Ganas {int} euros.').format(int=(int(a * 1.5)))
        elif resultado == "empate":
            p.j.dinero += a
            txt += tr("Empate. Recuperas la apuesta.")
        else:
            txt += practica or tr('Pierdes {a} euros.').format(a=(a))
        e["fase"] = "apuesta"
        m.i = 0
        m.refrescar(False)
        app.decir(txt + tr(' Tienes {dinero} euros.').format(dinero=(p.j.dinero)), True)

    def plantarse():
        while total(e["banca"]) < 17:
            e["banca"].append(carta())
        ty, tb = total(e["yo"]), total(e["banca"])
        fin("gana" if tb > 21 or ty > tb else "empate" if ty == tb else "pierde")

    def pedir():
        e["yo"].append(carta())
        t = total(e["yo"])
        if t > 21:
            app.decir(tr('Sacas {nom}: {t}. Te pasas.').format(nom=(nom(e['yo'][-1])), t=(t)), True)
            fin("pierde")
        elif t == 21:
            plantarse()
        else:
            app.decir(tr('Sacas {nom}. Tienes {t}.').format(nom=(nom(e['yo'][-1])), t=(t)), True)

    def apostar(a):
        def f():
            if not p.pagar(a):
                return
            e.update(fase="juego", apuesta=a, yo=[carta(), carta()], banca=[carta(), carta()])
            if total(e["yo"]) == 21:
                fin("blackjack" if total(e["banca"]) != 21 else "empate")
                return
            m.i = 0
            m.refrescar(False)
            app.decir(tr('Tienes {nom} y {nom2}: {total}. La banca enseña {nom3}. Pedir carta.').format(nom=(nom(e['yo'][0])), nom2=(nom(e['yo'][1])), total=(total(e['yo'])), nom3=(nom(e['banca'][0]))), True)
        return f

    def ops():
        if e["fase"] == "apuesta":
            return [Opcion(tr('Apostar {a} euros').format(a=(a)), apostar(a),
                           ayuda=tr("Pagas la apuesta y os reparten dos cartas a ti y dos a la banca. Si ganas, te llevas otro tanto; con un blackjack de salida, una vez y media; si empatas, recuperas la apuesta.")) for a in (20, 100, 500)]
        return [Opcion(tr("Pedir carta"), pedir, ayuda=tr("Te dan otra carta. Si pasas de 21, pierdes; si llegas justo a 21, te plantas solo.")),
                Opcion(tr("Plantarse"), plantarse, ayuda=tr("Te quedas con lo que tienes. La banca saca cartas hasta llegar a 17 o más, y gana quien se acerque más a 21 sin pasarse.")),
                Opcion(lambda: tr('Tu mano: {join}: {total}. La banca enseña {nom}').format(join=(', '.join(nom(c) for c in e['yo'])), total=(total(e['yo'])), nom=(nom(e['banca'][0]))),
                       ayuda=tr("Tus cartas, lo que suman y la carta que enseña la banca. Intro lo vuelve a leer."))]
    from . import trucos_juegos
    m = Menu(app, tr("Blackjack. Gana quien se acerque más a 21 sin pasarse"), ops,
             al_cerrar=lambda: trucos_juegos.abandono_menu(p, "blackjack", lambda: e.update(fase="apuesta"),
                                                         lambda: e["fase"] == "juego", lambda: e["apuesta"]))
    app.abrir(m)


def _pl():
    """Łatka działa tylko przy języku polskim: po hiszpańsku i angielsku gra zostaje jak u autora."""
    try:
        from .i18n import actual
        return actual() == "pl"
    except Exception:  # noqa: BLE001
        return False
