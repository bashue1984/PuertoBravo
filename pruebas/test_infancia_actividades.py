"""Las actividades infantiles respetan edades, asistencia y recompensas anuales independientes."""
import copy
import json
from pathlib import Path

import pytest

from editor import modelo
from editor.esquema_infancia import aplicar
from juego import i18n
from juego.infancia_actividades import Reglas


@pytest.fixture
def catalogo():
    ruta = Path(__file__).resolve().parents[1] / "data" / "datos" / "infancia.json"
    return json.loads(ruta.read_text(encoding="utf-8"))["infancia_actividades"]


@pytest.fixture
def reglas(catalogo):
    return Reglas(catalogo)


def ids(reglas, edad):
    return {a["id"] for a in reglas.opciones(edad)}


def test_las_etapas_ofrecen_la_escuela_que_corresponde(reglas):
    for edad, escuela in ((0, "guarderia"), (2.99, "guarderia"), (3, "preescolar"),
                          (5.99, "preescolar"), (6, "colegio"), (11.99, "colegio"),
                          (12, "instituto"), (17.99, "instituto")):
        ofrecidas = ids(reglas, edad)
        assert ofrecidas & {"guarderia", "preescolar", "colegio", "instituto"} == {escuela}
        assert {"alimentacion", "descanso", "juego_familia"} <= ofrecidas
    assert reglas.opciones(18) == []


def test_las_actividades_deportivas_tienen_edades_separadas(reglas):
    assert not {"gimnasio", "laser_tag", "paintball"} & ids(reglas, 7)
    assert {"gimnasio", "laser_tag"} <= ids(reglas, 8)
    assert "paintball" not in ids(reglas, 15.99)
    assert "paintball" in ids(reglas, 16)
    assert "paintball" not in ids(reglas, 18)


@pytest.mark.parametrize("edad", [-1, 18, 40, True, None, "mal", float("inf"), float("nan")])
def test_la_entrada_directa_rechaza_edades_invalidas_sin_mutar(reglas, edad):
    datos = {"vales": 9, "propio": {"conservar": True}}
    antes = copy.deepcopy(datos)
    assert reglas.realizar(datos, edad, "alimentacion", 1)["motivo"] == "edad"
    assert datos == antes
    assert reglas.opciones(edad) == []


def test_entrar_por_callback_no_evade_la_edad_del_paintball(reglas):
    datos = {}
    assert reglas.realizar(datos, 10, "paintball", 1)["motivo"] == "edad"
    assert datos == {}


@pytest.mark.parametrize("actividad", ["desconocida", None, [], {}])
def test_una_actividad_ajena_no_cambia_el_estado(reglas, actividad):
    datos = {"vales": 4}
    assert not reglas.realizar(datos, 10, actividad, 1)["ok"]
    assert datos == {"vales": 4}


def test_cada_clase_tiene_premio_propio_sin_duplicar_asistencia(reglas):
    datos = {}
    assert reglas.realizar(datos, 8, "colegio", 1)["habilidades"] == {"punteria": 3}
    assert reglas.realizar(datos, 8, "primaria_casa", 1)["habilidades"] == {"punteria": 3}
    assert datos["asistencias"] == 1
    repetida = reglas.realizar(datos, 8, "colegio", 1)
    assert repetida["ok"] and repetida["practica"] and repetida["minutos"] == 360
    assert repetida["habilidades"] == {} and datos["asistencias"] == 1
    assert reglas.realizar(datos, 8, "colegio", 2)["practica"]
    assert datos["asistencias"] == 2
    assert reglas.realizar(datos, 8, "colegio", 366)["habilidades"] == {"punteria": 3}


def test_los_premios_son_independientes_y_la_practica_no_los_consume(reglas):
    datos = {"vales": 7}
    antes = copy.deepcopy(datos)
    practica = reglas.realizar(datos, 16, "paintball", 1, acierto=False)
    assert practica["ok"] and practica["practica"]
    assert practica["premios"] == 0 and practica["habilidades"] == {}
    assert datos == antes
    total = 7
    juegos = (("paintball", 5), ("laser_tag", 4), ("recreativos", 3), ("club_juvenil", 2))
    for actividad, premio in juegos:
        r = reglas.realizar(datos, 16, actividad, 1)
        assert not r["practica"] and r["premios"] == premio
        total += premio
    for dia in (1, 2, 365):
        for actividad, _ in juegos:
            repetida = reglas.realizar(datos, 16, actividad, dia)
            assert repetida["ok"] and repetida["practica"] and repetida["premios"] == 0
    assert datos["vales"] == total
    assert reglas.realizar(datos, 16, "paintball", 366)["premios"] == 5
    assert datos["vales"] == total + 5


def test_la_falta_impide_salir_hoy_pero_no_comer_dormir_ni_estudiar(reglas):
    datos = {}
    assert reglas.realizar(datos, 13, "faltar_clase", 2)["ok"]
    assert datos["faltas"] == 1
    for opcion in ("parque", "paintball", "cine", "recreativos", "salida_amistad"):
        resultado = reglas.realizar(datos, 16, opcion, 2)
        assert not resultado["ok"]
        assert resultado["motivo"] == "sin_salidas"
    for opcion in ("alimentacion", "descanso", "deberes"):
        assert reglas.realizar(datos, 13, opcion, 2)["ok"]
    assert reglas.realizar(datos, 13, "parque", 3)["ok"]


def test_la_nota_en_clase_tiene_una_consecuencia_limitada(reglas):
    datos = {}
    assert reglas.realizar(datos, 14, "nota_clase", 4)["ok"]
    assert datos["avisos"] == 1 and "sin_salidas_dia" not in datos
    assert reglas.realizar(datos, 14, "nota_clase", 4)["practica"]
    assert datos["avisos"] == 1
    assert reglas.realizar(datos, 14, "manos", 4)["ok"]
    assert reglas.realizar(datos, 14, "manos", 5)["ok"]


def test_la_amistad_no_se_convierte_en_relacion_adulta_ni_se_cobra_varias_veces(reglas):
    datos = {"amistad": 99, "adultos": {"conservar": True}}
    for actividad in ("amistad", "abrazo", "manos", "salida_amistad"):
        assert reglas.realizar(datos, 15, actividad, 4)["ok"]
    assert datos["amistad"] == 100
    assert datos["adultos"] == {"conservar": True}
    assert "pareja" not in datos and "relaciones" not in datos


def test_la_misma_fecha_conserva_el_limite_y_volver_atras_no_lo_reinicia(reglas):
    datos = {}
    assert reglas.realizar(datos, 10, "laser_tag", 12)["premios"] == 4
    antes = copy.deepcopy(datos)
    assert reglas.realizar(datos, 10, "laser_tag", 11)["motivo"] == "dia_anterior"
    assert datos == antes
    assert reglas.realizar(datos, 10, "laser_tag", 12)["premios"] == 0
    assert reglas.realizar(datos, 10, "laser_tag", 13)["premios"] == 0
    assert reglas.realizar(datos, 10, "laser_tag", 366)["premios"] == 4


def test_guardar_y_cargar_conserva_la_asistencia_y_los_premios(reglas):
    datos = {}
    reglas.realizar(datos, 10, "colegio", 2)
    reglas.realizar(datos, 10, "laser_tag", 2)
    cargados = json.loads(json.dumps(datos))
    assert reglas.realizar(cargados, 10, "colegio", 2)["practica"]
    assert reglas.realizar(cargados, 10, "laser_tag", 2)["premios"] == 0
    assert cargados["asistencias"] == 1 and cargados["vales"] == 4


def test_los_personajes_y_los_catalogos_no_comparten_estado(catalogo):
    reglas = Reglas(catalogo)
    catalogo[0]["minutos"] = 900
    opciones = reglas.opciones(0)
    opciones[0]["minutos"] = 700
    primero, segundo = {}, {}
    assert reglas.realizar(primero, 0, "alimentacion", 1)["minutos"] == 60
    reglas.realizar(primero, 10, "laser_tag", 1)
    assert reglas.realizar(segundo, 10, "laser_tag", 1)["premios"] == 4
    assert primero["vales"] == segundo["vales"] == 4


@pytest.mark.parametrize("dia", [-1, 2.5, None, True, "mal", float("inf"), float("nan")])
def test_las_fechas_invalidas_no_avanzan_ni_premian(reglas, dia):
    datos = {}
    resultado = reglas.realizar(datos, 10, "laser_tag", dia)
    assert not resultado["ok"] and resultado["motivo"] == "dia"
    assert datos == {}


def test_una_victoria_debe_ser_un_booleano(reglas):
    datos = {}
    assert reglas.realizar(datos, 10, "laser_tag", 1, acierto="sí")["motivo"] == "acierto"
    assert datos == {}


def test_los_datos_infantiles_no_incluyen_recompensas_de_combate(catalogo):
    for actividad in catalogo:
        assert actividad["nombre"] and actividad["nombre_en"]
        assert actividad["ayuda"] and actividad["ayuda_en"]
        assert actividad["texto"] and actividad["texto_en"]
        assert actividad.get("habilidad") in (None, "conduccion", "punteria", "resistencia", "pesca")
        assert not {"arma", "municion", "danio", "matar"} & actividad.keys()


def test_un_catalogo_erroneo_se_rechaza_al_cargar(catalogo):
    with pytest.raises(ValueError):
        Reglas([catalogo[0], catalogo[0]])
    for campo, valor in (("edad_min", -1), ("edad_max", 19), ("premios", -2),
                         ("minutos", 0), ("experiencia", float("inf"))):
        roto = copy.deepcopy(catalogo)
        roto[0][campo] = valor
        with pytest.raises(ValueError):
            Reglas(roto)


def test_un_registro_diario_ilegible_no_rompe_los_cuidados(reglas):
    datos = {"actividad_dia": 1, "actividad_grupos": None}
    assert reglas.realizar(datos, 0, "alimentacion", 1)["ok"]
    assert datos["actividades_anuales"] == {}


@pytest.fixture
def editor_infancia(monkeypatch):
    esquemas = dict(modelo.ESQUEMAS)
    secciones = list(modelo.SECCIONES)
    aplicar(esquemas, secciones)
    monkeypatch.setattr(modelo, "ESQUEMAS", esquemas)
    monkeypatch.setattr(modelo, "SECCIONES", secciones)
    return modelo.Catalogo()


def test_el_editor_comprueba_y_conserva_todas_las_actividades(editor_infancia, catalogo):
    mod = modelo.Mod.desde_crudo({"infancia_actividades": catalogo})
    errores, _ = modelo.comprobar(mod, editor_infancia)
    assert errores == []
    assert mod.extra == {}
    assert len(mod.secciones["infancia_actividades"]) == len(catalogo)
    assert all("_extra" not in actividad for actividad in mod.secciones["infancia_actividades"])
    assert mod.crudo()["infancia_actividades"] == catalogo


def test_el_editor_rechaza_una_actividad_fuera_de_las_edades_permitidas(editor_infancia, catalogo):
    invalido = copy.deepcopy(catalogo)
    invalido[0]["edad_max"] = 19
    mod = modelo.Mod.desde_crudo({"infancia_actividades": invalido})
    errores, _ = modelo.comprobar(mod, editor_infancia)
    assert any("Edad máxima excluida" in error and "18" in error for error in errores)


def test_el_editor_ve_una_clave_de_actividad_mal_escrita(editor_infancia, catalogo):
    invalido = copy.deepcopy(catalogo)
    invalido[0]["premioos"] = 15
    mod = modelo.Mod.desde_crudo({"infancia_actividades": invalido})
    assert mod.secciones["infancia_actividades"][0]["_extra"] == {"premioos": 15}


def test_aplicar_el_esquema_dos_veces_no_duplica_la_seccion():
    esquemas, secciones = {}, []
    aplicar(esquemas, secciones)
    aplicar(esquemas, secciones)
    assert [clave for clave, _, _ in secciones] == ["infancia_actividades", "infancia_autonomia", "infancia_amistad"]
    campos = [campo["k"] for campo in esquemas["actividad_infancia"]["campos"]]
    assert len(campos) == len(set(campos)) == 34
    assert {"autonomia", "nombre_autonomo", "nombre_autonomo_en", "ayuda_autonomo", "ayuda_autonomo_en",
            "texto_autonomo", "texto_autonomo_en", "texto_repetido_autonomo", "texto_repetido_autonomo_en"} <= set(campos)
    regla = [campo["k"] for campo in esquemas["regla_autonomia_infancia"]["campos"]]
    assert len(regla) == len(set(regla)) == 6
    assert set(regla) == {"id", "edad_min", "evaluaciones_min", "aciertos_pct_min", "jornadas_min", "asistencia_pct_min"}
    amistad = [campo["k"] for campo in esquemas["amistad_infancia"]["campos"]]
    assert len(amistad) == len(set(amistad)) == 4
    assert set(amistad) == {"id", "lugar", "descripcion", "salida"}


def test_el_cargador_nativo_encuentra_el_ingles_de_todas_las_actividades(monkeypatch, catalogo):
    raiz = Path(__file__).resolve().parents[1] / "data" / "idiomas"
    monkeypatch.setattr(i18n, "carpeta", lambda cod: str(raiz / cod))
    traducidas = i18n._textos_de_mods("en", {})
    for actividad in catalogo:
        for clave in ("nombre", "ayuda", "texto", "texto_practica", "texto_repetido"):
            assert traducidas[actividad[clave]] == actividad[clave + "_en"]
    texto = catalogo[0]["nombre"]
    assert texto not in i18n._textos_de_mods("en", {texto: "Existing catalogue entry"})


@pytest.mark.parametrize("dia", [6, 7, 13, 14])
@pytest.mark.parametrize("edad,actividad", [(8, "colegio"), (14, "instituto"),
                                           (8, "faltar_clase"), (14, "nota_clase")])
def test_no_hay_clases_ausencias_ni_notas_en_fin_de_semana(reglas, dia, edad, actividad):
    datos = {"vales": 7, "asistencias": 2, "faltas": 1}
    antes = copy.deepcopy(datos)
    resultado = reglas.realizar(datos, edad, actividad, dia)
    assert not resultado["ok"] and resultado["motivo"] == "no_lectivo"
    assert resultado["minutos"] == 0 and resultado["habilidades"] == {}
    assert datos == antes


@pytest.mark.parametrize("dia", [6, 7])
@pytest.mark.parametrize("edad,actividad", [(1, "guarderia"), (4, "preescolar"),
                                           (8, "deberes"), (8, "alimentacion"), (8, "descanso")])
def test_el_fin_de_semana_conserva_cuidados_preescolares_y_deberes(reglas, dia, edad, actividad):
    assert reglas.realizar({}, edad, actividad, dia)["ok"]


@pytest.mark.parametrize("dia", [1, 5, 8])
def test_el_colegio_sigue_disponible_los_dias_lectivos(reglas, dia):
    datos = {}
    assert reglas.realizar(datos, 8, "colegio", dia)["ok"]
    assert datos["asistencias"] == 1 and datos["asistencia_ultimo_dia"] == dia

@pytest.mark.parametrize("edad,infantil,juvenil", [
    (2, False, False), (3, True, False), (11, True, False),
    (12, False, True), (17, False, True), (18, False, False),
])
def test_edades_de_la_zona_infantil_y_del_club_juvenil(reglas, edad, infantil, juvenil):
    ofrecidas = ids(reglas, edad)
    assert ("parque_infantil" in ofrecidas) is infantil
    assert ("club_juvenil" in ofrecidas) is juvenil
    for ident, disponible in (("parque_infantil", infantil), ("club_juvenil", juvenil)):
        datos = {"vales": 7}
        resultado = reglas.realizar(datos, edad, ident, 1)
        assert resultado["ok"] is disponible
        if not disponible:
            assert datos == {"vales": 7}


def test_la_alameda_y_la_zona_infantil_tienen_premios_independientes(reglas):
    for primero, segundo in (("parque", "parque_infantil"), ("parque_infantil", "parque")):
        datos = {}
        for actividad in (primero, segundo):
            resultado = reglas.realizar(datos, 8, actividad, 1)
            assert resultado["minutos"] == (120 if actividad == "parque" else 60)
            assert resultado["habilidades"] == {"resistencia": 2}
            assert resultado["forma"] == 2 and not resultado["practica"]
            repetida = reglas.realizar(datos, 8, actividad, 1)
            assert repetida["practica"] and repetida["habilidades"] == {} and repetida["forma"] == 0
        assert datos["actividades_anuales"] == {primero: 1, segundo: 1}
    assert "parque" in ids(reglas, 1) and "parque" in ids(reglas, 17)


def test_el_club_no_consume_los_premios_de_otros_juegos(reglas):
    datos = {"vales": 5}
    assert reglas.realizar(datos, 16, "club_juvenil", 1, acierto=False)["practica"]
    assert datos == {"vales": 5}
    ganador = reglas.realizar(datos, 16, "club_juvenil", 1)
    assert ganador["minutos"] == 60 and ganador["premios"] == 2
    assert ganador["habilidades"] == {"punteria": 2}
    for actividad, premio in (("recreativos", 3), ("laser_tag", 4), ("paintball", 5)):
        r = reglas.realizar(datos, 16, actividad, 1)
        assert not r["practica"] and r["premios"] == premio and r["habilidades"]
    assert datos["vales"] == 19
    cargados = json.loads(json.dumps(datos))
    assert reglas.realizar(cargados, 16, "club_juvenil", 1)["premios"] == 0
    assert reglas.realizar(cargados, 16, "club_juvenil", 0)["motivo"] == "dia_anterior"
    assert reglas.realizar(cargados, 16, "club_juvenil", 2)["premios"] == 0
    assert reglas.realizar(cargados, 16, "club_juvenil", 366)["premios"] == 2


@pytest.mark.parametrize("edad,ident", [(8, "parque_infantil"), (16, "club_juvenil")])
def test_las_nuevas_salidas_respetan_la_suspension(reglas, edad, ident):
    datos = {"sin_salidas_dia": 1, "vales": 5}
    assert reglas.realizar(datos, edad, ident, 1)["motivo"] == "sin_salidas"
    assert datos == {"sin_salidas_dia": 1, "vales": 5}


def test_las_partidas_antiguas_solo_migran_la_actividad_identificada(reglas):
    datos = {"actividad_dia": 2, "actividad_grupos": ["premio_juegos"],
             "ultima_actividad": "laser_tag", "vales": 4, "pertenencias": ["reloj"]}
    assert reglas.realizar(datos, 10, "laser_tag", 2)["premios"] == 0
    assert reglas.realizar(datos, 10, "recreativos", 2)["premios"] == 3
    assert datos["actividades_anuales"] == {"laser_tag": 1, "recreativos": 1}
    assert datos["pertenencias"] == ["reloj"] and datos["vales"] == 7


@pytest.mark.parametrize("actividad", ["alimentacion", "descanso"])
def test_los_cuidados_siempre_disponibles_no_necesitan_terminar_el_turno(reglas, actividad):
    datos = {}
    for _ in range(3):
        r = reglas.realizar(datos, 10, actividad, 1)
        assert r["ok"] and not r["practica"] and r["cuidado"]
    assert datos["actividades_anuales"] == {}


def test_el_anio_no_depende_de_la_edad_del_personaje(reglas):
    datos = {}
    assert reglas.realizar(datos, 8, "laser_tag", 365)["premios"] == 4
    assert reglas.realizar(datos, 16, "laser_tag", 365)["premios"] == 0
    assert reglas.realizar(datos, 16, "laser_tag", 366)["premios"] == 4
    assert reglas.realizar(datos, 16, "laser_tag", 730)["premios"] == 0
    assert reglas.realizar(datos, 16, "laser_tag", 731)["premios"] == 4


@pytest.mark.parametrize("edad", [2, 5, 10, 16])
def test_cada_actividad_primera_exitosa_no_bloquea_ninguna_hermana(reglas, edad):
    opciones = [a for a in reglas.opciones(edad) if a.get("tipo") not in ("ausencia", "nota")]
    datos = {}
    for a in opciones:
        r = reglas.realizar(datos, edad, a["id"], 1)
        assert r["ok"] and not r["practica"], a["id"]
        assert r["habilidades"] == ({a["habilidad"]: a["experiencia"]}
                                    if a.get("habilidad") and a.get("experiencia") else {})
    for a in opciones:
        r = reglas.realizar(datos, edad, a["id"], 1)
        assert r["ok"] and (bool(r["practica"]) is not bool(a.get("cuidado")))
        assert not r["premios"] and not r["habilidades"]
