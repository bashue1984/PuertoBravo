"""Contrato local de Frente Sonoro con sucesos e instantáneas sintéticos."""
from copy import deepcopy
from types import SimpleNamespace as Caja

import pytest

from enlace_frente import adaptador_fs as A
from enlace_frente import pasaporte as P


def _persona(equipo, bot):
    return Caja(vida=120, equipo=equipo, clase="prueba", es_bot=bot, vivo=True, incapacitado=False)


class Fuente:
    en_red = pausada = False
    jugador_id = 1

    def __init__(self):
        soldados = {1: _persona("A", False), 2: _persona("A", True), 3: _persona("B", True),
                    4: _persona("B", True), 5: _persona("B", False), 6: _persona("B", True)}
        self.sim = Caja(soldados=soldados, objetivos={7: Caja(tipo="documentos", destruido=True)})
        self.estado = {"soldados": [dict(id=i, equipo=s.equipo, vivo=True, bot=s.es_bot, detectado=True)
                                    for i, s in soldados.items() if i != 6]}
        self.oyentes = []


def _sesion():
    p = P.nuevo("Luz", "Mar", "m")
    p.update(salud=60, dinero=300, revision=5, origen="pb")
    p["objetos"].update(botiquin=2, fs_recuerdo=3)
    return A.Sesion("virtual", p, p)


CLASES = {"prueba": {"vida": 120}}


def test_vitalidad_solo_en_la_primera_aparicion_y_curas_sin_resucitar():
    f, s = Fuente(), _sesion()
    yo = f.sim.soldados[1]
    r = A.Ronda(s, f, Fuente, CLASES)
    yo.vivo = False
    r.paso([])
    assert not r.iniciada and not r.botiquin()
    yo.vivo = True
    r.paso([])
    assert yo.vida == 72 and r.botiquin() and yo.vida == 102
    assert s.perfil["salud"] == 85 and s.perfil["objetos"]["botiquin"] == 1
    yo.vida = 120
    r.paso([])
    assert yo.vida == 120 and not r.botiquin()
    s.recuperar = True
    yo.vida = 30
    yo.incapacitado = True
    r.paso([])
    assert yo.vida == 30 and not r.botiquin() and s.perfil["salud"] == 100
    yo.incapacitado = False
    r.paso([])
    assert yo.vida == 120 and s.perfil["objetos"]["botiquin"] == 1


def test_tab_y_recogida_automatica_comparten_limite_y_no_pagan_por_aliados():
    f, s = Fuente(), _sesion()
    r = A.Ronda(s, f, Fuente, CLASES)
    r.paso([])
    for objetivo in (None, True, "3", 1, 2, 5, 6, 99):
        assert not r.recoger(objetivo)
    assert not r.recoger(automatico=True)
    assert r.recoger(3) == 25 and not r.recoger(3)
    s.auto = True
    f.sim.soldados[4].vivo = False
    assert not r.recoger(automatico=True)
    f.sim.soldados[4].vivo = True
    assert r.recoger(automatico=True) == 25
    assert not r.recoger(4) and not r.recoger(automatico=True)
    assert s.perfil["dinero"] == 350 and s.perfil["fs"]["robos"] == 2
    f.estado["terminada"] = True
    r.cerrar()
    r.cerrar()
    assert s.perfil["fs"]["rondas"] == 1
    assert not r.recoger(3)
    otra = A.Ronda(s, Fuente(), Fuente, CLASES)
    otra.paso([])
    assert otra.recoger(3) == 25
    otra.cerrar()
    assert s.perfil["fs"]["rondas"] == 1


def test_objetos_requieren_recogida_personal_y_no_se_duplican():
    f, s = Fuente(), _sesion()
    r = A.Ronda(s, f, Fuente, CLASES)
    kit = dict(tipo="kit", quien=1, para=1, clase="prueba")
    documento = dict(tipo="recoger", quien=1, objetivo=7)
    antes = deepcopy(s.perfil["objetos"])
    r.paso([dict(kit, quien=3), dict(kit, para=4), dict(kit, clase="otra"),
            dict(documento, quien=2), dict(documento, objetivo=12)])
    assert s.perfil["objetos"] == antes
    r.paso([kit, kit, documento, documento])
    r.paso([kit, documento])
    assert s.perfil["objetos"] == dict(antes, fs_kit_prueba=1, fs_documentos=1)


@pytest.mark.parametrize("atributo", ["en_red", "es_espectador", "es_repeticion"])
def test_rechaza_otra_fuente_al_inicio_y_durante_la_sesion(atributo):
    f, s = Fuente(), _sesion()
    r = A.Ronda(s, f, Fuente, CLASES)
    r.paso([])
    setattr(f, atributo, True)
    with pytest.raises(ValueError):
        A.Ronda(s, f, Fuente, CLASES)
    antes = deepcopy(s.perfil)
    s.recuperar = True
    r.paso([])
    assert not r.recoger(3) and not r.botiquin()
    f.estado["terminada"] = True
    r.cerrar()
    assert s.perfil == antes and f.sim.soldados[1].vida == 72


def test_cambios_de_perfil_solo_con_confirmacion_y_revision_vigente(monkeypatch):
    disco = _sesion().perfil
    escrituras = []

    def guardar(ruta, perfil, origen, revision, *, reemplazar):
        assert origen == "fs" and revision == disco["revision"]
        escrituras.append((perfil["id"], reemplazar))
        disco.update(deepcopy(perfil), revision=revision + 1, origen=origen)
        return deepcopy(disco)

    monkeypatch.setattr(P, "leer", lambda ruta: deepcopy(disco))
    monkeypatch.setattr(P, "guardar", guardar)
    vieja = A.Sesion("virtual", disco, disco)
    s = A.Sesion("virtual", disco, disco)
    s.enviar()
    s.enviar()
    assert escrituras == [(s.perfil["id"], False)] and disco["dinero"] == 300
    with pytest.raises(ValueError):
        vieja.enviar(confirmado=True)
    nueva = A.Sesion("virtual", P.nuevo("Sol"), disco)
    with pytest.raises(ValueError):
        nueva.enviar()
    assert len(escrituras) == 1
    nueva.enviar(confirmado=True)
    assert escrituras[-1] == (nueva.perfil["id"], True) and len(escrituras) == 2


def test_alias_voluntario_sin_cambiar_personajes_progresos_o_nombres_personales():
    app = Caja(pila=[])
    u = Caja(partida=Caja(servidor_activo=lambda: None))
    c = app._enlace_frente = A.Control(app, u)
    c.sesion = _sesion()
    campana, mision = {"id": "ejemplo"}, {"id": "etapa"}
    assert A.nombre_campana(app, "Soldado", campana, mision) == "Soldado"
    c.sesion.alias = True
    assert A.nombre_campana(app, "Soldado", campana, mision) == "Luz Mar"
    assert A.nombre_campana(app, "Eva", campana, mision) == "Eva"
    assert A.nombre_campana(app, "Soldier", campana, {"protagonista": "Noa"}) == "Soldier"
    u.partida.servidor_activo = lambda: object()
    assert A.nombre_campana(app, "Soldado", campana, mision) == "Soldado"
    assert campana == {"id": "ejemplo"} and mision == {"id": "etapa"}


class _Config:
    def __init__(self):
        self.datos = {"general.nombre_jugador": "Soldado", "perfil": {"rondas": 8}}
        self.oyentes = ["ajustes"]

    def quitar_forzadas(self):
        self.forzadas = {}

    def poner(self, clave, valor, guardar=True):
        self.datos[clave] = valor
        if guardar:
            self.guardar()

    def guardar(self):
        raise AssertionError("La práctica intentó guardar en la configuración de la partida.")


def test_ronda_en_pausa_y_fin_usan_solo_el_perfil_aislado():
    class Menu:
        def __init__(self, app, titulo, ops, **k):
            self.opciones = ops
            self.al_escape = k.get("al_escape")

        def poner_opciones(self, ops):
            self.opciones = ops

    class Pantalla:
        def __init__(self, app, f, info):
            self.app, self.f, self.estado, self.info = app, f, f.estado, info

        def actualizar(self, dt):
            for accion in self.f.oyentes:
                accion([])

        def _pausa(self):
            self.app.poner(Menu(self.app, "Pausa", ["continuar", "abandonar"]))

        def salir_partida(self):
            self.app.pila.clear()

    class Practica(A._PartidaEnlace, Pantalla):
        pass

    pila, avisos = [], []
    app = Caja(pila=pila, poner=pila.append, cfg=_Config(), voz=Caja(aviso=lambda *a: avisos.append(a)))
    partida = Caja(FuenteLocal=Fuente, datos=Caja(clases=lambda: CLASES), servidor_activo=lambda: None)
    menus = Caja(Opcion=lambda *a, **k: a, Menu=Menu)
    c = A.Control(app, Caja(partida=partida, m=menus, i18n=Caja(actual=lambda: "en")))
    c.sesion = _sesion()
    c.sesion.auto = True
    local = A._AppLocal(c)
    local.cfg.poner("perfil", {"rondas": 99})
    assert app.cfg.datos == {"general.nombre_jugador": "Soldado", "perfil": {"rondas": 8}}
    assert local.cfg.datos["general.nombre_jugador"] == "Luz Mar" and app.cfg.oyentes == ["ajustes"]
    f = Fuente()
    with pytest.raises(ValueError):
        Practica(local, f, {"campana": {"id": "ejemplo"}})
    j = Practica(local, f, {})
    app.poner(j)
    assert j._pasaporte_local and j.fin_mostrado and not j.info["revancha"]
    j.actualizar(0.1)
    assert len(avisos) == 1 and c.sesion.perfil["dinero"] == 350
    j._pausa()
    assert pila[-1].opciones[1][0] == "Character and cheats"
    pila.pop()
    j.estado["terminada"] = True
    j.actualizar(0.1)
    j.actualizar(0.1)
    assert len(pila) == 2 and not f.oyentes
    pila[-1].al_escape()
    assert not pila and c.sesion.perfil["fs"]["rondas"] == 1


def test_ida_y_vuelta_real_sin_duplicar_dinero_ni_perder_datos_del_otro_juego(tmp_path):
    ruta = P.ruta_frente(tmp_path)
    primero = P.nuevo("Sol")
    primero["habilidades"]["canto"] = 2.5
    primero["armas"]["fs_reserva"] = {"cargador": 0, "reserva": 0}
    primero["objetos"]["objeto_pb"] = 5
    actual = P.guardar(ruta, primero, "pb", 0)
    s = A.Sesion(ruta, actual, actual)
    r = A.Ronda(s, Fuente(), Fuente, CLASES)
    r.paso([])
    assert r.recoger(3) == 25
    s.enviar()
    s.enviar()
    tras = P.leer(ruta)
    assert tras["revision"] == 2 and tras["origen"] == "fs" and tras["dinero"] == 25
    for campo in ("id", "objetos", "armas", "habilidades"):
        assert tras[campo] == actual[campo]
    otra = A.Sesion(ruta, P.nuevo("Luna"), tras)
    with pytest.raises(ValueError):
        otra.enviar()
    assert P.leer(ruta) == tras
    otra.enviar(confirmado=True)
    assert P.leer(ruta)["nombre"] == "Luna"
    with pytest.raises(ValueError):
        s.enviar()


def test_alta_lectura_y_confirmacion_de_otro_personaje(tmp_path):
    preguntas, voz = [], []
    app = Caja(pila=[], voz=Caja(decir=lambda texto, *a: voz.append(texto)))
    u = Caja(partida=Caja(servidor_activo=lambda: None), rutas=Caja(base=lambda: tmp_path),
             i18n=Caja(actual=lambda: "es"),
             m=Caja(confirmar=lambda app, pregunta, si: preguntas.append(si)))
    c = A.Control(app, u)
    c._abrir("Luna Mar", "m")
    assert "Luna Mar" in voz[-1] and c.sesion.perfil["objetos"]["botiquin"] == 2
    ruta = P.ruta_frente(tmp_path)
    assert not ruta.exists()
    c.enviar()
    assert not preguntas and P.leer(ruta)["nombre"] == "Luna"
    c._abrir()
    assert not c.sesion.pendiente
    c._abrir("Sol")
    c.enviar()
    assert len(preguntas) == 1 and P.leer(ruta)["nombre"] == "Luna"
    preguntas.pop()()
    assert P.leer(ruta)["nombre"] == "Sol"


def test_descubrimiento_local_y_rival_que_solo_se_oye():
    f, s = Fuente(), _sesion()
    r = A.Ronda(s, f, Fuente, CLASES)
    doc = dict(tipo="secreto", para=1, clase="documento", mapa="m", id=2)
    r.paso([doc, doc, dict(doc, para=3, id=5), dict(doc, clase="otro", id=7)])
    r.paso([doc, dict(doc, mapa="n")])
    assert s.perfil["objetos"]["fs_documentos"] == 2
    for rival in f.estado["soldados"]:
        rival["detectado"] = False
    s.auto = True
    assert not r.recoger(3) and not r.recoger(automatico=True)


def test_botiquin_reutilizable_exige_existencias_y_no_modifica_otros_perfiles():
    f, s = Fuente(), _sesion()
    r = A.Ronda(s, f, Fuente, CLASES)
    r.paso([])
    assert not s.reutilizar
    s.reutilizar = True
    s.perfil["objetos"]["botiquin"] = 0
    assert not r.botiquin()
    s.perfil["objetos"]["botiquin"] = 1
    assert r.botiquin() and r.botiquin() and not r.botiquin()
    assert s.perfil["salud"] == 100 and s.perfil["objetos"]["botiquin"] == 1
    assert not _sesion().reutilizar
