"""Méritos por comprobaciones físicas: ninguna recompensa por negar a ciegas."""
import copy

import pytest

from juego import vigilancia_bugs as V, equipo_especial as E, trucos_robo as T
from juego import necesidades_npc as N
from pruebas.test_cheats_vigilancia_servicios import _mundo, _npc
from pruebas.test_cheats_vigilancia_persistencia import _cargar


def test_inspeccionar_un_fuego_real_no_cuenta_como_rechazar_un_aviso_falso(robot):
    p = _mundo(robot)
    q = _npc(p, 'bombero')
    q.dinero, q.salud = 17, 100.
    bolsillo = T._bolsillo(p, q)
    saldo = q.dinero
    r = V.plantar_npc(p, q, p.j)
    assert V.descubrir(p) == 1
    assert V.contramedida(p, r['id'], 'falso')
    # El aviso apunta a esta calle real y el portador queda lejos del inspector.
    # Se controla el lugar del aviso, no el resultado de la inspección.
    r['falso_xy'] = [q.x, q.y]
    p.j.x += 200.
    p.cfg['bomberos_acuden'] = True
    f = p.vc_incendio(q.x, q.y, 'Incendio comprobable', 60.)
    assert f is not None and f in p.vc_fuegos
    V.paso(p, 1.)
    assert not V.seguir_pista(p, q, .1)
    assert not V.carrera(p, q) and q.dinero == saldo
    assert E.fuente_id(q) not in r.get('rechazado_por', [])
    # Solo después de comprobar el lugar sin fuego se puede refutar el aviso.
    p.vc_apagar(f)
    V.paso(p, 1.)
    assert not V.seguir_pista(p, q, .1)
    assert V.carrera(p, q)['falsos'] == 1 and q.dinero == saldo + 200
    assert T._bolsillo(p, q) is bolsillo and bolsillo['dinero'] == q.dinero


def test_ver_el_portador_no_refuta_un_aviso_sobre_otra_persona_real(robot):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    q = _npc(p, 'medico')
    q.dinero, q.salud = 17, 100.
    herido = _npc(p, dx=5.)
    herido.salud = 40.
    saldo = q.dinero
    r = V.plantar_npc(p, q, p.j)
    V.descubrir(p)
    V.paso(p, 1.)
    sujeto = ('persona', E.fuente_id(herido))
    assert r['informe']['objetivo'] == sujeto
    assert V.contramedida(p, r['id'], 'falso')
    assert tuple(r['falso_sujeto']) == sujeto
    herido.x += 200.
    V.paso(p, 1.)
    V.seguir_pista(p, q, .1)
    assert not V.carrera(p, q) and q.dinero == saldo
    assert E.fuente_id(q) not in r.get('rechazado_por', [])
    # La misma persona denunciada, vista realmente en otro punto, sí contradice
    # su ubicación falsa. No basta con ver al jugador que porta el aparato.
    herido.x, herido.y = q.x + 3., q.y
    V.paso(p, 1.)
    assert not V.seguir_pista(p, q, .1)
    assert V.carrera(p, q)['progreso'] == 2 and q.dinero == saldo + 200
    assert T._bolsillo(p, q)['dinero'] == q.dinero
    assert herido.salud == 40. and p.j.salud == 100.


def test_cambiar_aviso_real_a_falso_o_musica_no_paga_dos_veces_el_dispositivo(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    q.dinero, q.salud = 17, 100.
    saldo = q.dinero
    r = V.plantar_npc(p, q, p.j)
    V.descubrir(p)
    p.j.estrellas, p.j.puntos_busqueda = 1, 2
    V.paso(p, 1.)
    assert not V.seguir_pista(p, q, .1)
    carrera = copy.deepcopy(V.carrera(p, q))
    assert carrera['progreso'] == 1 and q.dinero == saldo + 100
    for modo in ('falso', 'musica', 'falso', 'normal', 'falso'):
        assert V.contramedida(p, r['id'], modo)
        V.paso(p, 1.)
        assert not V.seguir_pista(p, q, .1)
        assert V.carrera(p, q) == carrera and q.dinero == saldo + 100
        assert T._bolsillo(p, q)['dinero'] == q.dinero
    assert E.fuente_id(q) in r['rechazado_por']
    assert p.j.puntos_busqueda == 2


def test_unidad_real_rechaza_cobra_en_su_fondo_y_guarda_sin_repetir_premio(robot, tmp_path):
    p = _mundo(robot)
    v = p.crear_vehiculo('ambulancia', p.j.x + 3., p.j.y, 0, 'trafico')
    v.ocupado = True
    r = V.plantar_npc(p, v, p.j)
    assert r is not None and not getattr(v, 'pasajeros', [])
    token = E.estado(v)['bug_portador']
    dinero_jugador = p.j.dinero
    V.descubrir(p)
    V.contramedida(p, r['id'], 'falso')
    V.paso(p, 1.)
    assert V.mando_vehiculo(p, v, .1) is None
    carrera = copy.deepcopy(V.carrera(p, v))
    assert carrera['fondos'] == 200 and carrera['progreso'] == 2
    assert p.j.dinero == dinero_jugador and not getattr(v, 'pasajeros', [])
    assert V._estado(p)['carreras'][token]['fondos'] == 200
    p = _cargar(robot, p, tmp_path)
    nuevo = next(v for v in p.vehiculos if E.estado(v).get('bug_portador') == token)
    assert nuevo is not v and nuevo.ocupado and V.carrera(p, nuevo) == carrera
    assert V.mando_vehiculo(p, nuevo, .1) is None
    assert V.carrera(p, nuevo) == carrera and p.j.dinero == dinero_jugador
    assert V._estado(p)['carreras'][token]['fondos'] == 200


@pytest.mark.parametrize('salud', [50., 65., 80.])
def test_medico_no_confunde_salud_nativa_o_personalizada_con_lesion(robot, salud):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    medico = _npc(p, 'medico')
    sano = _npc(p, dx=4.)
    assert sano.salud == medico.salud == 50. and not hasattr(sano, 'salud_max')
    if salud != 50.:
        sano.salud = salud  # resistencia propia, como las fichas nativas de misión
    V.paso(p, 30.)  # oportunidad física real del plantado automático
    assert not any(r['servicio'] == 'medico' and r['tipo'] in ('persona', 'jugador')
                   for r in V._filas(p))
    r = V.plantar_npc(p, medico, p.j)
    assert r is not None
    V.paso(p, 1.)
    assert r['informe'] is None and not p.ambulancia
    assert sano.salud == salud and medico.salud == 50. and p.j.salud == 100.
    assert not V._herido(p, sano) and E.estado(sano)['salud_sin_lesion'] == salud


@pytest.mark.parametrize('autor', ['jugador', 'entorno'])
def test_dano_real_guarda_resistencia_antes_del_primer_informe_medico(robot, autor):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    medico, herido = _npc(p, 'medico'), _npc(p, dx=4.)
    herido.salud = 80.
    assert not hasattr(herido, 'salud_max')
    assert 'salud_sin_lesion' not in E.estado(herido)
    if autor == 'jugador':
        p.danar_persona(herido, 5.)
    else:
        p.herir_por_otro(herido, 5., None)
    assert herido.salud == 75. and not herido.muerto
    assert E.estado(herido)['salud_sin_lesion'] == 80.
    V.paso(p, 30.)
    r = next(r for r in V._filas(p) if r['propietario'] == E.fuente_id(medico)
             and V.resolver(p, r['id']) is herido)
    assert r['informe']['objetivo'] == ('persona', E.fuente_id(herido))
    assert herido.salud == 75. and not p.ambulancia  # el informe no cura a distancia


def test_perdida_fisiologica_conserva_salud_propia_antes_de_observarla(robot):
    p = _mundo(robot)
    p.cfg['vida_realista'], p.cfg['ambulancias'] = True, False
    medico, herido = _npc(p, 'medico'), _npc(p, dx=4.)
    herido.salud, herido.hambre = 80., 100.
    assert 'salud_sin_lesion' not in E.estado(herido)
    N.avanzar(p, 10.)
    assert herido.salud == pytest.approx(79.5)
    assert E.estado(herido)['salud_sin_lesion'] == 80.
    r = V.plantar_npc(p, medico, p.j)
    V.paso(p, 1.)
    assert r['informe']['objetivo'] == ('persona', E.fuente_id(herido))
    assert herido.salud == pytest.approx(79.5)


def test_medico_respeta_maximo_real_del_jugador_y_deja_de_avisar_al_recuperarse(robot):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    medico = _npc(p, 'medico')
    p.j.salud_max, p.j.salud = 150., 149.
    r = V.plantar_npc(p, medico, p.j)
    V.paso(p, 1.)
    assert r['informe']['objetivo'] == ('jugador', 'jugador')
    assert p.j.salud == 149.
    p.j.salud = p.j.salud_max
    V.paso(p, 1.)
    assert r['informe'] is None and not V._herido(p, p.j)


@pytest.mark.parametrize('entera', [80., 40.])
def test_referencia_medica_viaja_con_cuerpo_cifrado_y_no_impide_recuperacion(robot, tmp_path, entera):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    herido = _npc(p)
    herido.salud = entera
    if entera == 40.:
        herido.salud_entera = entera  # referencia nativa de un sospechoso de misión
    p.herir_por_otro(herido, 5., None)
    assert E.estado(herido)['salud_sin_lesion'] == entera
    r = V.plantar_objetivo(p, herido)
    token = E.fuente_id(herido)
    p = _cargar(robot, p, tmp_path)
    nuevo = V.resolver(p, r['id'])
    assert nuevo is not None and nuevo is not herido and E.fuente_id(nuevo) == token
    assert nuevo.salud == entera - 5. and V._herido(p, nuevo)
    assert E.estado(nuevo)['salud_sin_lesion'] == entera
    assert not hasattr(nuevo, 'salud_max') and not hasattr(nuevo, 'salud_entera')
    nuevo.salud = entera
    assert not V._herido(p, nuevo) and E.estado(nuevo)['salud_sin_lesion'] == entera
    p = _cargar(robot, p, tmp_path)
    recuperado = V.resolver(p, r['id'])
    assert recuperado.salud == entera and not V._herido(p, recuperado)


@pytest.mark.parametrize('lesionado', [False, True])
def test_inspeccion_medica_distingue_peaton_sano_de_herida_real_sin_premio_falso(robot, lesionado):
    p = _mundo(robot)
    p.cfg['ambulancias'] = False
    medico, vecino = _npc(p, 'medico'), _npc(p, dx=3.)
    assert medico.salud == vecino.salud == 50.
    bolsillo = T._bolsillo(p, medico)
    if lesionado:
        p.herir_por_otro(vecino, 5., None)
    r = V.plantar_npc(p, medico, p.j)
    assert V.descubrir(p) == 1 and V.contramedida(p, r['id'], 'falso')
    r['falso_xy'] = [medico.x, medico.y]
    p.j.x += 200.  # solo inspecciona el lugar; no ve al portador en otro punto
    V.paso(p, 1.)
    V.seguir_pista(p, medico, .1)
    if lesionado:
        assert not V.carrera(p, medico) and medico.dinero == bolsillo['dinero'] == 17
        assert E.fuente_id(medico) not in r.get('rechazado_por', [])
        assert vecino.salud == 45.
    else:
        assert V.carrera(p, medico)['falsos'] == 1
        assert V.carrera(p, medico)['progreso'] == 2
        assert medico.dinero == bolsillo['dinero'] == 217
        assert E.fuente_id(medico) in r['rechazado_por'] and vecino.salud == 50.
