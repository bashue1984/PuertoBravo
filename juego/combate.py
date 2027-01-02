"""Combate, daños, peatones, nivel de búsqueda y policía."""
from .palabras import decimal
from .defensa import aturde, cargas, carga_txt
from . import impactos_urbanos as IU, hacienda_local as HL
from . import traje_sigilo_estado as TS
from .antichauvinismo import ataque
from .menus import Menu, Opcion
from . import armas_epocas, aspersores, equitacion, implementos_montados, magia, magia_combate, pacifismo
from . import limpieza_combate, maquinas_limpieza, defensas_psionicas as DP, traje_orbital
from . import proteccion_jugador as PJ, continuacion_vida, espiritu, posesion_estado as PE, inventario_npc as IN, control_actor as CA
from .i18n import tr
from . import ediciones_frente, puesto_fijo, retransmisiones
from . import reliquias, karma_vidas, telepatia_nucleo
from .estado_infancia import activa as infancia_activa
import math, random

import pygame

from . import caos, combate_sin_armas, infancia_pertenencias, custodia_prision
from . import gente as G, mundo as M
from . import necesidades_npc as NN, nucleo_estado as NE, nucleo_combate as NC
from . import ventanillas, seleccion_robo, policia_mapa as PM, policia_personal as PP, expulsion_vehiculos as EV
from .entidades import Objeto, Persona, Vehiculo
from .menus import Dialogo

UMBRAL = [1, 4, 8, 13, 20]
# Cuántas patrullas persiguen como mucho con cada nivel de búsqueda, y cada cuántos segundos llega una nueva.
PATRULLAS = {1: 1, 2: 1, 3: 2, 4: 3, 5: 4}
RITMO_PATRULLAS = {1: 9.0, 2: 7.0, 3: 6.0, 4: 5.0, 5: 4.0}

RIVAL_CAE = (tr("cae a la lona."), tr("se va al suelo y no se levanta."), tr("besa la lona."), tr("se desploma: fuera de combate."), tr("dobla las rodillas y cae."))

def _num(x):
    """Un número como se dice en el idioma del juego: 0,4 en español y 0.4 en inglés; 35 y no 35.0 (issue 121, B8e1)."""
    return f"{float(x):.2f}".rstrip("0").rstrip(".").replace(".", decimal())

def _grado(valor, tramos, ultimo):
    return next((nombre for tope, nombre in tramos if valor < tope), ultimo)


def ficha_corta(a):
    """Lo justo para comparar armas de un vistazo, en la propia opción del menú."""
    if a.get("vigilancia"):
        return tr("sin daño, colocación a cualquier distancia del mapa")
    cuerpo = a.get("tipo") == "cuerpo"
    if a.get("tipo") == "defensa":
        return tr('sin daño, alcance {_num} metros').format(_num=(_num(a.get('alcance', 0))))
    return tr('daño {_num}, ').format(_num=(_num(a.get('dano', 0)))) + (tr("cuerpo a cuerpo") if cuerpo else tr('alcance {_num} metros').format(_num=(_num(a.get('alcance', 0)))))


def ficha_arma(a):
    """Daño, alcance, cadencia y precisión de un arma, con palabras y con cifras. Sale de los datos del arma, así que vale para las de los mods."""
    if a.get("proyectil_historico"):
        return tr("Daño: {dano}. Alcance: {alcance} metros. Tiempo entre disparos: {cadencia} s. Q fija el objetivo, Espacio dispara y R recarga.").format(
            dano=a["dano"], alcance=a["alcance"], cadencia=a["cadencia"])
    if a.get("vigilancia"):
        return tr("No dispara ni explota. Cada objetivo nuevo utiliza un dispositivo. El micrófono y el localizador se consultan desde el móvil.")
    dano, alcance, cad, prec = float(a.get("dano", 0)), float(a.get("alcance", 0)), float(a.get("cadencia", 1) or 1), float(a.get("precision", 1))
    tipo = a.get("tipo")
    if a.get("truco") == "extintor":                            # el extintor de los trucos: no hace daño
        return tr('Daño: ninguno. Apaga los fuegos y los vehículos que arden a {n} metros. Trae {c} descargas; cuando se acaba, se compra otro.').format(n=_num(alcance), c=int(a.get('cargador', 20)))
    if a.get("especial") == "aspersor":
        return aspersores.ficha(a)
    if tipo == "defensa":
        return " ".join((tr('Daño: ninguno, es un espray de defensa. A quien le da en la cara le deja tosiendo, sin ver y sin poder atacar unos {n} segundos.').format(n=_num(aturde(a))),
                         tr('Alcance: {_num} metros.').format(_num=_num(alcance)),
                         tr('Cadencia: una pulverización cada {v} segundos.').format(v=_num(cad)),
                         tr('Trae {n} pulverizaciones; cuando se acaba, se compra otro.').format(n=cargas(a)),
                         tr('Llevarlo es legal. Usarlo para defenderte no es delito; usarlo contra quien no te ha hecho nada, sí.')))
    golpe = tr("por golpe") if tipo == "cuerpo" else tr("por explosión, en el centro") if tipo == "explosivo" else tr("por bala")
    # Cada grado, su frase entera: «bajo», «corto» o «baja» sueltos no se traducen bien (issue 121, B8e1)
    plantilla = _grado(dano, ((20, tr('Daño bajo: {n} puntos {golpe}; un peatón aguanta 50 y tú, 100')),
                              (40, tr('Daño medio: {n} puntos {golpe}; un peatón aguanta 50 y tú, 100')),
                              (70, tr('Daño alto: {n} puntos {golpe}; un peatón aguanta 50 y tú, 100'))),
                       tr('Daño muy alto: {n} puntos {golpe}; un peatón aguanta 50 y tú, 100'))
    partes = [plantilla.format(n=_num(dano), golpe=golpe)]
    if tipo == "cuerpo":
        partes.append(tr('Alcance: cuerpo a cuerpo, {_num} metros').format(_num=(_num(alcance))))
    else:
        plantilla = _grado(alcance, ((25, tr('Alcance corto: {n} metros')), (50, tr('Alcance medio: {n} metros'))), tr('Alcance largo: {n} metros'))
        partes.append(plantilla.format(n=_num(alcance)))
    if tipo == "explosivo" and a.get("radio"):
        partes.append(tr('La explosión alcanza {_num} metros alrededor').format(_num=(_num(a['radio']))))
    ritmo = _grado(cad, ((0.2, tr("muy rápida")), (0.5, tr("rápida")), (0.9, tr("media"))), tr("lenta"))
    automatica = tr(", automática: dispara mientras mantienes pulsado") if a.get("automatica") else ""
    clase = "cuerpo" if tipo == "cuerpo" else "explosivo" if tipo == "explosivo" else "fuego"
    if cad < 0.34 and _pl():                                      # el polaco, con sus tres formas del plural (latki/walka_liczebniki.py)
        que = {"cuerpo": "cios", "explosivo": "rzut", "fuego": "strzał"}[clase]
        partes.append(tr('Cadencia {ritmo}: unos {int} {que}s por segundo').format(ritmo=ritmo, int=_ile_pl_walka(int(round(1 / cad)), que), que="") + automatica)
    elif cad < 0.34:
        plantilla = {"cuerpo": tr('Cadencia {ritmo}: unos {n} golpes por segundo'), "explosivo": tr('Cadencia {ritmo}: unos {n} lanzamientos por segundo'),
                     "fuego": tr('Cadencia {ritmo}: unos {n} disparos por segundo')}[clase]
        partes.append(plantilla.format(ritmo=ritmo, n=int(round(1 / cad))) + automatica)
    elif cad == 1:
        plantilla = {"cuerpo": tr('Cadencia {ritmo}: un golpe cada segundo'), "explosivo": tr('Cadencia {ritmo}: un lanzamiento cada segundo'),
                     "fuego": tr('Cadencia {ritmo}: un disparo cada segundo')}[clase]
        partes.append(plantilla.format(ritmo=ritmo))
    else:
        plantilla = {"cuerpo": tr('Cadencia {ritmo}: un golpe cada {n} segundos'), "explosivo": tr('Cadencia {ritmo}: un lanzamiento cada {n} segundos'),
                     "fuego": tr('Cadencia {ritmo}: un disparo cada {n} segundos')}[clase]
        partes.append(plantilla.format(ritmo=ritmo, n=_num(cad)))
    if tipo != "explosivo":
        plantilla = _grado(prec, ((0.75, tr('Precisión baja: acierta {n} de cada cien, y menos cuanto más lejos')),
                                  (0.85, tr('Precisión regular: acierta {n} de cada cien, y menos cuanto más lejos')),
                                  (0.93, tr('Precisión buena: acierta {n} de cada cien, y menos cuanto más lejos'))),
                           tr('Precisión muy buena: acierta {n} de cada cien, y menos cuanto más lejos'))
        partes.append(plantilla.format(n=int(round(prec * 100))))
    if a.get("cargador") and tipo == "fuego":
        partes.append(tr('Cargador de {int} balas').format(int=(int(a['cargador']))))
    if tipo != "cuerpo":
        partes.append(tr("No hace ruido") if not a.get("ruido", 2) else tr("Hace mucho ruido") if a.get("ruido", 2) >= 3 else tr("Hace ruido"))
    return ". ".join(partes) + "."


def ayuda_arma(a):
    """La descripción del arma y, detrás, su ficha."""
    return " ".join(t for t in (str(a.get("desc", "")).strip(), ficha_arma(a)) if t)

def unidad(a, n):
    """«bala», «granada», «cóctel»...: lo dicen los datos de cada arma («unidad»: singular|plural)."""
    sing, _, plur = str(a.get("unidad") or (tr("pulverización|pulverizaciones") if a.get("tipo") == "defensa" else "bala|balas")).partition("|")
    return sing if n == 1 else (plur or sing + "s")


def municion_txt(a, m):
    """La munición de un arma tuya, con su unidad: «12 balas y 30 de reserva», «1 granada y 2 de reserva». Un espray, sus pulverizaciones."""
    if a.get("tipo") == "defensa" and a.get("unidad"):         # el extintor de los trucos: sus descargas
        return tr('quedan {n} {unidad}').format(n=m['cargador'], unidad=unidad(a, m['cargador'])) if m['cargador'] > 0 else tr("vacío")
    if a.get("tipo") == "defensa":
        return tr('quedan {v}').format(v=carga_txt(m['cargador'])) if m['cargador'] > 0 else tr("vacío")
    return tr('{cargador} {unidad} y {reserva} de reserva').format(cargador=(m['cargador']), unidad=(unidad(a, m['cargador'])), reserva=(m['reserva']))

# A esta distancia de ti, quien huye se ha puesto a salvo y deja la calle (sale otro en su lugar más tarde).
HUIDA_LEJOS = 60.0

class Combate:
    # ------------------------------------------------------------------ armas
    def arma(self):
        if PE.activa(self):
            return IN.arma(self, PE.actor(self))
        if self.j.arma in magia.IDS:
            return magia.ficha(self, self.j.arma) or self.armas_d["punos"]
        if maquinas_limpieza.es_producto(self, self.j.arma):
            return maquinas_limpieza.producto(self, self.j.arma) or self.armas_d["punos"]
        return combate_sin_armas.arma(self, self.armas_d.get(self.j.arma, self.armas_d["punos"]))

    def dar_arma(self, ident, balas=0):
        a = self.armas_d.get(ident)
        if not a:
            return
        j = self.j
        if ident not in j.armas:
            j.armas[ident] = {"cargador": a.get("cargador", 0), "reserva": 0}
            n = self.sis.numeros_armas.numero(ident)
            self.decir(tr('Consigues: {nombre}.').format(nombre=(a['nombre'])) + (tr(' Es el arma número {n}.').format(n=(n)) if n else tr(" Elígela con la coma o con la tecla I.")))
            if infancia_pertenencias.permitido(self, "armas", ident):
                j.arma = ident
        if a["tipo"] in ("fuego", "explosivo"):
            j.armas[ident]["reserva"] += balas

    def elegir_arma(self, idx, paso=1):
        j = self.j
        if infancia_pertenencias.menor(self):
            ident = (idx if isinstance(idx, str) else self.orden_armas[idx]
                     if isinstance(idx, int) and 0 <= idx < len(self.orden_armas) else "")
            if infancia_pertenencias.bloquear(self, "armas", ident):
                return
        if self.mision and self.mision["def"].get("solo_punos") and idx != "punos" and not self.truco_gimnasio():
            self.app.son("error")                                # en el ring y en la jaula, solo los puños: ni katana ni nada
            self.decir(tr("En un combate del gimnasio solo valen los puños."), True)
            return
        if isinstance(idx, str):
            if idx in magia.IDS and idx not in magia.disponibles(self):
                return
            j.arma = idx
        elif idx is None:
            mias = [a for a in self.orden_armas if a in j.armas] + magia.disponibles(self) + maquinas_limpieza.productos(self)
            j.arma = mias[(mias.index(j.arma) + paso) % len(mias)] if j.arma in mias else "punos"
        else:
            ident = self.sis.numeros_armas.arma_de(idx)          # de serie, el orden de siempre (numeros_armas.py)
            if ident is None:
                return
            if ident not in j.armas:
                self.decir(tr('No tienes {nombre}.').format(nombre=(self.armas_d[ident]['nombre'])), True)
                return
            j.arma = ident
        magia.al_preparar(self, j.arma)
        a = self.arma()
        self.son("amartillar", vol=0.4, cat="interfaz")
        t = a["nombre"]
        if self.datos.get("coleccion_frente"):
            t = ediciones_frente.nombre(self, a)
        if a.get("especial") == "limpieza" and not j.veh:
            t = maquinas_limpieza.etiqueta(self, a["id"])
        if a["tipo"] in ("fuego", "explosivo", "defensa"):
            m = j.armas[j.arma]
            t += ", " + municion_txt(a, m)
        if ediciones_frente.portatil(self):
            self.parar_paseo()
            self._paso_manual_credito = None
            t += ". " + (puesto_fijo.estado(self) or ediciones_frente.aviso(self))
        if j.veh and (j.arma == "punos" or a.get("especial") == "implemento"):
            aviso = implementos_montados.anunciar(self)
            if aviso:
                t += "." + aviso
        self.decir(t, True)

    def tecla_enfundar_txt(self):
        """La tecla que guarda y saca el arma: el 0, o la que hayas puesto en su lugar."""
        k = teclado._mapa(self.cfg).get(pygame.K_0, pygame.K_0) if self.cfg["teclas"] else pygame.K_0
        return teclado.nombre(k)

    def enfundar_arma(self):
        """La tecla 0: guarda el arma que llevas en la mano y te quedas con los puños, sin perderla; otra pulsación la
        vuelve a sacar. Para hablar con la gente o pasear sin que nadie se asuste."""
        j = self.j
        if j.arma and j.arma != "punos":
            j.arma_guardada = j.arma
            nombre = ediciones_frente.nombre(self, self.arma()) if self.datos.get("coleccion_frente") else self.arma()["nombre"]
            j.arma = "punos"
            self.son("amartillar", vol=0.3, cat="interfaz", tono=0.7)
            if puesto_fijo.sentado(self):
                return self.decir(nombre + ". " + puesto_fijo.estado(self), True)
            return self.decir(tr('Guardas {nombre}. Vas sin armas: nadie ve que vas armad[o|a]. El {tecla} la vuelve a sacar.').format(nombre=nombre, tecla=self.tecla_enfundar_txt()), True)
        guardada = getattr(j, "arma_guardada", "") or ""
        if (guardada in j.armas or guardada in magia.disponibles(self) or guardada in maquinas_limpieza.productos(self)) and guardada != "punos":
            if self.mision and self.mision["def"].get("solo_punos") and not self.truco_gimnasio():
                self.app.son("error")
                return self.decir(tr("En un combate del gimnasio solo valen los puños."), True)
            return self.elegir_arma(guardada)
        self.app.son("menu_borde", cat="interfaz")
        self.decir(tr("Ya vas sin armas y no tienes ningún arma guardada."), True)

    def capacidad(self, ident):
        """Balas que caben en el cargador de un arma tuya: la mitad más si lleva el cargador ampliado."""
        a = self.armas_d.get(ident) or {}
        n = int(a.get("cargador", 0))
        return int(n * 1.5) if self.j.armas.get(ident, {}).get("ampliado") and a.get("tipo") == "fuego" else n

    def recargar(self):
        if infancia_pertenencias.bloquear(self, "armas", self.j.arma):
            return
        j = self.j
        a = self.arma()
        if a["tipo"] not in ("fuego", "explosivo"):
            return
        proyectil = a.get("proyectil_historico")
        if proyectil and not armas_epocas.disponible(self):
            return
        m = j.armas[j.arma]
        falta = self.capacidad(j.arma) - m["cargador"]
        if falta <= 0:
            self.decir(tr("Ya hay un proyectil preparado.") if proyectil else tr("El cargador está lleno."), True)
        elif m["reserva"] <= 0:
            self.app.son("error")
            self.decir(tr("No te queda munición de reserva."), True)
        else:
            n = min(falta, m["reserva"])
            m["cargador"] += n
            m["reserva"] -= n
            j.t_ataque = max(j.t_ataque, 0.9) if proyectil else 0.9
            self.son(a.get("sonido_recarga", "recarga"), vol=0.7)
            if proyectil:
                self.decir(municion_txt(a, m), True)

    # --------------------------------------------------------------- objetivos
    def alcance_avistar(self):
        """Hasta dónde llega a ver y fijar enemigos con el arma en la mano: cuarenta y cinco metros o, con un arma de más
        alcance (el rifle de precisión, el lanzacohetes), un poco más que su alcance. Los de una misión aparecen a esa
        distancia. La lista de objetivos (_objetivos) mira hasta noventa metros como poco, para avisar de quien se acerca
        (issue 122, B8d: lo que decía este texto era el radio de la lista, no el de avistar)."""
        a = self.armas_d.get(self.j.arma or "punos", {})
        return max(45.0, float(a.get("alcance", 0)) * 1.1) if a.get("tipo") == "fuego" else 45.0

    def _objetivos(self, todos=False):
        mapa = trucos_armas.activo(self, "alcance_mapa")
        x, y = self.pos()
        lista = []
        radio = max(90.0, self.alcance_avistar())
        for p in self.personas:
            aviso = p.tag == "aviso" and getattr(p, "sospechoso", False)
            if not p.muerto and not NN.oculto(self, p) and equipo_especial.vision(self,self.j,p) and (p.hostil or todos or aviso) and (mapa or p.dist(x, y) < (max(radio, 160.0) if aviso else radio)):
                if p.tipo in ("aliado", "perro") and not self.cfg["fuego_amigo"]:
                    continue                                     # sin fuego amigo, a los tuyos ni se les apunta
                if todos and caos.excluir_peaton(self, p):       # sin poder atacar a la gente, a quien no te ha hecho nada ni se le fija (caos.py, 1.8.4)
                    continue
                lista.append(p)
        for v in self.vehiculos:
            if v.muerto or v is self.j.veh or not equipo_especial.vision(self,self.j,v):
                continue
            if ((v.hostil or v.tag == "objetivo" or (todos and v.ia != "aparcado")) and (mapa or v.dist(x, y) < 250)) or (todos and caos.fijable(self, v, x, y, sin_distancia=mapa)):
                lista.append(v)
        lista += self.sv_objetivos(todos)                        # en un servidor, también los otros jugadores
        lista.sort(key=lambda e: e.dist(x, y))
        return lista

    DISPARO_VEH = (tr("Puedes responder sin bajarte: pulsa Q para fijar a quien tengas cerca y Control para disparar desde el vehículo, con un arma de fuego en la mano. "
                   "La tecla I cambia de arma."))

    def recordar_disparo_veh(self):
        """Una vez por partida, cuando viene a cuento: vas en un vehículo, llevas un arma de fuego y tienes enemigos cerca
        (los de una misión, una banda que te ha visto, quien te persigue). Antes solo se decía si llegaban a dispararte."""
        j = self.j
        if not j.veh or "disparo_veh" in j.recordado or self.mundo.tipo == "mar" or self.de_servicio():
            return
        if not any(self.armas_d.get(i, {}).get("tipo") == "fuego" for i in j.armas):
            return
        x, y = self.pos()
        cerca = any(not e.muerto and e.hostil and e.activo and e.tipo != "policia" and e.dist(x, y) < 45 for e in self.personas) or \
            any(not o.muerto and (o.hostil or o.tag == "objetivo") and o is not j.veh and not self.es_patrulla(o) and o.dist(x, y) < 60 for o in self.vehiculos)
        if cerca:
            j.recordado.append("disparo_veh")
            self.son("notificacion", cat="interfaz")
            self.decir(tr("Tienes enemigos cerca y vas al volante. ") + self.DISPARO_VEH, canal="combate")

    def fijar(self, any_=False, callar=False):
        mision = objetivos_mision.actuales(self)
        if not mision and not callar and self.truco_fijar_objeto():            # sin tarea, conserva la selección normal de objetos
            self.__dict__.pop("_q_objeto_mision", None)
            return None
        lista = self.truco_objetivos(any_)                      # la Q recorre la categoría elegida (trucos.py)
        filtro = self.sis.fijar_filtro
        if lista is None:                                       # todos, las bandas, la policía o los peatones, con Alt Q (fijar_filtro.py)
            lista = self._objetivos(True) if any_ else filtro.sola() if callar else filtro.lista()
        if mision:
            lista = objetivos_mision.combinar(self, lista, mision)
        lista = [o for o in lista if not TS.activo(self, o)]
        if not lista:
            self.objetivo = None
            if not callar:
                seleccion_robo.anotar(self, None, "q")
                self.decir(filtro.nadie() if not any_ else tr("No hay nadie cerca."), True)
            return None
        anterior = self.objetivo or getattr(self, "_q_objeto_mision", None)
        if anterior in lista:
            self.objetivo = lista[(lista.index(anterior) + 1) % len(lista)]
        else:
            self.objetivo = lista[0]
        o = self.objetivo
        if not callar:
            seleccion_robo.anotar(self, o, "q")
        self.__dict__.pop("_q_objeto_mision", None)
        self._q_referencia_mision = o if o in mision else None
        if isinstance(o, Objeto):
            self.objetivo, self._q_objeto_mision = None, o
            self.fijar_gps(o.x, o.y, o.nombre, cosa=o, callar=True)
            if not callar:
                self.decir(tr("Objeto marcado en el GPS: ") + self.situar(o.x, o.y, o.nombre) + tr('. {n} en total.').format(n=len(lista)), True)
            return None
        self.t_objetivo = 0.0
        if not callar:
            self.app.vibrar(0.0, 0.5, 60)                   # objetivo fijado
            self.decir(tr("Fijado: ") + self.situar(o.x, o.y, PP.nombre(o, o.nombre)) + tr('. {len} en total.').format(len=(len(lista))) + self.fijado_extra(o) + NN.descripcion(self, o) + justicia_npc.descripcion(self, o), True)
        return o

    def atacar(self):
        if infancia_activa(self):
            return
        equipo, herramienta = limpieza_combate.accion(self)
        if equipo and herramienta is None:
            return
        if self.j.arma in magia.IDS and not PE.activa(self) and puesto_fijo.perfil(self) is None:
            return magia_combate.lanzar(self)
        if pacifismo.activo(self):
            if not PE.activa(self) and puesto_fijo.perfil(self) is None and self.arma().get("truco") == "extintor":
                if self.j.t_ataque <= 0 and not self.transicion and not equipo_especial.incapacitado(self, self.j):
                    self.truco_usar_arma(self.arma())
                return
            pacifismo.avisar(self)
            return
        if PE.activa(self):
            return CA.atacar(self, PE.actor(self))
        if espiritu.observador(self) or not self.sis.salud_social.puede_combatir():
            return
        j = self.j
        if equipo_especial.incapacitado(self, j) or j.t_ataque > 0 or self.transicion:
            return
        if misiones_seguimiento.atacar(self):
            return
        puesto = puesto_fijo.perfil(self)
        if puesto is None and vigilancia_armas.atacar(self):
            return
        if NC.blanco_protegido(self, self.objetivo) and (puesto or self.arma()).get("truco") != "extintor":
            trucos_mandos.ensayar(self, puesto, herramienta)
            return
        if puesto is None and self.arma().get("proyectil_historico") and not armas_epocas.disponible(self):
            return
        if puesto is None and self.arma().get("reliquia"):
            return reliquias.disparar(self)
        if puesto is None and j.veh is not None and self.arma()["tipo"] == "fuego" and not self.sis.ventanillas.antes_de_disparar():
            return                                               # con la ventanilla subida, no a través del cristal (1.8.6, foro 1073)
        if puesto is None and self.arma().get("especial") == "aspersor":
            return self.rociar_campo(self.arma(), seleccion_robo.obtener_seleccion(self))
        a = puesto or herramienta or implementos_montados.resolver(self, self.arma())
        if a is None:
            return
        if herramienta and not limpieza_combate.preparar(self, herramienta):
            return
        implemento = a.get("especial") in ("implemento", "limpieza", "envase")
        if self.rendido:
            self._romper_rendicion(tr("Atacas con las manos arriba: se acabó la rendición."))
        self._t_ultimo_ataque = self.t                   # quien te ve, sabe que la acabas de usar (ia.arma_a_la_vista)
        if a.get("especial") and not equipo_especial.local(self):
            return
        x, y = self.pos()
        if puesto is None and not herramienta and not (j.veh and implemento) and (trucos_armas.pendiente(self) or trucos_armas.lanzar(self, a)):
            return
        fuego = a["tipo"] == "fuego"
        if a.get("truco") and self.truco_usar_arma(a):            # la mina, el lanzallamas y el extintor (trucos_mundo.py)
            return
        if a["tipo"] == "explosivo":
            self._lanzar_explosivo(a, x, y)
            return
        if a["tipo"] == "defensa":                               # el espray de gas pimienta (defensa.py)
            self.rociar(a)
            return
        if j.veh and not fuego and not implemento and not self.truco_puede_arma_veh(a):
            self.decir(tr("Desde el vehículo solo puedes usar armas de fuego: pulsa I para elegir una, Q para fijar a quien tengas cerca y Control para disparar."), True)
            j.t_ataque = 0.5
            return
        ruido = False
        desgaste = 0.0
        if puesto is not None:
            self.son(a["sonido"])
            ruido = True
        elif fuego:
            m = j.armas[j.arma]
            if m["cargador"] <= 0 and self.truco_municion(a):       # munición infinita (trucos.py)
                m["cargador"] = max(1, self.capacidad(j.arma))
            if m["cargador"] <= 0:
                self.son("sin_balas")
                j.t_ataque = 0.3
                if m["reserva"] > 0:
                    self.recargar()
                else:
                    self.decir(tr("Sin munición."), True)
                return
            if not self.truco_municion(a):
                m["cargador"] -= 1
            desgaste = self.sis.desgaste.disparo(j.arma)
            if not a.get("proyectil_historico"):
                self.cm_disparo(x, y)                            # los casquillos quedan en el suelo (pruebas_crimen.py)
                self.sis.heridas.al_disparar(m, a)               # el silenciador que se gasta, la munición y la pólvora (heridas.py)
            self.app.vibrar(0.35, 0.1, 70)                       # el retroceso en el mando, se acierte o no
            if m.get("silenciador") or self.sis.heridas.silenciosa(a):      # con silenciador o subsónica: un chasquido seco, y nadie se entera
                self.son(a["sonido"], vol=0.3, tono=random.uniform(1.5, 1.6))
            else:
                self.son(a["sonido"], vol=0.75, tono=random.uniform(0.96, 1.04))
                self.sv_ruido("d:" + a["id"])                    # en un servidor, los demás jugadores oyen el disparo
                if a.get("ruido", 2) > 0:
                    ruido = True
            if not m["cargador"] and a.get("sonido_vacio"):
                self.son(a["sonido_vacio"], vol=0.75)
        else:
            self.son(a["sonido"] if a.get("sonido_acierto") else "golpe_aire", vol=0.5)
        j.t_ataque = a["cadencia"]
        o = self.objetivo
        mapa = trucos_armas.activo(self, "alcance_mapa")
        if implemento:
            o = implementos_montados.blanco(self, a, mapa)
            if o is None:
                return
        if mapa and not trucos_armas.valido(self, o):
            if ruido:
                self._ruido_disparo(x, y, defensa=False)
            return                                              # nunca cambia a otro blanco sin pulsar Q
        if not mapa and o is not None and (o.muerto or o.dist(x, y) > max(a["alcance"], 60) * 1.5):
            o = None
        if not mapa and (o is None or (not fuego and o.dist(x, y) > a["alcance"])):
            cand = [e for e in self.sis.fijar_filtro.sola() if e.dist(x, y) <= a["alcance"] and not NC.blanco_protegido(self, e)]
            if not cand and not fuego:
                cand = [p for p in self.personas if not p.muerto and p.tipo not in ("aliado", "perro") and p.dist(x, y) <= a["alcance"] and not caos.excluir_peaton(self, p) and not NC.blanco_protegido(self, p)]
            if cand and (self.cfg["punteria"] == "completa" or not fuego):
                o = cand[0]
                if fuego:
                    self.objetivo = o
            elif cand:
                # puntería manual: hay que estar encarado al enemigo
                frente = j.veh.rumbo if j.veh else j.rumbo
                enc = [e for e in cand if abs(M.norm180(M.rumbo_a(e.x - x, e.y - y) - frente)) < 25]
                o = enc[0] if enc else None
        if fuego and not mapa and self.mira_a_mano():
            o = self.mira_blanco(a["alcance"])
            if o is None:
                self.mira_fallo(a)
        if o is not None and (NC.blanco_protegido(self, o) or not equipo_especial.vision(self,j,o)):
            o = None
        defensa = defensa_propia.iniciar(self, o)
        if ruido:
            self._ruido_disparo(x, y, defensa=defensa)
        if o is None:
            if not fuego:
                caos.golpe_a_mano(self, a, x, y)                 # nadie a tu alcance: el vehículo que tienes pegado (caos.py, 1.8.4, issue 92)
            return
        d = self.dist_tiro(o, x, y)                              # volando, la altura también cuenta
        if not mapa and d > a["alcance"] * self.sis.heridas.factor_alcance(a):
            if fuego and self.t - self.t_fuera_alcance > 2.5:
                self.t_fuera_alcance = self.t
                self.decir(tr('Fuera de alcance: {metros}.').format(metros=(M.metros(d))), canal="combate")
            return
        if getattr(o, "tipo", "") == "jugador":                  # otro jugador: si le das o no lo decide el servidor
            if not fuego:
                self.son(a["sonido"], xy=(o.x, o.y), ref=6)
            self.sv_atacar(o, a)
            return
        prob = a["precision"] * (1.0 - 0.5 * d / a["alcance"]) if fuego and not mapa else a["precision"]
        if j.veh and not implemento:
            prob *= 0.75
        if self.cfg["dificultad"] == "facil":
            prob = min(1.0, prob + 0.12)
        prob = max(0.05, min(1.0, prob + 0.012 * self.nivel("punteria") + self.mod_punteria() + self.vc_punteria() + self.mira_bonus() + self.sis.habilidades.extra("acierto") + desgaste + self.sis.heridas.punteria_tiro(a, d)))
        if getattr(self, "cubierto", None):
            prob *= 0.85                                         # desde detrás de algo se apunta peor
        if random.random() > prob:
            if a.get("proyectil_historico"):
                self.son("golpe", xy=(o.x, o.y), ref=8, maxd=120, vol=.35)
            elif fuego:
                self.son("bala_impacto", xy=(o.x + random.uniform(-2, 2), o.y + random.uniform(-2, 2)), ref=8, maxd=120, vol=0.6)
                self.sis.heridas.al_fallar(o, a)                 # rebotes y fuego de supresión (heridas.py)
            return
        if self.cfg["aviso_acierto"]:                        # has dado: un toque agudo y un golpe corto en el mando
            self.son("tono_objetivo", cat="interfaz", vol=0.45, tono=self.tono_acierto(o, a["dano"]))      # más agudo cuanto menos le queda, con su opción
            self.app.vibrar(0.15, 0.8, 90)
        if a.get("proyectil_historico"):
            self.son("golpe", xy=(o.x, o.y), ref=10, maxd=150)
        if isinstance(o, Vehiculo) and caos.vehiculo_herido(self, o, a, fuego):      # uno de la calle: chapa, cristales, quien va dentro y la ley (caos.py)
            pass
        elif isinstance(o, Vehiculo):
            if not a.get("proyectil_historico"):
                self.son("bala_impacto", xy=(o.x, o.y), ref=10, maxd=150)
            self.danar_vehiculo(o, a.get("contra_fs", a["dano"] * 0.55) * self.sis.heridas.factor_vehiculo(a), arma_jugador=True)
        else:
            if not fuego:
                self.son(a.get("sonido_acierto", a["sonido"]), xy=(o.x, o.y), ref=6)
            self.ganar_xp("punteria", 4)
            self.sis.noqueo.golpe = None if fuego else a         # con los puños o el bate, el golpe que tumba deja KO (noqueo.py)
            try:
                self.danar_persona(o, a["dano"] * (self.vp_fuerza() * self.sis.combate_mas.remate(o) if not fuego else self.sis.heridas.factor_persona(a)))      # cuerpo a cuerpo pega más quien está en forma
            finally:
                self.sis.noqueo.golpe = None
            if herramienta:
                limpieza_combate.aire(self, a, o)

    def _lanzar_explosivo(self, a, x, y):
        if misiones_seguimiento.atacar(self):
            return
        if a.get("vigilancia"):
            vigilancia_armas.atacar(self)
            return
        j = self.j
        m = j.armas[j.arma]
        antes = dict(m) if self.truco_municion(a) else None       # explosivos infinitos (trucos.py)
        if antes is not None and m["cargador"] <= 0:
            m["cargador"] = 1
            antes["cargador"] = max(1, antes["cargador"])
        if m["cargador"] <= 0:
            if m["reserva"] > 0:
                m["reserva"] -= 1
                m["cargador"] = 1
            else:
                self.son("sin_balas")
                self.decir(tr('No te quedan: {nombre}.').format(nombre=(a['nombre'])), True)
                j.t_ataque = 0.4
                return
        m["cargador"] -= 1
        if m["reserva"] > 0 and a.get("cargador", 1) == 1:
            m["reserva"] -= 1
            m["cargador"] = 1
        if antes is not None:
            m.update(antes)
        j.t_ataque = a["cadencia"]
        o = self.objetivo
        mapa = trucos_armas.activo(self, "alcance_mapa")
        if mapa and not trucos_armas.valido(self, o):
            o = None
        elif not mapa and (o is None or o.muerto or self.dist_tiro(o, x, y) > a["alcance"]):
            cand = [e for e in self._objetivos(False) if e.dist(x, y) <= a["alcance"] and not NC.blanco_protegido(self, e)]
            o = cand[0] if cand else None
        if o is not None:
            tx, ty, tz = trucos_armas.posicion(self, o)
        else:
            rad = math.radians(j.veh.rumbo if j.veh else j.rumbo)
            tx, ty = x + math.sin(rad) * a["alcance"] * 0.6, y + math.cos(rad) * a["alcance"] * 0.6
            tz = 0.0
        self.son(a["sonido"], vol=0.7)
        d = math.dist(trucos_armas.posicion(self), (tx, ty, tz))
        defensa = defensa_propia.iniciar(self, o)
        self.explosiones.append({"defensa_uso": defensa, "t": 0.35 + d / 45.0, "x": tx, "y": ty, "radio": a.get("radio", 8), "dano": a["dano"], "arma": a["id"],
                                 "sigue": o if mapa or getattr(o, "volando", False) else None,
                                 "z": tz, "tr_alcance": mapa})
        self.decir(tr('Quedan {v}.').format(v=(m['cargador'] + m['reserva'])), canal="combate")

    def dist_tiro(self, o, x, y):
        """La distancia de tiro hasta o: la del suelo y, si vas volando, también la altura (en el foro, a 800 metros
        se acertaba a un atracador de la calle)."""
        alt = self.vuelo_alt() if hasattr(self, "vuelo_alt") else 0.0
        if hasattr(o, "x") and hasattr(o, "y"):
            tx, ty, tz = trucos_armas.posicion(self, o)
            return math.hypot(tx - x, ty - y, tz - alt)
        # Conserva el contrato de los objetivos que solo ofrecen dist(), y el
        # origen de tiro recibido por el llamador, no la posición actual del jugador.
        d = o.dist(x, y)
        return math.hypot(d, alt) if alt > 0 else d

    def _va_contigo(self, p):
        """Tu perro o un guardaespaldas que viaja contigo en el vehículo: va donde tú (extras.py, extras3.py)."""
        return bool(self.j.veh) and p.tipo in ("aliado", "perro") and getattr(p, "puesto", None) is None and getattr(p, "espera", None) is None

    def _estallar(self, e):
        if pacifismo.explosivo(self, e) or (equipo_especial.responsabilidad_jugador(e) and NC.blanco_protegido(self, e.get("sigue"))):
            return
        if infancia_activa(self) and getattr(self, "_cm_autor_npc", None) is None:
            return
        if equipo_especial.estallar(self, e):
            return
        jugador = equipo_especial.responsabilidad_jugador(e)
        autor = None
        if jugador:
            e = self.truco_explosion(e)
            if trucos_armas.explosion(self, e):
                return
        else:
            autor = e.get("autor") or equipo_especial.resolver_fuente(self, e.get("autor_id"))
            if not isinstance(autor, Persona):
                autor = None
            if e.get("dano", 0) <= 0:
                return  # Un efecto especial desconocido no se convierte en granada del jugador.
        j = self.j
        x, y, r = e["x"], e["y"], e["radio"]
        blanco = e.get("sigue")
        efecto = self.armas_d.get(e.get("arma"), {}).get("sonido_explosion", "explosion")
        if blanco is not None and not blanco.muerto:             # iba contra algo que vuela: estalla arriba, junto a él, y abajo no hace nada
            c = self.son(efecto, xy=(blanco.x, blanco.y), ref=30, maxd=400)
            c.alto = 35.0
            if jugador and not defensa_propia.uso(self, e):
                self.delito(3, tr("uso de explosivos"), siempre=self.mundo.policia and random.random() < 0.5)
            self.danar_vehiculo(blanco, e["dano"] * 1.3, arma_jugador=jugador, responsable=jugador, autor=autor,
                                crecimiento_aplicado=e.get("crecimiento_aplicado", False))
            return
        self.son(efecto, xy=(x, y), ref=30, maxd=400)
        if e["dano"] > 0 and abs(e.get("z", 0)) < r:
            IU.explosion(self, x, y, radio=r, potencia=e["dano"])
        self.sis.alarma_golpes.ruido()
        from . import trucos_mundo
        if jugador:
            self.sv_explosion(x, y, e.get("arma"))
            trucos_mundo.explosion(self, x, y)
            if not defensa_propia.uso(self, e):
                self.delito(3, tr("uso de explosivos"), siempre=self.mundo.policia and random.random() < 0.5)
        elif self.truco("fuego_propagable"):
            trucos_mundo.prender(self, x, y, tr("el fuego de una explosión"), responsable=False, autor=autor)
        else:
            self.sis.fuego_vecino.explosion(x, y, autor=autor)
        for p in list(self.personas):
            if self._va_contigo(p):                              # va de copiloto: el vehículo le protege, como a ti
                continue
            if not p.muerto and (p.tipo not in ("aliado", "perro") or self.cfg["fuego_amigo"]):
                d = p.dist(x, y)
                if d < r:
                    dano = e["dano"] * (1 - 0.6 * d / r)
                    if jugador:
                        self.danar_persona(p, dano, crecimiento_aplicado=e.get("crecimiento_aplicado", False))
                    else:
                        self.herir_por_otro(p, dano, autor)
                elif p.tipo == "civil" and d < 50:
                    self.asustar(p, 12)
        for v in list(self.vehiculos):
            d = v.dist(x, y)
            if not v.muerto and d < r + 2 and not getattr(v, "volando", False):
                self.danar_vehiculo(v, e["dano"] * 1.3 * (1 - 0.5 * d / (r + 2)), arma_jugador=jugador,
                                    responsable=jugador, autor=autor, crecimiento_aplicado=e.get("crecimiento_aplicado", False))
        px, py = self.pos()
        d = math.hypot(px - x, py - y)
        if d < r and not j.veh:
            self.danar_jugador(e["dano"] * 0.5 * (1 - d / r), (x, y), atacante=autor)

    def _trato_policia(self):
        """Te han cogido por algo menor: pagar la multa, intentar un soborno o dejarte detener."""
        j, app = self.j, self.app
        multa = self.coste_multa()
        soborno = int(self.coste_multa(para_soborno=True) * 0.6)
        prob = max(0.25, min(0.9, 0.45 + j.reputacion / 200.0))

        def fuera(texto):
            app.cerrar(menu)
            for p in self.personas:
                if p.tipo == "policia":
                    p.t_arresto = 0.0
            self.limpiar_busqueda(hablar=False)
            self.decir(texto)

        def pagar():
            j.dinero -= multa
            self.son("dinero", cat="interfaz")
            self.hon_antecedente(1, tr("Multa pagada a un agente"))
            fuera(tr('Pagas {multa} euros de multa. El agente te deja ir y ya no te buscan. Conservas tus armas.').format(multa=(multa)))

        def sobornar():
            if not self.sis.pagos.hay(soborno):                  # nunca deja el dinero en negativo (issue 122, B8a)
                app.son("error")
                self.decir(tr('No llevas {soborno} euros para el soborno.').format(soborno=soborno), True)
                return
            self.sis.pagos.pagar_soborno(soborno)
            if random.random() < prob:
                self.son("dinero", cat="interfaz")
                self.cambiar_reputacion(1)
                fuera(tr('El agente mira a los lados, se guarda los {soborno} euros y se da la vuelta. Ya no te buscan.').format(soborno=(soborno)))
            else:
                app.cerrar(menu)
                app.son("error")
                self.decir(tr('El agente se queda con los {soborno} euros y además te detiene por intento de soborno.').format(soborno=(soborno)))
                self.detener(sin_trato=True)

        def nada():
            app.cerrar(menu)
            self.detener(sin_trato=True)

        agente_arresto = trucos_robo.agente_detencion(self)
        def robar_y_luchar():
            # Un callback guardado no permite usar el truco tras apagarlo o entrar en red.
            if not trucos_robo.activo(self, "robar_objetivo"):
                return
            if not trucos_robo.robar_agente_detencion(self, agente_arresto):
                self.decir(tr("El agente que te detenía ya no está a tu alcance."), True)
                return
            app.cerrar(menu)
            PP.provocar(self, agente_arresto)
            self._resistir_detencion()
        self.son("esposas", cat="interfaz", vol=0.5)
        lleva = self.oculto_cacheo(self.moc_comprometido())      # te cachea: con mercancía o algo robado encima no hay multa (mochila.py); el compartimento oculto lo puede salvar (tuneo.py)
        if lleva:
            soborno = int(self.coste_multa(para_soborno=True) * 1.5)
            prob = max(0.15, prob - 0.2)
            self.decir(mochila.AJ.frase("frases_cacheo", que=lleva))
        puede_sobornar = self.sis.pagos.hay(soborno)             # con lo que llevas encima sube: si no te llega, no se ofrece (B8a)
        if not puede_sobornar:
            self.decir(tr('Con lo que llevas encima, un soborno costaría {soborno} euros, y no los tienes.').format(soborno=soborno))
        menu = Menu(app, tr('Un agente te ha cogido. Búsqueda de nivel {estrellas}. Tienes {dinero} euros').format(estrellas=(j.estrellas), dinero=(j.dinero)),
                    ([] if lleva else [Opcion(tr("Aceptar un aviso sin multa"), lambda: fuera(tr("El agente te deja ir sin multa."))) if not multa else Opcion(tr('Pagar la multa en el acto: {multa} euros').format(multa=(multa)), pagar, ayuda=tr("Pagas, te quitan la búsqueda y te vas. Conservas las armas y no pasas por comisaría."))]) + ([
                     Opcion(tr('Intentar un soborno: {soborno} euros').format(soborno=(soborno)), sobornar,
                            ayuda=(tr("Con lo que llevas encima, sale más caro que una multa y es más difícil") if lleva else tr("Más barato")) + tr(', y puede salir mal: ahora mismo sale bien unas {int} veces de cada cien, más cuanta más fama tengas. Si sale mal, pierdes ese dinero y te detienen.').format(int=(int(prob * 100))))] if puede_sobornar else []) + [
                     justicia_entrega.opcion(self, lambda: app.cerrar(menu), detenido=True, vigencia=lambda: bool(app.pila) and app.pila[-1] is menu),
                     Opcion(tr("Dejar que te detengan"), nada, ayuda=tr("Lo de siempre: comisaría, una multa mayor y pierdes las armas de fuego, la mercancía y lo robado que lleves encima."))] + ([
                     Opcion(tr("Robar y luchar contra la policía"), robar_y_luchar,
                            ayuda=tr("Robas una sola vez el dinero y los objetos reales del agente que te detiene, antes de volver al combate. No necesitas empuñar un arma. Rechazas la detención, la búsqueda sube como mínimo al nivel dos y recuperas tus controles normales; no dispara por ti."))
                     ] if trucos_robo.activo(self, "robar_objetivo") else []), escapable=False)
        app.abrir(menu)

    def _resistir_detencion(self):
        """Reanuda la persecución; los golpes siguientes siguen el combate normal."""
        if self.transicion:
            return
        self.rendido = None
        self.t_rendicion_rota = self.t + 25.0
        self.poner_busqueda(max(2, self.j.estrellas))
        for agente in self.personas:
            if agente.tipo == "policia" and not agente.muerto:
                agente.t_arresto = 0.0
                PP.actualizar(self, agente, True)
        self.decir(tr("Rechazas la detención. Los agentes te persiguen; puedes moverte y luchar con los controles habituales."), True)

    def _ruido_disparo(self, x, y, defensa=None):
        """Disparar sin silenciador por la calle es delito, pero una ráfaga cuenta una vez (calle, disparos_cada segundos) y,
        sin herir a nadie, la búsqueda no pasa de disparos_nivel_max (foro, 1.7.6: antes cada bala la subía y en unos segundos
        llegaba al máximo). Lo que la sube de verdad es herir o matar a gente y a policías."""
        if defensa is None or not defensa_propia.local(self):
            defensa = self.en_defensa_propia()
        if not defensa and self.t - getattr(self, "_t_disparo_delito", -999.0) >= calle.aj("disparos_cada"):     # a quien te ha atacado primero, no es delito
            self._t_disparo_delito = self.t
            nivel = int(calle.aj("disparos_nivel_max"))
            self.delito(0.4, tr("disparos en la vía pública"), tope=UMBRAL[nivel] - 0.01 if 1 <= nivel <= 4 else None)
            self.cm_suceso("disparos", x, y)                     # pruebas, rumores, grupos y vigilancia (crimen_memoria.py)
        self.susto_por_tiros(x, y)
        self.sis.alarma_golpes.ruido()                           # un tiro que se oye estropea un atraco limpio (alarma_golpes.py)

    def susto_por_tiros(self, x, y, radio=40):
        """Unos disparos asustan a la gente de alrededor, la que pasea y la que estaba parada: echa a correr."""
        for p in self.personas:
            if p.tipo == "civil" and not p.muerto and p.estado in ("pasea", "quieto") and p.dist(x, y) < radio and not getattr(p, "_tr_conflictos_objetivo", None):
                self.asustar(p, 10)

    # ------------------------------------------------------------------ daños
    def danar_persona(self, p, dano, atropello=False, *, crecimiento_aplicado=False, contacto_letal=False):
        autor_nucleo = getattr(self, "_cm_autor_npc", None) or self.j
        if pacifismo.dano_propio(self) or autor_nucleo is self.j and NC.blanco_protegido(self, p):
            return
        dano = NE.limitar_dano(self, p, dano, autor_nucleo)
        if dano <= 0:
            return
        if ((infancia_activa(self) or espiritu.observador(self)) and getattr(self, "_cm_autor_npc", None) is None
                and not self.sis.comida_peligrosa.dano_pendiente(p)):
            return
        if isinstance(p, misiones_seguimiento.Objetivo):
            if dano > 0:
                misiones_seguimiento.atacar(self, p)
            return
        if p.muerto or (NN.oculto(self, p) and getattr(self, "_rn_lesion_en_curso", None) is not p) or trucos_contacto.protegido(self, p):
            return
        if dano > 0:
            NN.salud_referencia(self, p)
        ajeno = (p.tipo == "policia" and PP.pacifico(self, p) and
                 (autor_nucleo is not self.j or getattr(self, "_dano_aliado", None) is not None))
        defensa = defensa_propia.iniciar(self, p) if dano > 0 and not ajeno else defensa_propia.legitima(self, p)
        if not defensa_propia.local(self):
            defensa = bool(self.es_agresor(p) and not getattr(p, "provocado", False)
                           and p.tag in (None, "evento") and p.tipo not in ("civil", "policia"))
        if p.tipo in ("aliado", "perro"):                        # los tuyos: solo con fuego amigo, y sin volverse enemigos a la primera
            self.herir_amigo(p, dano)
            return
        letal = self.truco_espiritu_letal(p)
        if p.tipo == "perro_policia":                            # el perro policía: herirle es delito (persecucion.py)
            dano = self.truco_golpe(p, dano, atropello, crecimiento_aplicado, letal=letal)
            self.danar_perro_policia(p, NE.limitar_dano(self, p, dano, autor_nucleo))
            return
        j = self.j
        self.sv_golpe_eco(p, dano)                               # en una misión en grupo, el golpe cuenta para todos
        self.sv_golpe_policia(p, dano)                           # y si es un agente que persigue a otro jugador, le llega a su juego
        self.sv_golpe_peaton(p, dano)                            # y si es alguien de la calle, que es de todos, también
        self.sv_golpe_agente(p, dano)                            # o un agente de los que lleva el servidor
        # El contacto letal y la recolección confirmada no son golpes de arma.
        directo = contacto_letal or getattr(self, "_cosechando", None) is p
        if not directo and not letal:
            dano = self.sis.proteccion.casco_enemigo(p, dano, atropello)
        dano = self.truco_golpe(p, dano, atropello, crecimiento_aplicado, letal=letal)
        if (dano := DP.absorber(self, p, NE.limitar_dano(self, p, dano, autor_nucleo))) <= 0:
            return
        if not directo and self.se_rinde_con(p, dano):
            trucos_robo.antes_de_dano(self, p, dano)
            return
        self.sis.alarma_golpes.al_herir(p)
        self.sis.gente_conocida.al_golpe(p, atropello)           # alguien que conoces y te has cruzado por la calle (gente_conocida.py)
        recinto = getattr(self, "_combate_interior", None)
        if (getattr(p, "prision_id", None) and dano > 0 and (not defensa or getattr(p, "prision_guardia", False))
                and getattr(self, "_cm_autor_npc", None) is None and not getattr(self, "_riesgo_sin_testigo", False)
                and hasattr(recinto, "infraccion_prision")):
            recinto.infraccion_prision(p)
        if not directo and not letal and self.sis.noqueo.al_golpe(p, dano, atropello):
            trucos_robo.antes_de_dano(self, p, dano)
            return
        if dano >= p.salud and NC.ultima_decision(self, p):
            return
        trucos_robo.antes_de_dano(self, p, dano)                 # antes del daño, salvo si acaba de incorporarse al núcleo
        if not getattr(self, "_riesgo_sin_testigo", False):
            p.activo = True                                      # solo un autor identificado provoca una respuesta contra él
        if dano > 0 and not defensa and self.cfg["antichauvinismo"]:
            ataque(self, p)
        if dano > 0 and self.cfg["guerra_mundial"]:
            self.sis.guerra_mundial.golpe(p)
        karma_vidas.dano(self, p, dano)
        p.salud -= dano
        if getattr(p, "postura_ronda", None) and not getattr(self, "_riesgo_sin_testigo", False):
            posturas_calle.herida(self, p, autor_nucleo)
        if p.salud <= 0:
            p.muerto = True
            causas_combate.baja(self, p, True)
            p.t_estado = self.t
            trucos_policia.baja(self, p, autor="jugador")
            trucos_conflictos.baja(self, p, autor="jugador")
            self.son("muerte_npc", xy=(p.x, p.y), ref=6, tono=p.tono)
            self.sis.gente_conocida.al_caer(p)
            if getattr(p, "caza", False):                        # quien buscabas por una recompensa: se cobra lo de como sea (recompensas.py)
                self.caza_muerto(p)
            if not getattr(p, "inofensivo", False) and not getattr(p, "deportivo", False):
                self.aviso_ambulancia(p.x, p.y)                  # al rato acude una ambulancia
            if p.tipo == "civil":
                if not defensa:
                    if not getattr(self, "_riesgo_sin_testigo", False) and getattr(self, "_cm_autor_npc", None) is None:
                        self.cm_suceso("atropello" if atropello else "homicidio", p.x, p.y, victima=p)
                    self.delito(3 if atropello else 4, tr("atropello") if atropello else tr("homicidio"), victima=p)
                    if not getattr(self, "_riesgo_sin_testigo", False) and getattr(self, "_cm_autor_npc", None) is None:
                        caos.peaton_muere(self, p, atropello)
                self.decir(tr("Has atropellado a un peatón.") if atropello else tr('{nombre} cae al suelo.').format(nombre=(p.nombre)), canal="combate")
                if (not atropello and not defensa and not getattr(self, "_riesgo_sin_testigo", False)
                        and getattr(self, "_cm_autor_npc", None) is None):
                    self.sis.estilos.al_civil()
                opina = self.sis.banda_viva.al_matar()           # a los tuyos que lo ven, les parece bien o mal (issue 139)
                if opina:
                    self.decir(opina)
            elif p.tipo == "policia" and not trucos_policia.rebelde(self, p):
                de_aliado = getattr(self, "_dano_aliado", None)
                if not defensa:
                    self.delito(6 * (1.0 if de_aliado is None else de_aliado), tr("atropello de un agente") if atropello else tr("agresión a un agente"), siempre=True, victima=p)
                self.decir(tr("Has atropellado a un agente.") if atropello else tr("Policía abatido.") if de_aliado is None else tr("Uno de los tuyos abate a un agente."), canal="combate")
                if de_aliado is None and not getattr(p, "po_id", None):
                    self.sup_policia_muerto(p, culpa=not defensa)
            elif getattr(p, "inofensivo", False):                # un muñeco o una diana de prácticas: ni delito, ni botín, ni cuenta
                self.decir(tr('{nombre}: al suelo.').format(nombre=(p.nombre)), canal="combate")
                return
            elif getattr(p, "deportivo", False):                 # un rival del gimnasio: es deporte, ni delito ni botín
                self.decir(f"{p.nombre} {random.choice(RIVAL_CAE)}", canal="combate")
                if self.objetivo is p:
                    self.objetivo = None
                return
            else:
                j.stats["enemigos"] += 1
                self.truco_baja(p)                               # crecer con cada baja (trucos.py)
                banda = getattr(p, "banda", None) or (tr("Los Calaveras") if p.tipo == "banda" else G.banda_en(p.nombre))
                self.decir(tr('{nombre} abatido.').format(nombre=(p.nombre)), canal="combate")
                if defensa:                                      # te atacó primero: su banda lo entiende, y más si eres buena gente
                    sin_guerra = self.hon_baja_defensa(p, banda)
                else:
                    sin_guerra = False
                    if banda and not getattr(self, "_riesgo_sin_testigo", False):
                        self.cambiar_rep_banda(banda, -4)        # matar a los suyos no se olvida
                    if p.tag != "evento" and not self.es_agresor(p):      # tumbar a quien te ha atacado primero es defensa propia
                        self.delito(0.6, tr("matar a quien no te atacaba"), victima=p)
                if not getattr(self, "_riesgo_sin_testigo", False) and getattr(self, "_cm_autor_npc", None) is None:
                    self.sis.banda_ajena.al_abatir(banda, p, defensa)
                if not sin_guerra and not getattr(self, "_riesgo_sin_testigo", False):
                    self.guerra_baja(p)
                if not defensa and not getattr(self, "_riesgo_sin_testigo", False) and getattr(self, "_cm_autor_npc", None) is None:
                    self.cm_suceso("abatido", p.x, p.y)
            botin_caidos.soltar(self, p, atropello=atropello)
            if self.objetivo is p:
                self.objetivo = None
                if self.cfg["punteria"] == "completa" and not trucos_armas.activo(self, "alcance_mapa"):
                    self.fijar(callar=True)
        else:
            if getattr(self, "_ee_sin_dolor", None) is not p:
                self.voz_persona(p, "dolor")                     # el gas indoloro no añade gritos; la muerte conserva su sonido
            if not ajeno and not getattr(p, "agresor", False) and not getattr(self, "_riesgo_sin_testigo", False):
                p.provocado = True
            if p.tipo == "civil":
                if (defensa or getattr(self, "_riesgo_sin_testigo", False)
                        or getattr(self, "_cm_autor_npc", None) is not None
                        or not caos.peaton_herido(self, p, dano, atropello)):
                    self.asustar(p, 12, grito=0.0)
                if not defensa:
                    if not getattr(self, "_riesgo_sin_testigo", False) and getattr(self, "_cm_autor_npc", None) is None:
                        self.cm_suceso("agresion", p.x, p.y, victima=p)
                    self.delito(2, tr("agresión"), victima=p)
                    if (not atropello and not getattr(self, "_riesgo_sin_testigo", False)
                            and getattr(self, "_cm_autor_npc", None) is None):
                        self.sis.estilos.al_civil()
            elif not ajeno and not getattr(self, "_riesgo_sin_testigo", False):
                self.rv_herido(p, atropello)
                if not p.hostil:
                    p.hostil = True
                    p.estado = "ataca"

    def danar_jugador(self, dano, origen, *, atacante=None, causa=None):
        if NE.unidos(self, atacante, self.j):
            return
        if PE.activa(self) and PE.sistema(self).recibir(dano, atacante=atacante):
            return
        if infancia_activa(self) or espiritu.en_espiritu(self):
            return
        j = self.j
        if trucos_contacto.protegido(self, j) or self.transicion or dano <= 0 or self.cfg["invulnerable"] or self.truco("invencible"):
            return
        dano *= self.dificultad() * (1 - 0.02 * self.nivel("resistencia")) * self.mod_dano() * (1 - self.sis.habilidades.extra("golpes"))
        if getattr(self, "cubierto", None):
            dano *= 0.3                                          # a cubierto te llega mucho menos
        if (dano := DP.absorber(self, j, traje_orbital.absorber(self, dano))) <= 0:
            return
        antes = j.salud
        zona = self.sis.heridas.zona_golpe(origen)
        dano = self.sis.proteccion.parar(dano, zona)
        j.salud = PJ.limitar_salud(self, j.salud - dano - self.sis.heridas.al_herido(dano, origen, zona=zona))
        vehiculos_delincuentes.dano_jugador(self, antes, j.salud)
        self.app.vibrar(min(1.0, 0.3 + dano / 40.0), 0.4, 220)
        if getattr(self, "_ee_sin_dolor", None) is not j:
            self.son("dolor", vol=0.7 if origen else 0.5)
        if j.salud <= 0:
            self.morir(causa=guerras_persistentes.causa(self, causa if causa is not None else atacante))
            return
        for umbral in (75, 50, 25):
            if antes > umbral >= j.salud:
                extra = tr(" Pulsa Z para usar un botiquín.") if umbral <= 50 and j.objetos.get("botiquin", 0) > 0 else ""
                self.decir(tr('Salud {int}.{extra}').format(int=(int(j.salud)), extra=(extra)), canal="combate", prioridad="urgente")
                break

    def danar_vehiculo(self, v, dano, *, arma_jugador=False, responsable=None, autor=None, crecimiento_aplicado=False):
        if (arma_jugador or responsable is True or autor is self.j) and pacifismo.dano_propio(self):
            return
        if self.sis.rutinas_vehiculos.no_danar(v, self.j if arma_jugador or responsable is True else autor):
            return
        if (infancia_activa(self) or espiritu.observador(self)) and (arma_jugador or responsable is True or responsable is None and autor is None):
            return
        if v.ardiendo < 0:
            v.__dict__.pop("_tr_obstaculo_proteccion", None)   # una reparación/extinción termina la causa anterior
            v.__dict__.pop("_gp_causa", None)
        if trucos_contacto.protegido(self, v):
            return
        if self.sv_dano_copia(v, dano):                          # un vehículo aparcado de otro jugador: lo lleva el servidor
            return
        if v.muerto or v.ardiendo >= 0 or self.truco_veh_intacto(v):      # tu vehículo no se rompe con el truco (trucos.py)
            return
        v.__dict__.pop("_tr_alcance_area", None)
        if arma_jugador or responsable is True or autor is self.j and PP.pacifico(self, v):
            defensa_propia.iniciar(self, v)
        letal = arma_jugador and dano > 0 and self.truco_espiritu_letal(v)
        if not letal and v.modelo.get("blindaje_fs"):
            dano /= 1. + .25 * v.modelo["blindaje_fs"]
        if arma_jugador:
            dano = self.truco_golpe_vehiculo(v, dano, crecimiento_aplicado, letal=letal)
        if arma_jugador or responsable is not None or autor is not None:
            v._rn_causa_jugador = bool(arma_jugador or responsable)
            v._rn_autor = autor
        contexto = getattr(self, "_tr_area_contexto", None)
        jugador = bool(arma_jugador or responsable is True or
                       responsable is None and autor is None and contexto and contexto.get("jugador"))
        if getattr(v, "volando", False) and air_services.role(v) not in air_services.OPTIONS:  # policía: armas pesadas
            salud_antes = v.salud
            resultado = self.heli_danado(v, dano, letal=letal)
            if salud_antes > 0 and v.salud <= 0:
                v._tr_alcance_area = A.alcance_impacto(self, jugador)
                v._rn_causa_jugador = jugador
            return resultado
        antes = v.salud / v.salud_max
        if v is self.j.veh:                                      # el tuyo aguanta más en fácil y en normal: de un par de golpes no arde
            dano *= {"facil": 0.5, "normal": 0.75}.get(self.cfg["dificultad"], 1.0)
        if dano > 0 and (dano := DP.absorber(self, v, dano)) <= 0:
            return
        v.salud -= dano
        if equitacion.tipo(v):
            if v.salud <= 0:
                equitacion.retirada(self, v)
            return
        ahora = v.salud / v.salud_max
        if v is self.j.veh:
            for u in (0.5, 0.25):
                if antes > u >= ahora > 0:
                    self.decir(tr('Vehículo al {int} por ciento.').format(int=(int(u * 100))) + (tr(" Sale humo del motor: un golpe fuerte más y arde. En un taller te lo arreglan.") if u == 0.25 else ""))
        elif v.tag == "objetivo":
            for u in (0.75, 0.5, 0.25):
                if antes > u >= ahora > 0:
                    self.decir(tr('{nombre} al {int} por ciento.').format(nombre=(v.nombre), int=(int(u * 100))), canal="combate", prioridad="secundario")
        if v.salud <= 0 and not self.mt_chatarra(v):            # una bici no arde: queda hecha chatarra (motos.py)
            v._tr_alcance_area = A.alcance_impacto(self, jugador)
            v._rn_causa_jugador = jugador
            v._gp_causa = guerras_persistentes.causa(self, None if arma_jugador or responsable else autor)
            v.salud = 0
            v.__dict__.pop("_world_fire_owner", None)
            v.__dict__.pop("_world_fire_blame", None)
            v.ardiendo = 0.4 if v.tag == "objetivo" else 7.0 if v is self.j.veh else 4.5
            causa = getattr(self, "_tr_contacto_explosion", None)
            if causa and causa.get("proteger_jugador"):
                v._tr_obstaculo_proteccion = dict(causa)
            v.fuego = self.son("fuego", bucle=True, xy=(v.x, v.y), ref=8, maxd=90)
            if v is self.j.veh:
                self.decir(tr("¡El vehículo está ardiendo! ¡Pulsa F para salir, va a explotar!"), True)
        if jugador or responsable is None and autor is None:
            self.sis.agresion_social.al_danar_vehiculo(v)        # no atribuir el ataque de un tercero por mera proximidad

    def explotar(self, v):
        if self.truco_veh_intacto(v):
            return
        if equitacion.tipo(v):
            return equitacion.retirada(self, v)
        if getattr(self, "_tr_area_vehiculo", None) is not v:
            return A.con_vehiculo(self, v, self.explotar, v)
        if getattr(v, "_world_fire_blame", True) is False and not getattr(self, "_riesgo_sin_testigo", False):
            from .riesgos_persistentes import con_causa
            return con_causa(self, False, self.explotar, v)
        if trucos_obstaculos.explosion_secundaria(self, v):
            return
        if getattr(self, "_tr_contacto_explosion", None) is not None:
            trucos_robo.vehiculo(self, v)
        j = self.j
        x, y = v.x, v.y
        riesgo = A.local(self) or getattr(v, "_world_fire_owner", None) is not None
        origen = A.posicion(self, v) if riesgo else None
        jugador, alcance = A.area_vehiculo(self, v)
        autor = A.autor_vehiculo(self, v) if not jugador else None
        if jugador and getattr(v, "_rn_causa_jugador", None) is True and not getattr(self, "_riesgo_sin_testigo", False):
            caos.al_explotar(self, v)
        self.son("explosion", xy=(x, y), ref=30, maxd=400)
        if abs(A.posicion(self, v)[2]) < 8:
            IU.explosion(self, x, y, vehiculo=True)
        misiones_captura.explosion(self, v)
        self.app.vibrar(1.0, 1.0, 600)
        if self.es_mio(v):
            # Antes de nada: si la explosión te deja en el hospital de otra localidad, el coche ya no cuenta como aparcado
            # allí (volvía como un vehículo sin vida) y el seguro no lo pierde de vista (misvehiculos.py).
            self.seguro_siniestro(v)
        if v is j.veh:
            self.salir_vehiculo(forzado=True)
            self.danar_jugador(95, (x, y), causa=getattr(v, "_gp_causa", None))
        else:
            d = (A.distancia_area(self, origen, A.posicion(self), jugador=jugador, alcance=alcance) if riesgo else
                 math.hypot(j.x - x, j.y - y) if not j.veh else j.veh.dist(x, y))
            if d < 11:
                if j.veh:
                    self.danar_vehiculo(j.veh, 50 * (1 - d / 11), responsable=jugador, autor=autor)
                else:
                    self.danar_jugador(15 + 60 * (1 - d / 11), (x, y), causa=getattr(v, "_gp_causa", None))
        for p in list(self.personas):
            if not p.muerto and (A.distancia_area(self, origen, A.posicion(self, p), jugador=jugador, alcance=alcance) if riesgo else p.dist(x, y)) < 8:
                if not jugador:
                    self.herir_por_otro(p, 300, autor)
                else:
                    self.danar_persona(p, 300)
        for q in list(getattr(v, "pasajeros", [])):              # los supervivientes del núcleo abandonan el vehículo destruido
            if not q.muerto and not trucos_contacto.protegido(self, q):
                if not jugador:
                    self.herir_por_otro(q, max(1, q.salud), autor)
                    if not q.muerto and NE.miembro(self, q):
                        v.pasajeros.remove(q)
                        q.x, q.y = x, y
                        if q not in self.personas:
                            self.personas.append(q)
                    continue
                if NE.interlocutor(self, q):
                    self.danar_persona(q, max(1, q.salud))
                    if not q.muerto:
                        v.pasajeros.remove(q)
                        q.x, q.y = x, y
                        if q not in self.personas:
                            self.personas.append(q)
                    continue
                if NC.ultima_decision(self, q):
                    continue  # La salida de supervivientes se encarga de este mismo pasajero.
                trucos_robo.antes_de_dano(self, q, max(1, q.salud))
                q.muerto = True
                causas_combate.baja(self, q, True)
                trucos_policia.baja(self, q, autor="jugador")
                trucos_conflictos.baja(self, q, autor="jugador")
                j.stats["enemigos"] += 1
        for q in list(getattr(v, "pasajeros", [])):
            if not q.muerto and NE.miembro(self, q):
                v.pasajeros.remove(q)
                q.x, q.y = x, y
                if q not in self.personas:
                    self.personas.append(q)
        if v.tag == "objetivo" and self.mision:
            self.mision["restos"] = (x, y)
        from .incendios_persistentes import FLAME_HEIGHT
        if not riesgo or origen[2] <= FLAME_HEIGHT or A.altura_libre(self, jugador=jugador, alcance=alcance):
            self.vc_restos(v)                                    # un estallido en el aire no crea restos ardientes en el suelo
        if v.modelo["id"] == "blindado" and not v.tag:
            if getattr(v, "tr_sacas_tomadas", False):
                v.fb_sacas = 0
            self.sis.furgon.al_reventar(v, x, y)                 # las sacas al suelo, con su tinta antirrobo (furgon_blindado.py)
        if getattr(v, "plaza", None) is not None:
            # Un coche de la calle que revienta deja su plaza vacía el resto del día: antes se borraba de plazas_activas
            # pero no se recordaba, y el siguiente reparto la volvía a llenar al momento.
            self.plazas_usadas.add(v.plaza)
        self.quitar_vehiculo(v)

    # ---------------------------------------------------------------- delitos
    def delito(self, puntos, texto=None, siempre=False, tope=None, denuncia=False, *, victima=None, hecho_denunciado=None, testigo_denuncia=None):
        """Un delito que suma «puntos» de búsqueda si alguien lo ve. Con «tope», no deja la cuenta por encima de él: un
        delito menor no sube la búsqueda pasado cierto nivel. Con «denuncia», lo cuenta un testigo que ha llegado a la
        policía (testigos.py): ya no hace falta que nadie te vea ahora."""
        j = self.j
        if getattr(self, "_riesgo_sin_testigo", False):
            return
        # Ponerse el traje no anula un aviso ya presentado por un testigo.
        if hecho_denunciado is None and not denuncia and TS.activo(self):
            return
        if self.cfg["sin_policia"] or self.truco_sin_busqueda():
            return
        if self.mision and self.mision["def"].get("tutorial"):        # en un tutorial no viene la policía
            return
        hecho = None
        if hecho_denunciado is not None:
            hecho = (self.tm_hecho_denunciado(hecho_denunciado, testigo_denuncia)
                     if testigo_denuncia is not None else denuncias_npc.validar_hecho(self, hecho_denunciado))
            if hecho is None:
                return
            puntos, texto = hecho['puntos'], hecho['tipo']
            if testigo_denuncia is None:
                siempre = True
        puntos_hecho = puntos
        if hecho_denunciado is None:
            if (self.mision and self.mision["def"].get("operacion_policial")
                    and texto in (tr("disparos en la vía pública"), tr("matar a quien no te atacaba"))):
                return
            if self.res_cubierto() and texto in (tr("daños a un vehículo"), tr("destrozos graves en un vehículo"), tr("daños a un coche patrulla")):
                return
            if self.fuerza_justificada(texto):
                return
        if self.cfg["mod_policia"]:
            puntos *= 1.5
        if victima is not None and hecho is None:
            if self.delito_de_servicio(puntos, texto, puntos_hecho):
                return
            hecho = denuncias_npc.observar(self, j, victima, puntos_hecho, texto or "agresion",
                                          evento=justicia_npc.evento_actual(self),
                                          testigo=justicia_npc.testigo_actual(self))
            if hecho is not None and hecho.get('aplicado'):
                return
        x, y = self.pos()
        if not siempre and not denuncia:
            testigo = any(p.tipo in ("civil", "policia") and self.tm_ve(p, x, y, 80 if p.tipo == "policia" else 35) for p in self.personas)
            testigo = testigo or any(self.es_patrulla(v) and self.tm_ve(v, x, y, 80) for v in self.vehiculos) or self.vg_te_ve(x, y)
            if not testigo:
                if not self.de_servicio():                       # de servicio, lo que nadie ve no lo investiga nadie (1.8.4, foro)
                    self.vg_sin_testigos(puntos)                 # nadie lo ha visto, pero la policía acaba atando cabos (vigilancia.py)
                return
            if self.sup_testigo_calla(x, y):                     # con el disfraz de policía, de lejos te toman por agente (suplantacion.py, 1.8.4)
                return
            agente = self.vg_te_ve(x, y) or any(q.tipo == "policia" and self.tm_ve(q, x, y, 80) for q in self.personas)
            agente = agente or any(self.es_patrulla(v) and self.tm_ve(v, x, y, 80) for v in self.vehiculos)
            if not agente and self.sis.mascaras.te_tapa(puntos_hecho):
                return
            if self.tm_corre(puntos_hecho, texto, tope, x, y, hecho=hecho):          # quien lo ha visto corre a denunciarte, o no denuncia (testigos.py)
                return
        if victima is None and hecho_denunciado is None and self.delito_de_servicio(puntos, texto, puntos_hecho):
            return
        self.pe_apuntar("delito_visto", texto=texto or "")
        agente = siempre or denuncia or self.vg_te_ve(x, y) or any(p.tipo == "policia" and self.tm_ve(p, x, y, 80) for p in self.personas) or any(self.es_patrulla(v) and self.tm_ve(v, x, y, 80) for v in self.vehiculos)
        puntos = self.hon_delito(puntos, agente, forzado=siempre)      # los vecinos encubren o delatan según cómo te ven (honrado.py)
        if puntos <= 0:
            return
        self.cambiar_ciudadania(-0.6 * puntos)
        if j.ciudadania >= 50:
            puntos *= 0.7            # a un buen vecino se le pasan por alto las faltas pequeñas
        if tope is not None:
            puntos = min(puntos, tope - j.puntos_busqueda)
            if puntos <= 0:
                return
        if j.estrellas == 0 and j.puntos_busqueda + puntos >= UMBRAL[0] and texto:
            self.decir(tr('Te han visto. Delito: {texto}.').format(texto=(texto)))
        elif texto:
            self._ultimo_delito = (texto, self.t)                # si con esto sube el nivel, se dice por qué (actualizar_policia)
        j.puntos_busqueda += puntos
        if hecho is not None:
            denuncias_npc.aplicado(self, hecho['id'])
        if texto:
            self._motivo_busqueda = texto                        # por qué te buscan: de agente, se dice al acabar el turno (agente.py, 1.8.4, foro)
        self.sv_delito(puntos)                                   # en un servidor, la cuenta la lleva él
        self.jus_apuntar(texto, puntos)                          # por si te detienen estos días, va a la causa (justicia.py)

    def _agente_cerca(self, x, y, metros):
        return any(PP.en_servicio(self, p) and p.dist(x, y) < metros for p in self.personas) or any(self.es_patrulla(v) and v.dist(x, y) < metros for v in self.vehiculos)

    def poner_busqueda(self, nivel):
        if getattr(self, "_riesgo_sin_testigo", False) or TS.activo(self):
            return
        if self.cfg["sin_policia"] or self.truco_sin_busqueda():
            return
        self.j.puntos_busqueda = max(self.j.puntos_busqueda, UMBRAL[max(0, min(4, nivel - 1))])
        self.sv_busqueda(nivel)

    def limpiar_busqueda(self, hablar=True):
        j = self.j
        if j.estrellas > 0 and hablar:
            self.son("policia_perdida", cat="interfaz")
            self.decir(tr("Has despistado a la policía. Ya no te buscan."))
            self.pol_perdido()                                   # y por la radio de la policía, si la oyes (persecucion.py)
        self.pol_limpiar()                                       # fuera los controles, los pinchos, el perro y las lanchas
        j.puntos_busqueda = 0.0
        j.estrellas = 0
        self.t_evasion = 0.0
        self.sv_busqueda(0)
        for p in self.personas:
            if p.tipo == "policia" and not PP.leal(self, p):
                PP.olvidar(self, p)
                p.hostil = False
                p.estado = "quieto"
        for v in self.vehiculos:
            if v.ia == "policia":
                PP.olvidar(self, v)
                v.hostil = False
        if isinstance(self.objetivo, Persona) and self.objetivo.tipo == "policia":
            self.objetivo = None

    def actualizar_policia(self, dt):
        if espiritu.en_espiritu(self):
            return
        j = self.j
        n = sum(1 for u in UMBRAL if j.puntos_busqueda >= u)
        if not self.sv_policia_comun():
            n = min(n, PM.tope_nivel(self.mundo))                # la policía de esta localidad no pasa de su nivel (policia_mapa.py)
        if n > j.estrellas:
            if j.estrellas == 0:
                self.t_policia = (5.0 if not j.veh else 3.0) + PM.de(self.mundo)["retraso"]      # la primera patrulla tarda en salir: da tiempo a reaccionar
                self.patrulla_enviada = False
            self.son("estrella_sube", cat="interfaz")
            self.app.vibrar(0.5, 0.5, 250)
            pista = tr(" Aléjate de las sirenas hasta que dejen de buscarte, o pinta el vehículo en un taller.") if j.estrellas == 0 else ""
            aviso = G.aviso_nivel(n) if self.mundo.policia and not self.sv_policia_comun() else ""      # con mucha búsqueda sale gente mejor armada: lo dicen los datos
            motivo = getattr(self, "_ultimo_delito", None)
            por = tr(' Delito: {texto}.').format(texto=motivo[0]) if j.estrellas > 0 and motivo and self.t - motivo[1] < 10 else ""
            self._ultimo_delito = None
            self.sis.avisos_voz.corto(tr('Nivel de búsqueda {n} de 5.{pista}').format(n=(n), pista=(pista)) + por + (" " + aviso if aviso else "")
                                      + self.sis.policia_equipo.pista_rendirse(j.estrellas, n),
                                      tr('Nivel de búsqueda {n} de 5.{pista}').format(n=n, pista="") + (" " + aviso if aviso else ""))      # ya disparan: cómo rendirse (policia_equipo.py)
            j.estrellas = n
            self.pol_nivel_sube(n)                               # la radio de la policía da tu descripción (persecucion.py)
        j.estrellas = n
        if n == 0:
            return
        if self.sv_policia_comun():                              # en un servidor, perseguirte y perderte lo decide él
            self.sv_buscando(dt)
            return
        x, y = self.pos()
        # A pie se te ve menos que en un coche: basta con alejarse media manzana para que te pierdan. Con el escape
        # silenciado te oyen de menos lejos. La información táctica (Mayúsculas T) usa las mismas cuentas.
        r_p, r_v = tactica.radios_policia(self)
        cerca = any(PP.en_servicio(self, p) and p.dist(x, y) < r_p for p in self.personas) or \
            any(v.ia == "policia" and not v.muerto and v.dist(x, y) < r_v for v in self.vehiculos)
        if self.vuelo_alto():                                    # volando alto, las patrullas de tierra no te siguen
            cerca = False
        cerca = cerca or self.heli_te_tiene() or self.radar_te_tiene() or self.pol_contacto(x, y)      # o el perro policía, o una lancha de la policía en el mar      # con el helicóptero encima, o en el radar con un aparato secuestrado, no hay quien despiste a nadie
        if retransmisiones.fuera_de_vista(self):
            cerca = False  # Sin contacto directo desde la calle.
        cerca = cerca or vigilancia_bugs.contacto_policia(self)
        if cerca:
            self.t_evasion = 0.0
        else:
            if getattr(self, "patrulla_enviada", True):
                self.t_evasion += dt * self.sis.huida_agua.ritmo()                              # solo cuenta cuando ya hay alguien buscándote
            self.t_buscando -= dt
            if self.t_buscando <= 0:
                self.t_buscando = 1.0
                self.son("buscando", vol=0.6, cat="interfaz")
            if self.t_evasion >= tactica.despiste_total(self, n):
                self.sis.huida_agua.al_perderte()
                self.limpiar_busqueda()
                return
        self.t_policia -= dt
        if self.t_policia <= 0:
            self.t_policia = RITMO_PATRULLAS.get(n, 5.0)
            total = sum(1 for v in self.vehiculos if v.ia == "policia" and not v.muerto)
            tope = PM.con_densidad(self.mundo, PATRULLAS.get(n, 4) - (1 if self.cfg["dificultad"] == "facil" and n >= 3 else 0))
            if total < tope and self.t_evasion < 6 and self.mundo.policia:
                self._llegar_patrulla(x, y)
            self.patrulla_enviada = True
        for v in self.vehiculos:
            if v.ia == "policia":
                v.hostil = PP.interviene(self, v)

    def _punto_llegada(self, x, y):
        """Un punto de la calzada a unos doscientos metros, y el sentido para venir desde él: (x, y, sentido). None si no lo hay."""
        m = self.mundo
        if m.tipo == "mar" or m.NX < 2 or m.NY < 2:
            return None
        for _ in range(6):
            dist = random.uniform(150, 230) * random.choice([-1, 1])
            if random.random() < 0.5:
                jj = m._idx(y, m.NY)
                vx = x + dist
                if not (5 < vx < m.ancho - 5):
                    continue
                d = 3 if dist > 0 else 1
                pos = (vx, m.carril("H", jj, d))
            else:
                ii = m._idx(x, m.NX)
                vy = y + dist
                if not (5 < vy < m.alto - 5):
                    continue
                d = 2 if dist > 0 else 0
                pos = (m.carril("V", ii, d), vy)
            return pos[0], pos[1], d
        return None

    def _llegar_patrulla(self, x, y, *, operativo=False):
        """Sale una patrulla a por ti. Qué agentes trae y en qué vehículo lo dice la tabla de la policía de los datos, según el nivel de búsqueda."""
        pos = self._punto_llegada(x, y)
        if pos is None:
            return
        e = G.agentes_nivel(self.j.estrellas, perfil=PM.en_la_calle(self))      # en lo que salga la policía de esta localidad
        v = Vehiculo(self.modelos.get(e["vehiculo"]) or self.modelos["patrulla"], pos[0], pos[1], pos[2], "policia")
        v.agentes = e
        v.ocupado = True
        if not operativo:
            PP.asignar(self, v)
        v.hostil = PP.interviene(self, v)
        v.vel = 12.0
        self.vehiculos.append(v)
        self.pol_radio("radio_refuerzos", calle=self._pol_calle_de(x, y))      # la radio de la policía lo cuenta, si la oyes

    # ---------------------------------------------------------------- personas
    def _andar_hacia(self, p, tx, ty, vel, dt, *, factor_paso=None):
        antes_obstaculo = (p.x, p.y)
        dx, dy = tx - p.x, ty - p.y
        d = math.hypot(dx, dy)
        if d < 0.1:
            return
        paso = vel * dt * (NN.paso_total(self, p) if factor_paso is None else factor_paso)
        nx, ny = p.x + dx / d * paso, p.y + dy / d * paso
        if self.mundo.transitable(nx, ny):
            p.x, p.y = nx, ny
        elif abs(dx) > 0.2 and self.mundo.transitable(p.x + math.copysign(paso, dx), p.y):
            p.x += math.copysign(paso, dx)
        elif abs(dy) > 0.2 and self.mundo.transitable(p.x, p.y + math.copysign(paso, dy)):
            p.y += math.copysign(paso, dy)
        else:
            # atascado contra una esquina: rodea por el eje más largo
            if abs(dx) < abs(dy) and self.mundo.transitable(p.x + paso, p.y):
                p.x += paso
            elif self.mundo.transitable(p.x, p.y + paso):
                p.y += paso
        trucos_obstaculos.persona(self, p, antes_obstaculo)

    def _huir(self, p, px, py, d, dt, vel=4.6):
        """Un paso de quien huye: en dirección contraria a ti; si una pared se lo impide, por el lado que más le aleja."""
        antes_obstaculo = (p.x, p.y)
        dx, dy = (p.x - px, p.y - py) if d > 0.1 else (random.uniform(-1, 1), random.uniform(-1, 1))
        n = math.hypot(dx, dy) or 1.0
        paso = vel * dt * NN.paso_total(self, p)
        opciones = [(dx / n, dy / n), (-dy / n, dx / n), (dy / n, -dx / n), (math.copysign(1, dx), 0.0), (0.0, math.copysign(1, dy))]
        mejor = None
        for ux, uy in opciones:
            nx, ny = p.x + ux * paso, p.y + uy * paso
            if self.mundo.transitable(nx, ny):
                lejos = math.hypot(nx - px, ny - py)
                # por la acera: a la calzada solo se baja si no queda otra (o si ya se está en ella), y ahí la atropellan
                if self.mundo.superficie(nx, ny) == "calzada" and self.mundo.superficie(p.x, p.y) != "calzada":
                    lejos -= 1000.0
                if mejor is None or lejos > mejor[0]:
                    mejor = (lejos, nx, ny)
        if mejor is not None:
            p.x, p.y = mejor[1], mejor[2]
        trucos_obstaculos.persona(self, p, antes_obstaculo)

    def actualizar_personas(self, dt, entorno=True):
        if entorno:
            self.sis.guerra_mundial.paso(dt)
            trucos_policia.paso(self, dt)
            trucos_conflictos.paso(self, dt)
        j = self.j
        a_cubierto = retransmisiones.fuera_de_vista(self)
        expulsor = EV.paso(self, dt, not a_cubierto and not espiritu.en_espiritu(self)) if entorno else None
        px, py = self.pos()
        rival = entrenamiento_nucleo.paso(self, dt)
        for p in [q for q in self.personas if q is not expulsor and q is not rival]:
            NN.enlazar(self, p)
            if PE.controlado(self, p) and PE.sistema(self).controlar_persona(p, dt):
                continue
            if p.muerto:
                continue
            if NN.oculto(self, p):
                continue
            if self.vc_atropellado_paso(p, dt):                  # herido por el coche: en el suelo un rato (vehiculos_calle.py)
                continue
            if equipo_especial.incapacitado(self, p):
                continue
            if not self.sis.salud_social.puede_combatir(p):
                NN.persona(self, p, dt)
                continue
            if justicia_npc.persona(self, p, dt):
                continue
            if vigilancia_bugs.seguir_pista(self, p, dt):
                continue
            if p.tipo == "aliado":
                self.actualizar_aliado(p, dt)
                continue
            if p.tipo == "perro":
                self.actualizar_perro(p, dt)
                continue
            if p.tipo == "perro_policia":                        # lo mueve persecucion.py
                continue
            if getattr(p, "ko", 0) > 0 or getattr(p, "reducido", False):      # KO o reducido en el suelo: ni ataca ni se va (noqueo.py)
                continue
            if getattr(p, "acecha", False) or getattr(p, "t_gas", 0) > 0 or getattr(p, "rehen", False):     # el rehén va contigo (combate_mas.py); quien te sigue lo mueve el suceso; con el gas en la cara, nadie ataca ni persigue (defensa.py)
                continue
            if p.estado == "sigue" and (p.tipo == "civil" or PP.leal(self, p)):
                self.paso_seguidor(p, dt)
                continue
            d = p.dist(px, py)
            if getattr(p, "po_id", None) is not None:            # un agente del servidor: lo mueve él
                self.sv_agente_paso(p, d, dt)
                continue
            if trucos_policia.persona(self, p, dt) or trucos_conflictos.persona(self, p, dt):
                if NN.conservar(self, p):
                    NN.interrumpir(self, p)
                continue
            if not a_cubierto and PE.activa(self) and PE.sistema(self).controlar_persona(p, dt):
                continue
            if p.tipo == "policia" and self.agente_auxilia(p, dt):      # hay cerca alguien que te ha atacado: va a por él
                if NN.conservar(self, p):
                    NN.interrumpir(self, p)
                continue
            if p.tipo == "policia" and not getattr(p, "prision_id", None):
                PP.actualizar(self, p, not a_cubierto and not espiritu.en_espiritu(self))
            if getattr(p, "prision_id", None):
                recinto = getattr(self, "_combate_interior", None)
                if hasattr(recinto, "turno_prision") and recinto.turno_prision(p, dt):
                    continue
            if NN.persona(self, p, dt):
                continue
            if p.tipo == "policia" and j.estrellas == 0:
                PP.olvidar(self, p)
                p.hostil = False
                if d > 45 and not PP.leal(self, p) and not vigilancia_bugs.conservar(self, p):
                    self.personas.remove(p)
                continue
            if not p.hostil:
                if p.tipo == "policia" and PP.pacifico(self, p):
                    if not a_cubierto and not espiritu.en_espiritu(self) and PP.paso(self, p, d, dt):
                        return
                    continue
                if p.estado == "huye" and p.tag is None and p.bloque is not None:
                    p.bloque = None                              # quien huye deja su manzana y corre lejos de ti de verdad
                if p.estado == "quieto" or p.bloque is None:
                    if p.estado == "huye":
                        self._huir(p, px, py, d, dt)
                        if p.tag is None and d > HUIDA_LEJOS:      # se ha puesto a salvo: ya no está en la calle
                            self.personas.remove(p)
                            continue
                        p.t_estado -= dt
                        if d < 25:
                            p.t_estado = max(p.t_estado, 2.0)   # mientras te tenga cerca, no deja de correr
                        if p.t_estado <= 0:
                            p.estado = "quieto"
                        if __import__("juego.seguimiento_remoto", fromlist=["x"]).distancia_audio(self, p.x, p.y) < 24:
                            p.t_paso -= dt
                            if p.t_paso <= 0:
                                p.t_paso = 0.3
                                self.son("paso_npc", xy=(p.x, p.y), ref=3, maxd=28, vol=0.7, tono=random.uniform(0.9, 1.1))
                    continue
                vel = p.vel
                if p.estado == "huye":
                    vel = 4.6
                    p.t_estado -= dt
                    p.t_voz -= dt
                    if p.t_voz <= 0:
                        p.t_voz = 1.0
                        u0 = p.u
                        mejor = None
                        for s in (-1, 1):
                            p.u = u0 + s * 3
                            self._pos_perimetro(p)
                            dd = p.dist(px, py)
                            if mejor is None or dd > mejor[0]:
                                mejor = (dd, s)
                        p.u = u0
                        p.sentido = mejor[1]
                    if p.t_estado <= 0:
                        p.estado = "pasea"
                antes_obstaculo = (p.x, p.y, p.u)
                p.u += p.sentido * vel * dt * NN.paso_total(self, p)
                self._pos_perimetro(p, antes_obstaculo)
                if __import__("juego.seguimiento_remoto", fromlist=["x"]).distancia_audio(self, p.x, p.y) < 24:
                    p.t_paso -= dt
                    if p.t_paso <= 0:
                        p.t_paso = (.3 if p.estado == "huye" else .55) * (.9 + (p.id % 9) * .025)
                        # un solo paso, con el ritmo y el tono de cada peatón
                        self.son("paso_npc", xy=(p.x, p.y), ref=3, maxd=28, vol=0.7, tono=.88 + .035 * (p.id % 8))
                continue
            # Los peatones y sus conflictos siguen aunque no vean al jugador.
            if a_cubierto or espiritu.en_espiritu(self):
                if p.bloque is not None:
                    antes_obstaculo = (p.x, p.y, p.u)
                    p.u += p.sentido * p.vel * dt * NN.paso_total(self, p)
                    self._pos_perimetro(p, antes_obstaculo)
                continue
            # ------------------------------------------------------ hostiles
            if NE.miembro(self, p):
                p.hostil = p.agresor = p.provocado = False
                p.estado = "pasea" if p.bloque is not None else "quieto"
                continue
            if getattr(p, "inofensivo", False):
                continue
            if not p.activo:
                if d < 42 * self.sis.marli.deteccion():         # con El Velo de las Sombras te notan más de cerca (marli.py)
                    p.activo = True
                else:
                    continue
            if p.tipo == "banda" and self.rep_banda(getattr(p, "banda", None) or tr("Los Calaveras")) >= 30 and not getattr(p, "provocado", False):
                continue                                         # te respetan: no te hacen nada mientras no les toques
            if p.tipo == "banda" and d <= 26 and not getattr(p, "agresor", False) and self.hon_banda_deja_pasar(p):
                p.avisado, p.hostil = True, False                # buena gente: te ha visto y te deja pasar mientras no le toques
                continue
            if p.tipo == "banda" and not p.avisado:
                if d > 26 * self.sis.marli.deteccion() or not ventanillas.ve_banda(self, d):
                    antes_obstaculo = (p.x, p.y, p.u)
                    p.u += p.sentido * p.vel * dt * NN.paso_total(self, p)
                    self._pos_perimetro(p, antes_obstaculo)
                    continue
                p.avisado = True
                self.son("grito", xy=(p.x, p.y), vol=0.5, tono=0.8)
                self.decir(tr('¡Un {nombre} te ha visto! {situar}. Pulsa Q para fijarlo.').format(nombre=p.nombre + self.sis.proteccion.casco_txt(p), situar=(self.situar(p.x, p.y, tr('Está')))), canal="combate", prioridad="urgente")
            if getattr(p, "frases", None) and not getattr(p, "ha_gritado", False) and d < 32:      # los enemigos con frases gritan la suya al verte, de uno en uno
                p.ha_gritado = True
                if self.t - getattr(self, "t_frase_enemigo", -99.0) > 5.0:
                    self.t_frase_enemigo = self.t
                    self.son("grito", xy=(p.x, p.y), vol=0.4, tono=p.tono)
                    self.decir(f"{p.nombre}: {random.choice(p.frases)}", canal="combate", prioridad="secundario")
            if ((getattr(p, "_visita_local", None) or (not entorno and p.tag == "guerra_mundial"))
                    and self.sis.interiores_fisicos.visitas.rodear(p, dt)):
                continue
            if p.tipo == "policia" and self.rendido:              # te has rendido: no dispara, viene a esposarte
                if self.agente_detiene(p, d, dt):
                    return
                continue
            if p.tipo == "policia":                              # en un golpe, te quieren coger con vida (policia_golpes.py, 1.8.4, issue 90)
                r = self.pd_agente(p, d, dt)
                if r in ("fin", "expulsion"):
                    return
                if r:
                    continue
            if d < 32 and not getattr(p, "agresor", False):
                # Viene a por ti sin que le hayas tocado: no hay que esperar al primer navajazo para que defenderse sea
                # defensa propia. Antes, si disparabas tú primero a quien se te echaba encima, el delito era tuyo.
                telepatia_nucleo.ataque(self, p, j)
                self.marcar_agresor(p)
            if not equipo_especial.vision(self,p,j) or equipo_especial.turno_npc(self,p,dt):
                continue
            if entorno and d < 26:
                self.sis.hechiceros_npc.considerar(p, dt)
            if j.veh and d < 3. and EV.jugador(self, p, dt):
                return
            a = IN.arma(self, p)
            cuerpo = a["tipo"] == "cuerpo"
            alcance = a["alcance"] if cuerpo else min(a["alcance"], 30.0)
            arresto = p.tipo == "policia" and j.estrellas == 1
            dist_obj = 1.8 if (cuerpo or arresto or getattr(p, "prision_guardia", False)) else alcance * 0.6
            if d > dist_obj:
                self._andar_hacia(p, px, py, 3.7 if p.tipo == "policia" else 3.3, dt)
                p.t_paso -= dt
                if p.t_paso <= 0 and __import__("juego.seguimiento_remoto", fromlist=["x"]).distancia_audio(self, p.x, p.y) < 30:
                    p.t_paso = 0.33
                    self.son("paso_npc", xy=(p.x, p.y), ref=3, maxd=30, vol=0.9, tono=0.85)
            if arresto:
                if EV.arresto(self, p, d, dt):
                    return
                continue
            if d > alcance + (0.5 if cuerpo else 0):
                p.t_disparo = max(p.t_disparo, 0.6)
                continue
            p.t_disparo -= dt
            self.amen_paso(p, cuerpo)                            # el golpe que viene y quién te apunta (amenazas.py, 1.8.3)
            if not cuerpo and p.t_disparo < 0.45 and not getattr(p, "amartillado", False):
                p.amartillado = True
                self.son("amartillar", xy=(p.x, p.y), ref=5, maxd=50)
            if p.t_disparo > 0:
                continue
            p.amartillado = False
            if not IN.gastar(self, p, a):
                p.t_disparo = max(.6, float(a.get("cadencia", 1)))
                continue
            p.t_disparo = ((0.45 if a.get("automatica") else max(1.2, a["cadencia"] * 2.5)) + random.uniform(0, 0.6)) * self.sis.policia_dureza.cadencia(p)      # lo dura que es la policía (policia_dureza.py)
            desgaste = self.sis.desgaste.disparo(a.get("id"), p)
            if not cuerpo:
                self.son(a["sonido"], xy=(p.x, p.y), ref=14, maxd=220, vol=0.9)
                self.susto_por_tiros(p.x, p.y)
                if self.sis.heridos.disparo_a_los_tuyos(p, a, d, alcance, desgaste):
                    continue
            self.marcar_agresor(p)                               # te ataca sin que tú le hayas tocado: lo tuyo ya es defensa propia
            trucos_robo.al_atacar(self, p)                        # antes de golpes, disparos fallidos y disparos devueltos
            p.ha_resistido = True
            if cuerpo:
                self.son(a["sonido"], xy=(p.x, p.y), ref=4)
                if self.amen_esquivado(p):
                    continue
                if self.sis.ventanillas.para_golpe(p, a):        # vas en un vehículo: la chapa, o la marcha, te protegen (ventanillas.py)
                    continue
                if random.random() < 0.7 * self.sis.marli.esquiva() * NN.punteria_total(self, p):
                    if a.get("sonido_acierto"):
                        self.son(a["sonido_acierto"], xy=(p.x, p.y), ref=4)
                    self.danar_jugador(a["dano"] * 0.5, (p.x, p.y), atacante=p)
                continue
            if j.veh and "disparo_veh" not in j.recordado:       # la primera vez que te disparan yendo en un vehículo
                j.recordado.append("disparo_veh")
                self.son("notificacion", cat="interfaz")
                self.decir(tr("¡Te disparan! ") + self.DISPARO_VEH, canal="combate", prioridad="urgente")
            if self.truco_devolver(p, a):                        # con el truco, el disparo vuelve al tirador (trucos.py)
                continue
            dura = self.sis.policia_dureza
            prob = (NE.punteria(self, p, getattr(p, "punteria", G.PUNTERIA)) * dura.punteria(p) * (1.0 - dura.caida(p) * d / alcance) * NN.punteria_total(self, p)
                    * self.sis.heridas.supresion(p) * self.sis.combate_mas.punteria_policia(p) * self.sis.marli.esquiva())
            if j.agachado:
                prob *= 0.22 if j.tumbado else 0.45
            if j.veh:
                prob *= 0.7
                if getattr(self, "orden_aliados", "") == "agachados" and any(e.tipo == "aliado" and not e.muerto and getattr(e, "puesto", None) is None
                                                                            and getattr(e, "espera", None) is None for e in self.personas):
                    from .foro_183c import AJ as F                # los tuyos, agachados: el vehículo es peor blanco (1.8.3)
                    prob *= F("agachados_punteria") / 100.0
            if random.random() < dura.tope(prob + desgaste, p):
                fd = dura.dano(p)
                if j.veh:
                    self.son("bala_impacto", vol=0.6)
                    self.danar_vehiculo(j.veh, a["dano"] * 0.4 * fd, responsable=False, autor=p)
                    self.tiro_a_ruedas(j.veh)                    # a veces revienta una rueda, salvo con neumáticos a prueba de balas (tuneo.py)
                    if random.random() < 0.3:
                        self.danar_jugador(a["dano"] * 0.2 * fd, (p.x, p.y), atacante=p)
                else:
                    self.danar_jugador(a["dano"] * 0.4 * fd, (p.x, p.y), atacante=p)
            else:
                self.son("bala_silbido", pan=random.uniform(-0.9, 0.9), vol=0.5)

    def actualizar_combate(self, dt):
        escena = self.mundo
        trucos_armas.paso(self, dt)
        NC.contactos(self, dt)
        if self.transicion or self.mundo is not escena:
            return
        j = self.j
        trucos_mandos.actualizar_cadencia(self, dt)
        for e in list(self.explosiones):
            e["t"] -= dt
            if e["t"] <= 0:
                self.explosiones.remove(e)
                self._estallar(e)
                if self.transicion or self.mundo is not escena:
                    return
        t = self.app.teclas
        espacio_contacto = trucos_contacto.espacio_ocupado(self)
        sostenido = ((pygame.K_LCTRL in t or pygame.K_RCTRL in t) if j.veh
                     else not espacio_contacto and not self.pesca and pygame.K_SPACE in t)
        if not espiritu.observador(self):
            if puesto_fijo.techo(self) or puesto_fijo.quieto(self):
                if sostenido:
                    self.atacar()
            elif (sostenido or self.rafaga_activa(bool(j.veh))) and trucos_mandos.repetir(self):
                self.atacar()
        o = self.objetivo
        if o is not None:
            x, y = self.pos()
            mapa = trucos_armas.activo(self, "alcance_mapa")
            de_mision = o in objetivos_mision.actuales(self)
            anterior_mision = getattr(self, "_q_referencia_mision", None) is o
            if o.muerto or TS.activo(self, o) or (anterior_mision and not de_mision) or (not de_mision and ((mapa and not trucos_armas.valido(self, o)) or (not mapa and o.dist(x, y) > 260))):
                self.objetivo = None
            else:
                self.t_objetivo -= dt
                if self.t_objetivo <= 0:
                    d = o.dist(x, y)
                    self.t_objetivo = max(0.25, min(1.0, d / 40.0))
                    f = min(d, 25) / d if d > 0.5 else 1.0
                    dentro = mapa or self.dist_tiro(o, x, y) <= self.arma()["alcance"]
                    dentro = dentro or misiones_seguimiento.valido(self, o) or vigilancia_armas.equipado(self)
                    self.son("tono_objetivo" if dentro else "tono_apuntado", xy=(x + (o.x - x) * f, y + (o.y - y) * f),
                             ref=8, maxd=80, vol=0.7, cat="interfaz")
        if j.salud < 30 and self.latido_canal is None:
            self.latido_canal = self.son("latido", bucle=True, vol=0.7)
        elif j.salud >= 30 and self.latido_canal is not None:
            self.latido_canal.parar()
            self.latido_canal = None

    # ------------------------------------------------------- muerte y arresto
    def _fin_persecucion(self):
        self.rendido = None
        self.sv_busqueda(0, fin=True)                            # en un servidor, los que iban a por ti se retiran ya
        self.limpiar_busqueda(False)
        for p in [p for p in self.personas if p.tipo == "policia" and not PP.leal(self, p)]:
            self.personas.remove(p)
        for v in [v for v in self.vehiculos if v.ia == "policia"]:
            self.quitar_vehiculo(v)
        self.objetivo = None

    def _cuentas_saldadas(self, cogido=False):
        """Te detienen, caes o vuelves a una misión fallida: la persecución se acaba y lo que aún iba de camino a la
        policía (la llamada de quien vio un destrozo, el testigo que corría a denunciarte) ya no cuenta: si contara, al
        salir de comisaría o del hospital, o al reintentar la misión, una llamada de antes te pondría otra vez en búsqueda.
        Con «cogido» (detenid[o|a] o caíd[o|a] en una misión), al reintentarla hay ventaja antes de que vuelvan a buscarte."""
        self.ventaja_al_volver = bool(cogido and self.mision)
        self._fin_persecucion()
        caos.olvidar_llamadas(self)
        self._tm_soltar()

    def morir(self, *, causa=None):
        if infancia_activa(self):
            return
        if PJ.evitar_muerte(self):
            return
        if self.transicion or getattr(self, "_continuacion_menu", None) is not None:
            return
        vehiculos_delincuentes.dano_jugador(self)                 # el atropello mortal por masa pone salud a cero directamente
        combate_interiores.antes_transicion(self)
        self.transicion = True
        j = self.j
        self.sv_al_morir()
        self.sis.guerra_mundial.terminar()
        guerras_persistentes.muerte_jugador(self, causa)
        self.sis.captura.al_caer()                               # si te tenía una banda, ya no (captura.py)
        self.sis.arsenal_red.al_caer("muerte")                  # el arma del armero de tu banda de jugadores vuelve al armero
        self.guerra_retirada(tr("Caes en mitad de la pelea."))       # si había una guerra de barrio en marcha, se acaba
        j.stats["muertes"] += 1
        self.son("mision_fallo", cat="interfaz")
        if j.veh:
            self.salir_vehiculo(forzado=True)
        self._cuentas_saldadas(cogido=True)
        if self.vs_al_morir():                                   # con la muerte permanente: el testamento y tu heredero (vida_sigue.py)
            self.transicion = False
            if self.app.partida is not self:
                return
            if self.trabajo:
                self.terminar_trabajo(None)
            if self.mision and not self.mision_en_escena():
                self.fallar_mision(tr("Has muerto."))
            return
        self.continuar_hospital()

    def continuar_hospital(self):
        """Atención hospitalaria tras la muerte, sin reiniciar el mundo."""
        if self.trabajo:
            self.terminar_trabajo(None)
        j = self.j
        coste = 0 if self.sis.vida_mas.cubre_hospital() else min(j.dinero, self.precio("hospital_urgencias", 150))      # el seguro de vida (vida_mas.py)
        j.dinero -= coste
        j.animo = max(0.0, j.animo - 12)
        j.efectos = []
        self.sis.heridas.curar(todo=True)                        # en el hospital, también las heridas y la hemorragia (heridas.py)
        j.lesion = {}                                            # en el hospital te curan también lo que te dejó un atropello
        cicatriz = self.sis.salud.al_caer()                      # a veces queda una cicatriz (salud.py)
        self.perder_mercancia(todo=False)
        self.salir_arena()                                       # te sacan del pabellón: al hospital de la localidad del gimnasio
        h = self._reaparecer("hospital")
        j.salud = j.salud_max
        self.sis.proteccion.perder()
        j.agachado = False
        continuacion_vida.preparar_hospital(self)
        continuacion_vida.horas_hospital(self)
        self.despejar_escena()
        self.cancelar_gps()

        def fin():
            self.transicion = False
            if self.mision and not self.mision_en_escena():
                self.fallar_mision(tr("Has perdido el conocimiento."))
        self.son("hospital_despertar", cat="interfaz")
        self.app.abrir(Dialogo(self.app, [(tr("Narrador"), tr('Todo se vuelve negro. Horas después despiertas en {nombre}, {nombre2}, con un vendaje nuevo y {coste} euros menos. Son las {hora_txt}.').format(nombre=(h.nombre), nombre2=(self.mundo.nombre), coste=(coste), hora_txt=(self.hora_txt()))
                                                          + (" " + cicatriz if cicatriz else ""))], fin))

    def _reaparecer_en(self, l):
        self.teletransportar(l.x, l.y)
        return l

    def _reaparecer(self, tipo):
        """Te lleva al hospital o comisaría más cercano: el de este mapa, si lo hay; si no, el de la localidad más cercana
        por carretera, siguiendo las salidas (issue 41: de un pueblo sin comisaría, a la del pueblo de al lado, no siempre a
        Puerto Bravo). Si no se llega por tierra (una isla, el mar), el de Puerto Bravo."""
        x, y = self.pos()
        aqui = [l for l in self.mundo.lugares.values() if l.tipo == tipo]
        if aqui:
            return self._reaparecer_en(min(aqui, key=lambda l: math.hypot(l.x - x, l.y - y)))
        todos = [l for l in self.lugares.values() if l.tipo == tipo]
        if not todos:                       # un mod que quita todos los hospitales o comisarías: al sitio más cercano que haya (issue 122, B8j)
            registro.una_vez("mundo", "No hay ningún lugar de este tipo: se usa el sitio más cercano", tipo=tipo)
            todos = list(self.mundo.lugares.values()) or list(self.lugares.values())
            if self.mundo.lugares:
                return self._reaparecer_en(min(todos, key=lambda q: math.hypot(q.x - x, q.y - y)))
        km = self.km_por_tierra(self.mundo.id)
        cerca = [q for q in todos if q.mapa in km]
        # el valor de reserva, solo si hace falta: todos[0] ya no se evalúa siempre (B8j)
        l = min(cerca, key=lambda q: km[q.mapa]) if cerca else (next((q for q in todos if q.mapa == "puerto_bravo"), None) or todos[0])
        remolque = self.remolcar_barco(l.mapa)
        if remolque:
            self.decir(remolque)
        if self.j.veh:
            v = self.j.veh
            if self.es_mio(v):                                   # el tuyo se queda donde estaba: no se pierde
                self.salir_vehiculo(forzado=True)
            else:
                self.j.veh = None
                self.quitar_vehiculo(v)
            self.app.radio.apagar()
        self.cambiar_mapa(l.mapa, l.x, l.y)
        return l

    def coste_multa(self, para_soborno=False):
        j = self.j
        base = int((self.precio("multa_estrella", 150) * max(1, j.estrellas) + j.dinero // 20) * self.asig_factor_multas())
        return base if para_soborno else HL.multa(self, base)

    def detener(self, sin_trato=False, rendicion=False, voluntaria=False):
        """Te detienen. Con «rendicion», te has entregado tú con las manos arriba: con mucha búsqueda, la multa, el calabozo
        y lo que te quitan van con el nivel que llevabas."""
        if espiritu.en_espiritu(self) or infancia_activa(self):
            return
        if self.transicion:
            return
        j = self.j
        self.rendido = None
        if not voluntaria and (self.truco_no_detienen() or self.en_el_aire()):          # una entrega elegida acepta expresamente la custodia
            return
        nivel = j.estrellas
        if nivel > 0 and self.sis.heridas.polvora_en_detencion():      # la ropa huele a pólvora (heridas.py)
            self.jus_apuntar(tr("restos de pólvora en la ropa"), 2)
        if not sin_trato and self.cfg["multas"] and 1 <= j.estrellas <= 2 and j.dinero >= self.coste_multa() and not self.mision and not self.jus_buscado():
            self._trato_policia()                                # con poca búsqueda y dinero en el bolsillo, se puede arreglar
            return
        self.transicion = True
        self.sis.arsenal_red.al_caer("detenido")
        self.guerra_retirada(tr("Te detienen en mitad de la pelea."))
        j.stats["detenciones"] += 1
        self.son("esposas", cat="interfaz")
        if j.veh:
            self.salir_vehiculo(forzado=True)
        self._cuentas_saldadas(cogido=True)
        if self.trabajo:
            self.terminar_trabajo(None)
        multa = HL.multa(self, min(j.dinero, max(self.precio("multa_minima", 100), j.dinero // 10)))
        horas, todas = 8, False
        dura = rendicion and nivel >= 3
        if dura:                                                 # rendirse con mucha búsqueda: más caro cuanto más nivel
            multa, horas, todas = self._pena_rendicion(nivel)
            j.stats["rendiciones"] = j.stats.get("rendiciones", 0) + 1
        juez = self.jus_aplica(nivel)                            # con El juicio y la cárcel, una detención grave va al juez (justicia.py)
        if juez:
            multa = 0                                            # no hay multa en comisaría: lo que toque, lo dirá la sentencia
        j.dinero -= multa
        conserva = self.truco_conserva()                          # con el truco, no te quitan nada (trucos.py)
        quitadas = [] if conserva else [a for a in j.armas if a in self.armas_d and (self.armas_d[a]["tipo"] in ("fuego", "explosivo") or (todas and a != "punos" and self.armas_d[a]["tipo"] != "defensa"))
                                        and not (nivel <= 2 and self.sis.carnes.con_licencia(a, self.armas_d))]      # con licencia, las legales se quedan (carnes.py)
        quitadas = custodia_prision.retirar(self, quitadas, juicio=juez, proteccion=todas and not conserva)
        j.arma = "punos"
        j.animo = max(0.0, j.animo - 15)
        j.reputacion = max(0.0, j.reputacion - 3)
        j.efectos = []
        a_salvo = self.oculto_esconde() or conserva              # escondido en el compartimento oculto de tu vehículo, no te lo quitan (tuneo.py)
        requisado = 0 if a_salvo else self.perder_mercancia()
        if requisado and not juez:
            multa_extra = HL.multa(self, min(j.dinero, requisado * self.precio("multa_mercancia", 20)))
            j.dinero -= multa_extra
            multa += multa_extra
        robados = 0 if a_salvo else self.moc_requisar()          # lo robado de la mochila se queda en comisaría (mochila.py)
        quitado = []
        if requisado:
            quitado.append(tr('las {requisado} unidades de mercancía que llevabas').format(requisado=(requisado)))
        if robados:
            quitado.append(tr("el objeto robado de la mochila") if robados == 1 else tr('los {robados} objetos robados de la mochila').format(robados=(robados)))
        cargos = int(getattr(j, "cargos_helicoptero", 0) or 0)
        if cargos and juez:                                      # con juicio, los helicópteros van a la causa
            j.cargos_helicoptero = 0
        elif cargos:                                             # los helicópteros derribados se pagan al caer
            extra = HL.multa(self, min(j.dinero, int(cargos * calle.aj("helicoptero_multa"))))
            j.dinero -= extra
            multa += extra
            j.cargos_helicoptero = 0
        caos_euros, caos_txt = caos.al_detener(self)           # los destrozos que te reclama la aseguradora (caos.py, 1.8.4)
        multa += caos_euros
        horas, multa, abogado_txt = self.sis.tratos_hampa.abogado_detencion(horas, multa, juez)      # el abogado de la banda (tratos_hampa.py)
        caos_txt += abogado_txt
        c = self._reaparecer("comisaria")
        j.agachado = False
        self.pasar_horas(horas)
        self.cancelar_gps()
        if getattr(j, 'ciclo_vida', {}).get('muerte_pendiente'):
            self.transicion = False
            return

        def fin():
            self.transicion = False
            if self.mision and not self.mision_en_escena():
                self.fallar_mision(tr("Te han detenido."))
        self.son("celda", cat="interfaz")
        j.ciudadania = max(0.0, j.ciudadania - 5)
        if juez:                                                 # el calabozo, el juez de guardia, la fianza o la cárcel (justicia.py)
            if caos_txt:
                self.decir(caos_txt.strip())
            resultado = self.jus_tras_detencion(c, nivel, quitadas, requisado, robados, cargos, fin)
            if voluntaria:
                justicia_entrega.registrar(self, con_juicio=True)
            return resultado
        self.hon_antecedente(1 if nivel <= 2 else 2 if nivel == 3 else 3, tr('Detención con búsqueda de nivel {max}').format(max=(max(1, nivel))) + (tr(", con ingreso en prisión") if nivel >= 4 else ""))
        if dura:
            texto = (tr('Te entregas con las manos arriba y nadie dispara. Te esposan y te llevan a {nombre}. Con nivel de búsqueda {nivel} no hay trato que valga: sales {horas} horas después, con {multa} euros menos y sin tus armas de fuego').format(nombre=(c.nombre), nivel=(nivel), horas=(horas), multa=(multa)) + (tr(", ni las demás armas, ni el chaleco") if todas else "") + tr('. Son las {hora_txt}.').format(hora_txt=(self.hora_txt())))
        else:
            texto = tr('Te esposan y te llevan a {nombre}. Tras una noche en el calabozo sales con {multa} euros menos de multa y sin tus armas de fuego. Son las {hora_txt}.').format(nombre=(c.nombre), multa=(multa), hora_txt=(self.hora_txt()))
        if caos_txt:
            texto += caos_txt                                    # lo que reclamaba la aseguradora por tus destrozos (caos.py)
        if cargos:
            texto += tr(' En la multa van {v} que derribaste.').format(v=(tr('el helicóptero') if cargos == 1 else tr('los {cargos} helicópteros').format(cargos=(cargos))))
        if quitado:
            texto += tr(" También te requisan ") + tr(" y ").join(quitado) + "."
        if voluntaria:
            if justicia_entrega.registrar(self, con_juicio=False):
                texto += justicia_entrega.texto()
            if getattr(j, 'ciclo_vida', {}).get('muerte_pendiente'):
                self.transicion = False
                return
        self.app.abrir(Dialogo(self.app, [(tr("Narrador"), texto)], fin))


from .i18n import polaco as _pl  # noqa: E402  una sola copia para todo el juego (issue 121, B8e3)
from . import registro
from . import trucos_armas
from . import trucos_armas as A
from . import defensa_propia, trucos_contacto, equipo_especial, trucos_robo
from . import misiones_seguimiento
from . import trucos_policia, trucos_conflictos, posturas_calle
from . import guerras_persistentes
from . import trucos_obstaculos
from . import objetivos_mision
from . import justicia_npc, vigilancia_armas
from . import calle
from . import causas_combate, botin_caidos
from . import vehiculos_delincuentes
from . import vigilancia_bugs
from . import justicia_entrega
from . import teclado
from . import mochila
from . import air_services
from . import misiones_captura
from . import denuncias_npc
from . import tactica
from . import trucos_mandos, entrenamiento_nucleo
from . import combate_interiores

# ---------------------------------------------------------------- łatka polskiej wersji (latki/walka_liczebniki.py)
_FORMY_WALKA = {"cios": ("cios", "ciosy", "ciosów"), "rzut": ("rzut", "rzuty", "rzutów"), "strzał": ("strzał", "strzały", "strzałów")}


def _ile_pl_walka(n, que):
    f = _FORMY_WALKA.get(que, (que, que, que))
    if n == 1:
        return f"{n} {f[0]}"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} {f[1]}"
    return f"{n} {f[2]}"
