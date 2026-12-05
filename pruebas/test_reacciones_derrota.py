"""Native combat ownership + actual finite mixer reactions; synthetic cache, no TTS evidence."""
import copy
import json

import pytest

from juego import causas_combate as C, equipo_especial as E, necesidades_npc as N
from juego import reacciones_derrota as RD, risa_personaje as R
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_sonidos_personaje import entorno, _lista, _renderizar


def listo(entorno):
    p = entorno[0]
    p.cfg['invulnerable'] = True
    p.cfg['vida_realista'] = False
    s = _lista(p)  # Actual cache reader/OGG/mixer, with the shared synthetic backend.
    p.app.pruebas = True
    return p, s


def rival(p, distancia=15, salud=100, tipo='enemigo'):
    return _enemigo(p, p.j.x + distancia, p.j.y, salud=salud, tipo=tipo)


def especial(p, q, tipo, **kw):
    x, y, z = E.A.posicion(p, q)
    p._estallar(dict(arma='especial_' + tipo, x=x, y=y, z=z, radio=8, dano=0, **kw))


def terminar(p, s):
    canal = s['canal']
    assert canal is not None
    _renderizar(p.app.mez, 6 * 44100)
    assert canal.fin
    return canal


def test_dano_real_grupo_una_risa_duplicados_fundido_y_nueva_baja(entorno):
    p, s = listo(entorno)
    a, b = rival(p), rival(p, 17)
    p.danar_persona(a, 1000)
    p.danar_persona(b, 1000)
    assert a.muerto and b.muerto and s['cuantos'] == 2
    C.baja(p, a, True)
    p.danar_persona(a, 1000)
    assert s['cuantos'] == 2 and s['canal'] is None
    p.app.paso(0)  # This must use the real App integration, not an explicit R.paso.
    canal = s['canal']
    assert canal is not None and not canal.fin and not canal.bucle
    assert canal.largo <= 5 * 44100 and s['cuantos'] == 0
    c = rival(p, 19)
    p.danar_persona(c, 1000)
    canal.parar()
    assert not canal.activo and not canal.fin
    d = rival(p, 21)
    p.danar_persona(d, 1000)
    assert c._risa_derrota_consumida and d._risa_derrota_consumida
    p.app.paso(0)
    assert s['canal'] is canal
    terminar(p, s)
    p.app.paso(0)
    assert s['canal'] is canal  # Neither suppressed defeat was queued for replay.
    e = rival(p, 23)
    p.danar_persona(e, 1000)
    p.app.paso(0)
    assert s['canal'] is not canal and s['canal'].largo <= 2.5 * 44100


def test_derrota_sin_audio_listo_no_se_reproduce_al_completar_cache(entorno):
    p, s = listo(entorno)
    originales = [(r, r.datos) for r in s['solicitudes'].values()]
    for req, _ in originales:
        req.datos = None  # Controlled cache readiness, leaving the actual combat path intact.
    q = rival(p)
    p.danar_persona(q, 1000)
    assert q.muerto and q._risa_derrota_consumida and s['cuantos'] == 0
    for req, datos in originales:
        req.datos = datos
    p.app.paso(0)
    assert s['canal'] is None
    p.danar_persona(rival(p, 17), 1000)
    p.app.paso(0)
    assert s['canal'] is not None


@pytest.mark.parametrize('tipo', ['aturdidora', 'somnifero', 'pimienta'])
def test_no_letal_y_muerte_son_un_solo_episodio(entorno, tipo):
    p, s = listo(entorno)
    q = rival(p)
    if tipo == 'pimienta':
        a = next(a for a in p.armas_d.values() if a.get('tipo') == 'defensa')
        p.gasear(q, a)
    else:
        especial(p, q, tipo)
    assert RD.incapacitado(q) and q.salud == 100 and not q.muerto
    assert q._risa_derrota_consumida and s['cuantos'] == 1
    p.app.paso(0)
    canal = terminar(p, s)
    p.danar_persona(q, 1000)
    p.app.paso(0)
    assert q.muerto and q._risa_derrota_consumida and s['canal'] is canal


def test_nube_refresca_antes_de_recuperar_y_todos_los_tiempos_deben_terminar(entorno):
    p, s = listo(entorno)
    q = rival(p)
    especial(p, q, 'somnifero')
    p.app.paso(0)
    canal = terminar(p, s)
    # One effect frame first reaches zero, then refreshes sleep from its cloud.
    E.paso(p, 15)
    p.app.paso(0)
    assert E.estado(q)['dormido'] == 15 and q._risa_derrota_consumida
    assert s['canal'] is canal and s['cuantos'] == 0
    a = next(a for a in p.armas_d.values() if a.get('tipo') == 'defensa')
    p.gasear(q, a)
    q.t_gas = 1
    E.paso(p, 15)
    p.app.paso(0)
    assert not E.estado(q)['dormido'] and q._risa_derrota_consumida
    p.actualizar_defensa(1)
    p.app.paso(0)
    assert not RD.incapacitado(q) and not q._risa_derrota_consumida
    especial(p, q, 'aturdidora')
    p.app.paso(0)
    assert q._risa_derrota_consumida and s['canal'] is not canal


@pytest.mark.parametrize('tipo,proteccion', [('aturdidora', 'tapones_oidos'), ('somnifero', 'mascara_gas'), ('humo', None), ('chaff', None)])
def test_proteccion_humo_y_chaff_no_inventan_derrota(entorno, tipo, proteccion):
    p, s = listo(entorno)
    q = rival(p)
    if proteccion:
        E.estado(q)[proteccion] = True
    especial(p, q, tipo)
    p.app.paso(0)
    assert not RD.incapacitado(q) and not q.muerto and q.salud == 100
    assert not getattr(q, RD.MARCA, False) and s['canal'] is None


@pytest.mark.parametrize('tipo', ['aturdidora', 'somnifero', 'gas_doloroso', 'gas_indoloro'])
def test_devolucion_especial_real_conserva_tirador_y_autoria_del_jugador(entorno, tipo):
    p, s = listo(entorno)
    _poner(p, 'devolver_disparos')
    q = rival(p, salud=1 if tipo.startswith('gas_') else 100)
    q.arma = 'especial_' + tipo
    assert E.turno_npc(p, q, .1)
    tiro = p.explosiones[-1]
    assert tiro['autor'] is q and tiro['jugador'] is True
    assert tiro['_risa_devuelto_jugador'] is True and not tiro.get('cm_autor_npc')
    p.actualizar_combate(2)
    assert q.muerto if tipo.startswith('gas_') else RD.incapacitado(q)
    assert q._risa_derrota_consumida and s['cuantos'] == 1
    if tipo == 'somnifero':
        E.cargar(p, json.loads(json.dumps(E.guardar(p))))
        nube = E._nubes(p)[-1]
        assert nube['_risa_devuelto_jugador'] and nube['jugador']
        E.paso(p, 15)
        assert nube['autor'] is q and s['cuantos'] == 1
    p.app.paso(0)
    assert s['canal'] is not None


def test_disparo_comun_devuelto_y_contacto_reciben_causa_real(entorno):
    from juego import trucos_mundo as TM
    p, s = listo(entorno)
    _poner(p, 'devolver_disparos')
    q = rival(p, 8, salud=1)
    q.t_disparo = 0
    p.actualizar_personas(.01)
    assert q.muerto and q._causa_baja_jugador is True and q._risa_derrota_consumida
    _poner(p, 'eliminar_al_contacto')
    otro = rival(p, .5, salud=900)
    TM._contacto(p)
    assert otro.muerto and otro._risa_derrota_consumida and s['cuantos'] == 2
    p.app.paso(0)
    assert s['canal'] is not None


@pytest.mark.parametrize('dueno', ['npc', 'aliado', 'anidado'])
def test_efectos_no_letales_npc_aliado_y_devolucion_anidada_excluidos(entorno, dueno):
    p, s = listo(entorno)
    q = rival(p, 20)
    lanzador = Persona('aliado' if dueno == 'aliado' else 'enemigo', p.j.x + 10, p.j.y, 'Lanzador real')
    lanzador.activo = lanzador.hostil = True
    lanzador.arma = 'especial_somnifero'
    p.personas.append(lanzador)
    if dueno == 'anidado':
        _poner(p, 'devolver_disparos')
        p._cm_autor_npc = 'autor-exterior'
        try:
            assert E.turno_npc(p, lanzador, .1)
        finally:
            p._cm_autor_npc = None
        assert p.explosiones[-1]['_risa_autor_ajeno'] is True
        assert not p.explosiones[-1].get('_risa_devuelto_jugador')
        p.actualizar_combate(2)  # The original nested callback has ended before impact.
        E.cargar(p, json.loads(json.dumps(E.guardar(p))))
        assert E._nubes(p)[-1]['_risa_autor_ajeno'] is True
        victima = lanzador
    else:
        assert E.turno_npc(p, lanzador, .1, q, jugador=dueno == 'aliado')
        p.actualizar_combate(2)
        victima = q
    assert RD.incapacitado(victima) and not getattr(victima, RD.MARCA, False)
    p.app.paso(0)
    assert s['canal'] is None


@pytest.mark.parametrize('campo', ['_cm_autor_npc', '_dano_aliado'])
def test_devolucion_letal_anidada_no_pierde_autor_al_terminar_callback(entorno, campo):
    p, s = listo(entorno)
    _poner(p, 'devolver_disparos')
    q = rival(p, salud=1)
    q.arma = 'especial_gas_indoloro'
    setattr(p, campo, .5 if campo == '_dano_aliado' else Persona('aliado', p.j.x, p.j.y, 'Autor exterior'))
    try:
        assert E.turno_npc(p, q, .1)
    finally:
        setattr(p, campo, None)
    assert p.explosiones[-1]['_risa_autor_ajeno'] is True
    p.actualizar_combate(2)
    assert q.muerto and not getattr(q, RD.MARCA, False)
    assert getattr(p, '_risa_autor_ajeno', None) is None
    p.app.paso(0)
    assert s['canal'] is None


@pytest.mark.parametrize('propiedad', ['otro_npc', 'autor_explicito', '_cm_autor_npc', '_dano_aliado', 'equipo_aliado'])
def test_muertes_ajenas_no_reciben_reaccion_por_etiquetas_antiguas(entorno, propiedad):
    p, s = listo(entorno)
    q = rival(p)
    autor = Persona('aliado', p.j.x, p.j.y + 20, 'Autor físico')
    p.personas.append(autor)
    if propiedad in ('otro_npc', 'autor_explicito'):
        if propiedad == 'autor_explicito':
            p._ciclo_causa_jugador = q  # Existing lethal reason can be True without changing the actual author.
        p.herir_por_otro(q, 1000, autor)
    elif propiedad == 'equipo_aliado':
        q.salud = 1
        autor.arma, autor.activo = 'especial_gas_indoloro', True
        assert E.turno_npc(p, autor, .1, q, jugador=True)
        p.actualizar_combate(2)
    else:
        setattr(p, propiedad, .5 if propiedad == '_dano_aliado' else autor)
        try:
            p.danar_persona(q, 1000)
        finally:
            setattr(p, propiedad, None)
    assert q.muerto and not getattr(q, RD.MARCA, False)
    p.app.paso(0)
    assert s['canal'] is None


@pytest.mark.parametrize('relacion', ['civil', 'aliado', 'de_banda', 'inofensivo', 'deportivo', 'npc_vs_npc', 'rebelde'])
def test_no_reaccion_a_amigos_practicas_deporte_o_pelea_ajena(robot, monkeypatch, relacion):
    p = _partida(robot)
    q = rival(p)
    if relacion == 'civil':
        q.tipo, q.hostil, q.agresor = 'civil', False, False
    elif relacion == 'aliado':
        q.tipo = 'aliado'
    elif relacion == 'npc_vs_npc':
        q.tipo = 'policia'
        q._tr_conflictos_objetivo = Persona('banda', q.x, q.y, 'Su enemigo NPC')
    elif relacion == 'rebelde':
        q.tipo, q.agresor, q._tr_rebelde_activo = 'policia', False, True
    else:
        setattr(q, relacion, True)
    eventos = []
    monkeypatch.setattr(R, 'enemigo_derrotado', lambda *args: eventos.append(args))
    # The central fatal notifier runs before sports/practice/death aftermath branches.
    q.muerto = True
    C.baja(p, q, True)
    assert not eventos and q._causa_baja_jugador is True


@pytest.mark.parametrize('causa', ['jugador', 'npc', 'desconocida'])
def test_explosion_nativa_pasajero_inactivo_exige_autoria_fisica(entorno, causa):
    p, s = listo(entorno)
    v = p.crear_vehiculo('sedan', p.j.x + 30, p.j.y, 0, 'enemigos')
    q = rival(p, 30)
    p.personas.remove(q)
    q.activo = False  # A real enemy still riding inside, not a fabricated active pedestrian.
    v.pasajeros = [q]
    if causa == 'jugador':
        # Actual player contact callback creates the explosion ownership context.
        from juego import trucos_contacto
        assert trucos_contacto._detonar(p, v)
    else:
        if causa == 'npc':
            v._rn_causa_jugador = False
            v._rn_autor = Persona('policia', v.x, v.y, 'Otro autor')
        p.explotar(v)
    assert q.muerto
    assert bool(getattr(q, RD.MARCA, False)) is (causa == 'jugador')
    p.app.paso(0)
    assert (s['canal'] is not None) is (causa == 'jugador')


def test_mina_sin_testigos_cuenta_al_jugador_y_no_exige_culpa_legal(entorno):
    from juego import minas_persistentes as M
    from pruebas.test_riesgos_persistentes import _mine
    p, s = listo(entorno)
    _poner(p, 'minas')
    x, y = p.pos()
    estado = _mine(p)
    assert next(iter(estado['mines'].values()))['blame'] is False
    p.j.x, p.j.y = x + 150, y + 150
    q = _enemigo(p, x, y, salud=30)
    for _ in range(20):
        M.begin(p)
        M.step(p, .1)
    assert estado['detonations'] == 1 and q.muerto and q._causa_baja_jugador is True
    assert q._risa_derrota_consumida and s['cuantos'] == 1
    assert not p.j.puntos_busqueda
    p.app.paso(0)
    assert s['canal'] is not None


@pytest.mark.parametrize('propio', [True, False])
def test_fuego_persistente_usa_dueno_real_del_dano(entorno, propio):
    from juego import incendios_persistentes as F
    p, s = listo(entorno)
    _poner(p, 'fuego_propagable')
    q = rival(p, 30, salud=1)
    autor = Persona('policia', p.j.x, p.j.y, 'Autor del incendio')
    p.personas.append(autor)
    F.ignite(p, q.x, q.y, radius=2, damage=20, owner='player' if propio else autor, culpable=False)
    F.step(p, .25)
    assert q.muerto and bool(getattr(q, RD.MARCA, False)) is propio
    p.app.paso(0)
    assert (s['canal'] is not None) is propio


@pytest.mark.parametrize('tipo', ['pimienta', 'somnifero'])
def test_partida_guardada_conserva_episodio_aun_sin_vida_realista(entorno, tipo):
    p, s = listo(entorno)
    q = rival(p, tipo='civil')
    if tipo == 'pimienta':
        a = next(a for a in p.armas_d.values() if a.get('tipo') == 'defensa')
        p.gasear(q, a)
    else:
        especial(p, q, tipo)
    assert q._risa_derrota_consumida and not p.cfg['vida_realista']
    guardado = json.loads(json.dumps(p.a_dict()))
    ident = q.necesidades_id
    gas, equipo = getattr(q, 't_gas', 0), copy.deepcopy(getattr(q, 'equipo_especial', {}))
    p.app.empezar_partida(guardado)
    nuevo = p.app.partida
    copia = next(q for q in nuevo.personas if getattr(q, 'necesidades_id', None) == ident)
    assert copia is not q and copia._risa_derrota_consumida
    assert getattr(copia, 't_gas', 0) == gas and getattr(copia, 'equipo_especial', {}) == equipo
    assert RD.incapacitado(copia)
    s = _lista(nuevo)
    nuevo.danar_persona(copia, 1000)
    nuevo.app.paso(0)
    assert copia.muerto and s['cuantos'] == 0 and s['canal'] is None


@pytest.mark.parametrize('malo', [None, [], {'_risa_derrota_consumida': 'true', 't_gas': float('nan')}, {'_risa_derrota_consumida': 1, 't_gas': float('inf')}, {'t_gas': -1}])
def test_cuerpo_reutilizado_no_hereda_marcas_o_tiempos_malformados(malo):
    q = Persona('enemigo', 1, 1, 'Reutilizado')
    q._risa_derrota_consumida, q.t_gas = True, 12
    N.cargar_persona(q, malo)
    assert not getattr(q, RD.MARCA, False) and not getattr(q, 't_gas', 0)


def test_combate_interior_real_y_reloj_cero_conservan_reaccion(entorno):
    from juego import combate_interiores as CI
    p, s = listo(entorno)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ('bar', 'comida', 'tienda'))
    p.j.x, p.j.y = l.x, l.y
    q = rival(p, 0)
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    assert isinstance(escena, CI.Escena)
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    reloj = p.reloj
    with escena.contexto():
        p.danar_persona(q, 1000)
    p.app.paso(.05)
    assert q.muerto and q._risa_derrota_consumida and p.reloj == reloj
    canal = terminar(p, s)
    p.app.paso(.05)
    assert p.reloj == reloj and s['canal'] is canal


def test_menu_actor_nuevo_y_cierre_descartan_eventos_pendientes(entorno):
    from juego.menus import Menu, Opcion
    p, s = listo(entorno)
    q = rival(p)
    p.danar_persona(q, 1000)
    menu = Menu(p.app, 'Pausa de prueba', [Opcion('Volver')])
    p.app.abrir(menu)
    p.app.paso(0)
    assert s['canal'] is None and s['cuantos'] == 0
    p.app.cerrar(menu)
    p.app.paso(0)
    assert s['canal'] is None and q._risa_derrota_consumida
    otro = rival(p, 17)
    p.danar_persona(otro, 1000)
    nombre = p.j.nombre
    p.j.nombre = 'Nueva identidad'
    p.app.paso(0)
    assert s['canal'] is None and s['cuantos'] == 0
    # Restoring the exact cached identity cannot revive either old event.
    p.j.nombre = nombre
    p.app.paso(0)
    assert s['canal'] is None and s['cuantos'] == 0
    p.silenciar()
    assert s['contexto'] is None and s['cuantos'] == 0


def test_silenciar_conserva_fundido_hasta_fin_y_no_reutiliza_canal(entorno):
    p, s = listo(entorno)
    p.danar_persona(rival(p), 1000)
    p.app.paso(0)
    canal = s['canal']
    p.silenciar()
    assert not canal.activo and not canal.fin and s['canal'] is canal
    p.app.paso(0)
    p.danar_persona(rival(p, 17), 1000)
    p.app.paso(0)
    assert s['canal'] is canal
    terminar(p, s)
    p.app.paso(0)
    assert s['canal'] is canal and s['cuantos'] == 0
