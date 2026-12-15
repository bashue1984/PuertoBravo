"""La alcaldía de un servidor en línea, en el juego (issue 171, apartado 3.5; la lleva servidor/alcaldia.py).

El subsistema p.sis.alcaldia_red. Sin conexión no hace nada: la alcaldía es la de tu partida (alcaldia.py). En un servidor,
la ciudad es de todos y la alcaldía solo existe si quien lo lleva enciende su módulo:

- Apagada (o con un servidor que no la conoce), cada puerta de la alcaldía (el ayuntamiento, el móvil y la lista de lo
  que se juega en línea) dice lo mismo: el motivo de «alcaldia» en contenido_en_linea.json.
- Encendida, el servidor manda su estado: cómo se llega, el mandato, quién puede votar, el presupuesto, el impuesto, los
  proyectos y sus efectos. Aquí solo se pide y se enseña: presentarse, votar y, a quien gobierna, proponer el impuesto y
  los proyectos. Antes de cada cosa se leen las reglas del servidor.
- Los proyectos que salen bien abaratan tarifas en su localidad: alcaldia.py las aplica con tarifas().
- Las noticias del ayuntamiento se oyen según la opción alcaldia_red_noticias.

Las pantallas están en menus_alcaldia_red.py.
"""
from . import contenido
from .formato import euros
from .i18n import tr, tr_servidor
from .subsistemas import Subsistema, registrar

NOTICIAS = ("todas", "importantes", "no")


def opciones(lista_p):
    """La opción de la sección Jugar en línea (menus_opciones.py)."""
    return [lista_p("alcaldia_red_noticias", tr("En un servidor con alcaldía, sus noticias"),
                    {"todas": tr("todas"), "importantes": tr("solo las importantes"), "no": tr("ninguna")},
                    tr("Un servidor puede tener alcaldía en línea, si quien lo lleva la enciende: un jugador gobierna la ciudad con las reglas del servidor. "
                       "Con todas, que es lo de serie, oyes cada noticia del ayuntamiento: las elecciones, quién se presenta, el impuesto, las obras que "
                       "empiezan y cómo acaban; con solo las importantes, las elecciones, quién gana y cómo acaban las obras; con ninguna, no oyes nada, "
                       "aunque todo se puede repasar en el ayuntamiento y en el móvil, en La alcaldía del servidor. Sin conexión no cambia nada."))]


def horas_txt(segundos):
    h = max(0, int(segundos)) // 3600
    if h >= 48:
        return tr("{n} días").format(n=h // 24)
    if h >= 1:
        return tr("1 hora") if h == 1 else tr("{n} horas").format(n=h)
    return tr("menos de una hora")


@registrar
class AlcaldiaRed(Subsistema):
    """La alcaldía del servidor: lo que dice el servidor y lo que se le pide."""
    nombre = "alcaldia_red"

    def conectar(self, eventos):
        self.e = None                            # el último estado que ha mandado el servidor
        self._ref = 0

    # ------------------------------------------------------------------ lo que dice el servidor
    def info(self):
        """El estado de la alcaldía del servidor, o None si no estás en uno que la conozca."""
        p = self.p
        if not getattr(p, "en_servidor", False):
            return None
        if self.e is not None:
            return self.e
        a = ((getattr(p, "sv", None) or {}).get("info") or {}).get("alcaldia")
        return a if isinstance(a, dict) else None

    def activa(self):
        i = self.info()
        return bool(i and i.get("activa"))

    def explicacion(self):
        """Por qué no hay alcaldía en este servidor: la misma frase en cada sitio, la de los datos."""
        e = contenido.entrada(self.p, "alcaldia") or {}
        texto = str(e.get("motivo") or "")
        if texto:
            return texto[:1].upper() + texto[1:]
        return tr("En este servidor la alcaldía solo se juega sin conexión: la ciudad de todos la lleva quien administra el servidor, y no ha encendido "
                  "la alcaldía en línea.")

    def eres_alcalde(self):
        a = (self.info() or {}).get("alcalde")
        return bool(a and a.get("tu"))

    def tarifas(self):
        """Las tarifas que cambian los proyectos acabados en la localidad donde estás: {tarifa: factor}."""
        if not self.activa():
            return {}
        mapa = getattr(getattr(self.p, "mundo", None), "id", None)
        out = {}
        for b in self.info().get("bonos") or []:
            if b.get("mapa") and b["mapa"] != mapa:
                continue
            for k, v in (b.get("tarifas") or {}).items():
                try:
                    out[k] = out.get(k, 1.0) * max(0.5, min(1.5, float(v)))
                except (TypeError, ValueError):
                    continue
        return out

    # ------------------------------------------------------------------ los textos
    def resumen(self):
        i = self.info()
        if not self.activa():
            return tr("solo sin conexión en este servidor")
        if i.get("suspendida"):
            return tr("suspendida por quien administra el servidor")
        a, e = i.get("alcalde"), i.get("eleccion")
        partes = []
        if a:
            partes.append(tr("gobiernas tú") if a.get("tu") else tr("gobierna {n}").format(n=a.get("nombre", "")))
        else:
            partes.append(tr("no gobierna nadie"))
        if e:
            partes.append(tr("elecciones abiertas"))
        return ", ".join(partes)

    def reglas_txt(self):
        """Las reglas del servidor, que se leen antes de comprometerse a nada."""
        r = (self.info() or {}).get("reglas") or {}
        if r.get("metodo") == "nombramiento":
            como = tr("A la alcaldía no se llega votando: nombra quien administra el servidor.")
        else:
            como = tr("A la alcaldía se llega por elecciones: cuando no gobierna nadie se convocan solas, se vota durante {h} y gana quien más votos saca; "
                      "si empatan, quien se presentó antes.").format(h=horas_txt(3600 * int(r.get("eleccion_horas", 0))))
        dias = int(r.get("antiguedad_dias", 0))
        quien = tr("Puede votar y presentarse cualquiera con cuenta en el servidor.") if not dias else \
            tr("Para votar o presentarte, tu cuenta tiene que tener {n} días en este servidor.").format(n=dias)
        partes = [como, tr("El mandato dura {n} días.").format(n=int(r.get("mandato_dias", 0))) + " "
                  + (tr("Se puede repetir.") if r.get("reeleccion") else tr("No se puede repetir.")), quien,
                  tr("La ciudad gasta de su presupuesto, que solo crece con el ingreso de cada día, {i}, y con el impuesto que retiene de las nóminas "
                     "del servidor, entre el {a} y el {b} por ciento.").format(i=euros(int(r.get("ingreso_dia", 0))), a=int(r.get("impuesto_min", 0)),
                                                                                b=int(r.get("impuesto_max", 0))),
                  tr("Un proyecto no puede pasar de {g}, ni lo gastado en un día de {d}, y hay como mucho {n} en obras a la vez. Quien gobierna no crea "
                     "dinero ni cambia el mundo: los proyectos que salen bien dan su efecto a todos unos días, y quien administra puede vetarlos.").format(
                      g=euros(int(r.get("gasto_max", 0))), d=euros(int(r.get("gasto_dia", 0))), n=int(r.get("obras_a_la_vez", 0)))]
        return " ".join(partes)

    def proyecto_txt(self, pr):
        ef = pr.get("efecto") or {}
        efecto = tr("las nóminas del servidor suben un {n} por ciento").format(n=ef["nominas_pct"]) if ef.get("nominas_pct") else \
            tr("algunas tarifas bajan")
        return tr("{n}: {c}, {h} de obras, sale bien {p} de cada 100 veces; si sale bien, {e} durante {d} días; si sale mal, vuelve el {v} por ciento.").format(
            n=tr_servidor(pr.get("nombre", "")), c=euros(int(pr.get("coste", 0))), h=horas_txt(3600 * int(pr.get("horas", 0))), p=int(pr.get("exito_pct", 0)),
            e=efecto, d=int(pr.get("dias_efecto", 0)), v=int(pr.get("devuelve_pct", 0)))

    # ------------------------------------------------------------------ hablar con el servidor
    def enviar(self, que, **mas):
        p = self.p
        r = getattr(p, "red", None)
        if r is None or not getattr(r, "conectado", False) or not p.sv_sabe("alcaldia"):
            return False
        r.enviar(dict(mas, t="alcaldia", que=que))
        return True

    def pedir(self):
        return self.enviar("ver")

    def proyecto(self, ident):
        """Pide un proyecto con su referencia: si el mensaje llegara dos veces, el servidor no lo paga dos veces."""
        self._ref += 1
        return self.enviar("proyecto", id=ident, ref="%d-%d" % (id(self) % 100000, self._ref))

    def mensaje(self, m):
        """Lo que dice el servidor (enlinea._svm_alcaldia)."""
        p, que = self.p, m.get("que")
        if que == "estado" and isinstance(m.get("e"), dict):
            self.e = m["e"]
            cima = p.app.pila[-1] if getattr(p.app, "pila", None) else None
            if getattr(cima, "alcaldia_red", False) and hasattr(cima, "refrescar"):
                cima.refrescar(False)
        elif que == "hecho":
            if m.get("ok"):
                p.son("menu_ok", cat="interfaz")
            else:
                p.app.son("error")
            p.decir(tr_servidor(str(m.get("texto", ""))), True)
        elif que == "noticia":
            nivel = p.cfg["alcaldia_red_noticias"]
            if nivel == "no" or (nivel == "importantes" and m.get("nivel") != 1):
                return
            texto = tr_servidor(str(m.get("texto", "")))
            p.son("notificacion", cat="interfaz", vol=0.6)
            p.decir(tr("Noticia del ayuntamiento: {t}").format(t=texto))
            p.voz.apuntar_mensaje(texto)
