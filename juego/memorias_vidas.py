"""Lectura del legado del alma sin cambiar de época, repetir una escena ni otorgar recompensas."""
from . import ciclo_vida as C, corona, cronicas_mundo, diario_guerra, espiritu_estado as E, senderos, trayectoria
from .i18n import tr
from .menus import Menu, Opcion


def recuerda(p):
    return bool(E.datos(p).get("revelada") or p.truco("legado_epocas"))


def _persona(d):
    return (d.get("nombre", "") + " " + d.get("apellido", "")).strip()


def _linea(linea):
    for clave, perfil in linea.get("perfiles", {}).items():
        titulo = tr("El presente") if clave == "presente" else tr("1929")
        yield titulo + ". " + _persona(perfil)
    viaje = linea.get("titanic")
    if viaje:
        barco = tr("RMS Titanic, 1912") + ". "
        if viaje.get("salvado"):
            barco += tr("Salvaste el barco.")
        elif viaje.get("terminada"):
            barco += tr("La travesía ha terminado.")
        else:
            barco += tr("La travesía continúa.")
        if viaje.get("mando"):
            barco += " " + tr("Estuviste al mando.")
        yield barco
        if viaje.get("trayectoria"):
            yield trayectoria.balance(viaje["trayectoria"])
    for anio, d in sorted(linea.get("guerras", {}).items()):
        if d.get("rol"):
            yield tr("{anio}. {rol}. Comidas en casa: {casa}. Comidas compartidas: {vecinos}.").format(
                anio=anio, rol=diario_guerra._nombre(d["rol"]), casa=d.get("casa", 0),
                vecinos=d.get("vecinos", 0)) + (" " + tr("Servicio cumplido.") if d.get("cumplido") else "")


def _relatos(p):
    alma, mundo = E.datos(p), p.j.comunidad.bienestar
    yield tr("Vida actual: {epoca}. Nombre: {nombre}. Edad: {edad}.").format(
        epoca=tr("1929") if getattr(p.mundo, "epoca", None) == 1929 else tr("el presente"),
        nombre=(p.j.nombre + " " + p.j.apellido).strip(), edad=int(C.edad(p)))
    cuerpos = {C.cuerpo(p)["id"]: C.cuerpo(p)}
    for ident, vida in alma.get("vidas", {}).items():
        cuerpos.setdefault(ident, vida.get("cuerpo", {}))
        if ident != C.cuerpo(p)["id"]:
            yield tr("{nombre}. Día {dia}. Entradas escolares: {n}.").format(
                nombre=_persona(vida), dia=vida.get("dia", 0), n=len(vida.get("expediente", {}).get("filas", ())))
    for linea in alma.get("eras", {}).get("lineas", {}).values():
        yield from _linea(linea)
        for ficha in linea.get("perfiles", {}).values():
            c = ficha.get("ciclo_vida", {}).get("jugador", {})
            if c.get("id"):
                cuerpos.setdefault(c["id"], c)
    lugares = {k for c in cuerpos.values() for k in c.get("senderos", {})}
    for camino, ficha in senderos.paisajes(p):
        if ficha["id"] in lugares:
            yield camino[1] + ". " + camino[2]
    for f in cronicas_mundo.rutas(p):
        d = mundo.get("viajes", {}).get(str(f["anio"]), {})
        if not d.get("paso"):
            continue
        titulo = tr(f["nombre"]) + ". " + tr("Pasajes completados: {n} de 3.").format(n=d["paso"])
        if d.get("roma") == "acuerdo":
            titulo += " " + tr("Roma está bajo tu mando por acuerdo de los barrios.")
        elif d.get("roma") == "conquista":
            titulo += " " + tr("Has conquistado Roma. La guarnición te entrega las puertas.")
        yield titulo
        if d.get("gobierno") == "repartir":
            yield tr("Los barrios abren comedores y acogen a las familias desplazadas.")
        elif d.get("gobierno") == "invierno":
            yield tr("Los graneros guardan trigo para el invierno. Los panaderos piden una nueva asamblea.")
        for nombre, relato in zip(f["paradas"][:d["paso"]], f["relatos"]):
            yield tr(nombre) + ". " + tr(relato)
    if mundo.get("corona", {}).get("rol"):
        r = mundo["corona"]
        yield tr("Victoria y la unión") + ". " + corona.resultado(r)
        for f in r["paises"].values():
            yield tr(f["nombre"]) + ". " + corona.estado_pais(f)
    for anio, casos in sorted(mundo.get("refugios", {}).items()):
        altas = sum(1 for k in casos if k.endswith("_alta") and casos[k])
        voces = sum(1 for k in casos if k.endswith("_voz") and casos[k])
        if altas or voces:
            yield tr("{anio}. Testimonios escuchados: {voces}. Personas liberadas: {altas}.").format(
                anio=anio, voces=voces, altas=altas)


def opciones(p, vigente):
    if not recuerda(p):
        return []
    titulo = tr("Recuerdos de todas las vidas")

    def abrir():
        if vigente() and recuerda(p):
            p.app.abrir(Menu(p.app, titulo, [Opcion(texto) for texto in _relatos(p)], espiritu=True))

    return [Opcion(titulo, abrir, ayuda=tr("Consulta las vidas, viajes y decisiones que recuerda tu espíritu."))]
