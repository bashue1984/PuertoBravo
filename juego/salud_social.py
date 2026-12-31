"""Afecciones ficticias del cuerpo canónico; no son un modelo médico real."""
import hashlib
import math
import random

from . import ciclo_vida as C, espiritu_estado as E, proteccion_jugador as PJ, discapacidad
from . import familia_cuidados as F, necesidades_npc as N, trucos_robo
from . import estres_personas as EP, nucleo_estado as NE, sanatorios_datos
from . import fuego_silvestre, pacifismo, posesion_estado, produccion_catalogo
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("salud_social", {"genetica_pct": 3, "fumadores_pct": 15, "tabaco_precio": 4, "colilla_encendida_pct": 2,
    "tratamiento_precio": 45, "tratamiento_dias": 7, "limite_combate": 80, "compra_inflamable_pct": 5},
    cero=("genetica_pct", "fumadores_pct", "colilla_encendida_pct", "compra_inflamable_pct"))
TABACO = {
    "puro": (tr("Comprar un puro para llevar, {precio}"), tr("Puros para fumar, {n}")),
    "cigarrillo": (tr("Comprar un cigarrillo para llevar, {precio}"), tr("Cigarrillos, {n}")),
    "tabaco": (tr("Comprar tabaco de liar para llevar, {precio}"), tr("Tabaco de liar, {n}")),
}
SERIE = (
    dict(id="artritis", nombre="artritis", edad_min=55, riesgo=.015, dias=0, movilidad=.6,
         dolor=3, cronica=True, genetica=False, tabaco=False, grave=False),
    dict(id="asma", nombre="afección respiratoria crónica", edad_min=0, riesgo=.003, dias=0, movilidad=.8,
         dolor=1, cronica=True, genetica=True, tabaco=False, grave=False),
    dict(id="neumonia", nombre="neumonía", edad_min=0, riesgo=.002, dias=21, movilidad=.7,
         dolor=3, cronica=False, genetica=False, tabaco=False, grave=True),
    dict(id="cancer_pulmon", nombre="cáncer de pulmón", edad_min=35, riesgo=.0005, dias=365, movilidad=.75,
         dolor=3, cronica=True, genetica=False, tabaco=True, grave=True),
    dict(id="cancer_hereditario", nombre="cáncer hereditario", edad_min=30, riesgo=.0005, dias=365, movilidad=.8,
         dolor=2, cronica=True, genetica=True, tabaco=False, grave=True),
)


def numero(v, defecto=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) and not isinstance(v, bool) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


@registrar
class SaludSocial(Subsistema):
    nombre = "salud_social"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        p = self.p
        return C.local(p) and p.app.partida is p

    def inmune(self, q=None):
        p = self.p
        jugador = q is None or q is p.j or C.cuerpo(p, q).get("id") == C.cuerpo(p).get("id")
        return NE.inmune(p, q) or jugador and PJ.vigente(p) and (
            E.en_espiritu(p) or p.truco("inmortal") or p.truco("inmunidad_enfermedades"))

    def catalogo(self):
        return [d for d in self.p.datos.get("afecciones_sociales", SERIE)
                if isinstance(d, dict) and d.get("id") and d.get("nombre")]

    def definicion(self, ident):
        return next((d for d in self.catalogo() if d["id"] == ident), None)

    def estado(self, q=None):
        c = C.cuerpo(self.p, q)
        s = c.get("salud_social")
        if not isinstance(s, dict):
            semilla = int(hashlib.sha256(str(c["id"]).encode("utf-8")).hexdigest()[:12], 16)
            rng = random.Random(semilla)
            s = c["salud_social"] = dict(v=1, afecciones={}, ultimo=self.p.dia,
                genetica=rng.random() * 100 < AJ("genetica_pct"), tabaco=0,
                fuma=c["id"] != C.cuerpo(self.p)["id"] and C.edad(self.p, c) >= 18
                     and rng.random() * 100 < AJ("fumadores_pct"))
            r = C.estado(self.p).get("familia", {}).get(c["id"], {})
            for padre in r.get("padres", []):
                origen = C.estado(self.p)["jugador"] if padre == C.estado(self.p)["jugador"]["id"] else (
                    C.estado(self.p).get("familia", {}).get(padre, {}).get("cuerpo", {}))
                salud = origen.get("salud_social", {})
                if salud.get("genetica") and rng.random() < .5:
                    s["genetica"] = True
                    for ident in salud.get("afecciones", {}):
                        d = self.definicion(ident)
                        if d is not None and d.get("genetica"):
                            s["afecciones"][ident] = dict(dias=0., desde=self.p.dia, medicada=-1,
                                severidad=20., hereditaria=True)
        if not isinstance(s.get("afecciones"), dict):
            s["afecciones"] = {}
        s["afecciones"] = {k: a for k, a in s["afecciones"].items() if isinstance(a, dict) and self.definicion(k) is not None}
        return s

    def afecciones(self, q=None):
        if not self.activo() or not self.p.cfg["vida_realista"] or self.inmune(q):
            return {}
        return self.estado(q)["afecciones"]

    def enfermar(self, ident, q=None):
        p, d = self.p, self.definicion(ident)
        if not self.activo() or not p.cfg["vida_realista"] or self.inmune(q) or d is None:
            return False
        c = C.cuerpo(p, q)
        if c.get("muerto") or c.get("desaparecido"):
            return False
        s = self.estado(q)
        if ident in s["afecciones"]:
            return False
        s["afecciones"][ident] = dict(dias=0., desde=p.dia, medicada=-1, severidad=40.)
        return True

    def movilidad(self, q=None):
        salida = discapacidad.movilidad(self.p, q)
        for ident, a in self.afecciones(q).items():
            d = self.definicion(ident)
            if d is None:
                continue
            factor = max(.1, min(1., numero(d.get("movilidad"), 1.)))
            if numero(a.get("medicada"), -1) >= self.p.dia:
                factor = 1 - (1 - factor) * .25
            salida = min(salida, factor)
        return salida

    def limitacion(self, q=None):
        return self.movilidad(q) < .95

    def puede_combatir(self, q=None):
        return not any(numero(a.get("severidad")) >= AJ("limite_combate")
                       and numero(a.get("medicada"), -1) < self.p.dia
                       for a in self.afecciones(q).values())

    def fumar(self, q=None, *, de_reserva=None):
        p = self.p
        if (not self.activo() or C.edad(p, q) < 18 or C.cuerpo(p, q).get("muerto")
                or q is None and not E.puede_actuar(p)):
            return False
        recibo = EP.preparar_alivio(p, q)
        precio = max(0, AJ.entero("tabaco_precio"))
        if de_reserva is not None:
            if q is not None or de_reserva not in TABACO or not self.reserva(de_reserva):
                return False
            self.estado()["para_llevar"][de_reserva] -= 1
        elif q is None:
            if not p.pagar(precio):
                return False
        else:
            bolsillo = trucos_robo._bolsillo(p, q)
            if numero(bolsillo.get("dinero")) < precio:
                return False
            bolsillo["dinero"] -= precio
            if hasattr(q, "dinero"):
                q.dinero = max(0, q.dinero - precio)
        self.estado(q)["tabaco"] = numero(self.estado(q).get("tabaco")) + 1
        EP.aliviar_actividad(p, recibo)
        return True

    def _residuos_npc(self, q, cuerpo, s, dia, fuma):
        """Solo un actor libre, presente y a pie puede dejar restos. No usa el azar de enfermedades."""
        p = self.p
        if (not q.activo or not C.adulto(p, cuerpo) or not fuego_silvestre.habilitado(p)
                or posesion_estado.controlado(p, q) or getattr(q, "veh", None) or getattr(q, "ko", False)
                or getattr(q, "_interior_pos_original", None)):
            return
        rng = random.Random(f"restos:{cuerpo['id']}:{dia}")
        pendiente = s.get("para_desechar") if p.modo_adulto() else None
        visita = not pendiente and p.modo_adulto() and rng.random() * 100 < AJ("compra_inflamable_pct")
        if not (fuma or pendiente or visita) or not trucos_robo.presente(p, q) or not N.disponible_para_servicio(p, q):
            return
        if visita:
            self._comprar_npc(q, s, rng)
        tipos = []
        if fuma:
            tipos.append(rng.choice(tuple(TABACO)))
        if pendiente:
            f = p.sustancia(pendiente)
            if f and f.get("inflamable") is True:
                tipos.append("alcohol" if pendiente == "alcohol" else "sustancia")
            s.pop("para_desechar", None)
        if tipos and rng.random() * 100 < AJ("colilla_encendida_pct") and fuego_silvestre.campo(p, q.x, q.y):
            fuego_silvestre.colilla(p, q.x, q.y, q, "mixto" if len(tipos) > 1 else tipos[0])

    def _comprar_npc(self, q, estado, rng):
        """El comercio y el dinero son del lugar y de la persona. El residuo se gestiona al día siguiente."""
        p = self.p
        local = next((l for l in p.mundo.lugares.values() if l.tipo in ("bar", "proveedor")
                      and q.dist(l.x, l.y) <= 8 and N._abierto(p, l)), None)
        if not local:
            return
        opciones = [f for f in p.dato_adulto("sustancias") if f.get("inflamable") is True
                    and (f["id"] == "alcohol") == (local.tipo == "bar") and produccion_catalogo.disponible(p, f)]
        if not opciones:
            return
        f = rng.choice(opciones)
        precio = int(numero(f.get("precio")))
        bolsillo = trucos_robo._bolsillo(p, q)
        if precio < 1 or numero(bolsillo.get("dinero")) < precio + 50:
            return
        bolsillo["dinero"] -= precio
        if hasattr(q, "dinero"):
            q.dinero = max(0, q.dinero - precio)
        estado["para_desechar"] = f["id"]

    def reserva(self, tipo):
        vida = getattr(self.p.j, "ciclo_vida", None)
        jugador = vida.get("jugador") if isinstance(vida, dict) else None
        s = jugador.get("salud_social") if isinstance(jugador, dict) else None
        stock = s.get("para_llevar") if isinstance(s, dict) else None
        n = stock.get(tipo) if isinstance(stock, dict) else 0
        return n if type(n) is int and n > 0 else 0

    def opciones_tabaco(self, menu_de):
        if not self.activo() or posesion_estado.activa(self.p):
            return []
        return [self._opcion_restos(k, texto.format(n=self.reserva(k)), menu_de)
                for k, (_, texto) in TABACO.items() if self.reserva(k) and C.adulto(self.p)]

    def _opcion_restos(self, tipo, texto, menu_de):
        p, j, mundo = self.p, self.p.j, self.p.mundo
        ident = C.cuerpo(p)["id"]

        def vigente(menu):
            return (self.activo() and p.j is j and p.mundo is mundo and p.app.pila and p.app.pila[-1] is menu
                    and C.cuerpo(p)["id"] == ident and C.adulto(p) and E.puede_actuar(p) and not E.en_espiritu(p)
                    and not posesion_estado.activa(p) and self.reserva(tipo) and not p.transicion)

        def al_aire_libre():
            return (not pacifismo.activo(p) and not j.veh and not p.interior and not p.nadando and not p.caida and not p.vuelo_alt()
                    and not p.jus_preso() and fuego_silvestre.campo(p, *p.pos()))

        def decidir():
            if not vigente(menu_de()):
                return
            sitio = tuple(p.pos())

            def terminar(encendido):
                if not vigente(menu) or (encendido and (tuple(p.pos()) != sitio or not al_aire_libre())):
                    return
                if not self.fumar(de_reserva=tipo):
                    return
                p.app.cerrar(menu)
                if not encendido:
                    p.decir(tr("Has recogido los restos apagados."), True)
                elif not fuego_silvestre.colilla(p, *sitio, j, tipo):
                    p.decir(tr("Has dejado los restos encendidos."), True)

            seguro = tr("Fumar y apagar la colilla")
            peligro = tr("Fumar y tirar la colilla encendida al suelo")
            filas = [Opcion(seguro, lambda: terminar(False),
                            ayuda=tr("Gasta una unidad y recoge los restos apagados. No se inicia ningún incendio."))]
            if al_aire_libre():
                filas.append(Opcion(peligro, lambda: terminar(True),
                                    ayuda=tr("Si los restos provocan un incendio serás responsable. Escape cancela sin gastar nada.")))
            menu = Menu(p.app, texto, filas)
            p.app.abrir(menu)

        ayuda = tr("Elige qué hacer al terminar. Fumar aumenta la exposición al tabaco. Escape conserva el tabaco sin encender.")
        return Opcion(texto, decidir, ayuda=ayuda)

    def necesita_tratamiento(self, q=None):
        p, c = self.p, C.cuerpo(self.p, q)
        if c.get("muerto") or c.get("desaparecido"):
            return False
        propias = any(numero(a.get("medicada"), -1) < p.dia for a in self.afecciones(q).values())
        if q is not None:
            return propias or bool(c.get("enfermedad")) or getattr(q, "salud", 100) < 100
        return (propias or bool(c.get("enfermedad")) or p.j.salud < p.j.salud_max
                or bool(p.sis.salud.actual()) or bool(p.j.heridas.zonas or p.j.heridas.sangra)
                or bool(p.sis.vida_mas.st().cronica and p.sis.vida_mas.st().medicada < p.dia))

    def _en_clinica(self, q=None):
        p = self.p
        lugares = (l for l in p.mundo.lugares.values()
                   if (l.tipo in ("hospital", "farmacia", "consultorio", "clinica", "centro_medico") or sanatorios_datos.es_centro(l)) and p.lugar_abierto(l))
        if q is None:
            return any(F._aqui(p, l) for l in lugares)
        return q in list(N.actores(p)) and any(q.dist(l.x, l.y) <= 3 for l in lugares)

    def tratar(self, q=None, publica=True):
        p = self.p
        if not self.activo() or not self._en_clinica(q) or not self.necesita_tratamiento(q):
            return False
        if q is None and not E.puede_actuar(p):
            return False
        precio = max(0, AJ.entero("tratamiento_precio"))
        if publica:
            if not p.sis.bienestar.financiar("consulta", precio, beneficiario=q):
                return False
        elif q is not None or not p.pagar(precio):
            return False
        hospital = any(l.tipo == "hospital" and (F._aqui(p, l) if q is None else q.dist(l.x, l.y) <= 3)
                       for l in p.mundo.lugares.values())
        self.atender_afecciones(q, hospital=hospital)
        if q is None:
            p.sis.salud.curar(hablar=False)
            p.sis.heridas.curar(todo=True)
            st = p.sis.vida_mas.st()
            if st.cronica:
                st.diagnosticada, st.medicada = True, p.dia + max(1, AJ.entero("tratamiento_dias"))
            p.j.salud = p.j.salud_max
        elif hasattr(q, "salud"):
            q.salud = max(q.salud, 100)
        return True

    def atender_afecciones(self, q, hospital=False):
        """Consulta sanitaria sin cobros ni curación de heridas."""
        p = self.p
        if not self.activo():
            return False
        cuerpo = C.cuerpo(p, q)
        if cuerpo.get("muerto") or cuerpo.get("desaparecido"):
            return False
        s = self.estado(q)
        atendida = bool(s["afecciones"])
        for ident, a in list(s["afecciones"].items()):
            d = self.definicion(ident)
            if hospital and d is not None and d.get("genetica"):
                del s["afecciones"][ident]
                s.setdefault("curadas", []).append(ident)
                continue
            a["medicada"] = p.dia + max(1, AJ.entero("tratamiento_dias"))
            a["severidad"] = max(0., numero(a.get("severidad")) - 30)
        return C.curar(p, q) or atendida

    def _al_dia(self, dia):
        p = self.p
        if not self.activo() or not p.cfg["vida_realista"] or p.truco("dia_marmota"):
            return
        e = C.estado(p)
        for q, c, r in list(C._registros(p)):
            if c.get("muerto") or c.get("desaparecido"):
                continue
            jugador = c is e["jugador"]
            sujeto = None if jugador else c
            s = self.estado(sujeto)
            antes = int(numero(s.get("ultimo"), dia))
            if dia <= antes:
                continue
            dias = dia - antes
            s["ultimo"] = dia
            if self.inmune(sujeto):
                s["afecciones"].clear()
                continue
            if q is not None:
                fuma = s.get("fuma") and self.fumar(q)
                self._residuos_npc(q, c, s, dia, fuma)
            rng = random.Random(str(c["id"]) + ":" + str(dia))
            for d in self.catalogo():
                if d["id"] in s.get("curadas", []) or C.edad(p, c) < numero(d.get("edad_min")):
                    continue
                if d.get("genetica") and not s.get("genetica"):
                    continue
                factor = 1 + min(20., numero(s.get("tabaco")) / 20.) if d.get("tabaco") else 1.
                riesgo = max(0., min(1., numero(d.get("riesgo")) * factor / 100.))
                if rng.random() < 1 - (1 - riesgo) ** dias:
                    self.enfermar(d["id"], sujeto)
            for ident, a in list(s["afecciones"].items()):
                d = self.definicion(ident)
                if d is None:
                    continue
                tratada = numero(a.get("medicada"), -1) >= dia
                if tratada and not d.get("cronica"):
                    del s["afecciones"][ident]
                    continue
                a["dias"] = numero(a.get("dias")) + dias * (.25 if tratada else 1.)
                a["severidad"] = min(100., numero(a.get("severidad"), 40.) + dias * (0 if tratada else .1))
                if not tratada:
                    dolor = max(0, numero(d.get("dolor")))
                    if jugador and dolor:
                        p.cambiar_animo(-dolor)
                        p.son("dolor", vol=.35)
                    elif q is not None and dolor and q.dist(*p.pos()) < 25:
                        p.voz_persona(q, "dolor")
                if d.get("grave") and not tratada and a["dias"] >= max(1, numero(d.get("dias"), 365)):
                    c["enfermedad"] = dict(id=ident, dias=a["dias"], duracion=0, grave=True,
                                           causa_jugador=False, origen="salud_social")
                    C._terminal(c, "enfermedad")
            if q is not None and self.afecciones(q):
                hospital = next((l for l in p.mundo.lugares.values() if l.tipo == "hospital"
                                 and q.dist(l.x, l.y) <= 3), None)
                if hospital is not None:
                    self.tratar(q)

    def _al_tiempo(self, minutos, dt=0.0):
        p = self.p
        if not self.activo() or not p.cfg["vida_realista"] or minutos <= 0:
            return
        for q in N.actores(p):
            if q.muerto or q.hostil or not N.disponible_para_servicio(p, q):
                continue
            a = self.afecciones(q)
            if not a or all(numero(x.get("medicada"), -1) >= p.dia for x in a.values()):
                continue
            lugares = [l for l in p.mundo.lugares.values() if l.tipo == "hospital" and p.lugar_abierto(l)]
            if not lugares:
                continue
            l = min(lugares, key=lambda l: q.dist(l.x, l.y))
            if q.dist(l.x, l.y) <= 3:
                self.tratar(q)
            else:
                p._andar_hacia(q, l.x, l.y, max(.1, q.vel) * N.paso_total(p, q), min(10., dt or minutos * 60.))

    def descripcion(self, q=None):
        nombres = [tr(d["nombre"]) for ident in self.afecciones(q)
                   if (d := self.definicion(ident)) is not None]
        texto = tr("Afecciones: {lista}.").format(lista=", ".join(nombres)) if nombres else tr("Sin afecciones activas.")
        return " ".join(filter(None, (texto, discapacidad.descripcion(self.p, q))))

    def opciones_lugar(self, l):
        p = self.p
        if not self.activo():
            return []
        if l.tipo in ("estanco", "bar", "quiosco") and C.edad(p) >= 18:
            j, ident = p.j, C.cuerpo(p)["id"]
            origen = p.app.pila[-1] if p.app.pila else None
            def fumar():
                if (p.app.partida is p and p.j is j and C.cuerpo(p)["id"] == ident
                        and p.app.pila and p.app.pila[-1] is origen and F._aqui(p, l)):
                    ok = self.fumar()
                    p.decir(tr("Has fumado.") if ok else tr("No puedes fumar ahora."), True)
            def llevar(tipo, precio):
                if not (self.activo() and p.j is j and C.cuerpo(p)["id"] == ident and C.adulto(p)
                        and p.app.pila and p.app.pila[-1] is origen and F._aqui(p, l)
                        and not posesion_estado.activa(p) and not E.en_espiritu(p)):
                    return
                if tipo == "alcohol":
                    if p.modo_adulto() and p.sustancia(tipo) and p.pagar(precio):
                        j.sustancias[tipo] = j.sustancias.get(tipo, 0) + 1
                        p.decir(tr("Guardas el alcohol en Sustancias."), True)
                elif p.pagar(precio):
                    s = self.estado()
                    if not isinstance(s.get("para_llevar"), dict):
                        s["para_llevar"] = {}
                    s["para_llevar"][tipo] = self.reserva(tipo) + 1
                    p.decir(tr("Guardado sin encender. Llevas {n}.").format(n=self.reserva(tipo)), True)

            lista = [Opcion(tr("Comprar tabaco y fumar"), fumar,
                            ayuda=tr("Solo para adultos. Cuesta dinero y acumula exposición al tabaco en este cuerpo."))]
            precio = AJ.entero("tabaco_precio")
            for tipo, (nombre, _) in TABACO.items():
                lista.append(Opcion(nombre.format(precio=euros(precio)), lambda tipo=tipo: llevar(tipo, precio),
                                    ayuda=tr("Solo para adultos. Se guarda sin encender en el inventario. Al fumar puedes apagarlo o, en el campo, tirarlo encendido.")))
            if l.tipo == "bar" and p.modo_adulto() and p.sustancia("alcohol"):
                importe = p.precio("copa_bar", 6)
                lista.append(Opcion(tr("Comprar alcohol para llevar, {precio}").format(precio=euros(importe)),
                                    lambda: llevar("alcohol", importe),
                                    ayuda=tr("Una unidad para el inventario de sustancias. Comprar no equivale a beber.")))
            return lista
        if l.tipo not in ("hospital", "farmacia", "consultorio", "clinica", "centro_medico") and not sanatorios_datos.es_centro(l):
            return []
        jugador, ident = p.j, C.cuerpo(p)["id"]
        def abrir():
            if p.app.partida is p and p.j is jugador and C.cuerpo(p)["id"] == ident and F._aqui(p, l):
                self.menu(l)
        return [Opcion(tr("Salud y asistencia pública"), abrir,
            ayuda=tr("Consulta las afecciones de tu cuerpo y solicita tratamiento. Los valores son reglas ficticias del juego."))]

    def menu(self, l):
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        menu = None
        def vigente():
            return (self.activo() and p.j is j and C.cuerpo(p)["id"] == ident
                    and p.app.pila and p.app.pila[-1] is menu and F._aqui(p, l))
        def tratar(publica):
            if vigente():
                ok = self.tratar(publica=publica)
                p.decir(tr("Tratamiento recibido.") if ok else tr("No se pudo obtener tratamiento."), True)
                menu.refrescar(False)
        def opciones():
            return [Opcion(self.descripcion(),
                        ayuda=tr("Consulta las afecciones activas de este cuerpo. Esta fila no aplica tratamiento ni cobra dinero.")),
                    Opcion(tr("Solicitar tratamiento público"), lambda: tratar(True),
                        ayuda=tr("Solicita atención en este centro. El fondo público paga si hay recursos y necesitas tratamiento.")),
                    Opcion(tr("Pagar tratamiento privado"), lambda: tratar(False),
                        ayuda=tr("Pagas {precio} euros si necesitas tratamiento y estás en un centro abierto. La atención restaura tu salud y trata las afecciones de este cuerpo.").format(
                            precio=max(0, AJ.entero("tratamiento_precio"))))]
        menu = Menu(p.app, tr("Salud y asistencia pública"), opciones)
        p.app.abrir(menu)
        return menu
