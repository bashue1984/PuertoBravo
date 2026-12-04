"""Fecha repetida y preferencias de negocios: efectos reales y persistencia."""
import copy
import pytest
from juego import loteria
from pruebas.test_182_trucos import _partida, _poner


def test_marmota_repite_medianoche_sin_nuevos_sucesos_ni_cobros(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, 'dia_marmota')
    p.reloj = 1439.95
    fecha, tipo = p.dia, copy.deepcopy(p.dia_azar)
    p.plazas_usadas.add('ocupada')
    calls = []
    monkeypatch.setattr(p, '_cobrar_negocios', lambda: calls.append('cobros'))
    monkeypatch.setattr(p, 'sortear_dia', lambda: calls.append('sucesos'))
    p._tiempo(.2)
    assert p.dia == fecha and p.reloj == pytest.approx(.05)
    p.pasar_horas(73)
    assert p.dia == fecha and p.reloj == pytest.approx(60.05)
    assert p.dia_azar == tipo and p.plazas_usadas == {'ocupada'} and not calls
    p.truco_alternar('dia_marmota')
    p.pasar_horas(24)
    assert p.dia == fecha + 1 and calls == ['cobros', 'sucesos']


def test_marmota_clases_reales_y_dormir_mantienen_fecha(robot, monkeypatch):
    from juego import cifrado, menus_juego, universidad
    p = _partida(robot)
    _poner(p, 'dia_marmota', 'estudiar_sin_espera')
    p.j.dinero = 100000
    p.j.ciudadania = 100
    titulo = next(t for t in p.datos['titulos'] if not t.get('requiere'))
    p.reloj = 23 * 60
    fecha = p.dia
    p.hon_estudiar(titulo)
    assert p.j.titulos[titulo['id']]['s'] == 1 and p.dia == fecha
    assert p.reloj == (23 * 60 + int(titulo.get('horas', 3)) * 60) % 1440
    p.pasar_horas(48, dormir=True)
    assert p.dia == fecha and p.truco('dia_marmota')
    # También la clase universitaria real conserva fecha y progreso al cruzar
    # medianoche. No se simula pasar_horas ni la liquidación de la clase.
    carrera = next(iter(universidad.CARRERAS))
    if isinstance(carrera, str):
        carrera = universidad.CARRERAS[carrera]
    p.reloj = 23 * 60
    pr = p.uni_prog(carrera['id'])
    clases = pr['clases']
    p.uni_fin_clase(carrera)
    assert p.dia == fecha and pr['clases'] == clases + 1
    # Escritura protegida y carga por las mismas rutas del juego compilado,
    # siempre en la carpeta desechable de la fixture.
    monkeypatch.setattr(cifrado, 'COMPILADO', True)
    assert menus_juego.escribir_ranura(p, '1')
    assert cifrado.esta_cifrado(menus_juego._archivo('1'))
    robot.app.empezar_partida(menus_juego.leer_ranura('1'))
    q = robot.p
    assert q.truco('dia_marmota') and q.dia == fecha
    assert q.uni_prog(carrera['id'])['clases'] == clases + 1
    q.pasar_horas(24)
    assert q.dia == fecha


def test_marmota_loteria_conserva_numero_bote_y_cobro_unico(robot):
    p = _partida(robot)
    _poner(p, 'dia_marmota')
    p.reloj = 20 * 60
    loteria.al_dia(p)
    fecha, numero = p.dia, loteria.premiado(p, p.dia)
    p.j.dinero = 100000
    lugar = next(l for l in p.lugares.values() if l.tipo == 'loteria')
    assert loteria.comprar(p, numero, lugar)
    p.pasar_horas(8)  # cruza el sorteo y medianoche, como una clase larga
    bote = p.j.lot_botes[str(fecha)]
    assert p.dia == fecha and loteria.ultimo_celebrado(p) == fecha
    cobrado, pendiente = loteria.comprobar(p, lugar, hablar=False)
    assert cobrado == bote and pendiente == 0
    assert loteria.comprobar(p, lugar, hablar=False) == (0, 0)
    for _ in range(3):
        p.pasar_horas(24)
        loteria.al_dia(p)
        assert loteria.premiado(p, p.dia) == numero
        assert p.j.lot_botes[str(fecha)] == bote and p.j.lot_ultimo == fecha
    p.truco_alternar('dia_marmota')
    loteria.al_dia(p)
    assert p.j.lot_ultimo == fecha  # no deshace el sorteo al apagarlo por la mañana


def test_negocios_bajos_ampliados_existentes_nuevos_y_sin_empleados(robot):
    p = _partida(robot)
    sitios = [l for l in p.lugares.values() if l.tipo == 'negocio']
    l, nuevo = sitios[:2]
    p.j.propiedades.append(l.id)
    e = p.hon_emp(l)
    assert (e['precios'], e['horario'], e['emp']) == ('normales','normal',0)
    e['precios'] = 'altos'
    _poner(p, 'negocios_preferidos')
    assert p.hon_emp(l)['precios'] == 'bajos' and e['horario'] == 'ampliado'
    assert e['emp'] == 0
    p.j.propiedades.append(nuevo.id)
    assert p.hon_emp(nuevo)['horario'] == 'ampliado'
    p.truco_alternar('negocios_preferidos')
    e.update(precios='altos',horario='normal')
    assert p.hon_emp(l)['precios'] == 'altos'  # se vuelve a poder elegir sin imposición


def test_marmota_y_negocios_son_opciones_locales_apagadas(robot):
    p = _partida(robot)
    assert not p.truco('dia_marmota') and not p.truco('negocios_preferidos')
    _poner(p, 'dia_marmota','negocios_preferidos')
    p.cfg['permitir_trucos'] = False
    assert not p.truco('dia_marmota') and not p.truco('negocios_preferidos')
