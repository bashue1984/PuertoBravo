"""El servicio a bordo depende de la carrocería, no del nombre traducido ni del modo de viaje."""
from types import SimpleNamespace

from ayudas import partida
from juego import equipo_frente, ferrocarril, i18n, sanitarios_vehiculos as sv
from juego.entidades import Vehiculo


def test_bano_fijo_y_portatil_en_la_flota_real(robot):
    p = partida(robot)
    fijo = i18n.tr("Usar el baño de a bordo")
    kit = i18n.tr("Usar el kit de baño portátil")
    for ident in ("caravana", "autobus", "autobus_electrico", "fl_noria", "ferro_regional",
                  "ferro_mercancias", "ferro_tranvia", "yate", "pesquero", "catamaran", "remolcador",
                  "fl_junco", "fl_ria", "fl_nacar", "fl_azahar"):
        assert sv.nombre(p, Vehiculo(p.modelos[ident], *p.pos())) == fijo, ident
    for ident in ("moto", "bici", "utilitario", "lancha", "moto_agua", "avioneta", "helicoptero", "fl_estela"):
        assert sv.nombre(p, Vehiculo(p.modelos[ident], *p.pos())) == kit, ident
    for ficha in ferrocarril.MODELOS.values():
        assert sv.nombre(p, ficha) == fijo
        assert sv.nombre(p, SimpleNamespace(mod=ficha)) == fijo
    for ident in ("destructor", "u_boot_vii", "dakota", "bombardero"):
        assert sv.nombre(p, equipo_frente.modelo(p, ident)) == fijo, ident
    for ident in ("lancha", "caza", "helicoptero"):
        assert sv.nombre(p, equipo_frente.modelo(p, ident)) == kit, ident


def test_conserva_la_familia_y_el_modelo_original(robot):
    p = partida(robot)
    alias = dict(p.modelos["fl_nacar"], id="fl_nacar__nubes", nombre="Nuevo")
    assert sv.nombre(p, alias) == i18n.tr("Usar el baño de a bordo")
    v = Vehiculo(p.modelos["utilitario"], *p.pos())
    v._truco_modelo, v.modelo = v.modelo, alias
    assert sv.nombre(p, v) == i18n.tr("Usar el kit de baño portátil")
    assert sv.nombre(p, {"id": "otro", "nombre": "Autobús"}) == sv.nombre(p, v)


def test_las_dos_opciones_en_cada_idioma(robot, monkeypatch):
    p = partida(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        for idioma in ("en", "de", "pl", "pt", "vi", "zh"):
            assert i18n.cargar(idioma) == idioma
            fijo = sv.nombre(p, p.modelos["caravana"])
            kit = sv.nombre(p, p.modelos["moto"])
            assert fijo and kit and fijo != kit
            assert fijo != "Usar el baño de a bordo" and kit != "Usar el kit de baño portátil"
            if idioma == "en":
                assert (fijo, kit) == ("Use the onboard toilet", "Use the portable toilet kit")
    finally:
        i18n.cargar(anterior)
