"""El índice de una actualización no conserva cuerpos de otra partida o de una vida anterior."""
import pytest

from juego import ciclo_vida as C, nucleo_estado as NE, nucleo_espiritu as NS
from pruebas.test_nucleo_leal import partida, miembro, persona


class _Plantilla(dict):
    """Cuenta recorridos completos sin depender de la velocidad de la máquina."""
    vueltas = 0

    def items(self):
        self.vueltas += 1
        return super().items()

    def __iter__(self):
        self.vueltas += 1
        return super().__iter__()


def test_ciento_veinte_ausentes_comparten_busqueda_durante_actualizar(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 200
    for i in range(120):
        q = miembro(p, nombre=f"Ángel {i}")
        p.personas.remove(q)
    filas = _Plantilla(NE.miembros(p))
    p.sis.nucleo.estado()["miembros"] = filas
    consultas = []

    def durante(dt):
        inicio = filas.vueltas
        for registro in filas.values():
            k = registro["cuerpo"]
            assert NE.por_cuerpo(p, k) is registro and NS.canonico(p, {"id": k}) is registro["vida"]
            assert NE.por_cuerpo(p, "ajeno") is NS.canonico(p, {"id": "ajeno"}) is None
        consultas.append(filas.vueltas - inicio)

    p.eventos.escuchar("jugador", durante)
    p.actualizar(.02)
    assert len(consultas) == 1 and consultas[0] <= 1


@pytest.mark.parametrize("interrumpir", [True, False])
def test_alta_y_cambio_de_cuerpo_dentro_del_mismo_fotograma(robot, interrumpir):
    p = partida(robot)
    antiguo = C.cuerpo(p, miembro(p))["id"]
    visitante = persona(p)
    entrada = C.cuerpo(p, visitante)["id"]
    nuevo = C.nuevo_cuerpo(p, 18)
    cambios = []

    def durante(dt):
        ficha = NE.por_cuerpo(p, antiguo)
        assert ficha and NE.por_cuerpo(p, entrada) is None
        assert p.sis.nucleo.agregar(visitante)
        assert NE.miembro(p, visitante)
        assert p.sis.nucleo.religar(ficha["id"], antiguo, nuevo, "cambio")
        assert NE.por_cuerpo(p, antiguo) is NS.canonico(p, {"id": antiguo}) is None
        assert NE.por_cuerpo(p, nuevo["id"]) is ficha and NS.canonico(p, nuevo) is ficha["vida"]
        cambios.append(ficha)
        if interrumpir:
            raise RuntimeError("fin anticipado")

    p.eventos.escuchar("jugador", durante)
    if interrumpir:
        with pytest.raises(RuntimeError, match="fin anticipado"):
            p.actualizar(.02)
    else:
        p.actualizar(.02)
    ficha, = cambios
    # Una restauración fuera del fotograma no reutiliza las claves anteriores.
    ficha["vida"] = C.nuevo_cuerpo(p, 18)
    ficha["cuerpo"] = ficha["vida"]["id"]
    assert NE.por_cuerpo(p, ficha["cuerpo"]) is ficha
    assert NE.por_cuerpo(p, nuevo["id"]) is NS.canonico(p, nuevo) is None


def test_reemplazo_de_plantilla_y_validacion_de_vida_sin_confundir_duplicados(robot):
    p = partida(robot)
    ident = C.cuerpo(p, miembro(p))["id"]
    estado = p.sis.nucleo.estado()
    originales = NE.miembros(p)
    real = originales[ident]
    anterior = dict(real, id="otro", vida={"id": "historica"})
    pasos = []

    def durante(dt):
        assert NE.por_cuerpo(p, ident) is real
        estado["miembros"] = {"otro": anterior}
        assert NE.por_cuerpo(p, ident) is anterior and NS.canonico(p, {"id": ident}) is None
        estado["miembros"][ident] = real
        assert NE.por_cuerpo(p, ident) is anterior and NS.canonico(p, {"id": ident}) is real["vida"]
        estado["miembros"] = originales
        pasos.append(NE.por_cuerpo(p, ident))

    p.eventos.escuchar("jugador", durante)
    p.actualizar(.02)
    assert pasos == [real]
