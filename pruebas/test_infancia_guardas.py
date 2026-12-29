"""La infancia y su transición no admiten acciones del mundo adulto por llamadas directas."""
from types import MethodType, SimpleNamespace

import pytest

from juego import calle, ciclo_vida, combate, misiones, policia_golpes
from juego.comida_peligrosa import ComidaPeligrosa
from juego.entidades import Jugador
from juego.heridas import Heridas
from juego.proteccion_piezas import Proteccion
from juego.salud_social import SaludSocial
from juego.suenos_noche import SuenosNoche
from juego.rutinas_vehiculos import RutinasVehiculos


def _contexto_local(p):
    p.app = SimpleNamespace(partida=p, enlace=None)
    p.online_activo = lambda: False
    p.es_anfitrion = lambda: False
    p.truco = lambda _: False
    p.cfg = {"invulnerable": False, "vida_realista": False, "proteccion_modo": "sencilla",
             "heridas_zonas": False, "hemorragia": "no"}
    p.sis = SimpleNamespace(rutinas_vehiculos=RutinasVehiculos(p), salud_social=SaludSocial(p), heridas=Heridas(p),
                            suenos_noche=SuenosNoche(p), comida_peligrosa=ComidaPeligrosa(p), proteccion=Proteccion(p))
    return p


def _partida(fase):
    j = Jugador()
    j.salud, j.t_ataque = 100, 0
    if fase is not None:
        j.infancia.datos = {"fase": fase}
    return _contexto_local(SimpleNamespace(j=j, en_servidor=False))


# Se invocan tanto las entradas efectivas de la policía como las implementaciones
# base: una devolución tardía no debe saltarse la frontera por otro camino.
ACCIONES = [
    (policia_golpes.PoliciaGolpes.atacar, ()),
    (combate.Combate.atacar, ()),
    (policia_golpes.PoliciaGolpes._estallar, ({"jugador": True, "x": 0, "y": 0, "radio": 8, "dano": 50},)),
    (combate.Combate._estallar, ({"jugador": True, "x": 0, "y": 0, "radio": 8, "dano": 50},)),
    (policia_golpes.PoliciaGolpes.danar_persona, (object(), 50)),
    (combate.Combate.danar_persona, (object(), 50)),
    (combate.Combate.danar_jugador, (50, "disparo")),
    (combate.Combate.danar_vehiculo, (object(), 50)),
    (policia_golpes.PoliciaGolpes.morir, ()),
    (combate.Combate.morir, ()),
    (policia_golpes.PoliciaGolpes.detener, ()),
    (combate.Combate.detener, ()),
]


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
@pytest.mark.parametrize("accion,args", ACCIONES, ids=[
    "ataque_efectivo", "ataque_base", "explosion_efectiva", "explosion_base",
    "dano_persona_efectivo", "dano_persona_base", "dano_jugador", "dano_vehiculo",
    "muerte_efectiva", "muerte_base", "arresto_efectivo", "arresto_base",
])
def test_las_acciones_adultas_no_tocan_el_mundo(fase, accion, args):
    p = _partida(fase)
    assert not p.sis.comida_peligrosa.dano_pendiente(p.j)
    assert accion(p, *args) is None
    assert p.j.salud == 100
    assert p.j.t_ataque == 0


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_no_hay_misiones_ni_inicio_directo_durante_la_infancia(fase):
    p = _partida(fase)
    assert misiones.Misiones.misiones_disponibles(p) == []
    assert misiones.Misiones.iniciar_mision(p, {"id": "historia"}) is False
    assert "mision" not in vars(p)


@pytest.mark.parametrize("fase", [None, "adulto"])
def test_las_misiones_adultas_siguen_disponibles(fase):
    p = _partida(fase)
    m = {"id": "historia", "titulo": "La historia", "lugar": "bar"}
    p.datos = {"misiones": [m]}
    p.completadas = []
    p.cfg = {"adultos": False}
    p.lugares = {"bar": object()}
    p.cumple_decision = lambda _: True
    p.cumple_vida = lambda _: True
    assert misiones.Misiones.misiones_disponibles(p) == [m]


@pytest.mark.parametrize("fase", [None, "adulto"])
def test_el_inicio_adulto_conserva_el_estado_de_mision(fase, monkeypatch):
    p = _partida(fase)
    m = {"id": "historia", "titulo": "La historia"}
    llamadas = []
    p.trabajo = None
    p.guerra_retirada = lambda _: None
    p.cancelar_gps = lambda: None
    p.j.a_dict = lambda: {"salud": p.j.salud}
    p.reloj, p.dia = 540, 12
    p.app.son = lambda _: None
    p.decir = lambda *_: None
    p._llevar_al_tutorial = lambda _: None
    p.entrar_arena = lambda _: None
    p._siguiente_paso = lambda: llamadas.append("paso")
    monkeypatch.setattr(misiones.guerras_persistentes, "activo", lambda _: False)
    monkeypatch.setattr(misiones.vozgen, "al_jugar", lambda *_: None)

    misiones.Misiones.iniciar_mision(p, m)

    assert p.mision["def"] is m
    assert p.mision["copia"] == {"salud": 100}
    assert p.mision["dia"] == 12
    assert llamadas == ["paso"]


@pytest.mark.parametrize("fase", [None, "adulto"])
def test_el_dano_adulto_sigue_reduciendo_la_salud(fase, monkeypatch):
    p = _partida(fase)
    p.j.blindaje = 0
    p.cfg["invulnerable"] = False
    p.transicion = False
    p.truco = lambda _: False
    p.dificultad = lambda: 1
    p.nivel = lambda _: 0
    p.mod_dano = lambda: 1
    p.sis.habilidades = SimpleNamespace(extra=lambda _: 0)
    p.app.vibrar = lambda *_: None
    sonidos = []
    p.son = lambda nombre, **_: sonidos.append(nombre)
    p.decir = lambda *_: None
    monkeypatch.setattr(combate.trucos_contacto, "protegido", lambda *_: False)
    monkeypatch.setattr(combate.vehiculos_delincuentes, "dano_jugador", lambda *_: None)

    combate.Combate.danar_jugador(p, 10, "disparo")

    assert p.j.salud == 90
    assert sonidos == ["dolor"]


class _Continuacion:
    def atacar(self):
        self.llamadas.append("ataque")


class _PartidaPolicial(policia_golpes.PoliciaGolpes, _Continuacion):
    def __init__(self, fase):
        self.j = _partida(fase).j
        self.en_servidor = False
        _contexto_local(self)
        self.objetivo = None
        self.llamadas = []

    def pd_en_golpe(self):
        return False


@pytest.mark.parametrize("fase", [None, "adulto"])
def test_la_policia_delega_el_ataque_adulto(fase, monkeypatch):
    p = _PartidaPolicial(fase)
    monkeypatch.setattr(policia_golpes.defensa_propia, "legitima", lambda *_: False)
    p.atacar()
    assert p.llamadas == ["ataque"]


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_el_dano_natural_de_npc_sigue_su_ruta_real(fase, monkeypatch):
    p = _partida(fase)
    q = SimpleNamespace(muerto=False, salud=20, tono=1, x=0, y=0, nombre="Familiar")
    p.herir_por_otro = MethodType(calle.Calle.herir_por_otro, p)
    p.t, p.objetivo = 10, None
    p.voz_persona = p.son = p.decir = lambda *_, **__: None
    p.aviso_ambulancia = lambda *_: None
    bajas = []
    monkeypatch.setattr(calle.necesidades_npc, "oculto", lambda *_: False)
    monkeypatch.setattr(calle.necesidades_npc, "salud_referencia", lambda *_: None)
    monkeypatch.setattr(calle.justicia_npc, "legal", lambda *_: True)
    monkeypatch.setattr(calle.justicia_npc, "testigo_actual", lambda *_: None)
    monkeypatch.setattr(calle.justicia_npc, "observado", lambda *_: None)
    monkeypatch.setattr(calle.trucos_robo, "activo", lambda *_: False)
    monkeypatch.setattr(calle.causas_combate, "baja", lambda _, victima, jugador, autor: bajas.append((victima, jugador, autor)))
    monkeypatch.setattr(calle.trucos_policia, "baja", lambda *_: None)
    monkeypatch.setattr(calle.trucos_conflictos, "baja", lambda *_: None)

    ciclo_vida._dano_natural(p, q, 25)

    assert q.salud == -5
    assert q.muerto is True
    assert bajas == [(q, False, None)]
    assert p.j.salud == 100
    assert "_rn_lesion_en_curso" not in vars(p)


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_el_contexto_de_otro_npc_no_se_bloquea(fase, monkeypatch):
    p = _partida(fase)
    p._cm_autor_npc = object()
    q = SimpleNamespace(muerto=False)
    llamadas = []
    monkeypatch.setattr(combate.NN, "oculto", lambda *_: False)
    def protegido(*_):
        llamadas.append("dano")
        return True
    monkeypatch.setattr(combate.trucos_contacto, "protegido", protegido)
    combate.Combate.danar_persona(p, q, 5)
    assert llamadas == ["dano"]


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_los_vehiculos_con_causa_ajena_conservan_su_ruta(fase, monkeypatch):
    p = _partida(fase)
    v = SimpleNamespace(ardiendo=0)
    llamadas = []
    def protegido(*_):
        llamadas.append("vehiculo")
        return True
    monkeypatch.setattr(combate.trucos_contacto, "protegido", protegido)
    combate.Combate.danar_vehiculo(p, v, 5, responsable=False)
    assert llamadas == ["vehiculo"]
