"""Programa diario voluntario. Los horarios de la ficción siguen el reloj de cada ciudad."""
from . import comunidades_datos as CD, encuentros, epocas, iglesias, reloj_epocas
from .i18n import tr


def actos(p, grupo, l):
    """Hora de comienzo, nombre y escena. Los textos se traducen al consultar, no al importar."""
    dia = encuentros.dia_semana(p)
    tipo = grupo["id"]
    if tipo == "musulmana":
        yield 5, tr("Fajr"), tr("Antes del amanecer, las primeras filas se forman en silencio para la oración.")
        if dia == 4:
            yield 13, tr("Yumu'a, oración del viernes"), tr("El sermón del viernes trata del cuidado de los vecinos. Después llega la oración en común.")
        else:
            yield 13, tr("Dhuhr"), tr("Al mediodía, los fieles dejan sus tareas y se alinean para rezar.")
        yield 16, tr("Asr"), tr("Las sombras se alargan en el patio mientras el imán dirige la oración de la tarde.")
        yield 18, tr("Maghrib"), tr("Al caer el sol, la voz del imán llena la sala y los vecinos rezan juntos.")
        yield 20, tr("Isha"), tr("Tras la oración de la noche, los vecinos se despiden con un saludo de paz.")
    elif tipo == "judia":
        if dia == 5:
            yield 7, tr("Shajarit de Shabat"), tr("La comunidad se reúne para la oración de Shabat y la lectura de la Torá.")
        else:
            yield 7, tr("Shajarit"), tr("Entre el pasar de las páginas, las voces se unen en la oración de la mañana.")
        yield 15, tr("Minjá"), tr("La comunidad se pone de pie para la oración silenciosa de la tarde.")
        if dia == 4:
            yield 19, tr("Kabalat Shabat y Arvit"), tr("Las familias reciben el Shabat con salmos y continúan con la oración de la noche.")
        elif dia == 5:
            yield 19, tr("Arvit y Havdalá"), tr("Tras la oración, el aroma de las especias y una vela trenzada señalan el final del Shabat.")
        else:
            yield 19, tr("Arvit"), tr("El lector guía a la comunidad en la recitación nocturna del Shemá.")
    elif tipo == "cristiana":
        # En San Isidro puede haber misa a las once. Respetar también la misa de fiesta.
        hora = 10 if 660 in p.igl_misas_de(iglesias.templo(l)) else 11
        yield hora, tr("Salmos de la mañana"), tr("Desde los dos lados de la nave, los vecinos se alternan para recitar los salmos.")
        yield 15, tr("Oración por los enfermos"), tr("Se leen las peticiones de las familias y se guarda un momento de silencio.")
        yield 18, tr("Vísperas"), tr("La comunidad canta un himno y da gracias por el día que termina.")
    elif tipo == "hindu":
        yield 6, tr("Puja de la mañana"), tr("Suena una campana y se ofrecen flores frescas en el santuario.")
        yield 12, tr("Ofrenda de mediodía"), tr("Tras la ofrenda, los voluntarios reparten el prasada entre los presentes.")
        yield 18, tr("Arati de la tarde"), tr("Las lámparas trazan círculos mientras las voces acompañan a las campanas.")
    elif tipo == "budista":
        yield 6, tr("Meditación de la respiración"), tr("Tras el toque de la campana, el grupo dirige su atención a la respiración.")
        yield 12, tr("Meditación de bondad amorosa"), tr("La guía invita a desear bienestar a uno mismo y a todos los seres.")
        yield 18, tr("Recitación al anochecer"), tr("El canto del grupo se apaga poco a poco y la sala queda en silencio.")
    elif tipo == "humanista":
        yield 10, tr("Círculo de reflexión ética"), tr("Los vecinos debaten cómo resolver un desacuerdo sin dejar a nadie fuera.")
        yield 16, tr("Turno de ayuda mutua"), tr("Los voluntarios repasan las peticiones de ayuda y se reparten las visitas.")
    elif tipo == "cultural":
        yield 11, tr("Lectura en voz alta"), tr("Los lectores se turnan para poner voz a un relato del barrio.")
        yield 17, tr("Taller de historia oral"), tr("Los vecinos comparan recuerdos y anotan los antiguos nombres de las calles.")


def sedes(p):
    clave = "pasado" if reloj_epocas.epoca(p) == "1929" else "presente"
    for grupo in CD.fichas(p.datos):
        l = p.lugares.get(grupo[clave])
        if l is None or not epocas.de_aqui(p, l):
            continue
        if grupo["id"] == "cristiana":
            if not iglesias.es_templo(p, l):
                continue
        elif l.get("sede_comunitaria") != grupo["id"]:
            continue
        yield grupo, l


def grupo_de(p, l):
    if l is None or not epocas.de_aqui(p, l):
        return None
    if iglesias.es_templo(p, l):
        return next((f for f in CD.fichas(p.datos) if f["id"] == "cristiana"), None)
    if l.get("sede_comunitaria"):
        return next((f for f, sede in sedes(p) if sede is l), None)


def en_sesion(p, grupo, l):
    return next((nombre for h, nombre, _ in actos(p, grupo, l) if 0 <= p.reloj - h * 60 < 30), None)


def en_curso(p, l):
    if not (l.get("sede_comunitaria") or iglesias.templo(l)):
        return False
    grupo = grupo_de(p, l)
    return bool(grupo and en_sesion(p, grupo, l) and (not iglesias.templo(l) or p.igl_abierta(iglesias.templo(l))))
