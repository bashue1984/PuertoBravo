"""Una vida nueva usa personas reales, preferencias nativas y un archivo previo."""
import copy
from pathlib import Path

import pygame
import pytest

from juego import ayuda, cifrado, menus_juego as MJ, rutas, vida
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
    p = _partida(robot)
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


def test_sin_hijos_continua_automaticamente_una_vez_con_perfil_y_ngplus(robot):
    from juego import ciclo_vida
    p = preparar(robot)
    assert ciclo_vida.hijos(p) == []
    p.j.dinero, p.j.banco = 12345, 67890
    p.j.salud_max, p.j.hab["punteria"] = 900, 6000
    p.j.antecedentes = [{"d": 1, "g": 3, "t": "Identidad anterior", "c": 50}]
    p.j.honra["pensiones"] = {"anterior": {"importe": 900}}
    p.j.pareja, p.j.convive = "pareja_anterior", "pareja_anterior"
    p.j.relaciones["pareja_anterior"] = {"estado": "pareja"}
    assert MJ.escribir_ranura(p, "8")
    ranura = Path(MJ._archivo("8"))
    anterior = ranura.read_bytes()
    antes = archivos()
    p.j.salud = 0
    assert H.muerte_natural(p)
    nuevo = robot.p
    assert nuevo is not p and isinstance(nuevo.app.pila[-1], Dialogo)
    assert nuevo.app.pila[-1].lineas == [(q, nuevo.txt(t)) for q, t in ayuda.INTRO]
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(nuevo.app.pila[-1], Menu) and nuevo.app.pila[-1].titulo == "¿Quieres escuchar el tutorial?"
    elegir(robot, "No, ya sé jugar")
    assert nuevo is not p and nuevo.app.pila[-1] is nuevo
    assert (nuevo.j.nombre, nuevo.j.apellido, nuevo.j.genero, nuevo.j.voz) == ("Lucía", "Nueva", "m", "sam")
    assert nuevo.j.dinero == 12345 and nuevo.j.banco == 67890
    assert nuevo.j.hab["punteria"] == 60 * 3 ** 2
    assert nuevo.j.salud == nuevo.j.salud_max == 120 and nuevo.j.ciclo == p.j.ciclo + 1
    assert not nuevo.j.pareja and not nuevo.j.convive and not nuevo.j.antecedentes
    assert not nuevo.j.honra.get("pensiones")
    assert ranura.read_bytes() == anterior and nuevo.ranura is None
    creados = archivos() - antes
    assert len(creados) == 1 and cifrado.esta_cifrado(str(next(iter(creados))))
    guardado = cifrado.leer_json(str(next(iter(creados))))
    assert guardado["jugador"]["dinero"] == 12345
    assert not H.muerte_natural(p)  # callback antiguo no vuelve a entregar la herencia
    assert archivos() - antes == creados and robot.p is nuevo


def test_sin_preferencias_pide_configuracion_y_escape_no_reanuda_un_cadaver(robot):
    p = preparar(robot)
    p.cfg[H.PREFERENCIAS] = {}
    p.j.salud = 0
    assert H.muerte_natural(p)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and not menu.escapable and p.app.partida is p
    assert H.muerte_natural(p) and p.app.pila[-1] is menu
    elegir(robot, "Configurar el perfil y continuar")
    assert p.app.pila[-1] is not menu
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu and p.app.partida is p


def test_fallo_de_archivo_no_inicia_otra_partida_y_reintento_no_pisa_ranura(robot, monkeypatch):
    p = preparar(robot)
    assert MJ.escribir_ranura(p, "8")
    ruta = Path(MJ._archivo("8"))
    anterior = ruta.read_bytes()
    original = cifrado.escribir_json
    def fallar(destino, *args, **kw):
        if "vidas_anteriores" in str(destino):
            raise PermissionError("archivo de prueba bloqueado")
        return original(destino, *args, **kw)
    monkeypatch.setattr(cifrado, "escribir_json", fallar)
    p.j.salud = 0
    assert H.muerte_natural(p)
    assert robot.p is p and ruta.read_bytes() == anterior
    assert not p.j.herencia_personaje
    menu = p.app.pila[-1]
    assert H.muerte_natural(p) and p.app.pila[-1] is menu
    monkeypatch.setattr(cifrado, "escribir_json", original)
    elegir(robot, "Reintentar")
    assert robot.p is not p and ruta.read_bytes() == anterior


def test_fallo_de_nueva_instancia_conserva_archivo_y_patrimonio_sin_duplicarlo(robot, monkeypatch):
    p = preparar(robot)
    p.j.dinero = 5000
    original = p.app.empezar_partida
    def fallo(*args, **kwargs):
        raise RuntimeError("fallo de inicialización controlado")
    monkeypatch.setattr(p.app, "empezar_partida", fallo)
    antes = archivos()
    p.j.salud = 0
    assert H.muerte_natural(p)
    creados = archivos() - antes
    assert robot.p is p and len(creados) == 1 and p.j.dinero == 5000
    monkeypatch.setattr(p.app, "empezar_partida", original)
    elegir(robot, "Reintentar")
    assert robot.p is not p and robot.p.j.dinero == 5000 and archivos() - antes == creados


def test_continuacion_no_modifica_personaje_remoto_ni_es_conectable(robot, monkeypatch):
    p = preparar(robot)
    antes = archivos()
    monkeypatch.setattr(p.app, "enlace", object())
    assert not H.muerte_natural(p) and robot.p is p and archivos() == antes


def hijo(p, nombre="Elena", edad=25):
    from juego import ciclo_vida as C, familia_cuidados as F
    estado = C.estado(p)
    casa = p.lugares["casa_abuela"]
    return F._crear(p, nombre, edad, casa, [estado["jugador"]["id"]], "nacimiento")


def test_hijo_real_adulto_hereda_bienes_deudas_y_no_identidad_pareja_o_pension(robot):
    from juego import ciclo_vida as C, sucesion_laboral as S
    from juego.entidades import Vehiculo
    p = preparar(robot)
    assert p.hon_firmar(p.hon_empleo("hosteleria"))
    centro = p.lugares["bar_puerto"]
    assert S.asignar(p, centro, p.j.contrato)
    jefe = p.j.contrato["sucesion_jefe"]
    contrato = copy.deepcopy(p.j.contrato)
    assert S.estados(p)[centro.id]["id"] == jefe
    f = hijo(p)
    identidad = C.estado(p)["jugador"]["id"]
    p.j.dinero, p.j.banco = 3200, 7600
    p.j.locales = {"local_test": {"modo": "cobrar", "sucesion": "empresa-real", "sucesion_clase": {"ingresos": 80, "precio": 9000}}}
    p.j.creditos = [{"tipo": "hipoteca", "lugar": "casa_abuela", "cuota": 250, "quedan": 4, "prox": p.dia + 3, "impagos": 1, "atraso": 25}]
    p.j.garajes = {"casa_abuela": [{"modelo": "utilitario", "salud": 65, "nombre": "Coche heredado"}]}
    p.j.honra["pensiones"] = {"anterior": {"importe": 900}}
    p.j.pareja, p.j.convive = "pareja_anterior", "pareja_anterior"
    p.j.antecedentes = [{"d": p.dia, "g": 3, "t": "Persona anterior", "c": p.dia + 50}]
    prestado = Vehiculo(p.modelos["utilitario"], p.j.x, p.j.y)
    p.vehiculos.append(prestado)
    p._subir(prestado, False)
    assert all(hasattr(p.j, k) for k in H.PATRIMONIO)
    bienes = {k: copy.deepcopy(getattr(p.j, k)) for k in H.PATRIMONIO}
    p.j.salud = 0
    assert H.muerte_natural(p) and robot.p is p
    archivo = rutas.data("partidas", "vidas_anteriores", p.j.herencia_personaje["archivo"])
    anterior = cifrado.leer_json(archivo)["jugador"]
    assert anterior["contrato"] == contrato
    assert anterior["honra"][S.CLAVE][centro.id]["id"] == jefe
    elegir(robot, "Continuar con Elena")
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.nombre == f["nombre"]
    assert nuevo.j.ciclo_vida["jugador"]["id"] == f["id"]
    assert nuevo.j.ciclo_vida["familia"][identidad]["muerto"]
    for k, valor in bienes.items():
        assert getattr(nuevo.j, k) == valor, k
    assert not nuevo.j.pareja and not nuevo.j.convive and not nuevo.j.contrato
    assert not nuevo.j.antecedentes and not nuevo.j.honra.get("pensiones")
    assert not nuevo.j.honra.get("sucesion_laboral")
    assert nuevo.j.veh is None and not nuevo.mis_vivos() and not nuevo.mis_lejos
    assert all(getattr(q, "_familia_id", None) != f["id"] for q in nuevo.personas)


def test_hijo_menor_salta_a_adulto_sin_cobros_instantaneos_y_recrea_familia_real(robot):
    from juego import ciclo_vida as C
    p = preparar(robot)
    p.cfg["velocidad_edad"] = 1.0
    menor = hijo(p, "Hijo menor", 16)
    hermano = hijo(p, "Hermano", 24)
    menor["genero"] = "m"
    p.j.dinero, p.j.banco = 4500, 12000
    p.j.creditos = [{"tipo": "hipoteca", "lugar": "casa_abuela", "cuota": 100, "quedan": 8, "prox": p.dia + 5, "atraso": 15, "impagos": 1}]
    p.j.hangares = {"aeropuerto": {"propia": False, "pagado": p.dia, "debe": 45, "naves": []}}
    p.j.alquiladas = {"casa_test": {"desde": p.dia, "renta": 200, "cobrado": 800, "debe": 200}}
    p.j.seguro_desde = p.dia
    p.j.seguro_pend = [{"dia": p.dia + 1, "franquicia": 250, "ficha": {"modelo": "utilitario"}}]
    p.j.despensa = {"casa_abuela": [{"id": "leche", "n": 1, "cad": p.dia + 2}]}
    dia = p.dia
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar con Hijo menor")
    nuevo = robot.p
    salto = nuevo.dia - dia
    assert salto == 2 * int(C.ANIO) and C.edad(nuevo) == 18
    assert nuevo.j.genero == "m" and nuevo.reloj == 540
    assert (nuevo.j.dinero, nuevo.j.banco) == (4500, 12000)
    assert nuevo.j.creditos[0] == {"tipo": "hipoteca", "lugar": "casa_abuela", "cuota": 100, "quedan": 8, "prox": nuevo.dia + 5, "atraso": 15, "impagos": 1}
    assert nuevo.j.hangares["aeropuerto"]["pagado"] == nuevo.dia and nuevo.j.hangares["aeropuerto"]["debe"] == 45
    assert nuevo.j.alquiladas["casa_test"] == {"desde": nuevo.dia, "renta": 200, "cobrado": 800, "debe": 200}
    assert nuevo.j.seguro_desde == nuevo.dia and nuevo.j.seguro_pend[0]["dia"] == nuevo.dia + 1
    assert nuevo.j.despensa["casa_abuela"][0]["cad"] == nuevo.dia + 2
    assert C.edad(p, menor) == 16  # proveedor y transición no reescriben la vida archivada
    assert C.hijos(nuevo) == []  # el hermano no se convierte en un hijo del nuevo jugador
    assert sum(getattr(q, "_familia_id", None) == hermano["id"] for q in nuevo.personas) == 1
    assert not any(getattr(q, "_familia_id", None) == menor["id"] for q in nuevo.personas)
    assert MJ.escribir_ranura(nuevo, "8")
    MJ.cargar(nuevo.app, "8")
    assert C.edad(robot.p) == 18 and robot.p.j.creditos[0]["atraso"] == 15


@pytest.mark.parametrize("barco", [False, True])
def test_herencia_conserva_vehiculo_propio_ocupado_una_vez_y_sus_mejoras(robot, barco):
    from juego.entidades import Vehiculo
    p = preparar(robot)
    hijo(p)
    modelo = next(m for m in p.modelos.values() if bool(m.get("barco")) == barco and not m.get("vuela") and (barco or m["id"] == "utilitario"))
    v = Vehiculo(modelo, p.j.x, p.j.y)
    v.nombre, v.salud = "Patrimonio", 73
    v.mejoras = {"motor": 2}
    p.vehiculos.append(v)
    if barco:
        v.propio = True
        p.j.barco_actual = {"modelo": modelo["id"], "nombre": v.nombre}
    else:
        assert p.hacer_mio(v, callar=True)
    p._subir(v, False)
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar con Elena")
    nuevo = robot.p
    if barco:
        fichas = [f for f in nuevo.j.barcos if f.get("nombre") == "Patrimonio"]
        assert len(fichas) == 1 and nuevo.lug(fichas[0]["en"]).tipo == "embarcadero"
        assert fichas[0]["salud"] == 73 and fichas[0]["mejoras"] == {"motor": 2}
    else:
        propios = [o for o in nuevo.mis_vivos() if o.nombre == "Patrimonio"]
        assert len(propios) == 1 and propios[0].salud == 73 and propios[0].mejoras.get("motor") == 2
    assert not H.muerte_natural(p) and robot.p is nuevo


def test_hijo_muerto_o_aun_no_nacido_no_se_inventa_como_heredero(robot):
    from juego import ciclo_vida as C
    p = preparar(robot)
    fallecido = hijo(p)
    fallecido["muerto"] = fallecido["cuerpo"]["muerto"] = True
    pendiente = hijo(p, "Pendiente", 0)
    pendiente["pendiente"] = True
    assert C.hijos(p) == []
    p.j.salud = 0
    assert H.muerte_natural(p)
    assert robot.p is not p and robot.p.j.nombre == "Lucía"
    assert not C.hijos(robot.p)


def test_callback_de_hijo_ya_fallecido_no_inicia_identidad_falsa_y_reintenta(robot):
    p = preparar(robot)
    f = hijo(p)
    p.j.salud = 0
    assert H.muerte_natural(p)
    f["muerto"] = f["cuerpo"]["muerto"] = True
    elegir(robot, "Continuar con Elena")
    assert robot.p is p and not getattr(p, "_herencia_consumida", False)
    elegir(robot, "Reintentar")
    assert robot.p is not p and robot.p.j.nombre == "Lucía"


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
