"""Lo que se puede hacer con el servidor en marcha, una sola vez para todos los sitios desde los que se administra.

El panel de Windows con el servidor en este equipo, el mismo panel conectado a un servidor de otro equipo y la página web
llaman a ``ejecutar(srv, nombre, datos, quien)``. Cada acción dice qué datos admite y cuánto permiso pide; aquí se
comprueba lo que llega y se hace con las funciones del servidor de siempre: las órdenes de la consola (nucleo.py), los
ajustes (ajustes.py), la calle (social.py) y las copias (copias.py).

Una acción devuelve un diccionario con «texto», lo que se le dice a quien la ha pedido, y «datos», si los hay. Si no se
puede hacer, ``ErrorAccion`` con la explicación. Las que cambian algo quedan en la auditoría, sin claves.

Solo la biblioteca de serie.
"""
import os
import time

from . import copias, opciones
from .idioma import tr

VER, MODERAR, TODO = "ver", "moderar", "todo"
NIVELES = (VER, MODERAR, TODO)
ACCIONES = {}                     # nombre -> (nivel, función, {campo: (tipo, tope)})
OBLIGADO = object()


class ErrorAccion(Exception):
    """No se puede hacer lo pedido: el mensaje es para quien lo pide."""

    def __init__(self, texto, codigo="no_vale"):
        super().__init__(texto)
        self.codigo = codigo


def accion(nombre, nivel, **campos):
    """Apunta una función como acción. Cada campo es (tipo, límite) si hace falta, o (tipo, límite, valor si falta)."""
    def poner(f):
        ACCIONES[nombre] = (nivel, f, campos)
        return f
    return poner


def _campo(nombre, forma, datos):
    tipo, limite = forma[0], forma[1]
    if nombre not in datos or datos[nombre] is None:
        if len(forma) < 3:
            raise ErrorAccion(tr("Falta un dato: %s.") % nombre)
        return forma[2]
    v = datos[nombre]
    if tipo is str:
        if not isinstance(v, str):
            raise ErrorAccion(tr("El dato %s tiene que ser un texto.") % nombre)
        v = " ".join("".join(c if c.isprintable() else " " for c in v).split())
        if len(v) > limite:
            raise ErrorAccion(tr("El dato %s es demasiado largo: como mucho, %d letras.") % (nombre, limite))
        if not v and len(forma) < 3:
            raise ErrorAccion(tr("Falta un dato: %s.") % nombre)
        return v
    if tipo is int:
        if isinstance(v, bool) or not isinstance(v, int) or not limite[0] <= v <= limite[1]:
            raise ErrorAccion(tr("El dato %s tiene que ser un número entero entre %d y %d.") % (nombre, limite[0], limite[1]))
        return v
    if not isinstance(v, tipo) or (limite is not None and len(v) > limite):
        raise ErrorAccion(tr("El dato %s no vale.") % nombre)
    return v


def permite(nivel, permiso):
    """¿Llega este permiso (ver, moderar o todo) para una acción de ese nivel?"""
    return NIVELES.index(nivel) <= NIVELES.index(permiso if permiso in NIVELES else VER)


def ejecutar(srv, nombre, datos=None, quien="consola", permiso=TODO):
    """Hace una acción. Se llama siempre dentro del hilo del servidor."""
    if not isinstance(nombre, str) or nombre not in ACCIONES:
        raise ErrorAccion(tr("Este servidor no conoce esa acción."), "desconocida")
    nivel, funcion, campos = ACCIONES[nombre]
    if not permite(nivel, permiso):
        raise ErrorAccion(tr("La administración remota de este servidor no permite hacer eso: lo decide la opción remota_permisos."), "permiso")
    datos = {} if datos is None else datos
    if not isinstance(datos, dict) or any(k not in campos for k in datos):
        raise ErrorAccion(tr("Los datos de la acción no valen."))
    limpios = {k: _campo(k, forma, datos) for k, forma in campos.items()}
    r = funcion(srv, quien, **limpios)
    return r if isinstance(r, dict) else {"texto": str(r)}


# ------------------------------------------------------------------ mirar
@accion("estado", VER, registro_desde=(int, (-1, 2 ** 53), -1))
def _estado(srv, quien, registro_desde):
    """El resumen del servidor y, si se piden, las líneas nuevas del registro."""
    foto = dict(srv.resumen(), ahora=time.time(), mensaje_dia=srv.cfg["mensaje_dia"])
    if registro_desde >= 0:
        foto["registro_n"], foto["registro"] = srv.registro_desde(registro_desde)
    return {"texto": "", "datos": foto}


@accion("listas", VER)
def _listas(srv, quien):
    return {"texto": "", "datos": {"cuentas": srv.lista_cuentas(), "invitaciones": srv.lista_invitaciones()}}


@accion("calle", VER)
def _calle(srv, quien):
    return {"texto": "", "datos": srv.social_panel()}


@accion("auditoria", TODO, cuantas=(int, (1, 1000), 200))
def _auditoria(srv, quien, cuantas):
    return {"texto": "", "datos": srv.auditoria_ultimas(cuantas)}


@accion("ordenes", TODO)
def _ordenes(srv, quien):
    return {"texto": "", "datos": [[srv.orden_dicha(o), que] for o, que in srv.AYUDA_ORDENES]}


# ------------------------------------------------------------------ jugadores y cuentas
def _nombre(srv, cuenta):
    """El nombre de una cuenta por su número: así una orden no se puede confundir con otro nombre parecido."""
    fila = srv.alm.cuenta(cuenta)
    if fila is None:
        raise ErrorAccion(tr("Esa cuenta ya no existe."))
    return fila["nombre"]


CUENTA = (int, (1, 2 ** 53))


@accion("aviso", MODERAR, texto=(str, 300))
def _aviso(srv, quien, texto):
    return srv.orden("aviso " + texto, quien)


def _a_uno(srv, cuenta):
    """El nombre de una cuenta, para las órdenes que llevan el nombre, dos puntos y un texto. Un nombre puede llevar dos
    puntos dentro, y entonces la orden no sabría dónde acaba."""
    nombre = _nombre(srv, cuenta)
    if ":" in nombre:
        raise ErrorAccion(tr("El nombre de esa cuenta lleva dos puntos y no se le puede dar esta orden. Cámbiale antes el nombre."))
    return nombre


@accion("decir", MODERAR, cuenta=CUENTA, texto=(str, 300))
def _decir(srv, quien, cuenta, texto):
    return srv.orden("decir %s: %s" % (_a_uno(srv, cuenta), texto), quien)


@accion("expulsar", MODERAR, cuenta=CUENTA, motivo=(str, 200, ""))
def _expulsar(srv, quien, cuenta, motivo):
    return srv.orden("expulsar %s%s" % (_a_uno(srv, cuenta), (": " + motivo) if motivo else ""), quien)


@accion("vetar", MODERAR, cuenta=CUENTA, motivo=(str, 200, ""))
def _vetar(srv, quien, cuenta, motivo):
    return srv.orden("vetar %s%s" % (_a_uno(srv, cuenta), (": " + motivo) if motivo else ""), quien)


@accion("perdonar", MODERAR, cuenta=CUENTA)
def _perdonar(srv, quien, cuenta):
    return srv.orden("perdonar " + _nombre(srv, cuenta), quien)


@accion("administrador", TODO, cuenta=CUENTA, poner=(bool, None))
def _administrador(srv, quien, cuenta, poner):
    return srv.orden(("admin " if poner else "quitaradmin ") + _nombre(srv, cuenta), quien)


@accion("renombrar", MODERAR, cuenta=CUENTA, nuevo=(str, 24))
def _renombrar(srv, quien, cuenta, nuevo):
    if ":" in nuevo:
        raise ErrorAccion(tr("Un nombre no puede llevar dos puntos."))
    from .nucleo import limpiar_nombre
    if limpiar_nombre(nuevo).lower() in srv._nombres("admins"):
        # La opción admins da la administración por el nombre: cambiárselo a alguien sería hacerle administrador.
        raise ErrorAccion(tr("Ese nombre está en la opción admins, y llevarlo da la administración. Para eso está hacer administrador."))
    return srv.orden("renombrar %s: %s" % (_nombre(srv, cuenta), nuevo), quien)


@accion("borrar_cuenta", TODO, cuenta=CUENTA)
def _borrar_cuenta(srv, quien, cuenta):
    return srv.orden("borrarcuenta " + _nombre(srv, cuenta), quien)


@accion("invitar", MODERAR)
def _invitar(srv, quien):
    texto = srv.orden("invitar", quien)
    return {"texto": texto, "datos": {"codigo": texto.rsplit(":", 1)[-1].strip()}}


@accion("anular_invitacion", MODERAR, codigo=(str, 40))
def _anular(srv, quien, codigo):
    return srv.orden("anular " + codigo, quien)


# ------------------------------------------------------------------ el servidor
@accion("guardar", MODERAR)
def _guardar(srv, quien):
    return srv.orden("guardar", quien)


@accion("copia", MODERAR)
def _copia(srv, quien):
    return srv.orden("copia", quien)


@accion("copias", MODERAR)
def _copias(srv, quien):
    """Solo los nombres y las fechas: las copias llevan la llave del certificado y no se descargan por aquí."""
    return {"texto": "", "datos": [{"nombre": os.path.basename(r), "momento": m, "bytes": t, "automatica": bool(a)}
                                   for r, m, t, a in copias.listar(srv.cfg["datos"])]}


@accion("mensaje_dia", MODERAR, texto=(str, 300, ""))
def _mensaje_dia(srv, quien, texto):
    """Lo cambia, lo dice a los que están dentro y lo deja en servidor.conf."""
    r = srv.ajustes_cambiar({"mensaje_dia": texto}, quien, guardar=True)
    if r["errores"]:
        raise ErrorAccion(tr("El mensaje del día %s.") % r["errores"]["mensaje_dia"])
    srv.orden("mensaje " + texto, quien)
    if not r["guardado"]:
        return tr("Mensaje del día cambiado, hasta que el servidor se reinicie: no se ha podido guardar en la configuración.")
    return tr("Mensaje del día cambiado y guardado.") if texto else tr("Mensaje del día quitado.")


@accion("reiniciar", TODO, aviso=(int, (0, 600), None))
def _reiniciar(srv, quien, aviso):
    """Para el servidor avisando a los jugadores y lo vuelve a arrancar solo, lo lleve quien lo lleve."""
    if srv.parando:
        raise ErrorAccion(tr("El servidor ya se está parando."))
    srv.registrar_admin(quien, "reiniciar")
    srv._auditar(quien, "reiniciar", "" if aviso is None else str(aviso))
    srv.al_parar = {"arrancar": True}
    segundos = srv.parar_para_volver("reinicio", aviso)
    return tr("Reiniciando. El servidor avisa a los jugadores, se para dentro de %d segundos como mucho y vuelve a arrancar solo.") % segundos


@accion("apagar", TODO)
def _apagar(srv, quien):
    return srv.orden("apagar", quien)


@accion("restaurar", TODO, copia=(str, 120), con_conf=(bool, None, False))
def _restaurar(srv, quien, copia, con_conf):
    """Deja apuntado que, en cuanto el servidor pare, se restaure esa copia y vuelva a arrancar."""
    if srv.parando:
        raise ErrorAccion(tr("El servidor ya se está parando."))
    ruta = next((c[0] for c in copias.listar(srv.cfg["datos"]) if os.path.basename(c[0]) == copia), None)
    if ruta is None:
        raise ErrorAccion(tr("No hay ninguna copia con ese nombre."))
    try:
        copias.contenido(ruta)
    except ValueError as e:
        raise ErrorAccion(str(e))
    srv.registrar_admin(quien, "restaurar " + copia)
    srv._auditar(quien, "restaurar", copia + (" (con servidor.conf)" if con_conf else ""))
    srv.al_parar = {"arrancar": True, "restaurar": ruta, "con_conf": con_conf}
    srv.parar_para_volver("reinicio")
    return tr("El servidor avisa a los jugadores, se para, restaura la copia %s y vuelve a arrancar solo. Lo que hay ahora queda antes en otra copia.") % copia


@accion("orden", TODO, texto=(str, 600))
def _orden(srv, quien, texto):
    """Una orden escrita, como en la consola."""
    from .nucleo import orden_espanola
    partes = texto.split(None, 1)
    que, resto = orden_espanola(partes[0]), partes[1] if len(partes) > 1 else ""
    if que in ("reiniciar", "mantenimiento") and quien != "consola" and (not resto or resto.isdecimal()):
        return _reiniciar(srv, quien, min(600, int(resto[:9])) if resto else None)
    if que in ("ayuda", "?"):
        return srv.orden("ayuda")                              # entera, como en la consola: se lee, no se oye por el chat
    return srv.orden(texto, quien)


# ------------------------------------------------------------------ las opciones
@accion("opciones", TODO)
def _opciones(srv, quien):
    """Todas las opciones con su valor, en el idioma del servidor. Lo secreto, nunca: solo si hay algo puesto."""
    secciones = opciones.describir(srv.cfg, srv.ajustes_pendientes())
    for s, (_, titulo, que) in zip(secciones, opciones.SECCIONES):
        s["titulo"], s["que"] = titulo, que
        for d in s["opciones"]:
            o = opciones.POR_CLAVE[d["clave"]]
            d.update(etiqueta=o.etiqueta, ayuda=o.ayuda, admite=o.descripcion_valores())
            if o.tipo == opciones.ELECCION:
                d["valores"] = [[v, t] for v, t in o.valores]
    return {"texto": "", "datos": secciones}


@accion("ajustar", TODO, cambios=(dict, len(opciones.OPCIONES)))
def _ajustar(srv, quien, cambios):
    """Cambia opciones, aplica las que se puede sin reiniciar y las guarda en servidor.conf. Si alguna no vale, no se
    toca ninguna."""
    errores = {}
    for clave, valor in cambios.items():
        if not isinstance(valor, (str, int)):
            errores[str(clave)[:40]] = tr("no vale")
            continue
        _, error = opciones.validar_valor(clave, valor)
        if error:
            errores[str(clave)[:40]] = error
    if errores:
        return {"texto": tr("No se ha cambiado nada: hay valores que no valen."), "datos": {"errores": errores, "aplicadas": [], "reinicio": []}}
    r = srv.ajustes_cambiar(cambios, quien, guardar=True)
    nombres = lambda claves: ", ".join(opciones.POR_CLAVE[c].etiqueta for c in claves)
    partes = [(tr("Ya se ha aplicado: %s.") % nombres(r["aplicadas"])) if r["aplicadas"] else "",
              (tr("No vale hasta que reinicies el servidor: %s.") % nombres(r["reinicio"])) if r["reinicio"] else ""]
    if not any(partes):
        partes.append(tr("No había nada que cambiar."))
    partes.append(tr("Guardado en la configuración.") if r["guardado"] else tr("No se ha podido guardar en el archivo: vale hasta que se pare el servidor."))
    return {"texto": " ".join(p for p in partes + list(r["avisos"]) if p), "datos": r}


# ------------------------------------------------------------------ la calle y la temporada
SUCESO, MINUTOS = (str, 60), (int, (1, 10080), None)


def _de_calle(srv, quien, que, resto, texto):
    """Lo de la calle se hace con sus propias funciones, que no apuntan nada: se apunta aquí."""
    srv.registrar_admin(quien, ("%s %s" % (que, resto)).strip())
    srv._auditar(quien, que, resto)
    return texto


@accion("suceso_lanzar", MODERAR, suceso=SUCESO, minutos=MINUTOS)
def _suceso_lanzar(srv, quien, suceso, minutos):
    return _de_calle(srv, quien, "temporada lanzar", suceso, srv.social_lanzar(suceso, minutos))


@accion("suceso_programar", MODERAR, suceso=SUCESO, hora=(str, 5), minutos=MINUTOS)
def _suceso_programar(srv, quien, suceso, hora, minutos):
    return _de_calle(srv, quien, "temporada programar", "%s %s" % (suceso, hora), srv.social_programar(suceso, hora, minutos))


@accion("suceso_terminar", MODERAR)
def _suceso_terminar(srv, quien):
    return _de_calle(srv, quien, "temporada parar", "", srv.social_terminar())


@accion("nota_borrar", MODERAR, nota=(int, (0, 2 ** 53)))
def _nota_borrar(srv, quien, nota):
    return _de_calle(srv, quien, "notas borrar", str(nota), tr("Notas borradas: %d.") % srv.social_borrar_notas(str(nota)))


@accion("notas_borrar", MODERAR)
def _notas_borrar(srv, quien):
    return _de_calle(srv, quien, "notas borrar", "todas", tr("Notas borradas: %d.") % srv.social_borrar_notas("todas"))


@accion("precio", MODERAR, producto=(str, 60), pct=(int, (0, 9999)))
def _precio(srv, quien, producto, pct):
    hecho = srv.social_fijar_precio(producto, pct)
    return _de_calle(srv, quien, "mercado", "%s %d" % (producto, pct),
                     tr("Precio cambiado.") if hecho else tr("No hay ningún producto con ese identificador."))


@accion("boletin", MODERAR)
def _boletin(srv, quien):
    return _de_calle(srv, quien, "mercado boletin", "", srv._so_boletin_texto(srv.social_boletin()) or tr("No hay productos en el mercado."))


# ------------------------------------------------------------------ lo que queda por hacer al parar
def rematar(srv):
    """Con el servidor ya parado del todo: hace lo que se dejó apuntado (restaurar una copia) y dice si hay que volver a
    arrancarlo. Lo llama quien lleva el servidor: la consola o el panel."""
    pedido = getattr(srv, "al_parar", None)
    if not pedido or not srv.detenido:
        return False
    if pedido.get("restaurar"):
        try:
            previa, restaurados = copias.restaurar(pedido["restaurar"], srv.cfg["datos"], conf=srv.ruta_conf or getattr(srv, "ruta_destino", None),
                                                   con_conf=bool(pedido.get("con_conf")))
            srv.log(tr("Copia restaurada: %s. Lo que había queda en %s.") % (", ".join(restaurados), os.path.basename(previa) if previa else "-"))
        except (OSError, ValueError) as e:
            srv.log(tr("No se ha podido restaurar la copia: %s: %s") % (type(e).__name__, e))
    return bool(pedido.get("arrancar"))
