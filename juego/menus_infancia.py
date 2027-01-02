"""La infancia se juega con menús narrados, cuidado familiar y actividades supervisadas."""
import random

import pygame

from . import ciclo_vida, infancia_familia, menus_pertenencias_infancia, menus_trucos, familia_origen
from . import infancia_rutina as R, menus_plan_infancia as plan
from . import menus_infancia_diario as expediente, infancia_autonomia as autonomia, notas_infancia, retos_deberes
from .i18n import tr
from .infancia_actividades import Reglas, anio_calendario
from .menus import EntradaTexto, Menu, Opcion
from .vida import MAX_NOMBRE, limpiar_nombre
from . import nombres_infancia as NI
from .formato import euros
from . import infancia_actualidad, visitas_amistad, plan_prision, telepatia_nucleo


def elegir(app, *, prision=False):
    # menus_vida también abre este menú: importar aquí evita el ciclo.
    from . import menus_vida
    menus_vida.elegir_personaje(app, infancia="prision" if prision else True)


def vigente(s, menu=None):
    return (s.p.app.partida is s.p and s.activa()
            and (menu is None or (getattr(menu, "_infancia_jugador", s.j) is s.j
                                  and bool(s.p.app.pila and s.p.app.pila[-1] is menu))))


def resultado(s, r):
    if not r.get("ok"):
        s.p.app.son("error")
        mensajes = {
            "asistencia_cubierta": tr("La asistencia de este período escolar ya está completada. No se registra ninguna falta, no se quitan salidas y no pasa tiempo."),
            "asistencia_realizada": tr("La jornada lectiva de hoy ya está registrada. No puedes contar otra clase en casa o en el centro hasta el siguiente día lectivo."),
            "no_lectivo": tr("Las actividades escolares están disponibles de lunes a viernes. Los cuidados y los deberes siguen disponibles."),
            "interrumpida": tr("La actividad no terminó. No recibes recompensas por completarla."),
            "lugar_no_disponible": tr("El lugar de esta salida no está disponible. No ha pasado tiempo."),
            "lugar_cerrado": tr("El lugar de esta salida está cerrado ahora. No ha pasado tiempo."),
            "lugar_sin_tiempo": tr("No queda tiempo para completar esta actividad antes del cierre. Elige otra hora."),
        }
        s.p.decir(mensajes.get(r.get("motivo"),
                  tr("Esta actividad no está disponible ahora. Comprueba tu edad, la asistencia y las normas de casa.")), True)
        return
    texto = tr(r.get("texto", "")) + r.get("texto_forma", "")
    if r.get("texto_excursion"):
        texto += " " + r["texto_excursion"]
    if r.get("raciones_casa"):
        s.p.son("comer", cat="interfaz")
        texto += " " + tr("Raciones de la cocina familiar consumidas: {n}.").format(n=r["raciones_casa"])
    if r.get("premios"):
        texto += " " + tr("Ganas {n} vales de premio.").format(n=r["premios"])
    s.p.decir(texto, True)


def pregunta(actividad, azar):
    """El reto da una respuesta comprobable; elegir jugar no concede el premio."""
    if actividad in ("laser_tag", "paintball"):
        opciones = [tr("Apuntar a la izquierda"), tr("Apuntar al centro"), tr("Apuntar a la derecha")]
        lado = azar.randrange(3)
        zonas = [tr("izquierda"), tr("centro"), tr("derecha")]
        return tr("El blanco aparece a tu {lado}. Elige dónde apuntar y pulsa Espacio para disparar.").format(lado=zonas[lado]), opciones, lado
    if actividad == "gimnasio":
        opciones = [tr("Dar un puñetazo al saco"), tr("Dar una patada al saco"), tr("Cubrirse")]
        lado = azar.randrange(3)
        return tr("El entrenador pide: {accion}. Elige ese movimiento.").format(accion=opciones[lado]), opciones, lado
    if actividad in ("recreativos", "club_juvenil"):
        colores = [tr("rojo"), tr("azul"), tr("verde")]
        secuencia = [azar.randrange(3) for _ in range(3)]
        return tr("Recuerda: {lista}. ¿Cuál era el segundo color?").format(lista=", ".join(colores[n] for n in secuencia)), colores, secuencia[1]
    return retos_deberes.presentar(retos_deberes.crear(azar))



def ofrecer_espera(s, ficha, menu, motivo):
    if motivo not in ("no_lectivo", "sin_salidas", "lugar_cerrado", "lugar_sin_tiempo"):
        return False
    minutos = s.minutos_hasta_actividad(ficha["id"])
    if minutos is None:
        s.p.decir(tr("No hay una apertura válida para esta actividad antes de terminar el año o llegar a los 18. El día de la marmota también impide esta espera."), True)
        return True

    def esperar():
        if not vigente(s, espera):
            return
        s.p.app.cerrar(espera)
        if vigente(s, menu):
            s.programar_espera_actividad(ficha["id"])
            menu.al_entrar()

    espera = Menu(s.p.app, tr("Esta actividad no está disponible ahora. Puedes esperar {horas} horas hasta su próxima apertura este año.").format(horas=round(minutos / 60, 1)),
                  [Opcion(tr("Esperar a que esta actividad esté disponible"), esperar,
                          ayuda=tr("Avanza solo hasta la próxima apertura válida, con cuidados familiares y sin premios ni asistencia. Después eliges y juegas la actividad. Puedes pausar y guardar; no pasa al siguiente año.")),
                   Opcion(tr("Volver a tu infancia"), lambda: s.p.app.cerrar(espera))])
    espera._infancia_jugador = s.j
    s.p.app.abrir(espera)
    return True

def actividad(s, ficha, menu):
    if not vigente(s, menu) or s.datos.get("fase") != "infancia" or s.avanzando:
        return
    if plan.salto(s, ficha, menu):
        return
    edad = R.edad_actividad(s, ficha["id"], s.edad)
    validacion = s.reglas.realizar(s.datos_actividad(), edad, ficha["id"], s.p.dia, acierto=False)
    motivo = s.motivo_lugar(ficha["id"]) or (validacion["motivo"] if not validacion["ok"] else "")
    if motivo:
        if not ofrecer_espera(s, ficha, menu, motivo):
            resultado(s, dict(ok=False, motivo=motivo))
        return
    if s.p.sis.infancia_compras.ficha(ficha["id"]) is not None:
        s.p.sis.infancia_compras.abrir(ficha["id"], menu)
        return
    if ficha["id"] == "visita_jugueteria" and not s.reglas.completada(s.datos, ficha["id"], s.p.dia):
        return s.jugueteria(ficha, menu)
    if not ficha.get("prueba"):
        r = s.realizar(ficha["id"])
        if vigente(s, menu):
            if not r.get("ok") and ofrecer_espera(s, ficha, menu, r.get("motivo")):
                return
            resultado(s, r)
            menu.refrescar(False)
        return
    azar = random.Random()
    edad_inicial, dia_inicial = s.edad, s.p.dia
    resuelto = False
    titulo, respuestas, correcta = pregunta(ficha["id"], azar)

    def responder(indice):
        nonlocal resuelto
        if resuelto or not vigente(s, reto):
            return
        resuelto = True
        if s.edad != edad_inicial or s.p.dia != dia_inicial:
            s.p.app.cerrar(reto)
            return
        s.p.app.cerrar(reto)
        if not vigente(s, menu):
            return
        r = s.realizar(ficha["id"], acierto=indice == correcta)
        if vigente(s, menu):
            resultado(s, r)
            menu.refrescar(False)

    reto = Menu(s.p.app, titulo,
                [Opcion(t, lambda n=n: responder(n),
                        ayuda=tr("Intro o Espacio para elegir. Una respuesta incorrecta cuenta como práctica."))
                 for n, t in enumerate(respuestas)])
    reto._infancia_jugador = s.j
    s.p.app.abrir(reto)


def abrir(s):
    if not vigente(s):
        return False
    if any(isinstance(m, MenuInfancia) and m.s is s and m._infancia_jugador is s.j
           for m in s.p.app.pila):
        return True
    s.p.app.abrir(MenuInfancia(s))
    return True


class MenuInfancia(Menu):
    def __init__(self, s):
        self.s = s
        self._infancia_jugador = s.j
        super().__init__(s.p.app, self.titulo_infancia, self.elecciones, escapable=False,
                         intro=tr("Tu familia te cuida. Las voces grabadas representan cómo sonará tu personaje de adulto, no su edad actual. "
                                  "Las flechas recorren las actividades; Intro o Espacio elige y F1 explica cada opción."))

    def actualizar(self, dt):
        super().actualizar(dt)
        if not vigente(self.s, self):
            return
        if ciclo_vida.cuerpo(self.s.p).get("muerto"):
            self.s.continuar_muerte()
        elif self.s.avanzando:
            pendiente = self.s.datos["avance"]
            if not pendiente.get("pausado"):
                self.s.paso_avance()
                if vigente(self.s, self):
                    self.refrescar(False)
                    if not self.s.avanzando or pendiente.get("pausado"):
                        if not self.s.avanzando:
                            self.i = 0
                        if pendiente.get("aviso_estudios"):
                            self.antes = pendiente["aviso_estudios"]
                        self.al_entrar()

    def tecla(self, ev):
        if ev.key == pygame.K_m and not ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_SHIFT | pygame.KMOD_ALT):
            self.movil()
            return
        if ev.key == pygame.K_i and not ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_SHIFT | pygame.KMOD_ALT):
            self.pertenencias()
            return
        return super().tecla(ev)

    def pertenencias(self):
        if vigente(self.s, self) and not ciclo_vida.cuerpo(self.s.p).get("muerto"):
            menus_pertenencias_infancia.abrir(self.s.p)

    def titulo_infancia(self):
        s = self.s
        return tr("Tu infancia. Edad: {edad}. Año {anio}, día {dia}. Vales: {vales}. Amistad: {amistad}.").format(
            edad=round(s.edad, 1), anio=anio_calendario(s.p.dia), dia=s.p.dia, vales=s.datos.get("vales", 0), amistad=s.datos.get("amistad", 0))

    def elecciones(self):
        s = self.s
        ops = [Opcion(tr("Teléfono (M)"), self.movil,
                      ayuda=tr("Abre el teléfono durante la infancia: trucos, permisos, pertenencias, familia y opciones. Escape vuelve a este menú.")),
               Opcion(tr("Tu familia y sus edades"), self.familia,
                      ayuda=tr("Escucha quién te cuida. Los familiares envejecen con el calendario, igual que los demás habitantes."))]
        if NI.disponible(s):
            ops.append(Opcion(tr("Nombres a los cero años"), self.nombres,
                              ayuda=tr("Puedes elegir nombres antes del primer cumpleaños. Después son permanentes.")))
        ops += infancia_actualidad.opciones(s, self)
        if notas_infancia.pendiente(s) is not None:
            ops.append(notas_infancia.opcion(s, self))
        if 16 <= s.edad < 18:
            ops.append(Opcion(tr("Autonomía: actividades apropiadas para tu edad") if autonomia.demostrada(s.p) else tr("Autonomía: revisa las notas y la asistencia"),
                              ayuda=tr("Con dieciséis o diecisiete años, solo las malas notas realmente evaluadas y la baja asistencia juntas limitan la autonomía. Se exigen al menos cuatro evaluaciones y cuatro jornadas registradas; ambos porcentajes deben quedar por debajo del cincuenta por ciento. Los errores de práctica, pasar notas, un año nuevo y los datos desconocidos no demuestran malos resultados. Las acciones para adultos siguen bloqueadas.")))
        if ciclo_vida.cuerpo(s.p).get("muerto"):
            ops.append(Opcion(tr("Continuar después de esta vida"), s.continuar_muerte,
                              ayuda=tr("Usa la sucesión o la Nueva partida más del juego.")))
        elif s.avanzando:
            ops.append(Opcion(lambda: tr("Avance pendiente: {dias} días.").format(
                dias=round(s.datos["avance"]["restante"] / 1440, 1)),
                ayuda=tr("El avance se guarda con la partida. Puedes pausarlo, guardar o abrir las opciones.")))
            ops.append(Opcion(tr("Reanudar el avance") if s.datos["avance"].get("pausado") else tr("Pausar el avance"),
                              self.pausar_avance, ayuda=tr("Pausa o reanuda la misma rutina sin repetir el tiempo ya vivido.")))
        elif s.datos.get("fase") == "transicion":
            ops.append(Opcion(tr("Continuar con la historia de adulto"), self.historia,
                              ayuda=tr("Después de la escuela llega la detención injusta y la condena de tres años. Conservas lo aprendido.")))
        else:
            ops[:0] = plan.novedades(s, self)
            ops.extend(plan.opciones(s, self))
            ops.extend(visitas_amistad.opciones(s.p))
            reglas = Reglas(s.p.datos.get("infancia_actividades", []))
            for ficha in s.opciones():
                if ficha["id"] == "faltar_clase" and R.acelerable(s):
                    ops.append(Opcion(tr("Saltar cursos tras asistir al centro y estudiar en casa"),
                                      lambda f=ficha: actividad(s, f, self),
                                      ayuda=tr("Reduce otra vez a la mitad el tiempo de estudio. Avanzas cuatro cursos por año mientras mantengas ambas modalidades. No cuenta como falta.")))
                    continue
                estado = (tr("Cuidado disponible siempre.") if ficha.get("cuidado") else
                          tr("Completada este año; puedes repetirla como práctica sin otro premio.")
                          if reglas.completada(s.datos, ficha["id"], s.p.dia) else
                          tr("Pendiente este año; se completa por separado de todas las demás actividades."))
                if ficha.get("cuidado") in ("alimentacion", "descanso"):
                    estado += " " + tr("Comer o descansar juntos suma un punto de afecto a cada familiar presente y, cuando os conozcáis, a tu amistad de la infancia. Los cuidados diarios automáticos incluyen ambas actividades.")
                if ficha.get("cuidado") == "alimentacion":
                    estado += " " + tr("Si hay comida en casa, cada persona presente puede tomar una ración de la nevera o la despensa. También se comparten los dulces.")
                ops.append(Opcion(tr(ficha["nombre"]), lambda f=ficha: actividad(s, f, self),
                                  ayuda=tr(ficha["ayuda"]) + " " + estado))
            ops.append(Opcion(tr("Terminar turno"), self.anio,
                              ayuda=tr("Terminar turno simula la infancia hasta los 18 años y entra en prisión. El día de la marmota y el envejecimiento instantáneo se reanudan después.") if s.datos.get("inicio_prision") else
                              tr("El plan realiza las actividades elegidas y se detiene cuando aparece una nueva etapa, se abre otra actividad o terminas la escuela. Puedes pausar y guardar. El día de la marmota impide avanzar.") if R.activo(s) else
                              tr("Avanza el tiempo restante hasta el siguiente año del calendario de 365 días. Cada actividad tiene su propia recompensa anual. No concede premios ni asistencia gratis. Respeta la velocidad de envejecimiento y se detiene al llegar a los 18 años o al morir. Puedes pausar y guardar; el día de la marmota impide avanzar.")))
        ops += [
            Opcion(tr("Tus pertenencias (I)"), self.pertenencias,
                   ayuda=tr("Consulta tus pertenencias sin entregarlas a un tutor. Los objetos para adultos siguen bloqueados hasta los 18 años.")),
            Opcion(tr("Cambiar vales por dinero de bolsillo"), self.premios,
                   ayuda=tr("Cada vale se cambia por un euro. Los vales usados se retiran.")),
            Opcion(tr("Edad escolar y calendario avanzan juntos hasta los 18 años."),
                   ayuda=tr("Terminar turno simula la infancia hasta los 18 años y entra en prisión. El día de la marmota y el envejecimiento instantáneo se reanudan después.")) if s.datos.get("inicio_prision") else
            Opcion(lambda: tr("Velocidad de envejecimiento: {n}").format(n=ciclo_vida.velocidad(s.p)), ajuste=self.velocidad,
                   ayuda=tr("Izquierda o derecha cambia los años vividos por año de calendario. Afecta también a los demás habitantes.")),
            Opcion(tr("Guardar partida"), self.guardar, ayuda=tr("Guarda tu edad, familia, escuela y amistades para seguir después.")),
            Opcion(tr("Opciones"), self.opciones_juego, ayuda=tr("Abre las opciones del juego. Volver regresa a tu infancia.")),
            Opcion(tr("Salir al menú principal"), self.salir, ayuda=tr("Puedes guardar antes de salir."))
        ]
        return ops

    def movil(self):
        s = self.s
        if not vigente(s, self) or ciclo_vida.cuerpo(s.p).get("muerto"):
            return

        def usar(accion):
            if vigente(s, telefono) and not ciclo_vida.cuerpo(s.p).get("muerto"):
                accion()

        def opciones():
            lista = menus_trucos.opciones_movil(s.p)
            for opcion in lista:
                accion = opcion.accion
                opcion.accion = lambda accion=accion: usar(accion)
            return lista + [
                expediente.opcion(s.p, lambda: telefono),
                Opcion(tr("Permitir trucos y sus preferencias"),
                       lambda: self.opciones_juego(telefono, solo_trucos=True),
                       ayuda=tr("Abre las preferencias de trucos aunque estén apagados. Permitirlos no activa ninguno ni marca la partida.")),
                Opcion(tr("Tu familia y sus edades"),
                       lambda: self.familia(telefono),
                       ayuda=tr("Abre la lista de familiares, sus edades y quién te cuida. Desde allí puedes usar las acciones de afecto disponibles.")),
                Opcion(tr("Tus pertenencias (I)"),
                       lambda: usar(lambda: menus_pertenencias_infancia.abrir(s.p)),
                       ayuda=tr("Conservas tus objetos; las pertenencias para adultos siguen bloqueadas hasta los 18 años.")),
                Opcion(tr("Opciones"), lambda: self.opciones_juego(telefono),
                       ayuda=tr("Abre las opciones del juego sin abandonar el teléfono de la infancia. Al cerrar los ajustes vuelves al teléfono.")),
                Opcion(tr("Volver a tu infancia"), lambda: self.app.cerrar(telefono)),
            ]

        telefono = Menu(self.app, tr("Teléfono durante la infancia"), opciones,
                        intro=tr("Acceso a tus ajustes sin salir de la infancia. Las aplicaciones para adultos no están disponibles aquí."))
        telefono._infancia_jugador = s.j
        self.app.son("movil")
        self.app.abrir(telefono)

    def nombres(self):
        s = self.s
        if not vigente(s, self) or not NI.disponible(s):
            return

        def editar(k, campo, titulo, valor):
            def aceptar(texto):
                if not vigente(s, menu) or not NI.disponible(s):
                    return
                limpio = limpiar_nombre(texto)
                if not limpio:
                    self.app.decir(tr("Ahí solo valen letras, espacios y guiones."), True)
                    return
                if k is None:
                    i = s.datos.get("anonimos_nucleo", 0)
                    lista = s.datos.setdefault("nombres_reservados", [])
                    lista.extend([""] * (1 + i - len(lista)))
                    lista[i] = limpio
                elif not NI.cambiar(s, k, campo, limpio):
                    return
                menu.refrescar(False)
                self.app.decir(limpio, True)
            if vigente(s, menu) and NI.disponible(s):
                self.app.abrir(EntradaTexto(self.app, titulo, aceptar, inicial=valor, maximo=MAX_NOMBRE))

        def opciones():
            ops = []
            for k, rol, r in NI.fichas(s):
                for campo, etiqueta in (("nombre", tr("Nombre")), ("apellido", tr("Apellido"))):
                    if campo == "apellido" and "apellido" not in r:
                        continue
                    valor = r.get(campo, "")
                    titulo = f"{rol}. {etiqueta}. {valor}"
                    ops.append(Opcion(titulo, lambda k=k, c=campo, t=titulo, v=valor: editar(k, c, t, v)))
            i = s.datos.get("anonimos_nucleo", 0)
            lista = s.datos.get("nombres_reservados", [])
            reservado = lista[i] if i < len(lista) else ""
            proximo = tr("Reservar nombre para la próxima persona sin nombre que entre al núcleo")
            ops.append(Opcion(proximo + ". " + reservado, lambda: editar(None, None, proximo, reservado)))
            return ops

        menu = Menu(self.app, tr("Nombres a los cero años"), opciones)
        self.app.abrir(menu)

    def familia(self, origen=None):
        if vigente(self.s, origen or self):
            opciones = [Opcion(infancia_familia.resumen(self.s),
                               ayuda=tr("Lee los nombres, edades, estado de vida y pertenencias pendientes de tu familia, además de quién te cuida. Consultarlo no adelanta el reloj."))]
            opciones += infancia_familia.opciones_afecto(self.s)
            opciones.append(familia_origen.opcion_arbol(self.s.p, lambda: vigente(self.s, menu)))
            opciones.append(telepatia_nucleo.compartir_fondos(self.s.p, lambda: vigente(self.s, menu)))
            menu = Menu(self.app, tr("Tu familia y sus edades"), opciones)
            self.app.abrir(menu)

    def premios(self):
        if not vigente(self.s, self) or ciclo_vida.cuerpo(self.s.p).get("muerto"):
            return
        vales = plan_prision.canjear(self.s)
        self.app.decir(tr("Recibes {cantidad} de dinero de bolsillo.").format(cantidad=euros(vales)), True)
        self.refrescar(False)

    def velocidad(self, direccion):
        if vigente(self.s, self):
            ciclo_vida.cambiar_velocidad(self.app, direccion)

    def anio(self):
        if not vigente(self.s, self):
            return
        if self.s.p.truco("dia_marmota"):
            self.app.decir(tr("El día de la marmota mantiene la fecha y la edad. Desactívalo para crecer."), True)
            return
        self.s.programar_rutina()
        self.al_entrar()

    def pausar_avance(self):
        if not vigente(self.s, self) or not self.s.avanzando:
            return
        if self.s.datos["avance"].get("pausado"):
            if self.s.p.truco("dia_marmota"):
                self.app.decir(tr("El día de la marmota mantiene la fecha y la edad. Desactívalo para crecer."), True)
                return
            self.s.datos["avance"]["pausado"] = False
        else:
            self.s.cancelar_avance()
        self.al_entrar()

    def historia(self):
        if vigente(self.s, self) and self.s.edad >= 18:
            self.s.programar_condena()

    def guardar(self):
        from . import menus_juego
        if vigente(self.s, self):
            menus_juego.menu_guardar(self.s.p)

    def opciones_juego(self, origen=None, solo_trucos=False):
        from . import menus_juego
        if vigente(self.s, origen or self) and not ciclo_vida.cuerpo(self.s.p).get("muerto"):
            menu = menus_juego.opciones(self.app, abrir=not solo_trucos)
            if solo_trucos:
                seccion = next(o for o in menu.opciones
                               if any(getattr(h, "clave", None) == "permitir_trucos"
                                      for h in getattr(o, "hijas", ())))
                seccion.accion()

    def salir(self):
        if not vigente(self.s, self):
            return
        def confirmar():
            if vigente(self.s, m):
                self.app.volver_al_menu()
        m = Menu(self.app, tr("¿Salir al menú principal? Se perderá lo que no hayas guardado"),
                 [Opcion(tr("No, seguir jugando"), lambda: self.app.cerrar(m)),
                  Opcion(tr("Sí, salir"), confirmar,
                         ayuda=tr("Vuelve al menú principal sin guardar los cambios de esta partida."))])
        m._infancia_jugador = self._infancia_jugador
        self.app.abrir(m)
