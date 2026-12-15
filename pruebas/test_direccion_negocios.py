"""Turnos y precios coherentes desde la puerta, el teléfono y las dos épocas."""
import copy

import pytest

from juego import afluencia as AF, clientela as CL, dependiente, locales as LO, menus_honrado as MH
from juego import patrimonio_epocas as P, propietarios_contratados as PC
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_patrimonio_epocas import negocio


def remoto(robot, clase, preferido=False):
    p = partida(robot)
    pasado(p)
    if preferido:
        _poner(p, "negocios_preferidos")
    if clase == "empresa":
        l = negocio(p)
    else:
        l = next(l for l in p.lugares.values() if (LO.clase_de(p, l) or {}).get("id") == "bar"
                 and not LO.gestionado(p, l) and l.tipo not in P.TIPOS_IMPERIO
                 and l.tipo != "negocio" and not P.RH.ficha(l))
    p.j.dinero = P.precio(p, l) * 10
    P.menu_inmueble(p, l)
    m = elegir(robot, "Comprar el inmueble:")
    assert p.app.pila[-1] is m
    return p, l, m


def registro(p, l, clase):
    return (p.j.empresa if clase == "empresa" else p.j.locales)[l.id]


def renta(p, l, clase):
    return p.ingreso_negocio(l) if clase == "empresa" else LO.ingreso(p, l)


@pytest.mark.parametrize("clase", ["empresa", "local"])
@pytest.mark.parametrize("escala", ["antes", "realista"])
def test_encargado_permanente_y_solo_rinde_con_horario_ampliado(robot, clase, escala):
    p, l, m = remoto(robot, clase)
    p.cfg["clientela_escala"] = escala
    assert p.sis.afluencia.realista() == (escala == "realista")
    # El cierre de un bar puede caer ya de madrugada. La escala anterior comparte una sola hora de cierre.
    if escala == "realista":
        tipo = AF.tipo_de(p, l)
        abre, cierre = int(tipo["abre"]), int(tipo["cierra"])
        ampliado = cierre + AF.AJ.entero("ampliado_horas")
    else:
        abre, cierre, ampliado = (CL.AJ.entero(k) for k in ("abre", "cierra", "cierra_ampliado"))
    assert abre < cierre < ampliado <= abre + 24

    def horas():
        return {h for h in range(24) if p.sis.clientela.abierto(l, h)}

    e = registro(p, l, clase)
    sueldo = PC.sueldo(p, l)
    assert e["encargado"] and e["emp"] == 0 and e["antiguo_propietario"] and sueldo > 0
    assert any("encargado permanente" in o.texto for o in m.opciones)
    coste_normal = renta(p, l, clase)
    elegir(robot, "Cambiar precios")
    elegir(robot, "Cambiar precios")
    assert e["precios"] == "bajos" and renta(p, l, clase) < coste_normal
    normal = renta(p, l, clase)
    assert horas() == {h % 24 for h in range(abre, cierre)}
    elegir(robot, "Cambiar horario")
    assert e["horario"] == "ampliado" and renta(p, l, clase) > normal
    assert horas() == {h % 24 for h in range(abre, ampliado)}
    assert p.sis.clientela._empresa(l)[:2] == ("bajos", "ampliado")
    assert any(o.texto == "Precios bajos. Horario ampliado." for o in m.opciones)
    elegir(robot, "Contratar personal")
    elegir(robot, "Despedir personal")
    assert e["emp"] == 0 and e["horario"] == "ampliado" and PC.sueldo(p, l) == sueldo
    nombre = e["antiguo_propietario"]["nombre"]
    p.app.cerrar(m)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    l = q.lugares[l.id]
    for lugar in ("casa_abuela", "pb1929_casa_familiar"):
        ir(q, lugar)
        actual = registro(q, l, clase)
        assert (actual["precios"], actual["horario"]) == ("bajos", "ampliado")
        assert actual["emp"] == 0 and actual["antiguo_propietario"]["nombre"] == nombre
        P.menu_inmueble(q, l)
        menu = q.app.pila[-1]
        assert any(o.texto == "Precios bajos. Horario ampliado." for o in menu.opciones)
        q.app.cerrar(menu)


@pytest.mark.parametrize("clase", ["empresa", "local"])
def test_el_truco_se_oye_y_recupera_la_eleccion_guardada(robot, clase):
    p, l, m = remoto(robot, clase)
    elegir(robot, "Cambiar precios")
    e = registro(p, l, clase)
    assert (e["precios"], e["horario"]) == ("altos", "normal")
    _poner(p, "negocios_preferidos")
    assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    for opcion in ("Cambiar precios", "Cambiar horario"):
        inicio = len(robot.app.voz.registro)
        elegir(robot, opcion)
        mensaje = " ".join(robot.app.voz.registro[inicio:])
        assert "El truco mantiene los precios bajos y el horario ampliado" in mensaje
        assert "Precios normales" not in mensaje and "Horario normal" not in mensaje
        assert p.sis.clientela._empresa(l)[:2] == ("bajos", "ampliado")
        assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    p.app.cerrar(m)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    assert q.truco_guardado("negocios_preferidos")
    q.truco_alternar("negocios_preferidos")
    manual = registro(q, l, clase)
    assert (manual["precios"], manual["horario"]) == ("altos", "normal")
    assert q.sis.clientela._empresa(q.lugares[l.id])[:2] == ("altos", "normal")


@pytest.mark.parametrize("clase", ["empresa", "local"])
def test_truco_previo_a_comprar_y_opciones_en_persona(robot, clase):
    p, l, m = remoto(robot, clase, preferido=True)
    e = registro(p, l, clase)
    assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    assert any("El truco mantiene los precios bajos y el horario ampliado" in o.texto for o in m.opciones)
    p.app.cerrar(m)
    if clase == "local":
        LO.menu_local(p, l)
        ops = p.app.pila[-1].opciones
    else:
        ops = MH.opciones_negocio(p, l, lambda: None)
    for etiqueta in ("Precios: bajos", "Horario: ampliado"):
        o = next(o for o in ops if o.texto == etiqueta)
        assert "El truco mantiene" in o.ayuda
        o.accion()
        assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    p.truco_alternar("negocios_preferidos")
    assert (e["precios"], e["horario"]) == ("normales", "normal")


@pytest.mark.parametrize("clase", ["empresa", "local"])
def test_ultima_persona_y_horario_sin_plantilla(robot, clase):
    p = partida(robot)
    l = p.lug("bar_puerto")
    if clase == "empresa":
        p.j.propiedades.append(l.id)
        e = p.hon_emp(l)
        horario, encargado = p.hon_horario, p.hon_encargado
    else:
        LO.tomar(p, l, "deuda", elegir=False)
        LO.cambiar_modo(p, l, "propio")
        e = LO.estado(p, l)
        horario, encargado = lambda l: LO.horario(p, l), lambda l: LO.encargado(p, l)
    horario(l)
    assert e["horario"] == "normal"
    encargado(l)
    horario(l)
    assert e["horario"] == "ampliado"
    encargado(l)
    assert e["horario"] == "normal"
    _poner(p, "negocios_preferidos")
    assert e["horario"] == "ampliado" and not e.get("encargado") and not e["emp"]
    p.truco_alternar("negocios_preferidos")
    assert e["horario"] == "normal"


def test_el_mostrador_comprado_cobra_el_precio_elegido_y_el_rival_lo_reconoce(robot):
    p = partida(robot)
    l = p.lug("bar_puerto")
    p.j.propiedades.append(l.id)
    p.hon_emp(l)
    mostrador = LO.estado_comprado(p, l)
    p.hon_precios(l)
    p.hon_precios(l)
    assert mostrador["precios"] == "bajos"
    turno = dependiente.Turno(p, l, LO.mostrador_local(p, l), propio=mostrador)
    assert turno.factor == pytest.approx(1 - LO.AJ("precios_bajos") / 100)
    vivos = p.sis.negocios_vivos
    assert vivos.factor(l, p.dia) > vivos.factor(l)


@pytest.mark.parametrize("clase", ["empresa", "local"])
def test_llamar_al_titular_anterior_conserva_la_gestion_y_el_truco(robot, clase):
    p, l, menu = remoto(robot, clase)
    p.app.cerrar(menu)
    ir(p, "casa_abuela")
    le = p.sis.llamar_encargado
    e = registro(p, l, clase)
    nombre = e["antiguo_propietario"]["nombre"]
    assert e["encargado"] and not e["emp"]
    assert [x.id for x in le.negocios()].count(l.id) == 1
    if clase == "local":
        assert LO.es_tomado(p, l) and e["modo"] == "propio"
    assert le.encargado(l)["n"] == nombre
    llamada = le.llamar(l)
    assert llamada.titulo.startswith("Hablas con " + nombre)
    elegir(robot, "Precios")
    elegir(robot, "Bajos")
    elegir(robot, "Horario")
    elegir(robot, "Ampliado")
    assert p.app.pila[-1] is llamada and le._empresa(l) is e
    assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    assert p.sis.clientela._empresa(l)[:2] == ("bajos", "ampliado")
    assert le.poner_precios(l, "altos") and le.poner_horario(l, "normal")
    _poner(p, "negocios_preferidos")
    for opcion in ("Precios: bajos", "Horario: ampliado"):
        inicio = len(p.app.voz.registro)
        elegir(robot, opcion)
        assert p.app.pila[-1] is llamada
        assert "El truco mantiene los precios bajos y el horario ampliado" in " ".join(p.app.voz.registro[inicio:])
    assert (e["precios"], e["horario"]) == ("bajos", "ampliado")
    p.truco_alternar("negocios_preferidos")
    assert (e["precios"], e["horario"]) == ("altos", "normal")
    assert le.encargado(l)["n"] == nombre and le._empresa(l) is e


def test_el_local_comprado_recibe_una_sola_clientela_durante_el_turno_extra(robot):
    p, l, menu = remoto(robot, "local")
    p.app.cerrar(menu)
    ir(p, "casa_abuela")
    p.cfg["clientela_escala"] = "realista"
    p.cfg["llamadas_plantilla"] = "no"
    cl = p.sis.clientela
    e = registro(p, l, "local")
    assert l.id in p.j.propiedades and LO.adquirido_como_local(e) and e["genero"]
    lista = cl.negocios()
    mostradores = [estado for x, estado in lista if x.id == l.id]
    assert len(mostradores) == 1 and mostradores[0] is e
    assert all(x.id != "casa_abuela" for x, _ in lista)
    hora = int(AF.tipo_de(p, l)["cierra"]) % 24

    def referencia():
        return p.j.clientela.hoy.get(l.id, {}).get("ref", 0)

    antes = referencia()
    cl._hora(hora)
    assert referencia() == antes
    assert p.sis.llamar_encargado.poner_horario(l, "ampliado")
    # La afluencia de referencia se suma una vez aunque las compras concretas sean aleatorias.
    _, demanda, _ = AF.demanda(p, cl, l, hora)
    assert demanda > 0
    cl._hora(hora)
    assert referencia() == pytest.approx(antes + demanda)
    cl.cerrar_hoy(l)
    cl._hora(hora)
    assert referencia() == pytest.approx(antes + demanda)
