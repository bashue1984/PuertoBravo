"""Metas de vida y el resumen de cómo te va (1.8.6, issue 141).

- Metas a largo plazo: una lista de metas de vida (ahorrar mucho, tener tu casa, casarte, tener hijos, montar tu negocio,
  sacarte una carrera, mandar en tu barrio, ser alcalde o alcaldesa, recorrer todas las localidades, ganar la liga...),
  cada una con lo que llevas. Eliges hasta tres como tuyas, y al cumplirlas el juego lo celebra. En el móvil, «Tus metas
  de vida». Las metas y cómo se miden están en los datos (evolucion.json, sección metas_vida) y en el editor.
- El resumen de tu vida: cada semana de juego, un resumen corto de lo que ha cambiado (dinero, trabajo, misiones,
  delitos, gente, salud y ánimo), y al acabar cada estación, uno más largo. Se oye al empezar el día, y los últimos están
  en el móvil, en las metas.

Opción «Metas de vida y resumen» (Opciones, Vida, reputación y consecuencias): con resumen semanal, solo el de cada
estación, o no. Subsistema p.sis.metas; el estado en j.metas (estado_evolucion.py).
"""
from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import ocio

AJ = Ajustes("metas_aj", {"activas_max": 3, "animo_meta": 15, "prestigio_meta": 2, "resumenes": 10},
             {"frases_cumplida": [tr("¡Meta cumplida: {meta}! Lo has conseguido.")],
              "frases_semana": [tr("Tu semana: {lista}.")],
              "frases_estacion": [tr("Así ha ido tu {estacion}: {lista}.")]},
             cero=("prestigio_meta",))


def _m(**kw):
    return kw


# Las metas de serie: de qué se mide («que») y cuánto hace falta («n»). Lo que se puede medir, en _medir.
METAS_SERIE = [
    _m(id="ahorro", nombre=tr("Ahorrar cien mil euros"), que="dinero", n=100000),
    _m(id="millonario", nombre=tr("Llegar al millón"), que="dinero", n=1000000),
    _m(id="casa", nombre=tr("Tener una casa propia"), que="casas", n=1),
    _m(id="negocio", nombre=tr("Montar tu propio negocio"), que="negocios", n=1),
    _m(id="imperio", nombre=tr("Tener cinco negocios"), que="negocios", n=5),
    _m(id="pareja", nombre=tr("Encontrar pareja"), que="pareja", n=1),
    _m(id="boda", nombre=tr("Casarte"), que="casado", n=1),
    _m(id="familia", nombre=tr("Tener un hijo o una hija"), que="hijos", n=1),
    _m(id="carrera", nombre=tr("Sacarte un título"), que="titulos", n=1),
    _m(id="barrio", nombre=tr("Mandar en tres barrios"), que="barrios", n=3),
    _m(id="banda", nombre=tr("Tener una banda de veinte"), que="banda", n=20),
    _m(id="alcaldia", nombre=tr("Ser alcalde o alcaldesa"), que="alcalde", n=1),
    _m(id="viajero", nombre=tr("Conocer diez localidades"), que="localidades", n=10),
    _m(id="historia", nombre=tr("Terminar la historia"), que="final", n=1),
    _m(id="honrado", nombre=tr("Un año sin antecedentes"), que="limpio", n=28),
    _m(id="campeon", nombre=tr("Ganar la liga del barrio"), que="liga", n=1),
]
_DATOS = {"metas": [dict(m) for m in METAS_SERIE]}


def configurar(d):
    v = [x for x in d.get("metas_vida", []) if isinstance(x, dict) and x.get("id") and x.get("que")]
    _DATOS["metas"] = v or [dict(m) for m in METAS_SERIE]


def metas():
    return _DATOS["metas"]


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Metas(Subsistema):
    nombre = "metas"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def modo(self):
        v = _cfg(self.p, "metas_vida", "semana")
        return v if v in ("semana", "estacion", "no") else "semana"

    def activo(self):
        return self.modo() != "no" and contenido.permite(self.p, "metas")

    def st(self):
        return self.j.metas

    # ------------------------------------------------------------------ medir
    def _medir(self, que):
        p, j = self.p, self.p.j
        try:
            if que == "dinero":
                return int(j.dinero + j.banco)
            if que == "casas":
                return sum(1 for pid in j.propiedades if getattr(p.lugares.get(pid), "tipo", "") == "casa")
            if que == "negocios":
                return len(p.negocios_tuyos())
            if que == "pareja":
                return 1 if j.pareja else 0
            if que == "casado":
                r = p.j.relaciones.get(j.pareja) or {}
                return 1 if r.get("compromiso") == "casados" else 0
            if que == "hijos":
                return len((j.familia or {}).get("hijos") or [])
            if que == "titulos":
                return len(p.hon_titulos())
            if que == "barrios":
                return len(j.territorios)
            if que == "banda":
                return int(j.banda or 0)
            if que == "alcalde":
                return 1 if p.poc().get("alcalde") == "_tu" else 0
            if que == "localidades":
                return len({p.lugares[x].mapa for x in (j.visitados or []) if x in p.lugares})
            if que == "final":
                return 1 if (getattr(j, "decisiones", None) or {}).get("_final") else 0
            if que == "limpio":
                return 0 if p.hon_antecedentes() else int(p.dia - int(self.st().limpio_desde))
            if que == "liga":
                return int(j.stats.get("ligas_ganadas", 0))
        except (AttributeError, TypeError, KeyError, ValueError):
            return 0
        return int(j.stats.get(que, 0) or 0)

    def avance(self, m):
        return min(int(m.get("n", 1)), self._medir(m["que"])), int(m.get("n", 1))

    # ------------------------------------------------------------------ el móvil
    def opciones_movil(self, Opcion_):
        if not self.activo():
            return []
        return [Opcion_(lambda: tr("Tus metas de vida: {n} cumplidas").format(n=len(self.st().cumplidas)), self.menu,
                        ayuda=tr("Las metas de tu vida con lo que llevas de cada una; eliges hasta tres como tuyas. Y los últimos resúmenes de cómo te va."))]

    def menu(self):
        p, st = self.p, self.st()

        def alternar(m):
            def f():
                if m["id"] in st.activas:
                    st.activas.remove(m["id"])
                    p.app.decir(tr("Dejas de perseguir esa meta."), True)
                elif len(st.activas) >= AJ.entero("activas_max"):
                    p.app.decir(tr("Ya tienes {n} metas tuyas: deja una antes.").format(n=len(st.activas)), True)
                else:
                    st.activas.append(m["id"])
                    p.app.decir(tr("Ahora es una de tus metas."), True)
                mm.refrescar(False)
            return f

        def ops():
            lista = []
            for m in sorted(metas(), key=lambda m: (m["id"] not in st.activas, m["id"] in st.cumplidas)):
                a, n = self.avance(m)
                estado = tr("cumplida") if m["id"] in st.cumplidas else tr("{a} de {n}").format(a=euros(a) if m["que"] == "dinero" else a, n=euros(n) if m["que"] == "dinero" else n)
                marca = tr("Tuya. ") if m["id"] in st.activas else ""
                lista.append(Opcion(tr("{marca}{nombre}: {estado}").format(marca=marca, nombre=m["nombre"], estado=estado), alternar(m), callado=True,
                                    ayuda=tr("Intro la hace tuya, o deja de serlo. Hasta tres a la vez.")))
            for t in reversed(st.resumenes[-AJ.entero("resumenes"):]):
                lista.append(Opcion(t, ayuda=tr("Uno de los últimos resúmenes de tu vida.")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(mm)))
            return lista
        mm = Menu(p.app, tr("Tus metas de vida"), ops)
        p.app.abrir(mm)

    # ------------------------------------------------------------------ cada día
    def _foto(self):
        j = self.p.j
        return {"dinero": int(j.dinero + j.banco), "misiones": int(j.stats.get("misiones", 0)), "detenciones": int(j.stats.get("detenciones", 0)),
                "enemigos": int(j.stats.get("enemigos", 0)), "jornadas": int(j.stats.get("jornadas_oficio", 0)), "animo": int(j.animo),
                "enfermedades": int(j.stats.get("enfermedades", 0))}

    def _resumen(self, antes, ahora):
        partes = []
        d = ahora["dinero"] - antes.get("dinero", ahora["dinero"])
        if d:
            partes.append(tr("has ganado {e}").format(e=euros(d)) if d > 0 else tr("has perdido {e}").format(e=euros(-d)))
        for k, texto in (("misiones", tr("{n} misiones")), ("jornadas", tr("{n} jornadas de trabajo")), ("detenciones", tr("{n} detenciones")),
                         ("enemigos", tr("{n} enemigos abatidos")), ("enfermedades", tr("{n} veces malo"))):
            n = ahora[k] - antes.get(k, ahora[k])
            if n > 0:
                partes.append(texto.format(n=n))
        da = ahora["animo"] - antes.get("animo", ahora["animo"])
        partes.append(tr("tu ánimo ha mejorado") if da > 10 else tr("tu ánimo ha bajado") if da < -10 else tr("tu ánimo sigue igual"))
        cumplidas = [m["nombre"] for m in metas() if m["id"] in self.st().activas and m["id"] not in self.st().cumplidas and self.avance(m)[0] >= self.avance(m)[1]]
        if cumplidas:
            partes.append(tr("has cumplido: {l}").format(l=", ".join(cumplidas)))
        return ", ".join(partes)

    def _al_dia(self, dia):
        if not self.activo():
            return
        p, st = self.p, self.st()
        if p.hon_antecedentes() if hasattr(p, "hon_antecedentes") else False:
            st.limpio_desde = dia
        for m in metas():
            if m["id"] in st.cumplidas:
                continue
            a, n = self.avance(m)
            if a >= n:
                st.cumplidas.append(m["id"])
                if m["id"] in st.activas:
                    p.cambiar_animo(AJ.entero("animo_meta"))
                    if hasattr(p, "cambiar_ciudadania"):
                        p.cambiar_ciudadania(AJ("prestigio_meta"))
                    p.son("nivel", cat="interfaz")
                    p.decir(AJ.frase("frases_cumplida", meta=m["nombre"]))
        ahora = self._foto()
        est = ocio.estacion(p, dia)[0]
        texto = ""
        if st.estacion and est != st.estacion:
            texto = AJ.frase("frases_estacion", estacion=st.estacion, lista=self._resumen(st.foto_estacion or ahora, ahora))
            st.foto_estacion = ahora
        elif self.modo() == "semana" and dia - int(st.semana) >= 7:
            texto = AJ.frase("frases_semana", lista=self._resumen(st.foto_semana or ahora, ahora))
        if texto:
            st.resumenes.append(texto)
            del st.resumenes[:-AJ.entero("resumenes")]
            p.decir(texto)
        if dia - int(st.semana) >= 7 or not st.foto_semana:
            st.semana, st.foto_semana = dia, ahora
        if not st.estacion or est != st.estacion:
            st.estacion = est
            st.foto_estacion = st.foto_estacion or ahora


def opciones(lista_p):
    return [lista_p("metas_vida", tr("Metas de vida y resumen"), {"semana": tr("con resumen semanal"), "estacion": tr("solo el de cada estación"), "no": tr("no")},
                    tr("Con resumen semanal, que es lo de serie, en el móvil están tus metas de vida con lo que llevas de cada una, y eliges hasta tres como tuyas; "
                       "al cumplirlas se celebra. Y cada semana de juego oyes un resumen corto de cómo te va, y al acabar cada estación uno más largo. Con solo el de cada "
                       "estación, sin el semanal. Con no, nada de esto."))]
