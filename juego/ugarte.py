"""El pagaré y la llegada a New Calder, sin tocar las misiones compartidas."""
from . import espiritu_estado as E, vidas_epocas as V
from .i18n import tr


def linea(p, presente=False):
    if not getattr(getattr(p, "j", None), "comunidad", None) or not E.local(p):
        return None
    l = V.actual(p)
    if not l or presente:
        return l
    if V.consultar(p).get("actual", {}).get("epoca") != V.PASADO:
        return None
    ident = p.j.comunidad.ciclo_vida["jugador"]["id"]
    if l.get("titanic", {}).get("cuerpo", ident) == ident:
        return l


def anios(l):
    return len(l.get("titanic", {}).get("trayectoria", {}).get("prensa", []))


def resumen(p, m, texto):
    if not m or m.get("id") != "nc01" or texto != m.get("resumen"):
        return texto
    l = linea(p, presente=True)
    if not l or not anios(l):
        return texto
    return tr("Al mando del Ciudad de Brava, llevas tu flota a New Calder. Remedios te espera. A Chema le han robado la maleta.") if anios(l) == 16 else tr("Llegas a New Calder con Chema Lago. Remedios ha leído tus hazañas en la prensa. Chema necesita ayuda para recuperar su maleta.")


def _prestamo(p, l, importe):
    nota = l.get("pagare_ugarte")
    if nota:
        return nota["prestamo"]
    # Antes de la travesía, todas las partidas que completaron esta misión recibieron el anticipo.
    if "nc01" in p.completadas and "nc01" not in p.saltadas:
        return True
    return not anios(l) and p.j.dinero + p.j.banco < importe


def _nota(importe, prestamo):
    return {"importe": importe, "prestamo": prestamo, "confianza": 0, "pagado": False}


def entregar(p, ms, paso):
    """Sólo el último paso del encargo de la maleta es un anticipo. El premio va aparte."""
    if ms["def"].get("id") != "nc01" or ms["paso"] != 7:
        return False
    l = linea(p)
    if not l:
        return False
    if ms.get("repeticion") or "pagare_ugarte" in l or "nc01" in p.completadas:
        return True
    importe = paso["dinero"]
    prestamo = _prestamo(p, l, importe)
    l["pagare_ugarte"] = _nota(importe, prestamo)
    return not prestamo


def recuperar(p, l):
    """Un guardado de antes del pagaré activo ya tiene el dinero. No volver a entregarlo."""
    if "pagare_ugarte" not in l and "nc01" in p.completadas and "nc01" not in p.saltadas:
        m = next((m for m in p.datos["misiones"] if m["id"] == "nc01"), None)
        if m and len(m["pasos"]) > 7 and m["pasos"][7].get("dinero", 0) > 0:
            l["pagare_ugarte"] = _nota(m["pasos"][7]["dinero"], True)
    return l.get("pagare_ugarte")


def aviso_encarna(p):
    """En la notaría aún puede no haberse creado la primera vida del diario."""
    if not E.local(p) or V.epoca(p) != V.PRESENTE:
        return None
    if p.j.genero == "h":
        return tr("Tu abuelo te dejó el anillo. Cuando termines aquí, busca el anillo rúnico del tiempo en el móvil.")
    return tr("Tu abuela te dejó el anillo. Cuando termines aquí, busca el anillo rúnico del tiempo en el móvil.")


def _huella_anillo(k):
    return {
        1: tr("En el mantel de aquella mesa bordaron las tres runas del anillo."),
        2: tr("Hay una huella de lacre junto a la firma. Se ven las tres runas del anillo."),
        3: tr("La agente dibujó su anillo en el margen. Hasta puso la hora."),
        4: tr("En el sobre están las tres runas del anillo, cosidas con hilo de remendar redes."),
        5: tr("La familia Lago guardó hasta la cajita del anillo. Aún huele a sal."),
        6: tr("En la última página solo hay tres signos. Son las runas del anillo."),
    }[k]


def cambios(p, m, k):
    ident = m.get("id")
    if ident == "nc00" and k == 4:
        return {2: tr("Un mechero de plata con una V grabada. Y un anillo con tres runas y un reloj diminuto."),
                3: tr("¡Mira! Al acercar el anillo al diario, las agujas giran hacia atrás."),
                4: tr("Una llave sin puerta y un reloj que anda al revés. ¿Qué hora será dentro de ese diario?")}
    if ident not in ("nc01", "nc02", "ncf1", "ncf5", "ncf6", "nce1"):
        return {}
    l = linea(p, presente=ident == "nce1")
    if not l and ident != "nce1":
        return {}
    l = l or {}
    n = anios(l)
    nota = l.get("pagare_ugarte", {})
    pagado, recuerdo = nota.get("pagado"), nota.get("prestamo") is False
    if ident == "nc01":
        if k == 0 and n == 16:
            return {0: tr("Septiembre de 1929. Das la última orden desde el puente del Ciudad de Brava. Uno a uno, los barcos que te han seguido hacen sonar sus sirenas."), 1: tr("Chema Lago te acompaña por la pasarela. Entre la gente que aclama a tu tripulación, una mujer de luto levanta un paraguas."), 2: tr("¡Por fin! Soy Remedios Ugarte. Guardé la primera noticia que publicaron de ti. Ahora tendría que comprar otro baúl para guardarlas todas.")}
        if k == 0 and n:
            return {0: tr("Septiembre de 1929. En el muelle venden el Sentinel. Reconoces tu nombre en un recorte junto al quiosco."), 2: tr("Soy Remedios Ugarte. Te reconocí por la foto del periódico. ¿Y quién es el muchacho que viene contigo?")}
        if k == 6 and len(m["pasos"]) > 7 and (importe := m["pasos"][7].get("dinero")):
            if not _prestamo(p, l, importe):
                return {2: tr("Tenía preparados unos billetes para ti. Por lo que veo, puedes pagarte la cama y la comida."), 3: tr("Qué raro. En mi libro figura un pagaré a tu nombre, de mi puño y letra. Y hoy no te he prestado nada."), 4: tr("En otra vida quizá me hiciste ese favor. Guarda el papel, Remedios."), 5: tr("No te cobraré una deuda que no tienes. Mañana te cuento quién manda aquí y por qué nadie bebe agua.")}
    if ident == "nc02" and k == 0 and pagado:
        return {0: tr("Cuando pagaste antes de que se secara la tinta, supe que podía confiar en ti. Mandan tres familias, los Varrone, los Scarano y los Kinnane.") if nota["inmediato"] else tr("Cumpliste tu palabra. Te diré quién manda aquí. Son los Varrone, los Scarano y los Kinnane.")}
    if ident == "ncf1" and k == 5 and n:
        return {1: tr("Primero ganaste la confianza del puerto. Ahora tres familias te piden la venia. Y Chema sigue sin callarse.")}
    if ident == "ncf5" and k == 7 and n:
        return {1: tr("Te vi llegar entre sirenas y ahora te despido con una tartera. Saluda a mi hermana, si sigue viva.")}
    if ident == "ncf6" and k == 8 and (pagado or recuerdo):
        return {1: tr("Esta llave es tuya. Lo que guarda se queda entre tú y yo.")}
    if ident == "nce1":
        if 1 <= k <= 6:
            texto = _huella_anillo(k)
            if pagado:
                texto += " " + tr("Remedios escribió que siempre cumplías tu palabra.")
            elif recuerdo:
                texto += " " + tr("Remedios reconoció el anillo antes de conocerte.")
            return {2: texto}
        if k == 8:
            fin = {1: tr("Cierras el diario. El reloj del anillo da una última vuelta y vuelve a marcar la hora del puerto.")}
            if n:
                fin[0] = tr("Brindemos por quien llevó el timón del Ciudad de Brava y por toda la gente que siguió su estela.") if n == 16 else tr("Brindemos por las historias que llegaron al puerto antes que el barco.")
            return fin
    return {}
