"""Convivencia en la calle, con el personal de cada sede y en distintas épocas."""
import copy

import pygame
import pytest

from juego import menus_lugar, menus_justicia, nucleo_estado, policia_personal, seleccion_robo
from juego.entidades import Persona, Vehiculo
from pruebas.test_180_noches import _adultos, _cerrar_hasta
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_tiempo_juntos import detener


def opciones(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def test_agente_habla_sin_borrar_estrellas_y_reacciona_a_una_amenaza(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x") as p:
        _cerrar_hasta(robot, p)
        p.j.estrellas = 4
        uno, dos = (Persona("policia", *p.pos(), nombre=n) for n in ("Amaya", "Rafael"))
        for agente in (uno, dos):
            policia_personal.marcar(p, agente)
        uno.arma = "pistola"
        p.personas[:] = [uno, dos]
        assert p.persona_para_hablar() is uno
        robot.tecla(pygame.K_j)
        assert "Coquetear" in opciones(robot) and "Agente pacífico" in robot.app.pila[-1].titulo
        for titulo in ("Comer con ", "Pasar tiempo con ", "Invitar al núcleo: "):
            assert sum(t.startswith(titulo) for t in opciones(robot)) == 1
        assert not uno.hostil and p.j.estrellas == 4
        _elegir(robot, "Insultar")
        assert uno.provocado and uno.hostil and not dos.hostil
        assert uno.tipo == "policia" and uno.arma == "pistola" and uno.estado == "ataca"
        assert p.persona_para_hablar() is dos


def test_ayuntamiento_con_alcalde_real(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="apagado") as p:
        _cerrar_hasta(robot, p)
        l = p.lugares["ayuntamiento"]
        p.j.x, p.j.y = l.x, l.y
        menus_lugar.lugar(p, l)
        assert "Personas de este lugar" in opciones(robot)
        _elegir(robot, "Personas de este lugar")
        assert any(p.alc_alcalde(l.mapa)["nombre"] in t for t in opciones(robot))

        a = p.alc_alcalde(l.mapa)
        _elegir(robot, p.alc_cargo(a["genero"]))
        detener(p)
        puesto = next(x for x in p.j.ciclo_vida["personal_lugares"].values() if x["ficha"]["nombre"] == a["nombre"])
        f = puesto["ficha"]
        f.update(disponible=True, le_atraen="hm")
        for i in range(10):
            _elegir(robot, "Comer con " if i % 2 else "Pasar tiempo con ")
        assert f["confianza"] == 100
        _elegir(robot, "Invitar al núcleo: ")
        assert nucleo_estado.miembro(p, puesto)
        assert "Proponer un encuentro privado" not in opciones(robot)
        _elegir(robot, "Coquetear")
        assert f["interes"]
        assert "Intercambiar números para una cita" not in opciones(robot)
        _elegir(robot, "Organizar citas en Vida social")
        pid = f["contacto_id"]
        assert p.persona_social(pid)["nombre"] == a["nombre"]
        assert nucleo_estado.contacto(p, pid)
        _elegir(robot, "Proponer un encuentro privado")
        assert f["privado_dia"] == p.dia and "Proponer un encuentro privado" not in opciones(robot)
        _cerrar_hasta(robot, p)
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = robot.p
        l = p.lugares["ayuntamiento"]
        p.j.x, p.j.y = l.x, l.y
        menus_lugar.lugar(p, l)
        _elegir(robot, "Personas de este lugar")
        _elegir(robot, p.alc_cargo(a["genero"]))
        assert "Abrir su ficha de Vida social" in opciones(robot)
        assert not any(t.startswith("Invitar al núcleo") for t in opciones(robot))
        assert nucleo_estado.contacto(p, pid)
        assert p.relacion(pid)["afinidad"] >= 100
        antes = p.reloj
        p.poc()["alcalde"] = next(b["id"] for b in p.po_personas() if b["id"] != a["pid"])
        _elegir(robot, "Comer con ")
        assert p.reloj == antes and p.alc_alcalde(l.mapa)["nombre"] != a["nombre"]


def test_visitas_personal_en_lugares_publicos(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="apagado") as p:
        _cerrar_hasta(robot, p)
        p.reloj = 720
        for ident in ("ayuntamiento", "hospital", "comisaria", "puerto_bravo_aeropuerto", "emb_puerto"):
            l = p.lugares[ident]
            p.j.x, p.j.y = l.x, l.y
            if ident == "ayuntamiento":
                menus_justicia.menu_juzgado(p, l)
            else:
                menus_lugar.lugar(p, l)
            assert opciones(robot).count("Personas de este lugar") == 1, (ident, opciones(robot)[:3])
            _elegir(robot, "Personas de este lugar")
            robot.tecla(pygame.K_RETURN)
            for prefijo in ("Comer con ", "Pasar tiempo con ", "Invitar al núcleo: ", "Coquetear"):
                assert sum(t.startswith(prefijo) for t in opciones(robot)) == 1, (ident, prefijo, opciones(robot))
            _cerrar_hasta(robot, p)
            p.salir_interior(silencio=True)


def test_no_se_impone_una_cita_ni_se_puede_usar_un_menu_antiguo(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="apagado") as p:
        _cerrar_hasta(robot, p)
        l = p.lugares["hospital"]
        p.j.x, p.j.y = l.x, l.y
        menus_lugar.lugar(p, l)
        _elegir(robot, "Personas de este lugar")
        robot.tecla(pygame.K_RETURN)
        f = next(iter(p.j.ciclo_vida["personal_lugares"].values()))["ficha"]
        f.update(disponible=False, confianza=90)
        _elegir(robot, "Coquetear")
        assert f["calabazas"] and "Coquetear" not in opciones(robot)
        assert "Proponer un encuentro privado" not in opciones(robot)
        vieja = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comer con "))
        robot.tecla(pygame.K_ESCAPE)
        antes = p.reloj, f["confianza"]
        vieja.accion()
        assert (p.reloj, f["confianza"]) == antes


def test_casa_de_labranza_y_coto_en_villaseca(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="apagado") as p:
        _cerrar_hasta(robot, p)
        p.reloj = 720
        for ident in ("vs_granja", "vs_coto"):
            l = p.lugares[ident]
            if p.mundo.id != l.mapa:
                p.cambiar_mapa(l.mapa, l.x, l.y)
            p.j.x, p.j.y = l.x, l.y
            menus_lugar.lugar(p, l)
            assert opciones(robot).count("Personas de este lugar") == 1, (ident, opciones(robot)[:2])
            _elegir(robot, "Personas de este lugar")
            if ident == "vs_granja":
                assert opciones(robot)[0].startswith("Personal de la granja")
            robot.tecla(pygame.K_RETURN)
            assert "Coquetear" in opciones(robot)
            assert any(t.startswith("Comer con ") for t in opciones(robot))
            _cerrar_hasta(robot, p)
            p.salir_interior(silencio=True)


def test_la_visita_real_se_puede_tratar_dentro_y_no_desde_la_calle(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x", horarios="apagado") as p:
        _cerrar_hasta(robot, p)
        l = p.lugares["hospital"]
        p.j.x, p.j.y = l.x, l.y
        q = Persona("civil", *p.pos(), "Violeta")
        q.ficha = {"nombre": "Violeta", "edad": 33, "confianza": 50, "genero": "m", "disponible": True, "le_atraen": "hm"}
        q.necesidades_mapa, q.necesidades_lugar = l.mapa, l.id
        p.personas[:] = [q]
        assert p.persona_para_hablar() is None
        menus_lugar.lugar(p, l)
        _elegir(robot, "Personas de este lugar")
        _elegir(robot, "Hablar con Violeta")
        detener(p)
        _elegir(robot, "Pasar tiempo con Violeta")
        assert q.ficha["confianza"] == 60
        q.necesidades_lugar = ""
        _elegir(robot, "Comer con Violeta")
        assert q.ficha["confianza"] == 60


def test_j_responde_a_cada_agente_y_respeta_una_seleccion_explicita(robot):
    with _adultos(robot, atraccion="todos", mi_genero="x") as p:
        _cerrar_hasta(robot, p)
        p.j.estrellas = 4
        uno, dos = (Persona("policia", *p.pos(), nombre=n) for n in ("Irene", "Pablo"))
        civil = Persona("civil", *p.pos(), nombre="Elena")
        p.personas[:] = [civil, uno, dos]
        for agente in (uno, dos):
            policia_personal.marcar(p, agente)
        seleccion_robo.anotar(p, civil, "tab")
        assert p.persona_para_hablar() is civil
        seleccion_robo.invalidar(p)
        for agente in (uno, dos):
            assert p.persona_para_hablar() is agente
            robot.tecla(pygame.K_j)
            assert "Agente pacífico" in robot.app.pila[-1].titulo
            assert agente.pacifico_hablado
            _cerrar_hasta(robot, p)
        assert p.j.estrellas == 4 and p.persona_para_hablar() is civil


@pytest.mark.parametrize("velocidad", [0, 5])
def test_agente_pacifico_puede_comer_y_unirse_durante_una_busqueda(robot, velocidad):
    with _adultos(robot, multas=False, sucesos=False, patrullas_calle=False) as p:
        _cerrar_hasta(robot, p)
        detener(p)
        p.tru()["velocidad"] = velocidad
        p.poner_busqueda(4)
        p.j.estrellas = 4
        uno, dos = (Persona("policia", *p.pos(), nombre=n) for n in ("Nuria", "Inés"))
        p.personas[:] = [uno, dos]
        p.vehiculos[:] = []
        for agente in (uno, dos):
            policia_personal.marcar(p, agente)
        p.actualizar_personas(.1 if velocidad else 0.)
        reloj = p.reloj
        robot.tecla(pygame.K_j)
        for i in range(10):
            _elegir(robot, "Comer con " if i % 2 else "Pasar tiempo con ")
        assert (p.reloj == reloj) == (velocidad == 0)
        assert uno.ficha["confianza"] == 100 and not nucleo_estado.miembro(p, dos)
        _elegir(robot, "Invitar al núcleo: ")
        assert nucleo_estado.miembro(p, uno)
        assert not any(t.startswith("Invitar al núcleo: ") for t in opciones(robot))
        _cerrar_hasta(robot, p)
        assert policia_personal.pendiente(p, dos)
        antes = p.j.stats["detenciones"]
        p.limpiar_busqueda(False)
        p.poner_busqueda(5)
        p.j.estrellas = 5
        # La segunda agente sigue de servicio. Solo ella pide una nueva respuesta.
        assert not policia_personal.pendiente(p, uno)
        assert p.persona_para_hablar() is dos
        robot.tecla(pygame.K_j)
        assert dos.pacifico_hablado and not nucleo_estado.miembro(p, dos)
        _cerrar_hasta(robot, p)
        for i in range(250):
            p.actualizar_personas(.1)
        assert p.j.stats["detenciones"] == antes and not p.transicion
        assert uno in p.personas and not uno.hostil and not policia_personal.pendiente(p, uno)
        assert nucleo_estado.miembro(p, uno)


def test_vehiculo_con_agentes_en_tab_q_y_b_sin_aviso_obsoleto(robot):
    from pruebas.test_182_trucos import _partida, _poner
    from juego import menus_lugares
    p = _partida(robot, radar_filtro="vehiculos")
    _poner(p, "categorias_objetivo")
    p.tru()["cat_objetivo"] = "vehiculos"
    x, y = p.pos()
    v = Vehiculo(p.modelos["patrulla"], x + 25, y, 0, "policia")
    v.ocupado = True
    policia_personal.marcar(p, v)
    p.vehiculos.append(v)
    nombre = v.nombre
    marca = "Vehículo policial con agentes pacíficos"
    for tecla in (pygame.K_TAB, pygame.K_q):
        robot.app.voz.registro.clear()
        robot.tecla(tecla)
        assert marca in robot.dicho() and nombre in robot.dicho()
    assert marca in p.fijado_txt(v)
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_b)
    assert marca in p.gps["nombre"] and marca in robot.dicho()
    v.ocupado, v.desplegado = False, True
    p._instruccion()
    assert marca not in p.gps["nombre"]
    robot.tecla(pygame.K_b)
    assert marca not in p.gps["nombre"]
    q = Persona("policia", x, y, nombre="Blanca")
    policia_personal.marcar(p, q)
    v.ia = "trafico"
    v.pasajeros = [q]
    robot.tecla(pygame.K_TAB)
    assert "Con agentes pacíficos a bordo" in robot.dicho()
    v.pasajeros = []
    v.conductor = q
    assert "Con agentes pacíficos a bordo" in policia_personal.nombre(v, nombre)
    v.conductor = None
    assert policia_personal.nombre(v, nombre) == v.nombre == nombre
    p.personas.append(q)
    assert menus_lugares._policia_cerca(p)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    assert not menus_lugares._policia_cerca(p)
