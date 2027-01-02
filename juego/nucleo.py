"""Núcleo permanente: identidades y consentimiento, sin banda ni copias físicas."""
import copy
import math
import random

from .estado_infancia import activa as infancia_activa

from . import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE, espiritu_estado as E
from . import posesion_estado as PE, seleccion_robo, nucleo_regalos, nucleo_espiritu
from . import nombres_infancia, pacto_recompensa, aprender_estrella, respuesta_nucleo, cupo_vecinos, cupo_nucleo
from .i18n import tr
from . import bodas_nucleo, cuidados_nucleo, invitaciones_nucleo, invitados_nucleo, marli, modo_banda
from . import afinidad_nucleo as AN, identidad_hablada as IH, listin_nucleo, contactos_vivos as CV, estado_redes
from . import nucleo_lealtad as NL, nucleo_banda as NB, justicia_npc as J
from . import identidad_prision as IP, policia_personal, visita_guardia, telepatia_nucleo
from . import alianza_alienigena as AA, escolta_alienigena, ayuda_alienigena
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


@registrar
class Nucleo(Subsistema):
    nombre = "nucleo"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._tiempo)
        eventos.escuchar("jugador", lambda dt: telepatia_nucleo.paso(self.p))
        eventos.escuchar("evento", lambda cual, datos: telepatia_nucleo.evento(self.p, cual, datos))
        escolta_alienigena.conectar(self.p, eventos)

    def estado(self):
        d = self.j.comunidad.nucleo
        if not isinstance(d, dict):
            d = self.j.comunidad.nucleo = {}
        if not isinstance(d.get("miembros"), dict):
            d["miembros"] = {}
        return d

    def al_cargar(self):
        """Tras instalar la partida local ya se pueden reconocer los cuerpos del núcleo."""
        if NE.local(self.p):
            cupo_nucleo.migrar(self.p)
        # Consultar las invitaciones no debe inicializar una plantilla vacía al cargar.
        datos = self.j.comunidad.nucleo
        bodas = datos.get("matrimonios", ()) if isinstance(datos, dict) else ()
        self._boda_pendiente = any(r.get("invitacion") for r in bodas)
        for q in N.actores(self.p):
            NE.calmar(self.p, q)
            AN.recuperar(self.p, q)

    def visita_tras_boda(self, miembro, sala, pasear):
        return visita_guardia.tras_boda(self.p, miembro, sala, pasear)

    def al_subir_nave(self):
        AA.hogar_aurora.embarcar(self.p, AA.estado(self.p))

    def acuerdo_alienigena(self, cuerpo):
        """Sin postura propia se aplican los requisitos habituales de afecto."""
        lado = (cuerpo or {}).get("bando_alienigena")
        if lado not in ("ayuda", "captura"):
            return None
        return lado == ayuda_alienigena.bando(self.p)

    def coincidencia_alienigena(self, q=None):
        """Una decisión en común basta para unirse. Cambiar de opinión no rompe juramentos."""
        p = self.p
        if not AA._calle(p) or not ayuda_alienigena.bando(p):
            return False
        altas = []
        for actor in ([q] if q is not None else N.actores(p)):
            if (not N.humano(actor) or not self.acuerdo_alienigena(getattr(actor, "ciclo_vida", None))
                    or NE.miembro(p, actor) or actor.hostil or actor.estado in ("ataca", "huye")
                    or getattr(actor, "mapa", None) not in (None, p.mundo.id)
                    or any(getattr(actor, k, False) for k in ("agresor", "provocado", "rehen", "reducido",
                                                              "dormido", "inconsciente", "ko", "t_gas"))
                    or not self.agregar(actor)):
                continue
            altas.append(actor.nombre)
        if altas:
            p.son("notificacion", cat="interfaz")
            p.decir(tr("Por vuestra decisión sobre los alienígenas, se unen a tu núcleo leal: {nombres}.").format(
                nombres=", ".join(altas)), True)
        return bool(altas)

    def _registrar(self, c, nombre, social=None, genero=None, *, actor=None, familiar=None, mapa_mesa=None):
        if (not NE.local(self.p) or not c.get("id") or c.get("id") == C.cuerpo(self.p)["id"] or c.get("muerto")
                or c.get("desaparecido") or NE.historica(self.p, c) is not None):
            return False
        miembros = self.estado()["miembros"]
        r = NE.ficha(self.p, c)
        if r is None:
            if self.acuerdo_alienigena(c) is False:
                return False
            plaza = cupo_nucleo.plaza(self.p, actor, social=social, familiar=familiar, cuerpo=c, mapa_mesa=mapa_mesa)
            if not plaza:
                return False
            r = miembros.setdefault(c["id"], {"id": c["id"], "cuerpo": c["id"], "cuerpos": [], "vinculos": [], "vida": c, "nombre": nombre,
                "desde": self.p.dia, "lealtad": 100, "bendicion": False, "epoca_alta": estado_redes.era(self.p),
                "visitas_espiritu": 0, "ilimitado": False, "mapa_alta": mapa_mesa or cupo_nucleo.mapa(self.p)})
            if plaza == "mesa":
                r["plaza_mesa"] = True
            elif cupo_nucleo.plaza_fija(self.p, c["id"], familiar, social):
                r["plaza_historia"] = r["plaza_fija"] = True
            elif plaza == "infancia":
                r["plaza_infancia"] = True
            elif plaza == "historia":
                r["plaza_historia"] = True
            if infancia_activa(self.p) and C.edad(self.p) < 18:
                nombres_infancia.identificar(self.p, r, actor, genero)
            NE.invalidar_indice(self.p)
        if genero in ("h", "m", "x"):
            r["genero"] = genero
        if social:
            r["social"] = social
        return True

    def acepta(self, q=None, *, social=None, familiar=None, invitante=None):
        """Afecto, amor o confianza existentes; nunca crea romance familiar."""
        p = self.p
        valores = []
        e = getattr(p.j, "ciclo_vida", None) or {}
        ficha = (e.get("familia", {}).get(familiar) if familiar else
                 e.get("sociales", {}).get("social:" + str(social)) if social else None)
        cuerpo = getattr(q, "ciclo_vida", None) or (ficha or {}).get("cuerpo")
        acuerdo = self.acuerdo_alienigena(cuerpo)
        if acuerdo is not None and not NE.miembro(p, cuerpo):
            return acuerdo
        if q is not None:
            if invitante is not None:
                valores.append(invitaciones_nucleo.confianza(p, invitante, q))
            f = getattr(q, "ficha", {}) or {}
            valores.extend(f.get(k, 0) for k in ("confianza", "amistad", "afinidad", "amor", "afecto"))
            valores.append((getattr(q, "ciclo_vida", None) or {}).get("confianza", 0))
            if getattr(q, "de_banda", False):
                valores.append((p.sis.arsenal._ficha(q) or {}).get("lealtad", 0))
            if getattr(q, "tag", None) == "protagonista":
                valores.append((p.vp_otro_de(q) or {}).get("confianza", 0))
            conocido = getattr(q, "conocido", None)
            if conocido and conocido["tipo"] == "social":
                social = conocido["datos"]["id"]
            elif conocido:
                valores.append(conocido["datos"].get("amistad", 0))
            if getattr(q, "prision_id", None):
                valores.append(p.jus_confianza(q.prision_id))
                if getattr(q, "prision_guardia", False):
                    social = IP.clave(q.prision_id)
                    valores.append(f.get("afecto", 0))
                    valores.append(p.j.relaciones.get(social, {}).get("afecto", 0))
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

    def _elige_nucleo(self, c, afinidad):
        # Elección estable por partida y cuerpo. Las invitaciones ordinarias siguen requiriendo cien.
        semilla = str(getattr(self.j, "semilla", 0)) + ":ultima:" + c["id"]
        return afinidad >= 100 or random.Random(semilla).random() < .50 + max(0., afinidad) / 200.

    def ultima_decision(self, c, r=None, q=None):
        """Solo antes de la baja real. No resucita cuerpos ni concede dos oportunidades."""
        p = self.p
        if (not NE.local(p) or not isinstance(c, dict) or not c.get("id") or c.get("muerto")
                or c.get("desaparecido") or c.get("pendiente") or NE.estate(p, c)
                or getattr(q, "muerto", False) or c.get("ultima_decision") is not None):
            return False
        e = C.estado(p)
        if c["id"] == e["jugador"]["id"] or C.canonico(p, c) is not c:
            return False
        grupo = ident = None
        for tipo in ("familia", "sociales", "residentes", "personal_cuidados"):
            ident = next((i for i, f in e.get(tipo, {}).items() if isinstance(f, dict) and f.get("cuerpo") is c), None)
            if ident is not None:
                grupo, r = tipo, e[tipo][ident]
                break
        r = r if isinstance(r, dict) else {}
        if r.get("muerto") or r.get("desaparecido") or r.get("pendiente") or r.get("jugador"):
            return False
        familiar = ident if grupo == "familia" and not E.retorno(p) else None
        social = ident.removeprefix("social:") if grupo == "sociales" else None
        amistad = r.get("origen") == "amistad_infancia" and p.sis.amistad_infancia.registro_actual() is r
        if not (familiar or amistad or infancia_activa(p)
                or social and p.sis.herencias_hogares.familiar(grupo, ident, r)):
            return False
        ficha = getattr(q, "ficha", None) or {}
        social = social or getattr(q, "_vida_social_id", None) or ficha.get("contacto_id")
        valores = [0.]
        for fuente in (r, r.get("ficha"), ficha, p.j.relaciones.get(social)):
            if isinstance(fuente, dict):
                valores.extend(fuente.get(k, 0.) for k in ("afecto", "amor", "amistad", "afinidad", "confianza"))
        if amistad:
            valores.append(self.j.infancia.datos.get("amistad", 0))
        afinidad = max(v for v in valores if isinstance(v, (int, float)) and math.isfinite(v))
        nombre = (r.get("nombre") or getattr(q, "nombre", None) or tr("Una persona"))
        if (familiar or amistad) and r.get("apellido"):
            nombre += " " + r["apellido"]
        if not self._elige_nucleo(c, afinidad):
            c["ultima_decision"] = "rechaza"
            if familiar or amistad:
                p.decir(tr("{nombre} decide despedirse sin unirse al núcleo.").format(nombre=nombre), True)
            return False
        if not self._registrar(c, nombre, social, r.get("genero") or IH.genero(q), actor=q, familiar=familiar):
            return False
        miembro = NE.ficha(p, c)
        if familiar:
            miembro["familia"] = familiar
        c["ultima_decision"] = "acepta"
        if not nucleo_espiritu.entrar(p, c, "ultima_decision"):
            self.estado()["miembros"].pop(c["id"], None)
            NE.invalidar_indice(self.p)
            c.pop("ultima_decision", None)
            return False
        if q is not None:
            q.hostil = q.agresor = q.provocado = False
            if q.estado == "ataca":
                q.estado = "quieto"
            if NL.vincular(p, q):
                NB.guardar_actor(p, q)
        if r:
            r["salud"] = max(1., getattr(q, "salud", 100.))
        p.decir(tr("{nombre} elige unirse a tu núcleo como espíritu.").format(nombre=nombre), True)
        return True

    def agregar(self, q, *, invitante=None, mapa_mesa=None):
        p = self.p
        if not NE.local(p) or not any(a is q for a in N.actores(p)) or not N.humano(q):
            return False
        if getattr(q, "prision_id", None):
            if getattr(q, "prision_guardia", False):
                return self._agregar_guardia(q, mapa_mesa=mapa_mesa)
            return self.agregar_preso(q.prision_id, q, mapa_mesa=mapa_mesa)
        N._preparar(p, q)
        c = C.cuerpo(p, q)
        if any(a is not q and NE.identidad(p, a) == c["id"] for a in N.actores(p)):
            return False
        social = getattr(q, "_vida_social_id", None)
        f = getattr(q, "ficha", {})
        social = social or (f.get("contacto_id") if isinstance(f, dict) else None)
        if self.acuerdo_alienigena(c) and (q.hostil or q.estado in ("ataca", "huye")):
            return False
        if not self.acepta(q, invitante=invitante) or not self._registrar(c, q.nombre, social, IH.genero(q), actor=q, mapa_mesa=mapa_mesa):
            return False
        q.hostil = q.agresor = q.provocado = False
        if q.estado == "ataca":
            q.estado = "pasea" if q.bloque is not None else "quieto"
        NE.calmar(p, q)
        r = NE.ficha(p, q)
        NE.reconocer(p, q, r)
        if q.tipo == "policia":
            r["recoge_placas"] = True
        if isinstance(f, dict) and f.get("le_atraen"):
            r["perfil_boda"] = {k: f[k] for k in ("disponible", "le_atraen", "genero", "quiere_casarse",
                                "interes", "quiere_pareja", "acepta_otras_parejas",
                                "acepta_otras_bodas", "parentesco", "solo_amigos") if k in f}
        if getattr(q, "_familia_id", None):
            r["familia"] = q._familia_id
        r["necesidades_id"] = q.necesidades_id
        listin_nucleo.recordar_pasaje(p, q)
        if policia_personal.leal(p, q):
            policia_personal.desligar(p, q)
        if NL.vincular(p, q):
            NB.guardar_actor(p, q)
        return True

    def _agregar_guardia(self, q, *, mapa_mesa=None):
        """Conserva el puesto y el mismo cuerpo de Monteferro, sin crear un preso ni un escolta."""
        p, ident = self.p, q.prision_id
        s = getattr(p, "_combate_interior", None)
        c = IP.expediente(p, ident).get("cuerpo")
        if (not c or c is not q.ciclo_vida or not hasattr(s, "internos_moviles") or not p.app.pila
                or not s.vigente_en(p.app.pila[-1]) or not s.disponible(q) or not IP.disponible(p, ident)
                or q.hostil or q.estado == "ataca" or IP.del_nucleo(p, ident) or not self.acepta(q)):
            return False
        if not self._registrar(c, q.nombre, genero=IH.genero(q), mapa_mesa=mapa_mesa):
            return False
        N._preparar(p, q)
        NE.ficha(p, c).update(prision_id=ident, necesidades_id=q.necesidades_id, recoge_placas=True)
        s.respetar_lealtad(q)
        return True

    def agregar_preso(self, ident, seleccionado=None, *, mapa_mesa=None):
        """El patio y la selección física invitan a la misma persona, sin darle un segundo puesto."""
        p = self.p
        if (not NE.local(p) or not IP.actividad(p) or p.jus_aislado() or PE.activa(p)
                or p.jus_confianza(ident) < 100 or IP.del_nucleo(p, ident)):
            return False
        x = next((x for x in p.jus_presos_modulo() if x["id"] == ident), None)
        if x is None:
            return False
        r = IP.registro(p, x)
        c = r["cuerpo"]
        escena = getattr(p, "_combate_interior", None)
        q = next((q for q in getattr(escena, "gente", ()) if getattr(q, "prision_id", None) == ident), None)
        if seleccionado is not None and seleccionado is not q:
            return False
        if q is not None:
            if (not N.humano(q) or NE.identidad(p, q) != c["id"] or q.hostil or getattr(q, "ko", 0) > 0
                    or any(getattr(q, k, False) for k in ("reducido", "rehen", "dormido", "inconsciente", "t_gas"))):
                return False
            N._preparar(p, q)
        if not self._registrar(c, x["nombre"], genero=x.get("genero"), mapa_mesa=mapa_mesa):
            return False
        miembro = NE.ficha(p, c)
        miembro["prision_id"] = ident
        if q is not None:
            miembro["necesidades_id"] = q.necesidades_id
            q.ciclo_vida = c
            q.ficha = dict(q.ficha, banda="")
            q.hostil = q.agresor = q.provocado = False
        if x["oficio"] == "banda":
            d = p.jus()
            d["contactos"] = [i for i in d["contactos"] if i != ident]
        return True

    def agregar_anfitrion(self, ident, nombre, hijo):
        """Los anfitriones sin actor físico conservan una identidad estable al guardar."""
        p = self.p
        if not NE.local(p) or NE.miembro(p, ident):
            return False
        if hijo is not None:
            if (not any(x is hijo for x in p.fam_hijos()) or hijo.get("muerto") or hijo.get("desaparecido")
                    or hijo.get("carino", 0) < 100 or ident != "hogar:hijo:" + str(hijo["id"])):
                return False
            edad = p.fam_anios(hijo)
        elif ident == "visita:marli" and p.j.marli.conocida and p.j.marli.amistad >= 100:
            if marli.CONTACTO in p.j.relaciones:
                registro = C.social(p, marli.CONTACTO)
                if not registro or registro["cuerpo"].get("id") != ident:
                    return False
                return self._registrar(registro["cuerpo"], nombre, marli.CONTACTO, "m")
            edad = 30
        else:
            return False
        return self._registrar(C.nuevo_cuerpo(p, edad, ident), nombre, genero=hijo.get("genero") if hijo else "m")

    def agregar_social(self, pid, *, mapa_mesa=None):
        """Entrada explícita para futuras incorporaciones sociales o religiosas."""
        p = self.p
        if not NE.local(p):
            return False
        pers = p.persona_social(pid)
        r = C.social(p, pid) if pers is not None else None
        if not isinstance(r, dict) or not self.acepta(social=pid):
            return False
        return self._registrar(C.cuerpo(p, r), pers["nombre"], pid, pers.get("genero"), mapa_mesa=mapa_mesa)

    def agregar_familiar(self, ident, *, mapa_mesa=None):
        p = self.p
        if not NE.local(p):
            return False
        f = C.estado(p)["familia"].get(ident)
        if not isinstance(f, dict) or not self.acepta(familiar=ident):
            return False
        c = C.cuerpo(p, f)
        if not self._registrar(c, (f.get("nombre", "") + " " + f.get("apellido", "")).strip(), genero=f.get("genero"), familiar=ident, mapa_mesa=mapa_mesa):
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
        NE.invalidar_indice(self.p)
        vinculos.append({"recibo": recibo, "anterior": anterior, "nuevo": copia["id"]})
        return True

    def bendecir(self, q):
        """Una visita aceptada, no una restauración de partida o de menú."""
        r = NE.ficha(self.p, q)
        if r is None or not (self.p.truco_fuente("espiritu_poderes") or E.poderes(self.p)):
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
        visita_guardia.relevo(self.p, minutos)
        telepatia_nucleo.paso(self.p)
        if minutos > 0:
            for iniciativa in (respuesta_nucleo.paso, aprender_estrella.paso):
                mensaje = iniciativa(self.p, minutos)
                if mensaje:
                    telepatia_nucleo.recordar(self.p, mensaje)
                    if self.p.cfg["avisos_ayuda"]:
                        self.p.decir(mensaje, prioridad="secundario")
        if minutos > 0 and NE.miembros(self.p):
            for iniciativa in (bodas_nucleo.iniciativas, invitaciones_nucleo.paso):
                mensaje = iniciativa(self.p, minutos)
                if mensaje:
                    telepatia_nucleo.recordar(self.p, mensaje)
                    self.p.decir(mensaje, prioridad="secundario")
        if minutos > 0 and len(NE.miembros(self.p)) > 1 and self.p.t >= getattr(self, "_proxima_ronda", 0.):
            from . import ronda_social
            self._proxima_ronda = self.p.t + 10.
            ronda_social.fuera(self.p)
        AA.paso(self.p, dt)
        for q in N.actores(self.p):
            if NE.miembro(self.p, q):
                NE.calmar(self.p, q)
                NE.necesidades(self.p, q)
            elif (getattr(q, "ciclo_vida", None) or {}).get("bando_alienigena"):
                self.coincidencia_alienigena(q)

    def contacto_alienigena(self):
        return AA.interactuar(self.p)

    def conversion_alienigena(self):
        return AA.conversion(self.p)

    def opciones_movil(self, Opcion):
        if not NE.local(self.p):
            return []
        ops = [Opcion(tr("Núcleo leal"), self.menu,
            ayuda=tr("Invita a personas que quieran unirse; consulta su lealtad y ofrece regalos voluntarios."))]
        if AA.disponible(self.p):
            ops.append(AA.opcion(self.p))
        return ops

    def menu(self, *, incluir_mando=True):
        p, jugador, firma = self.p, self.j, PE.firma(self.p)
        def vigente():
            return (NE.local(p) and p.j is jugador and PE.firma(p) == firma
                    and p.app.pila and p.app.pila[-1] is menu)
        q = seleccion_robo.obtener_seleccion(p) or p.objetivo
        cuerpo = C.cuerpo(p, q).get("id") if any(a is q for a in N.actores(p)) else None
        def agregar():
            if not (vigente() and cuerpo and any(a is q for a in N.actores(p)) and NE.identidad(p, q) == cuerpo):
                return
            if not cupo_vecinos.puede_socializar(p, q):
                return p.decir(cupo_vecinos.aviso(), True)
            if self.agregar(q):
                p.decir(tr("{nombre} se incorpora a tu núcleo leal.").format(nombre=q.nombre), True)
                menu.refrescar(False)
            else:
                if self.acuerdo_alienigena(getattr(q, "ciclo_vida", None)) is False:
                    return p.decir(tr("No compartís la misma postura sobre los alienígenas."), True)
                p.decir(tr("Esa persona todavía no acepta incorporarse al núcleo."), True)
        def regalos():
            if vigente() and cuerpo and NE.miembro(p, q) and C.cuerpo(p, q).get("id") == cuerpo:
                nucleo_regalos.menu(p, q)
        def llamar(actor):
            if vigente():
                from . import menus_charla
                menus_charla.llamar_nucleo(p, actor)
        def invitar(ident, familiar=False):
            if not vigente():
                return
            if not cupo_vecinos.puede_socializar(p, familiar=ident if familiar else None, social=None if familiar else ident):
                return p.decir(cupo_vecinos.aviso(), True)
            aceptado = self.agregar_familiar(ident) if familiar else self.agregar_social(ident)
            if aceptado:
                p.decir(tr("La persona acepta incorporarse al núcleo leal."), True)
                menu.refrescar(False)
        def opciones():
            out = [Opcion(tr("Invitar al núcleo a la persona seleccionada"), agregar,
                ayuda=tr("La persona decide unirse si su afecto, amor o confianza ha llegado a cien. La familia conserva su relación familiar y las actividades siguen respetando la edad."))]
            if not cupo_vecinos.puede_socializar(p, q) or (cuerpo and NE.miembro(p, q)):
                out = []
            out.extend(pacto_recompensa.opciones(p, vigente))
            out.extend(telepatia_nucleo.opcion(p, lambda: menu))
            out.append(cupo_vecinos.opcion(p, vigente, Menu, Opcion))
            if NE.miembros(p):
                out.append(cuidados_nucleo.opcion(p, vigente))
                out.append(aprender_estrella.opcion_todos(p, vigente))
            if incluir_mando:
                out.extend(modo_banda.selector(p, lambda: menu))
            if p.vida_sentimental() and C.adulto(p):
                out.append(Opcion(tr("Matrimonios del núcleo"), lambda: vigente() and bodas_nucleo.menu(p),
                    ayuda=tr("Consulta todas las bodas, propón matrimonio o deja que los miembros elijan a sus parejas.")))
                out.append(invitados_nucleo.opcion(p, lambda: menu))
                out.append(invitados_nucleo.asistencia(p, lambda: menu))
                out.extend(invitados_nucleo.relatos(p, lambda: menu))
                out.extend(invitados_nucleo.lista(p, lambda: menu))
            if cuerpo and NE.miembro(p, q):
                out.append(Opcion(tr("Regalos voluntarios con la persona seleccionada"), regalos,
                    ayuda=tr("Ofrecer o aceptar un regalo requiere consentimiento y pertenencias reales. No es un robo.")))
                out.extend(nucleo_espiritu.opciones(p, q, vigente))
            presentes = {NE.identidad(p, a): a for a in N.actores(p) if not getattr(a, "prision_id", None)}
            for r in self.estado()["miembros"].values():
                if not isinstance(r, dict):
                    continue
                actor = presentes.get(r.get("cuerpo") or r.get("id"))
                nombre, llamada = r.get("nombre", ""), None
                if CV.disponible_nucleo(p, r):
                    nombre = listin_nucleo.etiqueta(p, r)
                    if actor and not r.get("familia") and not r.get("prision_id") and not listin_nucleo.social(p, r):
                        llamada = lambda a=actor: llamar(a)
                    else:
                        llamada = listin_nucleo.accion(p, r, lambda: menu)
                nivel = J.nivel(p, actor) if actor else 0
                gustos = AN.preferencia(p, r, actor)
                identidad = IH.describir(nombre, IH.del_nucleo(p, r))
                out.append(Opcion(identidad + (". " + gustos + " " if gustos else ": ") + tr("lealtad permanente")
                    + (", " + tr("capacidades ilimitadas") if r.get("ilimitado") else "")
                    + (". " + tr("Nivel de búsqueda: {nivel} de {maximo}.").format(nivel=nivel, maximo=J.nivel_por_puntos(J.limite_puntos())).rstrip(".") if nivel else "")
                    + (". " + tr("Llamarle por teléfono") if llamada else ""), llamada,
                    ayuda=tr("Comparte las protecciones compatibles que tengas activadas. Sus pertenencias siguen siendo suyas.")))
            for pid, relacion in p.j.relaciones.items():
                if self.acepta(social=pid) and NE.contacto(p, pid) is None and cupo_vecinos.puede_socializar(p, social=pid):
                    pers = p.persona_social(pid)
                    if pers is not None:
                        out.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=IH.describir(pers["nombre"], pers.get("genero"))),
                            lambda pid=pid: invitar(pid), ayuda=tr("Invita a esta persona a compartir la protección del núcleo y conservar sus pertenencias.")))
            for fid, familiar in C.estado(p)["familia"].items():
                if self.acepta(familiar=fid) and not NE.miembro(p, familiar) and cupo_vecinos.puede_socializar(p, familiar=fid):
                    out.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=IH.describir(familiar.get("nombre", ""), familiar.get("genero"))),
                        lambda fid=fid: invitar(fid, True), ayuda=tr("Invita a esta persona a compartir la protección del núcleo y conservar sus pertenencias.")))
            return out
        menu = Menu(p.app, tr("Núcleo leal"), opciones)
        p.app.abrir(menu)
