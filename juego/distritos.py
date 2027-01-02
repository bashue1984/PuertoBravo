"""Distritos por uso del inmueble. La pertenencia no depende del nombre traducido."""
from . import edificios
from .i18n import tr

_TIPOS = {
    "justicia": "comisaria prision carcel deposito_vehiculos",
    "bajos_fondos": "exportacion contrabando taller_armas escondite proveedor sede_banda base_rival",
    "viviendas": "casa casa_pareja",
    "salud": "hospital farmacia sanatorio clinica",
    "comercio": "tienda ropa joyeria empenos trapero pescaderia tienda_epocas armeria",
    "comida": "comida pizzeria bar taberna restaurante cafeteria",
    "vehiculos": "concesionario nautica taller desguace gasolinera",
    "industria": "fabrica negocio almacen materiales obra_ajena edificio_ajeno",
    "ocio": "feria casino club cine centro_ocio bolera loteria apuestas hotel",
    "deportes": "gimnasio club_deportivo ring carrera galeria estadio coto",
    "viajes": "estacion tren aeropuerto",
    "comunidad": "ong protectora empleo academia universidad biblioteca iglesia",
    "servicios": "banco periodico ayuntamiento bomberos inmobiliaria urbanismo",
}
_POR_TIPO = {tipo: clave for clave, tipos in _TIPOS.items() for tipo in tipos.split()}
_SINGULARES = {
    "justicia": "mf_prision nc_federales nc_juzgado sd_juzgado",
    "bajos_fondos": "guarida nc_proveedor nc_almacen_9 nn_sotano rv_polvorin",
    "industria": "fabrica ff_embotelladora mf_mina vs_cooperativa vs_molino oc_desaladora nc_cerveceria pa_bocamina rv_fundicion sd_cooperativa tm_cooperativa tm_cuadra tm_granja",
    "deportes": "estadio pb_golf",
    "vehiculos": "taller_poligono pb_lavado pb_gruas pb_chatarreria aparcamiento",
    "comercio": "mf_ferreteria sl_libreria lavanderia",
    "comida": "bar_puerto pb_restaurante pb_helados vs_bodega",
    "viajes": "ferry pb_taxis pb_marina cb_hangar sl_cargas nc_cocheras rv_naviera sd_terminal_ferry sd_central_cargas",
    "servicios": "ayuntamiento pb_emisora pb_seguridad pb_gestoria pb_funeraria bomberos deposito mf_oficinas oc_ayuntamiento nc_ayuntamiento rv_ayuntamiento rv_notaria sd_ayuntamiento",
    "comunidad": "iglesia biblioteca museo ff_ermita sl_universidad sl_catedral sl_museo vs_iglesia nc_san_rocco nc_centro_espanol rv_iglesia rv_casa_pueblo sd_iglesia tm_ermita vo_ermita",
    "ocio": "hotel club_neon pb_cine pb_recreativo pb_gran_casino sl_discoteca",
}
_POR_ID = {lid: clave for clave, ids in _SINGULARES.items() for lid in ids.split()}


def grupo(l):
    if l is None or l.get("puerta_interior"):
        return None
    if l.id in _POR_ID:
        return _POR_ID[l.id]
    if l.tipo == "escondite":
        return "bajos_fondos"
    if not edificios.es_edificio(l):
        return None
    if edificios.es_vivienda(l):
        return "viviendas"
    return _POR_TIPO.get(l.tipo, "servicios")


def nombre(clave):
    return {
        "justicia": tr("Policía, prisión y depósito"),
        "bajos_fondos": tr("Bajos fondos"),
        "viviendas": tr("Viviendas"),
        "salud": tr("Servicios de salud"),
        "comercio": tr("Comercio"),
        "comida": tr("Restaurantes y bares"),
        "vehiculos": tr("Vehículos y talleres"),
        "industria": tr("Industria y construcción"),
        "ocio": tr("Ocio"),
        "deportes": tr("Deportes"),
        "viajes": tr("Transporte"),
        "comunidad": tr("Educación, cultura y comunidad"),
        "servicios": tr("Servicios públicos y privados"),
    }[clave]
