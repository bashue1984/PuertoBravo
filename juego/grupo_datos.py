"""Lo que todo el juego necesita saber de tu grupo pequeño sin cargar lo demás (grupo_golpes.py): los números y las frases, si lo
que tienes es un grupo y no una banda, y cuántos caben. No importa nada del resto del juego salvo los ajustes, para que se
pueda importar en la cabecera de cualquier módulo."""
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("grupo_golpes", {
    "plazas_pequeno": 3, "plazas_normal": 5, "plazas_grande": 8, "plazas_empiezan": 2, "plazas_por_trabajo": 1,
    "ofrecen": 3, "ofrecen_dias": 3, "precio": 300, "precio_conocido": 100, "conocido_valor": 45,
    "bueno_min": 65, "bueno_max": 88, "resto_min": 25, "resto_max": 60, "leal_min": 50, "leal_max": 70, "leal_conocido": 75,
    "leal_bien": 4, "leal_mal": 5, "leal_generoso": 3, "leal_iguales": 1, "leal_tacano": 4,
    "enfria_dias": 7, "enfria_resta": 1, "enfria_se_va": 15,
    "generoso_pct": 130, "generoso_tope": 75, "tacano_pct": 60,
    "traslado_cada": 2, "traslados_ofrecen": 2, "traslado_parte": 12, "traslado_min": 200, "traslado_max": 900,
}, {
    "nombres": [tr("Los de siempre"), tr("La cuadrilla"), tr("Los de la mesa del fondo"), tr("Los discretos"), tr("El equipo")],
    "frases_formado": [tr("Ya tienes grupo: {grupo}. Ni barrios ni guerras: unos pocos de confianza y un trabajo de vez en cuando. Ahora, busca a quien se venga contigo.")],
    "frases_entra": [tr("{n} se viene contigo. Ya sois {cuantos} además de ti."), tr("«Cuando haya algo, me llamas», dice {n}. Ya sois {cuantos} además de ti.")],
    "frases_no": [tr("{n} se lo piensa y dice que no: eso no es lo suyo."), tr("«Yo no valgo para eso», dice {n}. No se lo volverás a pedir.")],
    "frases_plaza": [tr("Se corre la voz de que hacéis las cosas bien: ya cabéis {cuantos} en el grupo.")],
    "frases_enfria": [tr("Hace tiempo que no hay trabajo, y {n} empieza a mirar a otro lado.")],
    "frases_se_va": [tr("{n} se ha cansado de esperar y se ha ido por su cuenta. Sin malas caras.")],
    "frases_banda": [tr("{grupo} ya es una banda de verdad, con su barrio. Desde hoy hay paga cada medianoche, rangos y tareas, y las demás bandas os miran de otra manera.")],
    "frases_grupo": [tr("Lo dejáis en lo pequeño: {grupo} vuelve a ser un grupo de confianza. Sin barrios, sin paga y sin guerras. Os quedáis {quienes}.")],
    "frases_sin_barrios": [tr("Te has quedado sin barrios, pero no del todo sol[o|a]: {quienes} se quedan contigo. Ahora sois un grupo, sin paga ni guerras.")],
    "frases_cedido": [tr("Dejas el barrio: {grupo} no quiere calles que defender.")],
    "frases_se_van": [tr("Los demás se despiden: {quienes}.")],
    "frases_deshecho": [tr("{grupo} se deshace. Cada uno por su lado, y sin rencores.")],
    "frases_plan": [tr("Golpe planeado en {lugar}. Cuando llegues a la puerta, entra en Preparar el golpe: acuden y cada uno ya sabe lo suyo.")],
    "frases_traslado_aviso": [tr("Hay un traslado para tu grupo. Está en el móvil, en Tu grupo.")],
    "frases_traslado_bien": [tr("Entregado. Os pagan {total} euros: {partes}. Para ti, {mio}."), tr("El cliente lo repasa todo y paga {total} euros: {partes}. Te quedan {mio}.")],
    "frases_traslado_bien_solo": [tr("Entregado. Te pagan {total} euros.")],
    "frases_traslado_mal": [tr("El traslado se ha quedado a medias. Al grupo no le ha gustado.")],
    "frases_emboscada": [tr("¡Os estaban esperando! Son {n}, y quieren {objeto}. Acaba con ellos.")],
    "frases_control": [tr("¡La policía ha visto la carga! Despístala antes de entregar.")],
}, cero=("plazas_por_trabajo", "precio", "precio_conocido", "conocido_valor", "leal_bien", "leal_mal", "leal_generoso", "leal_iguales", "leal_tacano", "enfria_resta",
         "enfria_se_va", "traslado_parte"))
TAMANOS = ("pequeno", "normal", "grande")
CRECER = ("trabajos", "directo")
REPARTOS = ("papeles", "iguales", "generoso", "tacano")
LEALTADES = ("trabajos", "fija", "enfria")
TRASLADOS_MODOS = ("avisan", "callados", "no")
SIN_BARRIOS = ("disuelve", "grupo")
MODO = {"tamano": "normal", "crecer": "trabajos"}               # las opciones que mira banda_propia.cupo, que no conoce la partida: las pone al día _modo


# Los traslados de serie; los datos (traslados_grupo) pueden cambiarlos, quitarlos o añadir otros.
_SERIE = [
    {"id": "tabaco", "nombre": tr("Cajas de tabaco sin sello"), "objeto": tr("las cajas de tabaco"), "paga_min": 900, "paga_max": 1500, "emboscada": 20, "control": 25, "gente": 2, "nivel": 1,
     "texto": tr("En {lugar} os esperan unas cajas de tabaco que nadie ha declarado. Recógelas."), "entrega": tr("Lleva las cajas a {destino}. Pagan al descargar.")},
    {"id": "recambios", "nombre": tr("Recambios de coche"), "objeto": tr("los recambios"), "paga_min": 800, "paga_max": 1300, "emboscada": 15, "control": 20, "gente": 2, "nivel": 1,
     "texto": tr("Hay un lote de recambios de procedencia dudosa en {lugar}. Cárgalo."), "entrega": tr("Un taller los espera en {destino}. Sin factura, claro.")},
    {"id": "joyas", "nombre": tr("Un maletín con joyas"), "objeto": tr("el maletín"), "paga_min": 1600, "paga_max": 2600, "emboscada": 45, "control": 15, "gente": 3, "nivel": 2,
     "texto": tr("Un joyero nervioso te da un maletín en {lugar}. Demasiada gente sabe que existe."), "entrega": tr("El maletín tiene que llegar cerrado a {destino}.")},
    {"id": "papeles", "nombre": tr("Unos papeles comprometidos"), "objeto": tr("la carpeta"), "paga_min": 1200, "paga_max": 2000, "emboscada": 30, "control": 30, "gente": 2, "nivel": 2,
     "texto": tr("Alguien del puerto quiere que una carpeta salga de {lugar} antes de un registro."), "entrega": tr("Deja la carpeta en {destino} y olvida lo que has visto.")},
    {"id": "aparatos", "nombre": tr("Televisores caídos de un camión"), "objeto": tr("los televisores"), "paga_min": 1000, "paga_max": 1700, "emboscada": 20, "control": 35, "gente": 2, "nivel": 1,
     "texto": tr("Veinte televisores se han caído de un camión y han ido a parar a {lugar}. Cárgalos."), "entrega": tr("El comprador está en {destino}. Date prisa, que abultan.")},
]
TRASLADOS = [dict(x) for x in _SERIE]


def configurar(datos):
    v = [x for x in datos.get("traslados_grupo") or [] if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    TRASLADOS[:] = v or [dict(x) for x in _SERIE]


def es_grupo(j):
    """¿Lo que tienes es un grupo y no una banda? Con un barrio ya no lo es, aunque todavía no hayas contestado."""
    st = getattr(j, "grupo", None)
    return bool(st is not None and st.activo and not j.territorios)


def tope(j=None):
    """Cuántos caben en el grupo cuando ha crecido del todo, según la opción del tamaño."""
    return max(1, AJ.entero("plazas_" + (MODO["tamano"] if MODO["tamano"] in TAMANOS else "normal")))


def plazas(j):
    """Cuántos caben ahora en tu grupo; cero si no tienes (banda_propia.cupo, sin barrios)."""
    if not es_grupo(j):
        return 0
    if MODO["crecer"] == "directo":
        return tope(j)
    return max(1, min(tope(j), AJ.entero("plazas_empiezan") + AJ.entero("plazas_por_trabajo") * int(j.grupo.golpes)))
