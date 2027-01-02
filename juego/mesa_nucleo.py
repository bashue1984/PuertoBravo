"""Reunión del truco de propiedades. Se invita a personas, nunca a plazas de trabajo vacías."""
from . import ciclo_vida as C, contactos_vivos as CV, cupo_nucleo as CN
from . import nombres_titular, recambios_lozano as RL, equipo_especial, estres_personas, identidad_prision as IP
from . import justicia, necesidades_npc as N, nucleo_estado as NE, oferta_propietario as OP
from . import plantas_comerciales as PL, sucesion_laboral, tiempo_juntos as TJ
from . import encuentros, mesa_plantilla, mesa_sedes
from .i18n import tr


def _disponible(r):
    return (isinstance(r, dict) and (not isinstance(r.get("salud"), (int, float)) or r["salud"] > 0)
            and r.get("estado") not in ("ataca", "huye")
            and not any(r.get(k) for k in ("muerto", "desaparecido", "pendiente", "hostil", "ofendido",
                       "dormido", "inconsciente", "ko", "t_gas", "reducido", "rehen")))


def _subir(ficha, campo):
    """Agrupa las rondas de diez puntos. No reduce valores que ya superan el máximo."""
    if isinstance(ficha, dict) and (ficha.get(campo) is None or
                                    isinstance(ficha[campo], (int, float)) and ficha[campo] < 100):
        ficha[campo] = 100


def _convivir(p, c, r, q, social, familiar):
    _subir(c, "confianza")
    _subir(r, "confianza")
    _subir(r, "amistad")
    if familiar:
        _subir(r, "afecto")
    ficha = getattr(q, "ficha", None) if q else r.get("ficha")
    _subir(ficha, "confianza")
    for datos in (ficha, r):
        if isinstance(datos, dict):
            for k in ("afecto", "amistad", "afinidad"):
                if k in datos:
                    _subir(datos, k)
    if social:
        relacion = p.relacion(social)
        _subir(relacion, "afinidad")
        _subir(relacion, "confianza")
        relacion["ultimo"] = p.dia
    if q is not None:
        ident = getattr(q, "prision_id", None)
        if ident:
            p.jus_sumar_confianza(ident, max(0, 100 - p.jus_confianza(ident)))
        if q.tag == "protagonista":
            _subir(p.vp_otro_de(q), "confianza")
        # Cinco comidas y cinco ratos juntos bastan incluso al empezar desde cero.
        for _ in range(5):
            TJ._aliviar(p, q, True)
            TJ._aliviar(p, q, False)
    elif p.vida_realista():
        for k in ("hambre", "sed"):
            if k in r:
                r[k] = 0.


class _Mesa:
    def __init__(self, p):
        self.p = p
        self.vistos = {C.cuerpo(p)["id"]}
        if (p.j.caza or {}).get("id") == RL.BUSCADO:
            self.vistos.add(RL.VIDA)
        self.comensales = self.altas = self.extras = 0
        self.familia = C.estado(p)["familia"]
        self.contactos = {k["vida_id"]: k for k in CV.conocidos(p) if k.get("vida_id")}

    def invitar(self, c, r, nombre, mapa, *, q=None, social=None, familiar=None, genero=None):
        p, n = self.p, self.p.sis.nucleo
        ident = c.get("id") if isinstance(c, dict) else None
        if not ident or ident in self.vistos:
            return
        self.vistos.add(ident)
        m = NE.ficha(p, c)
        if (not nombre or not _disponible(c) or not _disponible(r) or NE.historica(p, c)
                or (not m and n.acuerdo_alienigena(c) is False)):
            return
        if social:
            pers = p.persona_social(social)
            relacion = p.j.relaciones.get(social)
            if (not pers or not CV.conocido(p, {"social_id": social}) or relacion and p.hielo_ex(relacion)
                    or p.sis.agresion_social.rechazo_txt(social, pers)):
                return
        _convivir(p, c, r, q, social, familiar)
        if ident in self.contactos:
            _subir(self.contactos[ident], "amistad")
        self.comensales += 1
        if m:
            return
        origen = mapa if mapa in p.mapas else CN.mapa(p)
        if q is not None:
            alta = n.agregar(q, mapa_mesa=origen)
        elif familiar:
            alta = n.agregar_familiar(familiar, mapa_mesa=origen)
        elif social:
            alta = n.agregar_social(social, mapa_mesa=origen)
        else:
            alta = n._registrar(c, nombre, genero=genero, mapa_mesa=origen)
        if alta:
            m = NE.ficha(p, c)
            self.altas += 1
            self.extras += bool(m and m.get("plaza_mesa"))

    def presentes(self):
        p = self.p
        for q in list(N.actores(p)):
            if q is getattr(p, "caza_obj", None) and (p.j.caza or {}).get("id") == RL.BUSCADO:
                continue
            f = getattr(q, "ficha", None) or {}
            conocido = getattr(q, "conocido", None) or {}
            familiar = getattr(q, "_familia_id", None)
            pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
            if conocido.get("tipo") == "social":
                pid = conocido["datos"]["id"]
            preso = getattr(q, "prision_id", None)
            if (not _disponible(vars(q)) or not _disponible(f) or conocido.get("agredido") is not None
                    or equipo_especial.incapacitado(p, q) or preso and not IP.disponible(p, preso)):
                self.vistos.add(NE.identidad(p, q))
                continue
            c = C.cuerpo(p, q)
            r = self.familia.get(familiar) or conocido.get("datos") or self.contactos.get(c["id"]) or f
            if pid and not preso:
                r = C.social(p, pid) or r
            self.invitar(c, r, q.nombre, CN.mapa(p), q=q, social=None if preso else pid, familiar=familiar)

    def social(self, pid):
        p = self.p
        if not pid or pid.startswith("prision:") or not CV.conocido(p, {"social_id": pid}):
            return
        r = C.social(p, pid)
        if r and CV.disponible(p, r):
            self.invitar(r["cuerpo"], r, r.get("nombre"), self.mapa(r), social=pid)

    def mapa(self, r):
        l = self.p.lugares.get(r.get("lugar"))
        return l.mapa if l else r.get("mapa")

    def personas(self):
        p = self.p
        for k, r in list(self.familia.items()):
            if CV.disponible(p, r):
                self.invitar(r["cuerpo"], r, r.get("nombre"), self.mapa(r), familiar=k)
        for clave, r in C.estado(p).get("personal_lugares", {}).items():
            self.personal(clave, r)
        for pid in list(p.j.relaciones):
            self.social(pid)
        # Hay personas fijas en los establecimientos aun sin cita ni contacto previo.
        if p.vida_sentimental():
            for ficha in p.dato_adulto("personas"):
                pid = ficha.get("id")
                if (pid and pid not in p.j.relaciones and ficha.get("lugar") in p.lugares
                        and not encuentros.retenida(p, ficha)):
                    self.social(pid)
        for r in CV.conocidos(p):
            if r.get("social_id"):
                self.social(r["social_id"])
            elif r.get("vida_id") and not r.get("familia_id") and not r.get("doble_id"):
                self.por_vida(r["vida_id"], r, r.get("nombre"), self.mapa(r))
        for grupo in ("residentes", "personal_cuidados"):
            for r in C.estado(p).get(grupo, {}).values():
                if CV.disponible(p, r):
                    self.invitar(r["cuerpo"], r, r.get("nombre"), self.mapa(r), genero=r.get("genero"))
        for r, c in sucesion_laboral.cuerpos_guardados(p, crear=True):
            self.invitar(c, r, r.get("nombre"), self.mapa(r), genero=r.get("genero"))
        for r in p.j.comunidad.interiores.get("personal", {}).values():
            self.guardado(r, self.mapa(r))
        for mapa, filas in (getattr(p, "_necesidades_npc", None) or {}).get("mapas", {}).items():
            for r in filas:
                self.guardado(r, mapa.split("::interior::", 1)[0])

    def personal(self, clave, r):
        if not CV.disponible(self.p, r):
            return
        f = r.get("ficha") or {}
        c = r["cuerpo"]
        if not _disponible(f) or c.get("agonia"):
            self.vistos.add(c["id"])
            return
        # Las partidas antiguas solo identifican el local en la clave del puesto.
        mapa = self.mapa(r) or next((l.mapa for l in self.p.lugares.values()
                                     if str(clave).startswith(repr((l.mapa, l.id))[:-1] + ", ")), None)
        nombre = " ".join(filter(None, (f.get("nombre"), f.get("apellido")))) or r.get("nombre")
        self.invitar(c, r, nombre, mapa, social=f.get("contacto_id"), genero=f.get("genero") or r.get("genero"))
        m = NE.ficha(self.p, c)
        if m and r.get("policia_pacifico") is not None:
            m["recoge_placas"] = True

    def guardado(self, r, mapa):
        if not _disponible(r) or r.get("tipo") not in ("civil", "policia", "aliado"):
            return
        datos = r.get("cuerpo") or {}
        c = datos.get("ciclo_vida") or {}
        if c.get("id") and not c["id"].startswith("prision:"):
            self.invitar(c, datos, r.get("nombre"), mapa, social=datos.get("_vida_social_id"),
                         genero=(datos.get("ficha") or {}).get("genero"))
            m = NE.ficha(self.p, c)
            if m and r.get("tipo") == "policia":
                m["recoge_placas"] = True

    def por_vida(self, ident, r, nombre, mapa):
        if not ident or ident in self.vistos or ident.startswith("prision:"):
            return
        m = NE.ficha(self.p, ident)
        c = m.get("vida") if m else r.get("cuerpo") or {}
        if c.get("id") != ident:
            c = C.canonico(self.p, C.nuevo_cuerpo(self.p, ident=ident))
        self.invitar(c, r, nombre, mapa, genero=r.get("genero"))

    def titular_en_prision(self, clave):
        """Solo si el título pertenece a este expediente, sin liberar ni trasladar a nadie."""
        p, ident = self.p, clave.removeprefix("prision:")
        r = IP.expediente(p, ident)
        c = r.get("cuerpo", {})
        if (c.get("id") != clave or clave in self.vistos or not CV.disponible(p, r)
                or not IP.disponible(p, ident) or not justicia.preso_actual(p, ident)
                or r.get("fuga_ayudada") or not _disponible(r.get("fisico", {}))):
            return
        self.invitar(c, r, r.get("nombre"), p.lugares["mf_prision"].mapa, genero=r.get("genero"))
        m = NE.ficha(p, c)
        if m:
            m["prision_id"] = ident
            p.jus_sumar_confianza(ident, max(0, 100 - p.jus_confianza(ident)))
            if any(x["id"] == ident and x.get("oficio") == "banda" for x in p.datos["presos"]):
                d = p.jus()
                d["contactos"] = [i for i in d["contactos"] if i != ident]

    def titulares(self):
        p = self.p
        for l in p.lugares.values():
            if not OP.comercial(p, l):
                continue
            oferta = OP.cotizar(p, l)
            if not oferta:
                continue
            vendedor = oferta[0]
            tipo, r, clave, nombre = vendedor
            if tipo == "historia":
                if clave in self.vistos:
                    continue
                r = OP.expediente_titular(p, clave, r)
                if clave == "locutorio:encarna":
                    self.invitar(r["cuerpo"], r, nombre, l.mapa, genero="m")
                    continue
            k = PL._identidad(vendedor)
            if tipo == "local":
                r = {"genero": nombres_titular.genero(p, l)}
            if tipo == "conocido" and not k:
                c = C.nuevo_cuerpo(p)
                r["titular_negocio"] = k = {"vida_id": c["id"]}
                self.invitar(c, r, nombre, l.mapa, genero=r.get("genero"))
                continue
            clave = k.get("vida_id") or k.get("social_id")
            if isinstance(clave, str) and clave.startswith("prision:"):
                self.titular_en_prision(clave)
            elif k.get("social_id"):
                self.social(k["social_id"])
            elif k.get("vida_id"):
                self.por_vida(k["vida_id"], r or {}, nombre, l.mapa)


def compartir(p):
    if not NE.local(p) or p.j.salud <= 0 or p.transicion:
        return tr("Esa persona no está disponible.")
    mesa = _Mesa(p)
    sala = getattr(p, "_combate_interior", None)
    if sala and not getattr(sala, "_contexto", None):
        with sala.contexto():
            mesa.presentes()
    mesa.presentes()
    mesa.personas()
    mesa.titulares()
    mesa_plantilla.invitar(p, mesa)
    mesa_sedes.reservar(p, OP.comercial)
    if mesa.comensales:
        p.ha_comido(45.)
        estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p))
    return tr("Comida y tiempo compartidos con {total} personas. Nuevos miembros: {n}. Plazas extra utilizadas: {extra}.").format(
        total=mesa.comensales, n=mesa.altas, extra=mesa.extras)
