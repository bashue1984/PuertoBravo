"""El poder en la ciudad (1.8.3): secretos y favores de los poderosos (descubrir, chantajear, vender a la prensa, callar,
sobornar, gastar favores, quien te chantajea a ti), la política municipal (elecciones con efectos de verdad, campaña,
pleno) y la historia corta «La urna», jugada hasta cada uno de sus tres finales."""
import json
import random

import pygame
import pytest

from juego import config, poder as PO, politica as PL, catalogo_sonidos, sintesis
from juego import opciones_dep as dep
from juego.menus import Menu

from test_misiones import _jugar_mision
from ayudas.menus import cambiar_opciones


class Azar:
    """Un azar fijo para las pruebas: random() siempre da lo mismo; choice el primero; uniform y randint el centro."""
    def __init__(self, x=0.5):
        self.x = x

    def random(self):
        return self.x

    def choice(self, s):
        return list(s)[0]

    def uniform(self, a, b):
        return (a + b) / 2.0

    def randint(self, a, b):
        return (a + b) // 2

    def shuffle(self, s):
        pass


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida(genero=genero)
    for k, v in dict(dict(secretos_favores=True, politica_municipal="efectos"), **opciones).items():
        p.cfg[k] = v
    return p


# ====================================================================== las opciones, los datos y el editor
def test_las_opciones(robot):
    assert config.POR_DEFECTO["secretos_favores"] is True
    assert config.POR_DEFECTO["politica_municipal"] == "efectos" and config.OPCIONES["politica_municipal"] == ["efectos", "noticias", "no"]
    assert {"secretos_favores", "politica_municipal"} <= set(dep.FOTO)
    hechos = cambiar_opciones(robot, ("secretos_favores", "politica_municipal"))
    assert hechos["secretos_favores"].despues is False and hechos["politica_municipal"].despues == "noticias"


def test_los_datos_y_el_editor():
    d = json.load(open("data/datos/poder.json", encoding="utf-8"))
    from editor import esquema
    secs = {s[0]: s[2] for s in esquema.SECCIONES}
    for k in ("poder", "personas_poder", "caracteres_poder", "favores_poder", "politica", "programas_poder", "ordenanzas_poder"):
        assert d[k] and k in secs, k
        campos = {c["k"] for c in esquema.ESQUEMAS[secs[k]]["campos"]}
        for x in d[k]:
            assert set(x) <= campos, (k, set(x) - campos)
    assert set(d["poder"][0]) - {"id"} == set(PO.AJ._n) | set(PO.AJ._l)
    assert set(d["politica"][0]) - {"id"} == set(PL.AJP._n) | set(PL.AJP._l)
    assert {"secreto", "gana"} <= {c["k"] for c in esquema.ESQUEMAS["paso"]["campos"]}
    assert {"secreto", "secreto_uso"} <= {c["k"] for c in esquema.ESQUEMAS["opcion_decision"]["campos"]}
    # todas las personas tienen secretos, sus favores existen, y quien tiene programa se puede presentar
    for q in PO.PERSONAS:
        assert q["secretos"] and set(q["favores"]) <= set(PO.TIPOS_FAVOR) and PO.caracter_def(q["caracter"]), q["id"]
        assert not q.get("programa") or PL.programa_def(q["programa"]), q["id"]
    assert sum(1 for q in PO.PERSONAS if q.get("programa")) >= 3


def test_los_sonidos():
    S = sintesis.generar()
    for k in ("po_secreto", "po_chantaje", "po_favor", "po_mazo", "po_recuento"):
        assert k in S and len(S[k]) > 1000 and catalogo_sonidos.DESCRIPCIONES.get(k), k


def test_en_servidor_no_hay_nada(robot):
    p = _partida(robot)
    p.en_servidor = True
    try:
        assert not PO.activo(p) and PL.nivel(p) == "no"
        assert p.po_patrullas() == 0 and p.po_factor("impuestos") == 1.0
        from juego import menus_poder
        from juego.menus import Opcion
        from juego.menus_alcaldia_red import titulo_apagada
        # en un servidor, solo la alcaldía del servidor; sin ella, por qué no la hay (issue 171)
        assert [o.texto for o in menus_poder.opciones_movil(p, Opcion)] == [titulo_apagada()]
    finally:
        p.en_servidor = False


# ====================================================================== 1. los secretos
def test_descubrir_por_informante_y_por_mision(robot):
    p = _partida(robot)
    p.j.dinero = 100000
    assert not p.po_sabe("quiles")
    t = p.po_informante("quiles", rng=Azar(0.1))                 # el informante sabe algo
    assert t and len(p.po_sabe("quiles")) == 1 and p.j.dinero < 100000
    t = p.po_informante("quiles", rng=Azar(0.99))                # esta vez no sabe nada: se paga igual
    assert len(p.po_sabe("quiles")) == 1
    # seguirle a pie: una misión corta que, al cumplirla, te dice un secreto
    assert p.po_motivo_seguir("ferrer") == ""
    assert p.po_seguir("ferrer")
    assert p.mision and p.mision["def"]["id"] == "po_seguir" and p.mision["def"]["pasos"][0]["tipo"] == "seguir"
    p.mision["def"]["al_completar"]()
    assert len(p.po_sabe("ferrer")) == 1
    p.mision = None
    assert p.po_seguir("ferrer", grabar=True) and p.mision["def"]["pasos"][0]["tipo"] == "vigilar"
    p.mision["def"]["al_completar"]()
    assert len(p.po_sabe("ferrer")) == 2
    p.mision = None
    assert p.po_motivo_seguir("ferrer")                          # ya no queda nada que descubrir


def test_chantaje_favor_y_denuncia(robot):
    p = _partida(robot)
    p.po_saber("quiles", "sobres", hablar=False)
    assert p.po_chantajear("quiles", "sobres", "inspeccion", rng=Azar(0.99))      # cobarde: no denuncia ni se venga
    assert [f["tipo"] for f in p.po_favores()] == ["inspeccion"] and p.po_sabe("quiles")["sobres"] == "chantajeado"
    assert not p.po()["venganzas"] and p.j.estrellas == 0
    # la jueza es recta: con el azar en contra, te denuncia en el acto y no hay favor
    p.po_saber("robledo", "hijo", hablar=False)
    p.po_chantajear("robledo", "hijo", "juicio", rng=Azar(0.0))
    assert not any(f["de"] == "robledo" for f in p.po_favores()) and p.j.puntos_busqueda > 0


def test_la_venganza(robot):
    p = _partida(robot)
    p.po_saber("salcedo", "recalificacion", hablar=False)
    azar = Azar(0.3)                                             # rencoroso: no denuncia (10 %), sí se venga (50 %)
    p.po_chantajear("salcedo", "recalificacion", "licencia", rng=azar)
    assert p.po()["venganzas"] and p.po()["venganzas"][0]["de"] == "salcedo"
    p.j.dinero, p.j.banco = 5000, 0
    p._po_venganza(p.po()["venganzas"][0], rng=type("R", (Azar,), {"choice": lambda self, s: "multa"})())
    assert p.j.dinero == 5000 - int(PO.AJ("venganza_multa"))


def test_prensa_cae_y_llega_el_relevo(robot):
    p = _partida(robot)
    p.po_saber("ferrer", "almacen", hablar=False)
    antes = p.j.dinero
    t = p.po_prensa("ferrer", "almacen")
    assert t and p.j.dinero > antes and p.po_caida("ferrer") and "almacen" not in p.po_sabe("ferrer")
    assert any("Ferrer" in n["texto"] for n in p.poc()["noticias"])
    p.dia += PO.AJ.entero("relevo_dias")
    p.dia_poder()
    assert not p.po_caida("ferrer") and p.po_persona("ferrer")["nombre"] != PO.persona_def("ferrer")["nombre"]
    assert p.po_por_saber("ferrer") == []                        # del relevo no se sabe nada
    # un secreto menos grave solo deja tocado: más barato de sobornar
    p.po_saber("quiles", "titulo", hablar=False)
    precio = p.po_precio("quiles")
    p.po_prensa("quiles", "titulo")
    assert not p.po_caida("quiles") and p.po_debil("quiles") and p.po_precio("quiles") < precio


def test_callar_y_sobornar(robot):
    p = _partida(robot)
    p.po_saber("rius", "multas", hablar=False)
    pres = p.j.ciudadania
    assert p.po_callar("rius", "multas") and "multas" not in p.po_sabe("rius")
    assert p.j.ciudadania >= pres
    p.j.dinero = 100000
    assert p.po_sobornar("quiles", "inspeccion", rng=Azar(0.1))                    # cobarde: acepta
    assert p.po_favores() and p.j.dinero == 100000 - p.po_precio("quiles")
    n = len(p.po_favores())
    p.po_sobornar("robledo", "juicio", rng=Azar(0.99))                            # recta: no
    assert len(p.po_favores()) == n


def test_gastar_cada_favor(robot):
    p = _partida(robot)
    fav = p.po()["favores"]
    # que dejen de buscarte
    fav.append({"de": "vidal", "tipo": "busqueda", "dia": p.dia})
    assert p.po_usar(fav[-1]) == (False, p.po_usar(fav[-1])[1])                  # sin búsqueda no se gasta
    p.poner_busqueda(3)
    ok, t = p.po_usar(fav[-1])
    assert ok and p.j.puntos_busqueda == 0 and not fav
    # cerrar una inspección
    fav.append({"de": "quiles", "tipo": "inspeccion", "dia": p.dia})
    p.hon().setdefault("asuntos", []).append({"tipo": "inspeccion", "lugar": "bar_puerto", "dia": p.dia, "plazo": p.dia + 3, "euros": 500})
    ok, t = p.po_usar(fav[-1])
    assert ok and not [a for a in p.hon()["asuntos"] if a.get("tipo") == "inspeccion"]
    # las pruebas
    fav.append({"de": "ferrer", "tipo": "pruebas", "dia": p.dia})
    p.cm()["pruebas"].append({"id": "pr1", "tipo": "huellas", "donde": "el puerto", "dia": p.dia})
    ok, t = p.po_usar(fav[-1])
    assert ok and not p.pc_lista()
    # el juicio: guardado para la próxima causa
    p.cfg["justicia_carcel"] = True
    fav.append({"de": "robledo", "tipo": "juicio", "dia": p.dia})
    ok, t = p.po_usar(fav[-1])
    assert ok and p.po()["juicio"] == "robledo"
    c = {}
    assert p.po_absolucion(c) == PO.AJ("juicio_absolucion") and p.po_factor_pena(c) == PO.AJ("juicio_pena") / 100.0 and p.po()["juicio"] == ""
    # las licencias
    from juego import ocio
    if ocio.lista(p, "licencias_ocio"):
        fav.append({"de": "rius", "tipo": "licencia", "dia": p.dia})
        ok, t = p.po_usar(fav[-1])
        assert ok and all(int(v) >= p.dia + 1 for v in ocio.estado(p)["licencias"].values())
    # votos en el pleno
    fav.append({"de": "salcedo", "tipo": "pleno", "dia": p.dia})
    assert not p.po_usar(fav[-1])[0]                              # sin pleno convocado, se guarda
    p._po_convocar_pleno(rng=Azar())
    ok, t = p.po_usar(fav[-1], lado=-1)
    assert ok and p.poc()["pleno"]["votos"] == -PO.AJ.entero("pleno_votos")


def test_quien_te_vio_te_chantajea(robot):
    p = _partida(robot)
    p.cm()["delitos_dia"] = {str(p.dia - 1): 2}
    p._po_testigo_nuevo(rng=Azar(0.0))
    t = p.po().get("testigo")
    assert t and t["euros"] > 0 and p.po_testigo_txt()
    p.j.dinero = 100000
    assert p.po_testigo_pagar() and p.po().get("testigo") is None
    # si no pagas a tiempo, te denuncia
    p._po_testigo_nuevo(rng=Azar(0.0))
    p.dia = p.po()["testigo"]["hasta"] + 1
    p.dia_poder()
    assert p.po().get("testigo") is None and p.j.puntos_busqueda > 0
    p.limpiar_busqueda(hablar=False)
    # con una prueba que la policía no tiene: al negarte, se la da
    p.cm()["delitos_dia"] = {}
    p.cm()["pruebas"].append({"id": "pr9", "tipo": "huellas", "donde": "el puerto", "dia": p.dia})
    p._po_testigo_nuevo(rng=Azar(0.0))
    assert p.po()["testigo"]["prueba"] == "pr9"
    p.po_testigo_negar()
    assert next(x for x in p.cm()["pruebas"] if x["id"] == "pr9").get("hallada")
    # el recado: una misión de ir
    p.cm()["delitos_dia"] = {str(p.dia - 1): 1}
    p._po_testigo_nuevo(rng=Azar(0.0))
    assert p.po_testigo_recado() and p.mision["def"]["id"] == "po_recado"
    p.mision["def"]["al_completar"]()
    assert p.po().get("testigo") is None


# ====================================================================== 2. la política municipal
def test_las_elecciones_cambian_la_ciudad(robot):
    p = _partida(robot)
    assert p.po_alcalde()["id"] == "llanes" and p.po_patrullas() == 0
    ganador = p.po_elecciones(forzado="vidal", rng=Azar(), hablar=False)
    assert ganador == "vidal" and p.po_alcalde()["id"] == "vidal"
    assert p.po_alcalde()["cargo"] in PO.AJ.lista("cargo_alcalde_h")
    assert p.po_patrullas() == 2 and p.po_factor("impuestos") > 1.0 and p.po_factor("licencias") > 1.0
    bar = next(l for l in p.lugares.values() if l.tipo == "bar")
    assert p.po_cierre(bar) == -1
    p._po_camaras()
    puerto = [l for l in p.lugares.values() if l.tipo in PL.AJP.lista("tipos_puerto")]
    assert puerto and all(l.d.get("camara") for l in puerto)
    p.po_elecciones(forzado="rius", rng=Azar(), hablar=False)
    p._po_camaras()
    assert not any(l.d.get("_po_camara") for l in puerto) and p.po_patrullas() == -1 and p.po_factor("precios") > 1.0
    assert p.po_cierre(bar) == 2
    from juego import ocio
    lic = (ocio.lista(p, "licencias_ocio") or [{"precio": 1000}])[0]
    p.po_elecciones(forzado="salcedo", rng=Azar(), hablar=False)
    assert ocio.precio_licencia(p, lic) < int(lic.get("precio", 0)) or not lic.get("precio")
    assert any("Salcedo" in n["texto"] for n in p.poc()["noticias"]) and p.po_noticias(rng=Azar(0.99))


def test_los_niveles_de_la_opcion(robot):
    p = _partida(robot, politica_municipal="noticias")
    p.po_elecciones(forzado="vidal", rng=Azar(), hablar=False)
    assert p.po_patrullas() == 2                                 # la ciudad cambia igual
    p.dia_politica(rng=Azar())
    p.poc()["eleccion"] = p.dia + 2
    p.dia_politica(rng=Azar())
    assert p.po_en_campana() and p.po_motivo_campana()           # pero no puedes intervenir
    assert p.po_financiar(p.poc()["campana"]["cands"][0]) == ""
    p.cfg["politica_municipal"] = "no"
    assert p.po_patrullas() == 0 and p.po_factor("impuestos") == 1.0 and not p.po_noticias()


def test_la_campana(robot):
    p = _partida(robot)
    p.j.dinero = 100000
    p.dia_politica(rng=Azar())
    p.poc()["eleccion"] = p.dia + 3
    p.dia_politica(rng=Azar())
    ca = p.poc()["campana"]
    assert ca and len(ca["cands"]) >= 2 and p.po_campana_txt()
    c = ca["cands"][-1]
    a = ca["apoyo"][c]
    assert p.po_financiar(c) and ca["apoyo"][c] == a + PL.AJP("financiar_puntos")
    assert p.po_comprar_votos(c, rng=Azar(0.99)) and ca["apoyo"][c] == a + PL.AJP("financiar_puntos") + PL.AJP("comprar_puntos")
    p.po_comprar_votos(c, rng=Azar(0.0))                         # te pillan
    assert p.j.puntos_busqueda > 0
    p.limpiar_busqueda(hablar=False)
    # un escándalo con un secreto
    otro = next(x for x in ca["cands"] if x != c)
    sid = PO.persona_def(otro)["secretos"][0]["id"]
    p.po_saber(otro, sid, hablar=False)
    b = ca["apoyo"][otro]
    assert p.po_escandalo(otro, sid) and (otro not in ca["cands"] or ca["apoyo"][otro] < b)
    # de interventor, descubres la trampa
    assert p.po_interventor()
    ca["fraude"] = ca["cands"][0]
    dinero = p.j.dinero
    p.dia = p.poc()["eleccion"]
    p.dia_politica(rng=Azar())
    assert p.poc()["campana"] is None and p.poc()["resultados"] and p.j.dinero == dinero + PL.AJP.entero("interventor_paga")


def test_el_pleno(robot):
    p = _partida(robot)
    p.j.dinero = 100000
    p.po_elecciones(forzado="vidal", rng=Azar(), hablar=False)
    p.poc()["pleno"] = {"dia": p.dia, "ordenanza": "plan_seguridad", "votos": 0, "comprados": 0}
    assert p.po_pleno_txt()
    assert p.po_votar_pleno(rng=Azar(), hablar=False) is True    # la mano dura lo saca adelante
    assert any(o["id"] == "plan_seguridad" for o in p.poc()["ordenanzas"]) and p.po_patrullas() == 3
    # comprando concejales se tumba otra
    p.poc()["pleno"] = {"dia": p.dia, "ordenanza": "cierre_ocio", "votos": 0, "comprados": 0}
    t = p.po_sobornar_pleno(4, lado=-1, rng=Azar(0.99))
    assert t and p.poc()["pleno"]["votos"] == -4
    p.po_pleno_mover(-10)
    assert p.po_votar_pleno(rng=Azar(), hablar=False) is False
    # la ordenanza se acaba
    p.dia += 100
    p.dia_politica(rng=Azar())
    assert not p.poc()["ordenanzas"]


def test_con_un_alcalde_nuevo_cambian_cargos_y_precios(robot):
    p = _partida(robot)
    precio = p.po_precio("quiles")
    p.po_elecciones(forzado="vidal", rng=Azar(0.0), hablar=False)       # relevo_prob 50: con 0, todos los que tienen relevo cambian
    assert p.po_persona("quiles")["nombre"] != PO.persona_def("quiles")["nombre"]
    assert p.po_estado("ferrer")["precio_f"] != 1.0 or p.po_precio("quiles") != precio


def test_si_cae_el_alcalde_hay_elecciones_anticipadas(robot):
    p = _partida(robot)
    p.dia_politica(rng=Azar())
    p.po_saber("llanes", "contrato", hablar=False)
    p.po_prensa("llanes", "contrato")
    assert p.po_caida("llanes") and int(p.poc()["eleccion"]) <= p.dia + PL.AJP.entero("campana_dias")


@pytest.mark.parametrize("genero", ["h", "m"])
def test_hombres_y_mujeres(robot, genero):
    p = _partida(robot, genero=genero)
    p.dia_politica(rng=Azar())
    p.poc()["eleccion"] = p.dia + 2
    p.dia_politica(rng=Azar())
    t = p.po_interventor()
    assert t and "[|a]" in t                                     # la voz lo dice con el género del protagonista
    p.decir(t)
    dicho = robot.app.voz.registro[-1]
    assert ("interventora" if genero == "m" else "interventor ") in dicho and "[" not in dicho
    # las frases de las personas, con su género y sin huecos sin rellenar
    for q in PO.PERSONAS:
        for k in ("frases_chantaje_ok", "frases_debil", "frases_relevo", "frases_cae"):
            for f in PO.AJ.lista(k):
                assert "{" not in PO.huecos(f, q["genero"], n=q["nombre"], cargo=q["cargo"]), (k, f)


def test_se_guarda_y_se_carga(robot):
    p = _partida(robot)
    p.po_saber("quiles", "sobres", hablar=False)
    p.po_elecciones(forzado="rius", rng=Azar(), hablar=False)
    d = p.a_dict()
    assert d["poder_ciudad"]["alcalde"] == "rius"
    assert json.loads(json.dumps(d))


# ====================================================================== 3. la historia «La urna»
def _elegir(robot, k):
    """saltar_dialogos que, en la decisión de la historia, elige la opción k (lo demás, como siempre)."""
    from juego.menus import Dialogo

    def saltar(tope=40):
        for _ in range(tope):
            cima = robot.app.pila[-1]
            ms = robot.p.mision
            if isinstance(cima, Dialogo):
                robot.tecla(pygame.K_ESCAPE)
            elif isinstance(cima, Menu) and not cima.escapable and cima is not robot.app.pila[0]:
                es_decision = ms is not None and cima is ms.get("pantalla") and ms["def"]["pasos"][ms["paso"]]["tipo"] == "decision"
                cima.i = k if es_decision else len(cima.opciones) - 1
                robot.tecla(pygame.K_RETURN)
            else:
                return
    return saltar


def _jugar_urna(robot, monkeypatch, k, genero="h"):
    p = robot.nueva_partida(genero=genero)
    p.j.dinero = 50000
    if "m01" not in p.completadas:
        p.completadas.append("m01")
    monkeypatch.setattr(robot, "saltar_dialogos", _elegir(robot, k))
    m = {x["id"]: x for x in p.datos["misiones"]}
    for i in ("ur1", "ur2", "ur3", "ur4"):
        _jugar_mision(robot, m[i])
        robot.saltar_dialogos()
        assert i in p.completadas, i
    return p, m


def test_la_urna_tiene_sus_misiones():
    d = json.load(open("data/datos/misiones_urna.json", encoding="utf-8"))
    ids = [m["id"] for m in d["misiones"]]
    assert 5 <= len({i[:3] for i in ids} | set(ids[:4])) and len(ids) == 7
    finales = [m for m in d["misiones"] if m.get("final")]
    assert len(finales) == 3 and {m["si_opcion"] for m in finales} == {1, 2, 3}
    dec = next(p for m in d["misiones"] for p in m["pasos"] if p["tipo"] == "decision")
    assert [o.get("secreto_uso") for o in dec["opciones"]] == ["prensa", "chantaje", "vender"]


def test_la_urna_final_limpio(robot, monkeypatch):
    p, m = _jugar_urna(robot, monkeypatch, 0)
    assert p.decisiones["urna"]["opcion"] == 1 and p.po_caida("salcedo")
    _jugar_mision(robot, m["ur5a"])
    assert "ur5a" in p.completadas and p.poc()["alcalde"] == "rius" and p.decisiones["_final"]["mision"] == "ur5a"


def test_la_urna_final_del_bolsillo(robot, monkeypatch):
    p, m = _jugar_urna(robot, monkeypatch, 1, genero="m")
    assert p.decisiones["urna"]["opcion"] == 2 and any(f["de"] == "salcedo" for f in p.po_favores())
    _jugar_mision(robot, m["ur5b"])
    assert "ur5b" in p.completadas and p.poc()["alcalde"] == "salcedo" and p.decisiones["_final"]["mision"] == "ur5b"


def test_la_urna_final_mano_dura(robot, monkeypatch):
    p, m = _jugar_urna(robot, monkeypatch, 2)
    assert p.decisiones["urna"]["opcion"] == 3
    _jugar_mision(robot, m["ur5c"])
    assert "ur5c" in p.completadas and p.poc()["alcalde"] == "vidal" and p.decisiones["_final"]["mision"] == "ur5c"
    assert p.po_patrullas() == 2
