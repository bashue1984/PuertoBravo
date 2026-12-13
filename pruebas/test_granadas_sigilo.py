"""La escucha del jugador no inventa alarmas auditivas para las nubes."""
import copy

import pygame
import pytest

from juego import equipo_especial as E
from juego.combate import ficha_arma
from juego.entidades import Persona, Vehiculo
from pruebas.test_182_trucos import _partida
from pruebas.test_171_calle import _al_descubierto

SILENCIOSAS = ("humo", "somnifero", "gas_doloroso", "gas_indoloro", "chaff")


def preparar(robot):
    p = _partida(robot, trucos=False, invulnerable=True, vida_realista=False,
                 sin_policia=False, testigos="momento")
    _al_descubierto(p)
    p.j.ciudadania = 0
    p.app.pila[:] = [p]
    return p


def persona(p, tipo, distancia):
    q = Persona(tipo, p.j.x + distancia, p.j.y, "Testigo de prueba")
    q.salud = q.salud_entera = 500.
    q.arma, q.estado = None, "quieto"
    q.hostil = q.agresor = q.activo = False
    p.personas.append(q)
    return q


def registrar_audio(p, monkeypatch):
    sonidos = []
    original = p.son
    def sonar(nombre, *args, **kw):
        sonidos.append((nombre, copy.deepcopy(kw)))
        return original(nombre, *args, **kw)
    monkeypatch.setattr(p, "son", sonar)
    return sonidos


def estallar(p, tipo, x):
    p._estallar(dict(arma="especial_" + tipo, x=x, y=p.j.y, z=0, radio=8, dano=0))


@pytest.mark.parametrize("tipo", SILENCIOSAS)
def test_ficha_no_confunde_volumen_del_jugador_con_ruido_de_alerta(robot, tipo):
    p = preparar(robot)
    a = p.armas_d["especial_" + tipo]
    assert a["ruido"] == 0 and "No hace ruido" in ficha_arma(a)
    fuerte = p.armas_d["especial_aturdidora"]
    assert fuerte["ruido"] == 3 and "Hace mucho ruido" in ficha_arma(fuerte)


@pytest.mark.parametrize("tipo", SILENCIOSAS)
@pytest.mark.parametrize("distancia", [12., 90.])
def test_lanzamiento_y_nube_no_alertan_solo_por_sonido(robot, monkeypatch, tipo, distancia):
    p = preparar(robot)
    # Todos están fuera del efecto; estar cerca del sonido no es ser víctima.
    gente = [persona(p, clase, distancia) for clase in ("civil", "enemigo", "policia")]
    p.dar_arma("especial_" + tipo, 2)
    p.j.arma, p.objetivo, p.j.rumbo = "especial_" + tipo, None, 90.
    # La dirección del lanzamiento evita a los testigos sin cambiar su vista.
    p.j.rumbo = 270.
    sonidos = registrar_audio(p, monkeypatch)
    antes = sum(p.j.armas[p.j.arma][k] for k in ("cargador", "reserva"))
    robot.tecla(pygame.K_SPACE)
    assert len(p.explosiones) == 1
    proyectil = copy.deepcopy(p.explosiones[0])
    assert sum(p.j.armas[p.j.arma][k] for k in ("cargador", "reserva")) == antes - 1
    p.actualizar_combate(2.)
    assert not p.explosiones
    assert all(q.salud == 500 and not q.activo and not q.hostil and q.estado == "quieto" for q in gente)
    assert p.j.puntos_busqueda == 0 and p.tm_testigo() is None
    assert ("lanzar", {"vol": .7}) in sonidos
    assert ("espray", {"xy": (proyectil["x"], proyectil["y"]), "ref": 8, "maxd": 80}) in sonidos
    assert not any(n == "explosion" for n, _ in sonidos)


@pytest.mark.parametrize("tipo", ["gas_doloroso", "gas_indoloro"])
@pytest.mark.parametrize("oculto", [False, True])
def test_dano_y_sospecha_permanecen_pero_denuncia_necesita_testigo(robot, tipo, oculto):
    p = preparar(robot)
    q = persona(p, "civil", 20.)
    agente = persona(p, "policia", 30.)
    if oculto:
        estallar(p, "humo", p.j.x + 10)
    assert E.observa(p, agente, p.j) is (not oculto)
    assert E.observa(p, q, p.j) is (not oculto)
    estallar(p, tipo, q.x)
    assert q.salud == pytest.approx(498.8) and q.provocado
    assert (p.j.puntos_busqueda > 0) is (not oculto)
    E.paso(p, .5)
    assert q.salud == pytest.approx(492.8)
    assert (p.j.puntos_busqueda > 0) is (not oculto)


def test_somnifero_conserva_agresion_presenciada_y_sueno(robot):
    p = preparar(robot)
    q = persona(p, "civil", 20.)
    persona(p, "policia", 1.)
    estallar(p, "somnifero", q.x)
    assert E.incapacitado(p, q) and q.provocado and q.salud == 500
    assert p.j.puntos_busqueda > 0


def test_chaff_no_alerta_por_ruido_ni_pierde_su_efecto_electronico(robot, monkeypatch):
    p = preparar(robot)
    testigo = persona(p, "policia", 2.)
    v = Vehiculo(p.modelos["sedan"], p.j.x + 20, p.j.y)
    p.vehiculos.append(v)
    antes = v.salud
    sonidos = registrar_audio(p, monkeypatch)
    estallar(p, "chaff", v.x)
    assert E.electronica(p, v) and E.estado(v)["chaff"] == 30
    assert v.salud == antes and not v.muerto and not testigo.hostil
    assert p.j.puntos_busqueda == 0
    assert ("espray", {"xy": (v.x, v.y), "ref": 8, "maxd": 80}) in sonidos


def test_aturdidora_conserva_estallido_fuerte_y_efecto(robot, monkeypatch):
    p = preparar(robot)
    q = persona(p, "civil", 20.)
    persona(p, "policia", 1.)
    sonidos = registrar_audio(p, monkeypatch)
    estallar(p, "aturdidora", q.x)
    assert E.incapacitado(p, q) and q.provocado and q.salud == 500
    assert p.j.puntos_busqueda > 0
    assert ("explosion", {"xy": (q.x, q.y), "ref": 30, "maxd": 400}) in sonidos


def test_explosivo_ordinario_sigue_asustando_cerca_no_lejos(robot, monkeypatch):
    p = preparar(robot)
    cerca = persona(p, "civil", 20.)
    lejos = persona(p, "civil", 90.)
    sonidos = registrar_audio(p, monkeypatch)
    p._estallar(dict(arma="granada", x=p.j.x, y=p.j.y, radio=8, dano=0))
    assert cerca.estado == "huye" and lejos.estado == "quieto"
    assert cerca.salud == lejos.salud == 500
    assert ("explosion", {"xy": p.pos(), "ref": 30, "maxd": 400}) in sonidos
