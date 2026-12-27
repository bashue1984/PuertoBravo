"""Las muestras locales de Frente Sonoro funcionan con el mezclador de Puerto Bravo."""
from juego import audio_frente as AF, minas_persistentes
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def test_equipo_fs_tiene_audio_y_tomas_en_el_mezclador(app):
    claves = set()
    for ident in AF.ARMAS:
        ficha = {}
        AF.aplicar(ficha, ident)
        assert ficha["sonido"].startswith("fs_")
        claves.update(ficha.values())
    for ident in AF.MOTORES:
        ficha = {}
        AF.aplicar(ficha, ident, vehiculo=True)
        assert ficha["motor"].startswith("fs_")
        claves.update(ficha.values())
    assert "fs_sirena_stuka" in claves
    for clave in claves:
        assert app.mez.sonidos[clave].any(), clave
        for toma in app.mez.tomas.get(clave, ()):
            if isinstance(toma, tuple):
                assert app.mez.datos_tomas[toma].any(), toma
    assert len(app.mez.tomas["fs_disparo_ak47"]) >= 2
    canal = app.mez.sonar("fs_motor_tanque", bucle=True)
    assert not canal.fin and app.mez.render(1024).any()
    canal.parar()


def test_garand_se_oye_al_disparar_acabar_y_recargar(robot, monkeypatch):
    p = _partida(robot, False)
    p.dar_arma("fs_m1_garand", 10)
    p.j.arma = "fs_m1_garand"
    p.j.armas["fs_m1_garand"].update(cargador=1, reserva=5)
    oidos = []
    sonar = p.son

    def registrar(clave, *args, **kw):
        canal = sonar(clave, *args, **kw)
        if clave.startswith("fs_") and not canal.fin:
            oidos.append(clave)
        return canal

    monkeypatch.setattr(p, "son", registrar)
    p.atacar()
    p.recargar()
    assert oidos == ["fs_disparo_garand", "fs_garand_ping", "fs_recarga_garand"]


def test_mina_conserva_su_sonido_tras_guardar_y_cambiar_de_arma(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "minas")
    p.dar_arma("fs_mina", 4)
    p.j.arma = "fs_mina"
    x, y = p.pos()
    oidos = []
    sonar = p.son

    def registrar(clave, *args, **kw):
        canal = sonar(clave, *args, **kw)
        if clave.startswith("fs_") and not canal.fin:
            oidos.append(clave)
        return canal

    monkeypatch.setattr(p, "son", registrar)
    p.atacar()
    p.j.arma = "punos"
    minas_persistentes.load(p, minas_persistentes.dump(p))
    p.j.x, p.j.y = x + 100, y + 100
    minas_persistentes.begin(p)
    minas_persistentes.step(p, 1.1)
    p.personas.append(Persona("civil", x + .2, y, "Contacto"))
    for _ in range(8):
        minas_persistentes.begin(p)
        minas_persistentes.step(p, .1)
    assert oidos == ["fs_mina_colocar", "fs_explosion_mina"]
