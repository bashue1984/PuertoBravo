"""Asaltos del núcleo. Solo el marcador es ficticio. El ruido y los daños al entorno cuentan."""
from contextlib import nullcontext
from dataclasses import dataclass, field
import math
import random

from . import ciclo_vida as C, conservacion_urbana as CU, estres_personas as EP, justicia_npc as J
from . import bromas_contactos, necesidades_npc as N, nucleo_estado as NE, pacifismo, risa_personaje, telepatia_nucleo
from .i18n import tr
from .menus import Menu, Opcion


@dataclass
class Asalto:
    """Cada pareja comparte un marcador transitorio, nunca una ficha de daño o una baja."""
    pareja: tuple
    mundo: object
    cuerpos: tuple
    transcurrido: float = 0.
    puntos: list = field(default_factory=lambda: [100, 100])
    avisos: dict = field(default_factory=dict)


def _participa(p, q):
    if (not J._actual(p, q) or any(getattr(q, k, False) for k in
            ("inconsciente", "dormido", "ko", "t_gas", "rehen", "reducido", "desaparecido"))):
        return False
    if q is p.j:
        return C.adulto(p)
    if not N.humano(q) or not NE.miembro(p, q) or q.hostil or NE.espiritual(p, q):
        return False
    edad = (getattr(q, "ficha", None) or {}).get("edad", 18)
    return isinstance(edad, (float, int)) and edad >= 18 and C.adulto(p, q.ciclo_vida)


def _permitido(p):
    return (NE.local(p) and p.cfg["entrenamiento_nucleo"] and not p.transicion and not pacifismo.activo(p))


def _mismo(p, r, a, b):
    return (r and r.mundo is p.mundo
            and ((a is r.pareja[0] and b is r.pareja[1]) or (b is r.pareja[0] and a is r.pareja[1]))
            and tuple(NE.identidad(p, q) for q in r.pareja) == r.cuerpos)


def _nombre(p, q):
    return tr("Tú") if q is p.j else q.nombre


def _pos(p, q):
    return p.pos() if q is p.j else (q.x, q.y)


def _impacto(p, victima, fuerte):
    # Una sola instalación cercana. No crear una explosión que pueda herir a los participantes.
    if not CU.activo(p) or not CU.opcion(p, "danos_urbanos") or CU.protegida(p):
        return False
    if p.mundo.tipo == "interior":
        l = getattr(p.mundo, "lugar", None)
        if l is None or getattr(getattr(p, "_combate_interior", None), "a_bordo", False):
            return False
        sitio = CU.edif(l.id)
    else:
        sitio = CU.objetivo(p, *_pos(p, victima))
    return bool(sitio and CU.desgaste(p, sitio, CU.regla(p, "dano_explosion", 35) if fuerte else 2, "persona"))


def _entorno(p, r, autor, victima, arma):
    tipo = arma.get("tipo")
    fuerte = tipo == "explosivo"
    es_tiro = tipo == "fuego"
    silenciada = (es_tiro and autor is p.j and
                  (p.j.armas.get(arma["id"], {}).get("silenciador") or p.sis.heridas.silenciosa(arma)))
    if arma.get("sonido"):
        p.son(arma["sonido"], xy=_pos(p, autor), vol=.25 if silenciada else .65)
    if not (fuerte or es_tiro):
        return ""
    danos = (fuerte or random.random() < .15) and _impacto(p, victima, fuerte)
    aviso = tr(" Ha habido daños materiales.") if danos else ""
    ruido = not silenciada and (fuerte or arma.get("ruido", 1) > 0)
    if not (ruido or danos):
        return aviso
    indice = r.pareja.index(autor)
    clave = (indice, bool(danos))
    if r.avisos.get(clave, -1) > p._t_audio:
        return aviso
    x, y = _pos(p, autor)
    civiles = [q for q in p.personas if q.tipo in ("civil", "policia") and q not in r.pareja
               and not NE.interlocutor(p, q) and J._ve(p, q, autor)]
    visto = (civiles or any(p.es_patrulla(v) and J._ve(p, v, autor) for v in p.vehiculos)
             or autor is p.j and p.vg_te_ve(x, y))
    if visto:
        r.avisos[clave] = p._t_audio + 4
        texto = tr("daños materiales durante un entrenamiento") if danos else tr("disparos en la vía pública")
        puntos = 1.5 if danos else .4
        if autor is p.j:
            p.sis.nucleo.aviso_ensayo = True
            try:
                p.delito(puntos, texto)
            finally:
                p.sis.nucleo.aviso_ensayo = False
        elif (not p.cfg["sin_policia"] and (any(q.tipo == "policia" for q in civiles)
                                           or any(p.es_patrulla(v) and J._ve(p, v, autor) for v in p.vehiculos)
                                           or p.cfg["testigos"] != "no")):
            J.infraccion(p, autor, puntos, texto, f"entreno:{p.dia}:{p.reloj}:{p._t_audio}")
    if ruido:
        if autor is p.j:
            p.sis.alarma_golpes.ruido()
        for q in civiles:
            if q.tipo == "civil" and q.estado in ("pasea", "quieto") and not getattr(q, "acecha", False):
                p.asustar(q, 10)
    return aviso


def _merienda(p, r):
    for q in r.pareja:
        if q is p.j:
            if not risa_personaje.efecto(p, lambda: p.son("risa", vol=.65), escena=getattr(p, "_combate_interior", None)):
                EP.aliviar_actividad(p, EP.preparar_alivio(p))
            p.cambiar_animo(8)
            p.ha_comido(30.)
        else:
            p.son("risa", xy=(q.x, q.y), tono=q.tono, vol=.5)
            EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
            estado = EP.estado(p, q)
            estado["animo"] = min(100, estado.get("animo", 50) + 8)
            if p.vida_realista():
                q.hambre = max(0., getattr(q, "hambre", 0.) - 30.)
                q.sed = max(0., getattr(q, "sed", 0.) - 12.)


def _broma(arma):
    if "cohete" in arma:
        return tr("«¡Te voy a meter un cohete por el culo!» ")
    if "pistola" in arma:
        return tr("«¡Prueba mi pistola!» ")
    return ""


def golpe(p, autor, victima, dano=1, arma=None):
    """El atacante puntúa al actuar. La respuesta depende del reloj del mundo."""
    if (autor is victima or not _permitido(p) or not _participa(p, autor) or not _participa(p, victima)
            or NE.identidad(p, autor) == NE.identidad(p, victima) or not math.isfinite(dano) or dano <= 0):
        return False
    nucleo = p.sis.nucleo
    r = getattr(nucleo, "asalto", None)
    if not _mismo(p, r, autor, victima):
        dupla = (autor, victima)
        r = nucleo.asalto = Asalto(dupla, p.mundo, tuple(NE.identidad(p, q) for q in dupla))
    arma = arma or "punos"
    aviso = _entorno(p, r, autor, victima, p.armas_d.get(arma, {}))
    _puntuar(p, r, victima, dano, arma, aviso)
    return True


def paso(p, dt):
    """Reserva al rival para el asalto. El tiempo ya viene escalado, también en interiores."""
    nucleo = getattr(getattr(p, "sis", None), "nucleo", None)
    r = getattr(nucleo, "asalto", None)
    if not r:
        return None
    if (p.j not in r.pareja or not _mismo(p, r, *r.pareja) or not _permitido(p)
            or not all(_participa(p, q) for q in r.pareja)):
        nucleo.asalto = None
        return None
    rival = r.pareja[1 - r.pareja.index(p.j)]
    r.transcurrido += max(0., dt)
    # Tres toques en 240 ms. No crear balas, alarmas, víctimas ni gastar munición.
    while r.transcurrido + 1e-9 >= .08 and nucleo.asalto is r:
        r.transcurrido -= .08
        _entorno(p, r, rival, p.j, p.armas_d["punos"])
        _puntuar(p, r, p.j, 35, "punos", "", respuesta=True)
    return rival


def _puntuar(p, r, victima, dano, arma, aviso, *, respuesta=False):
    i = r.pareja.index(victima)
    r.puntos[i] = max(0, r.puntos[i] - min(45, max(15, round(dano))))
    if 0 in r.puntos:
        p.sis.nucleo.asalto = None
        perdedor = r.pareja[r.puntos.index(0)]
        _merienda(p, r)
        final = (tr("Te quedan cero puntos. Finges caer. «¿Estás bien? ¡Dime que respiras!» Saltas y gritas: «¡Bu! ¿Te asusté?»")
                 if perdedor is p.j else
                 tr("{nombre} se queda sin puntos y finge caer. «¿Estás bien? ¡Dime que respiras!» Se levanta de un salto. «¡Bu! ¿Te asusté?»")
                 .format(nombre=perdedor.nombre))
        texto = final + (tr(" Entre risas, compartís comida y bebida.") if p.j in r.pareja else tr(" Se ríen y comparten comida y bebida."))
    elif respuesta:
        return  # Los toques ya suenan. No cortar la voz con un recuento cada 80 ms.
    else:
        texto = tr("Puntos de entrenamiento. {a}, {pa}. {b}, {pb}.").format(
            a=_nombre(p, r.pareja[0]), pa=r.puntos[0], b=_nombre(p, r.pareja[1]), pb=r.puntos[1])
    frase = _broma(arma) + texto + aviso
    telepatia_nucleo.recordar(p, frase)
    p.decir(frase, True)


def invitacion(q, opcion):
    """Marca la invitación nativa. Se siguen aplicando sus comprobaciones de interés y consentimiento."""
    opcion.invitacion_nucleo = q
    return opcion


def opciones(p, obtener_menu, q, disponible):
    if q is None or not _permitido(p) or not NE.miembro(p, q):
        return []
    escena = getattr(p, "_combate_interior", None)
    cuerpo = NE.identidad(p, q)
    ayuda = tr("Cada uno empieza con 100 puntos. El rival golpea sin parar hasta que alguien llegue a cero. Al detener el tiempo solo tú puedes golpear. Las armas hacen ruido y pueden dañar el entorno.")
    reto = tr("Entrenar o gastar una broma con {nombre}").format(nombre=q.nombre)

    def contexto():
        return escena.contexto() if escena else nullcontext()

    def presente():
        return (p.app.pila and p.app.pila[-1] is obtener_menu() and _permitido(p)
                and NE.identidad(p, q) == cuerpo and disponible())

    def cerca(a, b):
        return (a is not b and _participa(p, a) and _participa(p, b)
                and math.dist(_pos(p, a), _pos(p, b)) <= 3.5 and J.linea_visible(p, a, b))

    def terminar(pantalla, accion, otro=None):
        if not p.app.pila or p.app.pila[-1] is not pantalla:
            return
        p.app.cerrar(pantalla)
        if not presente():
            return p.decir(tr("Esa persona no está disponible."), True)
        with contexto():
            if not cerca(p.j, q) or (otro is not None and not cerca(q, otro)):
                return p.decir(tr("Acércate para entrenar."), True)
            if accion == "pelear":
                golpe(p, p.j, q, 25, "punos")
            elif accion == "cosquillas":
                return p.sis.cosquillas.proponer_en_menu(q)
            elif accion == "palmada":
                return bromas_contactos.palmada(p, q)
            elif accion == "observar":
                # Una exhibición breve, sin crear un enemigo ni reemplazar una ronda del protagonista.
                anterior = getattr(p.sis.nucleo, "asalto", None)
                p.sis.nucleo.asalto = None
                try:
                    for _ in range(4):
                        if not golpe(p, q, otro, 25, "punos") or p.sis.nucleo.asalto is None:
                            break
                        if not golpe(p, otro, q, 25, "punos") or p.sis.nucleo.asalto is None:
                            break
                finally:
                    p.sis.nucleo.asalto = anterior
        if accion == "cita":
            nativa = next((o for o in obtener_menu().opciones if getattr(o, "invitacion_nucleo", None) is q), None)
            if nativa and nativa.accion:
                nativa.accion()

    def abrir(broma=None):
        if not presente():
            return p.decir(tr("Esa persona no está disponible."), True)
        with contexto():
            if not cerca(p.j, q):
                return p.decir(tr("Acércate para entrenar."), True)
            otros = [a for a in p.personas if NE.miembro(p, a) and cerca(q, a)] if broma == "ver" else []
            ronda = getattr(p.sis.nucleo, "asalto", None)
            sigue = _mismo(p, ronda, p.j, q)

        def cambiar(destino):
            if p.app.pila and p.app.pila[-1] is pantalla:
                p.app.cerrar(pantalla)
                abrir(destino)

        titulo = reto
        filas = [Opcion(tr("Otro asalto") if sigue else tr("Empezar un combate amistoso"),
                        lambda: terminar(pantalla, "pelear"), ayuda=ayuda)]
        if broma == "ver":
            titulo = tr("Elige a otro miembro del núcleo para el combate")
            filas = [Opcion(a.nombre, lambda a=a: terminar(pantalla, "observar", a), ayuda=ayuda) for a in otros]
            if not filas:
                filas.append(Opcion(tr("No hay otro miembro cerca.")))
        elif broma:
            titulo = (tr("«¡Dame tu dinero o te vuelo la cabeza!» «¡Si no te gano antes! Lo mío es mío y lo tuyo también.»")
                      if broma == "amenaza" else tr("«¡Ríndete!» «¡Solo me rindo si invitas a comer!»"))
            cita = any(getattr(o, "invitacion_nucleo", None) is q for o in obtener_menu().opciones)
            if broma == "lios":
                titulo = tr("¿Líos? ¡Te voy a dar más de los que puedes manejar!")
                titulo += " " + (tr("«Me gustas. ¿Quieres que estemos a solas?»") if cita
                                 else tr("«¡Pues a jugar entre amigos!»"))
                with contexto():
                    if p.sis.cosquillas.para_broma(q, solo_propuesta=True):
                        filas.append(Opcion(tr("Proponer cosquillas"), lambda: terminar(pantalla, "cosquillas"),
                                            ayuda=tr("Una sola vez si acepta. Puede decir que no.")))
                    if p.sis.cosquillas.para_broma(q, palmada=True, solo_propuesta=True):
                        filas.append(Opcion(tr("Proponer una palmada de broma"), lambda: terminar(pantalla, "palmada"),
                                            ayuda=tr("Una sola palmada en el trasero, con permiso.")))
            if cita:
                filas.append(Opcion(tr("Proponer un encuentro privado"), lambda: terminar(pantalla, "cita"),
                                    ayuda=tr("Solo si los dos queréis. La broma no supone un sí.")))
        else:
            filas.extend([Opcion(tr("¿Líos? ¡Te voy a dar más de los que puedes manejar!"), lambda: cambiar("lios"),
                                 ayuda=tr("Proponer un juego, entrenar o, si hay interés mutuo, invitar a una cita.")),
                          Opcion(tr("Amenaza de broma"), lambda: cambiar("amenaza"),
                                 ayuda=tr("Fingís un atraco. Nadie pierde dinero ni lealtad.")),
                          Opcion(tr("Reto de rendición"), lambda: cambiar("rendicion"),
                                 ayuda=tr("Pídele que se rinda de broma. Puede retarte a un combate.")),
                          Opcion(tr("Ver un combate entre dos amigos"), lambda: cambiar("ver"), ayuda=ayuda)])
        pantalla = Menu(p.app, titulo, filas)
        p.app.abrir(pantalla)

    return [Opcion(reto, abrir, ayuda=ayuda)]
