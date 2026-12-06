"""Lo que un juego trucado podía sacar del servidor diciéndolo sin más (issue 117): dinero de misiones y encargos, salud
infinita, teletransportes, armas que no lleva, quitarse la búsqueda, regalos sin fin, los coches aparcados de los demás
con el combate quitado, mensajes enormes y la recompensa por la cabeza de un compañero.

Cada prueba habla con un servidor de verdad por la red (el banco de test_servidor.py) y falla sin el arreglo.
"""
import time

from servidor import seguridad
from test_servidor import Banco, Cli, banco, lejos_de_todo, mundo      # noqa: F401  (banco es una fixture)


class SiempreAcierta:
    """El azar del servidor, sin azar: cada disparo llega y hace su daño de siempre."""

    def random(self):
        return 0.0

    def uniform(self, a, b):
        return 1.0

    def choice(self, xs):
        return xs[0]


def hasta(banco, cond, segundos=4.0):
    fin = time.time() + segundos
    while time.time() < fin:
        if banco.hacer(cond):
            return True
        time.sleep(0.03)
    return False


def _j(banco, c):
    return banco.srv.jugadores[c.id]


def _sin_margen(banco, j):
    banco.hacer(lambda: (setattr(j, "margen", 0.0), setattr(j, "t_margen", time.monotonic()), setattr(j, "t_saldo", 0.0)))


# ================================================================ dinero (A3)
def test_a3a_las_misiones_de_la_historia_no_se_cobran_todas_de_golpe(tmp_path):
    banco = Banco(tmp_path, economia="si", ganancia_hora=3600, saldo_inicial=1000)
    try:
        a = Cli(banco, "Ana", sabe=["topes", "encargos"])
        a.estado(di=1000, ba=0)
        time.sleep(0.2)
        ja = _j(banco, a)
        misiones = [k for k, v in mundo()["misiones"].items() if not v["repetible"] and v["dinero"] > 0][:8]
        primera = mundo()["misiones"][misiones[0]]["dinero"]
        _sin_margen(banco, ja)
        a.enviar({"t": "mision_ok", "id": misiones[0]})
        a.estado(di=1000 + primera, ba=0)
        time.sleep(0.3)
        assert ja.saldo == 1000 + primera and a.nada("saldo", 0.3)          # la primera, como siempre
        # todas las demás de golpe, nada más acabar la primera: ninguna misión se juega en un instante
        di = 1000 + primera
        resto = sum(mundo()["misiones"][m]["dinero"] for m in misiones[1:])
        _sin_margen(banco, ja)
        for m in misiones[1:]:
            a.enviar({"t": "mision_ok", "id": m})
        a.estado(di=di + resto, ba=0)
        q = a.leer("saldo")
        assert q["quita"] >= resto - 5 and ja.saldo <= di + 5
        assert any("demasiado deprisa" in l for l in banco.lineas)
        # y lo reconocido no se queda a cuenta para justificar otro dinero más tarde
        a.estado(di=di, ba=0)
        assert not banco.hacer(lambda: ja.credito)
    finally:
        banco.parar()


def test_a3b_quien_ayuda_cobra_una_vez_por_mision_lo_lleve_quien_lo_lleve(banco):
    ana, blas, ciro = Cli(banco, "Ana"), Cli(banco, "Blas"), Cli(banco, "Ciro")
    for c in (ana, blas, ciro):
        c.estado()
    dinero = mundo()["misiones"]["m04"]["dinero"]
    for lider in (ana, ciro):
        lider.enviar({"t": "grupo_invitar", "a": blas.id, "mision": "Morosos"})
        blas.leer("grupo_invita")
        blas.enviar({"t": "grupo_resp", "si": True})
        blas.leer("grupo", filtro=lambda m: m["lider"] == lider.id)
        lider.enviar({"t": "mision_hecha", "id": "m04"})
        if lider is ana:
            assert blas.leer("paga_mision")["n"] == dinero // 2
        else:                                                   # con otro que la lleva, la misma misión no se cobra otra vez
            assert "Ya cobraste" in blas.leer("aviso", filtro=lambda m: "cobraste" in m["texto"])["texto"]
            assert blas.nada("paga_mision", 0.3)
        blas.enviar({"t": "grupo_salir"})
        blas.leer("grupo", filtro=lambda m: m["lider"] is None)


def test_a3c_los_encargos_repetibles_tienen_un_tope_de_euros_por_hora_entre_todos(tmp_path):
    banco = Banco(tmp_path, economia="si", ganancia_hora=3600, saldo_inicial=500, encargos_euros_hora=5000)
    try:
        a = Cli(banco, "Ana", sabe=["topes", "encargos"])
        a.estado(di=500, ba=0)
        time.sleep(0.2)
        ja = _j(banco, a)
        _sin_margen(banco, ja)
        a.enviar({"t": "mision_ok", "id": "contrato", "encargo": 1, "n": 4000})
        a.estado(di=4500, ba=0)
        time.sleep(0.3)
        assert ja.saldo == 4500 and a.nada("saldo", 0.3)
        # otro tipo, que va por su cuenta en el número por hora, ya no cabe entero en los euros por hora
        _sin_margen(banco, ja)
        a.enviar({"t": "mision_ok", "id": "boxeo", "encargo": 1, "n": 3000})
        a.estado(di=7500, ba=0)
        q = a.leer("saldo")
        assert q["aceptado"] == 1000 and q["quita"] == 2000
        # y se cuenta también tras un reinicio (B5c, issue 120): los encargos de la última hora se guardan
        a.estado(di=5500, ba=0)
        a.enviar({"t": "guardar", "p": {"jugador": {"dinero": 5500}}, "ya": True})
        a.leer("guardado")
    finally:
        banco.parar()
    banco = Banco(tmp_path, economia="si", ganancia_hora=3600, saldo_inicial=500, encargos_euros_hora=5000)
    try:
        a = Cli(banco, "Ana", semilla=a.semilla, sabe=["topes", "encargos"])
        a.estado(di=5500, ba=0)
        time.sleep(0.2)
        ja = _j(banco, a)
        _sin_margen(banco, ja)
        a.enviar({"t": "mision_ok", "id": "atraco_local", "encargo": 1, "n": 2000})
        a.estado(di=7500, ba=0)
        assert a.leer("saldo")["quita"] == 2000
    finally:
        banco.parar()


# ================================================================ combate (A4)
def test_a4a_quien_dice_que_tiene_la_salud_entera_tambien_cae(tmp_path):
    banco = Banco(tmp_path)
    try:
        x, y = lejos_de_todo()
        a, b = Cli(banco, "Ana"), Cli(banco, "Inmortal")
        a.estado(x=x, y=y, ar="fusil")
        b.estado(x=x + 5, y=y, sa=100, bl=0, bq=0)
        time.sleep(0.2)
        banco.hacer(lambda: setattr(banco.srv, "rng", SiempreAcierta()))
        fin = time.time() + 12
        cayo = None
        while time.time() < fin and cayo is None:
            a.enviar({"t": "ataque", "a": b.id, "arma": "fusil"})
            b.estado(x=x + 5, y=y, sa=100, bl=0, bq=0)            # su juego trucado no se da por herido nunca
            a.estado(x=x, y=y, ar="fusil")
            time.sleep(0.1)
            try:
                cayo = a.leer("baja", espera=0.01)
            except AssertionError:
                pass
        assert cayo is not None and cayo["a"] == b.id
        assert b.leer("caes")["por"] == a.id
        assert any("lo dice el servidor" in l for l in banco.lineas)
    finally:
        banco.parar()


def test_a4a_en_plena_pelea_la_salud_solo_sube_curandose_de_verdad(banco):
    x, y = lejos_de_todo()
    a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
    a.estado(x=x, y=y, ar="pistola")
    b.estado(x=x + 5, y=y, sa=40, bl=0, bq=2)
    time.sleep(0.2)
    jb = _j(banco, b)
    a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})
    assert hasta(banco, lambda: bool(jb.golpeado))
    b.estado(x=x + 5, y=y, sa=100, bl=0, bq=2)                 # sin gastar nada, de 40 a 100: no
    time.sleep(0.3)
    assert banco.hacer(lambda: jb.salud) < 45
    b.estado(x=x + 5, y=y, sa=100, bl=0, bq=1)                 # con un botiquín, sí
    assert hasta(banco, lambda: jb.salud >= 100)
    b.estado(x=x + 5, y=y, sa=100, bl=150, bq=9)               # y ni el chaleco ni los botiquines crecen en plena pelea
    time.sleep(0.3)
    assert banco.hacer(lambda: (jb.blindaje, jb.botiquines)) == (0.0, 1)


def test_a4a_en_plena_pelea_nadie_persigue_a_otro_a_saltos(banco):
    x, y = lejos_de_todo()
    a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
    a.estado(x=x, y=y, ar="pistola")
    b.estado(x=x + 5, y=y)
    time.sleep(0.3)
    banco.hacer(lambda: setattr(banco.srv, "rng", SiempreAcierta()))
    a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})     # empieza la pelea
    a.leer("impacto")
    b.leer("herido")
    b.estado(x=x + 5, y=y + 500)                                # Berta se va lejos (en coche, corriendo...)
    time.sleep(0.6)
    a.estado(x=x + 5, y=y + 504, ar="pistola")                  # y Ana aparece a su lado de golpe
    time.sleep(0.1)
    a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})
    assert "de golpe" in a.leer("fallo")["motivo"] and b.nada("herido", 0.2)
    assert banco.hacer(lambda: _j(banco, a).y) == y + 504       # pero está donde dice: todos le ven en el mismo sitio
    assert any("aparece de golpe" in l for l in banco.lineas)
    time.sleep(seguridad.SALTO_SEG + 0.2)                       # pasado un momento, sí
    a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})
    assert a.leer("impacto")["a"] == b.id
    # fuera de una pelea (un taxi, el hospital), aparecer lejos no frena a nadie, y cambiar de localidad no cuenta
    c = Cli(banco, "Ciro")
    c.estado(x=x, y=y + 300)
    time.sleep(0.2)
    c.estado(x=x + 7, y=y + 504)
    time.sleep(0.1)
    assert not banco.hacer(lambda: banco.srv.seg_recien_llegado(_j(banco, c)))


def test_a4b_no_se_dispara_con_un_arma_que_no_se_lleva(banco):
    x, y = lejos_de_todo()
    a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
    a.estado(x=x, y=y, ar="punos")
    b.estado(x=x + 30, y=y)
    time.sleep(0.3)
    banco.hacer(lambda: setattr(banco.srv, "rng", SiempreAcierta()))
    a.enviar({"t": "ataque", "a": b.id, "arma": "rifle"})       # con los puños en la mano, a treinta metros
    assert a.leer("fallo").get("lejos") and b.nada("herido", 0.3)
    a.estado(x=x, y=y, ar="rifle")                              # con el rifle, sí (cuando le toca, por su cadencia)
    time.sleep(1.3)
    a.enviar({"t": "ataque", "a": b.id, "arma": "rifle"})
    assert a.leer("impacto")["a"] == b.id


def test_a4b_quitarse_la_busqueda_y_dar_cosas_van_con_limite(tmp_path):
    banco = Banco(tmp_path, policia="si")
    try:
        x, y = lejos_de_todo()
        a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
        a.estado(x=x, y=y)
        b.estado(x=x + 3, y=y)
        time.sleep(0.3)
        ja = _j(banco, a)
        limpiezas = 0
        for _ in range(6):
            a.enviar({"t": "delito", "n": 10})
            assert hasta(banco, lambda: ja.puntos > 0)
            a.enviar({"t": "busqueda", "nivel": 0})
            time.sleep(0.2)
            limpiezas += banco.hacer(lambda: ja.puntos) == 0
        assert limpiezas == seguridad.POR_MINUTO["busqueda_fin"] and banco.hacer(lambda: ja.puntos) > 0
        assert any("busqueda_fin" in l for l in banco.lineas)
        for _ in range(30):
            a.enviar({"t": "dar", "a": b.id, "clase": "balas", "id": "pistola", "n": 999})
        a.enviar({"t": "ping"})
        a.leer("pong")
        time.sleep(0.3)
        recibidos = 0
        while True:
            try:
                b.leer("recibe", espera=0.2)
                recibidos += 1
            except AssertionError:
                break
        assert recibidos == seguridad.POR_MINUTO["dar"]
        assert "demasiadas cosas" in a.leer("aviso", filtro=lambda m: "demasiadas" in m["texto"])["texto"]
        assert any("Ana da a Berta: 999 de pistola" in l for l in banco.lineas)
    finally:
        banco.parar()


def test_a6a_con_pvp_en_no_los_coches_aparcados_de_otros_no_se_roban_ni_se_rompen(tmp_path):
    banco = Banco(tmp_path, pvp="no")
    try:
        x, y = lejos_de_todo()
        a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
        a.estado(x=x, y=y)
        b.estado(x=x + 4, y=y)
        time.sleep(0.2)
        a.enviar({"t": "veh_tomar", "modelo": "utilitario", "ref": 1})
        vid = a.leer("veh_tuyo")["id"]
        a.enviar({"t": "veh_dejar", "id": vid})
        time.sleep(0.3)
        b.enviar({"t": "veh_subir", "id": vid})
        assert "no se roba" in b.leer("veh_no")["motivo"]
        for _ in range(5):
            b.enviar({"t": "veh_dano", "id": vid, "n": 500})
        time.sleep(0.3)
        assert banco.hacer(lambda: vid in banco.srv.vehiculos and banco.srv.vehiculos[vid]["salud"] > 0 and banco.srv.vehiculos[vid]["dueno"] == a.ok["cuenta"])
    finally:
        banco.parar()


def test_a6a_un_coche_aparcado_no_se_rompe_desde_la_otra_punta_del_mapa(banco):
    x, y = lejos_de_todo()
    a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
    a.estado(x=x, y=y)
    b.estado(x=x, y=y + 400)
    time.sleep(0.2)
    a.enviar({"t": "veh_tomar", "modelo": "utilitario", "ref": 1})
    vid = a.leer("veh_tuyo")["id"]
    a.enviar({"t": "veh_dejar", "id": vid})
    time.sleep(0.3)
    salud = banco.hacer(lambda: banco.srv.vehiculos[vid]["salud"])
    b.enviar({"t": "veh_dano", "id": vid, "n": 50})
    time.sleep(0.3)
    assert banco.hacer(lambda: banco.srv.vehiculos[vid]["salud"]) == salud
    for _ in range(30):                                         # se acerca, y entonces sí
        b.estado(x=x, y=y + 20)
        time.sleep(0.1)
    b.enviar({"t": "veh_dano", "id": vid, "n": 50})
    assert hasta(banco, lambda: banco.srv.vehiculos[vid]["salud"] == salud - 50, 15)


def test_a6b_un_mensaje_enorme_no_se_atiende_y_se_dice(banco):
    a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
    a.estado()
    b.estado()
    a.enviar({"t": "chat", "texto": "hola " + "x" * 30000})     # el chat corta a 300, pero el mensaje ocupa 30 KB
    assert b.nada("chat", 0.5) and any("ocupa" in l and "chat" in l for l in banco.lineas)
    a.enviar({"t": "guardar", "p": {"jugador": {"dinero": 5}, "relleno": "x" * 30000}, "ya": True})
    assert a.leer("guardado")                                   # el guardado sí puede ocupar mucho
    # uno que no cabe ni en una línea: se le dice por qué se le corta, y queda en el registro
    a.s.sendall(b'{"t": "chat", "texto": "' + b"x" * (700 * 1024) + b'"}\n')
    assert "demasiado grande" in a.leer("expulsado", espera=10)["motivo"]
    assert any("se le desconecta" in l for l in banco.lineas)


def test_a6c_dos_que_se_turnan_para_tumbarse_no_sacan_la_recompensa(tmp_path):
    banco = Banco(tmp_path, botin=0, recompensa=1000)
    try:
        x, y = lejos_de_todo()
        a, b = Cli(banco, "Ana"), Cli(banco, "Berta")
        a.estado(x=x, y=y, ar="pistola")
        b.estado(x=x + 5, y=y, ar="pistola")
        time.sleep(0.3)
        # Ana tumba a Berta, que no le había hecho nada: a Ana le ponen precio
        a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})
        time.sleep(0.2)
        b.enviar({"t": "caido", "por": a.id})
        assert a.leer("buscado")["recompensa"] == 1000
        assert a.leer("baja")["botin"] == 0
        # Berta se la cobra: el precio se lo puso ella al caer, así que no cobra nada
        time.sleep(0.5)
        b.enviar({"t": "ataque", "a": a.id, "arma": "pistola"})
        time.sleep(0.2)
        a.enviar({"t": "caido", "por": b.id})
        assert b.leer("baja")["botin"] == 0
        assert banco.hacer(lambda: banco.srv._recompensa(_j(banco, a))) == 0        # y la recompensa se va igual
        # y volver a tumbarla el mismo día no sube otra vez el precio de Ana
        time.sleep(0.5)
        banco.hacer(lambda: [q.golpeado.clear() or q.agredio.clear() for q in banco.srv.jugadores.values()])
        a.enviar({"t": "ataque", "a": b.id, "arma": "pistola"})
        time.sleep(0.2)
        b.enviar({"t": "caido", "por": a.id})
        a.leer("baja")
        assert a.nada("buscado", 0.5) and banco.hacer(lambda: banco.srv._recompensa(_j(banco, a))) == 0
    finally:
        banco.parar()
