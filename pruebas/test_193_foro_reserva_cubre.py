"""Foro 1145: de agente especial de la reserva, en un encargo (una detención en coche), la comisaría te cubre: ni multas
por correr ni denuncias ni reclamaciones por los golpes de la persecución, y con la P la luz con sirena en tu coche.
Con la opción «reserva_cubre» en no, como cualquiera (reserva_policia.py, realismo.py, combate.py, caos.py)."""
import pygame

from juego import caos
from juego.entidades import Vehiculo
from juego.i18n import tr
from ayudas import partida


def _en_encargo(p):
    p.mision = {"def": {"id": "encargo_especial", "titulo": "Encargo especial", "pasos": []}, "paso": 0, "veh": None, "enemigos": [],
                "objeto": None, "limite": None}


def _al_volante(p):
    x, y = p.pos()
    v = Vehiculo(p.modelos["sedan"], x, y, 0, None)
    p.vehiculos.append(v)
    p.j.veh = v
    return v


def test_en_un_encargo_la_comisaria_te_cubre(robot):
    p = partida(robot)
    v = _al_volante(p)
    assert not p.res_cubierto() and not p._exento(v)
    _en_encargo(p)
    assert p.res_cubierto() and p._exento(v)                          # ni multas, ni semáforos, ni radares
    p.cfg["sin_policia"] = False
    antes = p.j.puntos_busqueda, dict(caos.estado(p))
    p.delito(5, tr("daños a un vehículo"), siempre=True)
    p.delito(5, tr("destrozos graves en un vehículo"), siempre=True)
    assert p.j.puntos_busqueda == antes[0]
    caos._reclamar(p, v, 900, "Alguien")
    assert caos.estado(p)["deuda"] == antes[1]["deuda"]
    n = len(caos._rt(p)["pendientes"])
    caos._denuncia_luego(p, 2, tr("daños a un vehículo"))
    assert len(caos._rt(p)["pendientes"]) == n
    p.delito(5, tr("disparos en la vía pública"), siempre=True)    # disparar sin motivo sí cuenta
    assert p.j.puntos_busqueda > antes[0]


def test_la_luz_con_sirena_y_se_quita_al_acabar(robot):
    p = partida(robot)
    _al_volante(p)
    _en_encargo(p)
    robot.tecla(pygame.K_p)
    assert p.sirena_propia is not None
    p.mision = None
    p._res_t = 0
    p.actualizar_reserva(0.1)
    assert p.sirena_propia is None


def test_con_la_opcion_en_no_vas_como_cualquiera(robot):
    p = partida(robot)
    v = _al_volante(p)
    p.cfg["reserva_cubre"] = False
    _en_encargo(p)
    assert not p.res_cubierto() and not p._exento(v)
    robot.tecla(pygame.K_p)
    assert p.sirena_propia is None
