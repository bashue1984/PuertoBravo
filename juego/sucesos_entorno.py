"""Los sucesos según el entorno: cada suceso callejero sale solo donde tiene sentido, y el campo y el mar tienen los suyos.

- Dónde estás: la ciudad, un pueblo, un pueblo del campo, el campo abierto, una granja, una isla o el mar. Lo dicen los
  datos (sección entornos_suceso): cada entorno, por el tipo de la localidad, el ambiente del barrio, la naturaleza del
  barrio o de un sitio cercano, o por sitios concretos. Gana lo más concreto: un sitio cercano, luego el barrio y al final
  la localidad.
- Cada suceso de los datos dice en qué entornos sale («entornos»); sin la lista, los de su clase (entornos_calle,
  entornos_animal...). Las situaciones de la calle de la vida honrada («buenas_acciones») hacen lo mismo.
- Dos clases de suceso nuevas, con todo en los datos:
  - «animal»: un animal extraviado que se oye por la zona. Te acercas a pie, lo coges y decides: buscar a su dueño y
    devolvérselo, entregarlo a las autoridades del pueblo, quedártelo... Lo que elijas puede llevarte a un sitio (el GPS
    te guía) y se cobra al llegar.
  - «auxilio»: alguien necesita ayuda en un sitio, en el campo o en el mar (una llamada de socorro, un pescador
    desaparecido, un barco a la deriva, unos piratas que abordan un pesquero). El GPS te lleva a la zona, lo que pasa
    suena allí mismo y, al llegar, decides; o, sin opciones, se resuelve solo y a veces hay que llevarlos a puerto.
  Las opciones tienen la forma de las situaciones de la calle (honrado.py, hon_buena_resolver): requisitos, riesgo, lo
  que pasa si sale mal, dinero, prestigio, fama, ánimo y salud; y además «llevar» (adónde) y «pide_arma».

El animal extraviado está también en el radar y en los objetos que te rodean. Su sonido se va espaciando si no te acercas
(opción «Lo que se oyen los animales extraviados»).

Las situaciones de la calle pueden pedir lo mismo: con «llevar» en una opción (un móvil o una cartera que alguien ha
perdido), el GPS te lleva hasta quien lo perdió, y al llegar se resuelve en persona (decidir_buena; opción «Devolver lo que
encuentras»).

Opciones (La calle: gente, policía y bandas): «Cada suceso callejero, solo donde tiene sentido» (sí o no) y «Sucesos del
campo» y «Sucesos del mar» (nunca, pocos, normales o muchos). Solo sin conexión: en un servidor en línea no salen los
sucesos del campo ni del mar, porque el dinero lo arbitra el servidor. Subsistema p.sis.sucesos_entorno; lo que pasa
ahora va en p.evento, como los demás sucesos callejeros (extras2.py).
"""
import math
import random

from types import SimpleNamespace
from uuid import uuid4

from . import charla, efectos_personales, mundo as M
from .ajustes import Ajustes
from .entidades import Objeto, Persona
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_sucesos_entorno", {
    "radio_lugar": 45, "radio_coger": 4, "radio_entrega": 12, "radio_llegar": 10, "radio_llegar_mar": 25,
    "animal_min": 25, "animal_max": 60, "animal_vel": 0.35, "son_cada": 5, "son_lejos": 220, "sigue_cada": 8,
    "variacion": 20, "pocos": 0.5, "muchos": 1.8,
    "son_cerca": 35, "son_crece": 0.6, "son_max": 8, "devolver_segundos": 900, "conocer_pct": 35,
}, {
    "entornos_calle": ["ciudad", "pueblo", "rural"],
    "entornos_buenas": ["ciudad", "pueblo", "rural", "isla"],
    "entornos_animal": ["rural", "campo", "granja"],
    "entornos_auxilio": ["mar"],
    "tipos_dueno": ["casa", "negocio", "proveedor", "hotel", "monumento", "taberna", "tienda"],
    "tipos_dueno_perdido": ["casa", "hotel", "negocio", "tienda", "comida", "ropa", "monumento"],
    "tipos_autoridades": ["comisaria", "ayuntamiento"],
    "tipos_puerto": ["muelle", "embarcadero"],
    "tipos_hospital": ["hospital"],
    "duenos": [tr("Anselmo, el del molino"), tr("Remedios, la de la vaquería"), tr("Ruperto, el pastor"), tr("Lola, la quesera"),
               tr("Benito, el de la era"), tr("Carmela, la de las gallinas")],
    "frases_coger": [tr("Le pasas una cuerda por el cuello a {animal}. Se deja llevar.")],
    "frases_bajate": [tr("Para coger a {animal}, bájate del vehículo.")],
    "frases_dueno": [tr("Preguntando por ahí das con quien es: {dueno}, junto a {lugar}. Te guío hasta allí.")],
    "frases_radar": [tr("Sale en el radar, entre los objetos.")],
    "frases_dueno_perdido": [tr("Es de {dueno}, que está cerca de {lugar}. Te guío hasta allí para que se lo des en mano.")],
    "frases_conocer": [tr("{dueno} te da su número: «Para lo que necesites». Lo tienes en el móvil, entre tus conocidos.")],
    "frases_devolver_tarde": [tr("Se te ha hecho tarde para devolverlo. Lo dejas en la comisaría y se encargan ellos.")],
    "frases_llevar": [tr("Te guío hasta {lugar}.")],
    "frases_sin_destino": [tr("Desde aquí no hay adónde llevarlo. Elige otra cosa.")],
    "frases_escapa": [tr("Se te ha hecho tarde: {animal} se asusta, se suelta y se pierde campo a través.")],
    "frases_soltar": [tr("Lo dejas ir. Ya lo encontrará alguien.")],
    "frases_sin_arma": [tr("Sin un arma de fuego no puedes hacerles frente. Elige otra cosa.")],
    "frases_llegas": [tr("Ya estás. Decide qué haces.")],
    "frases_cobras": [tr("Te llevas {euros}.")],
    "frases_servidor": [tr("En un servidor en línea no salen los sucesos del campo ni del mar: el dinero lo arbitra el servidor.")],
}, cero=("variacion", "son_lejos", "son_crece", "conocer_pct"))

CLASES = ("animal", "auxilio")
ANIMAL = "animal_suelto"  # el tipo del objeto con el que un animal extraviado sale en el radar
ENTORNOS = []          # los entornos de los datos, en su orden


def configurar(d):
    ENTORNOS[:] = [e for e in d.get("entornos_suceso", []) if isinstance(e, dict) and e.get("id")]


def _lista(v):
    if isinstance(v, str):
        v = [v]
    return [str(x) for x in v if str(x).strip()] if isinstance(v, (list, tuple)) else []


def nombre_entorno(ident):
    e = next((e for e in ENTORNOS if e["id"] == ident), None)
    return str(e.get("nombre") or ident) if e else str(ident)


def entornos_de(s, buena=False):
    """Los entornos en los que sale un suceso (o una situación de la calle, con buena): los suyos o los de su clase."""
    propios = _lista(s.get("entornos"))
    if propios:
        return propios
    if buena:
        return AJ.lista("entornos_buenas")
    clase = s.get("clase")
    return AJ.lista("entornos_animal") if clase == "animal" else AJ.lista("entornos_auxilio") if clase == "auxilio" else AJ.lista("entornos_calle")


def de_mar(s):
    return bool({"mar", "alta_mar"} & set(entornos_de(s)))


def familia(s):
    """«mar», «campo» o «calle»: qué opción de grados le toca."""
    if s.get("clase") not in CLASES or s.get("id") == "apuro_bano":
        return "calle"
    return "mar" if de_mar(s) else "campo"


def entorno_en(mundo, x, y):
    """El entorno de un punto de una localidad: lo más concreto gana (un sitio cercano, el barrio, la localidad)."""
    tipo = getattr(mundo, "tipo", "ciudad")
    lugares = getattr(mundo, "lugares", {}) or {}
    radio = AJ("radio_lugar")
    cerca = sorted(((math.hypot(l.x - x, l.y - y), l) for l in lugares.values() if math.hypot(l.x - x, l.y - y) <= radio), key=lambda t: t[0])
    for _, l in cerca:
        for e in ENTORNOS:
            if l.id in _lista(e.get("lugares")) or (l.get("naturaleza") and l.get("naturaleza") in _lista(e.get("naturaleza"))) \
                    or l.tipo in _lista(e.get("tipos_lugar")):
                return e["id"]
    for e in ENTORNOS:                                           # una localidad concreta, como alta mar
        if getattr(mundo, "id", "") in _lista(e.get("localidades")):
            return e["id"]
    b = mundo.barrio(x, y) if hasattr(mundo, "barrio") else {}
    nat = (b or {}).get("naturaleza")
    if nat:
        for e in ENTORNOS:
            if nat in _lista(e.get("naturaleza")):
                return e["id"]
    amb = (b or {}).get("ambiente")
    for e in ENTORNOS:
        if amb and amb in _lista(e.get("ambientes")) and (not _lista(e.get("tipos_mapa")) or tipo in _lista(e.get("tipos_mapa"))):
            return e["id"]
    for e in ENTORNOS:
        if tipo in _lista(e.get("tipos_mapa")) and not _lista(e.get("ambientes")):
            return e["id"]
    return tipo


@registrar
class SucesosEntorno(Subsistema):
    nombre = "sucesos_entorno"

    def cfg(self, k, serie):
        try:
            return self.p.cfg[k]
        except (KeyError, TypeError, AttributeError):
            return serie

    def sin_conexion(self):
        p = self.p
        return not getattr(p, "en_servidor", False) and not p.online_activo()

    def aqui(self):
        p = self.p
        return entorno_en(p.mundo, *p.pos())

    def grado(self, fam):
        """Cuánto salen los del campo o los del mar: 0 nunca, 1 lo de los datos."""
        if fam == "calle":
            return 1.0
        g = self.cfg("sucesos_" + fam, "normales")
        return 0.0 if g == "nunca" else AJ("pocos") if g == "pocos" else AJ("muchos") if g == "muchos" else 1.0

    def vale(self, s):
        """¿Puede salir este suceso aquí y ahora? Por su entorno, por la opción de sus grados y, los nuevos, sin conexión."""
        if s.get("id") == "apuro_bano":
            from . import bano
            if bano.modo(self.p) == "no" or (self.p.vida_realista() and bano.modo(self.p) != "realista"):
                return False
        fam = familia(s)
        if s.get("clase") in CLASES and (not self.sin_conexion() or self.grado(fam) <= 0):
            return False
        if s.get("en_lugar") and not self.p.sis.asaltos.vale(s):
            return False                                         # el asalto a una casa o a un comercio: con uno cerca (asaltos.py)
        if fam == "calle" and self.cfg("sucesos_entorno", True) is False:
            return getattr(self.p.mundo, "tipo", "") not in ("mar", "isla")        # sin la opción, como siempre: en tierra, en cualquier sitio
        return self.aqui() in entornos_de(s)

    def vale_buena(self, b):
        """Una situación de la calle de la vida honrada: solo en sus entornos (con la opción)."""
        if self.cfg("sucesos_entorno", True) is False:
            return True
        return self.aqui() in entornos_de(b, buena=True)

    def peso(self, s):
        return self.p.sis.asaltos.peso() if s.get("en_lugar") else self.grado(familia(s))

    def saltar(self, s):
        """Con «pocos», a veces no sale aunque le toque."""
        g = self.grado(familia(s))
        return g < 1.0 and random.random() >= g

    # ------------------------------------------------------------------ empezar
    def empezar(self, s):
        """Empieza un suceso del campo o del mar. Devuelve si ha empezado."""
        p = self.p
        if s.get("clase") == "animal":
            pos = p._punto_cercano(AJ("animal_min"), AJ("animal_max"), acera=False) or p._punto_cercano(AJ("animal_min"), AJ("animal_max"))
            if pos is None:
                return False
            centro = pos
            ev = {"tipo": s.get("id", "animal"), "clase": "animal", "t": float(s.get("duracion", 420)), "suceso": s,
                  "fase": "buscar", "xy": pos, "t_son": 0.0, "personas": []}
            o = Objeto(ANIMAL, str(s.get("nombre") or tr("Un animal extraviado")), pos[0], pos[1], sonido=None)      # para el radar: su sonido lo lleva paso()
            ev["objeto"] = o
            p.objetos.append(o)
        else:
            vecino = Persona("civil", 0, 0) if s.get("id") == "apuro_bano" else None
            pos = self._punto_lejos(s, vecino)
            if pos is None:
                return False
            zona = max(0.0, float(s.get("zona", 0) or 0))
            ang = random.uniform(0, 2 * math.pi)
            r = random.uniform(0, zona)
            centro = (pos[0] + math.cos(ang) * r, pos[1] + math.sin(ang) * r)
            ev = {"tipo": s.get("id", "auxilio"), "clase": "auxilio", "t": float(s.get("duracion", 600)), "suceso": s,
                  "fase": "ir", "xy": pos, "t_son": 0.0, "personas": []}
            radio = max(AJ("radio_llegar"), zona)
            if vecino is not None:
                ev["vecino"] = vecino
                radio = min(radio, 4)
            ev["gps"] = p.fijar_gps(centro[0], centro[1], str(s.get("sitio") or s.get("nombre") or tr("El suceso")),
                                    radio=radio, callar=True, desvio=True)
        p.evento = ev
        p.son(str(s.get("sonido") or "evento"), cat="interfaz")
        if p.cfg["paseo_sucesos"]:
            p.parar_paseo(tr("Dejas de caminar solo: pasa algo cerca."))
        p.sis.sucesos_volante.al_suceso(s.get("clase"))         # y en un vehículo, el piloto se para o frenas (sucesos_volante.py)
        x, y = centro
        aviso = str(s.get("aviso") or s.get("nombre") or "")
        p.decir(aviso.replace("{situar}", p.situar(x, y, str(s.get("situar") or tr("Está")))) + (" " + AJ.frase("frases_radar") if ev["clase"] == "animal" else ""))
        return True

    def _punto_lejos(self, s, vecino=None):
        """Un sitio a la distancia del suceso: en el mar, en el agua; en tierra, donde se pueda andar y no sea la calzada."""
        p = self.p
        par = s.get("distancia") if isinstance(s.get("distancia"), list) and len(s.get("distancia")) == 2 else None
        try:
            a, b = sorted(float(v) for v in par) if par else (150.0, 400.0)
        except (TypeError, ValueError):
            a, b = 150.0, 400.0
        x, y = p.pos()
        mundo = p.mundo
        for _ in range(40):
            ang = random.uniform(0, 2 * math.pi)
            d = random.uniform(a, b)
            px, py = x + math.cos(ang) * d, y + math.sin(ang) * d
            if vecino is not None:
                # La cabina portátil está en la ruta de un peatón, con sitio para acercarse y hablar.
                vecino.bloque = mundo.bloque(px, py)
                vecino.u = random.uniform(0, 4 * (M.B - 15))
                p._pos_perimetro(vecino)
                if a <= vecino.dist(x, y) <= b and mundo.superficie(vecino.x, vecino.y) == "acera":
                    return vecino.x, vecino.y
                continue
            sup = mundo.superficie(px, py)
            if (mundo.tipo == "mar" and sup == "agua") or (mundo.tipo != "mar" and sup not in ("pared", "fuera", "calzada", "agua")):
                return px, py
        return None

    # ------------------------------------------------------------------ cada fotograma
    def paso(self, ev, dt):
        p = self.p
        s = ev.get("suceso") or {}
        if ev["t"] <= 0 and ev.get("fase") != "elegir":
            texto = AJ.frase("frases_devolver_tarde") if ev.get("perdido") else AJ.frase("frases_escapa", animal=self._animal(s)) if ev["clase"] == "animal" and ev.get("fase") == "llevar" else str(s.get("pierdes") or "")
            self.terminar(ev, texto or tr("Ya no hay nada que hacer: el suceso ha terminado."))
            return
        x, y = p.pos()
        ev["t_son"] -= dt
        fase = ev.get("fase")
        if fase == "buscar":
            self._mover_animal(ev, dt)
            ax, ay = ev["xy"]
            if ev.get("objeto") is not None:
                ev["objeto"].x, ev["objeto"].y = ax, ay
            d = math.hypot(ax - x, ay - y)
            if ev["t_son"] <= 0 and self._se_oye(ev, AJ("son_cada"), d):
                p.son(str(s.get("sonido_animal") or "vaca"), xy=(ax, ay), maxd=AJ("son_lejos"))
            if d <= AJ("radio_coger"):
                if p.j.veh is not None:
                    if not ev.get("avisado"):
                        ev["avisado"] = True
                        p.decir(AJ.frase("frases_bajate", animal=self._animal(s)))
                    return
                p.decir(str(s.get("al_coger") or AJ.frase("frases_coger", animal=self._animal(s))), True)
                self.elegir(ev)
        elif fase == "ir":
            ax, ay = ev["xy"]
            if ev["t_son"] <= 0 and s.get("sonido_lugar"):
                ev["t_son"] = AJ("son_cada") * random.uniform(0.7, 1.3)
                p.son(str(s["sonido_lugar"]), xy=(ax, ay), maxd=AJ("son_lejos"))
            radio = AJ("radio_llegar_mar") if p.mundo.tipo == "mar" else AJ("radio_llegar")
            if ev.get("vecino") is not None:
                radio = min(radio, 4)
            if math.hypot(ax - x, ay - y) <= radio:
                self._quitar_gps(ev)
                if ev["tipo"] == "apuro_bano":
                    suspiro = efectos_personales.preparar(p.mez, "apuro_suspiro", None)
                    if suspiro:
                        p.son(suspiro, xy=ev["xy"], vol=0.4)
                p.decir(str(s.get("al_llegar") or AJ.frase("frases_llegas")), True)
                if s.get("opciones"):
                    self.elegir(ev)
                else:
                    self.auto(ev)
        elif fase == "llevar":
            if ev["clase"] == "animal" and ev["t_son"] <= 0 and self._se_oye(ev, AJ("sigue_cada")):
                p.son(str(s.get("sonido_animal") or "vaca"), xy=(x - 1.5, y - 1.5), vol=0.6)
            l = ev.get("destino")
            radio = AJ("radio_llegar_mar") if p.mundo.tipo == "mar" else AJ("radio_entrega")
            if l is not None and math.hypot(l.x - x, l.y - y) <= radio:
                self._quitar_gps(ev)
                self.resolver(ev, ev.get("opcion") or {})

    def _se_oye(self, ev, cada, metros=None):
        """¿Suena ahora el animal? Pone en hora la siguiente vez: si lo tienes cerca, seguido, para dar con él; si no, cada vez
        más de tarde en tarde, hasta un tope. Con «solo_cerca», lejos no suena; con «seguido», siempre al mismo ritmo."""
        modo = self.cfg("animales_sueltos", "espaciado")
        cerca = metros is not None and metros <= AJ("son_cerca")
        veces = 0 if cerca or modo == "seguido" else ev.get("sones", 0)
        ev["t_son"] = cada * min(max(1.0, AJ("son_max")), 1.0 + veces * AJ("son_crece")) * random.uniform(0.7, 1.3)
        ev["sones"] = 0 if cerca else ev.get("sones", 0) + 1
        return cerca or modo != "solo_cerca"

    def coger(self):
        """Intro con el animal extraviado al lado: lo mismo que acercarte."""
        ev = self.p.evento
        if ev and ev.get("clase") == "animal" and ev.get("fase") == "buscar":
            p, s = self.p, ev.get("suceso") or {}
            if p.j.veh is None:
                p.decir(str(s.get("al_coger") or AJ.frase("frases_coger", animal=self._animal(s))), True)
                self.elegir(ev)

    def _quitar_objeto(self, ev):
        o = ev.pop("objeto", None)
        if o is not None and o in self.p.objetos:
            self.p.objetos.remove(o)

    def _mover_animal(self, ev, dt):
        """El animal no se está quieto: da unos pasos de aquí para allá, sin meterse en una pared ni salir del mapa."""
        p = self.p
        ang = ev.setdefault("rumbo", random.uniform(0, 2 * math.pi))
        if random.random() < dt * 0.2:
            ev["rumbo"] = ang = random.uniform(0, 2 * math.pi)
        x, y = ev["xy"]
        nx, ny = x + math.cos(ang) * AJ("animal_vel") * dt, y + math.sin(ang) * AJ("animal_vel") * dt
        if p.mundo.superficie(nx, ny) not in ("pared", "fuera", "agua"):
            ev["xy"] = (nx, ny)
        else:
            ev["rumbo"] = ang + math.pi

    def _animal(self, s):
        return str(s.get("animal") or tr("el animal"))

    # ------------------------------------------------------------------ decidir
    def elegir(self, ev):
        """El menú de lo que puedes hacer: las opciones del suceso y seguir tu camino. Escape también sigue tu camino."""
        p, app = self.p, self.p.app
        s = ev.get("suceso") or {}
        ev["fase"] = "elegir"
        self._quitar_objeto(ev)                                  # ya lo tienes: no sale más en el radar

        def tomar(o):
            def f():
                if p.evento is not ev or ev["fase"] != "elegir" or not app.pila or app.pila[-1] is not m:
                    return
                ev["fase"] = "decidido"                          # antes de cerrar: cerrar el menú con Escape es seguir tu camino
                app.cerrar(m)
                self.tomar(ev, o)
            return f

        def dejar():
            ev["fase"] = "decidido"
            app.cerrar(m)
            self.terminar(ev, AJ.frase("frases_soltar") if ev["clase"] == "animal" else tr("Sigues tu camino."))
        ops = [Opcion(str(o.get("texto") or "?"), tomar(o), ayuda=o.get("ayuda")) for o in s.get("opciones") or [] if isinstance(o, dict)]
        ops.append(Opcion(tr("Seguir tu camino"), dejar, ayuda=tr("No haces nada más y el suceso se acaba.")))
        m = Menu(app, str(s.get("pregunta") or s.get("nombre") or tr("¿Qué haces?")), ops, al_cerrar=lambda: self._si_escape(ev),
                 intro=tr("Decide qué haces. F1 explica cada opción; Escape, sigues tu camino"))
        app.abrir(m)
        return m

    def _si_escape(self, ev):
        if ev.get("fase") == "elegir" and self.p.evento is ev:
            self.terminar(ev, AJ.frase("frases_soltar") if ev["clase"] == "animal" else tr("Sigues tu camino."))

    def tomar(self, ev, o):
        p = self.p
        ev["fase"] = "decidido"
        falta = ""
        if o.get("pide_arma") and not any((p.armas_d.get(a) or {}).get("tipo") == "fuego" for a in p.j.armas):
            falta = AJ.frase("frases_sin_arma")
        elif o.get("pide") and p.j.objetos.get(o["pide"], 0) <= 0:
            falta = str(o.get("sin") or tr("No llevas lo que hace falta."))
        if falta:
            p.app.son("error")
            p.decir(falta, True)
            self.elegir(ev)
            return
        if o.get("sonido"):
            sonido = str(o["sonido"])
            if ev["tipo"] == "apuro_bano":
                sonido = efectos_personales.preparar(p.mez, "apuro_agua", sonido)
            p.son(sonido, xy=ev.get("xy"), maxd=AJ("son_lejos"))
        llevar = str(o.get("llevar") or "")
        if not llevar:
            self.resolver(ev, o)
            return
        l, dueno = self.destino(llevar)
        if ev.get("perdido") and l is not None:
            ficha = charla.ficha(SimpleNamespace())
            dueno, ev["ficha"] = ficha["nombre"] + " " + ficha["apellido"], ficha
        if l is None:
            p.app.son("error")
            p.decir(AJ.frase("frases_sin_destino"), True)
            self.elegir(ev)
            return
        ev.update(fase="llevar", destino=l, dueno=dueno, opcion=o, t_son=0.0)
        ev["gps"] = p.fijar_gps(l.x, l.y, l.nombre, radio=AJ("radio_entrega"), callar=True, desvio=True)
        if dueno:
            p.decir(AJ.frase("frases_dueno_perdido" if ev.get("perdido") else "frases_dueno", dueno=dueno, lugar=l.nombre), True)
        else:
            p.decir(AJ.frase("frases_llevar", lugar=l.nombre), True)

    def destino(self, llevar):
        """Adónde llevarlo: el dueño (un sitio al azar de los de tipos_dueno, con su nombre) o el sitio más cercano de los
        tipos de esa clase (tipos_autoridades, tipos_puerto, tipos_hospital...). (lugar, dueño) o (None, None)."""
        p = self.p
        x, y = p.pos()
        tipos = AJ.l.get("tipos_" + llevar) or []
        sitios = [l for l in p.mundo.lugares.values() if l.tipo in tipos and not l.get("refugio") or llevar == "puerto" and l.get("mar_abierto") == "faro"]      # en alta mar, al barco faro
        if not sitios:
            return None, None
        if llevar.startswith("dueno"):
            lejos = [l for l in sitios if math.hypot(l.x - x, l.y - y) > 30] or sitios
            return random.choice(lejos), random.choice(AJ.lista("duenos") or [tr("su dueño")])
        return min(sitios, key=lambda l: math.hypot(l.x - x, l.y - y)), None

    def decidir_buena(self, b, o):
        """Lo elegido en una situación de la calle (honrado.hon_buena). Si hay que devolver algo en persona («llevar»), el GPS te
        lleva y se resuelve al llegar; si no, o con la opción en «en el momento», ahí mismo."""
        p = self.p
        if not o.get("llevar") or self.cfg("devolver_perdido", "en_persona") != "en_persona" or not self.sin_conexion() or p.evento \
                or self.destino(str(o["llevar"]))[0] is None:
            return p.hon_buena_resolver(b, o)
        o = {k: v for k, v in o.items() if k != "horas"}         # el rato es lo que tardes en llegar
        for k in ("dice", "dinero"):
            if o.get("persona_" + k):
                o[k] = o["persona_" + k]
        ev = p.evento = {"tipo": str(b.get("id") or "perdido"), "clase": "auxilio", "t": AJ("devolver_segundos"), "suceso": b, "fase": "decidido",
                         "xy": p.pos(), "t_son": 0.0, "personas": [], "perdido": True}
        return self.tomar(ev, o)

    def _conocer(self, ev):
        """A veces, quien recupera lo suyo te da su número: uno más entre tus conocidos."""
        p, f = self.p, ev.get("ficha")
        if not f or random.random() * 100 >= AJ("conocer_pct"):
            return
        p.j.conocidos.append({"nombre": f["nombre"], "genero": f["genero"], "edad": f["edad"], "oficio": f["oficio"], "caracter": f["caracter"],
                              "mapa": p.mundo.id, "dia": p.dia, "ultimo": 0})
        from . import familia_origen, listin_papel
        papel = listin_papel.anotar(p, p.j.conocidos[-1])
        familia_origen.recortar(p.j.conocidos)
        if papel:
            return p.decir(papel)
        p.decir(AJ.frase("frases_conocer", dueno=f["nombre"]))

    def auto(self, ev):
        """Sin opciones: se resuelve solo al llegar, o hay que llevarlos a puerto (a_puerto)."""
        s = ev.get("suceso") or {}
        lo, hi = _par(s.get("premio"), 100, 300)
        o = {"dinero": random.randint(lo, hi), "prestigio": s.get("prestigio", 2), "dice": str(s.get("gracias") or "")}
        if s.get("a_puerto"):
            o["llevar"] = "puerto"
        self.tomar(ev, o)

    def resolver(self, ev, o):
        """Lo que pasa al elegir (o al llegar adonde lo llevabas): como una situación de la calle, con el dinero algo distinto cada vez."""
        p = self.p
        s = ev.get("suceso") or {}
        o = dict(o)                                              # copias: los datos no se tocan
        if isinstance(o.get("mal"), dict):
            o["mal"] = dict(o["mal"])
        v = AJ("variacion") / 100.0
        for r in (o, o.get("mal")):
            if isinstance(r, dict) and r.get("dinero"):
                r["dinero"] = int(round(float(r["dinero"]) * random.uniform(1 - v, 1 + v)))
            if isinstance(r, dict) and r.get("dice"):
                r["dice"] = self._huecos(str(r["dice"]), ev, s)
        antes = p.j.dinero
        p.hon_buena_resolver(s, o)
        ganado = p.j.dinero - antes
        if ev.get("vecino") is not None:
            # Tras el apuro sigue su camino como cualquier vecino. Hablarle con J es opcional.
            q = ev["vecino"]
            q.tono = random.choice((1.30, 0.90))
            f = charla.ficha(q)
            edad = random.randint(65, 85)
            f.update(edad=edad, oficio=charla.oficio_para(edad, genero=f["genero"]), confianza=10, apuro_id=uuid4().hex)
            q.nombre, q.edad = f["nombre"], edad
            p.personas.append(q)
        if ev.get("perdido"):
            self._conocer(ev)
        if ganado > 0:
            p.decir(AJ.frase("frases_cobras", euros=euros(ganado)))
        p.j.stats["sucesos_entorno"] = p.j.stats.get("sucesos_entorno", 0) + 1
        self.terminar(ev, None)

    def _huecos(self, t, ev, s):
        l = ev.get("destino")
        dueno = str(ev.get("dueno") or "")
        t = t.replace("{dueno}", dueno).replace("{animal}", self._animal(s)).replace("{lugar}", l.nombre if l is not None else "")
        return t[:1].upper() + t[1:] if t else t

    def terminar(self, ev, texto):
        p = self.p
        self._quitar_gps(ev)
        if p.evento is ev:
            p._fin_evento(texto)
            g = self.grado(familia(ev.get("suceso") or {}))
            if g > 1.0:
                p.t_evento /= g                                  # con «muchos», el siguiente llega antes
        elif texto:
            p.decir(texto)

    def _quitar_gps(self, ev):
        p, g = self.p, ev.pop("gps", None)
        if g is not None and p.gps is g:
            p.gps = g.get("anterior")                            # vuelve lo que tuvieras marcado antes del suceso



def ayuda_suceso(s):
    """Lo que se añade a la ayuda de un suceso en Qué sucesos callejeros salen: dónde sale y si vale en un servidor."""
    t = tr("Sale en: {lista}.").format(lista=", ".join(nombre_entorno(e) for e in entornos_de(s)))
    if s.get("clase") in CLASES:
        t += " " + AJ.frase("frases_servidor")
    return t


def _par(v, a, b):
    try:
        lo, hi = sorted(int(x) for x in v)
        return lo, hi
    except (TypeError, ValueError):
        return a, b


def opciones(si_no, lista_p, D):
    """Las opciones, en La calle: gente, policía y bandas (menus_opciones.py)."""
    grados = {"normales": tr("normales"), "pocos": tr("pocos"), "muchos": tr("muchos"), "nunca": tr("nunca")}
    return [
        si_no("sucesos_entorno", tr("Cada suceso callejero, solo donde tiene sentido"),
              tr("Con sí, que es lo de serie, cada suceso sale solo en los sitios que dicen sus datos: un atraco o unos pandilleros, en la ciudad y en los pueblos, "
                 "pero no en mitad de una granja ni en pleno campo; las situaciones de la calle, como un niño perdido junto a un semáforo, tampoco. Con no, los "
                 "sucesos de la calle salen en cualquier sitio de tierra, como antes. Los del campo y los del mar salen siempre solo en su sitio."),
              depende=D("sucesos")),
        lista_p("sucesos_campo", tr("Sucesos del campo"), grados,
                tr("En el campo, las granjas y los pueblos del campo: animales extraviados que puedes devolver a su dueño o entregar a las autoridades del pueblo, "
                   "un tractor atascado o un fuego en un rastrojo. Con normales, que es lo de serie, lo de los datos; con pocos, la mitad; con muchos, más a menudo; "
                   "con nunca, no salen. Solo sin conexión: en un servidor en línea no salen, porque el dinero lo arbitra el servidor."),
                depende=D("sucesos")),
        lista_p("sucesos_mar", tr("Sucesos del mar"), grados,
                tr("Al navegar en mar abierto: llamadas de socorro, pescadores desaparecidos, barcos a la deriva y piratas que abordan un pesquero para robarle la "
                   "carga. El GPS te lleva a la zona y lo que pasa suena allí mismo. Con normales, que es lo de serie, lo de los datos; con pocos, la mitad; con muchos, "
                   "más a menudo; con nunca, no salen. Solo sin conexión: en un servidor en línea no salen, porque el dinero lo arbitra el servidor."),
                depende=D("sucesos")),
        lista_p("animales_sueltos", tr("Lo que se oyen los animales extraviados"),
                {"espaciado": tr("cada vez menos si no te acercas"), "solo_cerca": tr("solo de cerca"), "seguido": tr("siempre igual")},
                tr("En los sucesos del campo, un animal extraviado se oye por la zona y sale en el radar, entre los objetos. Con cada vez menos si no te acercas, que es lo de serie, su sonido "
                   "se va espaciando mientras no vayas a por él, y de cerca vuelve a sonar seguido para que lo encuentres. Con solo de cerca, únicamente suena cuando lo tienes al lado. Con "
                   "siempre igual, no para hasta que lo coges o se acaba el tiempo."), depende=D("sucesos_campo", cuando=lambda c: c["sucesos_campo"] != "nunca")),
        lista_p("devolver_perdido", tr("Devolver lo que encuentras"), {"en_persona": tr("en persona, con el GPS"), "al_momento": tr("en el momento")},
                tr("Cuando te cruzas con un móvil o una cartera que alguien ha perdido y eliges devolverlo. Con en persona, que es lo de serie, el GPS te lleva hasta quien lo ha perdido y se lo "
                   "das en mano: te lo agradece, a veces con una propina, y puede acabar entre tus conocidos. Con en el momento, se cuenta en una frase y pasa un rato, sin ir a ningún sitio. "
                   "Solo sin conexión."), depende=D("sucesos")),
    ]
