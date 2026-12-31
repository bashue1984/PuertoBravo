"""Perfiles corporales independientes; el alma y los avances del mundo no se copian."""
import copy
import uuid

from . import ciclo_vida as C, doble_recompensa as R, espiritu, espiritu_estado as E
from . import infancia_diario as D, progreso_protegido as PP, genero, mundo_compartido as MC
from .entidades import Jugador
from .historia_ajustes import numero

PRESENTE = "presente"
PASADO = "1929"
COMUNES = ("alma", "doble_jugador", "presente_desde") + MC.CLAVES
TRUCOS_COMUNES = ("activos", "marcada", "avisado", "usos", "gestion_manual")


def epoca(p, mapa=None):
    m = p.mapas.get(mapa) if mapa else p.mundo
    return PASADO if getattr(m, "epoca", None) == 1929 else PRESENTE


def consultar(p):
    e = E.datos(p).get("eras", {})
    return e if isinstance(e, dict) and e.get("v") == 1 else {}


def estado(p):
    a = espiritu.estado(p)
    e = a.setdefault("eras", {"v": 1, "lineas": {}, "actual": {}})
    return e


def capturar(p, *, mapa=None):
    d = p.j.a_dict()
    for clave in COMUNES:
        d.pop(clave, None)
    d = copy.deepcopy(d)
    if mapa is not None:
        d["mapa"] = mapa
    return d


def cuerpo_perfil(perfil):
    return perfil.get("ciclo_vida", {}).get("jugador", {})


def actual(p):
    e = consultar(p)
    a = e.get("actual", {})
    linea = e.get("lineas", {}).get(a.get("linea"))
    c = p.j.comunidad.ciclo_vida.get("jugador", {})
    if isinstance(linea, dict) and c.get("id") in linea.get("identidades", []):
        return linea
    return None


def _padres(p):
    e, c = C.estado(p), C.cuerpo(p)
    resultado = []
    for ident in c.get("padres", []):
        f = e["familia"].get(ident)
        if isinstance(f, dict):
            resultado.append({k: copy.deepcopy(f.get(k)) for k in
                ("id", "nombre", "apellido", "genero", "parentesco")})
    return resultado


def crear_linea(p):
    e, c = estado(p), C.cuerpo(p)
    ident = str(uuid.uuid4())
    linea = {"id": ident, "origen": c["id"], "identidades": [c["id"]],
             "perfiles": {PRESENTE: capturar(p)}, "familia_activa": True,
             "diario": D.compartida(p)["filas"],
             "padres_presentes": _padres(p), "familia": {}, "resumenes": []}
    e["lineas"][ident] = linea
    e["actual"] = {"linea": ident, "epoca": PRESENTE}
    return linea


def nuevo_pasado(p):
    """Misma voz y capacidades iniciales; ninguna propiedad ni relación se duplica."""
    perfil = Jugador().a_dict()
    for clave in COMUNES:
        perfil.pop(clave, None)
    for clave in ("nombre", "apellido", "genero", "voz", "personaje", "semilla"):
        if hasattr(p.j, clave):
            perfil[clave] = copy.deepcopy(getattr(p.j, clave))
    puntos = R.capturar(p)
    perfil.update(puntos["atributos"])
    for grupo in R.MAPAS:
        perfil.setdefault(grupo, {}).update(puntos[grupo])
    perfil["hab"] = puntos["hab"]
    perfil["propiedades"], perfil["conocidos"], perfil["relaciones"] = [], [], {}
    perfil["pareja"], perfil["convive"], perfil["convive_casa"] = "", "", ""
    perfil["infancia_datos"] = {}
    edad = max(18, numero("edad", 18, 100))
    perfil["ciclo_vida"] = {"v": 1, "dia": p.dia, "tiempo_edad": 0., "tiempo_salud": 0.,
        "familia": {}, "sociales": {}, "nacimientos": [], "jugador": C.nuevo_cuerpo(p, edad)}
    perfil["ciclo_vida"]["jugador"].update(marca=0., marca_salud=0., padres=[])
    perfil["mente"] = {"edad": edad, "edad_dia": p.dia}
    perfil["vida_prot"]["prot_id"] = "historia:" + uuid.uuid4().hex
    return perfil


def guardar_actual(p):
    linea = actual(p)
    if linea is not None:
        e = estado(p)
        clave = e["actual"]["epoca"]
        linea["perfiles"][clave] = capturar(p)
    return linea


def activar(p, linea_id, clave, perfil, alma, doble):
    """Cambia los datos del cuerpo sin reconstruir Partida, mapas, misiones ni reloj."""
    pos, mapa = p.pos(), p.mundo.id
    era_espiritu = E.en_espiritu(p)
    # estado() vincula el alma al nuevo titular antes de terminar el relevo.
    id_origen = C.cuerpo(p)["id"]
    permisos = {k: copy.deepcopy(p.j.trucos[k]) for k in TRUCOS_COMUNES if k in p.j.trucos}
    presente = p.j.presente.desde
    d = copy.deepcopy(perfil)
    d.update(x=pos[0], y=pos[1], mapa=mapa, presente_desde=presente)
    d["trucos"].update(permisos)
    d["ciclo_vida"]["dia"] = p.dia
    alma = copy.deepcopy(alma)
    eras = alma["eras"]
    eras["actual"] = {"linea": linea_id, "epoca": clave}
    ident_destino = cuerpo_perfil(d)["id"]
    if ident_destino not in eras["lineas"][linea_id]["identidades"]:
        eras["lineas"][linea_id]["identidades"].append(ident_destino)
    if era_espiritu:
        alma.setdefault("formas", {}).setdefault(ident_destino, {})["modo"] = "espiritu"
    d["alma"] = alma
    d["doble_jugador"] = copy.deepcopy(p.j.comunidad.doble)
    with PP.carga(p.j):
        p.j.de_dict(d)
    genero.poner(p.j.genero)
    e = estado(p)
    e["actual"] = {"linea": linea_id, "epoca": clave}
    linea = e["lineas"][linea_id]
    ident = C.cuerpo(p)["id"]
    if ident not in linea["identidades"]:
        linea["identidades"].append(ident)
    # Una copia antigua del perfil no resucita una vida ya terminada.
    final = alma.get("vidas", {}).get(ident, {}).get("cuerpo", {})
    if final.get("muerto") or final.get("desaparecido"):
        C.cuerpo(p).update(copy.deepcopy(final))
        p.j.salud = 0
    p.sis.espiritu.cambiar(alma, id_origen=id_origen)
    p.sis.doble_jugador.cambiar(doble)
    p.sis.progreso_protegido.vincular()
    p.aire = p.aliento = 100.
    p.al_agotado = p.al_avisado = False
    p.objetivo = None
    p.personas[:] = [q for q in p.personas if q.tipo not in ("aliado", "perro")]
    p.app.radio.apagar()
    return C.cuerpo(p)
