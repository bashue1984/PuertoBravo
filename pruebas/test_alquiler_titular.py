"""Alquiler automático de los títulos libres en la partida local."""
import copy

from juego import alquiler_titular, constructor, mejoras_automaticas, patrimonio_epocas, tienda_portatil
from pruebas import test_184_constructor as obras
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_historica import partida, pasado


def test_ultima_vivienda_con_tienda_sin_activar_la_venta(robot):
    p = _partida(robot)
    p.j.propiedades[:] = ["piso_centro"]
    l = p.lugares["piso_centro"]
    assert p.alquiler_motivo(l) and alquiler_titular.alquilar(p) == 0
    _poner(p, "alquiler_automatico")
    assert p.tru()["tienda"] and not p.truco_ultima_casa() and p.alquilada(l.id)
    p.truco_alternar("alquiler_automatico")
    assert p.alquilada(l.id)
    p.recuperar_casa(l)
    mejoras_automaticas.actualizar(p, forzar=True)
    assert not p.alquilada(l.id) and p.alquiler_motivo(l) and p.tru()["tienda"]


def test_reserva_las_casas_de_la_historia_y_la_tienda_incluso_con_precio(robot, monkeypatch):
    p = partida(robot)
    p.completadas.extend(["m01", "nc00", "nc01"])
    reservadas = ["casa_abuela", "casa_padres", "casa_tutora_familia", "nc_cuarto_ugarte",
                  "pb1929_casa_familiar", "pb1929_casa_soler"]
    for lid in reservadas:
        l = p.lugares[lid]
        monkeypatch.setattr(l, "tipo", "casa")
        monkeypatch.setitem(l.d, "precio", 12000)
    for lid in (tienda_portatil.STORAGE, "cuarto_de_mision", "premisa_epoca_piso_centro"):
        l = copy.copy(p.lugares["piso_centro"])
        l.id = lid
        l.d = dict(l.d, id=lid, requiere="m01" if lid == "cuarto_de_mision" else "")
        monkeypatch.setitem(p.lugares, lid, l)
        reservadas.append(lid)
    p.j.propiedades[:] = reservadas + ["nc_casa_bravos", "nc_casa_irpinia", "sl_chalet"]
    _poner(p, "alquiler_automatico")
    assert set(p.j.alquiladas) == {"nc_casa_bravos", "nc_casa_irpinia", "sl_chalet"}


def test_respeta_contratos_ajenos_garajes_pareja_y_casa_rural(robot):
    p = _partida(robot)
    _poner(p, "alquiler_automatico")
    j = p.j
    j.propiedades.extend(["piso_centro", "piso_playa", "vs_granja", "atico", "casa_puerto",
                          "casa_ronda", "nave", "sl_piso", "bar_gaviota", "no_existe"])
    j.garajes["piso_centro"] = [{"modelo": "utilitario"}]
    j.convive, j.convive_casa = "pareja", "piso_playa"
    p.sis.campo_vida.st().casa = "vs_granja"
    j.casa_hijos.casas["atico"] = {"hijo": "otro"}
    j.cesiones["cedidos"] = {"casa_puerto": {"tipo": "sueno"}}
    p.vp_otros.append({"id": "otro", "jugador": {"propiedades": ["casa_ronda"]}})
    j.ciclo_vida.setdefault("residentes", {})["vecino"] = {"propiedades": ["nave"]}
    p.sis.herencias_hogares.estado()["titulos"]["sl_piso"] = {
        "duenos": {"familia:otra": {"grupo": "familia", "persona": "otra", "cuerpo": "otra"}}}
    assert alquiler_titular.alquilar(p) == 0 and not j.alquiladas
    j.garajes["piso_centro"].clear()
    j.convive = j.convive_casa = ""
    p.sis.campo_vida.st().casa = ""
    mejoras_automaticas.actualizar(p, forzar=True)
    assert set(j.alquiladas) == {"piso_centro", "piso_playa", "vs_granja"}


def test_un_contrato_nativo_por_vivienda_sin_adelantar_dinero(robot):
    p = _partida(robot, mascotas_mas=True)
    _poner(p, "alquiler_automatico")
    j = p.j
    j.propiedades.extend(["piso_centro", "piso_centro", "piso_playa"])
    j.muebles["piso_centro"] = ["sofa"]
    j.mascotas_mas.gato = {"nombre": "Mora", "casa": "piso_centro", "sexo": "m"}
    antes = j.dinero, j.banco
    assert alquiler_titular.alquilar(p) == 2
    assert j.mascotas_mas.gato["casa"] == "casa_abuela"
    l = p.lugares["piso_centro"]
    contrato = j.alquiladas[l.id]
    assert contrato["desde"] == p.dia and contrato["inquilino"] and contrato["cobrado"] == 0
    assert contrato["renta"] == p.renta_de(l) > p.renta_vacia(l)
    contrato["cobrado"] = 115
    assert alquiler_titular.alquilar(p) == 0
    assert j.alquiladas[l.id] is contrato and contrato["cobrado"] == 115
    assert (j.dinero, j.banco) == antes


def test_la_otra_epoca_recibe_su_tienda_y_conserva_el_contrato(robot):
    p = partida(robot)
    _poner(p, "alquiler_automatico")
    pasado(p)
    p.tru().pop("tienda", None)
    lid = "nc_casa_irpinia"
    p.j.propiedades.append(lid)
    patrimonio_epocas.recordar(p, lid)
    assert alquiler_titular.alquilar(p) == 1
    assert p.tru()["tienda"]
    assert patrimonio_epocas.cartera(p)["titulos"][lid]["alquiladas"] == p.j.alquiladas[lid]


def test_obra_terminada_y_rechazo_de_sesion_en_red(robot, monkeypatch):
    p = obras._partida(robot, permitir_trucos=True)
    pid = "par_pb_puerto"
    obras._con_casa(p, pid)
    proyecto = obras._terminar_con_empresa(p, pid)
    lid = constructor.lid_de(pid)
    proyecto["precinto"] = True
    _poner(p, "alquiler_automatico")
    assert not p.alquilada(lid)
    proyecto["precinto"] = False
    with monkeypatch.context() as red:
        red.setattr(p, "online_activo", lambda: True)
        assert alquiler_titular.alquilar(p) == 0 and not p.alquilada(lid)
    assert alquiler_titular.alquilar(p) == 1 and p.alquilada(lid)
