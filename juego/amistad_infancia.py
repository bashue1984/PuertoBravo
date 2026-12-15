"""Una amistad del prólogo, con cuerpo social y pertenencias canónicos."""
import copy
import random

from . import ciclo_vida as C, necesidades_npc as N, gente
from . import nucleo_estado as NE, nucleo_espiritu as NS, amistad_paseo as AP
from .entidades import Persona
from .subsistemas import Subsistema, registrar
from .i18n import tr

TAG = "amistad_infancia"


def _vivo(r):
    c = r.get("cuerpo", {})
    return not any(f.get(k) for f in (r, c) for k in ("muerto", "desaparecido"))


@registrar
class AmistadInfancia(Subsistema):
    nombre = "amistad_infancia"

    def __init__(self, p):
        super().__init__(p)
        self.actor = None
        self.registro = None
        self.paseo = AP.Paseo(self)

    def conectar(self, eventos):
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("antes_cambiar_mapa", self.guardar)
        eventos.escuchar("mapa_cargado", self.restaurar)
        eventos.escuchar("antes_cambiar_vista_actor", self._vista_antes)
        eventos.escuchar("vista_actor_cargada", self._vista_despues)
        eventos.escuchar("nucleo_espiritu_cambia", self._forma)
        eventos.escuchar("dia_nuevo", self._dia)

    @property
    def datos(self):
        return self.j.infancia.datos

    def vigente(self):
        return C.local(self.p) and self.p.app.partida is self.p

    def reglas(self):
        return next((f for f in self.p.datos.get("infancia_amistad", [])
                     if f.get("id") == "reencuentro"), {})

    def registro_actual(self):
        d = self.datos.get("amistad_persona")
        if not isinstance(d, dict) or not isinstance(d.get("id"), str):
            return None
        r = C.estado(self.p)["sociales"].get("social:" + d["id"])
        return r if (isinstance(r, dict) and r.get("origen") == TAG
                     and r.get("protagonista") == d.get("protagonista")) else None

    def preparar(self):
        """Migra solo la amistad narrativa: no inventa actividades ni afinidad."""
        if not self.vigente() or not self.datos or not self.reglas():
            return None
        if "amistad_persona" in self.datos:
            return self.registro_actual()  # un registro roto no autoriza otro cuerpo
        p = self.p
        origen = C.cuerpo(p)["id"]
        ident = "amistad_infancia:" + origen
        clave = "social:" + ident
        e = C.estado(p)
        if clave in e["sociales"] or ident in self.j.relaciones:
            return None
        l = p.lugares.get(self.reglas().get("lugar", "bar_gaviota"))
        if l is None:
            return None
        azar = random.Random(str(getattr(self.j, "semilla", 0)) + ":" + ident)
        genero = azar.choice("hm")
        nombre = azar.choice(gente.nombres(genero))
        apellido = azar.choice(gente.lista("apellidos"))
        cuerpo = C.nuevo_cuerpo(p, C.edad(p), clave)
        r = {"id": clave, "nombre": nombre, "apellido": apellido, "genero": genero,
             "origen": TAG, "protagonista": origen, "cuerpo": cuerpo,
             "lugar": l.id, "mapa": l.mapa, "muerto": False, "salud": 50.,
             "arma": None, "fisico": {"dinero": 0, "tr_robo_tomado": True,
                 "tr_bolsillo": {"dinero": 0, "objetos": [], "municion": 0}}}
        e["sociales"][clave] = r
        self.datos["amistad_persona"] = {"id": ident, "protagonista": origen}
        return r

    def actividad(self, ficha):
        if ficha.get("tipo") in ("amistad", "nota") and self.datos.get("fase") == "infancia":
            r = self.preparar()
            if r is not None and _vivo(r):
                r["amistad_conocida"] = True
                r["afecto"] = min(100, max(0, r.get("afecto", 0), self.datos.get("amistad", 0)))

    def liberar(self):
        """Solo la transición inicial del prólogo puede programar el encuentro."""
        p, d = self.p, self.datos
        if (not self.vigente() or d.get("fase") != "adulta" or not d.get("historia_iniciada")
                or p.jus_preso() or d.get("amistad_liberada")):
            return False
        r = self.preparar()
        if r is None:
            return False
        pid = d["amistad_persona"]["id"]
        relacion = self.j.relaciones.get(pid)
        if relacion is not None and (not isinstance(relacion, dict)
                or relacion.get("contacto", {}).get("id") != pid
                or relacion.get("contacto", {}).get("origen") != TAG):
            return False
        d["amistad_liberada"] = {"id": r["id"], "dia": p.dia}
        if not _vivo(r) or r["cuerpo"]["edad_dias"] < 18 * C.ANIO:
            return False
        if pid not in self.j.relaciones:
            contacto = {"id": pid, "nombre": r["nombre"], "apellido": r["apellido"],
                "genero": r["genero"], "edad": int(r["cuerpo"]["edad_dias"] / C.ANIO),
                "lugar": r["lugar"], "desc": tr(self.reglas().get("descripcion", "")),
                "origen": TAG}
            afinidad = max(0., min(100., float(d.get("amistad", 0))))
            self.j.relaciones[pid] = {"estado": "conocida", "afinidad": afinidad,
                                      "ultimo": p.dia, "hoy": {}, "contacto": contacto}
            r["ficha"] = {"nombre": r["nombre"], "apellido": r["apellido"],
                "genero": r["genero"], "edad": contacto["edad"], "oficio": tr("Amistad de la infancia"),
                "caracter": "amable", "confianza": afinidad, "frases": 0,
                "disponible": False, "le_atraen": "", "invitado": False, "limosna": False,
                "presentado": True, "ofendido": False, "contacto_id": pid}
        self.restaurar()
        p.decir(tr(self.reglas().get("salida", "")).format(
            nombre=r["nombre"], lugar=p.lugares[r["lugar"]].nombre), True)
        return True

    def _actuales(self, r):
        """Incluye cadáveres y avatares interiores, sin adoptar por nombre."""
        p = self.p
        escena = getattr(p, "_combate_interior", None)
        lista = list(p.personas) + list(getattr(escena, "gente", ()))
        contexto = getattr(escena, "_contexto", None)
        if contexto:
            lista += list(contexto[0].get("personas", ()))
        lista += [q for v in p.vehiculos for q in getattr(v, "pasajeros", ())]
        resultado = []
        for q in lista:
            if (isinstance(q, Persona) and q not in resultado
                    and (getattr(q, "ciclo_vida", None) or {}).get("id") == r["cuerpo"]["id"]):
                resultado.append(q)
        return resultado

    def guardar(self):
        self.paseo.guardar()
        r, q = self.registro_actual(), self.actor
        if not self.vigente() or r is None or r is not self.registro or q is None:
            return
        if self._actuales(r) != [q] or q.ciclo_vida is not r["cuerpo"]:
            return  # un avatar ausente no sobrescribe al dueño real
        fisico = N.guardar_persona(q)
        fisico.pop("ciclo_vida", None)
        x, y = N.posicion_guardada(self.p, q)
        r.update(fisico=fisico, salud=max(0., q.salud), arma=q.arma,
                 muerto=bool(q.muerto) or r.get("muerto", False), x=x, y=y,
                 mapa=getattr(self.p, "_necesidades_mapa_exterior", None) or self.p.mundo.id,
                 ficha=copy.deepcopy(q.ficha))
        r["base"] = {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)}

    def restaurar(self):
        self.paseo.preparar_mapa()
        p, r = self.p, self.registro_actual()
        if (not self.vigente() or r is None or not self.datos.get("amistad_liberada")
                or not _vivo(r) or r.get("salud", 0) <= 0 or r["cuerpo"]["edad_dias"] < 18 * C.ANIO):
            return None
        pid = self.datos["amistad_persona"]["id"]
        contacto = self.j.relaciones.get(pid, {}).get("contacto")
        if not isinstance(contacto, dict) or contacto.get("id") != pid:
            return None
        # El núcleo puede cambiar el cuerpo conservando esta identidad social.
        r["cuerpo"] = C.cuerpo(p, r)
        existentes = self._actuales(r)
        if len(existentes) > 1:
            return None
        if existentes:
            q = existentes[0]
            if getattr(q, "_vida_social_id", None) != pid:
                return None
            q.ciclo_vida = r["cuerpo"]
        else:
            if r.get("mapa") != p.mundo.id:
                self.actor, self.registro = None, None
                return None
            if self.actor is not None and self.registro is r:
                return None  # una desaparición sin transición no autoriza clonarlo
            # Si otra custodia guarda al mismo miembro, no reaparece en el bar.
            miembro = NE.contacto(p, pid)
            if miembro and miembro.get("banda"):
                return None
            l = p.lugares.get(r["lugar"])
            if l is None:
                return None
            q = Persona("civil", r.get("x", l.x), r.get("y", l.y), r["nombre"])
            for k, valor in r.get("base", {}).items():
                if k in N._BASE:
                    setattr(q, k, copy.deepcopy(valor))
            N.cargar_persona(q, r["fisico"])
            q.ciclo_vida, q.salud, q.arma = r["cuerpo"], r["salud"], r.get("arma")
            q.tag, q.estado = TAG, r.get("base", {}).get("estado", "quieto")
            q._vida_social_id = pid
            q.apellido, q.genero = r["apellido"], r["genero"]
            q.ficha = copy.deepcopy(r["ficha"])
            if "necesidades_lugar" not in r["fisico"]:
                q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
            N._preparar(p, q)
            p.personas.append(q)
        self.actor, self.registro = q, r
        if self.p.acompanante is not None and self.p.acompanante.get("amistad_recibo"):
            self.paseo.paso(self.p.acompanante)
        self._edad(r)
        return q

    def presencia(self, pers):
        """Presencia física del reencuentro, independiente del horario sorteado."""
        r = self.registro_actual()
        if r is None or pers.get("id") != self.datos.get("amistad_persona", {}).get("id"):
            return None
        if not self.datos.get("amistad_liberada") or not _vivo(r):
            return False
        q = self.restaurar()
        l = self.p.lugares.get(r.get("lugar"))
        if l is None:
            return False
        if q is not None:
            mapa = getattr(self.p, "_necesidades_mapa_exterior", None) or self.p.mundo.id
            return (not q.muerto and mapa == l.mapa and q.necesidades_lugar == l.id
                    and q.necesidades_mapa == l.mapa
                    and not any(q in getattr(v, "pasajeros", ()) for v in self.p.vehiculos))
        if self.p.mundo.id == r.get("mapa"):
            return False  # custodia local ausente o ambigua, no presencia supuesta
        f = r.get("fisico", {})
        return (r.get("mapa") == l.mapa and f.get("necesidades_lugar", l.id) == l.id
                and f.get("necesidades_mapa", l.mapa) == l.mapa)

    def _edad(self, r):
        edad = int(r["cuerpo"]["edad_dias"] / C.ANIO)
        contacto = self.j.relaciones.get(self.datos["amistad_persona"]["id"], {}).get("contacto")
        if isinstance(contacto, dict):
            contacto["edad"] = edad
        if isinstance(r.get("ficha"), dict):
            r["ficha"]["edad"] = edad
        if self.actor is not None and self.registro is r:
            self.actor.ficha["edad"] = edad

    def _dia(self, dia):
        r = self.registro_actual()
        if r is not None:
            self._edad(r)

    def _vista_antes(self, actor, origen, destino, recibo):
        self.guardar()

    def _vista_despues(self, actor, origen, destino, recibo):
        self.restaurar()

    def _forma(self, miembro, cuerpo, recibo, forma):
        r = self.registro_actual()
        miembro_actual = NE.contacto(self.p, self.datos.get("amistad_persona", {}).get("id"))
        if (r is None or miembro_actual is None or miembro_actual.get("id") != miembro
                or miembro_actual.get("vida") is not r["cuerpo"] or r["cuerpo"].get("id") != cuerpo
                or miembro_actual.get("espiritual", {}).get("recibo") != recibo):
            return
        self.paseo.cambio_cuerpo()
        actuales = self._actuales(r)
        if actuales:
            self.guardar()
        else:
            fila = {"salud": r["salud"], "cuerpo": r["fisico"]}
            NS._sanar_fila(fila)
            r["salud"] = fila["salud"]
        self._edad(r)
