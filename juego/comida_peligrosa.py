"""Raciones reales: vuelo, soborno, consumo y consecuencias ficticias con autoría."""
import copy

from . import nucleo_estado as NE
import math
import random
import uuid

from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .i18n import tr
from . import comida_lotes as L, ciclo_vida as C, espiritu as S
from . import necesidades_npc as N, equipo_especial as E, trucos_armas as A
from . import defensa_propia as D, riesgos_persistentes as R, justicia_npc as J
from . import seleccion_robo as SR, policia_golpes as PG, pacifismo
from . import botanica_comunidad as BC, alimentos_infinitos as AI

AJ = Ajustes("comida_peligrosa", {
    "precio_alterar": 50, "alcance": 20, "velocidad": 20, "cadencia": .6,
    "radio_impacto": 2, "precision": .9, "aceptacion": .7, "minutos_comer": 1,
    "minutos_efecto": 2, "minutos_enjambre": 1, "duracion": 20,
    "dano_minuto": 10, "radio_testigos": 25,
}, cero=("precio_alterar", "precision", "aceptacion"))


def _num(v, defecto=0.):
    try:
        n = float(v)
        return n if math.isfinite(n) else defecto
    except (ValueError, TypeError, OverflowError):
        return defecto


def _no(p, texto):
    p.son("error", cat="interfaz")
    p.decir(texto, True)
    return False


def _cuerpo(p):
    return C.cuerpo(p).get("id")


def permitido(p):
    return (L.activo(p) and p.app.partida is p and not S.observador(p)
            and not p.sis.infancia.activa() and C.edad(p) >= 18
            and not C.cuerpo(p).get("muerto") and p.j.salud > 0)


def puede_lanzar(p):
    return (not p.transicion and not E.incapacitado(p, p.j)
            and p.sis.salud_social.puede_combatir()
            and not (PG.activo(p) and p.pd_en_golpe() and p.t < getattr(p, "pd_t_aturdido", -99.)))


def _tiene(p, lote):
    return (isinstance(lote, dict) and any(x is lote for x in p.j.encima)
            and int(lote.get("n", 0)) > 0 and L.alimento(p, lote))


def _extraer(p, lote, *, descartar=False):
    """Solo una ración; la copia no borra ni extiende su fecha de caducidad."""
    porcion = copy.deepcopy(lote)
    porcion["n"] = 1
    if descartar:
        lote["n"] = int(lote["n"]) - 1
        if lote["n"] <= 0:
            p.j.encima.remove(lote)
    else:
        AI.gastar(p, p.j.encima, lote)
    return porcion


def _estado(q):
    e = E.estado(q)
    if not isinstance(e.get("comida_peligrosa"), dict):
        e["comida_peligrosa"] = {}
    return e["comida_peligrosa"]


def _propio(p, q):
    estado = _estado(q)
    receptor = C.cuerpo(p, q).get("id")
    if estado.get("receptor") != receptor:
        cautela = estado.get("cautela") is True
        estado.clear()
        if cautela:
            estado["cautela"] = True
    estado["receptor"] = receptor
    return estado


def _vivo(p, q, visible=True):
    return (N.humano(q) and getattr(q, "mapa", p.mundo.id) == p.mundo.id and any(q is x for x in N.actores(p))
            and (not visible or not N.oculto(p, q)) and not getattr(q, "inofensivo", False)
            and not getattr(q, "deportivo", False) and C.edad(p, q) >= 18)


def _fuente(p, q=None):
    return {"jugador": True, "cuerpo": _cuerpo(p), "nombre": p.j.nombre,
            "defensa": D.legitima(p, q), "evento": "comida:" + uuid.uuid4().hex,
            "testigo": R.mine_observed(p, *A.posicion(p, q)) if q is not None else False}

def observar_comida(p, q):
    """Recibo opaco de custodia; no crea comida ni transfiere todavía."""
    comida = E.estado(q).get("comida_peligrosa", {}).get("comida") if _vivo(p, q, visible=False) else None
    if (not isinstance(comida, dict) or comida.get("porcion", {}).get("n") != 1
            or _estado(q).get("receptor") != C.cuerpo(p, q).get("id")):
        return None
    return {"partida": p, "jugador": p.j, "cuerpo": _cuerpo(p), "mapa": p.mundo,
            "objetivo": q, "identidad": E.fuente_id(q), "receptor": C.cuerpo(p, q).get("id"), "comida": comida, "usado": False}


def robar_comida(p, recibo):
    """Transfiere una custodia real con capacidad nativa y cancela ese consumo."""
    if pacifismo.activo(p) or not isinstance(recibo, dict) or recibo.get("usado"):
        return False
    recibo["usado"] = True
    q, comida = recibo.get("objetivo"), recibo.get("comida")
    if (not permitido(p) or recibo.get("partida") is not p or recibo.get("jugador") is not p.j
            or recibo.get("cuerpo") != _cuerpo(p) or recibo.get("mapa") is not p.mundo
            or not _vivo(p, q, visible=False) or E.fuente_id(q) != recibo.get("identidad")
            or C.cuerpo(p, q).get("id") != recibo.get("receptor")
            or _estado(q).get("comida") is not comida or comida.get("porcion", {}).get("n") != 1
            or p.encima_cabe(1) < 1):
        return False
    porcion = copy.deepcopy(comida["porcion"])
    _estado(q).pop("comida")
    p._meter(p.j.encima, porcion)
    return True


@registrar
class ComidaPeligrosa(Subsistema):
    nombre = "comida_peligrosa"

    def conectar(self, eventos):
        eventos.escuchar("jugador", self.vuelos)
        eventos.escuchar("tiempo", self.tiempo)
        eventos.escuchar("dia_nuevo", self.dia_nuevo)

    def dia_nuevo(self, dia):
        # En otra época el presente puede estar en pausa sin ejecutar dia_trucos.
        AI.dia(self.p)

    def receptor_valido(self, q, estado):
        return estado.get("receptor") == C.cuerpo(self.p, q).get("id")

    def permitido(self):
        return permitido(self.p)

    def libro(self):
        e = self.j.comunidad.comida
        if not isinstance(e, dict) or e.get("v") != 1:
            e = {"v": 1, "mapas": {}}
            self.j.comunidad.comida = e
        return e

    def estropear(self, lote):
        p = self.p
        if not BC.disponible(p) or pacifismo.avisar(p):
            return False
        if not _tiene(p, lote):
            return _no(p, tr("Esa ración ya no está en tu inventario."))
        if L.caducado(p, lote):
            return _no(p, tr("Esa ración ya está podrida."))
        if AI.activo(p) and not p.encima_cabe():
            return _no(p, tr("No cabe otra ración en tu bolsa."))
        porcion = _extraer(p, lote)
        porcion["cad"] = int(p.dia) - 1 or -1  # el cero significa que nunca caduca
        p._meter(p.j.encima, porcion)
        p.son("notificacion", cat="interfaz")
        p.decir(tr("Una ración se ha echado a perder. Sigue en tu bolsa."), True)
        return True

    def maldecir(self, lote):
        return self.alterar(lote, maldicion=True)

    def marcar(self, porcion):
        porcion["comida_alterada"] = {"id": str(uuid.uuid4()), "autor": _cuerpo(self.p), "nombre": self.j.nombre}

    def alterar(self, lote, *, maldicion=False):
        p = self.p
        precio = 0 if maldicion else AJ.entero("precio_alterar")
        if not permitido(p) or pacifismo.avisar(p):
            return False
        if maldicion and not BC.desbloqueada(p):
            return _no(p, tr("Aún no has desbloqueado la maldición brava en el diario de la granja."))
        if not _tiene(p, lote):
            return _no(p, tr("Esa ración ya no está en tu inventario."))
        if L.maldita(lote):
            return _no(p, tr("Esa ración ya tiene la maldición brava."))
        if L.envenenado(lote):
            return _no(p, tr("Esa ración ya está envenenada."))
        if precio and p.j.dinero < precio:
            return _no(p, tr("Necesitas {precio} euros para envenenar una ración.").format(precio=precio))
        if AI.activo(p) and not p.encima_cabe():
            return _no(p, tr("No cabe otra ración en tu bolsa."))
        porcion = _extraer(p, lote)
        self.marcar(porcion)
        if maldicion:
            porcion["comida_alterada"]["tipo"] = "maldicion_brava"
        p.j.dinero -= precio
        p._meter(p.j.encima, porcion)
        if maldicion:
            p.son("notificacion", cat="interfaz")
            p.decir(tr("Una ración queda bajo la maldición brava. Su fecha de caducidad no cambia."), True)
            return True
        p.son("dinero", cat="interfaz")
        p.decir(tr("Una ración queda envenenada. Su fecha de caducidad no cambia."), True)
        return True

    def tirar(self, lote):
        if not permitido(self.p) or not _tiene(self.p, lote):
            return False
        _extraer(self.p, lote, descartar=True)
        self.j.stats["comida_tirada"] = self.j.stats.get("comida_tirada", 0) + 1
        self.p.decir(tr("Tiras una ración."), True)
        return True

    def lanzar(self, lote):
        p, q = self.p, SR.obtener_seleccion(self.p)
        if not permitido(p) or pacifismo.avisar(p):
            return False
        if not puede_lanzar(p):
            return _no(p, tr("Ahora no puedes lanzar comida."))
        if not _tiene(p, lote):
            return _no(p, tr("Esa ración ya no está en tu inventario."))
        if not _vivo(p, q):
            return _no(p, tr("Selecciona una persona viva con Q, Tabulador o B."))
        if p.j.t_ataque > 0:
            return _no(p, tr("Espera a terminar el lanzamiento anterior."))
        origen, destino = A.posicion(p), A.posicion(p, q)
        alcance = A.activo(p, "alcance_mapa")
        distancia = math.dist(origen, destino)
        if not alcance and distancia > AJ("alcance"):
            p.decir(tr("El objetivo está fuera del alcance de la comida."), True)
            return False
        if p.rendido:
            if p.pd_en_golpe() and PG.activo(p):
                p.pd_escalar("rendicion")
            p._romper_rendicion(tr("Atacas con las manos arriba: se acabó la rendición."))
        p._t_ultimo_ataque = p.t
        porcion = _extraer(p, lote)
        fuente = _fuente(p, q)
        fuente["defensa"] = D.iniciar(p, q)
        vuelo = {"id": str(uuid.uuid4()), "objetivo": E.fuente_id(q), "receptor": C.cuerpo(p, q).get("id"), "porcion": porcion,
                 "origen": list(origen), "pos": list(origen), "destino": list(destino),
                 "queda": max(.05, distancia / AJ("velocidad")), "fuente": fuente, "alcance": alcance}
        self.libro()["mapas"].setdefault(p.mundo.id, []).append(vuelo)
        p.j.t_ataque = AJ("cadencia")
        p.son("lanzar", vol=.7)
        p.decir(tr("Lanzas una ración hacia {nombre}.").format(nombre=q.nombre), True)
        return True

    def vuelos(self, dt):
        p = self.p
        if p.app.partida is not p or not L.activo(p) or _num(dt) <= 0:
            return
        filas = self.j.comunidad.comida.get("mapas", {}).get(p.mundo.id, [])
        for e in list(filas):
            paso = min(_num(dt), _num(e.get("queda")))
            if paso <= 0:
                filas.remove(e)
                continue
            f = paso / e["queda"]
            e["pos"] = [a + (b-a)*f for a, b in zip(e["pos"], e["destino"])]
            e["queda"] = max(0., e["queda"] - paso)
            if e["queda"] > 0:
                continue
            filas.remove(e)
            q = E.resolver_fuente(p, e["objetivo"])
            if (pacifismo.activo(p) or not _vivo(p, q) or C.cuerpo(p, q).get("id") != e["receptor"]
                    or math.dist(A.posicion(p, q), e["destino"]) > AJ("radio_impacto")
                    or random.random() > AJ("precision")):
                p.decir(tr("La ración cae al suelo sin alcanzar a nadie."))
                continue
            self.impacto(q, e)
            if p.app.partida is not p:
                return

    def impacto(self, q, e):
        p = self.p
        autor = e.get("fuente", {}).get("cuerpo")
        if NE.unidos(p, p.j if autor == _cuerpo(p) else autor, q):
            return
        estado = _propio(p, q)
        # Se decide por experiencias observadas, no por información secreta del lote.
        acepta = not estado.get("cautela") and not estado.get("comida") and random.random() < AJ("aceptacion")
        fuente = copy.deepcopy(e["fuente"])
        fuente["testigo"] = bool(fuente.get("testigo") or R.mine_observed(p, *A.posicion(p, q)))
        if acepta:
            estado["comida"] = {"porcion": copy.deepcopy(e["porcion"]), "fuente": fuente,
                                "queda": AJ("minutos_comer")}
            p.decir(tr("{nombre} cree que es un soborno y se dispone a comer la ración.").format(nombre=q.nombre))
        else:
            estado.setdefault("efectos", []).append({"id": e["id"], "tipo": "enjambre", "fuente": fuente,
                                                     "espera": AJ("minutos_enjambre"), "resta": AJ("duracion")})
            p.decir(tr("{nombre} rechaza la comida; se le queda pegada y atrae un enjambre.").format(nombre=q.nombre))

    def consumida(self, q, lote, fuente=None):
        p = self.p
        if not L.activo(p) or not (L.alterada(lote) or L.caducado(p, lote)):
            return False
        if q is not p.j and fuente and fuente.get("jugador") and pacifismo.activo(p):
            return False
        if NE.inmune(p, q) or (q is p.j and (S.en_espiritu(p) or p.truco("inmortal") or p.truco("inmunidad_enfermedades"))):
            return False
        if fuente is None:
            marca = lote.get("comida_alterada", {})
            fuente = _fuente(p)
            fuente["cuerpo"] = marca.get("autor", _cuerpo(p))
            fuente["nombre"] = marca.get("nombre", p.j.nombre)
        autor = p.j if fuente.get("cuerpo") == _cuerpo(p) else fuente.get("cuerpo")
        if NE.unidos(p, autor, q):
            return False
        if L.maldita(lote):
            if (not permitido(p) or pacifismo.activo(p)
                    or (q is not p.j and not _vivo(p, q, visible=False))):
                return False
            propio = autor is p.j and fuente.get("jugador") is True
            if not C.infectar(p, q, origen="maldicion_brava", causa_jugador=propio, autor=fuente.get("cuerpo")):
                return False
            if q is not p.j:
                self.aprender(q)
                if propio and fuente.get("testigo") and not fuente.get("defensa"):
                    with J.con_evento(p, fuente.get("evento"), testigo=True):
                        p.delito(2, tr("usar la maldición brava"), siempre=True, victima=q)
            p.decir(tr("La maldición brava se activa. Su efecto es la fiebre brava del juego."))
            return True
        estado = _propio(p, q)
        estado.setdefault("efectos", []).append({
            "id": str(uuid.uuid4()), "tipo": "veneno" if L.envenenado(lote) else "podrida",
            "fuente": copy.deepcopy(fuente), "espera": AJ("minutos_efecto"), "resta": AJ("duracion")})
        return True

    def aprender(self, victima):
        p = self.p
        for q in N.actores(p):
            if (q is victima or math.dist(A.posicion(p, q), A.posicion(p, victima)) <= AJ("radio_testigos")
                    and J.linea_visible(p, q, victima)):
                _propio(p, q)["cautela"] = True

    def dano_pendiente(self, q):
        """Solo el efecto vencido que este sistema está aplicando ahora."""
        dato = getattr(self, "_dano_actual", None)
        if not isinstance(dato, tuple) or len(dato) != 2 or dato[0] is not q:
            return False
        efecto = dato[1]
        estado = getattr(q, "equipo_especial", {}).get("comida_peligrosa", {})
        return (self.p.app.partida is self.p and L.activo(self.p) and _vivo(self.p, q, visible=False)
                and self.receptor_valido(q, estado) and any(e is efecto for e in estado.get("efectos", []))
                and _num(efecto.get("espera")) <= 0
                and efecto.get("fuente", {}).get("cuerpo") == _cuerpo(self.p))

    def herir(self, q, efecto, dano):
        p = self.p
        fuente = efecto["fuente"]
        propio = fuente.get("jugador") is True and fuente.get("cuerpo") == _cuerpo(p)
        if (NE.inmune(p, q) or NE.unidos(p, p.j if propio else fuente.get("cuerpo"), q)
                or q is p.j and (S.en_espiritu(p) or p.truco("inmortal") or p.truco("inmunidad_enfermedades"))):
            return
        self.aprender(q)
        antes = getattr(p, "_rn_lesion_en_curso", None)
        agresor, provocado = getattr(q, "agresor", False), getattr(q, "provocado", False)
        if propio and fuente.get("defensa"):
            q.agresor, q.provocado = True, False
        p._rn_lesion_en_curso = q
        previo_dano = getattr(self, "_dano_actual", None)
        self._dano_actual = (q, efecto)
        try:
            autor = next((a for a in N.actores(p) if C.cuerpo(p, a).get("id") == fuente.get("cuerpo")), None) if not propio else None
            dato = {"tipo": "gas_doloroso", "jugador": propio, "x": q.x, "y": q.y,
                    "autor": autor, "cm_autor_npc": None if propio else fuente.get("cuerpo")}
            with J.con_evento(p, fuente.get("evento"), testigo=fuente.get("testigo", False)):
                R.con_causa(p, fuente.get("testigo", False), E._herir, p, q, dano, dato)
        finally:
            self._dano_actual = previo_dano
            p._rn_lesion_en_curso = antes
            if not getattr(q, "muerto", False):
                q.agresor, q.provocado = agresor, provocado

    def tiempo(self, minutos, dt=0):
        p = self.p
        minutos = _num(minutos)
        if p.app.partida is not p or not L.activo(p) or minutos <= 0:
            return
        cuerpo = _cuerpo(p)
        for q in [p.j] + list(N.actores(p)):
            estado = getattr(q, "equipo_especial", {}).get("comida_peligrosa")
            if not isinstance(estado, dict):
                continue
            if estado.get("receptor") != C.cuerpo(p, q).get("id"):
                _propio(p, q)
                continue
            previos = list(estado.get("efectos", []))
            sobrantes = minutos
            comida = estado.get("comida")
            if comida and q is not p.j:
                sobrantes = max(0., minutos - _num(comida.get("queda")))
                comida["queda"] = max(0., _num(comida.get("queda")) - minutos)
                if comida["queda"] == 0:
                    N.consumir_racion(p, q, comida)
            for efecto in list(estado.get("efectos", [])):
                if q is not p.j and efecto.get("fuente", {}).get("jugador") and pacifismo.activo(p):
                    estado["efectos"].remove(efecto)
                    continue
                transcurrido = minutos if any(efecto is x for x in previos) else sobrantes
                disponible = max(0., transcurrido - _num(efecto.get("espera")))
                efecto["espera"] = max(0., _num(efecto.get("espera")) - transcurrido)
                paso = disponible if efecto["tipo"] == "enjambre" else min(disponible, _num(efecto.get("resta")))
                if paso > 0:
                    if efecto["tipo"] != "enjambre":
                        efecto["resta"] -= paso
                    self.herir(q, efecto, paso * AJ("dano_minuto"))
                if (efecto["tipo"] != "enjambre" and efecto["resta"] <= 0
                        or getattr(q, "muerto", False) or getattr(q, "desaparecido", False)):
                    estado["efectos"].remove(efecto)
                if p.app.partida is not p or _cuerpo(p) != cuerpo:
                    return

    def opciones(self, lote):
        if not permitido(self.p) or not _tiene(self.p, lote):
            return []
        return [Opcion(tr("Lanzar o envenenar: {nombre}").format(nombre=self.p.lote_txt(lote)),
                       lambda: self.menu(lote),
                       ayuda=tr("Abre las acciones de una ración: lanzarla al objetivo seleccionado con Q, Tabulador o B, envenenarla pagando o tirarla. No se gasta nada al abrir este menú."))]

    def menu(self, lote, *, campo=False):
        p, j = self.p, self.j
        cuerpo, mapa = _cuerpo(p), p.mundo
        def ejecutar(f):
            def hacer():
                if (p.app.partida is not p or p.j is not j or _cuerpo(p) != cuerpo or p.mundo is not mapa
                        or not p.app.pila or p.app.pila[-1] is not m or not permitido(p)):
                    return
                f(lote)
                if m in p.app.pila:
                    m.refrescar(False)
            return hacer
        def filas():
            if not _tiene(p, lote):
                return [Opcion(tr("Esa ración ya no está en tu inventario."),
                               ayuda=tr("Esta ración se ha gastado o movido. No puedes actuar sobre ella desde aquí; pulsa Escape y elige otro lote del inventario."))]
            lista = [
                Opcion(tr("Lanzar una ración al objetivo seleccionado"), ejecutar(self.lanzar), callado=True,
                       ayuda=tr("Consume una ración al lanzarla al objetivo seleccionado con Q, Tabulador o B. Debe alcanzar a una persona viva: puede comerla como soborno o rechazarla. Una ración rechazada atrae un enjambre. Fallar no causa daño. Se respetan distancia y altura salvo con el alcance de mapa activado.")),
                Opcion(tr("Envenenar una ración: {precio} euros").format(precio=AJ.entero("precio_alterar")), ejecutar(self.alterar), callado=True,
                       ayuda=tr("Pagas para envenenar exactamente una ración, fresca o podrida. No añade comida ni prolonga su duración. El efecto empieza cuando alguien la consume; los testigos pueden aprender a rechazar otras.")),
                Opcion(tr("Tirar una ración"), ejecutar(self.tirar), callado=True,
                       ayuda=tr("Elimina una ración de este lote sin atacar a nadie ni atraer insectos."))]
            if campo and not L.caducado(p, lote):
                lista.append(Opcion(tr("Echar a perder una ración"), ejecutar(self.estropear), callado=True,
                                    ayuda=tr("Marca una sola ración como podrida. No se añade comida a la bolsa.")))
            if BC.desbloqueada(p) and not L.alterada(lote):
                lista.append(Opcion(tr("Maldición brava"), ejecutar(self.maldecir), callado=True,
                                    ayuda=tr("Aplica un hechizo a una ración sin coste. Al consumirla, la fiebre brava solo afecta a quien la come y respeta sus inmunidades.")))
            return lista
        m = Menu(p.app, tr("Acciones de la comida"), filas)
        p.app.abrir(m)
        return m
