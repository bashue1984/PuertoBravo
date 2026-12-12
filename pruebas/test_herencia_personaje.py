"""Una vida nueva usa personas reales, preferencias nativas y un archivo previo."""
import copy
from pathlib import Path

import pygame
import pytest

from juego import cifrado, menus_juego as MJ, rutas, vida
from juego import ciclo_vida as C, continuacion_vida as V
from juego import herencia_personaje as H
from juego.config import Config
from juego.menus import Dialogo, Menu
from pruebas.test_182_trucos import _partida


def perfil():
    q = vida.personaje_propio("Lucía", "Nueva", "m", {"conduccion": 2, "punteria": 3, "resistencia": 2, "pesca": 1}, "fortaleza", "sam")
    for h in vida.HAB_NOMBRE:
        q.setdefault(h, 0)
    return {"version": 1, "personaje": q}


def preparar(robot):
    p = _partida(robot, invulnerable=False, muerte_permanente=False, vida_realista=False,
                 impuestos_facturas=False)
    p.app.pila[:] = [p]
    p.mision = p.trabajo = None
    p.j.herencia_personaje = {}
    p.cfg[H.PREFERENCIAS] = perfil()
    return p


def archivos():
    return set(Path(rutas.data("partidas", "vidas_anteriores")).glob("vida_*.pbs"))


def elegir(robot, texto):
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu)
    menu.i = next(i for i, op in enumerate(menu.opciones) if op.texto.startswith(texto))
    robot.tecla(pygame.K_RETURN)


def test_preferencias_validan_perfil_nativo_completo_y_no_capturan_estadisticas():
    assert H.perfil(perfil())["nombre"] == "Lucía"
    for campo, valor in (("nombre", ""), ("genero", "x"), ("voz", "desconocida"), ("punteria", 10), ("pesca", float("nan"))):
        d = perfil()
        d["personaje"][campo] = valor
        assert H.perfil(d) is None
    d = perfil()
    d["personaje"]["conduccion"] = 5  # más de ocho niveles totales
    assert H.perfil(d) is None
    assert H.perfil({}) is None


def test_menu_guarda_perfil_sin_cambiar_personaje_y_config_lo_recarga(robot, monkeypatch, tmp_path):
    p = preparar(robot)
    # App(pruebas=True) anula guardar; esta prueba usa la escritura nativa
    # únicamente sobre su archivo privado, nunca las opciones del jugador.
    monkeypatch.setattr(p.cfg, "archivo", str(tmp_path / "preferencias.json"))
    monkeypatch.setattr(p.cfg, "guardar", Config.guardar.__get__(p.cfg, Config))
    antes = copy.deepcopy(p.j.a_dict())
    H.preferencias(p.app)
    elegir(robot, "Guardar estas preferencias")
    assert p.app.partida is p and p.j.a_dict() == antes
    assert cifrado.leer_json(p.cfg.archivo)[H.PREFERENCIAS] == perfil()
    nueva = Config(p.cfg.archivo)
    assert H.perfil(nueva[H.PREFERENCIAS]) == H.perfil(perfil())
    MJ.partida_mas(p.app)
    assert any("Preferencias de Nueva partida" in op.texto for op in p.app.pila[-1].opciones)


def hijo(p, nombre="Elena", edad=25):
    from juego import ciclo_vida as C, familia_cuidados as F
    estado = C.estado(p)
    casa = p.lugares["casa_abuela"]
    return F._crear(p, nombre, edad, casa, [estado["jugador"]["id"]], "nacimiento")



@pytest.mark.parametrize("preferencias", [True, False])
def test_sin_hijos_renace_en_hospital_sin_nueva_partida_ni_tocar_ranura(robot, preferencias):
    p = preparar(robot)
    p.cfg[H.PREFERENCIAS] = perfil() if preferencias else {}
    nombre = p.j.nombre, p.j.apellido, p.j.genero, p.j.voz
    p.j.dinero, p.j.banco = 12345, 67890
    p.j.salud_max, p.j.hab["punteria"] = 900, 6000
    p.j.objetos["botiquin"] = 19
    p.j.recordado.append("progreso-conservado")
    p.completadas.append("historia_ya_completada")
    C.cuerpo(p)["edad_dias"] = 90 * C.ANIO
    ident = C.cuerpo(p)["id"]
    assert MJ.escribir_ranura(p, "8")
    ranura = Path(MJ._archivo("8"))
    anterior = ranura.read_bytes()
    antes = archivos()
    minutos = p.dia * 1440 + p.reloj
    coste = min(p.j.dinero, p.precio("hospital_urgencias", 150))
    p.j.salud = 0
    assert H.muerte_natural(p)
    assert robot.p is p and isinstance(p.app.pila[-1], Dialogo)
    robot.saltar_dialogos()
    assert p.app.pila[-1] is p and not p.transicion
    assert (p.j.nombre, p.j.apellido, p.j.genero, p.j.voz) == nombre
    assert C.cuerpo(p)["id"] != ident and C.edad(p) == 18 and p.vs_edad() == 18
    assert p.j.dinero == 12345 - coste and p.j.banco == 67890
    assert p.j.salud == p.j.salud_max == 900 and p.j.hab["punteria"] == 6000
    assert p.j.objetos["botiquin"] == 19 and "progreso-conservado" in p.j.recordado
    assert "historia_ya_completada" in p.completadas
    assert p.dia * 1440 + p.reloj == pytest.approx(minutos + 360)
    assert ranura.read_bytes() == anterior and archivos() == antes
    ident = C.cuerpo(p)["id"]
    assert not H.muerte_natural(p)
    assert C.cuerpo(p)["id"] == ident and p.j.stats["muertes"] == 1


def test_continuacion_no_exige_archivo_ni_perfil_y_nunca_reinicia_app(robot, monkeypatch):
    p = preparar(robot)
    p.cfg[H.PREFERENCIAS] = {}
    monkeypatch.setattr(p.app, "empezar_partida", lambda *a, **k: pytest.fail("No se crea otra partida"))
    monkeypatch.setattr(H, "_archivar", lambda *a, **k: pytest.fail("No se exige archivo para continuar"))
    p.j.salud = 0
    assert H.muerte_natural(p)
    robot.saltar_dialogos()
    assert robot.p is p and C.edad(p) == 18 and not p.transicion


def test_continuacion_no_modifica_personaje_remoto_ni_instancia_antigua(robot, monkeypatch):
    p = preparar(robot)
    p.j.salud = 0
    antes = copy.deepcopy(p.j.a_dict()), archivos()
    monkeypatch.setattr(p.app, "enlace", object())
    assert not H.muerte_natural(p)
    assert (p.j.a_dict(), archivos()) == antes
    monkeypatch.setattr(p.app, "enlace", None)
    monkeypatch.setattr(p.app, "partida", object())
    assert not H.muerte_natural(p)
    assert (p.j.a_dict(), archivos()) == antes


def test_hijo_real_adulto_hereda_en_mismo_mundo_sin_identidad_pareja_o_pension(robot):
    from juego import sucesion_laboral as S
    p = preparar(robot)
    assert p.hon_firmar(p.hon_empleo("hosteleria"))
    centro = p.lugares["bar_puerto"]
    assert S.asignar(p, centro, p.j.contrato)
    jefe = p.j.contrato["sucesion_jefe"]
    f = hijo(p)
    viejo = C.cuerpo(p)["id"]
    p.j.dinero, p.j.banco = 3200, 7600
    p.j.locales = {"local_test": {"modo": "cobrar", "sucesion": "empresa-real", "sucesion_clase": {"ingresos": 80, "precio": 9000}}}
    p.j.creditos = [{"tipo": "hipoteca", "lugar": "casa_abuela", "cuota": 250, "quedan": 4, "prox": p.dia + 3, "impagos": 1, "atraso": 25}]
    p.j.garajes = {"casa_abuela": [{"modelo": "utilitario", "salud": 65, "nombre": "Coche heredado"}]}
    p.j.honra["pensiones"] = {"anterior": {"importe": 900}}
    p.j.pareja, p.j.convive = "pareja_anterior", "pareja_anterior"
    p.j.relaciones["pareja_anterior"] = {"estado": "pareja", "compromiso": True}
    p.j.antecedentes = [{"d": p.dia, "g": 3, "t": "Persona anterior", "c": p.dia + 50}]
    p.j.recordado.append("historia-completada")
    bienes = {k: copy.deepcopy(getattr(p.j, k)) for k in H.PATRIMONIO}
    tiempo, mundo = (p.dia, p.reloj), p.mundo
    p.j.salud = 0
    assert H.muerte_natural(p)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and not menu.escapable
    assert H.muerte_natural(p) and p.app.pila[-1] is menu
    elegir(robot, "Continuar como Elena")
    assert robot.p is p and p.j.nombre == f["nombre"]
    assert C.cuerpo(p)["id"] == f["id"] and C.edad(p) == 25
    assert C.estado(p)["familia"][f["id"]]["jugador"]
    assert C.estado(p)["familia"][viejo]["cuerpo"]["muerto"]
    assert p.mv()["antepasados"][-1]["vida_anterior"]["cuerpo"]["id"] == viejo
    assert p.mundo is mundo and (p.dia, p.reloj) == tiempo
    for k, valor in bienes.items():
        assert getattr(p.j, k) == valor, k
    assert not p.j.pareja and not p.j.convive and not p.j.contrato
    assert p.j.relaciones["pareja_anterior"] == {"estado": "conocida", "parentesco": "progenitor"}
    assert not p.j.antecedentes and not p.j.honra.get("pensiones")
    assert S.estados(p)[centro.id]["id"] == jefe
    assert "historia-completada" in p.j.recordado and p.j.stats["muertes"] == 1
    assert all(getattr(q, "_familia_id", None) != f["id"] for q in p.personas)
    robot.saltar_dialogos()
    assert not H.muerte_natural(p)
    assert MJ.escribir_ranura(p, "8")
    MJ.cargar(p.app, "8")
    assert C.cuerpo(robot.p)["id"] == f["id"] and robot.p.j.creditos[0]["atraso"] == 25
    assert C.estado(robot.p)["familia"][f["id"]]["jugador"]
    assert all(getattr(q, "_familia_id", None) != f["id"] for q in robot.p.personas)


@pytest.mark.parametrize("caso", ["menor", "muerto", "pendiente"])
def test_hijos_no_elegibles_no_se_adelantan_ni_se_resucitan(robot, caso):
    p = preparar(robot)
    f = hijo(p, edad=16 if caso == "menor" else 25)
    if caso == "muerto":
        f["muerto"] = f["cuerpo"]["muerto"] = True
    elif caso == "pendiente":
        f["pendiente"] = True
    viejo = C.cuerpo(p)["id"]
    edad_hijo = C.edad(p, f)
    minutos = p.dia * 1440 + p.reloj
    p.j.salud = 0
    assert H.muerte_natural(p)
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] not in (viejo, f["id"])
    assert C.edad(p) == 18 and C.edad(p, f) == edad_hijo
    assert p.dia * 1440 + p.reloj == pytest.approx(minutos + 360)


def test_hospital_se_puede_elegir_con_heredero_y_callback_caduco_no_duplica(robot):
    p = preparar(robot)
    f = hijo(p)
    viejo = C.cuerpo(p)["id"]
    p.j.salud = 0
    p.morir()
    menu = p.app.pila[-1]
    vieja_accion = menu.opciones[0].accion
    elegir(robot, "Despertar en el hospital")
    robot.saltar_dialogos()
    ident, dinero = C.cuerpo(p)["id"], p.j.dinero
    assert ident not in (viejo, f["id"]) and C.edad(p) == 18
    vieja_accion()
    assert C.cuerpo(p)["id"] == ident and p.j.dinero == dinero and p.j.stats["muertes"] == 1


def test_callback_de_hijo_fallecido_revalida_y_pasa_al_hospital_una_vez(robot):
    p = preparar(robot)
    f = hijo(p)
    p.j.salud = 0
    assert H.muerte_natural(p)
    menu = p.app.pila[-1]
    vieja_accion = menu.opciones[0].accion
    f["muerto"] = f["cuerpo"]["muerto"] = True
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    ident, dinero = C.cuerpo(p)["id"], p.j.dinero
    assert C.edad(p) == 18 and ident != f["id"] and f["cuerpo"]["muerto"]
    vieja_accion()
    assert C.cuerpo(p)["id"] == ident and p.j.dinero == dinero and p.j.stats["muertes"] == 1


@pytest.mark.parametrize("barco", [False, True])
def test_herencia_no_duplica_vehiculo_propio_y_conserva_mejoras(robot, barco):
    from juego.entidades import Vehiculo
    p = preparar(robot)
    hijo(p)
    modelo = next(m for m in p.modelos.values() if bool(m.get("barco")) == barco and not m.get("vuela") and (barco or m["id"] == "utilitario"))
    v = Vehiculo(modelo, p.j.x, p.j.y)
    v.nombre, v.salud, v.mejoras = "Patrimonio", 73, {"motor": 2}
    p.vehiculos.append(v)
    if barco:
        v.propio = True
        p.j.barco_actual = {"modelo": modelo["id"], "nombre": v.nombre}
    else:
        assert p.hacer_mio(v, callar=True)
    p._subir(v, False)
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert robot.p is p and p.j.veh is None
    propios = [o for o in p.vehiculos if o.nombre == "Patrimonio"]
    assert propios == [v] and v.salud == 73 and v.mejoras["motor"] == 2
    assert not H.muerte_natural(p)


def test_error_real_de_config_no_afirma_guardado_ni_inicia_continuacion(robot, monkeypatch):
    p = preparar(robot)
    p.cfg[H.PREFERENCIAS] = {}
    p.cfg.guardar()
    original = cifrado.escribir_json
    def bloquear(destino, *args, **kw):
        if str(destino) == str(p.cfg.archivo):
            raise PermissionError("preferencias bloqueadas")
        return original(destino, *args, **kw)
    monkeypatch.setattr(cifrado, "escribir_json", bloquear)
    p.cfg[H.PREFERENCIAS] = perfil()  # iniciar el editor con un perfil completo
    H.preferencias(p.app, lambda pj: pytest.fail("no puede continuar sin guardar"))
    elegir(robot, "Guardar estas preferencias")
    assert robot.p is p and not H.perfil(Config(p.cfg.archivo)[H.PREFERENCIAS])


def test_eleccion_cubierta_no_ejecuta_accion_retenida(robot):
    p = preparar(robot)
    f = hijo(p)
    ident = C.cuerpo(p)["id"]
    p.j.salud = 0
    p.morir()
    menu = p.app.pila[-1]
    accion = menu.opciones[0].accion
    encima = Menu(p.app, "Otra pantalla", [])
    p.app.abrir(encima)
    accion()
    assert p.app.pila[-1] is encima and C.cuerpo(p)["id"] == ident
    assert p.j.salud == 0 and not C.estado(p)["familia"][f["id"]].get("jugador")
    p.app.cerrar(encima)
    elegir(robot, "Continuar como Elena")
    assert C.cuerpo(p)["id"] == f["id"]
