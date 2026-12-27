"""La página web de la administración remota: sus archivos y sus textos, en el idioma del servidor.

La página es un solo documento (web/admin.html) con su estilo y su código aparte, sin nada en línea y sin pedir nada a
ningún otro sitio. Los textos están todos aquí, con tr(), y no en el HTML ni en el JavaScript: así entran en los
catálogos como los demás del servidor. En el HTML van como {{clave}}; el JavaScript los recibe en /textos.json y rellena
los huecos, que van entre llaves.
"""
import html
import json
import os

from . import idioma
from .idioma import tr

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
DE_DERECHA = ("ar", "he")


def textos():
    return {
        # --- lo que hay siempre
        "titulo": tr("Administración del servidor de Puerto Bravo"), "titulo_de": tr("Administración de {nombre}"), "saltar": tr("Saltar al contenido"),
        "sin_guiones": tr("Esta página necesita JavaScript. No usa nada de fuera: solo lo que le da este servidor."),
        "sin_cargar": tr("La página no ha terminado de cargarse. Vuelve a cargarla; si sigue igual, mira si el servidor está en marcha."),
        "apartados": tr("Apartados"), "ap_estado": tr("Estado"), "ap_jugadores": tr("Jugadores"), "ap_cuentas": tr("Cuentas"),
        "ap_invitaciones": tr("Invitaciones"), "ap_calle": tr("Calle y temporada"), "ap_registro": tr("Registro y órdenes"),
        "ap_copias": tr("Copias de seguridad"), "ap_opciones": tr("Opciones"), "ap_auditoria": tr("Auditoría"), "ap_sesion": tr("Sesión y clave"),
        "cancelar": tr("Cancelar"), "hecho": tr("Hecho."), "si": tr("sí"), "no": tr("no"), "error": tr("Error: {texto}."),
        "falta": tr("Falta rellenar: {campo}."), "no_vale": tr("Este valor no vale: {campo}."),
        # --- entrar y la sesión
        "entrar": tr("Entrar"), "clave": tr("Clave de administración"), "b_entrar": tr("Entrar"),
        "entrar_ayuda": tr("Es la clave que se puso para la administración remota, no la contraseña de entrada de los jugadores. "
                           "Tras varios fallos seguidos hay que esperar un rato."),
        "dentro_ya": tr("Has entrado. Llevas el servidor {nombre}."), "has_salido": tr("Has salido."),
        "caduca_pronto": tr("La sesión se va a cerrar en menos de dos minutos porque no has hecho nada, o porque ha llegado a su tope de horas. "
                            "Para seguir, pulsa Seguir conectado."),
        "seguir": tr("Seguir conectado"), "b_salir": tr("Cerrar la sesión"), "cambiar_clave": tr("Cambiar la clave"),
        "nueva_ayuda": tr("Al menos doce letras. Mejor una frase larga que una palabra rara. Las demás sesiones abiertas se cierran."),
        "clave_actual": tr("Clave actual"), "clave_nueva": tr("Clave nueva"), "clave_otra": tr("Clave nueva, otra vez"), "b_clave": tr("Cambiar la clave"),
        "no_iguales": tr("Las dos claves nuevas no son iguales."),
        "sin_red": tr("No hay conexión con el servidor. Puede que se esté reiniciando: se sigue intentando solo."), "con_red": tr("Hay conexión otra vez."),
        # --- el estado
        "solo": tr("Poner al día solo"), "solo_ayuda": tr("Con la casilla quitada, lo que se ve no cambia hasta que pulses Poner al día."),
        "refrescar": tr("Poner al día"), "al_dia": tr("Al día."), "para_todos": tr("Para todos los jugadores"), "en_marcha": tr("Parar y reiniciar"),
        "marcha_ayuda": tr("Al reiniciar, los jugadores esperan y vuelven a entrar solos, y esta página pide la clave otra vez. Si lo paras, no se puede "
                           "arrancar desde aquí: hay que hacerlo en su equipo, salvo que allí algo lo arranque solo, como Docker."),
        "b_aviso": tr("Anuncio a todos"), "b_mensaje": tr("Mensaje del día"), "b_guardar": tr("Guardar ahora"), "b_reiniciar": tr("Reiniciar"),
        "b_apagar": tr("Parar el servidor"), "d_nombre": tr("Nombre"), "d_marcha": tr("En marcha desde hace"), "parando": tr("se está parando"),
        "d_jugadores": tr("Jugadores dentro"), "de_tantos": tr("{n} de {tope}"), "sin_limite": tr("{n}, sin límite"),
        "d_personajes": tr("Personajes que lleva el servidor"), "d_puerto": tr("Puerto del juego"), "d_cifrado": tr("Conexión del juego"),
        "cifrado_si": tr("cifrada"), "cifrado_no": tr("sin cifrar"), "d_huella": tr("Huella del certificado"), "ninguna": tr("ninguna"),
        "d_mundo": tr("Mundo"), "mundo": tr("versión {v}, {n} localidades"), "d_entrada": tr("Quién puede crear un personaje"),
        "entrada_abierta": tr("cualquiera que tenga la dirección"), "entrada_clave": tr("quien sepa la contraseña de entrada"),
        "entrada_invitacion": tr("quien tenga un código de invitación"),
        "dias": tr("{d} días y {h} horas"), "horas": tr("{h} horas y {m} minutos"), "n_minutos": tr("{m} minutos"),
        "texto": tr("Texto"), "b_decir": tr("Decirlo"), "aviso_texto": tr("Lo oirán todos los que están dentro ahora mismo."), "b_cambiar": tr("Cambiarlo"),
        "mensaje_texto": tr("Lo oye cada jugador al entrar, y ahora los que están dentro. Vacío, ninguno."),
        "reiniciar_texto": tr("Avisa a los jugadores, lo guarda todo, para el servidor y lo vuelve a arrancar."), "segundos": tr("Segundos de aviso"),
        "segundos_ayuda": tr("De 0 a 600. Vacío, los que diga la opción parada_aviso."),
        "apagar_texto": tr("Avisa a los jugadores, lo guarda todo y para el servidor. Desde aquí no lo podrás volver a arrancar."),
        # --- jugadores y cuentas
        "jugadores_dentro": tr("Jugadores que están dentro"), "nadie": tr("No hay ningún jugador dentro."), "nombre": tr("Nombre"), "donde": tr("Dónde"),
        "administra": tr("Administra"), "juego": tr("Juego"), "que_hacer": tr("Qué hacer"), "sin_situar": tr("sin situar todavía"),
        "otra_version": tr("con datos de otra versión"), "b_mensaje_a": tr("Mensaje"), "b_expulsar": tr("Expulsar"), "b_vetar": tr("Vetar"),
        "b_perdonar": tr("Perdonar el veto"), "b_renombrar": tr("Cambiar el nombre"), "b_admin": tr("Hacer administrador"),
        "b_no_admin": tr("Quitar la administración"), "b_borrar": tr("Borrar"), "mensaje_para": tr("Mensaje para {nombre}"),
        "mensaje_a_texto": tr("Solo lo oirá ese jugador."), "expulsar_a": tr("Expulsar a {nombre}"),
        "expulsar_texto": tr("Se le saca del servidor, pero puede volver a entrar."), "motivo": tr("Motivo, si se le quiere decir"),
        "vetar_a": tr("Vetar a {nombre}"), "vetar_texto": tr("No podrá volver a entrar hasta que se le perdone el veto. Si está dentro, se le saca ahora."),
        "renombrar_a": tr("Cambiar el nombre a {nombre}"), "renombrar_texto": tr("No pierde nada. Si está dentro, tiene que volver a entrar."),
        "nombre_nuevo": tr("Nombre nuevo"),
        "admin_texto": tr("Podrá dar órdenes al servidor desde el chat del juego: expulsar, vetar, avisar, crear invitaciones y apagarlo."),
        "no_admin_texto": tr("Dejará de poder dar órdenes al servidor."), "borrar_a": tr("Borrar la cuenta de {nombre}"),
        "borrar_texto": tr("Se borra con su personaje, sus casas y negocios y su sitio en la banda. No se puede deshacer. Si vuelve a entrar, empezará de cero: "
                           "para que no vuelva, hay que vetarla."),
        "cuentas_todas": tr("Cuentas del servidor"), "buscar_cuenta": tr("Buscar una cuenta por su nombre"), "sin_cuentas": tr("Todavía no hay ninguna cuenta."),
        "ninguna_cuenta": tr("Ninguna cuenta lleva eso en el nombre."), "situacion": tr("Situación"), "vista": tr("Vista por última vez"),
        "dentro": tr("dentro ahora"), "es_admin": tr("administra"), "vetada": tr("vetada"), "normal": tr("normal"), "nunca": tr("nunca"),
        "invitaciones_ayuda": tr("Cada código vale para crear un solo personaje. Hacen falta cuando la entrada del servidor es por invitación."),
        "b_invitar": tr("Crear una invitación"), "sin_invitaciones": tr("No hay ninguna invitación."), "codigo": tr("Código"), "libre": tr("libre"),
        "usada_por": tr("usada por {nombre}"), "b_anular": tr("Anular"),
        # --- la calle
        "sucesos": tr("Sucesos de temporada que se pueden lanzar"), "minutos": tr("Minutos"), "b_lanzar": tr("Lanzar ahora"), "b_programar": tr("Programar"),
        "lanzar_a": tr("Lanzar {nombre}"), "lanzar_texto": tr("Lo anuncia una radio pirata a todos y tiene efecto de verdad."),
        "programar_a": tr("Programar {nombre}"), "programar_texto": tr("Empezará la próxima vez que el reloj del servidor marque esa hora."), "hora": tr("Hora"),
        "b_terminar": tr("Terminar el suceso en marcha"), "terminar_texto": tr("Se acaba ya, y se anuncia a todos cómo ha ido."),
        "b_boletin": tr("Leer el boletín ahora"), "b_notas": tr("Borrar todas las notas"),
        "notas_texto": tr("Se quitan todas las notas de los jugadores. No se puede deshacer."), "notas": tr("Notas de los jugadores"),
        "sin_notas": tr("No hay ninguna nota de los jugadores."), "de_quien": tr("De quién"), "que_dice": tr("Qué dice"), "valoracion": tr("Valoración"),
        "precios": tr("Precios del mercado negro"), "de_lo_normal": tr("Tanto por ciento de lo normal"), "ventas": tr("Ventas desde el último boletín"),
        "b_precio": tr("Cambiar el precio"), "precio_de": tr("Precio de {nombre}"),
        "precio_texto": tr("100 es el precio de siempre. Se queda entre los límites de los datos del juego."),
        # --- el registro
        "orden": tr("Orden para el servidor"), "orden_ayuda": tr("Las mismas de la consola. La orden ayuda las dice todas, y la respuesta sale arriba."),
        "b_orden": tr("Enviar la orden"), "escribe_orden": tr("Escribe antes una orden."), "lineas": tr("Lo que va diciendo el servidor, lo más nuevo primero"),
        # --- las copias
        "copias_ayuda": tr("Se guardan en el equipo del servidor. No se descargan desde aquí, porque llevan dentro la llave de su certificado."),
        "b_copia": tr("Hacer una copia ahora"), "sin_copias": tr("No hay ninguna copia de seguridad."), "copias_lista": tr("Copias, la más nueva primero"),
        "fecha": tr("Fecha"), "tamano": tr("Tamaño"), "kb": tr("{n} KB"), "automatica": tr("automática"), "b_restaurar": tr("Restaurar"),
        "restaurar_de": tr("Restaurar {nombre}"),
        "restaurar_texto": tr("El servidor avisa a los jugadores, se para, cambia sus datos por los de esa copia y vuelve a arrancar solo. Lo que hay ahora se "
                              "guarda antes en otra copia."),
        "con_conf": tr("Restaurar también la configuración que va en la copia"),
        # --- las opciones
        "opciones_ayuda": tr("Todas las del servidor. Nada cambia hasta que pulses Guardar los cambios; lo que se puede se aplica al momento."),
        "op_grupo": tr("Grupo de opciones"), "op_buscar": tr("Buscar una opción en todos los grupos"), "encontradas": tr("Opciones encontradas: {n}"),
        "b_op_guardar": tr("Guardar los cambios"), "b_op_serie": tr("Poner las de serie de este grupo"), "b_op_dejar": tr("Dejarlo como estaba"),
        "nada_sin_guardar": tr("No hay cambios sin guardar."), "sin_guardar": tr("Cambios sin guardar, {n}: {cuales}."),
        "de_serie": tr("De serie: {valor}."), "vacio": tr("vacío"), "secreto_puesto": tr("Hay una puesta, que no se enseña. Déjalo vacío para no cambiarla."),
        "secreto_vacio": tr("No hay ninguna puesta."), "quitar_secreto": tr("Quitar: {nombre}"),
        "pide_reinicio": tr("Necesita reiniciar el servidor."), "espera_reinicio": tr("Este valor espera a que se reinicie el servidor; ahora se usa {valor}."),
        "delicadas": tr("Opciones delicadas"),
        "delicadas_texto": tr("Con estas opciones te puedes quedar fuera, o dejar fuera a los jugadores: {cuales}. ¿Las guardas?"),
        "dejado": tr("Todo como estaba."), "puestos_serie": tr("Puestos los valores de serie de {nombre}. Falta guardar los cambios."),
        # --- la auditoría
        "auditoria_ayuda": tr("Quién ha cambiado algo en el servidor, y cuándo: desde la consola, el juego, el panel o esta página. Sin claves."),
        "auditoria_lista": tr("Lo último que se ha hecho, lo más nuevo primero"), "quien": tr("Quién"), "que": tr("Qué"), "sobre": tr("Sobre qué"),
    }


def texto_error(codigo):
    """Lo que se le dice a quien pide algo que no se atiende."""
    return {
        "clave": tr("Esa clave no es."),
        "caducada": tr("La sesión ha caducado. Vuelve a poner la clave."),
        "sin_sesion": tr("No hay ninguna sesión abierta. Pon la clave."),
        "sena": tr("La petición no lleva la seña de tu sesión. Vuelve a cargar la página."),
        "otra_pagina": tr("La petición viene de otra página y no se atiende."),
        "permiso": tr("La administración remota de este servidor no permite hacer eso: lo decide la opción remota_permisos."),
        "ritmo": tr("Demasiadas peticiones seguidas. Espera un poco."),
        "ocupado": tr("Hay demasiada gente intentando entrar a la vez. Prueba dentro de un momento."),
        "grande": tr("La petición es demasiado grande."),
        "no_hay": tr("Aquí no hay nada."),
        "metodo": tr("Eso no se pide así."),
        "fallo": tr("Algo ha fallado en el servidor. Queda apuntado en su registro."),
    }.get(codigo, tr("El servidor no entiende la petición."))


_hechos = {}


def _leer(nombre):
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as f:
        return f.read()


def _hacer(camino):
    if camino == "/admin.css":
        return _leer("admin.css").encode("utf-8"), "text/css; charset=utf-8"
    if camino == "/admin.js":
        return _leer("admin.js").encode("utf-8"), "text/javascript; charset=utf-8"
    if camino == "/textos.json":
        return json.dumps(textos(), ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8"
    pagina = _leer("admin.html")
    cod = idioma.actual()
    for clave, texto in dict(textos(), _idioma=cod, _sentido="rtl" if cod in DE_DERECHA else "ltr").items():
        pagina = pagina.replace("{{%s}}" % clave, html.escape(texto))
    return pagina.encode("utf-8"), "text/html; charset=utf-8"


def archivo(camino):
    """(contenido, tipo) de uno de los archivos de la página, o None. Solo existen estos caminos: ninguno sale de lo que
    escriba quien pide."""
    if camino == "/favicon.ico":
        return b"", ""
    if camino not in ("/", "/admin.css", "/admin.js", "/textos.json"):
        return None
    if camino not in _hechos:
        _hechos[camino] = _hacer(camino)
    return _hechos[camino]
