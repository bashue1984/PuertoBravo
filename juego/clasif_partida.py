"""El subsistema p.sis.clasif (issue 165): las clasificaciones dentro de la partida.

- El Salón de la Fama de las plazas (salones_fama): una acción más del menú del sitio, sin conexión si la opción
  clasificaciones está encendida y, en un servidor, si él tiene ese salón encendido.
- Lo que se habla con el servidor: pedir las tablas, decir si apareces y cómo, y borrar tu historial (mensajes «clasif»).
- La primera vez en un servidor con clasificaciones se pregunta si quieres aparecer, o se contesta sola con la opción
  clasif_permiso; mientras no contestes, no apareces.

Las cuentas están en clasificaciones.py y los menús en menus_clasificaciones.py.
"""
from . import menus_partidas, opciones_dep
from .clasificaciones import PERMISOS, salones
from .i18n import tr
from .menus import Opcion
from .menus_clasificaciones import preguntar_permiso, salon
from .subsistemas import Subsistema, registrar


@registrar
class Clasif(Subsistema):
    """Las clasificaciones dentro de la partida: el Salón de la Fama de las plazas y lo que se habla con el servidor."""
    nombre = "clasif"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        self.respuesta = None                    # lo último que ha contestado el servidor a «ver»
        self._ref = 0
        self._preguntado = None                  # la conexión en la que ya se ha preguntado (o contestado solo) el permiso

    # ------------------------------------------------------------------ el servidor
    def info(self):
        """Lo que dijo el servidor al entrar: None si no sabe de clasificaciones (o no estás en un servidor)."""
        if not getattr(self.p, "en_servidor", False):
            return None
        c = ((getattr(self.p, "sv", None) or {}).get("info") or {}).get("clasif")
        return c if isinstance(c, dict) else None

    def _red(self):
        r = getattr(self.p, "red", None)
        return r if r is not None and getattr(r, "conectado", False) and getattr(self.p, "en_servidor", False) else None

    def enviar(self, que, **mas):
        r = self._red()
        if r is None:
            return False
        r.enviar(dict(mas, t="clasif", que=que))
        return True

    def pedir(self, filtro=None):
        """Pide las tablas al servidor. Devuelve el número de la petición, o None si no se ha podido mandar."""
        self._ref += 1
        self.respuesta = None
        return self._ref if self.enviar("ver", filtro=filtro or {}, ref=self._ref) else None

    def poner_permiso(self, v):
        if v in PERMISOS:
            self.enviar("permiso", v=v)

    def mensaje(self, m):
        """Lo que contesta el servidor (enlinea._svm_clasif)."""
        p, que = self.p, m.get("que")
        if que == "tablas":
            if m.get("ref") in (None, self._ref):
                self.respuesta = m
            return
        c = self.info()
        if que == "permiso" and m.get("v") in PERMISOS:
            if c is not None:
                c["permiso"] = m["v"]
            p.son("menu_ok", cat="interfaz")
            p.decir({"nombre": tr("Apareces en las clasificaciones de este servidor con tu nombre."),
                     "anonimo": tr("Apareces en las clasificaciones de este servidor como anónimo."),
                     "no": tr("No apareces en las clasificaciones de este servidor.")}[m["v"]], True)
        elif que == "temporada":
            p.son("fama", cat="interfaz")
            p.decir(tr("Se cierra una temporada de las clasificaciones y empieza la {n}. Los primeros de la que acaba quedan en el Salón de la Fama.").format(
                n=m.get("n")), True)
        elif que == "borrado":
            p.son("menu_ok", cat="interfaz")
            p.decir(tr("Tu historial en las clasificaciones de este servidor se ha borrado: lo tuyo cuenta desde ahora."), True)

    def _al_tiempo(self, minutos=0, dt=0.0):
        """La primera vez en un servidor con clasificaciones: se pregunta si quieres aparecer, o se contesta sola."""
        c = self.info()
        if c is None or not c.get("activa") or c.get("permiso") in PERMISOS:
            return
        clave = id(self._red())
        if self._preguntado == clave or self._red() is None:
            return
        p = self.p
        if p.app.pila and p.app.pila[-1] is not p:
            return                               # se pregunta cuando estás en el juego, no encima de otro menú
        self._preguntado = clave
        fija = p.cfg["clasif_permiso"]
        if fija in PERMISOS:
            self.poner_permiso(fija)
            return
        preguntar_permiso(p)

    # ------------------------------------------------------------------ el Salón de la Fama
    def salon_de(self, l):
        """El salón de este sitio, si lo hay y está abierto: sin conexión, con la opción; en un servidor, si lo tiene encendido."""
        if l is None:
            return None
        s = next((x for x in salones(self.p.datos) if x["lugar"] == getattr(l, "id", None) and x["mapa"] == getattr(l, "mapa", None)), None)
        if s is None:
            return None
        if getattr(self.p, "en_servidor", False):
            c = self.info()
            return s if c is not None and c.get("activa") and s["mapa"] in (c.get("salones") or []) else None
        return s if self.p.cfg["clasificaciones"] else None

    def opciones_lugar(self, l):
        s = self.salon_de(l)
        if s is None:
            return []
        return [Opcion(s.get("nombre") or tr("Salón de la Fama"), lambda: salon(self.p, s),
                       ayuda=tr("Los tres primeros de las tablas principales, el récord de la semana y qué mide cada tabla. Sin conexión, la clasificación "
                                "de las partidas de este ordenador; en un servidor, la del servidor."))]

    def actual_guardable(self):
        """La partida de ahora en forma de partida guardada, para la clasificación local. None en un servidor."""
        p = self.p
        if getattr(p, "en_servidor", False):
            return None
        d = p.sis.suenos_noche.real_para_guardar() or p.a_dict()
        d["id_partida"] = menus_partidas.id_partida(p)
        d["opciones_juego"] = opciones_dep.foto(p.cfg)
        return d
