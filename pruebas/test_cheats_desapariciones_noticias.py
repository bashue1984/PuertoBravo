"""Prueba previa, noticias sin muerte inventada y grupo voluntario de actores reales."""
import copy
import uuid

import pygame
import pytest

from juego import desapariciones_noticias as D, equipo_especial as E, ciclo_vida as C
from juego import retransmisiones as R, trucos_mundo as TM, cifrado, menus_juego
from juego.entidades import Persona, Objeto
from pruebas.test_182_trucos import _partida


def inicio(robot):
    p = _partida(robot, trucos=True, vida_realista=False, invulnerable=True)
    q = Persona('civil', *p.pos(), 'Objetivo concreto')
    q.hostil, q.estado = False, 'quieto'
    p.personas.append(q)
    return p, q


def retirar(p, q):
    # Contrato del conversor: primero evidencia, después retirada real y recibo.
    e = D.capturar(p, q)
    if isinstance(q, Persona):
        p.personas.remove(q)
    else:
        p.objetos.remove(q)
    q.desaparecido = True
    recibo = str(uuid.uuid4())
    assert D.registrar(p, q, evidencia=e, recibo=recibo)
    return e, recibo


def elegir(robot, texto):
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == texto)
    robot.tecla(pygame.K_RETURN)


def tres(p):
    for i in range(3):
        q = Persona('civil', *p.pos(), 'Ausente ' + str(i))
        p.personas.append(q)
        retirar(p, q)


def test_desaparicion_sin_testigos_no_inventa_muerte_culpable_ni_premios(robot):
    p, q = inicio(robot)
    stats, salud, dinero, puntos = dict(p.j.stats), q.salud, p.j.dinero, p.j.puntos_busqueda
    e, recibo = retirar(p, q)
    fila = D.eventos(p)[-1]
    assert not e['testigos'] and fila['prueba'] is False and fila['estado'] == 'terminado'
    assert 'nadie sabe quién' in fila['texto'] and 'columna de conspiraciones' in fila['texto']
    assert not q.muerto and q.salud == salud and p.j.stats == stats and p.j.dinero == dinero
    assert p.j.puntos_busqueda == puntos and not D.registrar(p, q, evidencia=e, recibo=recibo)
    assert len(D.eventos(p)) == 1 and D._estado(p)['total'] == 1


@pytest.mark.parametrize('bloqueo', ['ninguno', 'lejos_objetivo', 'dormido', 'humo'])
def test_testigo_debe_ver_jugador_y_objetivo_antes_de_retirarlo(robot, bloqueo):
    p, q = inicio(robot)
    testigo = Persona('civil', *p.pos(), 'Testigo auténtico')
    p.personas.append(testigo)
    if bloqueo == 'lejos_objetivo':
        q.x += 500
    elif bloqueo == 'dormido':
        E.estado(testigo)['dormido'] = 10.
    elif bloqueo == 'humo':
        p._estallar(dict(arma='especial_humo', x=p.j.x, y=p.j.y, z=0, radio=8, dano=0))
    e, _ = retirar(p, q)
    assert bool(e['testigos']) is (bloqueo == 'ninguno')
    assert D.eventos(p)[-1]['prueba'] is (bloqueo == 'ninguno')
    if bloqueo == 'ninguno':
        assert e['testigos'] == [{'id': E.fuente_id(testigo), 'nombre': testigo.nombre}]
        assert p.j.nombre in D.eventos(p)[-1]['texto']
    testigo.equipo_especial = {}
    testigo.x, testigo.y = p.pos()
    assert D.eventos(p)[-1]['prueba'] is (bloqueo == 'ninguno')  # no testigos retroactivos


def test_captura_ligada_a_objetivo_y_sesion_no_acepta_prueba_editada(robot):
    p, q = inicio(robot)
    e = D.capturar(p, q)
    copia = copy.deepcopy(e)
    copia['testigos'] = [{'id': 'inventado', 'nombre': 'Inventado'}]
    q.desaparecido = True
    recibo = str(uuid.uuid4())
    assert not D.registrar(p, q, evidencia=e, recibo=recibo)  # todavía presente
    p.personas.remove(q)
    assert not D.registrar(p, q, evidencia=copia, recibo=recibo)
    otro = Persona('civil', q.x, q.y, q.nombre)
    otro.desaparecido = True
    assert not D.registrar(p, otro, evidencia=e, recibo=recibo)
    assert D.registrar(p, q, evidencia=e, recibo=recibo)
    q2 = Persona('civil', *p.pos(), 'Otra identidad')
    p.personas.append(q2)
    e2 = D.capturar(p, q2)
    p.personas.remove(q2)
    q2.desaparecido = True
    assert not D.registrar(p, q2, evidencia=e2, recibo=recibo)
    assert D._estado(p)['total'] == 1


def test_objeto_real_sin_fabricar_un_cuerpo_y_alimentacion_medios_nativos(robot, monkeypatch):
    p, q = inicio(robot)
    p.personas.remove(q)
    o = Objeto('valor', 'Paquete concreto', *p.pos())
    p.objetos.append(o)
    retirar(p, o)
    e = D.eventos(p)[-1]
    assert e['tipo'] == 'objeto' and not p.truco('noticias_mundo')
    assert e['texto'] in p.trucos_noticias() and e['texto'] in p.vp_noticias()
    assert e['texto'] in TM.periodico_de_hoy(p)
    assert any(f['id'] == e['id'] for f in R.informes(p))
    assert not any(f.get('id') == e['id'] for f in R.actuales(p))
    # La redacción nativa conserva su portada y añade el hecho registrado.
    l = next(l for l in p.lugares.values() if l.tipo == 'periodico')
    menus_juego._portada(p, l)
    assert e['texto'] in robot.dicho() and 'Hoy en El Faro' in robot.dicho()
    original = __import__('juego.extras2', fromlist=['x']).random.choice
    vistos = []
    def observar(opciones):
        vistos.extend(opciones)
        return original(opciones)
    monkeypatch.setattr('juego.extras2.random.choice', observar)
    p.noticia()
    assert e['texto'] in vistos


def test_grupo_requiere_tres_hechos_y_confirmacion_no_se_funda_al_abrir(robot):
    p, q = inicio(robot)
    p.personas.remove(q)
    assert not D.opciones_movil(p)
    tres(p)
    D.menu(p)
    m = p.app.pila[-1]
    assert D._estado(p)['grupo'] is None
    elegir(robot, 'Fundar el Círculo OVNI')
    elegir(robot, 'No')
    assert D._estado(p)['grupo'] is None and p.app.pila[-1] is m
    elegir(robot, 'Fundar el Círculo OVNI')
    confirmacion = p.app.pila[-1]
    si = confirmacion.opciones[0].accion
    elegir(robot, 'Sí')
    g = D._estado(p)['grupo']
    assert g and g['miembros'] == [] and g['fundador'] == p.j.nombre
    si()
    assert D._estado(p)['grupo'] is g


def test_invitaciones_reales_adultas_una_vez_guardadas_sin_clones(robot, tmp_path, monkeypatch):
    p, q = inicio(robot)
    p.personas.remove(q)
    tres(p)
    D.menu(p)
    elegir(robot, 'Fundar el Círculo OVNI')
    elegir(robot, 'Sí')
    adulto = Persona('civil', *p.pos(), 'Miembro real')
    menor = Persona('civil', *p.pos(), 'Menor real')
    menor.ciclo_vida = C.nuevo_cuerpo(p, 12)
    adulto.hostil = menor.hostil = False
    p.personas += [adulto, menor]
    antes = list(p.personas)
    elegir(robot, 'Invitar a personas presentes')
    m = p.app.pila[-1]
    assert any(o.texto == 'Invitar a Miembro real' for o in m.opciones)
    assert not any('Menor real' in o.texto for o in m.opciones)
    monkeypatch.setattr(D.random, 'random', lambda: 0.)
    elegir(robot, 'Invitar a Miembro real')
    assert p.personas == antes
    g = D._estado(p)['grupo']
    assert g['miembros'] == [{'id': E.fuente_id(adulto), 'nombre': adulto.nombre, 'dia': p.dia}]
    assert not any('Miembro real' in o.texto for o in m.opciones)
    guardado = copy.deepcopy(D._estado(p))
    ruta = tmp_path / 'ovnis.pbs'
    cifrado.escribir_json(str(ruta), p.a_dict(), cifrado=True)
    p.cargar_dict(cifrado.leer_json(str(ruta)))
    assert D._estado(p) == guardado
    assert all(not isinstance(x, Persona) for x in D._estado(p)['grupo']['miembros'])


def test_red_y_callback_persona_ausente_no_reclutan(robot, monkeypatch):
    p, q = inicio(robot)
    p.personas.remove(q)
    tres(p)
    D.menu(p)
    elegir(robot, 'Fundar el Círculo OVNI')
    elegir(robot, 'Sí')
    q2 = Persona('civil', *p.pos(), 'Invitado ausente')
    q2.hostil = False
    p.personas.append(q2)
    elegir(robot, 'Invitar a personas presentes')
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto == 'Invitar a Invitado ausente')
    p.personas.remove(q2)
    accion()
    assert D._estado(p)['grupo']['miembros'] == []
    p.app.enlace = object()
    assert not D.eventos(p) and not D.opciones_movil(p) and D.capturar(p, q2) is None
    p.app.enlace = None


@pytest.mark.parametrize('estado', ['inconsciente', 'gas', 'dormido', 'aturdido', 'custodia'])
def test_invitacion_capturada_rechaza_persona_que_pierde_capacidad_de_decidir(robot, monkeypatch, estado):
    from juego import justicia_npc as J
    p, q = inicio(robot)
    p.personas.remove(q)
    tres(p)
    D.menu(p)
    elegir(robot, 'Fundar el Círculo OVNI')
    elegir(robot, 'Sí')
    p.personas.append(q)
    elegir(robot, 'Invitar a personas presentes')
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto == 'Invitar a Objetivo concreto')
    if estado == 'inconsciente':
        q.inconsciente = True
    elif estado == 'gas':
        q.t_gas = 10.
    elif estado == 'custodia':
        J._estado(q, True)['custodia'] = {'fase': 'escolta'}
    else:
        E.estado(q)[estado] = 10.
    monkeypatch.setattr(D.random, 'random', lambda: 0.)
    accion()
    assert not D._estado(p)['grupo']['miembros'] and not D._estado(p)['invitaciones']
    menu.refrescar(False)
    assert not any(o.texto == 'Invitar a Objetivo concreto' for o in menu.opciones)


def test_animal_real_desaparece_con_testigo_sin_muerte_ni_humanizarlo(robot):
    p, q = inicio(robot)
    q.tipo, q.nombre = 'perro', 'Perro presente'
    testigo = Persona('civil', *p.pos(), 'Testigo del perro')
    p.personas.append(testigo)
    salud, stats = q.salud, dict(p.j.stats)
    e, _ = retirar(p, q)
    assert e['tipo'] == 'animal' and e['testigos'][0]['id'] == E.fuente_id(testigo)
    assert D.eventos(p)[-1]['prueba'] and q.salud == salud and not q.muerto and p.j.stats == stats
