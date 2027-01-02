"""Meridiano, 2186. La partida de la calle se suspende durante la expedición por turnos."""
import pygame

from . import ciclo_vida as C, equipo_especial, espiritu, espiritu_estado as E, laboratorio_orbital as LO, pacifismo
from . import prisiones_epocas, poderes_orbita as PO, recursos_infinitos as RI, senderos, taller_epocas, tripulacion_orbita
from . import combate_orbital, cuaderno_campo, radar_orbital, redes_epocas, trucos_tiempo
from .i18n import tr
from .menus import Opcion


SECTORES = ("aduana", "remolcador", "refugio", "puerto")
REGLAS = ("salud", "dano", "alcance", "ataque", "distancia", "precio", "confianza")


def _datos(p):
    planos = p.datos.get("orbitas")
    fichas = p.datos.get("equipo_orbital")
    if not isinstance(planos, list) or not isinstance(fichas, list):
        return
    reglas = next((f for f in fichas if isinstance(f, dict) and f.get("id") == "expedicion"), {})
    if not all(type(reglas.get(k)) is int and 1 <= reglas[k] <= 10000 for k in REGLAS):
        return
    mapas = {}
    for m in planos:
        if not isinstance(m, dict) or m.get("id") not in SECTORES or m["id"] in mapas:
            return
        paradas = m.get("paradas")
        if not (isinstance(paradas, list) and len(paradas) in (4, 5)
                and all(isinstance(s, str) and s.strip() for s in [m.get("nombre"), *paradas])
                and type(m.get("enemigos")) is int and 0 <= m["enemigos"] <= 3
                and senderos.plano_valido(m.get("filas"), len(paradas))):
            return
        if len(paradas) == 5:
            codigo = m.get("codigo")
            if not p.cfg["tecnologia_orbital"] or not (isinstance(codigo, str) and len(codigo) == 4
                                                       and codigo.isascii() and codigo.isdigit()):
                # El resto del mapa debe seguir funcionando con un laboratorio mal configurado.
                m = dict(m, filas=[fila.replace("5", ".") for fila in m["filas"]], paradas=paradas[:4])
        mapas[m["id"]] = m
    if len(mapas) == len(SECTORES):
        return mapas, reglas


def _adulto(p):
    return (C.adulto(p) and not E.en_espiritu(p) and not equipo_especial.incapacitado(p, p.j))


def opciones(p, agradecer):
    permiso = senderos.permiso(p, "epoca_orbita")
    if not permiso() or not _adulto(p) or not _datos(p):
        return []

    def vigente():
        return permiso() and _adulto(p)

    def abrir(taller):
        origen = p.app.pila[-1] if p.app.pila else None
        if not vigente() or (banco if taller else visita) not in getattr(origen, "opciones", ()):
            return
        actuales = _datos(p)
        if not actuales:
            return
        mapas, reglas = actuales
        d = espiritu.estado(p).setdefault("meridiano", {"v": 1, "salud": 100, "energia": 100, "sector": 0})
        if not isinstance(d, dict) or d.get("v") != 1:
            return
        if taller:
            return taller_epocas.abrir(p, d, reglas, vigente)
        p.app.abrir(Expedicion(p, d, mapas, reglas, vigente, agradecer))

    visita = Opcion(tr("Estación Meridiano, 2186"), lambda: abrir(False), ayuda=_ayuda(p))
    banco = Opcion(taller_epocas.titulo(), lambda: abrir(True))
    return [visita, banco, *redes_epocas.opciones(p, 2186, vigente)]


def _ayuda(p):
    texto = senderos.ayuda() + " " + tr("Mayús y flecha para usar la zancada. Q elige enemigo. Espacio dispara. T pacta una tregua. I abre los poderes.")
    if p.cfg["prisiones_epocas"]:
        texto += " " + prisiones_epocas.ayuda()
    if p.cfg["viajeros_epocas"]:
        texto += " " + tripulacion_orbita.ayuda()
    return texto + " " + LO.ayuda() if p.cfg["tecnologia_orbital"] else texto


def _casilla(xy, mapa, inicio):
    if isinstance(xy, list) and len(xy) == 2 and all(type(n) is int for n in xy) and tuple(xy) in mapa:
        return tuple(xy)
    return inicio


class Expedicion(senderos.Senda):
    ambiente_meridiano = True
    sectores = SECTORES

    def guia_orbital(self):
        return _ayuda(self.p)

    def __init__(self, p, d, mapas, reglas, vigente, agradecer):
        self.d, self.mapas, self.reglas, self.agradecer = d, mapas, reglas, agradecer
        self.p, self.vigente = p, vigente
        self.tripulacion = tripulacion_orbita.Tripulacion(self, self.sectores)
        for k, minimo in (("salud", 1), ("energia", 0)):
            if type(d.get(k)) is not int or not minimo <= d[k] <= 100:
                d[k] = 100
        sector = d.get("sector")
        self.cargar(sector if type(sector) is int and 0 <= sector < len(self.sectores) else 0)

    def cargar(self, sector):
        m = self.mapas[self.sectores[sector]]
        misiones = (tr("Una señal se apaga entre los asteroides. Activa la radio de socorro."),
                    tr("El remolcador ha perdido presión. Abre la cabina de rescate."),
                    tr("La última cosecha se seca. Lleva dos unidades de agua al invernadero."),
                    tr("El convoy espera en la oscuridad. Repara el faro con dos materiales y dos piezas."))
        inicio = tr(m["vida" if self.d.get("repatriacion") else "mision"]) if "mision" in m and "vida" in m else misiones[sector]
        ruta = (m["id"], tr(m["nombre"]), inicio, m["filas"], [(tr(s), "") for s in m["paradas"]])
        super().__init__(self.p, ruta, self.vigente)
        d = self.d
        d["sector"] = sector
        self.pos = _casilla(d.get("pos"), self.mapa, self.pos)
        paradas = d.get("paradas")
        self.visitados = {n for n in (1, 2) if n in paradas} if isinstance(paradas, list) else set()
        self.destino = 4 if 1 in self.visitados else 1
        if d.get("laboratorio") and 5 in self.puntos:
            self.visitados.add(5)
        patrulla = d.get("patrulla")
        if not isinstance(patrulla, dict):
            patrulla = d["patrulla"] = {}
        self.patrulla = {}
        for k, bit, n in (("humano", 1, 3), ("sable", 2, 2)):
            if not m["enemigos"] & bit:
                continue
            enemigo = patrulla.get(k)
            if not isinstance(enemigo, dict) or type(enemigo.get("salud")) is not int:
                enemigo = patrulla[k] = {"salud": self.reglas["salud"]}
            enemigo["pos"] = list(_casilla(enemigo.get("pos"), self.mapa, self.puntos[n]))
            if enemigo["salud"] > 0:
                self.patrulla[k] = enemigo
        self.blanco = None
        self.fraccion_patrulla = 0.
        self.radar = radar_orbital.Radar(self)

    def informe_mision(self):
        return tr("Control de Misión. Estás en {sector}. Ahora te protege un traje de expedición. "
                  "La salud del traje y la energía son independientes de las de tu cuerpo. "
                  "V para comprobarlas. Si el traje falla, te rescatamos en la entrada.").format(sector=self.titulo)

    def instrucciones(self):
        self.anunciar(" ".join((self.informe_mision(), self.introduccion, self.guia_orbital(), radar_orbital.ayuda())))

    def equipo(self):
        return PO.abrir(self.p, self.d, lambda: self.vigente() and self in self.app.pila, self.anunciar)

    def fijar_parada(self, n):
        self.radar.soltar()
        self.radar.cursor = ("lugar", n)
        super().fijar_parada(n)

    def posicion(self):
        if not self.radar.seguir or not self.guia:
            return super().posicion()
        self.guia = False
        try:
            return super().posicion() + " " + self.radar.indicacion()
        finally:
            self.guia = True

    def llegada(self):
        mensaje = combate_orbital.contacto(self)
        self.leer(mensaje)

    def al_entrar(self):
        if not self.vigente():
            return self.app.cerrar(self)
        for rival in self.patrulla:
            cuaderno_campo.encuentro(self.p, rival, getattr(self, "sin_prision", False), self.clave)
        if self.primera:
            self.primera = False
            aviso = tr("F1 repite las instrucciones de Control de Misión. M abre el móvil local.")
            self.leer(" ".join((self.informe_mision(), self.introduccion, self.guia_orbital(), aviso)))
        else:
            self.leer()

    def anunciar(self, texto):
        self.app.decir(texto, True, entero=texto)

    def leer(self, texto=""):
        if self.radar.seguir and self.radar.posicion() is None:
            self.radar.soltar()
        self.d["pos"] = list(self.pos)
        self.anunciar(" ".join(s for s in (texto, self.posicion(), self.informe()) if s))

    def informe(self):
        resumen = tr("Traje, {s}. Energía, {e}. Patrulla, {n}.").format(
            s=self.d["salud"], e=self.d["energia"], n=len(self.patrulla))
        if self.patrulla:
            cercano = min(self.patrulla, key=lambda k: len(self.ruta(k)))
            if len(self.ruta(cercano)) <= self.alcance("alcance"):
                resumen += " " + self.contacto(cercano)
        return (resumen + " " + LO.informe(self)).strip()

    def actualizar(self, dt):
        if self.app.pila and self.app.pila[-1] is self and self.vigente():
            self.tripulacion.avanzar(trucos_tiempo.paso_actividad(self.p, dt))
            self.radar.actualizar()
        super().actualizar(dt)

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        if not self.vigente():
            return self.app.cerrar(self)
        k, mod = ev.key, getattr(ev, "mod", 0)
        if mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT):
            return
        if k in self.direcciones:
            self.radar.parar()
            return self.mover(k, bool(mod & pygame.KMOD_SHIFT))
        if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            return
        if self.radar.tecla(k, bool(mod & pygame.KMOD_SHIFT)):
            return
        if k not in (pygame.K_SPACE, pygame.K_t, pygame.K_i, pygame.K_F1, pygame.K_x,
                     pygame.K_j, pygame.K_n, pygame.K_PERIOD, pygame.K_p):
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.radar.soltar()
            return super().tecla(ev)
        self.radar.parar()
        if k == pygame.K_F1:
            return self.instrucciones()
        if k == pygame.K_p:
            sector = self.clave
            return prisiones_epocas.abrir(self.p, sector, lambda: self.vigente() and self.clave == sector)
        if k in (pygame.K_n, pygame.K_j):
            return self.tripulacion.localizar()
        if k == pygame.K_PERIOD:
            self.tripulacion.avanzar(trucos_tiempo.paso_actividad(self.p, 1.))
            return self.turno("")
        if k == pygame.K_x:
            return LO.abrir(self)
        if k == pygame.K_i:
            return self.equipo()
        if not self.patrulla:
            return self.anunciar(tr("Sector despejado."))
        if k == pygame.K_t:
            for enemigo in self.patrulla.values():
                enemigo["salud"] = 0
            self.patrulla.clear()
            self.radar.soltar()
            self.d.pop("hielo", None)
            self.blanco = None
            return self.anunciar(tr("Compartes la frecuencia de rescate. La patrulla acepta la tregua y se retira."))
        self.disparar()

    def mover(self, tecla, rapido=False):
        salida = self.pos
        for _ in range(1 + (PO.paso(self.p, self.d) if rapido else 0)):
            xy = dict(self.salidas(self.pos)).get(tecla)
            if not xy:
                break
            self.pos = xy
            if self.mapa[xy].isdigit():
                break
        if salida == self.pos:
            self.app.son("menu_borde")
            return self.leer()
        self.pie = 1 - self.pie
        self.app.son("paso_acera" + str(self.pie), vol=.55)
        if self.radar.andando and self.pos == self.radar.posicion():
            self.radar.parar()
        self.turno("")

    def ruta(self, clave):
        return self.camino_hasta(tuple(self.patrulla[clave]["pos"]))

    def contacto(self, clave):
        nombre = tr("Corsario humano") if clave == "humano" else tr("Corsario de la Flota Sable")
        ruta = self.ruta(clave)
        rumbo = self.direcciones[ruta[0]][2] if ruta else tr("Aquí")
        return tr("{nombre}. Salud, {s}. Distancia, {d}. {rumbo}.").format(
            nombre=nombre, s=self.patrulla[clave]["salud"], d=len(ruta), rumbo=rumbo)

    def alcance(self, k):
        if k in ("distancia", "alcance") and self.p.truco("alcance_mapa"):
            # Un camino mínimo no necesita visitar dos veces la misma casilla.
            return len(self.mapa)
        return self.reglas[k] + (2 if self.d.get("radar") else 0)

    def disparar(self):
        p = self.p
        if pacifismo.activo(p) or (p.mision and p.mision.get("def", {}).get("solo_punos")):
            return self.anunciar(tr("Pulsa T para negociar sin disparar."))
        if not self.blanco:
            self.blanco = min(self.patrulla, key=lambda c: len(self.ruta(c)))
        k = self.blanco
        if len(self.ruta(k)) > self.alcance("distancia"):
            return self.anunciar(tr("Fuera del alcance del emisor.") + " " + self.contacto(k))
        dano = self.reglas["ataque"] + PO.ataque(p, self.d) + LO.apoyo(self)
        self.app.son("disparo_fusil", vol=.5)
        self.turno(combate_orbital.golpear(self, k, dano))

    def abatir(self, k):
        self.patrulla.pop(k)["salud"] = 0
        if self.blanco == k:
            self.blanco = None
        combate_orbital.baja(self.p)
        self.d["baja"] = True
        if not self.patrulla:
            self.d.pop("hielo", None)
        return self.agradecer(self.p, k, self.reglas["confianza"])

    def turno(self, texto, suspendido=False):
        d, p = self.d, self.p
        avisos = [texto] if texto else []
        if not suspendido and (contacto := combate_orbital.contacto(self)):
            avisos.append(contacto)
        avanza = combate_orbital.avanza(self)
        helada = LO.congelada(self)
        if helada and avanza:
            d["hielo"] -= 1
        for clave, enemigo in self.patrulla.items():
            if helada or not avanza:
                continue
            pasos = self.ruta(clave)
            if len(pasos) > self.reglas["alcance"]:
                continue
            if len(pasos) > 1:
                dx, dy, _ = self.direcciones[pasos[-1]]
                x, y = enemigo["pos"]
                enemigo["pos"] = [x - dx, y - dy]
                if len(pasos) == 2:
                    avisos.append(self.contacto(clave))
            elif not (suspendido or PO.evadir(p, d)):
                dano = max(0, self.reglas["dano"] - PO.blindaje(p, d))
                if aviso := combate_orbital.impacto(p, d, dano):
                    avisos.append(aviso)
        if avanza:
            PO.gastar_turno(d)
            if not suspendido and (contacto := combate_orbital.contacto(self)):
                avisos.append(contacto)
        if suspendido:
            return
        if not d["salud"]:
            self.radar.soltar()
            self.pos = self.puntos[0]
            d.update(salud=100, energia=100)
            avisos.append(tr("Rescate de emergencia. Vuelves a la entrada del sector."))
        d["pos"] = list(self.pos)
        if avisos:
            self.pasos.clear()
        if not self.pasos:
            self.leer(" ".join(avisos))

    def visitar(self):
        n = self.mapa[self.pos]
        if n in (".", "0"):
            return self.leer()
        n = int(n)
        p, d = self.p, self.d
        if n == 5:
            return LO.puerta(self)
        if n == 3:
            return taller_epocas.abrir(p, d, self.reglas, lambda: self.vigente() and self in self.app.pila)
        if n in self.visitados:
            return self.leer(tr("Parada visitada."))
        if n == 4:
            if 1 not in self.visitados:
                self.destino = 1
                return self.leer(self.introduccion)
            return self.siguiente()
        if n == 2:
            if not RI.abastecer(p, agua=3, materiales=3, piezas=3):
                return self.leer()
            d.update(salud=100, energia=100)
            mensaje = tr("Traje reparado. Energía al máximo. Recibes tres unidades de cada recurso.")
        else:
            coste = ({}, {}, {"agua": 2}, {"materiales": 2, "piezas": 2})[d["sector"]]
            if not RI.gastar(p, **coste):
                self.destino = 2 if 2 not in self.visitados else 3
                return self.leer(tr("Faltan recursos. Recoge o compra un lote."))
            mensaje = (tr("La radio capta los golpes de un piloto atrapado en el Sol de Sal."),
                       tr("Liberas al piloto. Te da las coordenadas de un refugio."),
                       tr("Vuelve el riego. La cosecha alimentará al convoy."),
                       tr("El faro ilumina los muelles. El convoy puede partir."))[d["sector"]]
        self.visitados.add(n)
        d["paradas"] = sorted(self.visitados)
        self.destino = 4 if 1 in self.visitados else 1
        self.leer(mensaje)

    def siguiente(self):
        d = self.d
        sector = d["sector"] + 1
        if sector == len(SECTORES):
            if not RI.abastecer(self.p, agua=5, materiales=5, piezas=5):
                return
            n = d.get("convoyes")
            d["convoyes"] = n + 1 if type(n) is int and n > 0 else 1
        for k in ("paradas", "pos", "patrulla", "hielo", "baja", "eco_aliado", "laboratorio", "reposo", "lote_creado"):
            d.pop(k, None)
        d.update(salud=100, energia=100, sector=sector % len(SECTORES))
        if sector == len(SECTORES):
            self.app.cerrar(self)
            return self.anunciar(tr("Convoy a salvo. Recibes cinco unidades de cada recurso. Puedes iniciar otra expedición."))
        self.cargar(sector)
        self.al_entrar()
