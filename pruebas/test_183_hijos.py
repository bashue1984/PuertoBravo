"""Los hijos (1.8.3, issue 78 y propuesta del foro): decidirlo juntos, el embarazo con sus visitas y el parto en el
hospital, la adopción por pasos, crecer por etapas, los momentos con tus hijos, el colegio, el cumpleaños, los gastos,
la custodia y la pensión de alimentos al separaros, los servicios sociales, la pregunta de a qué te dedicas, la IA, la
opción apagada, las partidas antiguas, el servidor, el editor y los sonidos."""
import random

import pygame

from juego import familia as F
from juego import menus_familia as MF
from juego import menus_juego
from juego.menus import Menu
from pruebas.cuentas import SONIDOS
from ayudas.menus import cambiar_opciones, secciones_del_menu

NUEVOS = ("bebe_llanto", "bebe_balbuceo", "nino_risa", "colegio_timbre", "ecografia_latido", "sonajero", "nana_cajita", "cumple_fiesta",
          "cuento_pagina", "recien_nacido")


def _cerrar(robot):
    p = robot.p
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()


def _textos(menu):
    return [o.texto for o in menu.opciones]


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if o.texto.startswith(empieza))
    o.accion()


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", tener_hijos=True), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = 300000
    p.j.genero = genero
    return p


def _pareja(p, genero="m", casados=True):
    """Una pareja que vive contigo, del sexo que se pida."""
    j = p.j
    pers = next(x for x in p.dato_adulto("personas") if x.get("genero") == genero)
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=90, citas=10, compromiso="prometidos", compromiso_dia=p.dia - 30)
    j.pareja = pid
    if casados:
        p.hon_boda_celebrar(pers)
    r["afinidad"] = 90
    j.convive, j.convive_casa, j.convive_desde = pid, "casa_abuela", p.dia
    return pers, pid, r


def _escena(robot, elegir=None, nombre=None, tope=400):
    """Pasa una escena entera: Intro en cada momento y la primera opción (o la que se diga) en cada menú."""
    from juego.menus import EntradaTexto
    from juego.menus_iglesia import Ceremonia
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if isinstance(cima, Ceremonia):
            cima.t = 0.0
            robot.frames(1)
        elif isinstance(cima, EntradaTexto):
            cima.texto = nombre or ""
            robot.tecla(pygame.K_RETURN)
        elif isinstance(cima, Menu) and cima is not robot.p and any(isinstance(x, Ceremonia) for x in robot.app.pila):
            ops = cima.opciones
            o = next((o for o in ops if elegir and o.texto.startswith(elegir)), ops[0])
            o.accion()
        else:
            return
    raise AssertionError("la escena no acaba")


def _nacer(p, nombre="Lucas", sexo="h", dias=0):
    h = p.fam_nacer(nombre, sexo=sexo, via="parto", pareja=p.j.pareja)
    h["nacio"] -= dias
    h["cumple"] = p.fam_anios(h)
    h["etapa"] = p.fam_etapa(h)["id"]
    return h


# ------------------------------------------------------------------ la opción y decidirlo juntos
def test_opcion_de_serie_no_y_ficha_sin_hijos(robot):
    p = _partida(robot)
    p.cfg["tener_hijos"] = False
    from juego import config
    d = config.POR_DEFECTO
    assert d["tener_hijos"] is False and d["familia_ritmo"] == "normal" and d["familia_cuidados"] == "normal"
    assert config.OPCIONES["familia_cuidados"] == ["normal", "poco", "mucho", "nada"]
    pers, pid, r = _pareja(p)
    assert not F.activo(p)
    assert "No tenéis hijos." in p.relacion_ia_txt(pid)
    assert MF.opciones_ficha(p, pers, lambda: None) == [] and MF.opcion_social(p) == []
    ok, texto = p.fam_hablar(pers)
    assert not ok and "Opciones" in texto


def test_opciones_en_su_seccion_con_ayuda(robot):
    p = _partida(robot)
    claves = next(c for _t, c in secciones_del_menu(robot) if "tener_hijos" in c)
    orden = [claves.index(k) for k in ("separacion_divorcio", "tener_hijos", "familia_ritmo", "familia_cuidados", "red_social_movil")]
    assert orden == sorted(orden), orden
    cambiar_opciones(robot, ("tener_hijos", "familia_ritmo", "familia_cuidados"), con={"tener_hijos": True})
    assert p.fam_ritmo() == 1.0 and p.fam_cuidados() == 1.0
    p.cfg["familia_ritmo"], p.cfg["familia_cuidados"] = "rapido", "nada"
    assert p.fam_ritmo() == F.AJ("ritmo_rapido") and p.fam_cuidados() == 0.0


def test_hace_falta_vivir_juntos_y_opinion_de_la_pareja(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.j.convive = ""
    ok, texto = p.fam_hablar(pers)
    assert not ok and "vivir juntos" in texto
    p.j.convive = pid
    pers = dict(pers, hijos="no")
    ok, texto = p.fam_hablar(pers)
    assert not ok and "no quiero tener hijos" in texto
    pers["hijos"] = "dudas"
    r["afinidad"] = 70
    ok, texto = p.fam_hablar(pers)
    assert not ok and "Todavía no" not in texto and "aún no" in texto
    r["afinidad"] = 95
    ok, texto = p.fam_hablar(pers)
    assert ok and "quiero tener un hijo contigo" in texto
    pers["hijos"] = "si"
    r["afinidad"], r["citas"] = 30, 1
    ok, texto = p.fam_hablar(pers)
    assert not ok and "poco a poco" in texto
    p.fam()["propuesta"] = pid                                   # si lo ha pedido ella, sí
    ok, texto = p.fam_hablar(pers)
    assert ok


def test_la_opinion_sale_del_caracter_fija_por_partida(robot):
    p = _partida(robot)
    personas = [x for x in p.dato_adulto("personas") if not x.get("hijos")]
    a = [p.fam_disposicion(x) for x in personas]
    assert a == [p.fam_disposicion(x) for x in personas]
    assert set(a) <= {"si", "dudas", "no"}


def test_vias_iguales_para_todos(robot):
    p = _partida(robot, genero="h")
    mujer = next(x for x in p.dato_adulto("personas") if x.get("genero") == "m")
    hombre = next(x for x in p.dato_adulto("personas") if x.get("genero") == "h")
    assert p.fam_vias(mujer) == [("natural", "pareja"), ("adopcion", "")]
    assert p.fam_vias(hombre) == [("adopcion", "")]
    p.j.genero = "m"
    assert p.fam_vias(hombre) == [("natural", "tu"), ("adopcion", "")]
    assert p.fam_vias(mujer) == [("tratamiento", "tu"), ("tratamiento", "pareja"), ("adopcion", "")]


def test_hablar_desde_la_ficha_y_elegir_via(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    pers = dict(pers, hijos="si")
    ops = MF.opciones_ficha(p, pers, lambda: None)
    assert any(o.texto == "Hablar de tener un hijo" and o.ayuda for o in ops)
    MF._hablar(p, pers, lambda: None)
    m = robot.app.pila[-1]
    assert m.titulo.startswith("¿Cómo queréis")
    assert any(t.startswith("Buscar un bebé: lo gesta " + pers["nombre"]) for t in _textos(m)) and "Adoptar" in _textos(m)
    _elegir(robot, "Buscar un bebé")
    assert p.fam()["plan"]["via"] == "natural" and p.fam()["plan"]["quien"] == "pareja"
    ops = MF.opciones_ficha(p, pers, lambda: None)
    assert any("Estáis buscando un bebé" in o.texto for o in ops)
    assert p.fam_dejarlo() and "plan" not in p.fam()


# ------------------------------------------------------------------ el embarazo y el parto
def test_concebir_visitas_y_parto_en_el_hospital(robot, monkeypatch):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam_empezar(pers, "natural", "pareja")
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.dia_familia()
    monkeypatch.undo()
    e = p.fam()["embarazo"]
    assert e["quien"] == "pareja" and e["parto"] - e["inicio"] == F.AJ.entero("embarazo_dias") and "plan" not in p.fam()
    assert "Vamos a tener un bebé" in robot.dicho() or "bebé" in robot.dicho()
    assert pers["nombre"] + " está embarazada: de 1 meses" in p.fam_embarazo_txt() or "está embarazada" in p.fam_embarazo_txt()
    assert "Estás embarazada" in p.relacion_ia_txt(pid)
    # las visitas: la primera toca al cabo de unos días; la segunda pregunta si queréis saber el sexo
    assert p.fam_visita_toca() == 0
    p.dia = e["inicio"] + 3
    assert p.fam_visita_toca() == 1
    hosp = p.fam_hospital_cercano()
    menus_juego.lugar(p, hosp)
    assert any(t.startswith("La visita del embarazo: la ecografía 1 de 3") for t in _textos(robot.app.pila[-1]))
    _elegir(robot, "La visita del embarazo")
    _escena(robot)
    _cerrar(robot)
    assert e["visitas"] == [1]
    p.dia = e["inicio"] + 5
    assert p.fam_visita_toca() == 2
    MF.visita_embarazo(p, 2)
    _escena(robot, elegir="Sí, queremos")
    _cerrar(robot)
    assert e["sabe"] and ("Es una niña" in p.fam_embarazo_txt() or "Es un niño" in p.fam_embarazo_txt())
    # rompe aguas el día del parto: aviso y GPS al hospital
    p.dia, p.reloj = e["parto"], 10 * 60
    p.t_familia = 0
    p.actualizar_familia(0.1)
    assert e["rompe"] is not None and "ha roto aguas" in robot.dicho() and p.gps
    menus_juego.lugar(p, hosp)
    assert any(t.startswith("¡El parto!") for t in _textos(robot.app.pila[-1]))
    _elegir(robot, "¡El parto!")
    _escena(robot, nombre="Candela")
    _cerrar(robot)
    h = p.fam_hijos()[0]
    assert h["nombre"] == "Candela" and h["via"] == "parto" and h["pareja"] == pid and "embarazo" not in p.fam()
    assert p.fam_etapa(h)["id"] == "bebe" and p.j.stats["hijos"] == 1
    assert "Candela" in p.relacion_ia_txt(pid) and "Tenéis hijos en común" in p.relacion_ia_txt(pid)


def test_parto_sin_llegar_a_tiempo(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam_concebir("pareja")
    e = p.fam()["embarazo"]
    p.dia, p.reloj = e["parto"], 10 * 60
    p.t_familia = 0
    p.actualizar_familia(0.1)
    afin = r["afinidad"]
    p.reloj += F.AJ("parto_horas") * 60 + 1
    p.t_familia = 0
    p.actualizar_familia(0.1)
    h = p.fam_hijos()[0]
    assert not h["nombre"] and "sin ti" in robot.dicho() and r["afinidad"] < afin
    MF.menu_hijo(p, h)
    assert "Ponerle nombre" in _textos(robot.app.pila[-1])


def test_tu_embarazo_y_la_ambulancia(robot):
    p = _partida(robot, genero="m")
    pers, pid, r = _pareja(p, genero="h")
    p.fam_concebir("tu")
    assert "Estás embarazada" in p.fam_embarazo_txt()
    assert p.fam_bloquea_sustancias() and "embarazada" in robot.dicho()
    e = p.fam()["embarazo"]
    p.dia, p.reloj = e["parto"], 10 * 60
    p.t_familia = 0
    p.actualizar_familia(0.1)
    p.reloj += F.AJ("parto_horas") * 60 + 1
    p.t_familia = 0
    p.actualizar_familia(0.1)
    _escena(robot, nombre="Mar")
    _cerrar(robot)
    assert p.fam_hijos()[0]["nombre"] == "Mar"


def test_dos_mujeres_tratamiento_en_el_hospital(robot, monkeypatch):
    p = _partida(robot, genero="m")
    pers, pid, r = _pareja(p, genero="m")
    p.fam_empezar(pers, "tratamiento", "pareja")
    hosp = p.fam_hospital_cercano()
    ops = MF.opciones_hospital(p, hosp)
    assert any(o.texto.startswith("Tratamiento de fertilidad") for o in ops)
    dinero = p.j.dinero
    monkeypatch.setattr(random, "random", lambda: 0.0)
    MF.tratamiento(p)
    _escena(robot)
    monkeypatch.undo()
    _cerrar(robot)
    assert p.j.dinero == dinero - F.AJ.entero("tratamiento_coste")
    assert p.fam()["embarazo"]["quien"] == "pareja"


# ------------------------------------------------------------------ la adopción
def test_adopcion_por_pasos_para_dos_hombres(robot):
    p = _partida(robot, genero="h")
    pers, pid, r = _pareja(p, genero="h")
    assert p.fam_vias(pers) == [("adopcion", "")]
    p.fam_empezar(pers, "adopcion")
    s = p.fam_servicios()
    assert s is not None and s.id == "ayuntamiento"
    assert MF.tiene_menu(p, s)
    menus_juego.lugar(p, s)
    assert any(t.startswith("Servicios sociales: entregar la solicitud") for t in _textos(robot.app.pila[-1]))
    _elegir(robot, "Servicios sociales: entregar")
    _escena(robot, elegir="Un niño o una niña algo mayor")
    _cerrar(robot)
    a = p.fam()["adopcion"]
    assert a["fase"] == "papeles" and a["edad"] == "nino"
    p.dia = a["visita"]
    p.dia_familia()
    assert a["fase"] == "visita" and "trabajadora social" in robot.dicho()
    ops = MF.opciones_casa(p, p.lug("casa_abuela"))
    assert any(o.texto.startswith("Recibir a la trabajadora social") for o in ops)
    MF.visita_social(p)
    _escena(robot)
    _cerrar(robot)
    assert a["fase"] == "espera"
    p.dia = a["listo"]
    p.dia_familia()
    assert a["fase"] == "lista" and "servicios sociales" in robot.dicho()
    MF.conocer(p)
    _escena(robot, nombre="Iker")
    _cerrar(robot)
    h = p.fam_hijos()[0]
    assert h["nombre"] == "Iker" and h["via"] == "adopcion" and 3 <= p.fam_anios(h) <= 7 and "adopcion" not in p.fam()


def test_adopcion_se_retrasa_con_peligro(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam_empezar(pers, "adopcion")
    ok, _ = p.fam_adopcion_solicitar("bebe")
    assert ok
    p.fam()["alarma"] = 100
    fav, texto = p.fam_adopcion_visita()
    assert not fav and "se retrasa" in texto
    assert p.fam()["adopcion"]["listo"] == p.dia + F.AJ.entero("adopcion_espera_dias") + F.AJ.entero("adopcion_retraso_dias")


# ------------------------------------------------------------------ crecer, cuidar y los momentos
def test_crece_por_etapas_y_cumpleanos(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p)
    assert p.fam_anios(h) == 0 and p.fam_etapa(h)["id"] == "bebe"
    dur = {e["id"]: e["dias"] for e in F.ETAPAS}
    p.dia += int(dur["bebe"])
    p.dia_familia()
    assert p.fam_etapa(h)["id"] == "nino" and h["etapa"] == "nino" and "ya no es un bebé" in robot.dicho()
    assert h.get("cumple_hoy") == p.dia and "cumpleaños" in robot.dicho()
    p.dia += int(dur["nino"]) + int(dur["adolescente"])
    assert p.fam_es_adulto(h) and p.fam_edad_txt(h) == "adulto, de 18 años"
    # el ritmo: rápido, la mitad
    p.cfg["familia_ritmo"] = "rapido"
    h2 = _nacer(p, "Ana", "m")
    p.dia += int(dur["bebe"] / 2)
    assert p.fam_etapa(h2)["id"] == "nino"


def test_momentos_en_casa_con_tiempo_y_sonido(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    casa = p.lug("casa_abuela")
    assert MF.opciones_casa(p, casa)
    momentos = [m["id"] for m, _ in p.fam_momentos(h, en_casa=True)]
    assert {"cuidar", "biberon", "dormir", "jugar", "cuento"} <= set(momentos)
    assert not [m for m, _ in p.fam_momentos(h)]                  # lejos de casa, no
    h["cuidado"] = 20
    reloj = p.reloj + p.dia * 1440
    MF.momento(p, h, F.momento("cuidar"))
    _escena(robot)
    _cerrar(robot)
    assert h["cuidado"] == 40 and h["hoy"]["cuidar"] == p.dia and p.reloj + p.dia * 1440 > reloj
    assert {m["id"]: motivo for m, motivo in p.fam_momentos(h, en_casa=True)}["cuidar"] == "ya lo habéis hecho hoy"
    MF.momento(p, h, F.momento("cuento"))
    _escena(robot, elegir="el del faro")
    _cerrar(robot)
    assert "el del faro que no se apagaba" in robot.dicho()


def test_el_menu_de_casa_abre_la_familia(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas")
    h["cuidado"] = 10
    casa = p.lug("casa_abuela")
    menus_juego.lugar(p, casa)
    assert "Se oye llorar a Lucas" in robot.dicho()
    _elegir(robot, "Tu familia en casa: Lucas")
    _elegir(robot, "Lucas, bebé")
    assert any(t.startswith("Darle el biberón") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


def test_colegio_llevar_recoger_y_si_no_va_nadie(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"]) + 2)
    assert p.fam_etapa(h)["id"] == "nino"
    p.dia = 1                                                      # lunes
    h["nacio"] = p.dia - int(F.etapa("bebe")["dias"]) - 2
    p.reloj = 8 * 60
    ids = [m["id"] for m, _ in p.fam_momentos(h, en_casa=True)]
    assert "colegio" in ids and "recoger" not in ids
    MF.momento(p, h, F.momento("colegio"))
    _escena(robot)
    _cerrar(robot)
    assert h["hoy"]["colegio"] == p.dia and "timbre" in robot.dicho()
    p.reloj = 17 * 60
    assert "recoger" in [m["id"] for m, _ in p.fam_momentos(h)]   # se recoge estés donde estés
    # otro día nadie le lleva: con la pareja en casa le lleva ella, y te lo dice
    p.dia = 2
    p.reloj = 10 * 60
    p._fam_hora(10)
    assert "hoy te tocaba a ti" in robot.dicho()
    # sin pareja en casa no va al colegio
    p.j.convive = ""
    h["custodia"] = "tuya"
    p.dia = 3
    cuidado = h["cuidado"]
    p._fam_hora(10)
    assert "no ha ido hoy al colegio" in robot.dicho() and h["cuidado"] < cuidado


def test_descuido_lo_notan_pareja_y_nino(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    h["cuidado"], h["ultimo"] = 5, p.dia - 5
    afin = r["afinidad"]
    p.dia += 1
    p.dia_familia()
    assert r["afinidad"] < afin and "echa de menos" in robot.dicho() or "cansad" in robot.dicho()
    # con «nada», sin descuidos
    p.cfg["familia_cuidados"] = "nada"
    h["cuidado"] = 50
    p.dia += 1
    p.dia_familia()
    assert h["cuidado"] == 50


def test_gastos_de_crianza_cada_semana(robot):
    p = _partida(robot)
    _pareja(p)
    _nacer(p, "Lucas")
    dinero = p.j.dinero
    p.dia_familia()
    assert p.j.dinero == dinero - F.etapa("bebe")["gasto_semana"] and "te cuesta" in robot.dicho()
    p.dia_familia()                                               # hasta dentro de una semana, nada
    assert p.j.dinero == dinero - F.etapa("bebe")["gasto_semana"]


def test_cumpleanos_celebrado_y_olvidado(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"]) + 1)
    h["cumple"] = p.fam_anios(h) - 1
    p.dia_familia()
    assert h["cumple_hoy"] == p.dia
    assert "cumple" in [m["id"] for m, _ in p.fam_momentos(h, en_casa=True)]
    MF.momento(p, h, F.momento("cumple"))
    _escena(robot, elegir="un balón")
    _cerrar(robot)
    assert "cumple_hoy" not in h and "un balón" in robot.dicho()
    h["cumple"] = p.fam_anios(h) - 1
    p.dia_familia()
    carino = h["carino"]
    p.dia += 1
    p.dia_familia()
    assert h["carino"] < carino and "Se te pasó el cumpleaños" in robot.dicho()


def test_medico_en_el_hospital(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas")
    hosp = p.fam_hospital_cercano()
    ops = MF.opciones_hospital(p, hosp)
    o = next(o for o in ops if o.texto.startswith("Llevarle al médico"))
    o.accion()
    _escena(robot)
    _cerrar(robot)
    assert h["medico"] == p.dia and "pediatra" in robot.dicho()


# ------------------------------------------------------------------ la custodia, la pensión y los servicios sociales
def test_separacion_y_divorcio_custodia_y_pension(robot):
    p = _partida(robot, adultos=True)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    assert p.sep_separar(pid, "tu")
    assert p.fam_custodia(h) == "compartida" and "una semana con cada uno" in robot.dicho()
    # en el divorcio, con peligro en casa, para tu pareja con pensión de alimentos
    p.fam()["alarma"] = F.AJ("peligro_umbral")
    r["sep"].update(fase="firma", tipo="mutuo", abogado="oficio")
    texto = p.sep_firmar(pid)
    assert h["custodia"] == "pareja" and "pensión de alimentos" in texto
    assert not p.fam_contigo(h)
    dinero = p.j.dinero + p.j.banco
    p.fam()["gasto_prox"] = 0
    p.dia_familia()
    assert p.j.dinero + p.j.banco == dinero - F.AJ.entero("pension_hijo") and "pensión de alimentos" in robot.dicho()
    # la visita y la charla por teléfono
    MF.menu_hijo(p, h)
    assert any(t.startswith("Pasar la tarde con Lucas") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)
    MF.visita(p, h)
    _escena(robot)
    _cerrar(robot)
    assert h["hoy"]["visita"] == p.dia


def test_ruptura_sin_casarse_decide_la_custodia(robot):
    p = _partida(robot, adultos=True)
    pers, pid, r = _pareja(p, casados=False)
    h = _nacer(p, "Lucas")
    p.marcar_ruptura(r)
    assert h["custodia"] == "compartida" and "custodia" in robot.dicho()


def test_servicios_sociales_avisan_y_luego_intervienen(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    f = p.fam()
    for _ in range(3):
        f["max_estrellas"] = 5
        p.j.stats["detenciones"] = p.j.stats.get("detenciones", 0) + 1
        p._fam_dia_peligro()
    assert f.get("aviso_servicios") and "servicios sociales" in robot.dicho()
    for _ in range(3):
        f["max_estrellas"] = 5
        p._fam_dia_peligro()
    assert p.fam_retirado(h) and not p.fam_contigo(h) and "Los servicios sociales se llevan" in robot.dicho()
    f["alarma"] = 0
    p.dia = h["retirada"]
    p.dia_familia()
    assert not p.fam_retirado(h) and "te devuelven" in robot.dicho()


def test_te_pregunta_a_que_te_dedicas(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"] + F.etapa("nino")["dias"] * 0.6))
    p.j.reputacion = 50
    assert p.fam_pregunta_toca(h)
    MF.momento(p, h, F.momento("hablar"))
    _escena(robot, elegir="Contarle una mentira")
    _cerrar(robot)
    assert h["mentira"] and not p.fam_pregunta_toca(h) and "a qué te dedicas" in robot.dicho().lower()
    assert "¿A qué te dedicas" in robot.dicho()


# ------------------------------------------------------------------ partidas antiguas, servidor, IA, editor y sonidos
def test_partida_antigua_carga_sin_familia(robot):
    p = _partida(robot)
    del p.j.familia
    assert p.fam() == {"hijos": [], "alarma": 0.0, "max_estrellas": 0}
    p.dia_familia()
    # una partida guardada sin la familia: se carga con la familia vacía
    d = p.j.a_dict()
    d.pop("familia", None)
    p.j.de_dict(d)
    assert p.fam()["hijos"] == []


def test_en_un_servidor_no_hay_hijos(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.en_servidor = True
    try:
        assert not F.activo(p)
        assert "servidor" in p.fam_motivo_no(pers)
        MF.menu_familia(p)
        assert "servidor en línea no hay hijos" in robot.app.pila[-1].opciones[0].texto
        _cerrar(robot)
    finally:
        p.en_servidor = False


def test_opcion_apagada_con_hijos_en_pausa(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    p.cfg["tener_hijos"] = False
    cuidado = h["cuidado"]
    p.dia += 3
    p.dia_familia()
    assert h["cuidado"] == cuidado
    ops = MF.opciones_ficha(p, pers, lambda: None)
    assert ops and "en pausa" in ops[0].texto


def test_datos_y_editor(robot):
    from juego import mundo
    d = mundo.cargar_datos()
    assert {e["id"] for e in d["etapas_familia"]} == {"bebe", "nino", "adolescente", "adulto"}
    assert len(d["momentos_familia"]) >= 10 and d["familia"][0]["embarazo_dias"] == 9
    from editor import esquema
    for k in ("ajuste_familia", "etapa_familia", "momento_familia"):
        assert k in esquema.ESQUEMAS
    secciones = [s[0] for s in esquema.SECCIONES]
    assert {"familia", "etapas_familia", "momentos_familia"} <= set(secciones)
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_familia"]["campos"]}
    assert set(F.AJ._n) <= campos and set(F.AJ._l) <= campos


def test_un_mod_cambia_las_etapas(robot):
    F.configurar({"etapas_familia": [{"id": "bebe", "nombre": "bebé", "dias": 2, "edad_desde": 0, "edad_hasta": 2},
                                     {"id": "adulto", "nombre": "adulto", "dias": 0, "edad_desde": 18, "edad_hasta": 18}]})
    try:
        assert [e["id"] for e in F.ETAPAS] == ["bebe", "adulto"] and F.MOMENTOS
    finally:
        from juego import mundo
        F.configurar(mundo.cargar_datos())


def test_sonidos_nuevos_en_todos_los_packs():
    import os
    from juego import catalogo_sonidos, rutas, sintesis
    S = sintesis.generar()
    assert set(NUEVOS) <= set(S) and sintesis.VERSION_CACHE >= 47 and len(S) == SONIDOS
    for pack in ("por_defecto", "alternativo", "envolvente", "realista", "retro"):
        archivos = set(sintesis.archivos_de(os.path.join(rutas.PACKS, pack)))
        assert set(NUEVOS) <= archivos and len(archivos) == SONIDOS, pack
    genny = os.path.join(rutas.base(), "componentes_extra", "sonidos_genny", "pack")
    assert set(NUEVOS) <= set(sintesis.archivos_de(genny)) and len(sintesis.archivos_de(genny)) == SONIDOS
    assert set(NUEVOS) <= set(catalogo_sonidos.FICHAS)
    assert all(catalogo_sonidos.grupo_de(n) == [g[2] for g in catalogo_sonidos.GRUPOS].index("familia") for n in NUEVOS)


def test_la_ficha_real_y_vida_social(robot):
    from juego import menus_adultos
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    menus_adultos.vida_social(p, directo=pid)
    textos = _textos(robot.app.pila[-1])
    i = next(k for k, t in enumerate(textos) if t.startswith("Hablar de tener un hijo"))
    assert i < textos.index("Romper la relación")
    _cerrar(robot)
    _nacer(p, "Lucas")
    menus_adultos.vida_social(p)
    assert any(t.startswith("Tu familia: Lucas, bebé") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


def test_marcas_de_genero_del_hijo_y_la_pareja_en_cualquier_idioma():
    assert F.huecos("{n} {h:pequeño|pequeña}", {"genero": "m", "nombre": "Ana"}) == "Ana pequeña"
    assert F.huecos("{n} {h:pequeño|pequeña}", {"genero": "h", "nombre": "Leo"}) == "Leo pequeño"
    assert F.huecos("{n} está cansad{pa} y {p:él|ella} lo sabe", n="Lucía", pa="a") == "Lucía está cansada y ella lo sabe"
    assert F.huecos("Se queda tranquil{o}", {"genero": "m", "nombre": "Ana"}) == "Se queda tranquila"


def test_la_etapa_se_dice_en_femenino(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Ana", "m", dias=int(sum(e["dias"] for e in F.ETAPAS)) + 1)
    assert p.fam_es_adulto(h) and p.fam_edad_txt(h) == "adulta, de 18 años"
