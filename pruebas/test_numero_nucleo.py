"""El intercambio de números enlaza al peatón que ya se unió al núcleo."""
from juego import ciclo_vida as C, nucleo_estado as NE
from pruebas.test_nucleo_leal import partida, persona


def _peaton(p):
    q = persona(p, nombre="Luis")
    q.genero = "h"
    q.ficha.update(nombre=q.nombre, genero="h", edad=35, le_atraen="m", interes=True,
                   disponible=True, oficio="Músico", caracter="amable")
    return q


def test_numero_despues_de_invitar_al_nucleo_por_identidad(robot):
    p = partida(robot, pareja_familiar=True, mi_genero="m", atraccion="hombres")
    primero, segundo = _peaton(p), _peaton(p)
    assert p.sis.nucleo.agregar(primero) and p.sis.nucleo.agregar(segundo)
    miembro = NE.ficha(p, segundo)
    assert p.intercambiar_numero(segundo)
    pid = segundo.ficha["contacto_id"]
    assert NE.contacto(p, pid) is miembro and not NE.ficha(p, primero).get("social")
    assert C.social(p, pid)["cuerpo"] is segundo.ciclo_vida
    assert p.intercambiar_numero(segundo) and segundo.ficha["contacto_id"] == pid
    assert NE.contacto(p, pid) is miembro and len(NE.miembros(p)) == 2


def test_numero_rechazado_o_de_otro_peaton_no_enlaza_al_miembro(robot):
    p = partida(robot, pareja_familiar=True, mi_genero="m", atraccion="hombres")
    q, otro = _peaton(p), _peaton(p)
    assert p.sis.nucleo.agregar(q)
    q.ficha["interes"] = False
    assert not p.intercambiar_numero(q) and not NE.ficha(p, q).get("social")
    assert p.intercambiar_numero(otro)
    assert NE.contacto(p, otro.ficha["contacto_id"]) is None
    assert not NE.ficha(p, q).get("social")
