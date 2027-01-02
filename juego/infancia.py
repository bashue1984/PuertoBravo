"""La infancia guiada, su calendario y la entrada en la historia adulta."""
import copy
import math

from . import estres_personas as EP, infancia_rutina as R
from . import ciclo_vida as C, discapacidad
from . import infancia_diario as D, infancia_autonomia as A, notas_infancia as NI
from . import infancia_familia as F, afecto_cotidiano as AC, apoyo_economico as AE
from . import infancia_pertenencias as P, alimentos_infinitos as AI
from . import menus_infancia, prision_prologo, plan_prision
from . import excursiones_infancia as X
from .encuentros import dia_semana, local_abierto
from .infancia_actividades import Reglas, DIAS_ANIO
from .subsistemas import Subsistema, registrar
from .vida import HAB_NOMBRE
from .estado_infancia import activa


def _numero(valor, defecto=0.0):
    if isinstance(valor, bool):
        return defecto
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        return defecto
    return numero if math.isfinite(numero) else defecto


def _rechazo(motivo):
    return dict(ok=False, motivo=motivo, minutos=0, habilidades={}, premios=0,
                texto="", texto_en="", practica=False, cuidado="")


@registrar
class Infancia(Subsistema):
    nombre = "infancia"

    def __init__(self, p):
        super().__init__(p)
        self.reglas = Reglas(p.datos.get("infancia_actividades", []))

    @property
    def datos(self):
        return self.j.infancia.datos

    @property
    def edad(self):
        return C.edad(self.p)

    def activa(self):
        return activa(self.p)

    def _vigente(self):
        return getattr(self.p.app, "partida", None) is self.p

    def _muerto(self):
        return bool(C.cuerpo(self.p).get("muerto"))

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def iniciar(self, *, prision=False):
        if self.datos or not C.local(self.p):
            return False
        p = self.p
        hogar = p.lugares.get("casa_abuela")
        if hogar is None:
            return False
        self.j.infancia.datos = dict(v=1, fase="infancia", hogar=hogar.id, guardian="",
                                    nacimiento_dia=p.dia, dia_ultimo=p.dia, dias_cuidados=0,
                                    asistencias=0, tareas=0, faltas=0, avisos=0,
                                    vales=0, amistad=0, voz_futura_avisada=False)
        c = C.cuerpo(p)
        if prision:
            self.datos.update(inicio_prision=True, plan_escolar={
                "persona": c["id"], "activo": True, "acciones": ["alimentacion"]})
        c.update(edad_dias=0.0, muerto=False, enfermedad={})
        discapacidad.nacer(p, c)
        c.pop("agonia", None)
        C.estado(p).pop("muerte_pendiente", None)
        self._sincronizar()
        p.intro_pendiente = False
        self._situar(hogar)
        F.iniciar(self)
        P.actualizar(p)
        return True

    def _situar(self, lugar, desplazamiento=0):
        p = self.p
        x, y = lugar.x + desplazamiento, lugar.y
        if lugar.mapa != p.mundo.id:
            p.cambiar_mapa(lugar.mapa, x, y)
        p.j.x, p.j.y = x, y

    def _sincronizar(self):
        e = C.estado(self.p)
        c = e["jugador"]
        e["dia"] = self.p.dia
        c["marca"], c["marca_salud"] = e["tiempo_edad"], e["tiempo_salud"]

    def _actualizar_etapa(self):
        if self.datos.get("fase") != "infancia" or self._muerto():
            return
        edad = self.edad
        aniversario = round(edad)
        if math.isclose(edad, aniversario, rel_tol=0.0, abs_tol=1e-9):
            C.cuerpo(self.p)["edad_dias"] = aniversario * C.ANIO
        if self.edad >= 18:
            self.datos["fase"] = "transicion"
            F.actualizar(self)
        P.actualizar(self.p)

    def _al_dia(self, dia):
        if not self.activa() or not self._vigente():
            return
        # El reloj nativo ya llamó a ciclo_vida.dia antes de emitir este evento.
        self._actualizar_etapa()
        F.actualizar(self)
        P.actualizar(self.p)

    def _quitar_menus(self):
        app = self.p.app
        if self.p not in app.pila:
            return False
        del app.pila[app.pila.index(self.p) + 1:]
        app.teclas.clear()
        return True

    def continuar_muerte(self):
        if not self.activa() or not self._vigente() or not self._muerto():
            return False
        if getattr(self.p, "_herencia_iniciada", False):
            return True
        if not self._quitar_menus():
            return False
        C.estado(self.p)["muerte_pendiente"] = True
        return C.procesar_muerte(self.p)

    def opciones_prision(self, menu):
        return prision_prologo.opciones_pausa(self.p, menu)

    def recorrer_prision(self, menu):
        return prision_prologo.abrir(self.p, menu_adulto=menu)

    def bloquear(self):
        if self.datos.get("fase") == "adulta" and self.datos.get("amistad_liberada"):
            self.p.sis.amistad_infancia.restaurar()
        if prision_prologo.bloquear(self):
            return True
        if not self.activa() or not self._vigente():
            return False
        self.p.intro_pendiente = False
        if self._muerto():
            self.continuar_muerte()
            return True
        F.actualizar(self)
        P.actualizar(self.p)
        self._actualizar_etapa()
        app = self.p.app
        if app.pila and app.pila[-1] is self.p:
            menus_infancia.abrir(self)
        return True

    def _rutina(self, *, asistencia=True):
        d = self.datos
        if d.get("dia_ultimo") == self.p.dia:
            return
        d["dia_ultimo"] = self.p.dia
        d["dias_cuidados"] = max(0, int(_numero(d.get("dias_cuidados")))) + 1
        self.j.hambre = self.j.sed = self.j.sueno = 0.0
        casa = F._hogar(self) if self.p.cfg["vida_realista"] else None
        familia = list(F.presentes(self, casa)) if casa else []
        if familia:
            AE.necesidades_diarias(self.p, familia)
        F.comer(self)
        for f in familia:
            AE.comida_familiar(self.p, f)
        plan = d.get("inicio_prision")
        AC.infancia(self.p, puntos=2 if not plan or "descanso" in R.seleccion(self) else 1)
        if plan:
            asistencia = plan_prision.asistencia(self)
        if (asistencia and 6 <= self.edad < 18 and dia_semana(self.p) < 5
                and d.get("asistencia_ultimo_dia") != self.p.dia):
            d["asistencias"] = max(0, int(_numero(d.get("asistencias")))) + 1
            d["asistencia_ultimo_dia"] = self.p.dia
            if d.get("inicio_prision") or R.activo(self):
                F.aportar(self, 1)

    def _avanzar_reloj(self, minutos, *, rutina=False, cuidado=False, condena=False, avance=None):
        p = self.p
        jugador = self.j
        restante = _numero(minutos)
        transcurrido = 0.0
        if restante > 0:
            F.actualizar(self)
            P.actualizar(self.p)
        while restante > 0 and self._vigente() and self.j is jugador and not self._muerto():
            if not condena and self.datos.get("fase") != "infancia":
                # El envejecimiento instantáneo alcanza la vejez antes de morir.
                # Termina solo la agonía ya iniciada, dentro del tiempo solicitado.
                terminal_rapido = (self.datos.get("fase") == "transicion"
                                  and p.truco("envejecimiento_instantaneo")
                                  and not p.truco("inmortal")
                                  and C.cuerpo(p).get("agonia", {}).get("rapida"))
                if not terminal_rapido:
                    break
            tramo = min(restante, max(0.0, 1440.0 - p.reloj))
            tramo = C.siguiente_plazo(p, tramo)
            if tramo > 0:
                antes = set(p.objetos)
                C.paso(p, tramo)
                F.capturar_botin(self, antes)
                p.reloj += tramo
                restante -= tramo
                transcurrido += tramo
                if avance is not None:
                    avance["restante"] = max(0.0, _numero(avance.get("restante")) - tramo)
            cruzo = p.reloj >= 1440
            if cruzo:
                p.reloj -= 1440
                if not p.truco("dia_marmota"):
                    if not condena:
                        R.al_dia(self)
                    p.dia += 1
                    AI.dia(p)
                    C.dia(p)
                    if rutina or cuidado:
                        self._rutina(asistencia=rutina or bool(avance and avance.get("plan") and R.ritmo(self)))
            self._actualizar_etapa()
            F.actualizar(self)
            P.actualizar(self.p)
            if tramo <= 0 and not cruzo:
                break
        return transcurrido

    def avanzar(self, minutos):
        if (not self.activa() or not self._vigente() or self._muerto()
                or self.datos.get("fase") != "infancia" or self.avanzando):
            return False
        return self._avanzar_reloj(minutos) > 0

    @property
    def avanzando(self):
        avance = self.datos.get("avance")
        return isinstance(avance, dict) and _numero(avance.get("restante"), -1) >= 0

    def _programar(self, minutos, *, rutina=False, cuidado=False, condena=False):
        self.datos["avance"] = dict(restante=float(minutos), rutina=rutina, cuidado=cuidado, condena=condena,
                                   edad_inicial=C.cuerpo(self.p)["edad_dias"],
                                   dia_inicio=self.p.dia, pausado=False)
        return True

    def programar_rutina(self):
        """Sin plan termina el año. Con plan, se detiene en la próxima opción nueva."""
        if (not self.activa() or not self._vigente() or self._muerto() or self.avanzando
                or self.datos.get("fase") != "infancia" or self.p.truco("dia_marmota")):
            return False
        if self.datos.get("inicio_prision"):
            return plan_prision.programar(self)
        if R.activo(self):
            return R.programar(self)
        dias = DIAS_ANIO - (max(1, int(self.p.dia)) - 1) % DIAS_ANIO
        return self._programar(max(0.0, dias * 1440 - self.p.reloj), cuidado=True)

    def programar_anio(self):
        if (not self.activa() or not self._vigente() or self._muerto() or self.avanzando
                or self.datos.get("fase") != "infancia" or self.p.truco("dia_marmota")):
            return False
        hasta = min(18, math.floor(self.edad) + 1) * C.ANIO
        dias = max(1, math.ceil((hasta - C.cuerpo(self.p)["edad_dias"]) / C.velocidad(self.p)))
        return self._programar(dias * 1440, rutina=True)

    def programar_condena(self):
        return prision_prologo.juicio(self)

    def cancelar_avance(self):
        if not self.activa() or not self._vigente() or not self.avanzando:
            return False
        self.datos["avance"]["pausado"] = True
        return True

    def paso_avance(self):
        if not self.activa() or not self._vigente() or not self.avanzando or self._muerto():
            return False
        avance = self.datos["avance"]
        if avance.get("pausado"):
            return False
        if self.p.truco("dia_marmota"):
            avance["pausado"] = True
            return False
        condena = bool(avance.get("condena"))
        if condena:
            self.datos.pop("avance", None)
            return self.programar_condena()
        fase = self.datos.get("fase")
        if not condena and fase == "transicion":
            self.datos.pop("avance", None)
            return True
        if fase != ("transicion" if condena else "infancia"):
            avance["pausado"] = True
            return False
        if "hasta_prision" in avance and self.datos.get("inicio_prision"):
            return plan_prision.paso(self, avance)
        if "plan" in avance:
            return R.paso(self, avance, plan_prision.actividades)
        restante = _numero(avance["restante"])
        transcurrido = self._avanzar_reloj(min(1440.0, restante), rutina=bool(avance.get("rutina")),
                                         cuidado=bool(avance.get("cuidado")), condena=condena, avance=avance)
        if self._muerto() or not self._vigente():
            avance["pausado"] = True
            return transcurrido > 0
        if not condena and self.datos.get("fase") == "transicion":
            avance["restante"] = 0.0
        if avance["restante"] <= 0:
            if condena:
                return self._finalizar_condena(avance)
            self.datos.pop("avance", None)
            return True
        return transcurrido > 0

    def _completar_avance(self, condena):
        avanzado = False
        while self.avanzando and self._vigente() and not self._muerto():
            if bool(self.datos["avance"].get("condena")) != condena:
                return False
            if not self.paso_avance():
                break
            avanzado = True
        if condena:
            return self.datos.get("fase") == "adulta" and bool(self.datos.get("historia_iniciada"))
        return avanzado

    def avanzar_anio(self):
        if self.avanzando:
            if (not self.activa() or not self._vigente() or self._muerto()
                    or self.datos["avance"].get("condena") or self.p.truco("dia_marmota")):
                return False
            self.datos["avance"]["pausado"] = False
        elif not self.programar_anio():
            return False
        return self._completar_avance(False)

    def datos_actividad(self):
        datos = copy.deepcopy(self.datos)
        if A.demostrada(self.p):
            datos.pop("sin_salidas_dia", None)
        return datos

    def opciones(self):
        return [A.presentar(self.p, a) for a in R.opciones(self) if self.habilitada(a["id"])]

    def habilitada(self, actividad):
        return X.habilitada(self, actividad)

    def jugueteria(self, ficha, menu):
        X.juguetes_infancia.abrir(self, ficha, menu)

    def motivo_lugar(self, actividad, *, partida=None, edad=None):
        """Consulta el horario nativo durante toda la sesión sin mover el reloj."""
        p = self.p if partida is None else partida
        if not X.abierta(self, p, actividad):
            return "lugar_no_disponible"
        lectiva = R.edad_actividad(self, actividad, self.edad if edad is None else edad)
        ficha = next((a for a in self.reglas.opciones(lectiva)
                      if a["id"] == actividad), {})
        ident = ficha.get("lugar")
        if ident is None or ident == "":
            return ""
        lugar = p.lugares.get(ident) if isinstance(ident, str) else None
        if lugar is None or not p.lugar_abierto(lugar):
            return "lugar_no_disponible"
        if not local_abierto(p, lugar)[0]:
            return "lugar_cerrado"
        inicio = p.reloj
        fin = inicio + ficha["minutos"]
        # Las aperturas nativas cambian en horas enteras y a medianoche.
        # Terminar justo al cierre cabe; la sesión nunca espera a que abran.
        momentos = [math.nextafter(fin, -math.inf)]
        momentos.extend(range((math.floor(inicio / 60) + 1) * 60, math.ceil(fin), 60))
        consulta = copy.copy(p)
        marmota = p.truco("dia_marmota")
        for momento in momentos:
            consulta.reloj = momento % 1440
            consulta.dia = p.dia if marmota else p.dia + math.floor(momento / 1440)
            if not local_abierto(consulta, lugar)[0]:
                return "lugar_sin_tiempo"
        return ""

    def minutos_hasta_actividad(self, actividad):
        """Busca una apertura íntegra este año sin avanzar ni dar premios."""
        if (not self.activa() or not self._vigente() or self._muerto() or self.avanzando
                or self.datos.get("fase") != "infancia" or self.p.truco("dia_marmota")):
            return None
        p = self.p
        actual = self.reglas.realizar(self.datos_actividad(), R.edad_actividad(self, actividad, self.edad), actividad, p.dia, acierto=False)
        if actual["ok"] and not self.motivo_lugar(actividad):
            return 0.0
        dias_anio = DIAS_ANIO - (max(1, int(p.dia)) - 1) % DIAS_ANIO
        limite = min(8 * 1440, dias_anio * 1440)
        consulta = copy.copy(p)
        inicio = float(p.reloj)
        for momento in range((math.floor(inicio / 60) + 1) * 60, int(limite), 60):
            dias = momento // 1440
            consulta.dia, consulta.reloj = p.dia + dias, momento % 1440
            edad = (C.cuerpo(p)["edad_dias"] + dias * C.velocidad(p)) / C.ANIO
            if edad >= 18:
                break
            lectiva = R.edad_actividad(self, actividad, edad)
            ficha = next((a for a in self.reglas.opciones(lectiva) if a["id"] == actividad), None)
            if ficha is None or momento + ficha["minutos"] > dias_anio * 1440:
                continue
            intento = self.reglas.realizar(self.datos_actividad(), lectiva, actividad,
                                           consulta.dia, acierto=False)
            if intento["ok"] and not self.motivo_lugar(actividad, partida=consulta, edad=edad):
                return momento - inicio
        return None

    def programar_espera_actividad(self, actividad):
        minutos = self.minutos_hasta_actividad(actividad)
        return self._programar(minutos, cuidado=True) if minutos is not None and minutos > 0 else False

    def realizar(self, actividad, acierto=True, *, confirmar=None):
        return self._realizar(actividad, acierto, confirmar=confirmar)

    def _realizar(self, actividad, acierto=True, *, confirmar=None, avance=None):
        if (not self.activa() or not self._vigente() or self._muerto()
                or self.avanzando and (avance is None or avance is not self.datos["avance"])
                or self.datos.get("fase") != "infancia"):
            return _rechazo("fase")
        if not self.p.sis.infancia_compras.confirmacion(actividad, confirmar):
            return _rechazo("compra")
        jugador, datos, cuerpo = self.j, self.datos, C.cuerpo(self.p)
        propuesta = self.datos_actividad()
        resultado = self.reglas.realizar(propuesta, R.edad_actividad(self, actividad, self.edad), actividad, self.p.dia, acierto=acierto)
        if not resultado["ok"]:
            return resultado
        motivo = self.motivo_lugar(actividad)
        if motivo:
            return _rechazo(motivo)
        # Solo se confirman los campos modificados por las reglas. El reloj puede
        # cambiar de tutor, recoger pertenencias o alcanzar la vida adulta.
        ficha = next((a for a in self.opciones() if a["id"] == actividad), {})
        texto = "texto_repetido" if resultado["motivo"] == "repetida" else "texto_practica" if not acierto else "texto"
        resultado["texto"], resultado["texto_en"] = ficha.get(texto, ""), ficha.get(texto + "_en", "")
        nota = NI.preparar(self, ficha, propuesta, resultado) if acierto else None
        cambios = {clave: valor for clave, valor in propuesta.items()
                   if clave not in datos or datos[clave] != valor}
        eleccion = D.preparar(cuerpo, self.p.dia, self.p.reloj, actividad,
                             self.opciones(), resultado, datos=datos, acierto=acierto)
        ocio = ficha.get("tipo") == "juego" and ficha.get("grupo") != "compras_acompanadas"
        alivio_comida = EP.preparar_alivio(self.p) if resultado["cuidado"] == "alimentacion" or ocio else None
        transcurrido = (self._avanzar_reloj(resultado["minutos"]) if avance is None else
                        self._avanzar_reloj(resultado["minutos"], avance=avance))
        if (not self._vigente() or self.j is not jugador or self.datos is not datos
                or C.cuerpo(self.p) is not cuerpo or cuerpo.get("muerto")
                or not self.activa()
                or not math.isclose(transcurrido, resultado["minutos"], rel_tol=0.0, abs_tol=1e-9)):
            incompleta = _rechazo("interrumpida")
            incompleta["minutos"] = transcurrido
            return incompleta
        if confirmar is not None and not confirmar():
            return _rechazo("interrumpida")
        datos.update(cambios)
        for habilidad, puntos in resultado["habilidades"].items():
            if habilidad in HAB_NOMBRE:
                jugador.hab[habilidad] = min(6000.0, max(0.0, _numero(jugador.hab.get(habilidad))) + puntos)
        if resultado.get("forma", 0):
            resultado["texto_forma"] = self.p.vp_ganar_forma(resultado["forma"])
        if resultado["cuidado"] == "alimentacion":
            jugador.hambre = jugador.sed = 0.0
            if acierto and not resultado["practica"]:
                resultado["raciones_casa"] = F.comer(self)
            EP.aliviar_actividad(self.p, alivio_comida)
        elif resultado["cuidado"] == "descanso":
            jugador.sueno = 0.0
        if acierto and not resultado["practica"] and resultado["cuidado"] in ("alimentacion", "descanso"):
            AC.infancia(self.p)
        if ocio and acierto:
            EP.aliviar_actividad(self.p, alivio_comida)
        # La cesta automática completa la compra manual sin repetir el premio de la excursión.
        if acierto and (not resultado["practica"] or avance is not None and ficha.get("grupo") == "juguetes"):
            excursion = X.confirmar(self, actividad)
            if excursion:
                resultado["texto_excursion"] = excursion
        NI.confirmar(self, nota)
        if acierto and (datos.get("inicio_prision") or R.activo(self)):
            F.actividad_confirmada(self, ficha, cambios)
        D.registrar(datos, eleccion, cuerpo, self.p.dia, self.p.reloj)
        if acierto and avance is None and self.datos.get("fase") == "infancia":
            R.registrar(self, ficha)
        elif avance is not None and ficha.get("id") in R.FORMAL:
            R.registrar(self, ficha)
        if (acierto and not resultado["practica"] and ficha.get("tipo") in ("amistad", "nota")
                and self.p.datos.get("infancia_amistad")):
            self.p.sis.amistad_infancia.actividad(ficha)
        return resultado

    def _finalizar_condena(self, avance):
        return prision_prologo.finalizar(self)

    def terminar(self):
        """Entrar en la historia adulta ya no consume tres años automáticamente."""
        return self.programar_condena()
