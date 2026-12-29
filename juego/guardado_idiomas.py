"""Localiza etiquetas guardadas sin traducir identificadores ni libros de cuentas."""
import copy

from . import i18n, mundo_compartido as MC

RESPETAR = ("voz", "personaje", "nombre_dicho", "municion", "nombre", "apellido", "dicho", "semilla", "invitacion", "ultimo_plan_propuesto", "contacto", "banda_paga", "ferro_servicio", "guerra", "cuerpo_npc", "pensiones", "carreras_pension", "sucesion_laboral", "ciclo_vida", "herencia_personaje", "equipo_especial", "denuncias", "disciplina_npc", "conversiones_objetivo", "infancia_datos", "cuidados_mayores_datos", "comercio_local_datos", "reparto_leche_datos", "trapero_datos", "alma", "empresa", "locales") + MC.CLAVES
CAMPOS_VISIBLES = ("ropa", "calzado", "vestuario", "accesorios")


def _reparar_perfil(perfil, personajes):
    # El catálogo polaco traduce «solo» por «sam». Al cargar incluso en inglés
    # el diccionario inverso confundía el identificador de Sam con esa palabra.
    if perfil.get("voz") == "solo":
        perfil["voz"] = "sam"
    if perfil.get("personaje") == "solo" and not any(p.get("id") == "solo" for p in personajes):
        perfil["personaje"] = "sam"
    # El catálogo inverso traducía a veces el identificador «normal» a «normales».
    # Repara sólo esa variante de guardados anteriores, sin tocar tipos de mods.
    armas = perfil.get("armas")
    if isinstance(armas, dict):
        for ficha in armas.values():
            if isinstance(ficha, dict) and ficha.get("municion") == "normales":
                ficha["municion"] = "normal"


def jugador(datos, personajes=()):
    """Devuelve una copia: ni el archivo leído ni sus perfiles aparcados se modifican."""
    resultado = copy.deepcopy(datos)
    i18n.al_idioma_de_ahora(resultado, respetar=RESPETAR)
    _reparar_perfil(resultado, personajes)
    alma = resultado.get("alma")
    eras = alma.get("eras") if isinstance(alma, dict) else None
    lineas = eras.get("lineas") if isinstance(eras, dict) else None
    for linea in lineas.values() if isinstance(lineas, dict) else ():
        perfiles = linea.get("perfiles") if isinstance(linea, dict) else None
        for perfil in perfiles.values() if isinstance(perfiles, dict) else ():
            if isinstance(perfil, dict):
                _reparar_perfil(perfil, personajes)
                etiquetas = {k: perfil[k] for k in CAMPOS_VISIBLES if k in perfil}
                i18n.al_idioma_de_ahora(etiquetas, respetar=RESPETAR)
                perfil.update(etiquetas)
    return resultado
