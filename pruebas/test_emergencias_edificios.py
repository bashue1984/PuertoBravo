"""La dirección de la puerta no prueba que el transeúnte se encuentre dentro."""
import pygame

from juego import emergencias_edificios as EE, conservacion_urbana as CU, incendios_persistentes as F
from juego.entidades import Persona
from pruebas.test_combate_interiores import preparar, ocupante, abrir
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import miembro, partida
from juego import menus_partidas as MP, impactos_urbanos as IU, necesidades_npc as N, riesgo_exterior as RE
from juego import estado_redes as ER, siniestros_urbanos as SU


def test_ruina_lejos_solo_interiores_sin_culpar_y_una_vez(robot):
    p, l = preparar(robot)
    k = CU.edif(l.id)
    dentro = ocupante(p, l, "civil")
    fuera = Persona("civil", l.x, l.y)
    p.personas.append(fuera)
    otro = ocupante(p, next(x for x in CU.inmuebles(p) if x is not l), "civil")
    salio = ocupante(p, l, "civil")
    p.j.x, p.j.y = l.x + 100, l.y + 100
    puntos = p.j.puntos_busqueda
    assert CU.desgaste(p, k, 100, "uso") == 100
    p._vc_fuegos_paso(29.)
    assert not dentro.muerto
    salio.necesidades_lugar = salio.necesidades_mapa = None
    p._vc_fuegos_paso(1.)
    assert dentro.muerto and not fuera.muerto and not otro.muerto and not salio.muerto
    assert p.j.puntos_busqueda == puntos and not getattr(dentro, "_causa_baja_jugador", False)
    nuevo = ocupante(p, l, "civil")
    EE.paso(p, 31.)
    assert not nuevo.muerto
    assert CU.reparar(p, k) == 100
    CU.desgaste(p, k, 100, "uso")
    EE.paso(p, 31.)
    assert nuevo.muerto


def test_foco_en_la_puerta_extincion_reinicio_y_averia(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    assert EE.incendio(p, "nudo", l.x, l.y)
    assert not EE.incendio(p, "nudo", l.x, l.y)
    EE.paso(p, 29.)
    p.vc_apagar(p.vc_fuegos[0])
    EE.paso(p, 10.)
    assert not q.muerto and CU.salud(p, CU.edif(l.id)) == 100
    assert EE.incendio(p, "nudo", l.x, l.y)
    EE.paso(p, 28.)
    assert not q.muerto
    EE.paso(p, 2.)
    assert q.muerto and not p.j.puntos_busqueda and not CU.abierto(p, CU.edif(l.id))
    CU.reparar(p, "nudo")
    assert not p.vc_fuegos


def test_escape_salva_al_jugador_el_incendio_sigue_en_la_sala(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    p.cfg["invulnerable"] = False
    sala = abrir(p, l)
    with sala.contexto():
        assert p.vc_incendio(58., 58., l.nombre, forzar=True)
    robot.frames(2, dt=.05)
    assert EE.alarma(sala)
    robot.tecla(pygame.K_F1)
    assert "Escape" in str(robot.dicho())
    robot.tecla(pygame.K_ESCAPE)
    assert sala.terminada and p.app.pila[-1] is p
    EE.paso(p, 31.)
    assert q.muerto and p.j.salud == 100 and not p.j.stats["muertes"]


def test_alarma_obra_reparacion_y_desactivacion(robot):
    p, l = preparar(robot)
    k = CU.edif(l.id)
    q = ocupante(p, l, "civil")
    s = abrir(p, l)
    CU.desgaste(p, k, 100, "uso")
    EE.paso(p, 20., escena=s)
    assert EE.alarma(s)
    CU.reparar(p, k)
    EE.paso(p, 15., escena=s)
    assert not EE.alarma(s) and not q.muerto
    CU.desgaste(p, k, 100, "uso")
    p.cfg["emergencias_edificios"] = False
    EE.paso(p, 35., escena=s)
    assert not q.muerto
    p.cfg["emergencias_edificios"] = True
    EE.paso(p, 35., escena=s)
    assert q.muerto and p.j.salud == 100 and not p.j.stats["muertes"]


def test_derrumbe_mata_al_jugador_por_via_nativa(robot):
    p, l = preparar(robot)
    p.cfg["invulnerable"] = False
    s = abrir(p, l)
    CU.desgaste(p, CU.edif(l.id), 100, "uso")
    EE.paso(p, 29., escena=s)
    assert p.j.salud == 100 and not p.j.stats["muertes"]
    EE.paso(p, 1., escena=s)
    assert s.terminada and p.j.stats["muertes"] == 1


def test_llamas_propagables_reales_y_apagadas(robot):
    p, l = preparar(robot)
    _poner(p, "fuego_propagable")
    p.j.x, p.j.y = l.x + 100, l.y + 100
    q = ocupante(p, l, "civil")
    assert F.ignite(p, l.x, l.y, owner=None)
    F.step(p, .25)
    EE.paso(p, 25.)
    assert F.extinguish(p, l.x, l.y)
    EE.paso(p, 10.)
    assert not q.muerto
    assert F.ignite(p, l.x, l.y, owner=None)
    F.step(p, .25)
    EE.paso(p, 31.)
    assert q.muerto and not p.j.puntos_busqueda


def test_guardado_foco_y_plazo_sin_recrear_despues_de_apagar(robot):
    p, l = preparar(robot)
    assert EE.incendio(p, "centralita", l.x, l.y)
    p._vc_fuegos_paso(12.)
    assert IU.cierre(p, l, cliente=True)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    p = p.app.partida
    l = p.mundo.lugares[l.id]
    q = ocupante(p, l, "civil")
    EE.paso(p, 17.)
    assert len(p.vc_fuegos) == 1 and not q.muerto
    EE.paso(p, 1.)
    assert q.muerto
    p.vc_apagar(p.vc_fuegos[0])
    EE.paso(p, 1.)
    assert not p.vc_fuegos


def test_proteccion_del_nucleo_y_cliente_que_sale(robot):
    p = partida(robot)
    l = next(x for x in CU.inmuebles(p) if x.tipo == "tienda")
    q = miembro(p)
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    cliente = ocupante(p, l, "civil")
    cliente.necesidades_npc = {"fase": "cuidado", "retorno": {"xy": [l.x, l.y]}}
    otro = ocupante(p, l, "civil")
    _poner(p, "invencible")
    CU.desgaste(p, CU.edif(l.id), 100, "uso")
    EE.paso(p, 1.)
    assert cliente.necesidades_npc["fase"] == "salir"
    N._cuerpo(p, cliente, 0.)
    EE.paso(p, 29.)
    assert not q.muerto and not cliente.muerto and otro.muerto


def test_aviso_de_negocio_y_servicio_de_bomberos(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    p.j.clientela.avisos.append({"tipo": "incendio", "local": l.id})
    EE.paso(p, 25.)
    p.j.clientela.avisos.clear()
    EE.paso(p, 10.)
    assert not q.muerto and not IU.cierre(p, l)
    p.trabajo = {"tipo": "bomberos", "lugar": l}
    EE.paso(p, 30.)
    assert q.muerto


def test_visita_real_sale_y_cuerpo_inmovilizado_queda_en_la_sala(robot):
    p, l = preparar(robot)
    p.cfg["horarios"] = "apagado"
    libre, atrapado = Persona("civil", l.x, l.y), Persona("civil", l.x, l.y)
    p.personas.extend((libre, atrapado))
    visitas = p.sis.interiores_fisicos.visitas
    for q in (libre, atrapado):
        visitas._programar(l, q)
    visitas._exterior(.05)
    assert libre._visita_local == atrapado._visita_local == "dentro"
    s = abrir(p, l)
    visitas.preparar(s)
    assert libre in s.visitantes and atrapado in s.visitantes
    atrapado.rehen = True
    with s.contexto():
        assert EE.incendio(p, "centralita", l.x, l.y)
        assert not p.vc_fuegos
    assert len(p.vc_fuegos) == 1 and not s.fuegos
    EE.paso(p, .25, escena=s)
    assert visitas.rutas[libre]["regreso"] and not visitas.rutas[atrapado]["regreso"]
    with s.contexto():
        visitas.paso(s, .05)
    visitas.despues(s, .05)
    assert libre not in s.visitantes and atrapado in s.visitantes
    EE.paso(p, 30., escena=s)
    assert not libre.muerto and atrapado.muerto and p.j.salud == 100


def test_llama_breve_en_la_puerta_no_dura_para_siempre_al_entrar(robot):
    p, l = preparar(robot)
    _poner(p, "armas_incendio")
    q = ocupante(p, l, "civil")
    assert F.ignite(p, l.x, l.y, duration=4, owner=None)
    F.step(p, .25)
    s = abrir(p, l)
    EE.paso(p, 1., escena=s)
    assert EE.alarma(s)
    EE.paso(p, 30., escena=s)
    assert not EE.alarma(s) and not q.muerto and not F._state(p)["flames"]


def test_catastrofe_en_varias_manzanas_muerte_del_jugador_no_corta_las_bajas(robot, monkeypatch):
    p, l = preparar(robot)
    p.cfg["invulnerable"] = False
    sitios = [l] + [x for x in CU.inmuebles(p) if x is not l][:24]
    victimas = [ocupante(p, x, "civil") for x in sitios for _ in range(2)]
    assert len(victimas) == 50
    atendidas = []
    herir = p.herir_por_otro

    def registrar(q, dano, autor):
        atendidas.append(q)
        return herir(q, dano, autor)

    monkeypatch.setattr(p, "herir_por_otro", registrar)
    s = abrir(p, l)
    for x in sitios:
        CU.desgaste(p, CU.edif(x.id), 100, "desastre")
    assert EE.incendio(p, "centralita", l.x, l.y)
    EE.paso(p, 29., escena=s)
    assert all(not q.muerto for q in victimas)
    EE.paso(p, 1., escena=s)
    assert s.terminada and p.j.stats["muertes"] == 1
    assert len(atendidas) == len(victimas) and set(atendidas) == set(victimas)
    assert all(q.muerto for q in victimas) and not p.j.puntos_busqueda


def test_nucleo_sin_invencibilidad_en_sala_y_junto_a_incendio_de_red(robot):
    p = partida(robot, invulnerable=False, bomberos_acuden=False)
    l = next(x for x in CU.inmuebles(p) if x.tipo == "tienda")
    q = miembro(p)
    q.x, q.y = l.x, l.y
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    otro = ocupante(p, l, "civil")
    assert not p.truco("invencible")
    CU.desgaste(p, CU.edif(l.id), 100, "desastre")
    EE.paso(p, 30.)
    assert otro.muerto and not q.muerto
    q.necesidades_lugar = q.necesidades_mapa = None
    q.salud = 1
    vecino = Persona("civil", l.x, l.y)
    vecino.salud = 1
    p.personas.append(vecino)
    assert EE.incendio(p, "linea", l.x, l.y)
    p._vc_fuegos_paso(.25)
    assert vecino.muerto and not q.muerto and q.salud == 1


def test_plan_previo_y_refugio_en_el_ultimo_instante_salvan_sin_reparar(robot):
    p, l = preparar(robot)
    p.cfg["invulnerable"] = False
    otro = next(x for x in CU.inmuebles(p) if x is not l)
    dentro, vecino = ocupante(p, l, "civil"), ocupante(p, otro, "civil")
    s = abrir(p, l)
    k, otro_k = CU.edif(l.id), CU.edif(otro.id)
    for clave in (k, otro_k):
        CU.desgaste(p, clave, 100, "desastre")
    RE.aviso(p, "terremoto", [k, otro_k])
    RE.refugio(p, [otro_k])
    EE.paso(p, 29., escena=s)
    assert EE.alarma(s)
    RE.refugio(p)
    EE.paso(p, 1., escena=s)
    assert not dentro.muerto and not vecino.muerto and p.j.salud == 100
    assert not CU.abierto(p, k) and not CU.abierto(p, otro_k)
    CU.reparar(p, otro_k)
    CU.desgaste(p, otro_k, 100, "desastre")
    EE.paso(p, 30., escena=s)
    assert vecino.muerto and not dentro.muerto


def test_mapa_blindado_ni_colapsa_ni_conserva_focos_anteriores(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    k = CU.edif(l.id)
    assert EE.incendio(p, "centralita", l.x, l.y)
    EE.paso(p, 23.)
    d = CU.datos(p)
    d.update(propiedad=True, blindaje=True)
    assert CU.protegida(p) and not EE.incendio(p, "linea", l.x, l.y)
    assert not SU.desastre(p, "terremoto", 15) and not SU.explosion(p, l.x, l.y)
    assert not CU.desgaste(p, k, 100, "desastre")
    EE.paso(p, 30.)
    assert not q.muerto and not p.vc_fuegos and not d.get("emergencias") and not d.get("focos")


def test_terremoto_real_las_victimas_en_calle_e_interior_comparten_plazo(robot):
    p, _ = preparar(robot)
    p.cfg["invulnerable"] = False
    _poner(p, "invencible")
    afectados = SU.desastre(p, "terremoto", 15)
    siniestrados = [l for l in CU.inmuebles(p) if CU.edif(l.id) in afectados and not CU.salud(p, CU.edif(l.id))]
    assert len(siniestrados) >= 2
    dentro = [ocupante(p, l, "civil") for l in siniestrados]
    l = siniestrados[0]
    fuera = Persona("civil", l.x, l.y)
    p.personas.append(fuera)
    p.j.x, p.j.y = l.x, l.y
    RE.aviso(p, "terremoto", afectados)
    EE.paso(p, 29.)
    assert not fuera.muerto and all(not q.muerto for q in dentro)
    EE.paso(p, 1.)
    assert fuera.muerto and all(q.muerto for q in dentro)
    assert p.j.salud == 100 and not p.j.puntos_busqueda


def test_averia_sin_edificios_tambien_vence_el_plazo_exterior(robot):
    p, _ = preparar(robot)
    q = Persona("civil", *ER.punto(p, "linea"))
    p.personas.append(q)
    CU.desgaste(p, "linea", 100, "desastre")
    RE.aviso(p, "terremoto", ["linea"])
    assert not CU.datos(p).get("emergencias")
    p._vc_fuegos_paso(30.)
    assert q.muerto and not p.j.puntos_busqueda
