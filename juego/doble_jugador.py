"""Un doble mortal por mundo, creado solo por un relevo confirmado de persona."""
import copy
import math
import uuid

from .entidades import Persona
from .i18n import tr
from .charla import ficha, oficio_para
from .subsistemas import Subsistema, registrar
from . import ciclo_vida as C, necesidades_npc as N, doble_recompensa as R
from . import trucos_armas as A

TRUCO = "doble_mortal"
TAG = "doble_jugador"
PRESENTACION = ("personaje", "nombre", "apellido", "genero", "voz", "nombre_dicho")
FISICOS = ("x", "y", "alt", "salud", "salud_max", "estado", "hostil", "activo")


def _numero(v, defecto=0.0):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else defecto


def _identidad(p):
    return str((getattr(p.j, "ciclo_vida", {}) or {}).get("jugador", {}).get("id", ""))


@registrar
class DobleJugador(Subsistema):
    nombre = "doble_jugador"

    def __init__(self, p):
        super().__init__(p)
        self.actor = None
        self.iniciado = False
        self.ultimo_cambio = None

    def conectar(self, eventos):
        eventos.escuchar("jugador", self.actualizar)
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("antes_cambiar_mapa", self.salir_mapa)
        eventos.escuchar("mapa_cargado", self.restaurar)

    def vigente(self):
        return getattr(self.p.app, "partida", None) is self.p

    def permitido(self):
        return self.vigente() and N.local(self.p) and self.p.truco(TRUCO)

    def estado(self):
        d = self.j.comunidad.doble
        if not isinstance(d, dict):
            d = self.j.comunidad.doble = {}
        return d

    def registro(self):
        d = self.estado().get("actual")
        return d if isinstance(d, dict) else {}

    def preparar_cambio(self):
        """Captura el mundo activo, nunca la copia antigua de un protagonista inactivo."""
        self.guardar()
        ident = _identidad(self.p)
        if not ident and self.permitido():
            ident = C.cuerpo(self.p)["id"]
        return {"antes": ident, "activado": TRUCO in self.j.trucos.get("activos", ()),
                "mundo": copy.deepcopy(self.estado())}

    def cambiar(self, cambio):
        """Solo lo llaman los tres relevos nativos después de terminar correctamente."""
        if not self.vigente() or not isinstance(cambio, dict):
            return
        anterior = str(cambio.get("antes") or "")
        activos = self.p.tru()["activos"]
        if cambio.get("activado") is True:
            if TRUCO not in activos:
                activos.append(TRUCO)
        elif TRUCO in activos:
            activos.remove(TRUCO)
        if not anterior or not self.permitido():
            self.retirar()
            self.j.comunidad.doble = {}
            return
        cuerpo = C.cuerpo(self.p)
        ident = str(cuerpo["id"])
        if ident == anterior or cuerpo.get("muerto") or self.j.salud <= 0:
            return
        mundo = copy.deepcopy(cambio.get("mundo") or {})
        par = [anterior, ident]
        if mundo.get("ultimo_cambio") == par or self.ultimo_cambio == par:
            return
        self.retirar()
        self.j.comunidad.doble = {"v": 1, "ultimo_cambio": par}
        self.ultimo_cambio = par
        ident_doble = str(uuid.uuid4())
        x, y, alt = A.posicion(self.p)
        aspecto = {k: str(getattr(self.j, k, "")) for k in PRESENTACION}
        c = C.nuevo_cuerpo(self.p, C.edad(self.p), ident_doble)
        self.estado()["actual"] = {
            "id": ident_doble, "dueno": ident, "estado": "vivo",
            "presentacion": aspecto, "premio": R.capturar(self.p),
            "mapa": self.p.mundo.id, "fisico": {"x": x, "y": y, "alt": alt,
            "salud": max(1., _numero(self.j.salud, 50.)),
            "salud_max": max(1., _numero(self.j.salud_max, 100.)),
            "estado": "quieto", "hostil": False, "activo": True},
            "persona": {"ciclo_vida": c},
        }
        self.iniciado = True
        self.restaurar()
        self.p.son("notificacion", cat="interfaz")
        self.p.decir(tr("Un doble mortal de {nombre} aparece en tu posición.").format(
            nombre=(self.j.nombre + " " + self.j.apellido).strip()))

    def _quitar_actor(self):
        q, self.actor = self.actor, None
        if q is None:
            return
        q.activo = False
        if q in self.p.personas:
            self.p.personas.remove(q)
        for v in self.p.vehiculos:
            if q in getattr(v, "pasajeros", []):
                v.pasajeros.remove(q)
        for escena in getattr(self.p, "_combates_interiores", {}).values():
            if hasattr(escena, "gente") and q in escena.gente:
                escena.gente.remove(q)
                escena.posiciones.pop(q, None)
        if self.p.objetivo is q:
            self.p.objetivo = None

    def retirar(self):
        """Retirada administrativa: no mata, no suelta objetos y no paga."""
        r = self.registro()
        if r.get("estado") == "vivo":
            r["estado"] = "retirado"
        self._quitar_actor()

    def guardar(self):
        if not self.vigente():
            return
        r, q = self.registro(), self.actor
        if r.get("estado") == "vivo" and (not self.permitido() or r.get("dueno") != _identidad(self.p)):
            self.retirar()
            return
        if not r or q is None or getattr(q, "_doble_id", None) != r.get("id"):
            return
        if r.get("estado") != "vivo":
            return
        # Un cadáver sin una notificación de muerte no genera un premio al guardar.
        if q.muerto or getattr(q, "desaparecido", False):
            r["estado"] = "sin_premio"
            return
        r["fisico"] = {k: copy.deepcopy(getattr(q, k)) for k in FISICOS if hasattr(q, k)}
        r["persona"] = N.guardar_persona(q)
        r["ficha"] = copy.deepcopy(ficha(q))

    def salir_mapa(self):
        self.guardar()
        self._quitar_actor()

    def restaurar(self):
        if not self.vigente():
            return
        self.iniciado = True
        r = self.registro()
        if not r or r.get("estado") != "vivo":
            return
        if not self.permitido() or r.get("dueno") != _identidad(self.p):
            self.retirar()
            return
        if self.actor is not None or r.get("mapa") != self.p.mundo.id:
            return
        f, c = r.get("fisico"), r.get("persona")
        aspecto = r.get("presentacion")
        if (not isinstance(f, dict) or not isinstance(c, dict) or not isinstance(aspecto, dict)
                or not isinstance(r.get("id"), str) or not r["id"]
                or r["id"] == r["dueno"]
                or not isinstance(c.get("ciclo_vida"), dict)
                or c["ciclo_vida"].get("id") != r["id"]
                or c["ciclo_vida"].get("muerto")
                or any(not math.isfinite(_numero(f.get(k), float("nan"))) for k in ("x", "y", "alt", "salud"))
                or f["salud"] <= 0):
            r["estado"] = "sin_premio"
            return
        nombre = (str(aspecto.get("nombre", "")) + " " + str(aspecto.get("apellido", ""))).strip()
        q = Persona("civil", f["x"], f["y"], nombre)
        q.tag, q._doble_id = TAG, r["id"]
        for k in FISICOS:
            if k in f:
                setattr(q, k, copy.deepcopy(f[k]))
        for k in ("personaje", "genero", "voz", "nombre_dicho"):
            setattr(q, k, str(aspecto.get(k, "")))
        f = ficha(q)
        guardada = r.get("ficha")
        if isinstance(guardada, dict):
            f.update(copy.deepcopy(guardada))
        edad = int(C.edad(self.p, c["ciclo_vida"]))
        f.update(nombre=str(aspecto.get("nombre", "")), apellido=str(aspecto.get("apellido", "")),
                 genero=q.genero, edad=edad)
        if not isinstance(guardada, dict):
            f["oficio"] = oficio_para(edad, genero=q.genero)
        if edad < 18:
            f["disponible"], f["le_atraen"] = False, ""
        r["ficha"] = copy.deepcopy(f)
        N.cargar_persona(q, c)
        q.activo, q.mapa = True, r["mapa"]
        self.actor = q
        self.p.personas.append(q)

    def actualizar(self, dt):
        # Solo sincroniza representación; los NPC usan el reloj nativo del mundo.
        if not self.vigente():
            return
        if not self.iniciado:
            self.restaurar()
        if self.registro().get("estado") == "vivo" and (
                not self.permitido() or self.registro().get("dueno") != _identidad(self.p)):
            self.retirar()


    def mismo_contacto(self, q, conocido):
        ident = getattr(q, "_doble_id", None)
        if ident:
            return conocido.get("doble_id") == ident
        f = ficha(q)
        return not conocido.get("doble_id") and conocido.get("nombre") == f["nombre"] and conocido.get("oficio") == f["oficio"]

    def marcar_contacto(self, q, conocido):
        if q is self.actor and getattr(q, "_doble_id", None) == self.registro().get("id"):
            conocido["doble_id"] = q._doble_id

    def contacto_vivo(self, contacto):
        ident = contacto.get("doble_id")
        if not ident:
            return True
        r = self.registro()
        return (self.permitido() and r.get("id") == ident and r.get("estado") == "vivo"
                and r.get("dueno") == _identidad(self.p)
                and (self.actor is None or not self.actor.muerto and not getattr(self.actor, "desaparecido", False)))

    def no_responde(self, contacto):
        return tr("{nombre} no responde: ese doble ya no está disponible.").format(nombre=contacto.get("nombre", ""))

    def baja(self, q):
        """El evento letal confirma la única oportunidad de cobrar este identificador."""
        r = self.registro()
        if (not self.vigente() or q is not self.actor or not q.muerto
                or getattr(q, "_doble_id", None) != r.get("id") or r.get("estado") != "vivo"):
            return
        r["estado"] = "sin_premio"
        r["persona"] = N.guardar_persona(q)
        c = C.cuerpo(self.p)
        if (not self.permitido() or r.get("dueno") != c.get("id")
                or self.j.salud <= 0 or c.get("muerto") or c.get("desaparecido")
                or getattr(self.p, "transicion", False)
                or getattr(self.p, "_herencia_consumida", False) or getattr(self.p, "_herencia_iniciada", False)):
            return
        # Se consume antes de notificar niveles: una reentrada no vuelve a pagar.
        r["estado"] = "cobrado"
        r["recibo"] = {"doble": r["id"], "dueno": c["id"],
                       "dia": self.p.dia, "reloj": self.p.reloj}
        r["recibo"]["ganado"] = R.aplicar(self.p, r.get("premio"))
        self.p.son("notificacion", cat="interfaz")
        self.p.decir(tr("Tu doble ha muerto. Recibes una sola vez sus estadísticas beneficiosas y su experiencia de habilidades."))
