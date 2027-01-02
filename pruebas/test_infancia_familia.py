"""Pertenencias y tutela usan los cuerpos, la muerte y la recogida nativos."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C
from juego import familia_cuidados as cuidados
from juego import infancia_familia as F
from juego import mochila
from juego.entidades import Jugador, Objeto, Persona
from juego.calle import Calle
from juego.partida import Partida
from juego.nucleo import Nucleo
from juego.policia_pruebas import PoliciaPruebas


class PartidaFamilia(mochila.Mochila):
    animo_txt = Partida.animo_txt
    vida_realista = Partida.vida_realista
    recoger = Partida.recoger
    recoger_botin = Calle.recoger_botin

    def __init__(self, j=None):
        self.j = j or Jugador()
        if j is None:
            self.j.infancia.datos.update(fase="infancia", hogar="casa_abuela")
        self.app = SimpleNamespace(enlace=None, partida=self)
        self.sis = SimpleNamespace(nucleo=Nucleo(self), policia_pruebas=PoliciaPruebas(self))
        self.en_servidor = False
        self.dia, self.t = 1, 0
        self.cfg = {"epoca_presente": "pausa", "vida_realista": True, "velocidad_edad": 1,
                    "policia_pruebas": "no", "influencias_hostiles": False, "discapacidades": False,
                    "brotes_ficticios": False, "brotes_delictivos": False}
        self.trucos, self.mensajes, self.sonidos = set(), [], []
        self.personas, self.vehiculos, self.objetos = [], [], []
        self.mundo = SimpleNamespace(id="ciudad", punto_libre=lambda x, y: (x, y))
        self.mapas = {"ciudad": self.mundo}
        self.lugares = {"casa_abuela": SimpleNamespace(
            id="casa_abuela", mapa="ciudad", x=10, y=20, tipo="casa")}
        self.datos = json.loads(Path("data/datos/infancia_familia.json").read_text(encoding="utf-8"))
        self.armas_d = {"pistola": {"id": "pistola", "nombre": "Pistola", "cargador": 6}}
        self.orden_armas = ["punos", "pistola"]
        self.capacidad = 20
        self._familia_actores = {}

    def online_activo(self):
        return False

    def es_anfitrion(self):
        return False

    def dato_adulto(self, _):
        return []

    def truco(self, clave):
        return clave in self.trucos

    def decir(self, texto, *args):
        self.mensajes.append(texto)

    def son(self, nombre, **kw):
        self.sonidos.append(nombre)

    def dar_dinero(self, cantidad, *args):
        self.j.dinero += cantidad

    def moc_capacidad(self):
        return float("inf") if "capacidad_ilimitada" in self.trucos else self.capacidad

    def moc_txt(self):
        return str(self.moc_libre())

    def carga(self):
        return 0


def sistema(p=None):
    p = p or PartidaFamilia()
    return SimpleNamespace(p=p, j=p.j, datos=p.j.infancia.datos)


def familiares(s):
    e = C.estado(s.p)
    return {e["familia"][k]["parentesco"]: e["familia"][k] for k in s.datos["familia_ids"]}


def fallecer(s, rol="madre"):
    """Agota la agonía real de un cuerpo canónico; no fabrica su botín."""
    r = familiares(s)[rol]
    r["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._terminal(r["cuerpo"], "vejez")
    C.paso(s.p, C.AGONIA_MINUTOS)
    F.actualizar(s)
    return r


def test_padres_persistentes_con_edad_apellido_y_posesiones_reales():
    s = sistema()
    assert F.iniciar(s)
    f = familiares(s)
    assert set(f) == {"madre", "padre", "tutora"}
    assert C.edad(s.p, f["madre"]) == 18
    assert C.edad(s.p, f["padre"]) == 18
    assert C.edad(s.p, f["tutora"]) == 18
    assert f["madre"]["apellido"] == s.j.apellido
    assert f["madre"]["fisico"]["tr_bolsillo"]["objetos"] == ["reloj"]
    assert C.estado(s.p)["jugador"]["padres"] == [f["madre"]["id"], f["padre"]["id"]]
    cuerpos = [c for _, c, _ in C._registros(s.p)]
    assert sum(c is f["madre"]["cuerpo"] for c in cuerpos) == 1

    f["madre"]["fisico"]["dinero"] = 7
    assert F.iniciar(s)
    assert len(C.estado(s.p)["familia"]) == 3
    assert familiares(s)["madre"]["fisico"]["dinero"] == 7


def test_edad_nativa_llega_a_muerte_y_suelta_bienes_exactamente_una_vez(monkeypatch):
    s = sistema()
    F.iniciar(s)
    f = familiares(s)
    madre = f["madre"]
    madre["cuerpo"]["limite_dias"] = 18 * C.ANIO + 1
    # El caso requiere que decline. La aceptación se prueba con una partida completa.
    monkeypatch.setattr(s.p.sis.nucleo, "_elige_nucleo", lambda c, afinidad: False)
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    s.p.dia += 1

    C.dia(s.p)
    assert C.edad(s.p, f["padre"]) == pytest.approx(18 + 1 / C.ANIO)
    assert not madre["cuerpo"]["muerto"]
    C.paso(s.p, C.AGONIA_MINUTOS)
    F.actualizar(s)

    assert madre["cuerpo"]["ultima_decision"] == "rechaza"
    assert madre["muerto"] and madre["cuerpo"]["muerto"]
    assert madre["fisico"]["dinero"] == 0
    assert madre["fisico"]["tr_bolsillo"]["objetos"] == []
    assert s.datos["guardian_id"] == f["padre"]["id"]
    assert [(o.tipo, o.valor) for o in s.p.objetos] == [
        ("dinero", 120), ("valor", mochila.CATALOGO["reloj"]["valor"])]
    assert all((o.x, o.y) == (10, 20) for o in s.p.objetos)
    assert s.p.sonidos.count("muerte_npc") == 1

    C.paso(s.p, 20)
    F.actualizar(s)
    assert len(s.p.objetos) == 2
    assert len(s.datos["pertenencias_familia"]) == 2
    assert s.p.sonidos.count("muerte_npc") == 1


def test_recogida_manual_real_y_mochila_llena_conserva_el_objeto():
    s = sistema()
    F.iniciar(s)
    fallecer(s)
    s.p.capacidad = 0
    saldo = s.j.dinero
    assert F.recoger(s) == 1
    assert s.j.dinero == saldo + 120
    assert len(s.p.objetos) == 1
    assert not s.p.objetos[0].recogido
    assert not s.j.mochila

    s.p.capacidad = 20
    assert F.recoger(s) == 1
    assert s.j.mochila == [{"id": "reloj", "robado": False}]
    assert not s.p.objetos
    assert F.recoger(s) == 0
    assert s.j.dinero == saldo + 120


def test_autorrecogida_recupera_todo_incluso_con_mochila_llena():
    s = sistema()
    F.iniciar(s)
    s.p.trucos.add("recoger_todo")
    s.p.capacidad = 0
    saldo = s.j.dinero
    fallecer(s)
    assert s.j.dinero == saldo + 120
    assert not s.p.objetos
    assert s.j.mochila == [{"id": "reloj", "robado": False}]
    assert not hasattr(s.p, "_recogida_automatica_capacidad")
    F.actualizar(s)
    assert s.j.dinero == saldo + 120
    assert s.j.mochila == [{"id": "reloj", "robado": False}]


def test_guardar_cargar_restaura_bienes_no_recogidos_sin_resucitar_ni_duplicar():
    s = sistema()
    F.iniciar(s)
    fallecer(s)
    dinero = next(o for o in s.p.objetos if o.tipo == "dinero")
    s.p.recoger(dinero)
    datos = json.loads(json.dumps(s.j.a_dict()))
    j = Jugador()
    j.de_dict(datos)
    otra = sistema(PartidaFamilia(j))
    assert F.iniciar(otra)
    assert familiares(otra)["madre"]["muerto"]
    assert len(C.estado(otra.p)["familia"]) == 3
    assert len(otra.p.objetos) == 1
    assert otra.p.objetos[0].item == "reloj"
    assert F.recoger(otra) == 1
    F.actualizar(otra)
    assert not otra.p.objetos
    assert otra.j.dinero == s.j.dinero


def test_tutela_pasa_al_progenitor_superviviente_y_despues_a_la_tutora():
    s = sistema()
    F.iniciar(s)
    f = familiares(s)
    fallecer(s)
    assert s.datos["guardian_id"] == f["padre"]["id"]
    fallecer(s, "padre")
    assert s.datos["guardian_id"] == f["tutora"]["id"]
    assert f["tutora"]["nombre"] in F.resumen(s)
    fallecer(s, "tutora")
    assert not s.datos["guardian_id"]
    assert s.datos["guardian"]
    assert len(C.estado(s.p)["familia"]) == 3


def test_avatares_recargados_conservan_cuerpo_y_bolsillo_al_volver_al_menu():
    s = sistema()
    F.iniciar(s)
    cuidados.entrando_mapa(s.p)
    assert len(s.p._familia_actores) == 3
    madre = familiares(s)["madre"]
    q = next(q for q, r in s.p._familia_actores.items() if r is madre)
    q.dinero = 19
    F.actualizar(s)
    assert not s.p._familia_actores
    assert not s.p.personas
    assert madre["fisico"]["dinero"] == 19
    assert q.ciclo_vida is madre["cuerpo"]


def test_transicion_devuelve_bienes_al_hogar_nativo_sin_duplicarlos():
    s = sistema()
    F.iniciar(s)
    fallecer(s)
    F.terminar(s)
    pendientes = C.estado(s.p)["botin_pendiente"]
    assert len(pendientes) == 2
    assert not s.p.objetos
    assert len(s.p._familia_actores) == 2
    F.terminar(s)
    assert len(pendientes) == 2
    s.datos["fase"] = "adulto"
    C.soltar_pendientes(s.p, s.p.lugares["casa_abuela"])
    assert len(s.p.objetos) == 2
    C.soltar_pendientes(s.p, s.p.lugares["casa_abuela"])
    assert len(s.p.objetos) == 2
    assert not pendientes


@pytest.mark.parametrize("fase", ["adulto", "desactivada"])
def test_no_crea_familia_en_partidas_sin_prologo(fase):
    s = sistema()
    s.datos["fase"] = fase
    assert F.iniciar(s) is False
    assert not s.j.ciclo_vida



def muerte_callejera(s):
    """Un NPC externo fallece por la agonía nativa, lejos de la casa."""
    p = s.p
    q = Persona("civil", 777, 888, "Vecino")
    q.dinero, q.arma = 30, "pistola"
    q.tr_bolsillo = {"dinero": 30, "objetos": ["reloj"], "municion": 7}
    p.personas.append(q)

    def dano_natural(persona, cantidad, autor):
        # Se aísla la notificación policial; la agonía y los bienes son nativos.
        persona.salud -= cantidad
        persona.muerto = persona.salud <= 0

    p.herir_por_otro = dano_natural
    p.voz_persona = lambda *args: None
    C.cuerpo(p, q)["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._terminal(C.cuerpo(p, q), "vejez")
    antes = set(p.objetos)
    C.paso(p, C.AGONIA_MINUTOS)
    F.capturar_botin(s, antes)
    assert q.muerto
    assert q.dinero == 0 and q.arma is None
    return antes


def test_muerte_no_familiar_y_autorrecogida_incluyen_objetos_que_ya_estaban():
    s = sistema()
    F.iniciar(s)
    anterior = Objeto("dinero", "Objeto anterior", 3, 4)
    anterior.valor = 13
    s.p.objetos.append(anterior)
    saldo = s.j.dinero
    s.p.trucos.add("recoger_todo")
    antes = muerte_callejera(s)
    assert len(s.datos["botin_natural"]) == 3
    F.capturar_botin(s, antes)
    assert len(s.datos["botin_natural"]) == 3
    F.actualizar(s)
    assert s.j.dinero == saldo + 43
    assert s.j.mochila == [{"id": "reloj", "robado": False}]
    assert s.j.armas["pistola"] == {"cargador": 6, "reserva": 1}
    assert not s.p.objetos and anterior.recogido
    assert all(f["recogido"] for f in s.datos["botin_natural"])
    F.actualizar(s)
    assert s.j.dinero == saldo + 43
    assert s.j.armas["pistola"]["reserva"] == 1


def test_botin_natural_se_guarda_y_vuelve_al_mismo_mapa_y_posicion_de_adulto():
    s = sistema()
    F.iniciar(s)
    muerte_callejera(s)
    assert F.recoger(s) == 0  # El paseo familiar no teletransporta objetos ajenos.
    datos = json.loads(json.dumps(s.j.a_dict()))
    j = Jugador()
    j.de_dict(datos)
    otra = sistema(PartidaFamilia(j))
    F.actualizar(otra)
    assert len(otra.p.objetos) == 3
    assert all((o.x, o.y) == (777, 888) for o in otra.p.objetos)
    F.terminar(otra)
    pendientes = C.estado(otra.p)["botin_pendiente"]
    assert len(pendientes) == 3
    assert all(r["mapa"] == "ciudad" and r["lugar"] is None
               and (r["x"], r["y"]) == (777, 888) for r in pendientes.values())
    assert not otra.p.objetos
    otra.datos["fase"] = "adulta"
    C.soltar_pendientes(otra.p)
    assert len(otra.p.objetos) == 3
    assert all((o.x, o.y) == (777, 888) for o in otra.p.objetos)
    C.soltar_pendientes(otra.p)
    assert len(otra.p.objetos) == 3


def test_encarna_cumple_dieciocho_al_nacer_el_jugador_sin_duplicar_su_personaje():
    s = sistema()
    C.estado(s.p)["tiempo_edad"] = 500
    assert F.iniciar(s)
    assert F.edad_encarna(s) == 18
    assert s.datos["encarna_historia"]["marca_nacimiento"] == 500
    assert len(F._registros(s)) == 3
    assert not any("encarna" in r["id"].lower() for r in F._registros(s))
    assert not any("encarna" in str(c.get("id", "")).lower() for _, c, _ in C._registros(s.p))
    assert "Encarna" in F.resumen(s)


def test_la_edad_de_encarna_sigue_el_calendario_y_la_velocidad_no_la_inmortalidad(monkeypatch):
    s = sistema()
    C.cuerpo(s.p)["edad_dias"] = 0
    s.p.trucos.add("inmortal")
    s.p.cfg["velocidad_edad"] = 12
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    F.iniciar(s)
    for _ in range(2):
        s.p.dia += 365
        C.dia(s.p)
    assert C.edad(s.p) == 18
    assert F.edad_encarna(s) == 42
    assert all(C.edad(s.p, f["cuerpo"]) == 42 for f in familiares(s).values())
    s.p.cfg["velocidad_edad"] = .1
    s.p.dia += 365
    C.dia(s.p)
    assert F.edad_encarna(s) == pytest.approx(42.1)
    assert C.edad(s.p) == 18


def test_la_cronologia_de_encarna_se_guarda_y_sigue_despues_del_prologo(monkeypatch):
    s = sistema()
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    F.iniciar(s)
    s.p.dia += 365
    C.dia(s.p)
    guardado = json.loads(json.dumps(s.j.a_dict()))
    j = Jugador()
    j.de_dict(guardado)
    otra = sistema(PartidaFamilia(j))
    otra.p.dia = s.p.dia
    assert F.edad_encarna(otra) == 19
    otra.datos["fase"] = "adulta"
    otra.p.dia += 365
    C.dia(otra.p)
    assert F.edad_encarna(otra) == 20
    assert len(C.estado(otra.p)["familia"]) == 3


def test_la_marmota_no_adelanta_la_edad_escrita_de_encarna():
    s = sistema()
    F.iniciar(s)
    s.p.trucos.add("dia_marmota")
    s.p.dia += 10
    C.dia(s.p)
    assert F.edad_encarna(s) == 18
    assert all(C.edad(s.p, f["cuerpo"]) == 18 for f in familiares(s).values())
