"""Issues 154 y 155, con el juego entero conectado a un servidor de verdad: la matriz de versiones (juego nuevo con servidor
nuevo en básico y en rol completo, juego nuevo con un servidor anterior) y una partida en línea con dos juegos completos y
cinco robots de protocolo a la vez: uno honrado, uno tramposo, uno que repite liquidaciones, uno de las tragaperras y uno
de un juego anterior. Lo que se comprueba es lo que ve cada uno y lo que apunta el servidor."""
import time

import pytest

from juego import azar_comun, clientela, contenido, menus_contenido
from servidor import nucleo
from test_enlinea import Banco, dos, entrar, hasta  # noqa: F401  (dos es un fixture)
from test_servidor import Cli, mundo

TECHO = {"v": 1, "caps": list(contenido.CAPACIDADES), "techo": {c: "comun" for c in contenido.CAPACIDADES}}
ECO = {"economia": "si", "ganancia_hora": 0, "saldo_inicial": 100000}


def pasar(robot, segundos=1.0):
    fin = time.time() + segundos
    while time.time() < fin:
        robot.frames(2)
        time.sleep(0.01)


def esperar(robot, cond, segundos=8.0):
    fin = time.time() + segundos
    while time.time() < fin:
        robot.frames(2)
        if cond():
            return True
        time.sleep(0.01)
    return False


def saldo(banco, p):
    return banco.hacer(lambda: next(j.saldo for j in banco.srv.jugadores.values() if j.id == p.sv["id"]))


def un_negocio(p):
    return next(l for l in p.lugares.values() if l.tipo == "negocio")


@pytest.fixture
def servidor_rol(tmp_path):
    b = Banco(tmp_path, perfil_contenido="rol_completo", **ECO)
    yield b
    b.parar()


def test_juego_nuevo_con_servidor_nuevo_justifica_liquida_y_sigue_al_volver(robot, servidor_rol):
    b = servidor_rol
    p = entrar(robot, b, "Ana")
    sis = p.sis.contenido
    assert sis.activo() and contenido.nivel(p, "clientela") == "privado" and contenido.comun(p, "reglas")
    assert contenido.permite(p, "clientela") and contenido.permite(p, "robo_casas") and not contenido.permite(p, "heridas")
    assert "ampliado" in contenido.bienvenida(p)                              # la bienvenida lo dice
    textos = [o.texto for o in menus_contenido.opciones_info(p)]            # y el móvil, en Datos y reglas de este servidor
    assert textos[0].startswith("Contenido en línea: Ampliado") and len(textos) >= 1 + len(contenido.CAPACIDADES)
    assert any(t.startswith("Nunca en línea") for t in textos) and any("apagado" in t for t in textos)
    pasar(robot, 1.0)
    antes = int(p.j.dinero + p.j.banco)
    assert esperar(robot, lambda: saldo(b, p) == antes)
    texto = p.sis.clientela._noticia(un_negocio(p), "record")                  # una mecánica privada de verdad: un día récord
    assert "ingresan" in texto
    n = clientela.AJ.entero("record_bono")
    assert esperar(robot, lambda: saldo(b, p) == antes + n)
    pasar(robot, 1.5)
    assert int(p.j.dinero + p.j.banco) == antes + n                           # el servidor no se lo ha quitado
    p.j.banco += 777                                                          # dinero sin justificar: el servidor lo retira
    assert esperar(robot, lambda: int(p.j.dinero + p.j.banco) == antes + n)
    liq = sis.liquidar()
    assert liq is not None and liq["f"] == {"clientela": [n, 0, 1]}
    assert esperar(robot, lambda: not p.j.contenido.pend)
    filas = b.hacer(b.srv.alm.liquidaciones, None, 10)
    assert sum(f["aceptado"] for f in filas) == n and sum(f["recortado"] for f in filas) == 0      # la auditoría cuadra al céntimo
    seq = p.j.contenido.seq
    # se va (manda la última liquidación) y vuelve: lo privado sigue, y lo que quedó sin respuesta se vuelve a mandar
    p.j.contenido.pend = [dict(liq, id="perdida:1")]
    p.sv_salir()
    p.desconectar_online()
    p = entrar(robot, b, "Ana")
    assert p.j.contenido.seq >= seq + 1
    assert esperar(robot, lambda: not p.j.contenido.pend)                     # la perdida, firmada otra vez, ya contestada
    assert b.hacer(b.srv.contenido_resumen)["liquidaciones"] >= 3
    p.sv_salir()
    p.desconectar_online()


def test_juego_nuevo_con_servidor_basico_no_enciende_nada(robot, tmp_path):
    b = Banco(tmp_path, **ECO)
    try:
        p = entrar(robot, b, "Ana")
        assert contenido.sabe(p) and contenido.perfil(p)["nivel"] == "basico"
        assert not any(contenido.permite(p, s) for s in contenido.SISTEMAS)
        assert "apagado" in contenido.motivo(p, "negocios_mas")
        p.sv_salir()
        p.desconectar_online()
    finally:
        b.parar()


def test_juego_nuevo_con_un_servidor_anterior_no_manda_nada_nuevo(robot, tmp_path, monkeypatch):
    monkeypatch.setattr(nucleo, "FUNCIONES", tuple(f for f in nucleo.FUNCIONES if f != "contenido"))
    monkeypatch.setattr(nucleo.Servidor, "contenido_ok", lambda self, j: {})
    monkeypatch.setattr(nucleo.Servidor, "contenido_hola", lambda self, j, m: setattr(j, "cn", None))
    b = Banco(tmp_path, perfil_contenido="rol_completo", **ECO)
    try:
        p = entrar(robot, b, "Ana")
        enviado = []
        real = p.red.enviar
        p.red.enviar = lambda m: (enviado.append(m.get("t")), real(m))[1]
        assert not contenido.sabe(p) and not p.sis.contenido.activo()
        assert not any(contenido.permite(p, s) for s in contenido.SISTEMAS)
        assert "versión anterior" in contenido.motivo(p, "clientela")
        p.sis.clientela._noticia(un_negocio(p), "record")
        assert p.sis.contenido.liquidar() is None
        pasar(robot, 1.0)
        assert "cn" not in enviado and "liq" not in enviado
        p.sv_salir()
        p.desconectar_online()
        assert "cn" not in enviado and "liq" not in enviado
    finally:
        b.parar()


# ------------------------------------------------------------------ la partida con varios jugadores y robots
class Robot:
    """Un robot de protocolo con su papel."""

    def __init__(self, banco, nombre, sabe=True):
        hola = {"sabe": ["contenido"], "cn": TECHO} if sabe else {}
        self.c = Cli(banco, nombre, **hola)
        self.banco, self.nombre = banco, nombre
        self.c.estado(di=1000)

    def reto(self):
        return self.banco.hacer(lambda: self.banco.srv.jugadores[self.c.id].reto)

    def liq(self, ident, f):
        from juego.contenido_red import firma_liq
        m = {"t": "liq", "id": ident, "h": [1, 9], "f": f, "o": {}, "r": {}, "ins": None, "sh": "0", "fin": 0}
        m["mac"] = firma_liq(self.reto(), m)
        self.c.enviar(m)
        return self.c.leer("cn", filtro=lambda x: x.get("que") in ("liq_ok", "liq_no") and x.get("id") == ident)

    def saldo(self):
        return self.banco.hacer(lambda: self.banco.srv.jugadores[self.c.id].saldo)


def test_una_partida_en_linea_con_dos_juegos_y_cinco_robots(dos, servidor_rol):
    b = servidor_rol
    a, bb = dos
    pa = entrar(a, b, "Ana")
    pb = entrar(bb, b, "Berta")
    honrado, tramposo, repite = Robot(b, "Honrado"), Robot(b, "Tramposo"), Robot(b, "Repite")
    suerte, viejo = Robot(b, "Suerte"), Robot(b, "Viejo", sabe=False)
    time.sleep(0.3)
    # el honrado: justifica y liquida lo que ha justificado
    honrado.c.enviar({"t": "cn", "que": "ing", "f": "oficios", "n": 600})
    honrado.c.estado(di=1600)
    assert honrado.liq("h:1", {"oficios": [600, 0, 1]})["acep"] == {"oficios": 600}
    # el tramposo: diez veces el techo cada hora, hasta que se le marca
    techo = b.hacer(b.srv.cn_techo_hora, "negocios")
    marcas = [tramposo.liq("t:%d" % k, {"negocios": [techo * 10, 0, 1]})["marca"] for k in range(3)]
    assert marcas[-1] == 1
    # el que repite la misma liquidación: se cuenta una vez
    assert repite.liq("r:1", {}) == repite.liq("r:1", {})
    # el de las tragaperras: un premio que el servidor ha repetido
    suerte.c.enviar({"t": "cn", "que": "azar", "m": "rueda"})
    s = suerte.c.leer("cn", filtro=lambda x: x.get("que") == "azar")
    maq = mundo()["techos"]["tragaperras"]["maquinas"]["rueda"]
    ap = maq["apuestas"][0]
    idx = next(i for i in range(500) if azar_comun.tirada(s["semilla"], i, maq, ap)["paga"] > ap)
    paga = azar_comun.tirada(s["semilla"], idx, maq, ap)["paga"]
    suerte.c.estado(di=1000 - ap)
    time.sleep(0.2)
    suerte.c.enviar({"t": "cn", "que": "ing", "f": "tragaperras", "n": paga, "m": "rueda", "a": ap, "l": 1, "az": [s["sid"], idx, None]})
    suerte.c.estado(di=1000 - ap + paga)
    # el de un juego anterior: lo que manda de esto no cuenta
    viejo.c.enviar({"t": "cn", "que": "ing", "f": "negocios", "n": 5000})
    viejo.c.estado(di=6000)
    # los dos juegos: una escena privada en grupo, que el servidor reparte, y nadie más la ve
    pa.red.enviar({"t": "grupo_invitar", "a": pb.sv["id"]})
    assert hasta(lambda: pb.sv.get("inv_grupo") is not None, a, bb)
    pb.red.enviar({"t": "grupo_resp", "si": 1})
    assert hasta(lambda: pa.sv.get("grupo") is not None and pb.sv.get("grupo") is not None, a, bb)
    x, y = pa.pos()
    pb.teletransportar(x + 2, y)
    assert hasta(lambda: pa.remotos and next(iter(pa.remotos.values())).dist(x, y) < 6, a, bb)
    assert pa.sis.contenido.instancia_abrir("robo_casa", "barrio", [pb.sv["id"]])
    assert hasta(lambda: pa.j.contenido.ins and pb.j.contenido.ins, a, bb)
    assert honrado.c.nada("cn")
    dinero_a, dinero_b = pa.j.dinero, pb.j.dinero
    parte = pa.sis.contenido.instancia_cerrar(3000, 2.0)
    assert parte == 1500
    pa.j.dinero += parte
    assert hasta(lambda: pb.j.dinero == dinero_b + 1500 and pb.j.contenido.ins is None, a, bb)
    pasar(a, 1.0)
    pasar(bb, 1.0)
    assert pa.j.dinero == dinero_a + 1500 and pb.j.dinero == dinero_b + 1500          # el servidor no se lo ha retirado
    time.sleep(0.3)
    assert honrado.saldo() == 1600 and suerte.saldo() == 1000 - ap + paga and viejo.saldo() == 1000
    tel = b.hacer(b.srv.contenido_resumen)
    assert tel["marcas"] == 1 and tel["duplicadas"] == 1 and tel["azar_ok"] == 1 and tel["instancias"] == 1
    for p in (pa, pb):
        p.sv_salir()
        p.desconectar_online()
