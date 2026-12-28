"""Favores comprobados: conducta, días redimidos y donaciones de efectivo."""
import copy
import math
import random
import uuid
from fractions import Fraction

from . import ciclo_vida as C, posesion_estado as PE, justicia as J, identidad_prision as IP
from .menus import Menu, Opcion, pedir_numero
from .i18n import tr


def catalogo(p, x):
    """Solo los datos explícitos clasifican una ayuda como positiva."""
    filas = [r for r in p.datos.get("presos", ()) if isinstance(r, dict) and r.get("id") == x["id"]]
    positivas = filas[0].get("favores_positivos", []) if len(filas) == 1 else []
    resultado = []
    if isinstance(positivas, list):
        for f in positivas:
            if (not isinstance(f, dict) or f.get("tipo") not in ("trabajo", "donacion")
                    or not isinstance(f.get("id"), str) or not f["id"]
                    or not isinstance(f.get("texto"), str) or not f["texto"]
                    or sum(isinstance(o, dict) and o.get("id") == f["id"] for o in positivas) != 1
                    or f["tipo"] == "donacion" and (not isinstance(f.get("destinatario"), str) or not f["destinatario"].strip())):
                continue
            resultado.append({k: f[k] for k in ("id", "tipo", "texto", "destinatario") if k in f})
    textos = x.get("favores", ())
    if not textos and not resultado:
        textos = [tr("«Guárdame esto en tu celda un par de días. No preguntes».")]
    for n, texto in enumerate(textos):
        resultado.append({"id": "riesgo:" + str(n), "tipo": "riesgo", "texto": texto})
    return resultado


def registro(preso):
    if not isinstance(preso.get("favores_registro"), dict):
        preso["favores_registro"] = {}
    d = preso["favores_registro"]
    d.setdefault("ingreso", uuid.uuid4().hex)
    if not isinstance(d.get("recibos"), dict):
        d["recibos"] = {}
    d.setdefault("credito", [0, 1])
    d.setdefault("pendiente", None)
    if not isinstance(preso.get("favores_reintentar"), dict):
        # Solo un recibo antiguo inequívoco permite levantar el bloqueo diario de ese interno.
        preso["favores_reintentar"] = {}
        hoy = preso.get("hoy", {})
        for ident, r in d["recibos"].items():
            if (not isinstance(r, dict) or "completado" in r or r.get("id") != ident
                    or r.get("ingreso") != d["ingreso"] or not isinstance(r.get("preso"), str)
                    or not isinstance(r.get("favor"), str) or not isinstance(r.get("dia"), int)
                    or not isinstance(r.get("aceptado"), bool) or not isinstance(r.get("pillado"), bool)
                    or r.get("tipo") not in ("riesgo", "trabajo", "donacion")):
                continue
            r["completado"] = r["aceptado"] and not (r["tipo"] == "riesgo" and r["pillado"])
            clave = "favor:" + r["preso"]
            if not r["completado"] and hoy.get(clave) == r["dia"]:
                del hoy[clave]
                if r["aceptado"]:
                    preso["favores_reintentar"][r["preso"]] = {"dia": r["dia"], "favor": r["favor"]}
    return d


def credito(d):
    valor = d.get("credito")
    if (not isinstance(valor, list) or len(valor) != 2
            or any(not isinstance(n, int) or isinstance(n, bool) for n in valor)
            or valor[0] < 0 or valor[1] <= 0):
        return None
    return Fraction(valor[0], valor[1])


def restantes(p, preso):
    salida = p.jus_salida_dia(preso) if p.jus_preso() is preso else None
    return max(0, salida - p.dia) if salida is not None else 0


class Contexto:
    def __init__(self, p, x):
        self.p, self.j, self.preso = p, p.j, IP.actividad(p)
        self.visita = getattr(p, "_combate_interior", None) if p.jus_preso() is None else None
        self.x = x
        self.mapa, self.dia = p.mundo, p.dia
        self.cuerpo, self.firma = C.cuerpo(p)["id"], PE.firma(p)
        self.ingreso = registro(self.preso)["ingreso"]

    def vigente(self, pantalla):
        p = self.p
        return (C.local(p) and p.app.partida is p and p.j is self.j
                and IP.actividad(p) is self.preso and p.mundo is self.mapa and p.dia == self.dia
                and C.cuerpo(p)["id"] == self.cuerpo and not C.cuerpo(p).get("muerto")
                and p.j.salud > 0 and not PE.activa(p) and PE.firma(p) == self.firma
                and not p.transicion and not p.jus_aislado()
                and (self.visita is getattr(p, "_combate_interior", None) if self.visita else J.activo(p))
                and registro(self.preso)["ingreso"] == self.ingreso
                and any(x["id"] == self.x["id"] for x in p.jus_presos_modulo())
                and p.app.pila and p.app.pila[-1] is pantalla)

    def solicitud(self, favor, euros=0):
        p = self.p
        if favor not in catalogo(p, self.x):
            return None
        s = {"id": uuid.uuid4().hex, "ingreso": self.ingreso, "cuerpo": self.cuerpo,
             "preso": self.x["id"], "dia": self.dia, "favor": copy.deepcopy(favor), "euros": euros}
        registro(self.preso)["pendiente"] = s
        return s

    def resolver(self, pantalla, solicitud, aceptar=True):
        p, preso = self.p, self.preso
        if not self.vigente(pantalla):
            return None
        d = registro(preso)
        if (not isinstance(solicitud, dict) or d.get("pendiente") is not solicitud
                or solicitud["id"] in d["recibos"] or solicitud["favor"] not in catalogo(p, self.x)
                or solicitud["ingreso"] != self.ingreso or solicitud["cuerpo"] != self.cuerpo
                or solicitud["dia"] != self.dia or solicitud["preso"] != self.x["id"]
                or preso["hoy"].get("favor:" + self.x["id"]) == p.dia):
            return None
        f, euros = solicitud["favor"], solicitud["euros"]
        resto = credito(d)
        if resto is None:
            return None
        if aceptar and f["tipo"] == "donacion":
            if (not isinstance(euros, int) or isinstance(euros, bool) or not 0 < euros <= 10 ** 7
                    or not isinstance(p.j.dinero, (int, float)) or not math.isfinite(p.j.dinero)
                    or p.j.dinero < euros):
                p.decir(tr("No llevas ese efectivo encima. El banco y el peculio no se utilizan."), True)
                return None
        elif f["tipo"] != "donacion" and euros != 0:
            return None
        pillado = aceptar and f["tipo"] != "donacion" and random.random() * 100 < J.AJ("favor_riesgo")
        recinto = getattr(p, "_combate_interior", None)
        testigo = None
        if pillado and hasattr(recinto, "testigo_prision"):
            testigo = recinto.testigo_prision()
            pillado = testigo is not None
        dias, conducta, pagado = 0, 0., 0
        if aceptar and f["tipo"] == "trabajo" and pillado:
            dias = min(restantes(p, preso), J.AJ.entero("favor_bueno_dias"))
            conducta = J.AJ("favor_bueno_conducta")
        if aceptar and f["tipo"] == "donacion":
            base = max(1, J.AJ.entero("donacion_base_euros"))
            ganado = resto + Fraction(euros * max(0, J.AJ.entero("donacion_dias")), base)
            enteros = ganado.numerator // ganado.denominator
            dias = min(restantes(p, preso), enteros)
            resto = ganado - enteros
            pagado = euros
            conducta = J.AJ("favor_bueno_conducta")
        r = {"id": solicitud["id"], "ingreso": self.ingreso, "cuerpo": self.cuerpo,
             "preso": self.x["id"], "favor": f["id"], "tipo": f["tipo"],
             "dia": self.dia, "aceptado": aceptar, "pillado": pillado,
             "completado": aceptar and not (f["tipo"] == "riesgo" and pillado),
             "euros": pagado, "dias": dias}
        # La liquidación es síncrona: se registra antes de sonido, cierre o salida.
        d["recibos"][r["id"]] = r
        d["pendiente"] = None
        d["credito"] = [resto.numerator, resto.denominator]
        if r["completado"]:
            preso["hoy"]["favor:" + self.x["id"]] = p.dia
            preso["favores_reintentar"].pop(self.x["id"], None)
        elif aceptar:
            preso["favores_reintentar"][self.x["id"]] = {"dia": self.dia, "favor": f["id"]}
        if pagado:
            p.j.dinero -= pagado
            familia = p.jus().setdefault("ayudas_familias", {}).setdefault(
                self.x["id"], {"total": 0, "transferencias": {}})
            familia["total"] += pagado
            familia["transferencias"][r["id"]] = dict(r, destinatario=f["destinatario"])
        if dias:
            preso["redimidos"] = float(preso.get("redimidos", 0)) + dias
        if not aceptar:
            p.jus_sumar_confianza(self.x["id"], -J.AJ.entero("rechazo_confianza"))
        elif f["tipo"] == "riesgo" and pillado:
            p.jus_conducta(-J.AJ("favor_conducta"))
            preso["incidente"] = p.dia
            if testigo is not None:
                recinto.anotar_parte(testigo)
        else:
            p.jus_sumar_confianza(self.x["id"], J.AJ.entero("favor_confianza"))
            if conducta:
                p.jus_conducta(conducta)
        return r


def confirmar(contexto, anterior, favor, euros=0):
    p = contexto.p
    if not contexto.vigente(anterior):
        return False
    s = contexto.solicitud(favor, euros)
    if s is None:
        return False

    def resolver(aceptar):
        r = contexto.resolver(m, s, aceptar)
        if r is None:
            return
        p.app.cerrar(m)
        if anterior in p.app.pila:
            p.app.cerrar(anterior)
        if not aceptar:
            p.decir(tr("Has rechazado el favor. No se ha movido dinero ni se han redimido días."), True)
        elif not r["completado"]:
            p.son("timbre_carcel", cat="interfaz", vol=.6)
            aviso = (tr("Te ha visto un guardia. Vuelve al módulo para hacerle frente.") if contexto.visita is not None
                     else J.AJ.frase("frases_favor_pillado"))
            p.decir(aviso + " " + tr("El favor ha quedado sin hacer. Puedes volver a intentarlo hoy."), True)
        elif contexto.visita is None and r["tipo"] == "trabajo" and r["pillado"]:
            p.son("afinidad_sube", cat="interfaz", vol=.4)
            p.decir(tr("El funcionario reconoce la ayuda y te deja terminar. Tu conducta mejora y se descuentan {dias} días de condena.").format(dias=r["dias"]), True)
        elif contexto.visita is None and r["tipo"] == "donacion":
            p.son("dinero", cat="interfaz")
            p.decir(tr("La familia recibe {euros} euros de tu efectivo. Se descuentan {dias} días; la fracción restante queda guardada.").format(euros=r["euros"], dias=r["dias"]), True)
        else:
            p.son("afinidad_sube", cat="interfaz", vol=.4)
            p.decir(tr("Has terminado el favor. {apodo} te lo agradece y confía más en ti.").format(apodo=contexto.x["apodo"]), True)
        if not p.jus_revisar() and aceptar and not r["completado"]:
            recinto = getattr(p, "_combate_interior", None)
            if hasattr(recinto, "mostrar_parte"):
                recinto.mostrar_parte(desde_favor=True)

    texto = J.hueco(tr(favor["texto"]), apodo=contexto.x["apodo"])
    if favor["tipo"] == "donacion":
        texto += " " + tr("Entregar {euros} euros a {familia}, solo del efectivo que llevas encima.").format(euros=euros, familia=tr(favor["destinatario"]))
    m = Menu(p.app, texto, [
        Opcion(tr("Confirmar el favor"), lambda: resolver(True),
               ayuda=tr("La ayuda se liquida una sola vez. Las donaciones no utilizan el banco ni el peculio.")),
        Opcion(tr("No hacer el favor"), lambda: resolver(False))])
    p.app.abrir(m)
    return True


def ofrecer(p, x, anterior):
    if not IP.actividad(p):
        return False
    c = Contexto(p, x)
    if not c.vigente(anterior):
        return False
    if c.preso["hoy"].get("favor:" + x["id"]) == p.dia:
        p.decir(tr("Hoy ya le has hecho un favor."), True)
        return False
    def elegir(f):
        if not c.vigente(m):
            return
        if f["tipo"] == "donacion":
            pedir_numero(p.app, tr("Efectivo para la familia, en euros"),
                         lambda n: confirmar(c, m, f, n), tope=10 ** 7)
        else:
            confirmar(c, m, f)
    intento = c.preso["favores_reintentar"].get(x["id"])
    opciones = []
    for f in catalogo(p, x):
        nombre = J.hueco(tr(f["texto"]), apodo=x["apodo"])
        if f["tipo"] == "riesgo" and intento == {"dia": c.dia, "favor": f["id"]}:
            opciones.insert(0, Opcion(tr("Reintentar el favor. {favor}").format(favor=nombre), lambda f=f: elegir(f),
                                      ayuda=tr("El intento anterior no cuenta como un favor terminado. El guardia puede volver a pillarte.")))
        else:
            opciones.append(Opcion(nombre, lambda f=f: elegir(f),
                                   ayuda=tr("Consulta el favor que solicita este recluso antes de aceptarlo.")))
    opciones.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
    m = Menu(p.app, tr("Favores para {apodo}").format(apodo=x["apodo"]), opciones)
    p.app.abrir(m)
    return True
