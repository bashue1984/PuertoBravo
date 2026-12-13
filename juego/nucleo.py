"""Núcleo permanente: identidades y consentimiento, sin banda ni copias físicas."""
import copy
import math

from . import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from . import posesion_estado as PE, seleccion_robo, nucleo_regalos, nucleo_espiritu
from .i18n import tr
from . import nucleo_lealtad as NL, nucleo_banda as NB
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


@registrar
class Nucleo(Subsistema):
    nombre = "nucleo"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._tiempo)

    def estado(self):
        d = self.j.comunidad.nucleo
        if not isinstance(d, dict):
            d = self.j.comunidad.nucleo = {}
        if not isinstance(d.get("miembros"), dict):
            d["miembros"] = {}
        return d

    def _registrar(self, c, nombre, social=None):
        if (not NE.local(self.p) or not c.get("id") or c.get("id") == C.cuerpo(self.p)["id"] or c.get("muerto")
                or c.get("desaparecido") or NE.historica(self.p, c) is not None):
            return False
        miembros = self.estado()["miembros"]
        r = NE.ficha(self.p, c)
        if r is None:
            r = miembros.setdefault(c["id"], {"id": c["id"], "cuerpo": c["id"], "cuerpos": [], "vinculos": [], "vida": c, "nombre": nombre,
            "desde": self.p.dia, "lealtad": 100, "bendicion": False,
                "visitas_espiritu": 0, "ilimitado": False})
        if social:
            r["social"] = social
        return True

    def acepta(self, q=None, *, social=None, familiar=None):
        """Afecto, amor o confianza existentes; nunca crea romance familiar."""
        p = self.p
        valores = []
        if q is not None:
            f = getattr(q, "ficha", {}) or {}
            valores.extend(f.get(k, 0) for k in ("confianza", "amistad", "afinidad", "amor"))
            social = social or getattr(q, "_vida_social_id", None) or f.get("contacto_id")
            familiar = familiar or getattr(q, "_familia_id", None)
        if social:
            r = p.j.relaciones.get(social, {})
            valores.extend(r.get(k, 0) for k in ("afinidad", "amor", "confianza", "amistad"))
        if familiar:
            r = C.estado(p)["familia"].get(familiar, {})
            valores.extend(r.get(k, 0) for k in ("afecto", "confianza", "amistad"))
            valores.extend(r.get("ficha", {}).get(k, 0) for k in ("confianza", "amistad"))
        return any(isinstance(v, (int, float)) and math.isfinite(v) and v >= 100 for v in valores)

    def agregar(self, q):
        p = self.p
        if not NE.local(p) or not any(a is q for a in N.actores(p)) or not N.humano(q):
            return False
        N._preparar(p, q)
        c = C.cuerpo(p, q)
        if any(a is not q and NE.identidad(p, a) == c["id"] for a in N.actores(p)):
            return False
        social = getattr(q, "_vida_social_id", None)
        f = getattr(q, "ficha", {})
        social = social or (f.get("contacto_id") if isinstance(f, dict) else None)
        if not self.acepta(q) or not self._registrar(c, q.nombre, social):
            return False
        q.hostil = q.agresor = q.provocado = False
        if q.estado == "ataca":
            q.estado = "pasea" if q.bloque is not None else "quieto"
        r = NE.ficha(p, q)
        if getattr(q, "_familia_id", None):
            r["familia"] = q._familia_id
        r["necesidades_id"] = q.necesidades_id
        if NL.vincular(p, q):
            NB.guardar_actor(p, q)
        return True

    def agregar_social(self, pid):
        """Entrada explícita para futuras incorporaciones sociales o religiosas."""
        p = self.p
        if not NE.local(p):
            return False
        pers = p.persona_social(pid)
        r = C.social(p, pid) if pers is not None else None
        if not isinstance(r, dict) or not self.acepta(social=pid):
            return False
        return self._registrar(C.cuerpo(p, r), pers["nombre"], pid)

    def agregar_familiar(self, ident):
        p = self.p
        if not NE.local(p):
            return False
        f = C.estado(p)["familia"].get(ident)
        if not isinstance(f, dict) or not self.acepta(familiar=ident):
            return False
        c = C.cuerpo(p, f)
        if not self._registrar(c, (f.get("nombre", "") + " " + f.get("apellido", "")).strip()):
            return False
        NE.ficha(p, c)["familia"] = ident
        return True

    def religar(self, miembro_id, anterior, nuevo, recibo):
        """Autoriza exactamente una sustitución del cuerpo, sin crear el cuerpo."""
        r = NE.miembros(self.p).get(miembro_id)
        if (not NE.local(self.p) or not isinstance(r, dict) or not isinstance(nuevo, dict)
                or not isinstance(nuevo.get("id"), str) or not nuevo["id"] or nuevo.get("muerto")
                or nuevo.get("desaparecido") or not isinstance(recibo, str) or not recibo):
            return False
        vinculos = r.setdefault("vinculos", [])
        usado = next((v for v in vinculos if v.get("recibo") == recibo), None)
        if usado is not None:
            return usado.get("anterior") == anterior and usado.get("nuevo") == nuevo["id"]
        if r.get("cuerpo", r["id"]) != anterior or nuevo["id"] == anterior or NE.estate(self.p, nuevo):
            return False
        vida = r.get("vida")
        if not isinstance(vida, dict) or vida.get("id") != anterior:
            return False
        copia = copy.deepcopy(nuevo)
        vida.clear()
        vida.update(copia)
        r.setdefault("cuerpos", []).append(anterior)
        r["cuerpo"] = copia["id"]
        vinculos.append({"recibo": recibo, "anterior": anterior, "nuevo": copia["id"]})
        return True

    def bendecir(self, q):
        """Una visita aceptada, no una restauración de partida o de menú."""
        r = NE.ficha(self.p, q)
        if r is None or not self.p.truco_fuente("espiritu_poderes"):
            return False
        r["visitas_espiritu"] = max(0, int(r.get("visitas_espiritu", 0))) + 1
        r["bendicion"] = True
        # Capacidades reales y finitas en la primera visita: no se crean
        # atributos del jugador que Persona no posee.
        if isinstance(q, N.Persona):
            q.salud = max(q.salud, N.salud_referencia(self.p, q))
            q.punteria = max(getattr(q, "punteria", 0), 1.0)
            q.hambre = q.sed = q.sueno = q.suciedad = 0.0
            control = getattr(q, "control_actor", None)
            if isinstance(control, dict):
                control["aliento"] = max(control.get("aliento", 0), 100.0)
            c = C.cuerpo(self.p, q)
            if isinstance(c.get("estres_social"), dict):
                c["estres_social"]["estres"] = 0.0
        if r["visitas_espiritu"] >= 2:
            r["ilimitado"] = True
        NE.necesidades(self.p, q)
        return True

    def conservar_bienes(self, q, datos=None):
        """El patrimonio sigue a nombre del miembro; nunca se genera botín público."""
        r = NE.ficha(self.p, q) or NE.historica(self.p, q)
        if r is None:
            return False
        origen = datos if isinstance(datos, dict) else getattr(q, "__dict__", {})
        bienes = {k: copy.deepcopy(origen[k]) for k in
                  ("dinero", "arma", "tr_bolsillo", "equipo_especial", "encima", "mochila")
                  if k in origen}
        if bienes and "patrimonio" not in r:
            r["patrimonio"] = bienes
        return True

    def _tiempo(self, minutos, dt=0.0):
        if not NE.local(self.p):
            return
        for q in N.actores(self.p):
            if NE.miembro(self.p, q):
                NE.necesidades(self.p, q)

    def opciones_movil(self, Opcion):
        return [Opcion(tr("Núcleo leal"), self.menu,
            ayuda=tr("Invita a personas que quieran unirse; consulta su lealtad y ofrece regalos voluntarios."))] if NE.local(self.p) else []

    def menu(self):
        p, jugador, firma = self.p, self.j, PE.firma(self.p)
        def vigente():
            return (NE.local(p) and p.j is jugador and PE.firma(p) == firma
                    and p.app.pila and p.app.pila[-1] is menu)
        q = seleccion_robo.obtener_seleccion(p) or p.objetivo
        cuerpo = C.cuerpo(p, q).get("id") if any(a is q for a in N.actores(p)) else None
        def agregar():
            if not (vigente() and cuerpo and any(a is q for a in N.actores(p)) and NE.identidad(p, q) == cuerpo):
                return
            if self.agregar(q):
                p.decir(tr("{nombre} se incorpora a tu núcleo leal.").format(nombre=q.nombre), True)
                menu.refrescar(False)
            else:
                p.decir(tr("Esa persona todavía no acepta incorporarse al núcleo."), True)
        def regalos():
            if vigente() and cuerpo and NE.miembro(p, q) and C.cuerpo(p, q).get("id") == cuerpo:
                nucleo_regalos.menu(p, q)
        def invitar(ident, familiar=False):
            if not vigente():
                return
            aceptado = self.agregar_familiar(ident) if familiar else self.agregar_social(ident)
            if aceptado:
                p.decir(tr("La persona acepta incorporarse al núcleo leal."), True)
                menu.refrescar(False)
        def opciones():
            out = [Opcion(tr("Invitar al núcleo a la persona seleccionada"), agregar,
                ayuda=tr("La persona decide unirse si su afecto, amor o confianza ha llegado a cien. La familia conserva su relación familiar y las actividades siguen respetando la edad."))]
            if cuerpo and NE.miembro(p, q):
                out.append(Opcion(tr("Regalos voluntarios con la persona seleccionada"), regalos,
                    ayuda=tr("Ofrecer o aceptar un regalo requiere consentimiento y pertenencias reales. No es un robo.")))
                out.extend(nucleo_espiritu.opciones(p, q, vigente))
            for r in self.estado()["miembros"].values():
                if not isinstance(r, dict):
                    continue
                out.append(Opcion(str(r.get("nombre", "")) + ": " + tr("lealtad permanente")
                    + (", " + tr("capacidades ilimitadas") if r.get("ilimitado") else ""),
                    ayuda=tr("Comparte las protecciones compatibles que tengas activadas. Sus pertenencias siguen siendo suyas.")))
            for pid, relacion in p.j.relaciones.items():
                if self.acepta(social=pid) and NE.contacto(p, pid) is None:
                    pers = p.persona_social(pid)
                    if pers is not None:
                        out.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=pers["nombre"]),
                            lambda pid=pid: invitar(pid)))
            for fid, familiar in C.estado(p)["familia"].items():
                if self.acepta(familiar=fid) and not NE.miembro(p, familiar):
                    out.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=familiar.get("nombre", "")),
                        lambda fid=fid: invitar(fid, True)))
            return out
        menu = Menu(p.app, tr("Núcleo leal"), opciones)
        p.app.abrir(menu)
