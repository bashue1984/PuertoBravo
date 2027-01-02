"""Títulos de las sedes comerciales y de transporte sin alterar billetes ni servicios."""
from . import partida_local, premisas_identidad, sucesion_laboral, nucleo_estado as NE

FIJOS = {"bar_gaviota": "locutorio:encarna", "taller_chispas": "prision:chispas",
         "pb_recambios_lozano": "buscado:el_chispas"}
SOCIALES = {"boutique": "valeria", "oc_club": "oc_jimena"}
TRANSPORTE = frozenset(("estacion", "tranvia", "tren", "taxi", "aeropuerto", "helipuerto", "embarcadero", "muelle"))
COMERCIOS = frozenset(("tienda", "armeria", "farmacia", "comida", "pizzeria", "taller", "desguace", "casino",
                       "bar", "taberna", "periodico", "banco", "loteria", "empenos", "pescaderia", "gimnasio",
                       "ropa", "cine", "hotel", "concesionario", "nautica", "club", "proveedor", "bolera",
                       "club_deportivo", "apuestas", "joyeria", "trapero"))


def _libres(p, tipos, todas, traspasos):
    propios = set(p.j.propiedades)
    if not todas:
        propios.update(p.sis.patrimonio_epocas.retirados())
    cedidos = (p.j.cesiones or {}).get("cedidos", {})
    conocidos = {f.get("negocio") for f in ((p.j.trucos or {}).get("vida") or {}).values() if isinstance(f, dict)}
    conocidos.update(lid for lid, jefe in sucesion_laboral.estados(p).items()
                     if isinstance(jefe, dict) and not any(jefe.get(k) for k in
                        ("muerto", "desaparecido", "resuelto", "empleo_temporal")))
    for grupo in ("familia", "sociales", "residentes"):
        for ficha in p.j.ciclo_vida.get(grupo, {}).values():
            if isinstance(ficha, dict) and isinstance(ficha.get("propiedades"), list):
                conocidos.update(ficha["propiedades"])
    # La terminal de un ferry puede figurar en el mapa como monumento.
    ferris = {linea.get(k) for linea in p.datos.get("lineas_ferry", ()) if isinstance(linea, dict)
              for k in ("origen", "destino") if isinstance(linea.get(k), str)}
    miembros = NE.miembros(p)
    for l in p.lugares.values():
        if ((l.tipo not in tipos and l.id not in ferris) or l.id in propios or premisas_identidad.es_alias(l)
                or p.sv_dueno(l) or p.sis.casa_hijos.ocupada(l) or p.sis.herencias_hogares.ajena(l.id)):
            continue
        reservado = l.id in cedidos or l.id in conocidos
        if miembros and (reservado or l.id in SOCIALES or l.id in FIJOS or "titular:" + str(l.id) in miembros):
            vendedor = p.sis.patrimonio_epocas.titular_nucleo(l)
            if vendedor:
                if todas:
                    traspasos.append((l, vendedor))
                continue
        if not reservado:
            yield l.id


def completar(p, *, todas=False):
    """La cartera completa recibe las sedes una vez. Una venta posterior se respeta al cargar."""
    if not partida_local.local(p):
        return 0
    datos = p.j.comunidad.negocios_operacion
    tipos = TRANSPORTE | COMERCIOS
    if todas:
        tipos = tipos | {"casa", "negocio"}
    else:
        if datos.get("sedes_incluidas") or not p.j.propiedades:
            return 0
        negocios = {l.id for l in p.lugares.values() if l.tipo == "negocio" and not premisas_identidad.es_alias(l)}
        if not negocios or not negocios.issubset(p.j.propiedades):
            return 0
    traspasos = []
    nuevas = list(_libres(p, tipos, todas, traspasos))
    p.j.propiedades.extend(nuevas)
    datos["sedes_incluidas"] = True
    return len(nuevas) + sum(p.sis.patrimonio_epocas.ceder_nucleo(l, vendedor) for l, vendedor in traspasos)
