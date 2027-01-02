"""La plantilla reclama las horas impagadas. Solo el dueño decide si vende."""
from typing import NamedTuple

from . import ciclo_vida as C, contactos_vivos, espiritu_estado as E, necesidades_npc
from . import negocio_legalidad, negocios_vida, negocios_vivos, oferta_propietario as OP
from . import patrimonio_epocas as PE, posesion_estado, propietarios_contratados as PC
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def dia(p, l, puesto):
    """Solo la nómina siguiente a una orden explícita da lugar a una reclamación."""
    caso = puesto.get("horas_extra")
    if not caso or caso["fase"] != "pendiente" or not E.local(p) or not _comprador(p, l, puesto):
        return
    if caso["veces"] == 1:
        caso["fase"] = "oferta"
        aviso = tr("{nombre} quiere recomprar {local} por las horas extra sin pagar. Puedes responder en la gestión del negocio.")
    else:
        caso["fase"] = "toma"
        faltan = p.j.negocios_vida.faltan
        previas = faltan.get(l.id, 0)
        paro = max(0, _equipo(p, l) - previas)
        caso.update(dia_paro=p.dia, paro=paro, previas=previas)
        faltan[l.id] = previas + paro
        aviso = tr("{nombre} intenta tomar el control de {local}. La plantilla para hoy. Defiende el negocio o paga las horas extra en su menú.")
    p.decir(aviso.format(nombre=puesto["nombre"], local=l.nombre), True)


def _puesto(p, l):
    if (l is None or l.id not in p.j.propiedades or not PE.edificio(p, l) or not PE.propio(p, l.id)
            or not OP.comercial(p, l) or not PE.permitido(p) or posesion_estado.activa(p)):
        return None
    e = p.j.empresa.get(l.id, {})
    puesto = e.get("antiguo_propietario")
    if e.get("encargado") and isinstance(puesto, dict) and puesto.get("lugar") == l.id:
        return puesto


def _equipo(p, l):
    local = p.j.locales.get(l.id, {})
    empleados = local if local.get("modo") == "propio" else p.j.empresa[l.id]
    return 1 + int(empleados.get("emp", 0))  # El encargado también hace el turno.


def _animo(p, l, veces):
    for persona in p.sis.negocios.plantilla(l):
        negocios_vida.ajustar_plantilla(persona, veces * negocios_vida.AJ.entero("paga_animo"))
    p._estado_titular = None


class Comprador(NamedTuple):
    tipo: str
    titular: dict
    cuenta: dict
    campo: str
    actor: object


def _comprador(p, l, puesto):
    """Recupera la cuenta del titular original. Nunca sustituye a otra persona por su nombre."""
    tipo = puesto.get("tipo_titular", "jefe" if puesto.get("id") else "local")
    clave = puesto.get("clave_titular")
    actor, campo = None, "dinero"
    if tipo == "conocido" and clave:
        titular = (p.j.trucos.get("vida") or {}).get(clave[0])
        if (not titular or titular.get("negocio") or titular.get("titular_negocio")
                or not contactos_vivos.conocido(p, titular) or not contactos_vivos.conocido(p, dict(clave[1]))):
            return None
        cuenta = titular
    elif tipo == "jefe":
        _, titular = PC.origen(p, l)
        if (not titular or not titular.get("empleo_temporal") or titular.get("resuelto")
                or titular.get("id") != puesto.get("id")):
            return None
        cuenta = titular
    elif tipo == "residente" and clave:
        titular = next((r for grupo in ("familia", "sociales", "residentes")
                        for r in p.j.ciclo_vida.get(grupo, {}).values() if r.get("cuerpo", {}).get("id") == clave
                        and isinstance(r.get("propiedades"), list) and contactos_vivos.disponible(p, r)), None)
        if not titular:
            return None
        actor = next((q for q in necesidades_npc.actores(p) if (getattr(q, "ciclo_vida", None) or {}).get("id") == clave), None)
        cuenta = getattr(actor, "tr_bolsillo", None) or titular.get("fisico", {}).get("tr_bolsillo", {})
    elif tipo in ("regalo", "social") and clave and contactos_vivos.social(p, clave):
        titular = cuenta = p.sn(clave)
        campo = "ahorro"
    elif tipo == "local":
        titular = cuenta = puesto
        campo = "precio_venta"
    else:
        return None
    return Comprador(tipo, titular, cuenta, campo, actor)


def _levantar_paro(p, l, caso):
    # El juego reinicia las ausencias cada mañana. No tocar las de otro día.
    if caso.get("dia_paro") == p.dia:
        faltan = p.j.negocios_vida.faltan
        actuales = faltan.get(l.id, 0)
        quitar = min(caso["paro"], max(0, actuales - caso["previas"]))
        if quitar:
            faltan[l.id] = actuales - quitar


def _liquidar(p, l, puesto):
    caso = puesto.pop("horas_extra")
    _levantar_paro(p, l, caso)
    _animo(p, l, caso["veces"])
    n = caso["encargado"]
    puesto["cobrado"] += n
    if puesto.get("id"):
        _, jefe = PC.origen(p, l)
        if jefe and jefe.get("id") == puesto["id"]:
            jefe["dinero"] = jefe.get("dinero", 0) + n
            for q, registro in getattr(p, "_sucesion_actores", {}).items():
                if registro is jefe and not q.muerto:
                    q.dinero = getattr(q, "dinero", 0) + n
    else:
        OP.abonar_sueldo(p, puesto, n)


def _importe(p, l, puesto, comprador):
    if (not comprador or OP.titular(p, l) or l.id in (p.j.trucos.get("deudas") or {})
            or any(c.get("lugar") == l.id for c in p.j.creditos)):
        return 0
    tope = int(PE.precio(p, l) * negocios_vivos.AJ("traspaso_pct") / 100)
    return max(0, min(tope, int(comprador.cuenta.get(comprador.campo, 0))) - puesto["horas_extra"]["deuda"])


def _vender(p, l, puesto, comprador, importe):
    tipo, titular, cuenta, campo, actor = comprador
    clave = puesto.get("clave_titular")
    # La cifra anunciada es el neto. De la oferta bruta salen primero los atrasos.
    bruto = importe + puesto["horas_extra"]["deuda"]
    cuenta[campo] -= bruto
    if tipo == "conocido":
        titular.update(negocio=l.id, titular_negocio=dict(clave[1]))
    elif tipo == "jefe":
        titular.pop("empleo_temporal", None)
        for q, registro in getattr(p, "_sucesion_actores", {}).items():
            if registro is titular and getattr(q, "_sucesion_jefe", None) == puesto["id"]:
                q.empleo_temporal = {}
                if (getattr(q, "ficha", None) or {}).get("empleo") == l.id:
                    q.ficha.pop("empleo")
                q.dinero = max(0, getattr(q, "dinero", 0) - bruto)
    elif tipo == "residente":
        titular["propiedades"].append(l.id)
        titular["fisico"].update(dinero=cuenta[campo], tr_bolsillo=cuenta)
        if actor is not None:
            actor.dinero, actor.tr_bolsillo = cuenta[campo], cuenta
    elif tipo == "regalo":
        p.ced()["cedidos"][l.id] = {"dia": p.dia, "tipo": "sueno", "pid": clave, "a": puesto["nombre"], "era": "comprado"}
        for c in titular["cumplidos"]:
            if c.get("local") == l.id:
                c.pop("recuperado", None)
    _liquidar(p, l, puesto)
    negocio_legalidad.retirar(p, l.id, p.j.cajas.get(l.id, 0))
    caja = p._ced_comprado(l)
    p.j.locales.pop(l.id, None)
    if l.id in p.imp()["locales"]:
        p.imp()["locales"].remove(l.id)
    p.ced()["adquirido"].pop(l.id, None)
    p.j.banco += importe
    PE.sincronizar(p)
    p.son("dinero", cat="interfaz")
    p.decir(tr("{nombre} recupera {local}. Recibes {importe} en el banco.").format(
        nombre=puesto["nombre"], local=l.nombre, importe=euros(importe)) + " " + caja, True)


def opciones(p, l, menu_padre, *, remoto=False):
    puesto = _puesto(p, l)
    if not puesto:
        return []
    app, j, cuerpo, mundo = p.app, p.j, C.cuerpo(p), p.mundo
    caso = puesto.get("horas_extra")
    fase = caso["fase"] if caso else None
    equipo = _equipo(p, l)
    lista_gestion = []

    def padre():
        return menu_padre() if remoto else menu_padre

    def vigente():
        return (app.pila and app.pila[-1] is padre() and p.j is j and p.mundo is mundo and C.cuerpo(p) is cuerpo
                and _puesto(p, l) is puesto and puesto.get("horas_extra") is caso and (not caso or caso["fase"] == fase)
                and _equipo(p, l) == equipo)

    def terminar(texto):
        PE.recordar(p, l.id)
        padre().refrescar(False)
        p.decir(texto, True)

    def confirmar(titulo, acciones):
        if not vigente():
            return

        def responder(accion):
            if not app.pila or app.pila[-1] is not menu:
                return
            app.cerrar(menu)
            if accion and vigente():
                accion()

        lista = [Opcion(tr("Volver"), lambda: responder(None), ayuda=tr("Volver"))]
        lista.extend(Opcion(txt, lambda fn=fn: responder(fn), ayuda=titulo) for txt, fn in acciones)
        menu = Menu(app, titulo, lista)
        app.abrir(menu)

    if (not caso or fase == "rechazada") and _comprador(p, l, puesto):
        aviso = tr("¿Imponer horas extra sin pagar? Baja el ánimo. El antiguo titular puede pedir la recompra y, si reincides, intentar tomar el control.")

        def imponer():
            if not _comprador(p, l, puesto):
                return
            paga = negocios_vida.AJ.entero("paga_precio")
            deuda = (caso or {}).get("deuda", 0) + equipo * paga
            puesto["horas_extra"] = {"fase": "pendiente", "deuda": deuda, "veces": 1 + (caso or {}).get("veces", 0),
                                      "encargado": (caso or {}).get("encargado", 0) + paga}
            _animo(p, l, -1)
            terminar(tr("La plantilla reclama {importe}. Puedes pagar antes de la próxima nómina.").format(importe=euros(deuda)))

        lista_gestion.append(Opcion(tr("Exigir horas extra sin pagarlas"),
                                    lambda: confirmar(aviso, [(tr("Sí"), imponer)]), ayuda=aviso))
    if caso:
        def pagar():
            if not vigente() or not p.pagar_sin_fiar(caso["deuda"]):
                return
            _liquidar(p, l, puesto)
            terminar(tr("Has pagado las horas extra. La plantilla retira la reclamación."))

        lista_gestion.append(Opcion(tr("Pagar las horas extra, {importe}").format(importe=euros(caso["deuda"])), pagar,
                                    ayuda=tr("Pagas los atrasos, mejora el ánimo y conservas el negocio.")))
    if fase in ("oferta", "toma"):
        titulo = (tr("Oferta de recompra de {nombre}") if fase == "oferta" else tr("Intento de toma hostil de {nombre}")).format(nombre=puesto["nombre"])

        def rechazar():
            _levantar_paro(p, l, caso)
            caso["fase"] = "rechazada"
            terminar(tr("Conservas el negocio. Sigues debiendo las horas extra."))

        def responder():
            if not vigente():
                return
            comprador = _comprador(p, l, puesto)
            n = _importe(p, l, puesto, comprador)

            def vender():
                actual = _comprador(p, l, puesto)
                if (not actual or comprador.titular is not actual.titular or comprador.cuenta is not actual.cuenta
                        or _importe(p, l, puesto, actual) != n):
                    padre().refrescar(False)
                    p.decir(tr("La oferta ha cambiado. Vuelve a consultar el precio y el titular."), True)
                    return
                _vender(p, l, puesto, actual, n)
                if remoto:
                    padre().refrescar(False)
                else:
                    app.cerrar(padre())

            acciones = [(tr("Rechazar la oferta") if fase == "oferta" else tr("Defender el negocio"), rechazar)]
            if n:
                acciones.append((tr("Vender {local} a {nombre} por {importe}").format(
                    local=l.nombre, nombre=puesto["nombre"], importe=euros(n)), vender))
            confirmar(titulo, acciones)

        lista_gestion.append(Opcion(titulo, responder, ayuda=tr("Puedes negarte. Solo vendes si eliges vender por el importe anunciado.")))
    return lista_gestion
