"""Conflictos locales persistentes. La coalición se elige por asunto, nunca por credo."""
from . import choques_cabildo, predicacion, rondas_cabildo, testamento, conflictos_barrios as CB, espiritu_estado as E, posesion_estado, reloj_epocas as RE
from . import comunidades, llamadas_comunidad, refugios_epocas
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def causas(era):
    """Los expedientes de 1929 son ficción local, no una reconstrucción de procesos históricos."""
    if era == "1929":
        return (
            (tr("La puerta del sanatorio"),
             tr("El patronato retiene a vecinos por sus creencias. Una enfermera y un capellán piden que un juez revise los ingresos."),
             tr("Patronato del orden"), tr("Red de altas libres"),
             tr("El juez abre las puertas y devuelve a los vecinos la decisión sobre sus cuidados.")),
            (tr("El juicio de la curandera"),
             tr("Una acusación de brujería divide el pueblo. Dos testigos se retractan y la parroquia se divide sobre si cancelar el juicio."),
             tr("Junta de pureza"), tr("Comité de testigos"),
             tr("Los vecinos retiran los cargos y la curandera vuelve a casa.")),
            (tr("Los legajos de la Inquisición"),
             tr("Dos familias buscan sus nombres en copias de procesos de las inquisiciones española y romana. El archivo quiere mantener los expedientes sellados."),
             tr("Custodios del archivo"), tr("Círculo de memoria"),
             tr("Las familias reciben sus expedientes y deciden qué compartir.")),
        )
    return (
        (tr("Las llaves del refugio"),
         tr("El Frente del Puerto quiere reservar las camas a sus afiliados. Una cooperativa de creyentes y humanistas reclama acceso por necesidad."),
         tr("Frente del Puerto"), tr("Techo Abierto"),
         tr("Se reparten las camas por necesidad. La cooperativa publica las cuentas.")),
        (tr("La plaza y la procesión"),
         tr("La liga reclama la plaza todo el día de la fiesta. Comerciantes y varios fieles proponen compartir el espacio con la feria vecinal."),
         tr("Liga de la procesión"), tr("Feria de todos"),
         tr("La procesión sale por la mañana y la feria abre después de comer.")),
        (tr("Una voz en la radio"),
         tr("El partido gobernante intenta reservarse las emisiones. Dos rivales políticos y la radio parroquial piden un debate abierto."),
         tr("Consejo de gobierno"), tr("Onda común"),
         tr("El estudio abre sus puertas a preguntas en directo sin filtro de partido.")),
    )


def localizacion(p):
    mid = getattr(p.mundo, "localidad", None) or p.mundo.id
    return RE.epoca(p), str(mid).split("::interior::", 1)[0]


def _valido(p):
    return E.local(p) and localizacion(p)[1] in p.mapas and not p.transicion and p.cfg["politica_municipal"] == "efectos" and E.puede_actuar(p)


def _estado(p):
    d = getattr(p.j.comunidad, "cabildos", None)
    return d if isinstance(d, dict) else {}


def _lugar(p):
    return "/".join(localizacion(p))


def consultar(p):
    d = _estado(p).get(_lugar(p))
    return d if isinstance(d, dict) and d.get("v") == 1 else {}


def _marca(p):
    return RE.transcurrido(p, RE.epoca(p))


def _legado(p):
    return sum(1 for k, d in _estado(p).items() if k.startswith("1929/") and isinstance(d, dict)
               and d.get("garantias")) if RE.epoca(p) == "presente" else 0


def _nuevo(p):
    if not isinstance(p.j.comunidad.cabildos, dict):
        p.j.comunidad.cabildos = {}
    d = {"v": 1, "serie": 0, "revision": 0, "confianza": {}, "cronica": [], "proxima": 0,
         "activa": False, "garantias": False, "paz": 0, "guerras": 0}
    p.j.comunidad.cabildos[_lugar(p)] = d
    return d


def _noticia(p, d, texto):
    era, mid = RE.epoca(p), d["mapa"]
    loc = getattr(p.mapas.get(mid), "nombre", mid)
    titulo = causas(era)[d["caso"]][0]
    t = tr("{lugar}, día {dia}. {titulo}. {texto}").format(
        lugar=loc, dia=p.dia, titulo=titulo, texto=texto)
    d["cronica"].append(t)
    del d["cronica"][:-18]
    if era == "presente":
        p.po_noticia(t)
        p.pe_apuntar("asunto_municipal", texto=t, mapa=mid, donde=loc, barrio="", que="cabildo")
    return t


def _fin(p, d, resultado):
    era, mid = RE.epoca(p), d["mapa"]
    _, _, a, b, acuerdo = causas(era)[d["caso"]]
    if p.sis.cabildos.rondas.caso is d:
        p.sis.cabildos.rondas.salir()
    d["activa"] = False
    d["resultado"] = resultado
    d["proxima"] = _marca(p) + 1440
    d["revision"] += 1
    if resultado == "paz":
        d["paz"] += 1
        d["garantias"] = True
        texto = tr("Se firma la paz. {final}").format(final=acuerdo)
    elif resultado in ("a", "b"):
        texto = tr("Gana {grupo} por votación.").format(grupo=a if resultado == "a" else b)
        if resultado == "b":
            texto += " " + acuerdo
    else:
        texto = tr("Sin acuerdo. La asamblea se disuelve y la decisión queda aplazada.")
    balance = CB.cerrar(p, d, resultado)
    if balance:
        texto += " " + balance
    if era == "presente" and p.cfg["politica_municipal"] == "efectos" and p.cfg["alcaldia"] == "todo" and mid in p.alc_localidades() and p.alc_gobiernas(mid):
        p._alc_aplicar(mid, {"aprobacion": {"paz": 2, "a": 0, "b": 1}.get(resultado, -1)})
    return _noticia(p, d, texto)


def actualizar(p):
    """El reloj de la otra época y las consultas desde menús no adelantan una guerra."""
    if not E.local(p) or p.cfg["politica_municipal"] == "no" or p.transicion:
        return
    era = RE.epoca(p)
    for clave, d in list(_estado(p).items()):
        if not isinstance(d, dict) or not d.get("activa") or not clave.startswith(era + "/"):
            continue
        if d.get("mapa") not in p.mapas:
            continue
        if "barrios" not in d:
            CB.preparar(p, d)
        ahora = _marca(p)
        avance = CB.ampliar(p, d, ahora)
        if ahora >= d["vence"]:
            _fin(p, d, "aplazada")
        elif not d["guerra"] and ahora >= d["aviso"]:
            d["guerra"] = True
            d["guerras"] += 1
            d["revision"] += 1
            texto = tr("Estalla una guerra entre facciones. Los voluntarios abren un refugio. Se necesita una tregua antes de votar.")
            _noticia(p, d, " ".join(filter(None, (texto, avance))))
        elif avance:
            d["revision"] += 1
            _noticia(p, d, avance)


def ficha(p):
    d = consultar(p)
    vida = p.j.ciclo_vida
    cuerpo = vida.get("jugador") if isinstance(vida, dict) else None
    identidad = cuerpo.get("id") if isinstance(cuerpo, dict) else None
    return _lugar(p), d.get("revision", 0), p.j, identidad, posesion_estado.firma(p)


def resolver(p, sello, accion):
    if not _valido(p):
        return ""
    actualizar(p)
    if ficha(p) != sello:
        return ""
    d = consultar(p)
    ahora = _marca(p)
    era, _ = localizacion(p)
    if accion == "abrir":
        if d.get("activa") or ahora < d.get("proxima", 0):
            return ""
        d = d or _nuevo(p)
        caso = d["serie"] % len(causas(era))
        d.update(serie=d["serie"] + 1, mapa=localizacion(p)[1], caso=caso, activa=True, guerra=False, tregua=False,
                 escuchados=[], dialogo_lectura=[], revision=d["revision"] + 1, ayuda=False, aviso=ahora + 1440, vence=ahora + 4320)
        d["rondas"] = {}
        d.pop("abuso_rondas", None)
        CB.preparar(p, d)
        p.sis.cabildos.rondas.paso(d, era, 0.)
        return _noticia(p, d, causas(era)[caso][1])
    if isinstance(accion, tuple) and len(accion) == 2 and accion[0] == "ruta":
        return CB.marcar(p, d, accion[1])
    if not d.get("activa"):
        return ""
    if isinstance(accion, tuple) and len(accion) == 2 and accion[0] == "ronda":
        return p.sis.cabildos.rondas.marcar(d, era, accion[1])
    _, _, a, b, _ = causas(era)[d["caso"]]
    if accion in ("a", "b"):
        if accion in d["escuchados"]:
            return ""
        d["escuchados"].append(accion)
        d["revision"] += 1
        grupo = a if accion == "a" else b
        clave = str(d["caso"]) + accion
        d["confianza"][clave] = min(100, d["confianza"].get(clave, 0) + 1)
        return _noticia(p, d, tr("{grupo} presenta su petición. Confianza {n}.").format(grupo=grupo, n=d["confianza"][clave]))
    if accion in ("lectura_a", "lectura_b"):
        lado = accion[-1]
        if (not testamento.leido(p) or lado not in d["escuchados"]
                or lado in d.get("dialogo_lectura", ())):
            return ""
        grupo = a if lado == "a" else b
        d.setdefault("dialogo_lectura", []).append(lado)
        d["revision"] += 1
        clave = str(d["caso"]) + lado
        if d["guerra"] and not d["tregua"]:
            texto = tr("{grupo} rechaza la propuesta en pleno conflicto. Te retiras sin tomar represalias.")
        elif not d["ayuda"] and len(d["escuchados"]) < 2 and d["confianza"][clave] < 2:
            texto = tr("{grupo} prefiere no hablar de creencias. Respetas su decisión.")
        else:
            d["ayuda"] = True
            d["confianza"][clave] = min(100, d["confianza"][clave] + 1)
            texto = tr("{grupo} se suma al reparto. Cuidáis de las familias de ambos lados sin tomar represalias.")
        return _noticia(p, d, texto.format(grupo=grupo))
    if accion == "ayuda" and not d["ayuda"]:
        d["revision"] += 1
        d["ayuda"] = True
        return _noticia(p, d, tr("La red de no violencia acompaña a las familias y resguarda a los heridos."))
    if accion == "tregua" and d["guerra"] and d["ayuda"] and not d["tregua"]:
        d["tregua"] = True
        d["revision"] += 1
        d["vence"] += 1440
        return _noticia(p, d, tr("Ambas partes acuerdan una tregua. Hay un día más para negociar."))
    if accion == "salir":
        return _fin(p, d, "aplazada")
    if accion == "pacto" and CB.permitido(p) and CB.puede_pactar(p, d):
        d["pacto"] = True
        d["tregua"] = bool(d["guerra"])
        d["pactos"] = d.get("pactos", 0) + 1
        return _fin(p, d, "paz")
    if d["guerra"] and not d["tregua"]:
        return ""
    if accion == "paz" and len(d["escuchados"]) == 2 and (d["ayuda"] or _legado(p)):
        return _fin(p, d, "paz")
    if accion in ("voto_a", "voto_b") and accion[-1] in d["escuchados"]:
        return _fin(p, d, accion[-1])
    return ""


@registrar
class Cabildos(Subsistema):
    nombre = "cabildos"

    def conectar(self, eventos):
        self.rondas = rondas_cabildo.Rondas(self.p)
        self.avisos_actos = {}
        self.llamada = llamadas_comunidad.Llamada(self.p)
        self.llamada.conectar(eventos)
        eventos.escuchar("tiempo", self._calle)
        eventos.escuchar("antes_cambiar_mapa", self.rondas.salir)
        eventos.escuchar("antes_cambiar_vista_actor", self.rondas.salir)
        eventos.escuchar("antes_guardar", self.rondas._bajas)
        eventos.escuchar("dia_nuevo", self._dia)
        eventos.escuchar("hora", self._hora)
        eventos.escuchar("pasar_horas", self._salto)
        eventos.escuchar("entra_lugar", self._llegada)

    def _calle(self, minutos, dt):
        if self.llamada.canal is not None and not self.llamada.vigente():
            self.llamada.parar()
        if dt > 0 and (self.rondas.caso or _estado(self.p) or predicacion.activa(self.p)):
            self.rondas.paso(self.rondas.exterior(consultar(self.p)), RE.epoca(self.p), dt)

    def _hora(self, hora):
        p = self.p
        if p.cfg["vida_comunidades"] and hora == int(p.reloj // 60) and E.local(p):
            comunidades.anunciar(self, p.lugar_cercano(12))
        if _estado(self.p):
            actualizar(self.p)
            refugios_epocas.ronda(p, consultar(p), hora, _noticia)

    def amparar(self, tipo, copia):
        p = self.p
        d = consultar(p)
        if not d.get("activa") or RE.epoca(p) != "1929":
            return
        r = d.get("rondas", {}).get(tipo)
        if not r or r["final"]:
            return
        if copia:
            d["archivo_abierto"] = True
        d["ayuda"] = True
        r.update(final="refugio", busca=0.)
        d["revision"] += 1
        self.rondas.retirar(tipo)
        _noticia(p, d, tr("Las familias han conseguido la libertad de una persona retenida. La patrulla se retira."))

    def _salto(self, horas, dormir=False):
        if _estado(self.p):
            actualizar(self.p)

    def _llegada(self, lugar, tipo):
        p = self.p
        if p.cfg["vida_comunidades"]:
            comunidades.anunciar(self, p.lugares.get(lugar))
        if not _estado(p) or not CB.permitido(p):
            return
        d = consultar(p)
        if not d.get("barrios") or not CB._vigente(p, d):
            return
        for i, b, l, nombre in CB.puestos(p, d):
            if l.id == lugar and CB._participan(d, i, b):
                p.decir(tr("Puesto vecinal en {lugar}. Pulsa Intro en la puerta para consultar los turnos.").format(lugar=l.nombre))
                return

    def opciones_lugar(self, l, m):
        return CB.opciones_lugar(self.p, l, m, consultar, ficha, _noticia, actualizar)

    def _dia(self, dia):
        if _estado(self.p):
            actualizar(self.p)


def _horas(minutos):
    return max(0, int((minutos + 59.9999) // 60))


def menu(p):
    actualizar(p)
    contexto = (_lugar(p), p.j)

    def vigente():
        return (E.local(p) and contexto == (_lugar(p), p.j) and p.app.pila and p.app.pila[-1] is m)

    def opciones():
        era, mid = localizacion(p)
        sello = ficha(p)
        def fila(texto, accion, ayuda):
            def hacer():
                if not vigente():
                    return
                resultado = resolver(p, sello, accion)
                m.refrescar(False)
                if resultado:
                    p.app.decir(resultado, True)
                else:
                    p.app.son("error")
                    p.app.decir(tr("La situación ha cambiado. Vuelve a consultar la asamblea."), True)
            return Opcion(texto, hacer, ayuda=ayuda)

        d = consultar(p)
        actual = _marca(p)
        filas = []
        if d.get("activa"):
            titulo, historia, a, b, _ = causas(era)[d["caso"]]
            estado = tr("tregua") if d["tregua"] else tr("guerra de facciones") if d["guerra"] else tr("petición")
            filas.append(Opcion(tr("{titulo}. Hay {estado}. Quedan {h} horas. {historia}").format(
                titulo=titulo, estado=estado, h=_horas(d["vence"] - actual), historia=historia), ayuda=tr("Escucha a los grupos antes de decidir. El plazo sigue corriendo.")))
            if _valido(p):
                libre = not d["guerra"] or d["tregua"]
                filas.extend(p.sis.cabildos.rondas.rutas(d, era, fila))
                for clave, grupo in (("a", a), ("b", b)):
                    if clave not in d["escuchados"]:
                        filas.append(fila(tr("Escuchar a {grupo}").format(grupo=grupo), clave,
                                          tr("Oír su petición mejora la confianza y no compromete tu voto.")))
                    elif libre:
                        filas.append(fila(tr("Respaldar a {grupo}").format(grupo=grupo), "voto_" + clave,
                                          tr("Tu apoyo decide la votación y cierra este asunto.")))
                    if (testamento.leido(p) and clave in d["escuchados"]
                            and clave not in d.get("dialogo_lectura", ())):
                        filas.append(fila(tr("Compartir El Testamento de la Verdad con {grupo}").format(grupo=grupo),
                                          "lectura_" + clave,
                                          tr("Propón ayudar sin tomar represalias. El grupo puede aceptar o negarse. Solo puedes proponérselo una vez en esta asamblea.")))
                if not d["ayuda"]:
                    filas.append(fila(tr("Ayudar sin represalias"), "ayuda",
                                      tr("Acompaña a las familias de ambos lados. Abre la vía de la mediación.")))
                if not libre and d["ayuda"]:
                    filas.append(fila(tr("Negociar una tregua"), "tregua",
                                      tr("Permite volver a votar y da un día más de plazo.")))
                if libre and len(d["escuchados"]) == 2 and (d["ayuda"] or _legado(p)):
                    filas.append(fila(tr("Mediar y firmar la paz"), "paz",
                                      tr("Un acuerdo histórico deja una red de ayuda para el presente.")))
                if CB.permitido(p) and CB.puede_pactar(p, d):
                    filas.append(fila(tr("Firmar el pacto entre barrios"), "pacto",
                                      tr("Ambas delegaciones acuerdan el alto el fuego y abren todas las mesas durante un día.")))
                filas.append(fila(tr("Declinar y aplazar el asunto"), "salir",
                                  tr("La asamblea termina sin decisión. Puedes salir con Escape sin aplazarla.")))
        elif _valido(p):
            if actual < d.get("proxima", 0):
                filas.append(Opcion(tr("Próxima reunión dentro de {n} horas.").format(n=_horas(d["proxima"] - actual)), ayuda=tr("Vuelve al terminar la espera para conocer la próxima petición.")))
            else:
                titulo = causas(era)[d.get("serie", 0) % len(causas(era))][0]
                filas.append(fila(tr("Abrir asamblea. {titulo}").format(titulo=titulo), "abrir",
                                  tr("Dispones de un día para evitar una guerra de facciones y de tres para resolver el asunto. Escucha a ambos y ayuda a las familias para mediar.")))
        else:
            filas.append(Opcion(tr("Solo lectura. Para intervenir necesitas poder actuar y tener la política municipal con efectos."), ayuda=tr("Puedes consultar las decisiones aunque no puedas intervenir.")))
        if E.local(p):
            filas.append(choques_cabildo.opcion(p))
            filas.append(predicacion.ajuste(p, vigente))
            if not d.get("activa") and predicacion.permitida(p):
                rondas = p.sis.cabildos.rondas
                def localizar(texto, accion, ayuda):
                    def elegir():
                        if not vigente() or sello != ficha(p) or consultar(p).get("activa") or not predicacion.permitida(p):
                            return
                        mensaje = rondas.marcar(rondas.exterior(consultar(p)), era, accion[1])
                        if mensaje:
                            p.decir(mensaje, True)
                    return Opcion(texto, elegir, ayuda=ayuda)
                filas.extend(rondas.rutas(rondas.exterior(d), era, localizar))
        filas.extend(CB.rutas(p, d, fila, _valido(p)))
        if d.get("pactos"):
            filas.append(Opcion(tr("Pactos entre barrios, {n}.").format(n=d["pactos"]),
                                ayuda=tr("Acuerdos firmados tras un reparto y una audiencia en barrios distintos de esta localidad.")))
        if _legado(p):
            filas.append(Opcion(tr("La red solidaria de 1929 sigue activa. Puedes mediar tras escuchar a ambos grupos."), ayuda=tr("Escucha a los dos grupos para poder mediar en el conflicto.")))
        filas.append(Opcion(tr("Acuerdos de paz, {paz}. Guerras, {n}.").format(paz=d.get("paz", 0), n=d.get("guerras", 0)), ayuda=tr("Consulta el balance de los acuerdos y conflictos de esta época.")))
        filas.extend(Opcion(t, ayuda=tr("Entrada de la crónica. Usa las flechas para recorrer las noticias.")) for t in reversed(d.get("cronica", [])))
        return filas

    m = Menu(p.app, tr("Asamblea y crónica local"), opciones, espiritu=E.observador(p))
    p.app.abrir(m)
    return m
