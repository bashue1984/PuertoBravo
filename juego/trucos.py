"""Los trucos (versión 1.8.2): un sistema propio, dentro del juego, que recoge lo que pedían dos propuestas de la comunidad.

Cómo funciona:
- En Opciones, Trucos, «Permitir trucos» (apagado de serie). Solo con eso puesto aparece en el móvil (la M) la sección
  Trucos, por categorías, con F1 en cada truco y también desde el mando, por el menú del móvil (menus_trucos.py).
- Hay tres clases de truco: interruptores, que se quedan puestos en esta partida y se guardan con ella; acciones al
  momento (dar dinero, curar, reparar, ir al destino del GPS...), y pequeños menús para elegir (un arma, una hora, un
  vehículo, un lugar...).
- La partida que usa un truco queda marcada «con trucos»: se avisa la primera vez, se dice al guardar y en el móvil, y
  desde entonces no gana logros. Las partidas antiguas cargan igual: el estado va en Jugador.trucos, con setdefault.
- Nada de red, ni de programas aparte, ni de descargar código: todo es código del juego. La lista de trucos, sus
  nombres, sus ayudas, sus cantidades y si están disponibles van en data/datos/trucos.json (secciones ajustes_trucos,
  categorias_trucos, trucos y armas_trucos), editable en el editor de mods. Un mod puede quitar trucos
  ("disponible": false), cambiar cantidades, textos y categorías, o hacer que un truco valga en menos sitios, pero no
  añadir código: un truco cuyo id no conoce el juego se ignora, y el juego decide de qué clase es cada uno y hasta dónde
  puede llegar (TIPOS).
- En un servidor en línea no hay trucos, salvo que su dueño lo permita (opción «permitir_trucos» del servidor), con
  dos niveles (1.8.3): «si», solo los que no dan ventaja sobre los demás ni crean dinero de la nada (los de "donde":
  "servidor"); y «personaje», además los que solo afectan a tu personaje, como la munición infinita, no recibir daño,
  el vehículo que no se rompe o la hora para ti (los de "donde": "personaje"). Nunca dinero creado de la nada ni lo que
  daña a otros jugadores o cambia el mundo de todos. Jugando con amigos, solo si quien abre la partida lo permite
  (Opciones, Trucos), y solo los que no cambian el mundo de todos.

Cada interruptor se engancha en su punto concreto del juego con self.truco("id") (la munición en combate.py, la mochila
en mochila.py, la búsqueda en combate.py, el combustible en combustible.py...). Lo que se mueve solo (recoger, enemigos
al contacto, vehículos aliados, minas, fuego, helicópteros, la vida de los conocidos, los negocios) está en
trucos_mundo.py. El documento para quien quiera añadir un truco está en docs/trucos_para_colaboradores.md.
"""
from .entidades import Objeto
from .formato import euros
from . import credito_estudios
from . import armas_epocas
from .i18n import tr
from . import pasaje
from . import ediciones_frente, equipo_frente, mejoras_inventario, trucos_armas
import math
import random

from .trucos_ajustes import AJ, ARMAS, _num, umbral_espiritu
from .entidades import Vehiculo
from . import realismo_vehiculos, nucleo_combate as NC
from types import SimpleNamespace
from . import sistemas, astillero, vehiculo_ajustado, ajustes_vehiculo
from . import foro_183c
from . import tuneo, vehiculos_inventario as VI
from . import trucos_supervivencia as TS, progreso_protegido as PP
from . import world_news, tienda_portatil, bano_reaccion
from . import combustible, baterias_truco, alimentos_infinitos
from . import direccion_negocios as DN, mejoras_automaticas, titulos_comerciales
from . import vehicle_conversion, seleccion_robo, epocas, movilidad_personal, servicios_calle
from .partida_local import local as partida_local
from . import espiritu_estado as espiritu, espiritu_guardas, posesion_estado
from . import pacifismo, acompanantes_comunidad, magia
from . import trucos_servicios as TSU, trucos_tiempo

# El código que hay en el juego para cada truco: (clase, hasta dónde puede llegar). La clase la decide el código y no los
# datos. «donde» va de menos a más: solo (sin conexión), amigos (también en una partida con amigos si quien la abre lo
# permite), personaje (también en un servidor que deja los que solo afectan a tu personaje), servidor (también en un
# servidor que deja solo los que no dan ventaja). Los datos pueden bajarlo, nunca subirlo.
I, A, M = "interruptor", "accion", "menu"
TIPOS = {
    "inmunidad_equipo_especial": (I, "solo"), "chaff_permanente": (I, "solo"),
    "inmortal": (I, "solo"), "inmunidad_enfermedades": (I, "solo"), "estres_seguro": (I, "solo"),
    "sin_discapacidad_fisica": (I, "solo"), "sin_discapacidad_mental": (I, "solo"),
    "sin_estres_peligro": (I, "solo"),
    "sin_estres_policia": (I, "solo"),
    "doble_mortal": (I, "solo"),
    "envejecimiento_espiritual": (I, "solo"), "espiritu_poderes": (I, "solo"),
    "volver_espiritu": (A, "solo"),
    "sin_estres_salud": (I, "solo"), "progreso_protegido": (I, "amigos"),
    "fusion_armadura": (I, "solo"),
    "sin_estres_relaciones": (I, "solo"),
    "sin_estres_crianza": (I, "solo"),
    "sin_estres_facturas": (I, "solo"),
    "sin_estres_misiones": (I, "solo"),
    "sin_estres_pensamientos": (I, "solo"),
    "sin_estres_delitos": (I, "solo"),
    "envejecimiento_instantaneo": (I, "solo"), "plaga_instantanea": (A, "solo"),
    "misiones_continuas": (I, "solo"),
    "nitro_infinito": (I, "solo"), "obstaculos_jugador": (I, "solo"),
    "colocar_pinchos": (A, "solo"), "colocar_barrera": (A, "solo"), "quitar_obstaculos": (A, "solo"),
    "ataques_manuales_libres": (I, "solo"), "pasos_manuales_libres": (I, "solo"),
    "armas_arrojadizas": (I, "solo"), "alcance_mapa": (I, "solo"),
    "helicopteros_ataque": (I, "solo"), "enemigos_priorizan_policia": (I, "solo"),
    "guerras_entre_bandas": (I, "solo"), "policias_rebeldes": (I, "solo"), "directos_portatiles": (I, "solo"),
    "vehiculos_delincuentes": (I, "solo"),
    "robar_agresores": (I, "solo"), "robar_objetivo": (I, "solo"),
    "inventario_epocas": (I, "solo"),
    "legado_epocas": (I, "solo"),
    "todos_hechizos": (I, "solo"),
    "poderes_compatibles": (I, "solo"),
    "reciclaje_total": (I, "solo"),
    "electricidad_infinita": (I, "solo"),
    "internet_infinito": (I, "solo"),
    "banda_solista": (I, "solo"),
    "construccion_instantanea": (I, "solo"),
    "baterias_infinitas": (I, "solo"),
    "alimentos_infinitos": (I, "solo"),
    "agua_infinita": (I, "solo"),
    "materiales_infinitos": (I, "solo"),
    "piezas_infinitas": (I, "solo"),
    "herramientas_indestructibles": (I, "solo"),
    "armas_limpias": (I, "solo"),
    "silenciadores_duraderos": (I, "solo"),
    "proteccion_duradera": (I, "solo"),
    "ropa_duradera": (I, "solo"),
    "traje_sigilo_inagotable": (I, "solo"),
    "disfraces_duraderos": (I, "solo"),
    "sin_bano": (I, "solo"), "bano_recarga_auto": (I, "solo"),
    "sin_averias_locales": (I, "solo"),
    "casas_limpias": (I, "solo"),
    "maquinaria_duradera": (I, "solo"),
    "material_aficiones": (I, "solo"),
    "aire_infinito": (I, "solo"), "reservas_fisicas": (I, "solo"), "capacidad_ilimitada": (I, "solo"),
    "recoger_hallazgos": (I, "solo"), "detector_tesoro": (I, "solo"),
    "negocios_preferidos": (I, "solo"),
    "dia_marmota": (I, "solo"), "practicar_al_perder": (I, "solo"),
    "explorar_recintos_justicia": (I, "solo"),
    "detonar_vehiculo_al_tocar": (I, "solo"), "choque_explosivo": (I, "solo"),
    # dinero y objetos
    "dar_billon": (A, "solo"),
    "dar_dinero": (A, "amigos"), "dar_banco": (A, "amigos"), "soltar_maletin": (A, "amigos"), "dar_arma": (M, "amigos"),
    "todas_las_armas": (A, "amigos"), "llenar_municion": (A, "personaje"), "dar_botiquines": (A, "amigos"), "dar_ganzuas": (A, "amigos"),
    "dar_chaleco": (A, "amigos"), "mochila_grande": (A, "amigos"), "dar_objeto_valor": (M, "amigos"), "dar_sustancias": (M, "amigos"),
    "limpiar_robados": (A, "amigos"), "municion_infinita": (I, "personaje"), "explosivos_infinitos": (I, "amigos"),
    "municion_a_dinero": (I, "amigos"), "mochila_ilimitada": (I, "personaje"), "recoger_todo": (I, "amigos"), "conservar_inventario": (I, "amigos"),
    "recoleccion_automatica": (I, "solo"),
    "excluir_placas": (I, "solo"),
    "conservar_placas": (I, "solo"),
    "consumibles_infinitos": (I, "solo"),
    "trabajar_buscado": (I, "solo"),
    "omitir_despiste": (I, "solo"),
    "teletransporte_acompanantes": (I, "solo"),
    "laboratorio_ultra": (I, "solo"),
    # salud, cuerpo y habilidades
    "curar": (A, "servidor"), "llenar_necesidades": (A, "servidor"), "invencible": (I, "personaje"), "sin_necesidades": (I, "servidor"), "sin_suciedad": (I, "solo"),
    "concentracion_infinita": (I, "solo"), "espiritu_vampiro": (I, "amigos"), "espiritu_letal": (I, "amigos"), "crecer_con_bajas": (I, "amigos"),
    "comer_saciado": (I, "amigos"), "max_habilidades": (A, "amigos"), "habilidades": (M, "amigos"), "estadisticas": (M, "amigos"),
    "adoptar_perro": (A, "amigos"), "guardaespaldas": (M, "amigos"),
    # policía
    "proteger_presos": (I, "solo"),
    "quitar_busqueda": (A, "amigos"), "poner_estrellas": (M, "solo"), "sin_busqueda": (I, "amigos"), "no_detienen": (I, "amigos"),
    "borrar_antecedentes": (A, "amigos"), "antecedentes_comisaria": (I, "amigos"), "llamar_patrulla": (A, "solo"),
    "llamar_helicoptero": (A, "solo"), "quitar_helicoptero": (A, "solo"), "atropellos_letales": (I, "amigos"), "limpiar_vetos": (A, "solo"),
    # combate y gente
    "eliminar_al_contacto": (I, "amigos"), "devolver_disparos": (I, "amigos"), "armas_desde_vehiculo": (I, "amigos"), "armas_gimnasio": (I, "amigos"),
    "vehiculos_aliados": (I, "solo"), "categorias_objetivo": (I, "servidor"), "elegir_categoria_objetivo": (M, "servidor"),
    "bugs_protegidos": (I, "solo"),
    "categorias_atraco": (I, "amigos"), "elegir_categoria_atraco": (M, "amigos"), "minas": (I, "solo"), "minas_vehiculos": (I, "solo"),
    "minas_teletransporte": (I, "solo"), "armas_incendio": (I, "solo"), "eliminar_hostiles": (A, "solo"), "pacificar": (A, "solo"),
    "personas_cercanas": (M, "solo"), "hacer_aparecer": (M, "solo"), "quitar_caidos": (A, "solo"), "despejar_civiles": (A, "solo"),
    # vehículos
    "reparar_vehiculo": (A, "servidor"), "llenar_combustible": (A, "servidor"), "quitar_averias": (A, "servidor"), "mejoras_al_maximo": (A, "amigos"),
    "mejoras_al_maximo_todos": (A, "amigos"),
    "traer_vehiculo": (M, "amigos"), "vehiculos_cercanos": (M, "solo"), "ajustar_vehiculo": (M, "amigos"), "hacer_mio": (A, "amigos"),
    "explotar_fijado": (A, "solo"), "limpiar_trafico": (A, "solo"), "vender_vehiculo": (A, "solo"), "convertir_vehiculo": (I, "solo"), "vehiculo_indestructible": (I, "personaje"),
    "combustible_infinito": (I, "servidor"), "volar_con_cualquiera": (I, "solo"), "entrar_en_cualquiera": (I, "solo"),
    "aterrizar_donde_sea": (I, "solo"),
    "barcos_en_tierra": (I, "solo"),
    "navegar_con_cualquiera": (I, "solo"), "sumergir_vehiculos": (I, "solo"), "vuelo_personal": (I, "solo"),
    "edificios_desde_vehiculo": (I, "servidor"), "piloto_barcos": (I, "servidor"), "piloto_aviones": (I, "servidor"), "mercado_vehiculos": (I, "solo"),
    # mundo y tiempo
    "ir_al_gps": (A, "servidor"), "ir_a_lugar": (M, "servidor"), "teletransporte_u": (I, "servidor"), "poner_hora": (M, "personaje"),
    "pasar_horas": (M, "solo"), "cambiar_lluvia": (A, "solo"), "tipo_de_dia": (M, "solo"), "velocidad_mundo": (I, "solo"),
    "ajustar_velocidad": (M, "solo"), "provocar_suceso": (M, "solo"),
    # propiedades, negocios y bandas
    "reparar_todos_los_mapas": (A, "solo"), "mesa_nucleo": (A, "solo"),
    "todas_las_propiedades": (A, "solo"), "conquistar_barrio": (A, "solo"), "conquistar_todos": (A, "solo"), "llamar_banda": (A, "amigos"),
    "reputacion_bandas": (M, "solo"), "guerras_persistentes": (I, "solo"), "territorios_protegidos": (I, "solo"),
    "negocios_sin_prestigio": (I, "amigos"), "negocios_a_plazos": (I, "solo"), "personal_automatico": (I, "amigos"),
    "mejoras_automaticas": (I, "amigos"), "ultima_casa_y_tienda": (I, "solo"), "tienda_campana": (M, "solo"),
    "seguridad_automatica": (I, "solo"), "bonos_automaticos": (I, "solo"), "alquiler_automatico": (I, "solo"),
    # estudios
    "estudiar_sin_espera": (I, "amigos"), "admision_libre": (I, "amigos"), "partida_nueva_con_estudios": (I, "solo"),
    # una ciudad más viva
    "noticias_mundo": (I, "solo"), "mis_periodicos": (M, "solo"), "fondos_ayuntamiento": (M, "solo"), "helicopteros_prensa": (I, "solo"), "helicopteros_medicos": (I, "solo"),
    "fuego_propagable": (I, "solo"), "vida_personajes": (I, "solo"), "negocios_personajes": (I, "solo"), "vida_conocidos": (M, "solo"),
    **{clave: (I, "solo") for clave in TSU.LOCALES},
    "refugio_personal": (I, "solo"), "almacenamiento_infinito": (I, "solo"),
    "refrigeracion_infinita": (I, "solo"), "servicios_personales_gratis": (I, "solo"),
}
# Simulación global: poseer un cuerpo no cambia estos interruptores del mundo.
TRUCOS_MUNDO = frozenset((
    "velocidad_mundo", "dia_marmota", "helicopteros_ataque", "helicopteros_prensa",
    "helicopteros_medicos", "enemigos_priorizan_policia", "guerras_entre_bandas",
    "policias_rebeldes", "guerras_persistentes", "vehiculos_delincuentes",
    "fuego_propagable", "vida_personajes", "negocios_personajes", "noticias_mundo",
    "envejecimiento_instantaneo",
))
# Suspende los efectos, incluso si ya estaban elegidos o se comparten con el
# núcleo. No se modifica la lista guardada ni se bloquean las herramientas.
TRUCOS_OFENSIVOS = frozenset((
    "recoleccion_automatica",
    "eliminar_al_contacto", "devolver_disparos", "robar_agresores", "robar_objetivo",
    "espiritu_letal", "espiritu_vampiro", "armas_gimnasio", "armas_arrojadizas",
    "atropellos_letales", "vehiculos_aliados", "detonar_vehiculo_al_tocar", "choque_explosivo",
    "minas", "minas_vehiculos", "minas_teletransporte", "obstaculos_jugador",
    "colocar_pinchos", "colocar_barrera", "explotar_fijado", "eliminar_hostiles",
    "hacer_mio", "vender_vehiculo", "convertir_vehiculo", "limpiar_robados",
    "despejar_civiles", "limpiar_trafico", "laboratorio_ultra", "plaga_instantanea", "envejecimiento_instantaneo",
    "conquistar_barrio", "conquistar_todos", "llamar_banda",
))
DONDE = ("solo", "amigos", "personaje", "servidor")
# Los niveles de trucos que puede dejar un servidor (su opción permitir_trucos) y los «donde» que valen con cada uno.
NIVELES_SERVIDOR = {"no": (), "si": ("servidor",), "personaje": ("personaje", "servidor")}


def nivel_servidor(info):
    """El nivel de trucos que anuncia un servidor: no, si (los que no dan ventaja) o personaje. Un servidor de la 1.8.2
    solo dice si los deja o no: eso es «si»."""
    info = info or {}
    n = info.get("trucos_nivel")
    if n in NIVELES_SERVIDOR:
        return n
    return "si" if info.get("trucos") else "no"

CATEGORIAS = []        # [{"id", "nombre", "ayuda"}]
TRUCOS = []            # los trucos que valen: con código en el juego y disponibles, en el orden de los datos
POR_ID = {}
CATEGORIAS_OBJETIVO = ("enemigos", "mision", "personas", "vehiculos", "objetos")
CATEGORIAS_ATRACO = ("peatones", "todos", "enemigos", "policias", "bandas", "mision", "aliados")


def nombre_categoria_objetivo(k):
    return {"enemigos": tr("enemigos"), "mision": tr("objetivos de la misión"), "personas": tr("personas"), "vehiculos": tr("vehículos"),
            "objetos": tr("objetos")}.get(k, k)


def nombre_categoria_atraco(k):
    return {"peatones": tr("peatones"), "todos": tr("cualquiera"), "enemigos": tr("enemigos que quieren atacarte"), "policias": tr("policías"),
            "bandas": tr("pandilleros"), "mision": tr("objetivos de la misión"), "aliados": tr("los tuyos")}.get(k, k)


def configurar(datos):
    """Lee la lista de trucos de los datos (con los mods ya mezclados): solo los que el juego sabe hacer y están disponibles."""
    CATEGORIAS[:] = [dict(c) for c in datos.get("categorias_trucos", []) if isinstance(c, dict) and c.get("id") and c.get("nombre")]
    ids_cat = [c["id"] for c in CATEGORIAS]
    lista = []
    for t in datos.get("trucos", []):
        if not isinstance(t, dict) or t.get("id") not in TIPOS or t.get("disponible") is False or not t.get("nombre"):
            continue
        t = dict(t)
        tipo, tope = TIPOS[t["id"]]
        t["tipo"] = tipo                                              # la clase la pone el código, no los datos
        donde = t.get("donde") if t.get("donde") in DONDE else "solo"
        t["donde"] = DONDE[min(DONDE.index(donde), DONDE.index(tope))]      # los datos pueden bajarlo, nunca subirlo
        if t.get("categoria") not in ids_cat:
            t["categoria"] = ids_cat[-1] if ids_cat else "otros"
        lista.append(t)
    TRUCOS[:] = lista
    POR_ID.clear()
    POR_ID.update({t["id"]: t for t in lista})
    ARMAS[:] = [dict(a) for a in datos.get("armas_trucos", []) if isinstance(a, dict) and a.get("id") and a.get("truco") in ("mina", "lanzallamas", "extintor")
                and a.get("tipo") in ("explosivo", "fuego", "defensa")]


def cantidad(t, serie):
    """La cantidad de un truco (los datos pueden cambiarla). Nunca negativa."""
    if isinstance(t, str):
        t = POR_ID.get(t, {})
    return max(0, int(_num((t or {}).get("cantidad"), serie)))


def categorias_con_trucos():
    return [c for c in CATEGORIAS if any(t["categoria"] == c["id"] for t in TRUCOS)]


def _rival_espiritu(q):
    return (q.tipo not in ("aliado", "perro", "civil", "jugador") and not getattr(q, "inofensivo", False)
            and (getattr(q, "deportivo", False) or q.hostil or q.tipo in ("enemigo", "banda")))


def de_categoria(cat):
    return [t for t in TRUCOS if t["categoria"] == cat]


_CON_MEJORAS = ("seguridad_automatica", "bonos_automaticos")
_POR_DEFECTO = {k: ("mejoras_automaticas",) for k in _CON_MEJORAS}
_POR_DEFECTO["consumibles_infinitos"] = ("mochila_ilimitada", "conservar_inventario")


def _puesto(d, ident):
    activos = d.get("activos", ())
    if ident in activos:
        return True
    requisitos = _POR_DEFECTO.get(ident)
    return bool(requisitos and ident not in d.get("gestion_manual", ())
                and all(k in activos and k in POR_ID for k in requisitos))


def puestos(p):
    activos = (getattr(p.j, "trucos", None) or {}).get("activos", ())
    return ([k for k in activos if k in POR_ID and k not in TSU.LOCALES]
            + [k for k in _POR_DEFECTO if k in POR_ID and k not in activos and p.truco_guardado(k)]
            + [k for k in TSU.LOCALES if k in POR_ID and TSU.guardado(p, k)])


def _retirar_hechizos_prestados(p):
    """No se descarta un arma real ni un hechizo aprendido mientras estaba puesto el truco."""
    j = p.j
    if j.arma in magia.IDS and not magia.guardado(p, j.arma):
        j.arma = "punos"
    if j.arma_guardada in magia.IDS and not magia.guardado(p, j.arma_guardada):
        j.arma_guardada = ""


class Trucos:
    """Mixin de Partida."""

    def trucos_iniciar(self):
        self.tr_t_recoger = 0.0
        self.tr_t_lento = 0.0
        self.tr_minas_activas = []           # las minas de esta localidad, en marcha: dicts de trucos_mundo
        self.tr_prensa = None                # el helicóptero de la prensa: {"canal", "t"}
        self.tr_medico = None                # el helicóptero médico: {"x", "y", "t", "canal", "estado"}
        self.tr_aliados = set()              # los vehículos vacíos que embisten (ids)
        self.tr_volador = None               # el vehículo al que le has puesto alas
        self.tr_veh_antes = None
        self._trucos_anfitrion = False
        for a in ARMAS:                      # las armas de los trucos: se conocen siempre, se compran solo con su truco
            if a["id"] not in self.armas_d:
                self.armas_d[a["id"]] = dict(a)
                self.orden_armas.append(a["id"])

    # ------------------------------------------------------------------ estado
    def tru(self):
        d = getattr(self.j, "trucos", None)
        if not isinstance(d, dict):
            d = self.j.trucos = {}
        d.setdefault("activos", [])
        d.setdefault("marcada", False)
        d.setdefault("avisado", False)
        d.setdefault("usos", 0)
        return d

    def trucos_al_empezar(self):
        """Solo en una partida nueva, antes de que la infancia determine la salud al nacer."""
        if self.cfg["permitir_trucos"]:
            for ident in ("sin_discapacidad_fisica", "sin_discapacidad_mental"):
                if self.cfg["inicio_" + ident] and self.truco_vale_aqui(ident) and not self.truco_guardado(ident):
                    self.truco_alternar(ident)

    def trucos_marcada(self):
        d = getattr(self.j, "trucos", None)
        return bool(isinstance(d, dict) and d.get("marcada"))

    def trucos_motivo(self, t=None):
        """Por qué no se pueden usar los trucos (o ese truco) ahora; vacío si se puede."""
        if posesion_estado.activa(self) and (t is None or t.get("id") not in TRUCOS_MUNDO):
            return tr("Los trucos personales están suspendidos mientras controlas otro cuerpo.")
        return self.trucos_permiso(t)

    def trucos_permiso(self, t=None):
        """Permiso nativo de la fuente; no cambia según el cuerpo controlado."""
        if not self.cfg["permitir_trucos"]:
            return tr("Los trucos están apagados. Se activan en Opciones, Trucos, Permitir trucos.")
        if t is not None and t.get("id") in TRUCOS_OFENSIVOS and pacifismo.activo(self):
            return tr(pacifismo.MOTIVO)
        if getattr(self.app, "enlace", None) is not None:
            return tr("Mientras se entra en un servidor no hay trucos.")
        if getattr(self, "en_servidor", False):
            nivel = nivel_servidor((getattr(self, "sv", None) or {}).get("info", {}))
            if nivel == "no":
                return tr("En este servidor no hay trucos: su dueño no los permite.")
            if t is not None and t.get("donde") not in NIVELES_SERVIDOR[nivel]:
                if nivel == "si" and t.get("donde") == "personaje":
                    return tr("Este truco solo afecta a tu personaje, pero en este servidor su dueño deja únicamente los que no dan ninguna ventaja.")
                return tr("Este truco no se puede usar en un servidor: daría ventaja sobre los demás, crearía dinero de la nada o cambiaría el mundo de todos.")
            return ""
        if self.es_anfitrion() or self.online_activo():
            permitido = bool(self.cfg["trucos_amigos"]) if self.es_anfitrion() else bool(getattr(self, "_trucos_anfitrion", False))
            if not permitido:
                return tr("Jugando con amigos, los trucos solo valen si quien abre la partida los permite.")
            if t is not None and t.get("donde") == "solo":
                return tr("Este truco cambia el mundo de todos: jugando con amigos no se puede usar.")
            if t is not None and t.get("id") == "poner_hora":         # con amigos la hora es la de quien abre la partida, para todos
                return tr("Este truco cambia el mundo de todos: jugando con amigos no se puede usar.")
        return ""

    def truco(self, ident):
        """¿Está puesto y vale ahora ese interruptor? Lo llama cada enganche del juego."""
        if ident in TSU.LOCALES:
            return ident in POR_ID and TSU.guardado(self, ident) and not self.trucos_motivo(POR_ID[ident])
        d = getattr(self.j, "trucos", None)
        if not d or not _puesto(d, ident):
            return False
        if ident in ("dia_marmota", "envejecimiento_instantaneo"):
            infancia = getattr(getattr(self.j, "infancia", None), "datos", {})
            if infancia.get("inicio_prision") and infancia.get("fase") == "infancia":
                return False  # Se conservan ambos ajustes para la vida adulta.
        t = POR_ID.get(ident)
        return t is not None and not self.trucos_motivo(t)

    def truco_fuente(self, ident):
        """Elección autorizada del alma para protección compartida explícita."""
        if ident in TSU.LOCALES:
            return ident in POR_ID and TSU.guardado(self, ident) and not self.trucos_permiso(POR_ID[ident])
        d = getattr(self.j, "trucos", None)
        t = POR_ID.get(ident)
        return bool(d and _puesto(d, ident) and t is not None and not self.trucos_permiso(t))

    def truco_vale_aqui(self, ident):
        """¿Se puede usar ese truco aquí y ahora (opción puesta, nivel del servidor o de la partida con amigos)?"""
        t = POR_ID.get(ident)
        return t is not None and not self.trucos_motivo(t)

    def truco_guardado(self, ident):
        if ident in TSU.LOCALES:
            return TSU.guardado(self, ident)
        return _puesto(self.tru(), ident)

    def trucos_usar(self):
        """Se ha usado un truco: la partida queda marcada, y se dice la primera vez."""
        d = self.tru()
        d["usos"] = int(d.get("usos", 0)) + 1
        if not d["marcada"]:
            d["marcada"] = True
            d["dia_marcada"] = self.dia
            self.son("notificacion", cat="interfaz")
            self.decir(AJ.frase("frases_marcada"))

    def truco_alternar(self, ident):
        """Pone o quita un interruptor. Devuelve lo dicho."""
        t = POR_ID.get(ident)
        if t is None or t["tipo"] != I:
            return ""
        if ident in TSU.LOCALES:
            return TSU.alternar(self, t)
        motivo = self.trucos_motivo(t)
        d = self.tru()
        if _puesto(d, ident):
            if ident in d["activos"]:
                d["activos"].remove(ident)
            if ident in _POR_DEFECTO and ident not in d.setdefault("gestion_manual", []):
                d["gestion_manual"].append(ident)
            self.son("truco_desactivar", cat="interfaz")
            self._truco_al_quitar(ident)
            return tr("{nombre}: quitado.").format(nombre=t["nombre"])
        if motivo:
            self.app.son("error")
            return motivo
        if ident in _POR_DEFECTO and ident in d.get("gestion_manual", ()):
            d["gestion_manual"].remove(ident)
        if not _puesto(d, ident):
            d["activos"].append(ident)
        self.son("truco_activar", cat="interfaz")
        self.trucos_usar()
        self._truco_al_poner(ident)
        return tr("{nombre}: puesto.").format(nombre=t["nombre"])

    def _truco_al_poner(self, ident):
        if ident in ("ultima_casa_y_tienda", "alquiler_automatico"):
            self.tru()["tienda"] = True
        if ident in ("mejoras_automaticas", "alquiler_automatico", *_CON_MEJORAS):
            mejoras_automaticas.actualizar(self, forzar=True)
        if ident == "sin_bano":
            bano_reaccion.fin_busqueda(self)
            self.j.bano.ganas = 0.0
        if ident == "baterias_infinitas":
            baterias_truco.sincronizar(self)
        if ident == alimentos_infinitos.TRUCO:
            alimentos_infinitos.reiniciar_dia(self)
        if ident in ("progreso_protegido", "fusion_armadura"):
            if ident == "fusion_armadura":
                self.sis.proteccion.fusionar_puesto()
            PP.sincronizar(self)
        if ident == "estres_seguro":
            TS.estres(self)
        if ident == "reservas_fisicas":
            TS.fisico(self)
        if ident == "vehiculo_indestructible" and self.j.veh is not None:
            realismo_vehiculos.al_subir(self, self.j.veh)
        if ident == "obstaculos_jugador":
            from . import trucos_obstaculos
            trucos_obstaculos.sincronizar(self)
        if ident == "nitro_infinito":
            tuneo.mantener_nitro(self)
        if ident in ("sin_necesidades", "sin_suciedad", "aire_infinito"):
            (TS.aire if ident == "aire_infinito" else TS.necesidades)(self)
        elif ident == "negocios_preferidos":
            DN.sincronizar(self)
        if ident == "sin_busqueda" and (self.j.estrellas or self.j.puntos_busqueda):
            self.limpiar_busqueda()
        elif ident == "velocidad_mundo":
            self.tru().setdefault("velocidad", AJ.entero("velocidad_inicial"))
        elif ident in ("crecer_con_bajas", "comer_saciado"):
            self.truco_crecer_sincronizar()

    def _truco_al_quitar(self, ident):
        if ident in ("todos_hechizos", "legado_epocas"):
            _retirar_hechizos_prestados(self)
        if ident == alimentos_infinitos.TRUCO:
            self.tru().pop("alimentos_dia", None)
        if ident in ("recoger_todo", "recoleccion_automatica") and not (
                self.truco("recoger_todo") or self.truco("recoleccion_automatica")):
            self.sis.caidos.limpiar()
        if ident == "negocios_preferidos":
            DN.sincronizar(self)
        if ident == "espiritu_poderes" and posesion_estado.activa(self):
            posesion_estado.sistema(self).vigilar()
        if ident == "doble_mortal":
            self.sis.doble_jugador.retirar()
        if ident == "obstaculos_jugador":
            from . import trucos_obstaculos
            trucos_obstaculos.sincronizar(self)
        if ident in ("crecer_con_bajas", "comer_saciado"):
            self.truco_crecer_sincronizar()
        elif ident == "vehiculos_aliados":
            from . import trucos_mundo
            trucos_mundo.aliados_parar(self)
        elif ident == "volar_con_cualquiera":
            from . import trucos_mundo
            trucos_mundo.volar_sincronizar(self)
        elif ident == "helicopteros_prensa":
            from . import trucos_mundo
            trucos_mundo.prensa_fuera(self, callar=True)

    def truco_hacer(self, ident):
        """Una acción al momento. Devuelve lo dicho (y lo dice)."""
        t = POR_ID.get(ident)
        if t is None or t["tipo"] != A:
            return ""
        motivo = self.trucos_motivo(t)
        if motivo:
            self.app.son("error")
            self.decir(motivo, True)
            return motivo
        if espiritu.observador(self) and ident != "volver_espiritu":
            espiritu_guardas.denegar(self.app)
            return ""
        f = ACCIONES.get(ident)
        try:
            texto = f(self, t) if f else ""
        except _NoSePuede as e:
            self.app.son("error")
            self.decir(str(e), True)
            return str(e)
        self.trucos_usar()
        self.son("truco_accion", cat="interfaz")
        if texto:
            self.decir(texto, True)
        return texto

    def truco_hecho(self, texto, sonido="truco_accion"):
        """Lo que hace un menú de trucos al elegir algo: marca la partida y lo dice."""
        self.trucos_usar()
        if sonido:
            self.son(sonido, cat="interfaz")
        if texto:
            self.decir(texto, True)

    def trucos_estado_txt(self):
        """Para la V y el móvil: si la partida tiene trucos y cuántos hay puestos."""
        d = getattr(self.j, "trucos", None)
        if not isinstance(d, dict) or not d.get("marcada"):
            return ""
        return tr("Partida con trucos, sin logros. Trucos puestos: {n}.").format(n=len(puestos(self)))

    # ------------------------------------------------------------------ enganches: dinero y objetos
    def truco_municion(self, a):
        """¿Esta arma dispara sin gastar? Las de fuego con la munición infinita; los explosivos con los explosivos infinitos."""
        tipo = (a or {}).get("tipo")
        if tipo == "fuego":
            return self.truco("municion_infinita")
        if tipo == "explosivo":
            return self.truco("explosivos_infinitos")
        return False

    def truco_botin(self, a, n):
        """La munición recogida del suelo, de un arma que ya no gasta: se cobra en dinero. Devuelve True si se ha cobrado."""
        if n <= 0 or not self.truco("municion_a_dinero") or not self.truco_municion(a):
            return False
        precio = _num(a.get("precio_balas"), 0) / max(1.0, _num(a.get("balas"), 1))
        euros = max(1, int(round(n * max(1.0, precio))))
        self.j.dinero += euros
        self.son("dinero", cat="interfaz")
        self.decir(tr("Recoges {n} de munición de {arma} y la cambias por {euros} euros.").format(n=n, arma=a["nombre"], euros=euros))
        return True

    def truco_capacidad(self, base):
        if not self.truco("mochila_ilimitada"):
            return base
        return max(base, self.moc_usado() + base)

    def truco_conserva(self):
        return self.truco("conservar_inventario")

    # ------------------------------------------------------------------ enganches: salud y cuerpo
    def truco_espiritu(self):
        return max(0.0, min(AJ("espiritu_max"), _num(self.tru().get("espiritu"), 0.0)))

    def truco_bonus(self):
        """Daño de más, salud máxima de más y práctica ganada con los trucos de crecer (solo cuentan con el truco puesto)."""
        d = self.tru()
        bajas = int(_num(d.get("bajas"), 0)) if self.truco("crecer_con_bajas") else 0
        comidas = int(_num(d.get("comidas"), 0)) if self.truco("comer_saciado") else 0
        return (bajas * AJ("crecer_dano") + comidas * AJ("comer_dano"), int(bajas * AJ("crecer_salud") + comidas * AJ("comer_salud")))

    def truco_crecer_sincronizar(self):
        """La salud máxima de más va y viene con los trucos de crecer; lo ganado no se pierde."""
        d = self.tru()
        _, salud = self.truco_bonus()
        antes = int(_num(d.get("salud_aplicada"), 0))
        if salud != antes:
            j = self.j
            j.salud_max = max(1.0, float(j.salud_max) + salud - antes)
            j.salud = min(j.salud_max, max(0.0, float(j.salud) + max(0, salud - antes)))
            d["salud_aplicada"] = salud

    def _truco_crecer(self, clave, practica):
        d = self.tru()
        d[clave] = int(_num(d.get(clave), 0)) + 1
        for k in list(self.j.hab.keys()):
            self.j.hab[k] = float(self.j.hab.get(k, 0.0)) + practica
        self.truco_crecer_sincronizar()

    def truco_espiritu_letal(self, o):
        """Decidir al impactar, antes de descontar la protección o ganar Espíritu."""
        if (o.muerto or getattr(self, "_cm_autor_npc", None) is not None
                or not self.truco("espiritu_letal") or self.truco_espiritu() < umbral_espiritu()):
            return False
        if isinstance(o, Vehiculo):
            return o is not self.j.veh and (o.hostil or any(
                not q.muerto and q.hostil and not getattr(q, "deportivo", False) and _rival_espiritu(q)
                for q in getattr(o, "pasajeros", ())))
        return _rival_espiritu(o)

    def truco_golpe(self, p, dano, atropello=False, crecimiento_aplicado=False, *, letal=None):
        """El daño que haces a alguien, cambiado por los trucos: crecer, el Espíritu y los atropellos. Devuelve el daño."""
        d = getattr(self.j, "trucos", None)
        if not d or not d.get("activos") or p.muerto or dano <= 0:
            return dano
        autor = getattr(self, "_cm_autor_npc", None)
        if autor is not None:
            return NC.golpe(self, autor, p, dano)
        if atropello and self.truco("atropellos_letales") and p.tipo in ("enemigo", "banda", "policia"):
            return max(dano, p.salud + 1)
        if not _rival_espiritu(p):
            return dano
        if dano > 0 and not crecimiento_aplicado:
            dano += self.truco_bonus()[0]
        if letal is None:
            letal = self.truco_espiritu_letal(p)
        if letal:
            dano = max(dano, p.salud + 1)
        if self.truco("espiritu_vampiro") and dano > 0 and self.truco_espiritu() < AJ("espiritu_max"):
            d["espiritu"] = round(min(AJ("espiritu_max"), self.truco_espiritu() + min(dano, max(0.0, p.salud))), 2)
        return dano

    def truco_golpe_vehiculo(self, v, dano, crecimiento_aplicado=False, *, letal=None):
        """Solo lo llama un impacto real de tu arma, nunca un choque ni un disparo enemigo."""
        if dano <= 0 or v.muerto or v is self.j.veh:
            return dano
        if not crecimiento_aplicado and (self.truco("crecer_con_bajas") or self.truco("comer_saciado")):
            dano += self.truco_bonus()[0]
        if letal is None:
            letal = self.truco_espiritu_letal(v)
        return max(dano, v.salud + 1) if letal else dano

    def truco_explosion(self, e):
        """Una copia del daño base: crecimiento una vez, antes de atenuar por distancia."""
        if (e.get("crecimiento_aplicado") or e.get("dano", 0) <= 0
                or not (self.truco("crecer_con_bajas") or self.truco("comer_saciado"))):
            return e
        return dict(e, dano=e["dano"] + self.truco_bonus()[0], crecimiento_aplicado=True)

    def truco_baja(self, p):
        """Has abatido a alguien: con el truco de crecer, creces."""
        if getattr(p, "inofensivo", False) or getattr(p, "deportivo", False) or p.tipo in ("civil", "aliado", "perro"):
            return
        if self.truco("crecer_con_bajas"):
            self._truco_crecer("bajas", AJ("crecer_practica"))

    def truco_comida(self):
        """Has comido. Sin hambre y con el truco de comer, creces."""
        if self.truco("comer_saciado") and float(self.j.hambre) < 15:
            self._truco_crecer("comidas", AJ("comer_practica"))

    def truco_espiritu_txt(self):
        d = getattr(self.j, "trucos", None)
        if not isinstance(d, dict) or not (d.get("espiritu") or self.truco("espiritu_vampiro") or self.truco("espiritu_letal")):
            return ""
        n = self.truco_espiritu()
        valor = int(n) if float(n).is_integer() else round(n, 2)
        if n < umbral_espiritu() <= valor:
            valor = n
        return tr("Espíritu {n} de {max}.").format(n=valor, max=AJ.entero("espiritu_max"))

    def truco_crecer_txt(self):
        d = self.tru()
        dano, salud = self.truco_bonus()
        return tr("Daño de más: {dano}. Salud máxima de más: {salud}. Enemigos abatidos con el truco: {bajas}. Comidas sin hambre: {comidas}.").format(
            dano=int(dano), salud=salud, bajas=int(_num(d.get("bajas"), 0)), comidas=int(_num(d.get("comidas"), 0)))

    def truco_tiempo(self, dt):
        """El tiempo del mundo con la concentración infinita, la velocidad del mundo y la velocidad del juego de Opciones. Se llama desde _paso_lento."""
        if self.truco("concentracion_infinita"):
            self.j.foco = 100.0
        if self.truco("velocidad_mundo"):
            return dt * trucos_tiempo.porcentaje(self) / 100.0
        # la velocidad del juego como ayuda (1.8.3, accesibilidad.py): el mismo cálculo, pero solo hacia abajo y sin marcar la partida
        from .accesibilidad import factor_mundo
        return dt * factor_mundo(self)

    # ------------------------------------------------------------------ enganches: policía
    def truco_sin_busqueda(self):
        return self.truco("sin_busqueda")

    def truco_no_detienen(self):
        """La policía te iba a detener: con el truco, se le escapa. Devuelve True si no te detienen."""
        if not self.truco("no_detienen"):
            return False
        self.limpiar_busqueda(hablar=False)
        self.son("truco_accion", cat="interfaz")
        self.decir(tr("Los agentes te sueltan sin saber muy bien por qué. Ya no te buscan."), True)
        return True

    # ------------------------------------------------------------------ enganches: combate
    def truco_devolver(self, tirador, a):
        """Un enemigo te dispara: con el truco, el disparo vuelve a él. Devuelve True si ha vuelto."""
        if not self.truco("devolver_disparos") or tirador.muerto:
            return False
        from . import trucos_robo
        if trucos_robo.local(self) and not trucos_robo.antes_de_devolver(self, tirador):
            return False
        self.son("bala_impacto", xy=(tirador.x, tirador.y), ref=10, maxd=150)
        self.danar_persona(tirador, float(a.get("dano", 10)))
        return True

    def truco_objetivos(self, todos):
        """La lista que recorre la Q con el truco de las categorías, o None para la de siempre."""
        if not self.truco("categorias_objetivo"):
            return None
        cat = self.tru().get("cat_objetivo", "enemigos")
        mapa = trucos_armas.activo(self, "alcance_mapa")
        x, y = self.pos()
        if cat == "enemigos":
            return None
        if cat == "mision":
            lista = [q for q in self.personas if not q.muerto and q.tag in ("objetivo", "mision", "evento") and (mapa or q.dist(x, y) < 250)]
            lista += [v for v in self.vehiculos if not v.muerto and v.tag == "objetivo" and v is not self.j.veh]
        elif cat == "personas":
            lista = [q for q in self.personas if not q.muerto and (mapa or q.dist(x, y) < 90)]
        elif cat == "vehiculos":
            lista = [v for v in self.vehiculos if not v.muerto and v is not self.j.veh and (mapa or v.dist(x, y) < 150) and isinstance(v, Vehiculo)]
        else:
            return []                                                    # los objetos van por el GPS (truco_fijar_objeto)
        lista.sort(key=lambda e: e.dist(x, y))
        return lista

    def truco_fijar_objeto(self):
        """La Q con la categoría de objetos: marca en el GPS el siguiente objeto suelto. Devuelve True si se ha encargado."""
        if not self.truco("categorias_objetivo") or self.tru().get("cat_objetivo") != "objetos":
            return False
        x, y = self.pos()
        lista = sorted((o for o in self.objetos if not getattr(o, "recogido", False)), key=lambda o: o.dist(x, y))
        if not lista:
            seleccion_robo.anotar(self, None, "q")
            self.objetivo = None
            self.decir(tr("No hay ningún objeto suelto en la localidad."), True)
            return True
        i = (int(self.tru().get("i_objeto", -1)) + 1) % len(lista)
        self.tru()["i_objeto"] = i
        o = lista[i]
        seleccion_robo.anotar(self, o, "q")
        self.fijar_gps(o.x, o.y, o.nombre, callar=True)
        self.gps["cosa"] = o
        self.objetivo = None
        self.decir(tr("Objeto marcado en el GPS: ") + self.situar(o.x, o.y, o.nombre) + tr('. {n} en total.').format(n=len(lista)), True)
        return True

    def truco_atracables(self, radio):
        """A quién atraca la E con el truco de las categorías, o None para la de siempre (los peatones)."""
        if not self.truco("categorias_atraco"):
            return None
        cat = self.tru().get("cat_atraco", "peatones")
        x, y = self.pos()
        cerca = [q for q in self.personas if not q.muerto and q.dist(x, y) < radio and not getattr(q, "inofensivo", False)]
        filtro = {"peatones": lambda q: q.tipo == "civil",
                  "todos": lambda q: q.tipo not in ("aliado", "perro"),
                  "enemigos": lambda q: q.hostil and q.tipo not in ("aliado", "perro", "civil"),
                  "policias": lambda q: q.tipo == "policia",
                  "bandas": lambda q: q.tipo == "banda" or bool(getattr(q, "banda", None)),
                  "mision": lambda q: q.tag in ("objetivo", "mision", "evento"),
                  "aliados": lambda q: q.tipo in ("aliado", "perro")}.get(cat, lambda q: q.tipo == "civil")
        return [q for q in cerca if filtro(q)]

    def truco_puede_arma_veh(self, a):
        return self.truco("armas_desde_vehiculo")

    def truco_gimnasio(self):
        return self.truco("armas_gimnasio")

    def truco_usar_arma(self, a):
        """Space o Control con una de las armas de los trucos. Devuelve True si se ha encargado."""
        if not a.get("truco"):
            return False
        from . import trucos_mundo
        return trucos_mundo.usar_arma(self, a)

    # ------------------------------------------------------------------ enganches: vehículos
    def truco_veh_intacto(self, v):
        return (bool(getattr(v, "vehiculo_inventario", None))
                or v is not None and v is self.j.veh and self.truco("vehiculo_indestructible") or NC.vehiculo(self, v))

    def truco_sin_gasto(self, v):
        return (v is not None and v is self.j.veh and self.truco("combustible_infinito")) or NC.vehiculo(self, v, "combustible_infinito")

    def truco_entrar(self, *, eleccion=False):
        """La F con un vehículo fijado lejos: te sube a él. Devuelve True si se ha encargado."""
        if not self.truco("entrar_en_cualquiera"):
            return False
        expresa, o = seleccion_robo.vehiculo_para_f(self)
        if not expresa:
            o = self.objetivo
            if not isinstance(o, Vehiculo) or o.muerto or o is self.j.veh or o not in self.vehiculos:
                gps = self.gps or {}
                o = gps.get("sigue") or gps.get("cosa")
        if not isinstance(o, Vehiculo) or o.muerto or o.salud <= 0 or o is self.j.veh or o not in self.vehiculos:
            return False
        if eleccion and pasaje.elegir(self, o, lambda: self._tomar_mandos_remoto(o), remoto=True):
            return True
        return self._tomar_mandos_remoto(o)

    def _tomar_mandos_remoto(self, o):
        if self.sis.rutinas_vehiculos.rechazar(o, tomar_mandos=True):
            return True
        # La F a distancia también pide la llave o propone el turno antes de tocar el vehículo.
        if self.sis.vehiculo_puerta.al_entrar(o, remoto=True):
            return True
        pacifico = pacifismo.activo(self)
        autorizado = self._vehiculo_autorizado(o)
        if pacifico and not autorizado:
            return pacifismo.avisar(self)
        if self.j.veh is not None:
            self.salir_vehiculo(forzado=True)
        self.sis.rutinas_vehiculos.desembarcar(o)
        if not pacifico and getattr(o, "pasajeros", None) and not realismo_vehiculos.consentimiento(self, o):
            self.bajar_enemigos(o)
        o.cerrado = False
        o.vel = 0.0
        self.j.x, self.j.y = self.mundo.punto_libre(o.x, o.y)
        self.objetivo = None
        self.son("teletransporte", cat="interfaz")
        self._subir(o, not autorizado and not self.es_mio(o))
        self.trucos_usar()
        aviso = acompanantes_comunidad.reunir(self) if self.j.veh is o else ""
        self.decir(tr("Te subes a {nombre}.").format(nombre=o.nombre) + aviso, True)
        return True

    def truco_en_vehiculo_al_sitio(self):
        return self.truco("edificios_desde_vehiculo")

    def truco_pilotar(self, v, dt, teclas):
        from . import trucos_mundo
        return trucos_mundo.pilotar(self, v, dt, teclas)

    # ------------------------------------------------------------------ enganches: mundo
    def truco_u(self, al_teletransportar=None):
        """Mayúsculas U, a pie o dentro de un vehículo. True si se ha encargado."""
        if not self.truco("teletransporte_u"):
            return False
        try:
            texto = _ir_al_objetivo(self)
        except _NoSePuede as e:
            self.app.son("error")
            self.decir(str(e), True)
            return True                                         # no empieza un paseo ni da media vuelta al fallar
        self.trucos_usar()
        if al_teletransportar is not None:
            al_teletransportar()
        self.decir(texto, True)
        return True

    # ------------------------------------------------------------------ enganches: propiedades, estudios y bandas
    def truco_estudiar(self):
        return self.truco("estudiar_sin_espera")

    def truco_admision(self):
        return self.truco("admision_libre")

    def truco_sin_prestigio(self):
        return self.truco("negocios_sin_prestigio")

    def truco_ultima_casa(self):
        return self.truco("ultima_casa_y_tienda")

    def truco_proteger_barrio(self):
        """¿Se salva el barrio que ibas a perder? Con el truco, sí, salvo que hayas caído a manos de una banda."""
        if not self.truco("territorios_protegidos"):
            return False
        self.son("truco_accion", cat="interfaz")
        self.decir(tr("Tus barrios aguantan: nadie te los quita mientras no caigas a manos de una banda."))
        return True

    def truco_guerra_se_va(self):
        """Te vas de una guerra de barrio (cambias de localidad o te detienen): con el truco, queda pendiente."""
        from . import guerras_persistentes
        return guerras_persistentes.guardar(self)

    def truco_opciones_negocio(self, l, Opcion, cerrar):
        from . import trucos_mundo
        return trucos_mundo.opciones_negocio(self, l, Opcion, cerrar)

    def truco_conservar(self, viejo):
        """Al empezar de nuevo conservando lo ganado: si la partida de la que vienes tenía el truco de conservar los estudios."""
        vt = viejo.get("trucos") if isinstance(viejo.get("trucos"), dict) else {}
        if not self.cfg["permitir_trucos"] or "partida_nueva_con_estudios" not in (vt.get("activos") or []) or "partida_nueva_con_estudios" not in POR_ID:
            return ""
        j = self.j
        for k in ("titulos", "universidad", "empresa"):
            if k in viejo and hasattr(j, k):
                setattr(j, k, viejo[k])
        d = self.tru()
        for k in ("activos", "bajas", "comidas", "espiritu", "velocidad", "cat_objetivo", "cat_atraco", "tienda"):
            if k in vt:
                d[k] = vt[k]
        d["salud_aplicada"] = 0
        d["marcada"] = True
        d["avisado"] = True
        world_news.carry_over(self, viejo)
        tienda_portatil.carry_over(self, viejo)
        self.truco_crecer_sincronizar()
        return tr("Te llevas también tus títulos, la universidad, las mejoras de tus negocios y lo ganado con los trucos. La partida sigue marcada con trucos.")

    def trucos_noticias(self):
        """Lo que ha pasado en tu partida, para la radio y el informativo de la tele (con el truco de las noticias)."""
        from . import desapariciones_noticias
        propias = desapariciones_noticias.titulares(self, 2)
        if not self.truco("noticias_mundo"):
            return propias[:3]
        from . import trucos_mundo
        return list(dict.fromkeys(propias + trucos_mundo.titulares(self, 2)))[:3]

    # ------------------------------------------------------------------ cada fotograma y cada día
    def actualizar_trucos(self, dt):
        if espiritu.observador(self):
            return
        from . import trucos_mundo
        d = getattr(self.j, "trucos", None)
        if not d:
            if self.objetos:
                trucos_mundo._recoger(self)
            return
        if "todos_hechizos" in d.get("activos", ()) and not self.truco("todos_hechizos"):
            _retirar_hechizos_prestados(self)
        trucos_mundo.paso(self, dt)

    def dia_trucos(self):
        d = getattr(self.j, "trucos", None)
        if not d:
            return
        alimentos_infinitos.dia(self)
        from . import trucos_mundo
        trucos_mundo.dia(self)


class _NoSePuede(Exception):
    """Una acción que ahora no se puede hacer: se dice el motivo y no marca la partida."""


def _veh_cerca(p):
    """El vehículo en el que vas o, si no, el último que dejaste."""
    v = p.j.veh or getattr(p, "ultimo_veh", None)
    if v is None or getattr(v, "muerto", False) or v not in p.vehiculos:
        raise _NoSePuede(tr("No vas en ningún vehículo."))
    return v


def _admite_salto(mapa, v, xy):
    """Un punto navegable para el mismo vehículo, sin abandonarlo en la orilla."""
    if v is None and mapa.tipo == "mar":
        return mapa.superficie(*xy) in ("agua", "arena")
    if v is not None and v.modelo.get("vuela"):
        return True
    if v is not None and v.modelo.get("barco"):
        return mapa.transitable(*xy) if mapa.tipo == "mar" else mapa.superficie(*xy) == "agua"
    return mapa.transitable(*xy)


def _salto_entre_mapas(p, mapa, xy):
    """Cruzar una localidad usa la transición normal. Los portales tienen su propia entrada."""
    if (not partida_local(p) or p.interior or p.transicion or p.jus_preso()
            or p.mundo.tipo not in ("ciudad", "pueblo") or mapa.tipo not in ("ciudad", "pueblo")
            or epocas.epoca_mapa(p, mapa) != epocas.actual(p)
            or not _admite_salto(mapa, p.j.veh, xy)):
        return False
    jugador = p.j
    if movilidad_personal.activo(p):
        if not movilidad_personal.viajar(p, mapa.id, *xy):
            raise _NoSePuede(tr("Ese destino no está disponible."))
    else:
        p.cambiar_mapa(mapa.id, *xy)
    if p.mundo is not mapa or p.j is not jugador:
        raise _NoSePuede(tr("Ese destino no está disponible."))
    return True


def _paso_util(mapa, v, origen, destino, ruta):
    """No repetir un cruce ni perder terreno aunque el GPS conserve una ruta antigua."""
    distancia = math.dist(origen, destino)
    pasos = (xy for xy in ruta if math.dist(xy, destino) < distancia and _admite_salto(mapa, v, xy))
    return min(pasos, key=lambda xy: math.dist(xy, destino), default=None)


def _destino_gps(p, g):
    """El destino final puede ser un marcador, no el lugar vecino que sirve para trazar la ruta."""
    if g.get("mapa", p.mundo.id) != p.mundo.id:
        raise _NoSePuede(tr("Ese destino no está disponible."))
    marca = g.get("final_marca")
    if marca and marca.get("base_rival"):
        if not p.sis.sedes.marca_vigente(marca):
            raise _NoSePuede(tr("Ese destino no está disponible."))
        if marca.get("mapa") == p.mundo.id:
            p.sis.sedes.colocar(forzar=True)
    final = g.get("final")
    lugar = p.lug(final) if final else p._lugar_del_gps()
    if final and lugar is None:
        raise _NoSePuede(tr("Ese destino no está disponible."))
    # La cabina es exterior, incluso si el establecimiento contiguo no abre.
    cabina = not final and lugar and g.get("cabina") == lugar.id and servicios_calle.cabina(lugar)
    if lugar is not None and not cabina:
        motivo = epocas.motivo_destino(p, lugar)
        if motivo:
            raise _NoSePuede(motivo)
    if final:
        mapa = p.mapas[lugar.mapa]
        if marca and marca.get("mapa") == mapa.id:
            xy, nombre = (marca["x"], marca["y"]), marca["nombre"]
        else:
            xy, nombre = (lugar.x, lugar.y), lugar.nombre
        if mapa is p.mundo or _salto_entre_mapas(p, mapa, xy):
            return xy, nombre
        # Si la propia puerta está obstruida, desde la salida de carretera se puede
        # avanzar hasta un cruce útil al otro lado. No se saltan ferris ni portales.
        salida = p._lugar_del_gps()
        if (salida and salida.tipo == "salida" and math.dist(p.pos(), g["dest"]) < 0.5
                and mapa.tipo in ("ciudad", "pueblo")):
            entrada = p.lug(salida.get("a_lugar"))
            if entrada and entrada.mapa == mapa.id:
                origen = (entrada.x, entrada.y)
                paso = _paso_util(mapa, p.j.veh, origen, xy, mapa.ruta(*origen, *xy))
                if paso is not None and _salto_entre_mapas(p, mapa, paso):
                    return paso, mapa.describir(*paso)
    destino = tuple(g["dest"])
    if _admite_salto(p.mundo, p.j.veh, destino):
        if final and math.dist(p.pos(), destino) < 0.5:
            raise _NoSePuede(p.pista_de_llegada(p._lugar_del_gps()) or tr("Pulsa Intro para continuar el viaje."))
        return destino, g.get("nombre") or tr("el destino")
    # Solo se usa un punto de la ruta si acerca al jugador. El GPS conserva su
    # destino para volver a probarlo aunque el reloj esté detenido.
    distancia = math.dist(p.pos(), destino)
    paso = _paso_util(p.mundo, p.j.veh, p.pos(), destino, g.get("ruta", ()))
    if paso is not None:
        return paso, p.mundo.describir(*paso)
    if p.j.veh is None:
        libre = p.mundo.punto_libre(*destino)
        if math.dist(libre, destino) < distancia and _admite_salto(p.mundo, None, libre):
            return libre, p.mundo.describir(*libre)
        raise _NoSePuede(tr("Ese destino no está disponible."))
    return destino, g.get("nombre") or tr("el destino")


def _ir_al_objetivo(p):
    """La última elección explícita prevalece sobre el GPS automático."""
    elegida, o = seleccion_robo.estado(p)
    if elegida and not seleccion_robo.ruta_elegida(p):
        if o is None:
            raise _NoSePuede(tr("La selección ya no está disponible. Elige de nuevo con Q, Tabulador o B."))
        x, y, nombre = o.x, o.y, o.nombre
    elif p.gps:
        sigue = p.gps.get("sigue") or p.gps.get("cosa")
        if sigue is not None and hasattr(sigue, "x"):
            x, y = sigue.x, sigue.y
            nombre = p.gps.get("nombre") or tr("el destino")
        else:
            (x, y), nombre = _destino_gps(p, p.gps)
    else:
        raise _NoSePuede(tr("No tienes nada fijado con la Q ni ningún destino en el GPS."))
    v = p.j.veh
    if v is not None:
        if not _admite_salto(p.mundo, v, (x, y)):
            if v.modelo.get("barco"):
                raise _NoSePuede(tr("Ese destino no está en el agua. El barco se queda contigo donde está."))
            raise _NoSePuede(tr("No hay sitio para el vehículo en ese destino. Sigues dentro, en el mismo lugar."))
        destino = (x, y) if v.modelo.get("vuela") or v.modelo.get("barco") else p.mundo.punto_libre(x, y)
        v.x, v.y = destino
        p.j.x, p.j.y = destino
        v.vel = 0.0
        v.aviso_cruce = None
        v._truco_ruta_clave = None
        for q in p.personas:
            if p._va_contigo(q) or q in (getattr(v, "pasajeros", None) or []):
                q.x, q.y = destino
        remolque = getattr(v, "remolque", None)
        if remolque is not None and not remolque.muerto:
            p._vc_poner_detras(v, remolque)
        if v.canal is not None:
            v.canal.mover(*destino)
    elif p.mundo.tipo == "mar" and _admite_salto(p.mundo, None, (x, y)):
        p.j.x, p.j.y = x, y
        if p.mundo.superficie(x, y) == "arena":
            p._fin_agua()
    else:
        p.teletransportar(x, y)
    if hasattr(p, "parar_paseo"):
        p.parar_paseo()
    p.son("teletransporte", cat="interfaz")
    p.cruce_act = p.mundo.cruce(*p.pos())
    p.lugar_act = p.lugar_cercano(7)
    return tr("Apareces en {nombre}.").format(nombre=nombre) + acompanantes_comunidad.reunir(p)


# ====================================================================== las acciones al momento
def _a_dar_dinero(p, t):
    n = cantidad(t, 10000)
    p.j.dinero += n
    credito_estudios.amortizar(p, n)
    p.son("dinero", cat="interfaz")
    return tr("Recibes {n} euros. Llevas {d}.").format(n=n, d=p.j.dinero)


def _a_dar_billon(p, t):
    importe_billon = 1_000_000_000_000
    p.j.dinero += importe_billon
    cobrado = credito_estudios.amortizar(p, importe_billon)
    p.son("dinero", cat="interfaz")
    if cobrado:
        return tr("Un billón en efectivo. Destinas {pago} a estudios. Llevas {saldo}.").format(
            pago=euros(cobrado), saldo=euros(p.j.dinero))
    return tr("Recibes un billón en efectivo. Llevas {saldo}.").format(saldo=euros(p.j.dinero))


def _a_dar_banco(p, t):
    n = cantidad(t, 50000)
    p.j.banco += n
    credito_estudios.amortizar(p, n, banco=True)
    return tr("Entran {n} euros en tu cuenta. Tienes {b} en el banco.").format(n=n, b=p.j.banco)


def _a_soltar_maletin(p, t):
    n = max(1, cantidad(t, 1000))
    x, y = p.pos()
    o = Objeto("dinero", tr("Maletín con {n} euros").format(n=n), *p.mundo.punto_libre(x + 1.5, y))
    o.valor = n
    p.objetos.append(o)
    return tr("Cae a tus pies un maletín con {n} euros. Recógelo con Intro.").format(n=n)


def _armas_de_verdad(p):
    return [a for a in p.datos["armas"] if a.get("id") != "punos" and not a.get("truco")]


def _a_todas_las_armas(p, t):
    from .defensa_propia import local
    n = cantidad(t, 200)
    nuevas = mejoras = 0
    solitario = local(p)
    armas = p.armas_d.values() if solitario else _armas_de_verdad(p)
    for a in armas:
        ident = a["id"]
        if a.get("reliquia") and not armas_epocas.disponible(p):
            continue
        if ident == "punos" or trucos_armas.pendiente(p, ident):
            continue
        nueva = ident not in p.j.armas
        mio = p.j.armas.setdefault(ident, {})
        faltan = mejoras_inventario.pendientes(a, mio)
        for clave in faltan:
            mio[clave] = True
        mejoras += len(faltan)
        if nueva:
            nuevas += 1
            cap = p.capacidad(ident) if "ampliado" in faltan else int(_num(a.get("cargador"), 0))
            mio.update(cargador=cap, reserva=max(n, cap * 4) if a.get("tipo") in ("fuego", "explosivo") else 0)
    ediciones = ediciones_frente.conceder(p) if solitario and p.datos.get("coleccion_frente") else 0
    if solitario and "fs_fusil" in p.armas_d:
        ediciones += equipo_frente.todos(p)
    if not (nuevas or mejoras or ediciones):
        raise _NoSePuede(tr("Ya tienes todas las armas y sus mejoras compatibles."))
    texto = tr("Armas nuevas, {n}. Mejoras añadidas, {m}. Abre I y elige Armas.").format(n=nuevas, m=mejoras)
    if ediciones:
        texto += " " + tr("Fichas nuevas de Frente Sonoro, {n}.").format(n=ediciones)
    return texto


def _a_llenar_municion(p, t):
    n = cantidad(t, 200)
    llenas = 0
    for ident, m in p.j.armas.items():
        a = p.armas_d.get(ident) or {}
        if a.get("tipo") in ("fuego", "explosivo"):
            m["cargador"] = max(int(m.get("cargador", 0)), p.capacidad(ident))
            m["reserva"] = int(m.get("reserva", 0)) + n
            llenas += 1
        elif a.get("tipo") == "defensa":
            m["cargador"] = max(int(m.get("cargador", 0)), int(_num(a.get("cargador"), 0)))
            llenas += 1
    if not llenas:
        raise _NoSePuede(tr("No llevas ningún arma que use munición."))
    return tr("Munición llena en tus {n} armas.").format(n=llenas)


def _a_objetos(clave, serie):
    def f(p, t):
        n = max(1, cantidad(t, serie))
        p.j.objetos[clave] = int(p.j.objetos.get(clave, 0)) + n
        return {"botiquin": tr("Tienes {n} botiquines más. Llevas {t}."), "ganzua": tr("Tienes {n} ganzúas más. Llevas {t}.")}[clave].format(n=n, t=p.j.objetos[clave])
    return f


def _a_dar_chaleco(p, t):
    return p.sis.proteccion.chaleco_nuevo()


def _a_mochila_grande(p, t):
    if getattr(p.j, "mochila_grande", False):
        raise _NoSePuede(tr("Ya tienes la mochila grande."))
    p.j.mochila_grande = True
    return tr("Ya tienes la mochila grande. {txt}.").format(txt=p.moc_txt())


def _a_limpiar_robados(p, t):
    n = 0
    for x in p.j.mochila:
        if x.get("robado"):
            x["robado"] = False
            n += 1
    if not n:
        raise _NoSePuede(tr("No llevas nada robado en la mochila."))
    return tr("{n} cosas de tu mochila ya no constan como robadas.").format(n=n)


def _a_curar(p, t):
    j = p.j
    j.salud = float(j.salud_max)
    p.sis.proteccion.como_nueva()
    j.foco = 100.0
    j.animo = max(float(j.animo), 80.0)
    p.aguante = 100.0
    p.aire = 100.0
    if hasattr(p, "vc_curar_lesion"):
        p.vc_curar_lesion(hablar=False)
    return tr("Te curas del todo. Salud {s}.").format(s=int(j.salud))


def _a_llenar_necesidades(p, t):
    j = p.j
    j.hambre = j.sed = j.sueno = j.suciedad = 0.0
    return tr("Como recién comid[o|a], bebid[o|a], dormid[o|a] y duchad[o|a].")


def _a_max_habilidades(p, t):
    from .extras2 import HABILIDADES
    for k in set(HABILIDADES) | set(p.j.hab):
        p.j.hab[k] = max(float(p.j.hab.get(k, 0.0)), 6000.0)
    p.j.cocina_practica = 100.0
    return tr("Todas tus habilidades están en el nivel diez.")


def _a_adoptar_perro(p, t):
    j = p.j
    if p.mundo.tipo == "mar":
        raise _NoSePuede(tr("En mitad del mar no hay perros que adoptar."))
    nuevo = not j.perro
    j.perro = j.perro or tr("Rayo")
    j.perro_hambre = 0.0
    j.perro_confianza = 100.0
    j.perro_en_casa = False
    if p.perro() is None:
        p.crear_perro()
    return tr("Adoptas a {n}: viene a tu lado moviendo la cola.").format(n=j.perro) if nuevo else tr("{n} viene a tu lado, sin hambre y feliz de verte.").format(n=j.perro)


def _a_quitar_busqueda(p, t):
    if not p.j.estrellas and not p.j.puntos_busqueda:
        raise _NoSePuede(tr("La policía no te busca."))
    p.limpiar_busqueda(hablar=False)
    return tr("La policía deja de buscarte.")


def _a_borrar_antecedentes(p, t):
    j = p.j
    j.antecedentes = []
    if isinstance(j.honra, dict):
        for k in ("sospecha", "negro", "deuda"):
            if k in j.honra:
                j.honra[k] = 0
    j.cargos_helicoptero = 0
    if j.estrellas or j.puntos_busqueda:
        p.limpiar_busqueda(hablar=False)
    return tr("Tu ficha queda limpia: sin antecedentes.")


def _a_llamar_patrulla(p, t):
    if p.cfg["sin_policia"] or not p.mundo.policia:
        raise _NoSePuede(tr("Aquí no hay policía."))
    p._llegar_patrulla(*p.pos())
    return tr("Viene una patrulla hacia aquí.")


def _a_llamar_helicoptero(p, t):
    if p.cfg["sin_policia"] or not p.mundo.policia or "helicoptero" not in p.modelos:
        raise _NoSePuede(tr("Aquí no hay helicóptero de la policía."))
    if not p.heli_activo():
        raise _NoSePuede(tr("Aquí no puede venir el helicóptero de la policía."))
    if p.heli is not None:
        raise _NoSePuede(tr("El helicóptero ya está aquí."))
    p.j.puntos_busqueda = max(p.j.puntos_busqueda, 20)
    p.j.estrellas = 5
    p._heli_llega()
    return tr("Cinco estrellas, y llega el helicóptero de la policía.")


def _a_quitar_helicoptero(p, t):
    if p.heli is None:
        raise _NoSePuede(tr("No te sigue ningún helicóptero."))
    p._heli_fuera()
    return tr("El helicóptero se marcha.")


def _a_limpiar_vetos(p, t):
    p.atracadas.clear()
    p.j.locales_vetados.clear()
    if isinstance(getattr(p.j, "proveedores", None), dict):
        p.j.proveedores.clear()
    return tr("Los locales y los bancos que atracaste vuelven a atenderte.")


def _quitar_personas(p, cond):
    n = 0
    for q in list(p.personas):
        if cond(q):
            if p.objetivo is q:
                p.objetivo = None
            if getattr(q, "canal", None) is not None:
                q.canal.parar()
            q.muerto, q.salud = True, 0.0     # que cuente como fuera en las misiones, las guerras y el GPS (1.8.3)
            p.personas.remove(q)
            n += 1
    return n


def _a_eliminar_hostiles(p, t):
    n = _quitar_personas(p, lambda q: q.hostil and not q.muerto and q.tipo not in ("aliado", "perro", "policia"))
    if not n:
        raise _NoSePuede(tr("No hay nadie atacándote en la localidad."))
    return tr("Desaparecen {n} enemigos.").format(n=n)


def _a_pacificar(p, t):
    x, y = p.pos()
    n = 0
    for q in p.personas:
        if q.hostil and not q.muerto and q.tipo not in ("aliado", "perro", "policia") and q.dist(x, y) < 150:
            q.hostil = False
            q.agresor = False
            q.estado = "quieto"
            n += 1
    if p.j.estrellas:
        p.limpiar_busqueda(hablar=False)
        n += 1
    if not n:
        raise _NoSePuede(tr("Nadie te está atacando."))
    return tr("Todos se calman y bajan las armas.")


def _a_quitar_caidos(p, t):
    n = p.sis.caidos.limpiar()
    n += _quitar_personas(p, lambda q: q.muerto)
    if not n:
        raise _NoSePuede(tr("No hay nadie caído."))
    return tr("Se retiran {n} caídos.").format(n=n)


def _a_despejar_civiles(p, t):
    n = _quitar_personas(p, lambda q: q.tipo == "civil" and q.tag is None)
    if not n:
        raise _NoSePuede(tr("No hay gente de la calle en la localidad."))
    return tr("La calle se vacía: se van {n} personas.").format(n=n)


def _a_reparar_vehiculo(p, t):
    v = _veh_cerca(p)
    reparar(v)
    return tr("{nombre} queda como nuevo.").format(nombre=v.nombre)


def reparar(v):
    v.salud = float(v.salud_max)
    v.ardiendo = -1.0
    for key in ("_world_fire_attached", "_world_fire_owner", "_world_fire_blame", "_world_fire_exploded", "_gp_causa", "_tr_alcance_area"):
        v.__dict__.pop(key, None)
    v.__dict__.pop("_tr_obstaculo_proteccion", None)
    if getattr(v, "fuego", None) is not None:
        v.fuego.parar()
        v.fuego = None
    v.pinchada = False


def _a_llenar_combustible(p, t):
    v = _veh_cerca(p)
    cap = combustible.capacidad(v)
    if cap > 0:
        v.litros = cap
    v.seco = False
    if getattr(v, "queroseno", None) is not None or v.modelo.get("vuela"):
        v.queroseno = 100.0
    return tr("Depósito lleno.")


def _a_quitar_averias(p, t):
    v = _veh_cerca(p)
    p.pasar_revision(v)
    return tr("{nombre}: revisado y sin averías.").format(nombre=v.nombre)


def _a_mejoras_al_maximo(p, t):
    v = p.j.veh
    if v is None:
        raise _NoSePuede(tr("Súbete antes al vehículo que quieras mejorar."))
    if v.modelo.get("barco"):
        if not astillero.activo(p):
            raise _NoSePuede(tr("Los barcos se mejoran en el astillero, y está apagado en Opciones."))
        if getattr(v, "vehiculo_inventario", None) and p.es_mio(v):
            cambiado = _barco_portatil(p, v)
        elif p.ast_mio(v):
            cambiado = _barco_al_maximo(p, v)
        else:
            raise _NoSePuede(tr("Este barco no es tuyo: el astillero solo trabaja en los barcos que compras en una náutica."))
        if not cambiado:
            raise _NoSePuede(tr("{nombre} ya lleva todas las mejoras del astillero al máximo.").format(nombre=v.nombre))
        return tr("{nombre} lleva todas las mejoras del astillero al máximo. Se guardan con tu barco.").format(nombre=v.nombre)
    cambiado = _vivo_al_maximo(p, v) or v.salud < v.salud_max
    v.salud = v.salud_max
    VI.sincronizar(p, v)
    suyo = ajustes_vehiculo.registrar(p, v)      # como en el taller: lo que mejoras es tuyo y no se pierde en la calle
    if suyo:
        v.robado = False
    elif not cambiado:
        raise _NoSePuede(tr("{nombre} ya lleva todas las mejoras del taller al máximo.").format(nombre=v.nombre))
    return (tr("{nombre} lleva todas las mejoras del taller al máximo.").format(nombre=v.nombre)
            + (" " + tr("Queda a tu nombre: se guarda con sus mejoras y lo tienes en Mis vehículos.") if suyo else ""))


def _vivo_al_maximo(p, v):
    """Un vehículo de la calle con todas las mejoras del taller que le valen al máximo. True si ha cambiado algo."""
    nuevas = tuneo.al_maximo(p, getattr(v, "_truco_modelo", None) or v.modelo, getattr(v, "mejoras", None))
    faltaba = max(0.0, v.salud_max - v.salud)
    ajustado = ajustes_vehiculo.al_maximo(v)
    if not ajustado and nuevas == dict(getattr(v, "mejoras", None) or {}):
        return False
    sistemas.poner(v, nuevas)
    v.salud = max(0.0, v.salud_max - faltaba)                    # conservar los daños al cambiar la base y el blindaje
    if v.canal and v is p.j.veh:                                # el escape nuevo se oye ya
        v.canal.volumen(0.42 * sistemas.factor_motor_volumen(v))
    return True


def _barco_al_maximo(p, v=None, b=None):
    """Tu barco (el que llevas, o su ficha en un amarre) con todas las mejoras del astillero al máximo. True si ha cambiado."""
    b = p.j.barco_actual if b is None else b
    nuevas = astillero.al_maximo(b.get("astillero"))
    if nuevas == dict(b.get("astillero") or {}):
        return False
    b["astillero"] = nuevas                                     # en su ficha: al amarrarlo y al guardar la partida, siguen
    if v is not None:
        antes = float(v.salud_max)
        v.mejoras_barco = dict(nuevas)
        v.salud_max = float(v.modelo["salud"]) * sistemas.factor_blindaje(v)
        v.salud = min(v.salud_max, float(v.salud) + max(0.0, v.salud_max - antes))
        v.deposito_barco = astillero.deposito(v.modelo)
    return True


def _ficha_al_maximo(p, f):
    """Un vehículo tuyo guardado como ficha (en un garaje, un hangar o aparcado en otra localidad) con las mejoras al
    máximo. La resistencia que gana con el blindaje se le suma, como al montarlo en el taller. True si ha cambiado."""
    modelo = p.modelos.get(f.get("modelo"))
    if modelo is None:
        return False
    antes = dict(f.get("mejoras") or {})
    nuevas = tuneo.al_maximo(p, modelo, antes)
    previo = vehiculo_ajustado.limpio(f.get("ajuste") or f.get("ajustes_truco"))
    ajuste = dict(previo, **ajustes_vehiculo.maximos(dict(modelo, **previo)))
    if nuevas == antes and ajuste == previo:
        return False
    original = float(previo.get("salud", modelo["salud"])) * sistemas.factor_blindaje(SimpleNamespace(mejoras=antes))
    maximo = float(ajuste.get("salud", modelo["salud"])) * sistemas.factor_blindaje(SimpleNamespace(mejoras=nuevas))
    try:
        salud = float(f.get("salud", original))
    except (TypeError, ValueError):
        salud = original
    f.update(mejoras=nuevas, ajuste=ajuste, ajustes_truco=dict(ajuste), salud=min(maximo, salud + max(0.0, maximo - original)))
    return True


def _barco_portatil(p, v):
    b = getattr(v, "_barco_inventario", None) or {"modelo": v.vehiculo_inventario, "nombre": v.nombre}
    v._barco_inventario = b
    cambiado = _barco_al_maximo(p, v, b)
    VI.sincronizar(p, v)
    return cambiado


def _inventario_al_maximo(p):
    """Una vez por unidad, incluso prestada. La ficha de la que conduces se actualiza desde el vehículo."""
    if not vehicle_conversion.local(p):
        return
    v = p.j.veh
    for modelo, f in VI.registros(p).items():
        if not isinstance(f, dict) or modelo not in p.modelos or not isinstance(f.get("datos"), dict):
            continue
        mo, d = p.modelos[modelo], f["datos"]
        barco = mo.get("barco")
        if barco and not astillero.activo(p):
            continue
        if getattr(v, "vehiculo_inventario", None) == modelo:
            if barco:
                yield _barco_portatil(p, v)
            else:
                cambiado = _vivo_al_maximo(p, v)
                VI.sincronizar(p, v)
                yield cambiado
            continue
        if barco:
            b = d.setdefault("barco", {"modelo": modelo, "nombre": f["nombre"]})
            cambiado = _barco_al_maximo(p, b=b)
        else:
            cambiado = _ficha_al_maximo(p, d)
        if cambiado:
            base = vehiculo_ajustado.limpio(d.get("ajuste") or d.get("ajustes_truco")).get("salud", mo["salud"])
            equipo = SimpleNamespace(mejoras=d.get("mejoras") or {}, mejoras_barco=(d.get("barco") or {}).get("astillero"))
            maximo = float(base) * sistemas.factor_blindaje(equipo)
            if barco:
                d["salud"] = b["salud"] = min(maximo, f["salud"] + max(0.0, maximo - f["salud_max"]))
            f.update(salud=d["salud"], salud_max=maximo)
        yield cambiado


def _a_mejoras_al_maximo_todos(p, t):
    j = p.j
    hay = cambiados = 0
    for v in p.mis_vivos():                                     # en la calle de esta localidad, también el que llevas
        hay += 1
        cambiados += _vivo_al_maximo(p, v)
    for cambiado in _inventario_al_maximo(p):
        hay += 1
        cambiados += cambiado
    fichas = list(p.mis_lejos) + [f for g in j.garajes.values() for f in g]
    fichas += [f for h in (getattr(j, "hangares", None) or {}).values() if isinstance(h, dict) for f in h.get("naves") or []]
    for f in fichas:
        if isinstance(f, dict):
            hay += 1
            cambiados += _ficha_al_maximo(p, f)
    if astillero.activo(p):                                     # los barcos: el que llevas y los amarrados
        v = j.veh if p.ast_mio(j.veh) else None
        if j.barco_actual:
            hay += 1
            cambiados += _barco_al_maximo(p, v)
        for b in j.barcos:
            if isinstance(b, dict):
                hay += 1
                cambiados += _barco_al_maximo(p, b=b)
    if not hay:
        raise _NoSePuede(tr("No tienes ningún vehículo: los que compras, los que mejoras en el taller y los que haces tuyos salen en Mis vehículos."))
    if not cambiados:
        raise _NoSePuede(tr("Todos tus vehículos llevan ya todas las mejoras al máximo."))
    if cambiados == 1:
        return tr("Un vehículo tuyo lleva ahora todas las mejoras al máximo, y se guarda así con la partida.")
    return tr("{n} vehículos tuyos llevan ahora todas las mejoras al máximo. Se incluyen los del inventario, aunque los hayas prestado. Los cambios se guardan con la partida.").format(n=cambiados)


def _a_hacer_mio(p, t):
    v = p.j.veh or (p.objetivo if isinstance(p.objetivo, Vehiculo) and not p.objetivo.muerto else None)
    if v is None:
        raise _NoSePuede(tr("Súbete a un vehículo o fíjalo con la Q."))
    if getattr(v, "vehiculo_inventario", None):
        raise _NoSePuede(tr("Ese vehículo ya es tuyo.") if p.es_mio(v) else p.motivo_ajeno(v))
    if p.sis.rutinas_vehiculos.protegido(v):
        raise _NoSePuede(tr("Ese vehículo pertenece a alguien de tu núcleo. No puedes tomar sus pertenencias."))
    if v is not p.j.veh and NC.blanco_protegido(p, v):
        raise _NoSePuede(tr("No puedes actuar contra alguien de tu núcleo leal."))
    if p.es_mio(v):
        raise _NoSePuede(tr("Ese vehículo ya es tuyo."))
    p.hacer_mio(v, callar=True)
    return tr("{nombre} ya es tuyo: está en Mis vehículos.").format(nombre=v.nombre)


def _a_explotar_fijado(p, t):
    o = p.objetivo
    if getattr(o, "vehiculo_inventario", None):
        raise _NoSePuede(p.motivo_ajeno(o))
    if not isinstance(o, Vehiculo) or o.muerto or o is p.j.veh:
        raise _NoSePuede(tr("Fija antes con la Q un vehículo que no sea el tuyo."))
    if p.sis.rutinas_vehiculos.protegido(o):
        raise _NoSePuede(tr("Ese vehículo pertenece a alguien de tu núcleo. No puedes tomar sus pertenencias."))
    if NC.blanco_protegido(p, o):
        raise _NoSePuede(tr("No puedes actuar contra alguien de tu núcleo leal."))
    p.explotar(o)
    return ""


def _a_limpiar_trafico(p, t):
    n = 0
    for v in list(p.vehiculos):
        if (v is not p.j.veh and not p.es_mio(v) and not v.tag and not getattr(v, "volando", False)
                and not getattr(v, "vehiculo_inventario", None) and not NC.blanco_protegido(p, v)):
            p.quitar_vehiculo(v)
            n += 1
    if not n:
        raise _NoSePuede(tr("No hay tráfico que quitar."))
    return tr("Desaparecen {n} vehículos de las calles.").format(n=n)


def _a_vender_vehiculo(p, t):
    ok, texto = vehicle_conversion.convert_occupied(p, action=True)
    if not ok:
        raise _NoSePuede(texto)
    return texto


def _a_ir_al_gps(p, t):
    return _ir_al_objetivo(p)


def _a_cambiar_lluvia(p, t):
    p.lluvia = not p.lluvia
    if hasattr(p, "ambiente_lluvia"):
        try:
            p.ambiente_lluvia()
        except Exception:
            pass
    return tr("Empieza a llover.") if p.lluvia else tr("Deja de llover.")


def _a_reparar_todos_los_mapas(p, t):
    total = TSU.reparar_todo(p)
    if not total:
        raise _NoSePuede(tr("Todos los edificios y servicios están en buen estado."))
    return tr("Reparaciones realizadas en todos los mapas y épocas. Total: {n}.").format(n=total)


def _a_mesa_nucleo(p, t):
    # Los titulares dependen del comercio, que se inicia después de los trucos.
    from . import mesa_nucleo
    return mesa_nucleo.compartir(p)


def _a_todas_las_propiedades(p, t):
    nuevas = titulos_comerciales.completar(p, todas=True)
    if not nuevas:
        raise _NoSePuede(tr("Ya son tuyas todas las casas y negocios."))
    return tr("{n} casas y negocios más son tuyos.").format(n=nuevas)


def _conquistar(p, b):
    j = p.j
    if b["id"] in j.territorios:
        return False
    if foro_183c.motivo_barrio(p, b):            # de tu otra vida y se respetan (1.8.3)
        return False
    foro_183c.al_conquistar(p, b["id"], b["nombre"])
    j.territorios.append(b["id"])
    j.barrios_banda.pop(b["id"], None)
    return True


def _a_conquistar_barrio(p, t):
    if p.mundo.tipo != "ciudad":
        raise _NoSePuede(tr("Aquí no hay barrios de bandas."))
    b = p.mundo.barrio(*p.pos())
    if b["id"] not in p.j.territorios:
        motivo = foro_183c.motivo_barrio(p, b)
        if motivo:
            raise _NoSePuede(motivo)
    if not _conquistar(p, b):
        raise _NoSePuede(tr("Este barrio ya es tuyo."))
    return tr("{barrio} es tuyo.").format(barrio=b["nombre"])


def _a_conquistar_todos(p, t):
    n = sum(1 for m in p.mapas.values() if m.tipo == "ciudad" for b in m.barrios if _conquistar(p, b))
    if not n:
        raise _NoSePuede(tr("Ya son tuyos todos los barrios."))
    return tr("{n} barrios más son tuyos.").format(n=n)


def _a_llamar_banda(p, t):
    j = p.j
    if j.banda <= 0:
        if not j.territorios and p.mundo.tipo == "ciudad":
            j.territorios.append(p.mundo.barrio(*p.pos())["id"])
        j.banda = max(1, cantidad(t, 4))
        j.banda_nombre = j.banda_nombre or tr("La Guardia")
    sistemas.llamar(p)
    return ""


def _a_volver_espiritu(p, t):
    if not p.sis.espiritu.entrar(motivo="voluntario", truco=True):
        raise _NoSePuede(tr("Ahora no puedes volver a ser espíritu."))
    return ""


ACCIONES = {
    "volver_espiritu": _a_volver_espiritu,
    "plaga_instantanea": lambda p, t: __import__("juego.ciclo_vida", fromlist=["x"]).plaga_instantanea(p),
    "colocar_pinchos": lambda p, t: __import__("juego.trucos_obstaculos", fromlist=["x"]).desplegar(p, "pinchos"),
    "colocar_barrera": lambda p, t: __import__("juego.trucos_obstaculos", fromlist=["x"]).desplegar(p, "barrera"),
    "quitar_obstaculos": lambda p, t: __import__("juego.trucos_obstaculos", fromlist=["x"]).quitar(p),
    "dar_billon": _a_dar_billon,
    "dar_dinero": _a_dar_dinero, "dar_banco": _a_dar_banco, "soltar_maletin": _a_soltar_maletin, "todas_las_armas": _a_todas_las_armas,
    "llenar_municion": _a_llenar_municion, "dar_botiquines": _a_objetos("botiquin", 5), "dar_ganzuas": _a_objetos("ganzua", 5),
    "dar_chaleco": _a_dar_chaleco, "mochila_grande": _a_mochila_grande, "limpiar_robados": _a_limpiar_robados,
    "curar": _a_curar, "llenar_necesidades": _a_llenar_necesidades, "max_habilidades": _a_max_habilidades, "adoptar_perro": _a_adoptar_perro,
    "quitar_busqueda": _a_quitar_busqueda, "borrar_antecedentes": _a_borrar_antecedentes, "llamar_patrulla": _a_llamar_patrulla,
    "llamar_helicoptero": _a_llamar_helicoptero, "quitar_helicoptero": _a_quitar_helicoptero, "limpiar_vetos": _a_limpiar_vetos,
    "eliminar_hostiles": _a_eliminar_hostiles, "pacificar": _a_pacificar, "quitar_caidos": _a_quitar_caidos, "despejar_civiles": _a_despejar_civiles,
    "reparar_vehiculo": _a_reparar_vehiculo, "llenar_combustible": _a_llenar_combustible, "quitar_averias": _a_quitar_averias,
    "mejoras_al_maximo": _a_mejoras_al_maximo, "mejoras_al_maximo_todos": _a_mejoras_al_maximo_todos,
    "hacer_mio": _a_hacer_mio, "explotar_fijado": _a_explotar_fijado, "limpiar_trafico": _a_limpiar_trafico,
    "vender_vehiculo": _a_vender_vehiculo, "ir_al_gps": _a_ir_al_gps, "cambiar_lluvia": _a_cambiar_lluvia,
    "reparar_todos_los_mapas": _a_reparar_todos_los_mapas, "mesa_nucleo": _a_mesa_nucleo,
    "todas_las_propiedades": _a_todas_las_propiedades, "conquistar_barrio": _a_conquistar_barrio, "conquistar_todos": _a_conquistar_todos,
    "llamar_banda": _a_llamar_banda,
}
