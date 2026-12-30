"""Consulta de sucesos ya registrados y salida familiar durante la infancia."""
from . import ciclo_vida as C, infancia_diario, infancia_familia as F, paseo_familia
from .i18n import tr
from .menus import Menu, Opcion


def noticias(s):
    """La consulta no genera otro periódico ni consume días, dinero o premios."""
    p = s.p
    filas = []
    textos = {
        "consulta": tr("{nombre} recibió atención médica y se recuperó."),
        "menor": tr("Recibiste atención médica y te recuperaste."),
        "brote": tr("Se ha declarado un brote de fiebre brava."),
        "fin_brote": tr("Ha terminado el brote de fiebre brava."),
        "baja": tr("Ha fallecido {nombre}."),
        "visita": tr("Salida familiar a {nombre}."),
    }

    def poner(dia, texto):
        if type(dia) is int and 0 <= dia <= p.dia and isinstance(texto, str) and texto.strip():
            filas.append((dia, texto.strip()))

    cuenta = s.j.mundo_cuenta
    diario = cuenta.get("diario") or {}
    for titulares in diario.get("secciones", {}).values():
        if isinstance(titulares, list):
            for texto in titulares:
                poner(diario.get("dia"), texto)
    for fuente in (cuenta.get("cronica", []), s.j.trucos.get("noticias", [])):
        for dato in fuente:
            if isinstance(dato, dict):
                poner(dato.get("dia"), dato.get("texto"))
    nombres = {a["id"]: a["texto"] if a["id"] == "charla_recreo" else a["nombre"]
               for a in p.datos.get("infancia_actividades", [])}
    for a in infancia_diario.entradas(s.datos, C.cuerpo(p)["id"])[-16:]:
        nombre = nombres.get(a.get("actividad"))
        if nombre:
            poner(a.get("ultima", {}).get("dia"), tr("Actividad familiar o escolar: {nombre}.").format(nombre=tr(nombre)))
    for dato in s.datos.get("sucesos_familia", []):
        if isinstance(dato, dict) and dato.get("clase") in textos:
            poner(dato.get("dia"), textos[dato["clase"]].format(nombre=dato.get("nombre", "")))
    orden = sorted(dict.fromkeys(reversed(filas)), key=lambda v: -v[0])
    return [tr("Día {dia}. {texto}").format(dia=dia, texto=texto) for dia, texto in orden[:80]]


def opciones(s, menu):
    p, app, j, d = s.p, s.p.app, s.j, s.datos

    def actual(pantalla):
        return (app.partida is p and p.j is j and s.datos is d and s.activa()
                and app.pila and app.pila[-1] is pantalla and menu in app.pila)

    def leer():
        if not actual(menu):
            return
        items = noticias(s) or [tr("Aún no hay noticias guardadas.")]
        ops = [Opcion(t, lambda t=t: app.decir(t, True), ayuda=tr("Intro vuelve a leer esta noticia.")) for t in items]
        app.abrir(Menu(app, tr("Noticias y actualidad"), ops))

    def elegir():
        if not actual(menu) or not paseo_familia.disponible(s):
            return

        def salir(r):
            if actual(selector) and paseo_familia.disponible(s, r):
                app.cerrar(selector)
                if actual(menu) and paseo_familia.disponible(s, r):
                    app.abrir(paseo_familia.Paseo(s, r))

        ops = [Opcion(F._nombre(r), lambda r=r: salir(r),
                      ayuda=tr("Recorre las calles con esta persona. Escape vuelve a la infancia."))
               for r in F._registros(s) if paseo_familia.disponible(s, r)]
        if not ops:
            return app.decir(tr("No hay familiares disponibles para salir."), True)
        selector = Menu(app, tr("Elige a la persona que saldrá"), ops)
        app.abrir(selector)

    ops = [Opcion(tr("Noticias y actualidad"), leer,
                  ayuda=tr("Revisa las noticias de la ciudad, la escuela y tu familia. La familia recibe atención médica automática durante la infancia."))]
    if paseo_familia.disponible(s):
        ops.append(Opcion(tr("Explorar con un progenitor o con quien te cuida"), elegir,
                          ayuda=tr("Camina por la ciudad con una persona adulta hasta que cumplas dieciocho años. Tu personaje se queda en casa.")))
    return ops
