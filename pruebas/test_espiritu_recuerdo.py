"""La identidad espiritual se conserva al cambiar de cuerpo, sin borrar la historia."""
import copy

from juego import ciclo_vida as C, espiritu_estado as E, familia_cuidados as FC
from juego import familia_origen as FO, infancia_familia as F, menus_espiritu as ME
from juego import nucleo_estado as NE, nucleo_espiritu as NS
from juego.entidades import Persona
from juego.partida import Partida
from pruebas.test_espiritu_acciones import preparar
from pruebas.test_infancia_familia_adulta import terminar_familia
from pruebas.test_infancia_integracion import nueva
from pruebas.test_herencias_hogares import miembro_familiar, preparar as con_herencia, fallecer, conyuge
from pruebas.test_nucleo_espiritu import escenario
from pruebas.test_posesion_estado import host


def recargar(p):
    otro = Partida(p.app, guardado=copy.deepcopy(p.a_dict()))
    p.app.partida = otro
    p.app.pila[:] = [otro]
    return otro


def test_poderes_aprendidos_permiten_posesion_y_se_conservan_en_otro_retorno(robot):
    p = preparar(robot, True)
    assert p.sis.espiritu.reencarnar()
    p.j.trucos["activos"].remove("espiritu_poderes")
    p = recargar(p)
    assert not E.en_espiritu(p) and p.sis.posesion.autorizada()
    q = host(p)
    p.objetivo = q
    ME.abrir(p)
    op = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Poseer"))
    op.accion()
    assert p.sis.posesion.actor() is q
    assert p.sis.posesion.liberar()
    assert not E.en_espiritu(p)
    assert p.sis.espiritu.entrar()
    assert not E.observador(p) and p.sis.posesion.autorizada()
    assert p.sis.espiritu.reencarnar() and p.sis.posesion.autorizada()


def test_observar_no_concede_poderes_y_otro_protagonista_no_hereda_el_retorno(robot):
    p = preparar(robot)
    assert E.observador(p)
    assert p.sis.espiritu.reencarnar()
    assert not p.sis.posesion.autorizada()
    assert E.retorno(p)
    alma = p.sis.espiritu.preparar_cambio()
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 24)
    assert p.sis.espiritu.cambiar(alma)
    assert not E.retorno(p) and not p.sis.posesion.autorizada()


def test_encarna_y_titulos_desaparecen_sin_perder_contactos_ni_proteccion(robot):
    p = nueva(robot)
    s = terminar_familia(p)
    f = next(x for x in FO.registros(p) if x["parentesco"] == "madre")
    q = next(q for q, r in p._familia_actores.items() if r is f)
    f.update(confianza=95, afecto=97)
    nombre = FO.nombre(f)
    assert "tu tía" in F.resumen(s) and "(" in FC.resumen(p, f)
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert "Encarna" in F.resumen(s) and "tu tía" not in F.resumen(s)
    assert "(" not in FC.resumen(p, f) and nombre in FC.resumen(p, f)
    assert not FC.romance_permitido(p, q)
    assert p.sis.espiritu.reencarnar()
    p = recargar(p)
    otro = next(x for x in FO.registros(p) if x["id"] == f["id"])
    assert (otro["confianza"], otro["afecto"], otro["parentesco"]) == (95, 97, "madre")
    assert "(" not in FC.resumen(p, otro)
    assert any(k.get("familia_id") == otro["id"] and k["nombre"] == nombre
               and k["oficio"] != "Familia" for k in p.j.conocidos), p.j.conocidos


def test_ficha_de_llamada_y_arbol_usaran_nombres_y_conservaran_el_carino(robot):
    p = preparar(robot, True)
    p.cfg["familia_prota"] = True
    p.j.personaje = "dani"
    fp = p.sis.familia_prota
    x = fp.miembro("madre")
    fp.reg(x)["carino"] = 84
    assert fp.quien(x) == x["nombre"]
    assert p.sis.espiritu.reencarnar()
    assert fp.reg(x)["carino"] == 84
    assert x["nombre"] in p.sis.historia_mas.arbol()
    assert not any("tu madre" in l for l in p.sis.historia_mas.arbol())


def test_nucleo_conserva_sus_poderes_tras_reencarnarse_sin_contagiar_a_otro(robot):
    p, q, r = escenario(robot)
    assert not NE.compartido(p, q, "invencible")
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    assert not NE.espiritual(p, q)
    assert NE.limitar_dano(p, q, 31) == 0
    assert NE.inmune(p, q) and NE.compartido(p, q, "sin_necesidades")
    otro = host(p)
    assert not NE.compartido(p, otro, "invencible")
    p = recargar(p)
    assert NE.compartido(p, r["cuerpo"], "invencible")


def test_arbol_adulto_y_observador_recuerda_a_los_padres_espirituales_y_la_boda(robot):
    p = nueva(robot)
    terminar_familia(p)
    p.j.pareja = "contacto_ana"
    p.j.relaciones[p.j.pareja] = {"contacto": {"id": "contacto_ana", "nombre": "Ana", "genero": "m", "edad": 28},
                                  "compromiso": "casados", "confianza": 87}
    def leer(menu):
        next(o for o in menu.opciones if o.texto == "Tu árbol de familia").accion()
        arbol = p.app.pila[-1]
        assert arbol.espiritu and all(o.accion is None for o in arbol.opciones if o.texto != "Volver")
        p.app.pila[:] = [p]
        return [o.texto for o in arbol.opciones]
    antes = leer(ME.abrir(p))
    assert any("madre" in l.lower() for l in antes)
    assert not any("Diosa Madre" in l for l in antes)
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert E.observador(p)
    lineas = leer(ME.movil_observador(p))
    assert lineas[:2] == ["Madre: Diosa Madre", "Padre: Dios Padre"]
    assert "Ana: tu esposa" in lineas
    assert not any("tu tía" in l or "tu madre" in l for l in lineas)
    for _ in range(2):
        assert p.sis.espiritu.reencarnar()
        p = recargar(p)
        despues = leer(ME.abrir(p))
        assert despues[:2] == lineas[:2] and "Ana: tu esposa" in despues
        assert p.j.relaciones["contacto_ana"]["compromiso"] == "casados"
        assert p.sis.espiritu.entrar()


def test_vinculos_de_un_miembro_cambian_solo_para_el_y_no_su_historia(robot):
    p, f, q = miembro_familiar(robot, "madre")
    padre = next(x for x in FO.registros(p) if x["parentesco"] == "padre")
    h = p.sis.herencias_hogares
    assert h.familiar("familia", f["id"], f) and not E.retorno(p)
    assert NS.entrar(p, q)
    assert not h.familiar("familia", f["id"], f)
    assert h.familiar("familia", padre["id"], padre)
    assert NS.reencarnar(p, q)
    assert "(" not in FC.resumen(p, f) and "(" in FC.resumen(p, padre)
    assert not FC.romance_permitido(p, q) and f["confianza"] == 100
    assert not E.retorno(p) and not h.familiar("familia", f["id"], f)
    assert not p.sis.posesion.autorizada()


def test_sin_parentesco_no_hay_herencia_automatica_ni_relevo_de_hijos(robot):
    p, fs = con_herencia(robot)
    terminar_familia(p)
    f = fs["tutora"]
    f["confianza"] = 100
    hospital = p.lugares["hospital"]
    p.j.x, p.j.y = hospital.x, hospital.y
    hijo = FC.adoptar(p, hospital, "Félix")
    assert hijo["id"] in {r["id"] for r in C.hijos(p)}
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert hijo["id"] not in {r["id"] for r in C.hijos(p)}
    assert not p.sis.nucleo.ultima_decision(f["cuerpo"], f)
    assert p.sis.espiritu.reencarnar()
    assert FO.nombre(hijo) in p.sis.historia_mas.arbol()
    fallecer(p, f)
    assert "casa_tutora_familia" not in p.j.propiedades


def test_se_mantiene_la_herencia_del_conyuge(robot):
    p, pers, r, l = conyuge(robot)
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert p.sis.espiritu.reencarnar()
    assert p.sis.herencias_hogares.familiar("sociales", r["id"], r)
    assert p.j.relaciones[pers["id"]]["compromiso"] == "casados"
    fallecer(p, r)
    assert p.j.propiedades.count(l.id) == 1


def test_presencia_y_bendicion_en_forma_fisica_no_cambian_el_mando(robot):
    p, q, r = escenario(robot)
    assert p.sis.espiritu.reencarnar()
    p.j.trucos["activos"].clear()
    guardia = Persona("policia", p.j.x + 1, p.j.y, "Agente")
    p.personas.append(guardia)
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert guardia.estado == "huye"
    assert p.sis.posesion.entrar(q) and p.sis.posesion.supervisando()
    assert r["visitas_espiritu"] == 1
    assert p.sis.posesion.liberar()
    assert not E.en_espiritu(p) and not NE.retorno(p, q)


def test_el_arbol_del_prologo_muestra_nombres_sin_desbloquear_poderes(robot):
    p = nueva(robot)
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Tu familia y sus edades").accion()
    menu = p.app.pila[-1]
    next(o for o in menu.opciones if o.texto == "Tu árbol de familia").accion()
    lineas = [o.texto for o in p.app.pila[-1].opciones]
    assert "Encarna, tu tía" in lineas
    madre = next(f for f in FO.registros(p) if f["parentesco"] == "madre")
    assert FO.nombre(madre) + ": Madre" in lineas
    assert not E.retorno(p) and not E.poderes(p)
