"""Las opciones del servidor, descritas una sola vez.

De esta descripción salen cuatro cosas, para que nunca se desajusten entre sí:

- los valores de serie con los que arranca el servidor (``valores_de_serie``);
- el ejemplo de ``servidor.conf`` y el archivo que se guarda desde el panel (``texto_conf``, ``guardar``);
- la comprobación de lo que escribe quien administra, con mensajes claros (``validar``, ``leer``);
- la interfaz del panel y el apartado de opciones de la documentación (``html_opciones``).

Solo usa la biblioteca de serie: el servidor tiene que poder funcionar con Python y nada más.
"""
import html
import os
import textwrap

from . import idioma
from .contenido import ALIAS_MODO, ALIAS_PERFIL, CAPACIDADES, CON_COMUN, matriz_de
from .idioma import es, tr

TEXTO, SECRETO, ENTERO, ELECCION, SINO = "texto", "secreto", "entero", "eleccion", "sino"

SECCIONES = (
    ("general", tr("General"), tr("Cómo se llama el servidor, qué se le dice a quien entra y cuánta gente cabe.")),
    ("red", tr("Red y cifrado"), tr("Por dónde escucha el servidor y cómo protege la conexión.")),
    ("acceso", tr("Acceso y administración"), tr("Quién puede entrar, quién manda y a quién no se deja pasar.")),
    ("versiones", tr("Versiones del juego"), tr("Qué versiones del juego pueden jugar juntas en este servidor.")),
    ("datos", tr("Datos y copias de seguridad"), tr("Dónde se guarda todo, cada cuánto y cuántas copias se conservan.")),
    ("combate", tr("Combate entre jugadores"), tr("Las reglas de las peleas, los atracos y las recompensas.")),
    ("mundo", tr("Mundo vivo"), tr("El tráfico, la gente de la calle, la policía y los personajes que lleva el servidor.")),
    ("economia", tr("Economía y vehículos"), tr("El dinero que reconoce el servidor y los vehículos que se dejan en la calle.")),
    ("negocios", tr("Casas y negocios"), tr("Venderlos, perderlos por no entrar y que nadie se quede con todos los negocios.")),
    ("bandas", tr("Bandas y territorios"), tr("Lo que cuesta fundar una banda, reclamar un barrio y declarar una guerra.")),
    ("rol", tr("Rol y convivencia"), tr("Los canales de chat para interpretar a tu personaje y lo que se oye de los demás jugadores.")),
    ("vida", tr("Vida honrada"), tr("Los contratos fijos con su nómina, el trato de las tiendas según el prestigio de cada jugador y los mecánicos entre jugadores.")),
    ("ciudad", tr("La ciudad"), tr("La liga del Atlético Bravo con sus apuestas, y quedar a salvo en las escenas por partes.")),
    ("social", tr("Calle, mercado y temporada"), tr("Las notas y los ecos que dejan los jugadores, la lonja de encargos, el boletín económico y los sucesos de temporada.")),
    ("contenido", tr("Contenido en línea"), tr("Qué se juega en línea de lo que hay sin conexión: un perfil entero o, a medida, la vida, los oficios, "
                                               "los negocios, la clientela, la pesca, los delitos y las historias.")),
    ("contenido_mas", tr("Contenido en línea: más"), tr("Con el perfil a medida, el azar, la ciudad, las fiestas, las reglas del mundo, la banda, las épocas, "
                                                       "los vehículos a fondo y las heridas.")),
    ("liquidacion", tr("Liquidación y escenas privadas"), tr("Los topes del dinero de lo privado, la auditoría, las anomalías y las escenas privadas.")),
)

SI_NO = (("si", "sí"), ("no", "no"))
_VERDADERO = ("si", "sí", "1", "true", "yes", "s", "verdadero")
_FALSO = ("no", "0", "false", "n", "falso")


class Opcion:
    """Una opción: su nombre en servidor.conf, dónde va en el panel, qué es y entre qué valores puede estar."""

    __slots__ = ("clave", "seccion", "etiqueta", "ayuda", "tipo", "defecto", "minimo", "maximo", "valores", "reinicio", "largo")

    def __init__(self, clave, seccion, etiqueta, ayuda, tipo, defecto, minimo=None, maximo=None, valores=(), reinicio=False, largo=200):
        self.clave, self.seccion, self.etiqueta, self.ayuda, self.tipo, self.defecto = clave, seccion, etiqueta, ayuda, tipo, defecto
        self.minimo, self.maximo, self.valores, self.reinicio, self.largo = minimo, maximo, tuple(valores), reinicio, largo

    def permitidos(self):
        """Los valores que se pueden escribir, tal como van en el archivo."""
        if self.tipo == SINO:
            return ("si", "no")
        return tuple(v for v, _ in self.valores)

    def descripcion_valores(self):
        """En una frase, qué se puede poner. Sirve para el archivo, para la ayuda del panel y para la documentación."""
        if self.tipo == SINO:
            return tr("Valores: si o no.")
        if self.tipo == ELECCION:
            return tr("Valores: %s.") % "; ".join("%s (%s)" % (v, d) for v, d in self.valores)
        if self.tipo == ENTERO:
            return tr("Un número entero entre %d y %d.") % (self.minimo, self.maximo)
        if self.tipo == SECRETO:
            return tr("Un texto de hasta %d letras. Se guarda tal cual en el archivo: no lo enseñes.") % self.largo
        return tr("Un texto de hasta %d letras.") % self.largo


def _o(*a, **k):
    return Opcion(*a, **k)


OPCIONES = (
    # ------------------------------------------------------------------ general
    _o("nombre", "general", tr("Nombre del servidor"),
       tr("El nombre con el que los jugadores ven tu servidor en su lista."), TEXTO, es("Servidor de Puerto Bravo"), largo=60),
    _o("bienvenida", "general", tr("Bienvenida"),
       tr("Lo que se le dice a cada jugador nada más entrar."), TEXTO, es("Bienvenido. Juega limpio."), largo=300),
    _o("mensaje_dia", "general", tr("Mensaje del día"),
       tr("Un aviso que oye cada jugador al entrar, después de la bienvenida: una quedada, una norma nueva. Vacío, ninguno. "
       "Se puede cambiar con el servidor en marcha."), TEXTO, "", largo=300),
    _o("max_jugadores", "general", tr("Máximo de jugadores a la vez"),
       tr("Cuántos jugadores pueden estar dentro a la vez. Con 0 no hay límite. Los administradores entran aunque esté lleno. "
       "Los personajes que lleva el servidor no cuentan."), ENTERO, 32, 0, 100000),
    _o("adultos", "general", tr("Contenido para adultos"),
       tr("Con no, quien entra juega sin el contenido para adultos aunque lo tenga activado en su juego."), SINO, "no"),
    _o("parada_aviso", "general", tr("Segundos de aviso antes de reiniciar por actualización o mantenimiento"),
       tr("Cuando el servidor se va a parar para actualizarlo o por mantenimiento (las órdenes actualizar y reiniciar, o la "
       "actualización del juego en Windows), avisa a los jugadores con esta cuenta atrás antes de cerrarse. Con 0 se cierra "
       "enseguida. Los juegos esperan y vuelven a entrar solos cuando el servidor vuelve."), ENTERO, 20, 0, 120),
    _o("parada_espera", "general", tr("Guardado final: segundos que se espera al parar"),
       tr("Al pararse, el servidor pide a cada juego que guarde su personaje y espera hasta estos segundos a que llegue. "
       "Si todos guardan antes, no espera más."), ENTERO, 6, 0, 30),
    _o("idioma", "general", tr("Idioma del servidor"),
       tr("En qué idioma escribe el servidor lo que lee quien lo administra: la consola, el registro, la ayuda de las órdenes y "
          "los comentarios de servidor.conf. Lo que oyen los jugadores no cambia: el servidor se lo manda en español y el juego de "
          "cada uno lo dice en el suyo, así que en un mismo servidor puede jugar gente de idiomas distintos. Si el servidor va "
          "dentro del panel, habla el idioma del juego."),
       ELECCION, "auto", valores=(("auto", tr("el del sistema: si está en español, español; si no, inglés, o el del sistema si hay "
                                             "traducción a él")),) + tuple(idioma.disponibles().items()), reinicio=True),
    # ---------------------------------------------------------------------- red
    _o("puerto", "red", tr("Puerto"),
       tr("El puerto en el que escucha el servidor. Es el que hay que abrir en el router para que entren desde fuera de casa. "
       "Con 0, el sistema elige uno libre cada vez, cosa que solo sirve para pruebas."), ENTERO, 47820, 0, 65535, reinicio=True),
    _o("interfaz", "red", tr("Dirección en la que escucha"),
       tr("Con 0.0.0.0 escucha en todas las conexiones del equipo, que es lo normal. Con 127.0.0.1 solo se puede entrar desde este "
       "mismo ordenador. También vale la dirección de una sola de tus conexiones de red."), TEXTO, "0.0.0.0", reinicio=True, largo=60),
    _o("cifrado", "red", tr("Cifrado de la conexión"),
       tr("Con auto, el servidor crea su propio certificado la primera vez que arranca y cifra; no hay que instalar nada."),
       ELECCION, "auto", valores=(("auto", tr("cifra si puede, y casi siempre puede")), ("si", tr("obligatorio: si no puede cifrar, no arranca")),
                                  ("no", tr("nunca cifra"))), reinicio=True),
    _o("certificado", "red", tr("Archivo del certificado"),
       tr("Solo si quieres usar un certificado tuyo: la ruta de su archivo PEM. Vacío, el servidor usa el que crea él mismo en la "
       "carpeta de datos."), TEXTO, "", reinicio=True, largo=260),
    _o("llave", "red", tr("Archivo de la llave del certificado"),
       tr("La ruta del archivo PEM con la llave privada de tu certificado. Vacío si la llave va dentro del propio certificado "
       "o si usas el que crea el servidor."), TEXTO, "", reinicio=True, largo=260),
    _o("conexiones_por_ip", "red", tr("Conexiones a la vez desde una misma dirección"),
       tr("Cuántas conexiones se admiten a la vez desde una misma dirección de red. De serie, 4: así nadie puede llenar el "
       "servidor de conexiones desde un solo sitio, y caben de sobra los de una misma casa. Con 0 no hay límite. Ojo: quienes "
       "juegan desde la misma casa comparten dirección, y detrás de Docker o de un intermediario todos pueden parecer la misma: "
       "ahí súbelo o ponlo a 0."),
       ENTERO, 4, 0, 100000),
    _o("registro_ip", "red", tr("Anotar la dirección de quien se conecta"),
       tr("Con si, el registro anota la dirección de red de cada conexión y el panel la enseña. De serie, no: el servidor "
       "no guarda ningún dato personal."), SINO, "no"),
    # ------------------------------------------------------------------- acceso
    _o("entrada", "acceso", tr("Quién puede crear un personaje"),
       tr("Solo afecta a quien entra por primera vez: quien ya tiene personaje vuelve a entrar siempre."),
       ELECCION, "abierta", valores=(("abierta", tr("cualquiera que tenga la dirección")), ("clave", tr("hay que saber la contraseña de entrada")),
                                     ("invitacion", tr("hace falta un código de un solo uso")))),
    _o("clave", "acceso", tr("Contraseña de entrada"),
       tr("La contraseña que hay que saber para crear un personaje cuando la entrada es con clave."), SECRETO, "", largo=60),
    _o("admins", "acceso", tr("Administradores"),
       tr("Nombres de jugador que administran el servidor, separados por comas. Se suman a los que se nombran con la orden admin. "
       "Un nombre solo vale para la cuenta que ya existía cuando lo pusiste: quien se registre después con ese nombre no administra. "
       "Para una cuenta nueva, usa la orden admin."),
       TEXTO, "", largo=600),
    _o("primer_admin", "acceso", tr("La primera cuenta es administradora"),
       tr("Con si, la primera cuenta que se crea en el servidor es administradora: lo normal es que seas tú."), SINO, "si"),
    _o("vetados", "acceso", tr("Nombres vetados"),
       tr("Nombres de jugador que no pueden entrar, separados por comas. Se suman a las cuentas vetadas con la orden vetar."),
       TEXTO, "", largo=600),
    _o("inactividad_minutos", "acceso", tr("Expulsar por inactividad, en minutos"),
       tr("Minutos sin moverse ni hacer nada tras los que se saca a un jugador, para dejar sitio. Con 0, nunca. "
       "A los administradores no se les saca."), ENTERO, 0, 0, 1440),
    _o("permitir_trucos", "acceso", tr("Qué trucos se pueden usar"),
       tr("Los trucos del juego, para quien los tenga permitidos en sus opciones. Con no, que es lo de serie, ninguno: la sección "
       "Trucos del móvil dice que aquí no hay. Con si, solo los que no dan ventaja sobre los demás ni crean dinero: curarse, "
       "quitarse el hambre y el sueño, reparar y llenar su vehículo, el combustible infinito, ir al momento a un sitio, entrar en "
       "los sitios sin bajarse, los pilotos del GPS para barcos y aviones y elegir qué fija la Q. Con personaje, además los que "
       "solo afectan a su propio personaje: la munición infinita y llenar la munición, no recibir daño, la mochila sin límite, "
       "el vehículo que no se rompe y poner la hora solo para él. Nunca valen los que crean dinero u objetos de la nada, los que "
       "dañan a otros jugadores ni los que cambian el mundo de todos. El dinero sigue siendo cosa del servidor."),
       ELECCION, "no", valores=(("no", tr("ningún truco")), ("si", tr("solo los que no dan ventaja")),
                                ("personaje", tr("también los que solo afectan a tu personaje")))),
    _o("varias_sesiones", "acceso", tr("Permitir dos sesiones con la misma identidad"),
       tr("Solo para pruebas. De serie, no: si alguien entra con su personaje desde otro sitio, la sesión anterior se cierra."), SINO, "no"),
    # ---------------------------------------------------------------- versiones
    _o("comprobar_datos", "versiones", tr("Comprobar los datos del juego de quien entra"),
       tr("Con si, el servidor mira si el mundo que trae el juego de quien entra es el suyo, el de otra versión de verdad o uno "
       "cambiado con mods, y actúa según las opciones siguientes. Con no, no mira nada: entra cualquiera con lo que traiga, "
       "y el servidor no se pone al día con el mundo de las versiones nuevas."), SINO, "si"),
    _o("mundo_distinto", "versiones", tr("Qué hacer con quien trae datos que no se pueden comprobar"),
       tr("Quien juega con mods que cambian el mundo, o con una versión cuyos datos el servidor no puede comprobar. Con una versión "
       "de verdad distinta de la del servidor se entra siempre, pongas lo que pongas aquí."),
       ELECCION, "admitir", valores=(("admitir", tr("entra y juega en lo que tiene en común con el servidor; se le dice qué no coincide, y lo "
                                                  "que afecta a los demás lo decide el servidor con su mundo")),
                                     ("rechazar", tr("no entra: solo se juega con los datos de una versión de verdad")))),
    _o("versiones", "versiones", tr("Versiones que pueden jugar juntas"),
       tr("El servidor trabaja con el mundo de la versión más nueva que ha visto, y a cada juego le habla de lo que su versión "
       "conoce: un arma o un vehículo que no tiene le llegan como el más parecido de los suyos."),
       ELECCION, "compatibles", valores=(("compatibles", tr("pueden jugar juntos quienes tengan versiones distintas del juego, cada uno "
                                                         "con lo que su versión conoce")),
                                         ("iguales", tr("solo entra quien tenga exactamente los mismos datos que el servidor")))),
    _o("version_minima", "versiones", tr("Versión mínima del juego"),
       tr("La versión más antigua del juego con la que se puede entrar, por ejemplo 1.7.0. Vacío, cualquiera."), TEXTO, "", largo=20),
    _o("actualizar_mundo", "versiones", tr("Quién puede traer un mundo nuevo"),
       tr("El mundo del juego (lugares, armas, misiones) no va atado al servidor: se lo trae el juego de quien entra. Un servidor "
       "sin mundo toma el del primero que entra; si ese no viene firmado, lo cambia por el primero firmado que llegue."),
       ELECCION, "firmado", valores=(("firmado", tr("el de una versión más nueva se acepta de cualquiera si lo firma quien publica el juego")),
                                     ("admin", tr("además, sin firma, de un administrador: para servidores con mods")),
                                     ("no", tr("nunca: el servidor se queda con el mundo que tiene")))),
    # -------------------------------------------------------------------- datos
    _o("datos", "datos", tr("Carpeta de datos"),
       tr("La carpeta donde se guarda todo: personajes, bandas, territorios, vehículos, el certificado y las copias de seguridad."),
       TEXTO, "datos_servidor", reinicio=True, largo=260),
    _o("guardado_minutos", "datos", tr("Guardar cada tantos minutos"),
       tr("Cada cuántos minutos se guarda todo en disco. Al parar el servidor se guarda siempre."), ENTERO, 1, 1, 120),
    _o("copia_auto_horas", "datos", tr("Copia de seguridad automática, cada tantas horas"),
       tr("Cada cuántas horas hace el servidor una copia de seguridad en la carpeta copias, dentro de la de datos. Con 0, no hace ninguna."),
       ENTERO, 24, 0, 720),
    _o("copias_guardar", "datos", tr("Copias de seguridad que se conservan"),
       tr("Cuántas copias automáticas se conservan: al hacer una nueva se borran las más antiguas. Las que haces tú a mano con "
       "otro nombre no se tocan."), ENTERO, 7, 1, 365),
    _o("registro_archivo", "datos", tr("Guardar el registro en un archivo"),
       tr("Con si, lo que va diciendo el servidor se escribe también en registro.txt, dentro de la carpeta de datos."), SINO, "no"),
    # ------------------------------------------------------------------ combate
    _o("pvp", "combate", tr("Combate entre jugadores"),
       tr("Con no, los jugadores no pueden herirse, atracarse ni robarse entre sí, tampoco los vehículos que dejan aparcados."), SINO, "si"),
    _o("zonas_seguras", "combate", tr("Zonas seguras"),
       tr("Con si, en hospitales, comisarías, casas y dentro de los locales nadie puede herir a nadie."), SINO, "si"),
    _o("modo_pasivo", "combate", tr("Permitir el modo pasivo"),
       tr("Con si, cada jugador puede ponerse en modo pasivo: ni hiere a otros jugadores ni le hieren."), SINO, "si"),
    _o("proteccion", "combate", tr("Segundos de protección al llegar"),
       tr("Segundos sin poder herir ni ser herido al entrar y al reaparecer."), ENTERO, 20, 0, 600),
    _o("botin", "combate", tr("Botín al tumbar a otro jugador, en tanto por ciento"),
       tr("El tanto por ciento del dinero de bolsillo que pierde quien cae ante otro jugador."), ENTERO, 10, 0, 100),
    _o("botin_max", "combate", tr("Botín máximo"),
       tr("Lo más que se puede perder al caer ante otro jugador, en euros."), ENTERO, 5000, 0, 100000000),
    _o("atraco", "combate", tr("Atraco a otro jugador, en tanto por ciento"),
       tr("El tanto por ciento del dinero de bolsillo que se lleva quien atraca a otro jugador."), ENTERO, 15, 0, 100),
    _o("atraco_max", "combate", tr("Atraco máximo"),
       tr("Lo más que se puede quitar en un atraco a otro jugador, en euros."), ENTERO, 1000, 0, 100000000),
    _o("robo_segundos", "combate", tr("Segundos para atracar un negocio"),
       tr("Los segundos que hay que aguantar en la puerta para vaciar la caja del negocio de otro jugador. Al dueño le salta el aviso."),
       ENTERO, 20, 1, 600),
    _o("recompensa", "combate", tr("Recompensa por tumbar a un inocente"),
       tr("Lo que sube, en euros, la recompensa por la cabeza de quien tumba a quien no se defendía."), ENTERO, 500, 0, 100000000),
    # -------------------------------------------------------------------- mundo
    _o("trafico", "mundo", tr("Tráfico común"),
       tr("Con si, los coches que circulan los lleva el servidor y son los mismos para todos. Con no, cada jugador ve su propio tráfico."),
       SINO, "si"),
    _o("trafico_max", "mundo", tr("Coches por zona con jugadores"),
       tr("Cuántos coches lleva el servidor, como mucho, por cada zona de una localidad en la que hay jugadores. Para unos amigos "
       "que van juntos es el total de coches de la localidad."), ENTERO, 8, 0, 200),
    _o("trafico_total", "mundo", tr("Coches por localidad, como mucho"),
       tr("El tope de coches en una misma localidad cuando hay jugadores repartidos por muchas zonas. Con 0 no hay tope."),
       ENTERO, 60, 0, 5000),
    _o("patrullas", "mundo", tr("Coches patrulla por localidad"),
       tr("Coches patrulla del servidor que rondan por cada localidad con jugadores. Con 0, ninguno."), ENTERO, 1, 0, 50),
    _o("policia", "mundo", tr("Policía común"),
       tr("Con si, la búsqueda, la persecución y la detención las lleva el servidor, y las ve y las oye todo el que esté cerca. "
       "Con no, las lleva el juego de cada jugador."), SINO, "si"),
    _o("peatones", "mundo", tr("Gente de la calle común"),
       tr("Con si, los peatones los lleva el servidor y son los mismos para todos."), SINO, "si"),
    _o("peatones_max", "mundo", tr("Peatones por zona con jugadores"),
       tr("Cuántos peatones lleva el servidor, como mucho, por cada zona de una localidad en la que hay jugadores."), ENTERO, 10, 0, 200),
    _o("peatones_total", "mundo", tr("Peatones por localidad, como mucho"),
       tr("El tope de peatones en una misma localidad cuando hay jugadores repartidos por muchas zonas. Con 0 no hay tope."),
       ENTERO, 80, 0, 5000),
    _o("personajes", "mundo", tr("Personajes que lleva el servidor"),
       tr("Paseantes, rateros, pistoleros, ladrones de coches y atracadores que lleva el servidor y son los mismos para todos. "
       "Salen solo donde hay jugadores. Con 0, ninguno."), ENTERO, 6, 0, 200),
    _o("radio_detalle", "mundo", tr("Metros a los que se sigue a los demás al detalle"),
       tr("A cada jugador se le cuenta diez veces por segundo dónde están los que tiene a menos de esta distancia, y una vez por "
       "segundo por dónde andan los demás de su localidad. Es lo que más red y procesador ahorra en servidores con mucha gente. "
       "Con 0, a todos al detalle y siempre, que solo conviene con poca gente."),
       ENTERO, 150, 0, 100000),
    # ----------------------------------------------------------------- economía
    _o("economia", "economia", tr("El servidor lleva la cuenta del dinero"),
       tr("Con si, el servidor lleva la cuenta del dinero de cada jugador y no da por bueno lo que no puede justificar."), SINO, "si"),
    _o("ganancia_hora", "economia", tr("Ganancia máxima por hora"),
       tr("Lo más que se puede ganar en una hora de reloj con trabajos, ventas, juego y botín de la calle, en euros. Lo que da el "
       "propio servidor no cuenta."), ENTERO, 30000, 0, 1000000000),
    _o("ganancia_acumula", "economia", tr("Horas de ganancia que se pueden acumular"),
       tr("La ganancia por hora que un jugador no usa no se pierde: se le guarda hasta este número de horas, también mientras está "
       "fuera, para que una buena racha quepa entera. Con 1, nunca tiene más margen que el de una hora."), ENTERO, 3, 1, 48),
    _o("encargos_hora", "economia", tr("Encargos repetibles reconocidos por hora, de cada tipo"),
       tr("Los contratos, los combates del gimnasio, los atracos y los encargos de coches que se cumplen de verdad no gastan la "
       "ganancia por hora: el servidor los da por buenos, hasta este número por hora de cada tipo. Con 0 no reconoce ninguno "
       "y todos cuentan contra la ganancia por hora. Ojo: el servidor no ve jugar esos encargos, y hay unos quince tipos. Sin "
       "más tope, un juego trucado podría cobrar cada hora este número por cada tipo y por su paga máxima, cientos de miles "
       "de euros: por eso cuenta además el tope de euros por hora de los encargos repetibles."), ENTERO, 6, 0, 1000),
    _o("encargos_euros_hora", "economia", tr("Euros por hora de encargos repetibles reconocidos, entre todos"),
       tr("Lo más que se da por bueno en una hora de todos los encargos repetibles juntos, en euros, sin gastar la ganancia por "
       "hora. Lo que pase de ahí cuenta contra la ganancia por hora. Con 0 no hay más tope que el de cada tipo."), ENTERO, 60000, 0, 1000000000),
    _o("misiones_hora", "economia", tr("Misiones de la historia pagadas aparte por hora"),
       tr("El servidor no ve jugar las misiones de la historia: su recompensa se da por buena sin gastar la ganancia por hora "
       "hasta este número de misiones por hora, y con al menos un minuto entre una y otra. Las demás cuentan contra la ganancia "
       "por hora. Cada misión se paga una sola vez por cuenta. Con 0, todas cuentan contra la ganancia por hora."), ENTERO, 6, 0, 1000),
    _o("encargo_max", "economia", tr("Paga máxima reconocida por un encargo repetible"),
       tr("Lo más que se da por bueno de la paga de un solo encargo repetible, en euros. Lo que pase de ahí cuenta contra la "
       "ganancia por hora."), ENTERO, 15000, 0, 1000000000),
    _o("saldo_inicial", "economia", tr("Dinero inicial máximo"),
       tr("Lo más con que puede empezar un personaje nuevo, en euros."), ENTERO, 5000, 0, 1000000000),
    _o("venta_mercado", "negocios", tr("Venta al mercado, en tanto por ciento"),
       tr("El tanto por ciento del precio que recupera quien vende su casa o su negocio al mercado."), ENTERO, 70, 0, 100),
    _o("propiedad_dias", "negocios", tr("Días sin entrar para perder las propiedades"),
       tr("Días de verdad sin entrar tras los que las propiedades de un jugador vuelven al mercado. Se le guarda su parte."),
       ENTERO, 30, 1, 3650),
    _o("negocios_max", "negocios", tr("Negocios por jugador"),
       tr("Cuántos negocios puede tener a la vez un mismo jugador, para que nadie se quede con todos. Con 0 no hay tope. "
       "Si alguien tiene más de los que permite el tope, a medianoche vuelven al mercado los últimos que compró, y se le "
       "devuelve lo que pagó por ellos."), ENTERO, 3, 0, 1000),
    _o("compra_forzosa", "negocios", tr("Comprar a la fuerza un negocio ajeno, en tanto por ciento de su precio"),
       tr("Cualquier jugador puede quedarse con el negocio de otro pagándole este tanto por ciento de su precio, aunque no lo "
       "venda. Lo cobra su dueño. No vale con los negocios de tu banda ni de una banda aliada. Con 0 no se puede."), ENTERO, 200, 0, 10000),
    _o("forzosa_dias", "negocios", tr("Días de protección de un negocio recién comprado"),
       tr("Durante estos días de verdad después de comprarlo, nadie puede quedarse a la fuerza con ese negocio."),
       ENTERO, 3, 0, 365),
    _o("vehiculos_horas", "economia", tr("Horas que dura un vehículo en la calle"),
       tr("Horas de verdad que un vehículo dejado en la calle sigue ahí."), ENTERO, 12, 1, 8760),
    _o("vehiculos_por_jugador", "economia", tr("Vehículos aparcados por jugador"),
       tr("Cuántos vehículos puede tener aparcados en la calle cada jugador. Al dejar uno más, desaparece el más antiguo. "
          "Desde la 1.8.4, el servidor guarda las mejoras del taller en cuanto se compran, y al volver a entrar cada jugador recupera su mismo vehículo, "
          "sin copias: antes, al reconectar, quedaba una copia sin mejoras que contaba para este tope y podía hacer desaparecer vehículos de verdad. "
          "Para eso hay que actualizar el servidor y el juego."),
       ENTERO, 3, 1, 100),
    # ------------------------------------------------------------------- bandas
    _o("precio_banda", "bandas", tr("Precio de fundar una banda"), tr("En euros."), ENTERO, 2000, 0, 1000000000),
    _o("banda_miembros_max", "bandas", tr("Miembros que puede tener una banda, como mucho"),
       tr("Contando al jefe. Con 0, sin límite: cada barrio sigue pidiendo gente para sostenerlo."), ENTERO, 0, 0, 1000),
    _o("precio_barrio", "bandas", tr("Precio de reclamar un barrio"), tr("En euros, de la caja de la banda."), ENTERO, 3000, 0, 1000000000),
    _o("renta_barrio", "bandas", tr("Renta diaria de cada barrio"),
       tr("Lo que deja cada barrio en la caja de la banda a medianoche, en euros."), ENTERO, 300, 0, 1000000000),
    _o("precio_guerra", "bandas", tr("Precio de declarar una guerra"), tr("En euros, de la caja de la banda."), ENTERO, 1000, 0, 1000000000),
    _o("guerra_espera", "bandas", tr("Minutos hasta que empieza una guerra"),
       tr("Minutos de verdad entre declarar una guerra y que empiece."), ENTERO, 20, 1, 10080),
    _o("guerra_dura", "bandas", tr("Minutos que dura una guerra"), tr("Minutos de verdad."), ENTERO, 10, 1, 1440),
    # ---------------------------------------------------------------------- rol
    _o("rol", "rol", tr("Canales de rol"),
       tr("Con si, los jugadores tienen un canal para hablar en personaje, que solo oye quien está cerca, otro para hablar fuera de "
       "personaje, que oye todo el servidor, una orden para describir lo que hace su personaje y una frase de ficha que los demás "
       "pueden leer. Con no, solo queda el chat de siempre."), SINO, "si"),
    _o("rol_metros", "rol", tr("Metros a los que llega lo dicho en personaje"),
       tr("A qué distancia se oye lo que un jugador dice en personaje y las acciones que describe. Lo dicho fuera de personaje "
       "llega siempre a todo el servidor."), ENTERO, 30, 5, 2000),
    _o("radio_coches", "rol", tr("Radio de los coches de otros jugadores"),
       tr("Con si, quien está cerca del vehículo de otro jugador oye, floja, la emisora del juego que lleva puesta. Solo se cuenta "
       "qué emisora del juego es: nunca viaja música ni nada personal. Con no, no se oye la radio de nadie."), SINO, "si"),
    # --------------------------------------------------------------------- vida
    _o("nominas", "vida", tr("Nóminas de los contratos fijos"),
       tr("Con si, quien firma un contrato fijo en la oficina de empleo cobra su nómina al acabar cada periodo. La paga el servidor: "
       "él cuenta los turnos y pone la cifra, que sale de los datos del juego y no gasta la ganancia por hora. Con no, en este "
       "servidor no hay contratos fijos. Hace falta que el mundo del servidor sea el de la versión 1.7.1 o posterior."), SINO, "si"),
    _o("nomina_max", "vida", tr("Paga máxima por nómina"),
       tr("Lo más que paga el servidor por la nómina de un periodo, en euros, diga lo que diga el mundo del juego o un mod."),
       ENTERO, 2000, 0, 1000000000),
    _o("nomina_turnos_dia", "vida", tr("Turnos de contrato que cuentan cada día"),
       tr("Cuántos turnos de un contrato fijo cuenta el servidor a un jugador en un mismo día del juego."), ENTERO, 3, 1, 50),
    _o("trato_prestigio", "vida", tr("Rebajas por prestigio en las tiendas"),
       tr("Con si, a quien tiene buen nombre entre los vecinos las tiendas le rebajan un poco, y a quien lo tiene muy malo le "
       "recargan, como al jugar sin conexión con el nivel suave. Solo lo nota quien juega con la versión 1.7.1 o posterior. "
       "Con no, todos pagan lo mismo."), SINO, "si"),
    _o("mecanicos_jugadores", "vida", tr("Mecánicos entre jugadores"),
       tr("Con si, quien trabaja de mecánico en un taller puede reparar el coche de otro jugador que llega a ese taller, "
       "atender los avisos de avería que piden los demás desde el móvil (arreglarlo en la carretera o remolcarlo a un taller) "
       "y unirse a otro mecánico en una reparación grande. El servidor pone el precio, cobra al cliente, paga a los mecánicos "
       "según lo que ha hecho cada uno y deja el coche arreglado; comprueba que todos estén en el mismo taller y que el trabajo "
       "esté hecho. Si no hay nadie de mecánico, los talleres reparan como siempre. Hace falta la versión 1.8.1 del juego o "
       "una posterior. Con no, todo sigue como antes."), SINO, "si"),
    _o("taller_precio_pct", "vida", tr("Precio de las reparaciones entre jugadores, por ciento"),
       tr("Las tarifas de las reparaciones y de la asistencia en carretera entre jugadores salen de los datos del juego, según "
       "el daño del coche. Con 100 se cobra eso; con 50, la mitad; con 200, el doble."), ENTERO, 100, 10, 1000),
    _o("taller_precio_max", "vida", tr("Precio máximo de una reparación entre jugadores"),
       tr("Lo más que se cobra por una reparación o una asistencia en carretera entre jugadores, en euros, diga lo que diga "
       "la tarifa."), ENTERO, 3000, 1, 1000000),
    _o("aviso_espera", "vida", tr("Segundos que espera un aviso de avería"),
       tr("Cuánto espera un aviso de avería a que lo acepte algún mecánico antes de decirle a quien lo pidió que nadie va y que "
       "sigue la grúa de siempre. Con 0, lo que digan los datos del juego."), ENTERO, 0, 0, 3600),
    # ------------------------------------------------------------------- ciudad
    _o("liga_futbol", "ciudad", tr("Liga del Atlético Bravo y sus apuestas"),
       tr("Con si, la temporada del Atlético Bravo la lleva el servidor y es la misma para todos: los mismos partidos, los mismos "
       "resultados y la misma clasificación. Los resultados no se saben hasta que empieza cada partido. Se puede apostar en el "
       "estadio y en las casas de apuestas: el servidor cobra la apuesta, la apunta y paga lo que salga al acabar el partido, sin "
       "gastar la ganancia por hora. Hace falta la versión 1.8.1 del juego o una posterior. Con no, la entrada al estadio es "
       "gratis y no se apuesta."), SINO, "si"),
    _o("apuesta_max", "ciudad", tr("Apuesta máxima al fútbol"), tr("Lo más que se puede apostar de una vez a un partido, en euros."),
       ENTERO, 500, 1, 1000000),
    _o("apuestas_a_la_vez", "ciudad", tr("Apuestas al fútbol a la vez"),
       tr("Cuántas apuestas sin resolver puede tener un jugador al mismo tiempo."), ENTERO, 5, 1, 50),
    _o("escenas_a_salvo", "ciudad", tr("A salvo en las escenas"),
       tr("Con si, quien está en mitad de una escena por partes dentro de un edificio (una clase, un examen, un turno del museo, "
       "un partido desde la grada, una misa) no puede ser herido ni atracado, ni herir a nadie, hasta que sale de ella. Quien "
       "viene de una pelea no se libra metiéndose en una escena. Con no, se le puede atacar como a cualquiera. Lo nota quien "
       "juega con la versión 1.8.1 o posterior."), SINO, "si"),
    # ------------------------------------------------------------------- social
    _o("notas_jugadores", "social", tr("Notas de los jugadores"),
       tr("Con si, cada jugador puede dejar notas habladas donde está, hechas con frases de una lista (Cuidado: policía, Buen "
       "escondite), sin texto libre. Quien pasa cerca las oye y puede valorarlas; las que salen mal paradas desaparecen, y todas "
       "caducan. Se ven y se borran desde el panel y con la orden notas. Hace falta la versión 1.8.3 del juego o una posterior. "
       "Con no, no se dejan ni se oyen."), SINO, "si"),
    _o("ecos_caidas", "social", tr("Ecos de los que caen"),
       tr("Con si, donde cae un jugador queda unos minutos un eco: quien pasa cerca oye un sonido y puede escuchar qué le pasó. "
       "Con no, no queda nada."), SINO, "si"),
    _o("lonja", "social", tr("Lonja de encargos entre jugadores"),
       tr("Con si, un jugador puede pedir objetos o mercancías a un precio desde el móvil. El servidor le cobra el total al "
       "momento y lo guarda en depósito; otro jugador lo cumple aunque no estén a la vez, y el servidor hace el cambio de una "
       "vez. Lo que no se cumple a tiempo, o se anula, vuelve a quien lo pidió. Con no, no hay lonja; los encargos que ya hay "
       "siguen guardados y vuelven cuando caducan."), SINO, "si"),
    _o("comunidad_jugadores", "social", tr("Comunidad de jugadores"),
       tr("Con si, desde el menú En línea los jugadores pueden fundar alianzas, publicar titulares en la prensa de los jugadores, aportar "
       "a un fondo mutuo que ayuda a quien cae, pedir u ofrecerse de padrino, hacer contratos con depósito y subastar artículos de la "
       "lonja. Hace falta la versión 1.8.6 del juego o una posterior. Con no, nada de esto."), SINO, "si"),
    _o("normas_servidor", "social", tr("Normas del servidor"),
       tr("Las normas de tu servidor, que cada jugador puede leer desde la comunidad. Vacío: no hay."), TEXTO, "", largo=600),
    _o("lonja_tope_hora", "social", tr("Tope de cobro de la lonja por hora"),
       tr("Lo más que puede cobrar un jugador por hora en la lonja, en euros. Lo que pase de ahí no se pierde: lo cobra en la "
       "hora siguiente. Los depósitos que vuelven no cuentan. Con 0, sin tope."), ENTERO, 20000, 0, 100000000),
    _o("boletin_economico", "social", tr("Boletín económico"),
       tr("Con si, los precios del mercado negro (los coches robados del desguace y los objetos robados de las casas de empeños) "
       "dependen de lo que venden todos los jugadores, entre los límites de los datos del juego, y cada lunes del juego la radio "
       "lee un boletín con cómo han cambiado. Se ajustan y se lee con la orden mercado. Con no, los precios son los de siempre."), SINO, "si"),
    _o("sucesos_temporada", "social", tr("Sucesos de temporada"),
       tr("Con si, quien administra puede lanzar un suceso de la lista de los datos del juego (un cerco de la Guardia Portuaria, un "
       "cargamento que interceptar, una fiesta con prima en los repartos), ya o a una hora, desde el panel o con la orden "
       "temporada. Lo anuncia una radio pirata, tiene efecto de verdad y se anuncia cómo acaba. Con no, no se lanza ninguno y se "
       "acaba el que esté en marcha."), SINO, "si"),
    # ---------------------------------------------------------------- contenido
    _o("perfil_contenido", "contenido", tr("Perfil de contenido"),
       tr("Qué se juega en línea de lo que el juego tiene sin conexión. Con básico, lo de siempre: todo lo que antes se apagaba en un servidor sigue "
       "apagado. Con rol completo, casi todo se juega: los negocios propios, la clientela, la vida diaria, los oficios, la banda de personajes, los "
       "delitos por tu cuenta, las historias, las épocas y el azar, en privado (lo simula el juego de cada uno y el servidor justifica el dinero al "
       "momento, lo audita cada hora y lo recorta con sus techos), y las fiestas, las reglas del mundo y la pesca en común; las heridas, apagadas. "
       "Con realismo sin combate entre jugadores, como rol completo y además las heridas contra la gente del juego. Con amigos, todo en privado y "
       "las heridas también en los golpes entre jugadores. Con a medida, manda cada una de las opciones de esta pestaña. Un juego anterior a la "
       "1.8.6 juega siempre en básico. Volver a básico lo apaga todo sin borrar nada."), ELECCION, "basico",
       valores=(("basico", tr("básico, lo de siempre (Core compatible)")), ("rol_completo", tr("rol completo (Full 1.8.6 role-play)")),
                ("pve_realista", tr("realismo sin combate entre jugadores (PvE realism)")), ("amigos", tr("entre amigos (Friends only)")),
                ("a_medida", tr("a medida, cada capacidad con su opción")))),
    _o("cn_vida", "contenido", tr("Vida diaria"),
       tr("La salud, el móvil, la familia, las metas, los alquileres, el deporte, la mente y la vida en pareja. Solo cuenta con el perfil a "
       "medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero. Común "
       "vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_oficios", "contenido", tr("Oficios jugables"),
       tr("Los trece oficios, los rituales, el detective y la seguridad privada, con sus pagas. Solo cuenta con el perfil a medida. Con no, "
       "como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero. Común vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_negocios", "contenido", tr("Negocios propios"),
       tr("Los negocios nuevos que solo existen en el juego de cada uno, el astillero, el antiguo dueño y los inquilinos. Solo cuenta con el "
       "perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero;"
       " con común, además la demanda de los negocios sale de lo que venden todos y se dice en el boletín de la ciudad."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_clientela", "contenido", tr("Clientela de los negocios"),
       tr("Los clientes que entran, el género, el personal, las inspecciones y las reseñas de tus negocios. Solo cuenta con el perfil a "
       "medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero. Común "
       "vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_pesca", "contenido", tr("Pesca de verdad"),
       tr("La pesca con su subasta en la lonja. Solo cuenta con el perfil a medida. Con no, como siempre; con privado, lo simula el juego de "
       "cada jugador y el servidor justifica y audita su dinero; con común, además el precio del pescado sale de lo que venden todos."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_delitos", "contenido", tr("Delitos por tu cuenta"),
       tr("Los robos en casas, los trabajos turbios, los bajos fondos, la joyería, los disfraces y la memoria del crimen, con su búsqueda "
       "limitada por hora. Solo cuenta con el perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el "
       "servidor justifica y audita su dinero; con común, además los robos en grupo se hacen en una escena privada que lleva el servidor."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_historias", "contenido", tr("Historias de la ciudad y La urna"),
       tr("Las ocho Historias de la ciudad y las siete misiones de La urna, con su recompensa una vez por cuenta. Solo cuenta con el perfil a"
       " medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero. Común "
       "vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_azar", "contenido_mas", tr("Juegos de azar"),
       tr("Las tragaperras con semilla del servidor, que comprueba cada premio, y las carreras de caballos. Solo cuenta con el perfil a "
       "medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero; con "
       "común, además el bote de las máquinas de bote es uno para todos."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_ciudad", "contenido_mas", tr("Vida de la ciudad"),
       tr("Las noches, los apagones, la crónica, el periódico, la tertulia, la noche para adultos y los cruces entre sistemas. Solo cuenta "
       "con el perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su "
       "dinero. Común vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_fiestas", "contenido_mas", tr("Fiestas del calendario"),
       tr("Las fiestas, la Nochevieja y las procesiones, por el día del servidor, que es el de todos. Solo cuenta con el perfil a medida. Con"
       " no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero; con común, además "
       "el servidor dice a todos qué se celebra hoy."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_reglas", "contenido_mas", tr("Reglas del mundo"),
       tr("Las reglas del mundo de los datos y los mods, con sus sucesos. Solo cuenta con el perfil a medida. Con no, como siempre; con "
       "privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero; con común, además el servidor anuncia a "
       "todos a la vez los sucesos que solo dependen de la hora, la lluvia o el día."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_banda", "contenido_mas", tr("Banda de personajes"),
       tr("Tu banda de personajes con sus sedes, sus tareas, su chófer, sus negocios, los detenidos y los funerales. Solo cuenta con el "
       "perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero."
       " Común vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_epocas", "contenido_mas", tr("Épocas: viajes en el tiempo"),
       tr("Las armas, los vehículos y la gente de otra época, el baúl y los coleccionistas. El presente no se para: el reloj es de todos. "
       "Solo cuenta con el perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica "
       "y audita su dinero. Común vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_vehiculos", "contenido_mas", tr("Vehículos a fondo"),
       tr("Las marchas, la carga, el firme, las averías, el combustible y el desgaste. Solo cuenta con el perfil a medida. Con no, como "
       "siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero. Común vale como privado."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    _o("cn_heridas", "contenido_mas", tr("Heridas y combate realista"),
       tr("Las heridas por zonas, la hemorragia, la munición, la supresión y los rebotes, contra la gente del juego. Solo cuenta con el "
       "perfil a medida. Con no, como siempre; con privado, lo simula el juego de cada jugador y el servidor justifica y audita su dinero;"
       " con común, además la víctima de un golpe entre jugadores, que ya ha arbitrado el servidor, nota sus heridas. Con combate entre "
       "jugadores y policía común, es lo más arriesgado: piénsatelo."), ELECCION, "no",
       valores=(("no", tr("no")), ("privado", tr("privado")), ("comun", tr("común")))),
    # ---------------------------------------------------------------- liquidacion
    _o("techo_pct", "liquidacion", tr("Techo de lo privado, por ciento"),
       tr("Lo más que el servidor reconoce de cada fuente de dinero de lo privado sale de los datos del juego: lo que da como mucho en una hora del juego. "
       "Con 100 se reconoce eso; con 50, la mitad; con 200, el doble."), ENTERO, 100, 10, 1000),
    _o("privado_euros_hora", "liquidacion", tr("Euros de lo privado por hora"),
       tr("Lo más que reconoce el servidor en una hora de reloj de todo lo privado junto, sumando todas las fuentes, en euros. Con 0, nada: lo privado "
       "se juega pero su dinero cuenta contra la ganancia por hora."), ENTERO, 60000, 0, 1000000000),
    _o("auditoria_dias", "liquidacion", tr("Días que se guarda la auditoría"),
       tr("Cuántos días de reloj se guardan las liquidaciones de cada jugador, para revisarlas con la orden liquidaciones."), ENTERO, 30, 1, 3650),
    _o("anomalias_marca", "liquidacion", tr("Anomalías para marcar una cuenta"),
       tr("Cada liquidación que declara más de lo que se ha justificado, o más de lo que pueden dar los datos, suma; lo que suma se va olvidando poco a "
       "poco. Al llegar a esta cifra, la cuenta queda marcada y se apunta en el registro."), ENTERO, 3, 1, 100),
    _o("anomalias_retener", "liquidacion", tr("Anomalías para retener ganancias"),
       tr("Al llegar a esta cifra, lo que gane después por su cuenta se queda retenido, sin perderse, hasta que lo liberes con la orden liberar."),
       ENTERO, 6, 1, 100),
    _o("instancias_max", "liquidacion", tr("Escenas privadas a la vez"),
       tr("Cuántas escenas privadas (un robo en grupo, un trabajo turbio, una de las Historias) puede haber a la vez en todo el servidor. Con 0, ninguna: "
       "se juegan igual, pero sin escena que las proteja."), ENTERO, 64, 0, 10000),
    _o("instancia_minutos", "liquidacion", tr("Minutos que dura una escena privada"),
       tr("Pasado este tiempo, o si quien la empezó se va y no vuelve en este tiempo, la escena caduca: se reconoce su último punto de control, sin "
       "búsqueda, y queda en la auditoría."), ENTERO, 30, 1, 1440),
    _o("instancia_grupo_max", "liquidacion", tr("Gente en una escena privada"),
       tr("Cuántos jugadores caben como mucho en una escena privada."), ENTERO, 4, 1, 16),
)

POR_CLAVE = {o.clave: o for o in OPCIONES}
assert len(POR_CLAVE) == len(OPCIONES), "hay una opción repetida"


def valores_de_serie():
    return {o.clave: o.defecto for o in OPCIONES}


def de_seccion(seccion):
    return [o for o in OPCIONES if o.seccion == seccion]


def _version_valida(t):
    partes = t.split(".")
    return 1 <= len(partes) <= 4 and all(p.isdigit() and len(p) <= 5 for p in partes)


def validar_valor(clave, valor):
    """Comprueba un valor. Devuelve (valor ya en su forma, None) o (None, por qué no vale)."""
    o = POR_CLAVE.get(clave)
    if o is None:
        return None, tr("no existe ninguna opción con ese nombre")
    if o.tipo == ENTERO:
        try:
            n = int(str(valor).strip()) if not isinstance(valor, bool) else int(valor)
        except (TypeError, ValueError):
            return None, tr("tiene que ser un número entero entre %d y %d") % (o.minimo, o.maximo)
        if not o.minimo <= n <= o.maximo:
            return None, tr("tiene que estar entre %d y %d") % (o.minimo, o.maximo)
        return n, None
    if isinstance(valor, bool):
        valor = "si" if valor else "no"
    texto = str(valor if valor is not None else "").strip()
    if o.tipo == SINO:
        bajo = texto.lower()
        if bajo in _VERDADERO:
            return "si", None
        if bajo in _FALSO:
            return "no", None
        return None, tr("tiene que ser si o no")
    if o.tipo == ELECCION:
        bajo = texto.lower().replace("ó", "o").replace("í", "i")
        if clave.startswith("cn_"):                              # también en inglés: off, private, shared
            bajo = ALIAS_MODO.get(bajo, bajo)
        elif clave == "perfil_contenido":                        # y los nombres de los preajustes en inglés
            bajo = ALIAS_PERFIL.get(bajo, bajo)
        if "si" in o.permitidos() and bajo in _VERDADERO:        # una opción que antes era si o no (permitir_trucos, 1.8.3)
            bajo = "si"
        elif "no" in o.permitidos() and bajo in _FALSO:
            bajo = "no"
        if bajo in o.permitidos():
            return bajo, None
        return None, tr("tiene que ser uno de estos valores: ") + ", ".join(o.permitidos())
    if "\n" in texto or "\r" in texto:
        return None, tr("no puede tener saltos de línea")
    if len(texto) > o.largo:
        return None, tr("no puede tener más de %d letras") % o.largo
    if clave == "nombre" and len(texto) < 2:
        return None, tr("tiene que tener al menos dos letras")
    if clave == "datos" and not texto:
        return None, tr("no puede quedar vacía")
    if clave == "version_minima" and texto and not _version_valida(texto):
        return None, tr("tiene que ser un número de versión, como 1.7.0, o quedar vacía")
    return texto, None


def validar(cfg, completar=True):
    """Comprueba un juego de opciones. Devuelve (opciones ya en su forma, lista de problemas).

    Lo que no vale se sustituye por su valor de serie y se cuenta en la lista. Lo que no se conoce se deja fuera."""
    limpio = valores_de_serie() if completar else {}
    problemas = []
    for clave, valor in (cfg or {}).items():
        o = POR_CLAVE.get(clave)
        if o is None:
            problemas.append(tr("%s: no existe ninguna opción con ese nombre; no se le hace caso.") % clave)
            continue
        v, error = validar_valor(clave, valor)
        if error:
            problemas.append(tr("%s (%s): %s. Se usa el valor de serie, %s.") % (o.etiqueta, clave, error, o.defecto if o.defecto != "" else tr("vacío")))
            limpio[clave] = o.defecto
        else:
            limpio[clave] = v
    final = dict(valores_de_serie(), **limpio)
    if final.get("entrada") == "clave" and not final.get("clave"):
        problemas.append(tr("La entrada es con clave pero la contraseña de entrada está vacía: no podrá crear personaje nadie nuevo."))
    if final.get("cifrado") == "si" and bool(final.get("llave")) and not final.get("certificado"):
        problemas.append(tr("Has puesto la llave de un certificado pero no el certificado."))
    for c in CAPACIDADES:                                        # común solo vale donde el servidor tiene algo que alojar
        if final.get("cn_" + c) == "comun" and c not in CON_COMUN:
            limpio["cn_" + c] = "privado"
            problemas.append(tr("%s: en común no hay nada que aloje el servidor; se queda en privado.") % POR_CLAVE["cn_" + c].etiqueta)
    if matriz_de(dict(final, **limpio)).get("heridas") == "comun" and final.get("pvp") == "si" and final.get("policia") == "si":
        problemas.append(tr("Las heridas en común con combate entre jugadores y policía común son lo más arriesgado: cada golpe entre jugadores deja "
                            "sus heridas en la víctima. Piénsatelo."))
    return limpio, problemas


def leer(ruta):
    """Lee un servidor.conf. Devuelve (opciones, avisos). Si el archivo no existe, las de serie y ningún aviso.

    Una opción por línea: nombre = valor. Las líneas que empiezan por almohadilla son comentarios."""
    crudo, avisos = {}, []
    if ruta and os.path.exists(ruta):
        with open(ruta, "rb") as f:
            bruto = f.read()
        try:
            texto = bruto.decode("utf-8-sig")
        except UnicodeDecodeError:
            # Guardado con un editor que no usa UTF-8 (el ANSI de Windows o Latin-1): se lee igual en vez de no arrancar.
            try:
                texto = bruto.decode("cp1252")
            except UnicodeDecodeError:
                texto = bruto.decode("latin-1")
            avisos.append(tr("El archivo %s no está guardado en UTF-8; se ha leído igual, pero conviene guardarlo en UTF-8 "
                          "(al guardar la configuración desde el panel ya queda bien).") % os.path.basename(ruta))
        for n, linea in enumerate(texto.splitlines(), 1):
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            if "=" not in linea:
                avisos.append(tr("Línea %d: no la entiendo, le falta el signo igual. No se le hace caso.") % n)
                continue
            k, v = linea.split("=", 1)
            k = k.strip().lower()
            if k not in POR_CLAVE:
                avisos.append(tr("Línea %d: no existe la opción %s. No se le hace caso; puede ser de otra versión del servidor.") % (n, k))
                continue
            crudo[k] = v.strip()
    limpio, problemas = validar(crudo)
    return limpio, avisos + problemas


def _comentario(texto, ancho=110):
    return "\n".join("# " + l for l in textwrap.wrap(texto, ancho - 2)) if texto else ""


def texto_conf(cfg=None):
    """El texto de un servidor.conf completo y comentado, con estos valores o con los de serie."""
    valores = dict(valores_de_serie(), **(cfg or {}))
    out = ["# " + tr("Servidor en línea de Puerto Bravo: Ley del Asfalto"),
           "# " + tr("Una opción por línea: nombre = valor. Las líneas que empiezan por almohadilla no cuentan."),
           "# " + tr("Este archivo se puede cambiar con un editor de texto o desde el panel del servidor, en Configuración."),
           "# " + tr("Las opciones marcadas con «necesita reiniciar» solo se aplican al parar y volver a arrancar el servidor."), ""]
    for ident, titulo, que in SECCIONES:
        out += ["# " + "=" * 76, "# " + titulo.upper(), _comentario(que), "# " + "=" * 76, ""]
        for o in de_seccion(ident):
            out.append(_comentario("%s. %s" % (o.etiqueta, o.ayuda)))
            if o.tipo == ELECCION:
                out += ["\n".join(textwrap.wrap("%s: %s." % (v, d), 108, initial_indent="#   ", subsequent_indent="#     ")) for v, d in o.valores]
            else:
                out.append(_comentario(o.descripcion_valores()))
            serie = tr("De serie: %s.") % (o.defecto if o.defecto != "" else tr("vacío"))
            out.append("# " + serie + (tr(" Necesita reiniciar.") if o.reinicio else ""))
            out += [("%s = %s" % (o.clave, valores.get(o.clave, o.defecto))).rstrip(), ""]
    return "\n".join(out)


def guardar(ruta, cfg):
    """Escribe servidor.conf, comentado, sin dejarlo a medias si algo falla. Devuelve los problemas que tenía lo pedido."""
    limpio, problemas = validar(cfg)
    carpeta = os.path.dirname(os.path.abspath(ruta))
    os.makedirs(carpeta, exist_ok=True)
    temporal = ruta + ".nuevo"
    with open(temporal, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto_conf(limpio))
    os.replace(temporal, ruta)
    return problemas


def cambios(antes, despues):
    """Las opciones que cambian entre dos juegos de valores: (las que se aplican al momento, las que piden reiniciar)."""
    al_momento, con_reinicio = [], []
    for o in OPCIONES:
        if str(antes.get(o.clave, o.defecto)) != str(despues.get(o.clave, o.defecto)):
            (con_reinicio if o.reinicio else al_momento).append(o.clave)
    return al_momento, con_reinicio


def html_opciones(nivel=3):
    """El apartado de opciones de la guía, en HTML limpio: un encabezado por grupo y otro por opción."""
    e = html.escape
    out = []
    for ident, titulo, que in SECCIONES:
        out.append("<h%d>%s</h%d>" % (nivel, e(titulo), nivel))
        out.append("<p>%s</p>" % e(que))
        for o in de_seccion(ident):
            out.append("<h%d>%s: <code>%s</code></h%d>" % (nivel + 1, e(o.etiqueta), e(o.clave), nivel + 1))
            out.append("<p>%s</p>" % e(o.ayuda))
            out.append("<ul>")
            if o.tipo == ELECCION:
                out.append("<li>%s<ul>" % e(tr("Valores:")))
                out += ["<li><code>%s</code>: %s.</li>" % (e(v), e(d)) for v, d in o.valores]
                out.append("</ul></li>")
            else:
                out.append("<li>%s</li>" % e(o.descripcion_valores()))
            out.append("<li>%s</li>" % (e(tr("De serie: %s.")) % (("<code>%s</code>" % e(str(o.defecto))) if o.defecto != "" else e(tr("vacío")))))
            out.append("<li>%s</li>" % (tr("Necesita reiniciar el servidor.") if o.reinicio else tr("Se aplica sin reiniciar el servidor.")))
            out.append("</ul>")
    return "\n".join(out)
