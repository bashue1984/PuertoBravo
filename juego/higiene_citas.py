"""Aseo compartido opcional entre adultos. El riesgo pertenece a cada cuerpo y solo al juego."""
from random import random

from . import ciclo_vida as C, estres_personas as EP, familia_cuidados, noches, nucleo_estado as NE
from . import trucos_supervivencia as TS
from .i18n import tr
from .menus import Menu, Opcion
from . import necesidades


def _datos(p, q, pid=None):
    if q is None and pid:
        r = C.social(p, pid)
        if r:
            return r["cuerpo"]
        return None
    return C.cuerpo(p, q) if q is not None else None


def _nivel(p, q):
    if (q is p.j and TS.higiene(p)) or (q is not None and q is not p.j and NE.compartido(p, q, "sin_suciedad")):
        return 0.
    return getattr(q, "suciedad", 0.)


def _prefiere(c):
    # Una preferencia estable por persona, sin modificar fichas compartidas.
    return c.get("aseo_cuidadoso", sum(map(ord, str(c.get("id")))) % 3 != 0)


def _descuido(p, q, c):
    if (_nivel(p, q) < AJ("apesta_umbral") or c.get("enfermedad") or c.get("desaparecido")
            or c.get("aseo_revision") == p.dia or p.sis.salud_social.inmune(q)):
        return ""
    c["aseo_revision"] = p.dia
    if random() >= .25 or not C.infectar(p, q, grave=False, origen="descuido"):
        return ""
    texto = tr("Tienes un caso leve de fiebre brava.") if q is p.j else tr("{n} tiene un caso leve de fiebre brava.").format(n=q.nombre)
    if random() < .5:
        c["aseo_cuidadoso"] = True
        texto += " " + (tr("Decides lavarte antes de la próxima cita.") if q is p.j else
                        tr("{n} decide asearse más a menudo.").format(n=q.nombre))
    return texto


def _ducha(p, q):
    if q is p.j:
        p.ha_duchado()
    elif q is not None:
        q.suciedad = 0.
    if q is not None:
        EP.aliviar_actividad(p, EP.preparar_alivio(p, None if q is p.j else q))


def entre_vecinos(p, a, b):
    """Llamado solo cuando ambos ya han aceptado la cita."""
    if not p.vida_realista() or max(_nivel(p, a), _nivel(p, b)) < necesidades.AJ("sucio_umbral"):
        return
    ca, cb = C.cuerpo(p, a), C.cuerpo(p, b)
    if _prefiere(ca) or _prefiere(cb):
        a.suciedad = b.suciedad = 0.
    else:
        _descuido(p, a, ca)
        _descuido(p, b, cb)


def ofrecer(p, q, nombre, valido, continuar, *, pid=None, reservar=None):
    """Al abrir no se gasta la cita ni se cobra alojamiento. La respuesta es de un solo uso."""
    if (not p.vida_realista() or not NE.local(p) or not noches.activo(p)
            or max(_nivel(p, p.j), _nivel(p, q)) < necesidades.AJ("sucio_umbral")):
        return False
    j, mapa, dia = p.j, p.mundo, p.dia
    otro = _datos(p, q, pid)
    if ((otro is None and (q is not None or pid)) or (otro is not None and not C.adulto(p, otro))
            or not C.adulto(p) or (q is not None and not familia_cuidados.romance_permitido(p, q))):
        return False
    exige = otro is None or _prefiere(otro) or C.cuerpo(p).get("aseo_cuidadoso", False)

    def responder(lavar):
        if not p.app.pila or p.app.pila[-1] is not menu:
            return
        p.app.cerrar(menu)
        if (p.j is not j or p.mundo is not mapa or p.dia != dia or p.transicion or not noches.activo(p)
                or not p.vida_realista() or not valido() or _datos(p, q, pid) is not otro
                or (otro is not None and not C.adulto(p, otro)) or not C.adulto(p) or p.sin_consentimiento(nombre)):
            return
        if reservar is not None and not reservar():
            return
        if lavar:
            _ducha(p, j)
            _ducha(p, q)
            p.son("salpicadura", cat="interfaz", vol=.45)
            p.decir(tr("Entre risas y espuma os disputáis el agua caliente. Salís de la ducha de buen humor."))
        else:
            for quien in (j, q):
                if quien is not None:
                    aviso = _descuido(p, quien, C.cuerpo(p, quien))
                    if aviso:
                        p.decir(aviso)
        continuar()

    def salir():
        if p.app.pila and p.app.pila[-1] is menu:
            p.app.cerrar(menu)

    lista = [Opcion(tr("Ducharos juntos"), lambda: responder(True),
                    ayuda=tr("Si ambos aceptáis, os aseáis y os relajáis antes de continuar la cita."))]
    if not exige:
        lista.append(Opcion(tr("Seguir sin ducharos"), lambda: responder(False),
                            ayuda=tr("Si el aseo es muy malo, cada cual corre el riesgo de sufrir una fiebre brava leve.")))
    lista.append(Opcion(tr("Dejarlo para otro día"), salir, ayuda=tr("Cancelar sin perder afinidad.")))
    titulo = (tr("{n} propone una ducha juntos antes de seguir.").format(n=nombre) if not exige else
              tr("Antes de seguir, uno de los dos prefiere que os duchéis."))
    menu = Menu(p.app, titulo, lista)
    p.app.abrir(menu)
    return True
