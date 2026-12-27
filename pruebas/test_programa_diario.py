"""Las celebraciones diarias pertenecen al lugar, al cuerpo y al día en curso."""
from types import SimpleNamespace

import numpy as np
import pygame
import soundfile as sf

from juego import audio, musica_personal, comunidades as CO, programa_diario as PD, llamadas_comunidad as LM
from juego.entidades import Persona
from pruebas.test_comunidades import entrar, elegir, fila, partida, _a_new_calder


def salir(robot):
    p = robot.p
    for _ in range(5):
        if p.app.pila[-1] is p:
            return
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_siete_programas_y_asistencia_real_en_las_dos_epocas(robot):
    p = partida(robot)
    for pasado in (False, True):
        if pasado:
            _a_new_calder(p)
        p.dia = 5
        sedes = list(CO._sedes(p))
        assert len(sedes) == 7
        for grupo, l in sedes:
            horario = list(PD.actos(p, grupo, l))
            assert len(horario) == dict(musulmana=5, humanista=2, cultural=2).get(grupo["id"], 3)
            assert len(set(h for h, _, _ in horario)) == len(horario)
            h, nombre, _ = horario[0]
            p.reloj = h * 60 + 1.
            entrar(p, l.id)
            elegir(robot, "Programa diario")
            prefijo = f"{h:02d}:00. {nombre}."
            assert "Participar" in fila(p, prefijo).texto
            p.mv()["estres"] = 90.
            repetida = fila(p, prefijo).accion
            elegir(robot, prefijo)
            assert CO._registro(p, grupo) == {"acto_" + str(h): 5}
            assert "Ya has asistido" in fila(p, prefijo).texto
            repetida()
            assert p.reloj == h * 60 + 16. and p.mv()["estres"] < 90.
            salir(robot)


def test_reloj_de_la_mezquita_espera_dia_siguiente_y_rechazo_fuera_de_sede(robot):
    p = partida(robot)
    p.dia, p.reloj = 5, 765.
    l = entrar(p, "pb_com_musulmana")
    grupo = PD.grupo_de(p, l)
    elegir(robot, "Programa diario")
    hora = "13:00. Yumu'a"
    assert "Esperar" in fila(p, hora).texto
    elegir(robot, hora)
    assert p.reloj == 780. and not CO._registro(p, grupo)
    elegir(robot, hora)
    assert p.reloj == 795. and CO._registro(p, grupo) == {"acto_13": 5}
    salir(robot)
    p.dia, p.reloj = 6, 795.
    entrar(p, l.id)
    elegir(robot, "Programa diario")
    assert "cerrada" in fila(p, "13:00. Dhuhr").texto
    salir(robot)
    p.reloj = 794.
    entrar(p, l.id)
    elegir(robot, "Programa diario")
    asistir = fila(p, "13:00. Dhuhr").accion
    p.j.x += 90
    asistir()
    assert p.reloj == 794.
    p.j.x = l.x
    asistir()
    assert p.reloj == 809. and CO._registro(p, grupo) == {"acto_13": 6}


def test_directorio_remoto_describe_sin_adelantar_y_respeta_el_sabado(robot):
    p = partida(robot)
    p.dia = 6
    l = p.lugares["pb_com_judia"]
    assert CO.menu_comunidades(p)
    elegir(robot, l.nombre)
    elegir(robot, "Programa diario")
    fila(p, "07:00. Shajarit de Shabat")
    elegir(robot, "19:00. Arvit y Havdalá")
    assert "especias" in robot.dicho() and p.reloj == 720.
    assert not CO._registro(p, PD.grupo_de(p, l))


def test_anuncio_y_vecino_local_sin_dobles(robot, monkeypatch):
    p = partida(robot)
    l = p.lugares["pb_com_hindu"]
    p.j.x, p.j.y = l.x, l.y
    avisos = []
    with monkeypatch.context() as m:
        m.setattr(p, "decir", lambda t, *a, **k: avisos.append(t))
        p.eventos.emitir("hora", hora=12)
        p.eventos.emitir("entra_lugar", lugar=l.id, tipo=l.tipo)
        assert len([t for t in avisos if "Ofrenda de mediodía" in t]) == 1
        p.reloj += 30
        p.eventos.emitir("entra_lugar", lugar=l.id, tipo=l.tipo)
        assert not PD.en_curso(p, l)
    p.reloj = 720.
    q = Persona("civil", l.x, l.y, nombre="Inés")
    p.personas.append(q)
    v = p.sis.interiores_fisicos.visitas
    v.calle(0.1, .1)
    assert v.rutas[q]["lugar"] is l and not CO._asistentes(p, l)
    v.calle(0.1, .1)
    assert CO._asistentes(p, l) == ["Inés"]
    entrar(p, l.id)
    elegir(robot, "Programa diario")
    fila(p, "Vecinos presentes. Inés")
    salir(robot)
    p.cfg["vida_comunidades"] = False
    assert not CO.menu_comunidades(p)


def test_sin_premio_si_se_interrumpe(robot, monkeypatch):
    p = partida(robot)
    l = entrar(p, "pb_com_budista")
    elegir(robot, "Programa diario")
    monkeypatch.setattr(p, "pasar_horas", lambda h: p.eventos.emitir("tiempo", minutos=5., dt=0.))
    elegir(robot, "12:00.")
    assert not CO._registro(p, PD.grupo_de(p, l))


def test_todos_los_turnos_y_restricciones_en_cada_epoca(robot):
    p = partida(robot)
    p.cfg["horarios"] = "todo"
    for pasado in (False, True):
        if pasado:
            _a_new_calder(p)
        for dia in range(1, 8):
            p.dia = dia
            total = 0
            for grupo, l in PD.sedes(p):
                p.j.x, p.j.y = l.x, l.y
                for h, nombre, escena in PD.actos(p, grupo, l):
                    p.reloj = h * 60.
                    assert CO._aqui(p, l) and PD.en_curso(p, l)
                    assert PD.en_sesion(p, grupo, l) == nombre and escena
                    p.reloj += 30
                    assert not PD.en_curso(p, l)
                    total += 1
            assert total == 21


def test_iglesias_adicionales_y_ermitas_cerradas(robot):
    p = partida(robot)
    for ident in ("ff_ermita", "vs_iglesia", "sl_catedral", "vo_ermita"):
        l = p.lugares[ident]
        p.dia, p.reloj = 7, 900.
        grupo = PD.grupo_de(p, l)
        assert grupo["id"] == "cristiana" and PD.en_curso(p, l)
        if ident.endswith("_ermita"):
            p.dia = 1
            assert not PD.en_curso(p, l)
    p.cfg["vida_iglesias"] = False
    assert PD.grupo_de(p, p.lugares["iglesia"]) is None


def test_llamada_automatica_unica_control_local_y_salida(robot, monkeypatch, tmp_path):
    monkeypatch.setattr(LM.rutas, "PACKS", str(tmp_path))
    p = partida(robot)
    llamada = p.sis.cabildos.llamada
    # El mezclador nativo recibe una muestra de prueba sin abrir la salida física.
    monkeypatch.setitem(p.mez.sonidos, "llamada_mezquita", np.ones(44100, dtype=np.float32) * .04)
    for pasado in (False, True):
        if pasado:
            _a_new_calder(p)
        l = p.lugares["nc_com_musulmana" if pasado else "pb_com_musulmana"]
        p.j.x, p.j.y = l.x, l.y
        p.reloj = 780.
        p.eventos.emitir("hora", hora=13)
        canal = llamada.canal
        assert llamada.sonando() and not canal.bucle and canal.nombre == "llamada_mezquita"
        p.eventos.emitir("entra_lugar", lugar=l.id, tipo=l.tipo)
        assert llamada.canal is canal
        p.eventos.emitir("sale_lugar", lugar=l.id, tipo=l.tipo)
        assert not canal.activo and not llamada.sonando()
        p.eventos.emitir("entra_lugar", lugar=l.id, tipo=l.tipo)
        assert not llamada.sonando()
        entrar(p, l.id)
        elegir(robot, "Programa diario")
        elegir(robot, "Escuchar la llamada")
        manual = llamada.canal
        assert llamada.sonando()
        elegir(robot, "Detener la llamada")
        assert not manual.activo and not llamada.sonando()
        elegir(robot, "Escuchar la llamada")
        assert llamada.sonando()
        robot.tecla(pygame.K_ESCAPE)
        assert not llamada.sonando()
        salir(robot)
        p.reloj = 960.
        p.eventos.emitir("hora", hora=16)
        assert llamada.sonando()
    p.eventos.emitir("antes_cambiar_mapa")
    assert not llamada.sonando()


def test_espera_en_la_mezquita_sin_audio_y_directorio_sin_reproduccion(robot, monkeypatch):
    p = partida(robot)
    monkeypatch.setattr(LM, "preparar", lambda mez, tipo: None)
    p.reloj = 770.
    l = entrar(p, "pb_com_musulmana")
    elegir(robot, "Programa diario")
    elegir(robot, "13:00.")
    assert p.reloj == 780 and not p.sis.cabildos.llamada.sonando()
    elegir(robot, "Escuchar la llamada")
    assert "almuédano" in robot.dicho()
    elegir(robot, "13:00.")
    assert p.reloj == 795.
    salir(robot)
    CO.menu_comunidades(p)
    elegir(robot, l.nombre)
    elegir(robot, "Programa diario")
    assert not any("la llamada" in o.texto for o in p.app.pila[-1].opciones)


def test_senales_locales_por_sede_y_avisos_laicos_sin_sonido(robot, monkeypatch, tmp_path):
    p = partida(robot)
    llamada = p.sis.cabildos.llamada
    monkeypatch.setattr(LM.rutas, "DATOS", str(tmp_path))
    monkeypatch.setattr(LM.rutas, "PACKS", str(tmp_path))
    for clave, reserva in LM.SENALES.values():
        monkeypatch.delitem(p.mez.sonidos, clave, raising=False)
    for grupo, l in PD.sedes(p):
        tipo = grupo["id"]
        h, nombre, _ = next(PD.actos(p, grupo, l))
        p.j.x, p.j.y, p.reloj = l.x, l.y, h * 60.
        p.eventos.emitir("hora", hora=h)
        if tipo in LM.SENALES and tipo != "musulmana":
            assert llamada.sonando() and llamada.canal.nombre == LM.SENALES[tipo][1]
        else:
            assert not llamada.sonando()
        assert nombre in robot.dicho()
        p.eventos.emitir("sale_lugar", lugar=l.id, tipo=l.tipo)
        assert not llamada.sonando()


def test_mezclador_real_en_pausa_sin_salida_fisica(app, monkeypatch, tmp_path):
    monkeypatch.setattr(LM.rutas, "PACKS", str(tmp_path))
    mezclador = audio.Mezclador(dispositivo=False)
    mezclador.mundo_pausado = True
    mezclador.tono_mundo = 0.
    llamada = LM.Llamada(SimpleNamespace(mez=mezclador, reloj=300., j=object(), dia=1))
    for tipo, (clave, reserva) in LM.SENALES.items():
        if reserva:
            mezclador.registrar(reserva, app.mez.sonidos[reserva])
        assert llamada.sonar(object(), tipo)
        c = llamada.canal
        assert c.cat == "interfaz" and c.nombre in (clave, reserva)
        if tipo == "musulmana":
            assert c.largo > 180 * 44100 and c.estereo
        assert any(mezclador.render(1024).any() for _ in range(216)), c.nombre
        assert c.pos > 0
        llamada.parar()
        mezclador.render(1024)
        assert c.fin and not mezclador.render(1024).any()


def test_sustitucion_personal_protegida_y_reserva_si_falla(monkeypatch, tmp_path):
    packs = tmp_path / "data" / "sonidos"
    datos = tmp_path / "data" / "datos"
    monkeypatch.setattr(LM.rutas, "PACKS", str(packs))
    monkeypatch.setattr(LM.rutas, "DATOS", str(datos))
    personal = packs / "comunidad" / "player"
    personal.mkdir(parents=True)
    original = datos / "sonidos_comunidad"
    original.mkdir(parents=True)
    for tipo, (clave, reserva) in LM.SENALES.items():
        f = personal / (clave + ".ogg")
        assert musica_personal.es_personal(f.relative_to(tmp_path))
        sf.write(original / f.name, np.ones(2000) * .02, 44100, format="OGG")
        f.write_bytes(b"corrupt")
        mez = audio.Mezclador(dispositivo=False)
        assert LM.preparar(mez, tipo) == clave and len(mez.sonidos[clave]) == 2000
        sf.write(f, np.ones(3000) * .03, 44100, format="OGG")
        nuevo = LM.preparar(mez, tipo)
        assert nuevo != clave and len(mez.sonidos[nuevo]) == 3000
        assert len(mez.sonidos[clave]) == 2000
