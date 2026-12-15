"""Identidades, bienes, genealogía y fuentes reales al cruzar las épocas."""
import copy
import json

import pygame
import pytest

from editor import modelo
from juego import ciclo_vida as C, vidas_epocas as V, familia_historica as F, empresa_temporal as ET
from juego import familia_cuidados as FC, infancia_diario as ID, espiritu_estado as E
from juego import menus_historica as UI, doble_jugador as D
from juego.historia_ajustes import AJ
from pruebas.test_182_trucos import _partida, _poner


def partida(robot, **opciones):
    p = _partida(robot, mundo_se_abre=False, varios_protagonistas=True, muerte_permanente=False, **opciones)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    p.j.dinero = 50000
    C.cuerpo(p)
    return p


def ir(p, lugar):
    l = p.lugares[lugar]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    assert p.mundo.id == l.mapa
    p.app.pila[:] = [p]
    return l


def pasado(p):
    ir(p, "pb1929_casa_familiar")
    assert p.sis.historica.activa()
    return p.sis.historica


def padres(p):
    c, e = C.cuerpo(p), C.estado(p)
    ids = []
    casa = p.lugares["casa_abuela"]
    for parentesco, genero, nombre in (("padre", "h", "Padre"), ("madre", "m", "Madre")):
        r = FC._crear(p, nombre, 49, casa, [], "infancia", genero=genero)
        r["parentesco"] = parentesco
        ids.append(r["id"])
        p.j.conocidos.append({"familia_id": r["id"], "nombre": nombre})
    c["padres"] = ids
    p.sis.herencias_hogares.preparar()
    return ids, copy.deepcopy(e["familia"])


def fuente(p, edad=6):
    c = C.cuerpo(p)
    antes = c["edad_dias"]
    c["edad_dias"] = edad * C.ANIO
    ficha = next(a for a in p.datos["infancia_actividades"] if a["tipo"] == "escuela")
    d = p.j.infancia.datos
    entrada = ID.preparar(c, p.dia, p.reloj, ficha["id"], p.datos["infancia_actividades"],
                         {"ok": True, "minutos": 5}, d)
    assert entrada and ID.registrar(d, entrada, c, p.dia, p.reloj)
    filas = ID.entradas(d, c["id"])
    c["edad_dias"] = antes
    return filas


def listo_para_nacer(p, monkeypatch):
    s = pasado(p)
    monkeypatch.setitem(AJ.n, "dias_obra", 1)
    monkeypatch.setitem(AJ.n, "dias_gestacion", 1)
    p.j.dinero = 50000
    assert F.cita(s) and F.cita(s)
    assert F.formalizar(s)
    assert F.construir(s)
    p.pasar_horas(24)
    s.actualizar(0)
    assert F.datos(s)["obra"]["terminada"]
    ir(p, "pb1929_hospital")
    assert F.nacimiento(s)
    p.pasar_horas(24)
    s.actualizar(0)
    return s


def test_ida_vuelta_no_copia_bienes_edad_ni_padres(robot):
    p = partida(robot)
    ids, familiares = padres(p)
    c = C.cuerpo(p)
    c["edad_dias"] = 33 * C.ANIO
    ident = c["id"]
    p.j.dinero = 45678
    p.j.objetos["linterna"] = 7
    p.j.propiedades.append("casa_abuela")
    contactos = copy.deepcopy(p.j.conocidos)
    p.j.hab["punteria"] = 1234
    s = pasado(p)
    historico = C.cuerpo(p)["id"]
    assert historico != ident and C.edad(p) == 18
    assert C.cuerpo(p).get("padres") == []
    assert not set(ids).intersection(C.estado(p)["familia"])
    assert p.j.dinero != 45678 and p.j.objetos.get("linterna", 0) != 7
    assert p.j.propiedades.count("casa_abuela") == 1 and p.j.conocidos != contactos
    assert "casa_abuela" in ET.consultar(p)["patrimonio"]["lineas"][V.actual(p)["id"]]["titulos"]
    assert p.j.hab["punteria"] == 1234
    assert not p.j.comunidad.alma["revelada"]
    p.j.nombre = "Persona histórica"
    p.j.dinero = 123
    p.j.objetos["linterna"] = 2
    p.pasar_horas(24)
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == ident and C.edad(p) == 33
    assert p.j.dinero == 45678 and p.j.objetos["linterna"] == 7
    assert p.j.conocidos == contactos and C.estado(p)["familia"] == familiares
    assert not s.activa()
    pasado(p)
    assert C.cuerpo(p)["id"] == historico
    assert p.j.nombre == "Persona histórica" and p.j.dinero == 123
    assert p.j.objetos["linterna"] == 2


def test_guardar_cargar_no_recursa_y_restaura_ambas_personas(robot):
    p = partida(robot)
    actual = C.cuerpo(p)["id"]
    pasado(p)
    antiguo = C.cuerpo(p)["id"]
    p.j.dinero = 77
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert C.cuerpo(q)["id"] == antiguo and q.j.dinero == 77
    assert V.actual(q)["origen"] == actual
    ir(q, "casa_abuela")
    assert C.cuerpo(q)["id"] == actual and q.j.dinero == 50000
    pasado(q)
    assert C.cuerpo(q)["id"] == antiguo and q.j.dinero == 77


def test_obra_nativa_cobra_una_vez_y_se_conserva_al_cargar(robot, monkeypatch):
    p = partida(robot)
    s = pasado(p)
    p.j.dinero = 20000
    monkeypatch.setitem(AJ.n, "dias_obra", 1)
    assert F.construir(s)
    resto = p.j.dinero
    assert resto == 8000 and not F.construir(s) and p.j.dinero == resto
    assert p.lugares["pb1929_casa_familiar"].tipo != "casa"
    p.pasar_horas(24)
    s.actualizar(0)
    assert p.lugares["pb1929_casa_familiar"].tipo == "casa"
    assert p.j.propiedades.count("pb1929_casa_familiar") == 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    q.sis.historica.actualizar(0)
    assert q.lugares["pb1929_casa_familiar"].tipo == "casa"
    assert q.j.propiedades.count("pb1929_casa_familiar") == 1


@pytest.mark.parametrize("genero", ["h", "m"])
def test_nacimiento_nativo_dos_familias_ids_futuros_y_parentesco(robot, monkeypatch, genero):
    p = partida(robot)
    p.j.genero = genero
    ids, original = padres(p)
    s = listo_para_nacer(p, monkeypatch)
    f, e = F.datos(s), C.estado(p)
    assert f["hijo"] == ids[0] and f["otro_hijo"] == ids[1]
    a, b = e["familia"][ids[0]], e["familia"][ids[1]]
    assert C.edad(p, a) < 1 and C.edad(p, b) < 1
    assert C.cuerpo(p)["id"] in a["padres"]
    assert set(b["padres"]) == set(f["otros"]) and not set(a["padres"]).intersection(b["padres"])
    assert f["nacimiento"]["madre"] == (C.cuerpo(p)["id"] if genero == "m" else F.pareja(s)["id"])
    assert not F.nacimiento(s) and len(e["nacimientos"]) == 1
    FC.entrando_mapa(p)
    actor = next(q for q in p.personas if getattr(q, "_familia_id", None) == a["id"])
    assert FC.romance_permitido(p, actor) is False
    antes = [C.edad(p, r) for r in (a, b)]
    p.pasar_horas(24)
    assert all(C.edad(p, r) > edad for r, edad in zip((a, b), antes))
    ir(p, "casa_abuela")
    for ident in ids:
        r = C.estado(p)["familia"][ident]
        assert r["cuerpo"]["edad_dias"] == original[ident]["cuerpo"]["edad_dias"]
        assert r["padres"]
    assert C.cuerpo(p)["padres"] == ids


def test_crianza_solo_refleja_registro_real_no_inventa_notas(robot, monkeypatch):
    p = partida(robot)
    filas = fuente(p)
    s = listo_para_nacer(p, monkeypatch)
    f = F.datos(s)
    for clave in ("hijo", "otro_hijo"):
        C.cuerpo(p, C.estado(p)["familia"][f[clave]])["edad_dias"] = 6 * C.ANIO
    f["ultimo_resumen"] = None
    s.actualizar(0)
    registros = V.actual(p)["resumenes"]
    assert registros and registros[-1]["fuente"] == filas[0]
    assert registros[-1]["fuente"]["persona"] == V.actual(p)["origen"]
    assert not p.j.infancia.datos
    antes = len(registros)
    s.actualizar(0)
    assert len(registros) == antes
    UI.resumenes(s)
    assert any(filas[0]["resultado"] in o.texto for o in p.app.pila[-1].opciones)
    p.app.pila[:] = [p]
    V.actual(p)["diario"] = []
    p.pasar_horas(24)
    assert V.actual(p)["resumenes"][-1]["fuente"] is None


def test_mision_terminada_desbloquea_pero_visitar_y_saltar_no(robot):
    p = partida(robot, trucos=False)
    pasado(p)
    assert not p.sis.espiritu.entrar()
    p.completadas.append("ncf1")
    p.saltadas.append("ncf1")
    p.sis.historica.actualizar(0)
    assert not p.j.comunidad.alma["fin_1929"]
    p.completadas.remove("ncf1")
    p.saltadas.remove("ncf1")
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "ncf1"))
    p.iniciar_mision(m)
    assert p.mision["def"]["id"] == "ncf1"
    p._completar_mision()
    assert "ncf1" in p.completadas and p.j.comunidad.alma["fin_1929"]
    assert p.sis.espiritu.entrar() and E.observador(p)


def test_guardado_final_antiguo_desbloquea_sin_aceptar_final_saltado(robot):
    p = partida(robot, trucos=False)
    p.completadas.extend(["nc11", "ncf2"])
    p.sis.historica.actualizar(0)
    assert p.j.comunidad.alma["fin_1929"]
    assert p.sis.espiritu.entrar()


def test_doble_de_cuerpo_historico_esta_en_su_epoca_no_es_el_padre(robot):
    p = partida(robot)
    presentes, _ = padres(p)
    _poner(p, D.TRUCO)
    previo = C.cuerpo(p)["id"]
    pasado(p)
    q = p.sis.doble_jugador.actor
    r = p.j.comunidad.doble["actual"]
    assert q in p.personas and r["dueno"] == C.cuerpo(p)["id"]
    assert r["mapa"] == "puerto_bravo_1929"
    assert C.cuerpo(p, q)["id"] not in presentes + [previo, C.cuerpo(p)["id"]]
    ir(p, "casa_abuela")
    q2 = p.sis.doble_jugador.actor
    assert q2 is not q and q not in p.personas and q2 in p.personas
    assert p.j.comunidad.doble["actual"]["dueno"] == previo
    assert p.j.comunidad.doble["actual"]["mapa"] == "puerto_bravo"


def test_protagonistas_no_comparten_persona_historica(robot):
    p = partida(robot)
    otro, texto = p.vp_crear("alex", "m")
    assert otro, texto
    s = pasado(p)
    primer = C.cuerpo(p)["id"]
    origen = V.actual(p)["origen"]
    assert p.vp_cambiar_a(otro)[0]
    q = robot.p
    q.app.pila[:] = [q]
    pasado(q)
    assert C.cuerpo(q)["id"] != primer
    assert len(V.estado(q)["lineas"]) == 2
    assert V.actual(q)["origen"] != origen


def test_perfil_muerto_no_resucita_y_viaje_espiritual_sigue_observador(robot):
    p = partida(robot)
    presente = C.cuerpo(p)["id"]
    pasado(p)
    alma = p.j.comunidad.alma
    alma["vidas"][presente]["cuerpo"]["muerto"] = True
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["muerto"] and p.j.salud <= 0
    assert p.sis.espiritu.renacer_hospital()
    assert p.sis.espiritu.entrar(truco=True)
    pasado(p)
    assert E.en_espiritu(p) and E.observador(p)
    assert p.j.comunidad.alma["revelada"]


def test_mapa_rechazado_no_captura_ni_cambia_identidad(robot):
    p = partida(robot)
    ident = C.cuerpo(p)["id"]
    p.cambiar_mapa("inexistente", 0, 0)
    assert C.cuerpo(p)["id"] == ident and not V.consultar(p)
    assert p.sis.historica.pendiente is None


def test_familia_oficial_conserva_extras_sin_duplicar_padres_ni_1929(robot):
    p = partida(robot)
    p.j.personaje = "dani"
    ids, _ = padres(p)
    miembros = p.sis.familia_prota.miembros()
    assert "madre" not in [m["id"] for m in miembros]
    assert "hermano" in [m["id"] for m in miembros]
    pasado(p)
    assert p.sis.familia_prota.miembros() == []
    ir(p, "casa_abuela")
    assert "hermano" in [m["id"] for m in p.sis.familia_prota.miembros()]
    assert C.cuerpo(p)["padres"] == ids


def test_editor_datos_historicos_sin_excepciones(robot):
    p = partida(robot)
    assert p.datos["historica"]
    m = modelo.Mod.desde_crudo({"historica": p.datos["historica"]})
    errores, avisos = modelo.comprobar(m, modelo.Catalogo())
    assert not errores, (errores, avisos)

def test_menu_nativo_decision_obsoleta_no_cambia_otra_vida(robot):
    p = partida(robot)
    s = pasado(p)
    p.j.dinero = 20000
    UI.abrir(s)
    menu = p.app.pila[-1]
    opcion = next(o for o in menu.opciones if o.texto.startswith("Construir la casa"))
    guardada = opcion.accion
    ir(p, "casa_abuela")
    antes = p.j.dinero
    guardada()
    assert p.j.dinero == antes and not F.datos(s).get("obra")


def test_casa_baul_del_presente_sigue_siendo_destino_historico(robot):
    from juego import epocas, patrimonio_epocas as P
    p = partida(robot)
    assert p.j.propiedades.count("casa_abuela") == 1
    p.j.baul_epoca["casa"] = "casa_abuela"
    cuerpo_presente = C.cuerpo(p)["id"]
    pasado(p)
    assert C.cuerpo(p)["id"] != cuerpo_presente
    assert epocas.casa_baul(p) is p.lugares["casa_abuela"]
    # La cartera compartida conserva un título, no otra casa ni otro baúl.
    assert p.j.propiedades.count("casa_abuela") == 1
    assert P.cartera(p)["titulos"]["casa_abuela"]["id"] == "casa_abuela"
    perfil = V.actual(p)["perfiles"][V.PRESENTE]
    assert perfil["propiedades"].count("casa_abuela") == 1
    assert perfil["baul_epoca"]["casa"] == "casa_abuela"
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == cuerpo_presente
    assert epocas.casa_baul(p) is p.lugares["casa_abuela"]
    assert p.j.propiedades.count("casa_abuela") == 1

def test_caja_stock_y_recibos_reales_son_unicos_entre_epocas_y_protagonistas(robot):
    p = partida(robot)
    libro = p.sis.reparto_leche._libro()
    assert libro is not None
    libro["caja"] -= 7
    libro["stock"] -= 2
    esperado = copy.deepcopy(p.j.reparto_leche.datos)
    otro, texto = p.vp_crear("alex", "m")
    assert otro, texto
    pasado(p)
    assert p.j.reparto_leche.datos == esperado
    p.sis.reparto_leche._libro()["caja"] -= 3
    esperado = copy.deepcopy(p.j.reparto_leche.datos)
    ir(p, "casa_abuela")
    assert p.j.reparto_leche.datos == esperado
    assert p.vp_cambiar_a(otro)[0]
    assert robot.p.j.reparto_leche.datos == esperado

def test_idioma_ingles_carga_las_voces_textuales_historicas(monkeypatch):
    from pathlib import Path
    from juego import i18n
    raiz = Path(__file__).resolve().parents[1]
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar("en") == "en"
        base = json.loads((raiz / "data" / "idiomas" / "en" / "textos.json").read_text(encoding="utf-8"))
        principal = base.get("textos", base)
        for nombre in ("historica", "espiritu_core"):
            documento = json.loads((raiz / "data" / "idiomas" / "en" / "mods" / (nombre + ".json")).read_text(encoding="utf-8"))
            assert set(documento) == {"textos"}
            for origen, destino in documento["textos"].items():
                assert i18n.tr(origen) == principal.get(origen, destino), origen
    finally:
        i18n.cargar(anterior)
