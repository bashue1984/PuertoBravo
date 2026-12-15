"""Formularios para los grupos y los tipos de la L. Issues 188 y 189.
Adaptación de Puerto Bravo de Héctor J. Benítez Corredera y colaboradores,
hxebolax/PuertoBravo, 2550d60e, CC BY-NC 4.0. Edición comunitaria.
"""
from juego import categorias_lugar, tipos_lugar
from juego.i18n import tr
from .esquema_infancia import c


def declarados(cat, mod):
    extra = {}
    for origen in (cat.base if cat else {}, mod.secciones if mod else {}):
        for e in tipos_lugar.entradas(origen):
            t = str(e["tipo"]).strip()
            extra[t] = tr("{tipo}, menú de {menu}").format(tipo=e.get("nombre") or t, menu=tipos_lugar.menu_de(e) or "?")
    return sorted(extra.items())


def _ambito():
    return [c("mapas", tr("Solo en estas localidades"), "refs", ref="mapa"),
            c("epocas", tr("Épocas, un año por línea o presente"), "textos"),
            c("perfil", tr("Solo en localidades con este perfil"))]


def _categoria():
    return c("categoria", tr("Grupo en la lista de lugares"), "ref", ref="categoria_lugar",
             ayuda=tr("Elige un grupo de tipos para sustituir al habitual. Los filtros de propiedad y visitas se conservan."))


def aplicar(esquemas, secciones, tipos):
    servicios = [("biblioteca", tr("Biblioteca")), ("universidad", tr("Universidad")), ("estadio", tr("Estadio"))]
    tipos.extend(s for s in servicios if s[0] not in dict(tipos))
    campos = esquemas["lugar"]["campos"]
    next(cp for cp in campos if cp["k"] == "tipo")["mas"] = declarados
    campos.append(_categoria())
    esquemas["mapa"]["campos"].append(c("perfil", tr("Perfil de la localidad")))
    esquemas["tipo_lugar_mod"] = dict(titulo=tr("Tipo de lugar del mod"),
        resumen=lambda d: d.get("nombre") or d.get("tipo", ""), campos=[
            c("tipo", tr("Tipo de lugar"), req=True),
            c("nombre", tr("Nombre")),
            c("menu", tr("Menú que abre"), "opcion", ops=list(tipos), req=True, defecto="monumento"),
            c("servicio", tr("Servicio adicional"), "opcion", ops=[("", tr("Ninguno"))] + servicios),
            c("prioridad", tr("Prioridad"), "entero", defecto=0),
            c("surtido", tr("Tipo de tienda de comida"), "ref", ref="tipo_tienda"),
            c("carta", tr("Carta de comida"), "ref", ref="carta"),
            c("campos_requeridos", tr("Campos obligatorios del lugar, uno por línea"), "textos"),
            _categoria(), *_ambito()])
    secciones.append(("tipos_lugar", tr("Tipos de lugar de los mods"), "tipo_lugar_mod"))
    filtros = [("", tr("Por tipos de lugar")), ("todos", tr("Todos los lugares")),
               ("propio", tr("Mis casas y negocios")), ("nuevo", tr("Sin visitar")),
               ("venta", tr("Casas y negocios en venta")), ("otros", tr("Otros lugares"))]
    esquemas["categoria_lugar"] = dict(titulo=tr("Grupo de la lista de lugares"),
        resumen=lambda d: d.get("nombre") or d.get("id", ""), campos=[
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), ayuda=tr("Sin nombre, se conserva el del grupo original.")),
            c("orden", tr("Orden"), "entero", ayuda=tr("Los valores menores se anuncian primero.")),
            c("tipos", tr("Tipos de lugar, uno por línea"), "textos"),
            c("filtro", tr("Filtro"), "opcion", ops=filtros),
            c("ayuda", tr("Explicación con F1"), "largo"),
            c("ocultar_vacia", tr("Ocultar el grupo si no tiene lugares"), "si_no"),
            c("oculta", tr("Quitar este grupo"), "si_no"),
            c("sustituir", tr("Sustituir la lista de tipos en vez de ampliarla"), "si_no"),
            *_ambito()])
    secciones.append((categorias_lugar.SECCION, tr("Grupos de la lista de lugares"), "categoria_lugar"))
