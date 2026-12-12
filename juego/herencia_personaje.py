"""Continuación de una vida natural: descendencia real o el NG+ nativo."""
import copy
import json
from pathlib import Path
import uuid

from . import proteccion_jugador as PJ
from .i18n import tr
from . import cifrado, rutas, vida
from .menus import Menu, Opcion

PREFERENCIAS = "ngplus_preferencias"
AYUDA_PREFERENCIAS = tr("Guarda el nombre, apellido, trato, voz, cuatro habilidades y ventaja inicial de tu próxima Nueva partida conservando lo ganado. Si mueres de forma natural sin hijos reales, se usa este perfil automáticamente. El dinero y los bienes ganados se conservan; el perfil sustituye tus valores personales de inicio. No cambia a tu personaje actual.")

# Bienes y obligaciones vinculadas. No son la identidad, la pareja, el empleo,
# los antecedentes ni la pensión personal del fallecido.
PATRIMONIO = ("dinero", "banco", "acciones", "coste_acciones", "bolsa", "cortos", "propiedades", "garajes", "barcos", "hangares",
              "alquiladas", "almacen", "muebles", "encima", "despensa", "cajas", "locales", "empresa", "creditos",
              "seguro_desde", "seguro_pend", "cobro_negocios", "rehabilitaciones",
              "armas", "arma", "objetos", "mochila", "mochila_grande", "vestuario")
PERSONALES = ("personaje", "nombre", "apellido", "genero", "voz", "nombre_dicho", "hab", "salud_max", "animo", "reputacion", "ciudadania")


def local(p):
    from . import defensa_propia
    return defensa_propia.local(p)


def perfil(d):
    """Una preferencia incompleta o manipulada vuelve al editor, no se ejecuta."""
    if not isinstance(d, dict) or d.get("version") != 1:
        return None
    q = d.get("personaje")
    if not isinstance(q, dict) or q.get("id") != vida.PROPIO:
        return None
    if (not isinstance(q.get("nombre"), str) or not q["nombre"] or vida.limpiar_nombre(q["nombre"]) != q["nombre"]
            or not isinstance(q.get("apellido"), str) or vida.limpiar_nombre(q["apellido"]) != q["apellido"]
            or q.get("genero") not in ("h", "m") or q.get("voz") not in ("dani", "alex", "sam", "cris")
            or q.get("ventaja") not in {v[0] for v in vida.VENTAJAS}):
        return None
    niveles = {h: q.get(h) for h in vida.HAB_NOMBRE}
    if any(type(n) is not int or n < 0 or n > vida.MAX_NIVEL for n in niveles.values()) or sum(niveles.values()) > vida.PUNTOS:
        return None
    return vida.personaje_propio(q["nombre"], q["apellido"], q["genero"], niveles,
                                q["ventaja"], q["voz"], q.get("dicho", ""))


def _preferido(app):
    return perfil(app.cfg[PREFERENCIAS])


def opcion_preferencias(app):
    return Opcion(tr("Preferencias de Nueva partida conservando lo ganado"), lambda: preferencias(app), ayuda=AYUDA_PREFERENCIAS)


def preferencias(app, al_terminar=None):
    from . import menus_vida

    def guardar(pj):
        q = copy.deepcopy(pj)
        for h in vida.HAB_NOMBRE:
            q.setdefault(h, 0)
        d = {"version": 1, "personaje": q}
        if perfil(d) is None:
            app.son("error")
            app.decir(tr("Ese perfil no es válido. Revisa el nombre y los niveles de habilidad."), True)
            return
        anterior = copy.deepcopy(app.cfg[PREFERENCIAS])
        app.cfg[PREFERENCIAS] = d
        app.cfg.guardar()
        try:
            if cifrado.leer_json(app.cfg.archivo).get(PREFERENCIAS) != d:
                raise ValueError("profile save readback")
        except (OSError, ValueError, TypeError, AttributeError):
            app.cfg[PREFERENCIAS] = anterior
            app.son("error")
            app.decir(tr("No se han podido guardar las preferencias. La vida actual sigue intacta; vuelve a intentarlo."), True)
            return
        app.decir(tr("Preferencias guardadas. Tu personaje actual no ha cambiado."), True)
        if al_terminar is not None:
            al_terminar(perfil(d))

    menus_vida.crear_personaje(app, al_elegir=guardar, inicial=_preferido(app),
                              titulo=tr("Perfil para la siguiente vida sin descendientes"),
                              accion=tr("Guardar estas preferencias"), ayuda_accion=AYUDA_PREFERENCIAS)


def _token(valor):
    try:
        return str(uuid.UUID(str(valor)))
    except (ValueError, AttributeError, TypeError):
        return None


def _archivar(p):
    """Archivo único y protegido: no toca ninguna ranura, ni auto ni rápido."""
    anterior = p.j.herencia_personaje if isinstance(p.j.herencia_personaje, dict) else {}
    token = _token(anterior.get("id")) if anterior.get("estado") == "pendiente" else None
    token = token or str(uuid.uuid4())
    ruta = Path(rutas.carpeta_data("partidas", "vidas_anteriores")) / ("vida_" + token + rutas.EXT_PARTIDA)
    if ruta.exists():
        d = cifrado.leer_json(str(ruta))
        marca = d.get("jugador", {}).get("herencia_personaje", {}) if isinstance(d, dict) else {}
        if marca.get("id") != token or marca.get("estado") != "pendiente":
            raise ValueError("prior-life archive identity")
    else:
        from . import menus_juego
        d = copy.deepcopy(p.a_dict())
        if p.j.veh is not None and (p.es_mio(p.j.veh) or p.j.barco_actual):
            d["herencia_vehiculo"] = copy.deepcopy(p._veh_fuera_dict(p.j.veh))
        d["id_partida"] = menus_juego.id_partida(p)
        d["jugador"]["herencia_personaje"] = {"id": token, "estado": "pendiente", "archivo": ruta.name}
        cifrado.escribir_json(str(ruta), d, cifrado=True)
        if cifrado.leer_json(str(ruta)) != json.loads(json.dumps(d, ensure_ascii=False)):
            raise ValueError("prior-life archive readback")
    p.j.herencia_personaje = copy.deepcopy(d["jugador"]["herencia_personaje"])
    return d


def _vigente(p):
    return local(p) and p.app.partida is p and not getattr(p, "_herencia_consumida", False)


def _copiar_campos(destino, origen, campos):
    for k in campos:
        if k in origen and hasattr(destino, k):
            setattr(destino, k, copy.deepcopy(origen[k]))


def _vehiculos(p, d):
    """Las fichas de propiedad se transfieren una vez; nunca el coche prestado."""
    fichas = copy.deepcopy(d.get("mis_vehiculos") or [])
    actual = d.get("veh")
    if isinstance(actual, dict) and actual.get("mio"):
        f = copy.deepcopy(d.get("herencia_vehiculo") or actual)
        f.update(n=int(actual["mio"]), mapa=d["jugador"].get("mapa"),
                 x=d["jugador"].get("x"), y=d["jugador"].get("y"))
        f.pop("mio", None)
        if not any(x.get("n") == f["n"] for x in fichas):
            fichas.append(f)
    barco = d["jugador"].get("barco_actual")
    if isinstance(barco, dict) and isinstance(actual, dict) and p.modelos.get(actual.get("modelo"), {}).get("barco"):
        amarres = [l for l in p.lugares.values() if l.tipo == "embarcadero"]
        amarres.sort(key=lambda l: (l.mapa != d["jugador"].get("mapa"), l.mapa != p.mundo.id, l.id))
        if not amarres:
            raise ValueError("owned boat has no safe berth")
        f = copy.deepcopy(d.get("herencia_vehiculo") or actual)
        f.update(modelo=actual["modelo"], en=amarres[0].id)
        for k in ("mio", "n", "mapa", "x", "y", "ultimo"):
            f.pop(k, None)
        p.j.barcos.append(f)
    p.mis_cargar({"mis_vehiculos": fichas, "mio_sec": d.get("mio_sec", 0)})
    p._reponer_mis_vehiculos()


def _nueva(p, d, pj, heredero=None):
    if not _vigente(p):
        return False
    from . import menus_juego, genero
    viejo = d["jugador"]
    app, pila = p.app, list(p.app.pila)
    cambio_doble = p.sis.doble_jugador.preparar_cambio()
    p._herencia_consumida = True
    try:
        app.empezar_partida(None, personaje=pj)
        nuevo = app.partida
        if nuevo is p:
            raise ValueError("new life did not start")
        inicial = {k: copy.deepcopy(getattr(nuevo.j, k)) for k in PERSONALES}
        if heredero is None:
            _copiar_campos(nuevo.j, viejo, menus_juego.CONSERVA)
            nuevo.j.ciclo = int(viejo.get("ciclo", 0)) + 1
            nuevo.truco_conservar(copy.deepcopy(viejo))
            # El perfil elegido vuelve a gobernar la identidad y los valores de
            # inicio; el patrimonio no se borra para aplicar una ventaja de dinero.
            _copiar_campos(nuevo.j, inicial, PERSONALES)
        else:
            _copiar_campos(nuevo.j, viejo, PATRIMONIO)
            _vehiculos(nuevo, d)
            _aplicar_familia(nuevo, heredero)
            nuevo.j.comercio_local.de_dict(viejo)
            nuevo.j.trapero.de_dict(viejo)
            nuevo.sis.reparto_leche.heredar(viejo, dias=nuevo.dia - int(d.get("dia", nuevo.dia)))
            _desplazar_fechas(nuevo.j, nuevo.dia - int(d.get("dia", nuevo.dia)))
            from . import familia_cuidados
            familia_cuidados.cargar(nuevo)
            familia_cuidados.entrando_mapa(nuevo)
        nuevo.j.salud = nuevo.j.salud_max
        if nuevo.j.arma not in nuevo.j.armas:
            nuevo.j.arma = "punos"
        nuevo.j.herencia_personaje = {"origen": viejo["herencia_personaje"]["id"],
                                     "archivo": viejo["herencia_personaje"]["archivo"],
                                     "modo": "heredero" if heredero is not None else "ngplus"}
        genero.poner(nuevo.j.genero)
        nuevo.id_partida = None
        nuevo.ranura = None
        app.decir(tr("Comienza una nueva vida. La vida anterior está archivada y su ranura sigue intacta."), True)
        nuevo.sis.doble_jugador.cambiar(cambio_doble)
        return True
    except Exception:
        from . import registro
        registro.excepcion("herencia", "No se pudo iniciar la continuación de vida")
        # Se conserva la instancia y el archivo anterior si la inicialización
        # falla. No se aplica el patrimonio por sumas, por lo que reintentar no duplica.
        if app.partida is not None and app.partida is not p:
            app.partida.silenciar()
        app.partida, app.pila = p, pila
        p._herencia_consumida = False
        _error(p)
        return False


def _aplicar_familia(nuevo, heredero):
    """Contrato del proveedor de ciclo de vida; solo se acepta un adulto real."""
    if not isinstance(heredero, dict) or not isinstance(heredero.get("ciclo_vida"), dict):
        raise ValueError("invalid heir family state")
    nuevo.j.ciclo_vida = copy.deepcopy(heredero["ciclo_vida"])
    nuevo.dia = int(heredero["dia"])
    nuevo.reloj = float(heredero["reloj"])


def _desplazar_fechas(j, dias):
    """La tutela salta calendario, no genera años de cobros ni de impagos."""
    if not dias:
        return
    def mover(d, campos):
        for k in campos:
            if isinstance(d.get(k), (int, float)) and not isinstance(d[k], bool):
                d[k] += dias
    for c in j.creditos:
        mover(c, ("prox",))
    for d in j.hangares.values():
        mover(d, ("pagado",))
    for d in j.alquiladas.values():
        mover(d, ("desde",))
    for d in j.cortos.values():
        mover(d, ("dia",))
    for d in j.empresa.values():
        mover(d, ("visto",))
    for d in j.locales.values():
        mover(d, ("dia", "visto", "investigado"))
        for k in ("amenaza", "oferta"):
            if isinstance(d.get(k), dict):
                mover(d[k], ("dia",))
    if j.seguro_desde:
        j.seguro_desde += dias
    for d in j.seguro_pend:
        mover(d, ("dia",))
    for productos in [j.encima, *j.despensa.values()]:
        for d in productos:
            if d.get("cad"):
                mover(d, ("cad",))


def _error(p):
    app = p.app
    app.son("error")
    app.decir(tr("No se pudo preparar la siguiente vida. No se ha sobrescrito ninguna partida. Puedes reintentarlo."), True)

    def reintentar():
        if not _vigente(p):
            return
        app.cerrar(menu)
        p._herencia_iniciada = False
        muerte_natural(p, automatico=getattr(p, "_herencia_automatica", False))

    menu = Menu(app, tr("La continuación está pendiente"), [
        Opcion(tr("Reintentar"), reintentar, ayuda=tr("Vuelve a guardar la vida anterior y a preparar su continuación. No añade de nuevo el patrimonio.")),
        Opcion(tr("Volver al menú principal"), app.volver_al_menu, ayuda=tr("Vuelves al menú sin sobrescribir tus partidas guardadas.")),
    ], escapable=False)
    app.abrir(menu)


def muerte_natural(p, *, automatico=False):
    """True consume la transición; el llamador no debe seguir con morir/hospital."""
    if not _vigente(p):
        return False
    if PJ.evitar_muerte(p, natural=True):
        return True
    if getattr(p, "_herencia_iniciada", False):
        return True
    p._herencia_iniciada = True
    p._herencia_automatica = automatico
    from . import combate_interiores
    combate_interiores.antes_transicion(p)
    p.silenciar()
    try:
        d = _archivar(p)
        from . import ciclo_vida
        hijos = ciclo_vida.hijos(p)
    except (OSError, ValueError, TypeError):
        _error(p)
        return True
    if hijos and automatico:
        elegido = min(hijos, key=lambda h: (h["edad"] < 18, -h["edad"], str(h["id"])))
        _continuar_hijo(p, d, hijos, elegido["id"])
    elif hijos:
        _elegir_heredero(p, d, hijos)
    else:
        pj = _preferido(p.app)
        if pj is not None:
            _nueva(p, d, pj)
        else:
            _configurar(p, d)
    return True


def _configurar(p, d):
    app = p.app
    def editar():
        if _vigente(p):
            preferencias(app, lambda pj: _nueva(p, d, pj))
    menu = Menu(app, tr("No tienes descendientes. Prepara tu Nueva partida conservando lo ganado"), [
        Opcion(tr("Configurar el perfil y continuar"), editar, ayuda=AYUDA_PREFERENCIAS),
        Opcion(tr("Volver al menú principal"), app.volver_al_menu, ayuda=tr("La vida anterior ya está archivada. Tus ranuras no cambian.")),
    ], escapable=False)
    app.abrir(menu)


def _continuar_hijo(p, d, hijos, ident):
    from . import ciclo_vida
    app = p.app
    if not _vigente(p):
        return
    try:
        h = ciclo_vida.preparar_heredero(p, ident)
        if not isinstance(h, dict) or not isinstance(h.get("personaje"), dict):
            raise ValueError("no validated heir")
        elegido = h["personaje"]
        pj = vida.personaje_propio(elegido["nombre"], elegido.get("apellido", ""), elegido.get("genero", "h"),
                                  {k: elegido.get(k, 0) for k in vida.HAB_NOMBRE}, elegido.get("ventaja", "ninguna"),
                                  elegido.get("voz", "dani"), elegido.get("dicho", ""))
        if any(x["id"] == ident and x["edad"] < 18 for x in hijos):
            app.decir(tr("La tutela y los años hasta cumplir dieciocho transcurren sin jugar. Continúas con tu descendiente ya adulto."), True)
        _nueva(p, d, pj, h)
    except (OSError, ValueError, TypeError, KeyError):
        _error(p)


def _elegir_heredero(p, d, hijos):
    app = p.app
    ops = [Opcion(tr("Continuar con {nombre}; {edad} años").format(nombre=" ".join((h["nombre"], h.get("apellido", ""))).strip(), edad=int(h["edad"])),
                  lambda ident=h["id"]: _continuar_hijo(p, d, hijos, ident),
                  ayuda=tr("Continúas con este hijo real como adulto y heredas los bienes y sus deudas. Si aún es menor, la tutela y el tiempo hasta los dieciocho años pasan sin jugar. No hereda pareja, antecedentes, empleo ni pensión personal."))
           for h in hijos]
    ops.append(Opcion(tr("Volver al menú principal"), app.volver_al_menu, ayuda=tr("La vida anterior ya está archivada. Tus ranuras no cambian.")))
    app.abrir(Menu(app, tr("Elige un descendiente real para continuar"), ops, escapable=False))
