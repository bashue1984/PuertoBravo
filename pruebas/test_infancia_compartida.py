"""Una sola infancia consultable, sin adjudicar sus premios ni su identidad a otro cuerpo."""
import copy

import pytest

from juego import ciclo_vida as C, infancia_diario as D, menus_infancia_diario as MD
from juego import familia_historica as F, herencia_personaje as H, vidas_epocas as V
from pruebas.test_herencia_personaje import hijo, perfil, elegir
from pruebas.test_historica import pasado, ir, listo_para_nacer
from pruebas.test_infancia_diario import preparar
from pruebas.test_infancia_integracion import elegir as pulsar


def partida(robot):
    p = preparar(robot)
    assert p.sis.infancia.realizar("primaria_casa")["ok"]
    assert p.sis.infancia.realizar("parque")["ok"]
    p.j.infancia.datos["fase"] = "adulta"
    C.cuerpo(p)["edad_dias"] = 35 * C.ANIO
    p.cfg["varios_protagonistas"], p.cfg["mundo_se_abre"] = True, False
    p.cfg["muerte_permanente"], p.cfg["permitir_trucos"] = False, True
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    ident = C.cuerpo(p)["id"]
    return p, {"persona": ident, "filas": D.entradas(p.j.infancia.datos, ident),
               "totales": {k: p.j.infancia.datos[k] for k in D.CONTADORES}}


def comprobar(p, original):
    cuerpo = C.cuerpo(p)
    assert not p.sis.infancia.activa()
    antes = copy.deepcopy((p.dia, p.reloj, p.j.a_dict()))
    copia = D.compartida(p)
    assert copia == original
    copia["filas"][0]["primera"]["dia"] = -1
    copia["totales"]["asistencias"] = -1
    assert D.compartida(p) == original
    MD._abrir(p, p.j, cuerpo)
    menu = p.app.pila[-1]
    totales = menu.opciones[0]
    assert "Infancia compartida" in totales.texto and "1 días de asistencia" in totales.texto
    assert "no repite actividades" in totales.ayuda
    if cuerpo["id"] != original["persona"]:
        assert "Expediente personal" in totales.texto and "0 días de asistencia" in totales.texto
        assert D.entradas(p.j.infancia.datos, cuerpo["id"]) == []
    for titulo, numero in (("Escolaridad y resultados", 1), ("Cuenta de tu infancia", 2)):
        pulsar(p.app, titulo)
        lista = p.app.pila[-1]
        assert len(lista.opciones) == numero + 1
        assert "Asistencias registradas: 1" in lista.opciones[0].ayuda
        p.app.cerrar(lista)
    p.app.cerrar(menu)
    assert antes == (p.dia, p.reloj, p.j.a_dict())


def test_protagonistas_y_perfiles_de_epoca_consultan_las_mismas_decisiones(robot):
    p, original = partida(robot)
    comprobar(p, original)
    otro, texto = p.vp_crear("alex", "m")
    assert otro, texto
    pasado(p)
    assert V.actual(p)["diario"] == original["filas"]
    comprobar(p, original)
    ir(p, "casa_abuela")
    comprobar(p, original)
    ok, texto = p.vp_cambiar_a(otro)
    assert ok, texto
    q = robot.p
    q.app.pila[:] = [q]
    comprobar(q, original)
    pasado(q)
    assert V.actual(q)["diario"] == original["filas"]
    comprobar(q, original)
    q.app.empezar_partida(copy.deepcopy(q.a_dict()))
    comprobar(robot.p, original)


@pytest.mark.parametrize("destino", ["heredero", "reencarnacion"])
def test_sucesor_lee_la_infancia_tras_recargar_sin_repetirla(robot, destino):
    p, original = partida(robot)
    if destino == "heredero":
        p.cfg[H.PREFERENCIAS] = perfil()
        h = hijo(p, "Descendiente", 20)
        p.j.salud = 0
        assert H.muerte_natural(p, automatico=True)
        elegir(robot, "Continuar como Descendiente")
        assert C.cuerpo(p)["id"] == h["id"]
    else:
        assert p.sis.espiritu.entrar(truco=True)
        assert p.sis.espiritu.reencarnar()
    robot.saltar_dialogos()
    assert C.cuerpo(p)["id"] != original["persona"]
    comprobar(p, original)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    comprobar(robot.p, original)
    p.app.empezar_partida(None, infancia=True)
    nueva = D.compartida(robot.p)
    assert not nueva["filas"] and not any(nueva["totales"].values())


def test_totales_sin_diario_no_inventan_actividades_ni_se_mezclan_entre_cuerpos(robot):
    p, original = partida(robot)
    del p.j.infancia.datos[D.CLAVE]
    assert p.sis.espiritu.entrar(truco=True)
    assert p.sis.espiritu.reencarnar()
    assert D.compartida(p) == dict(original, filas=[])
    p.j.comunidad.alma["vidas"][original["persona"]]["expediente"]["persona"] = "otra"
    assert not D.compartida(p)["totales"]


def test_otra_linea_antigua_sin_diario_consulta_la_infancia_compartida(robot, monkeypatch):
    p, original = partida(robot)
    otro, texto = p.vp_crear("alex", "m")
    assert otro, texto
    assert p.vp_cambiar_a(otro)[0]
    q = robot.p
    q.app.pila[:] = [q]
    s = listo_para_nacer(q, monkeypatch)
    linea = V.actual(q)
    assert linea["origen"] != original["persona"]
    linea["diario"] = []
    familia = F.datos(s)
    for clave in ("hijo", "otro_hijo"):
        C.cuerpo(q, C.estado(q)["familia"][familia[clave]])["edad_dias"] = 10 * C.ANIO
    familia["ultimo_resumen"] = None
    s.actualizar(0)
    assert linea["resumenes"][-1]["fuente"] in original["filas"]
    assert not linea["diario"] and not q.j.infancia.datos


def test_si_el_cuerpo_tenia_un_diario_propio_sigue_disponible_por_separado(robot):
    p, original = partida(robot)
    assert p.sis.espiritu.entrar(truco=True)
    assert p.sis.espiritu.reencarnar()
    cuerpo = C.cuerpo(p)
    datos = p.j.infancia.datos
    fila = D.preparar(cuerpo, p.dia, p.reloj, "deberes", p.datos["infancia_actividades"],
                      {"ok": True, "minutos": 5}, datos)
    assert D.registrar(datos, fila, cuerpo, p.dia, p.reloj)
    assert D.compartida(p) == original
    MD._abrir(p, p.j, cuerpo)
    pulsar(p.app, "Expediente personal")
    pulsar(p.app, "Cuenta de tu infancia")
    lista = p.app.pila[-1]
    assert len(lista.opciones) == 2
    assert "deberes" in lista.opciones[0].texto.lower()
