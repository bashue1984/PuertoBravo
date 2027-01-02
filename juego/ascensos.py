"""Los que esperan un ascenso que no cabe (1.8.5, foro, mensaje 1013). Opción «ascensos_espera» (Opciones, Tu banda, tu
armero y tu taller).

En una banda grande solo caben unos pocos capos (uno por cada seis) y un lugarteniente. Antes, quien merecía subir y no
tenía hueco se quedaba callado, sin nada. Ahora:

- Quien lo merece y no cabe pasa a la lista «Esperan ascenso», en Tu banda, Rangos: quién, a qué rango y desde cuándo.
- Los grados dentro de cada rango (veterano, de confianza): no necesitan hueco, suben su paga y su lealtad.
- Otras formas de contentarle: una paga extra, un encargo de confianza, el mando de una de tus sedes (sedes_banda.py) o
  prometerle el siguiente hueco. Si cumples la
  promesa, gana mucha lealtad; si asciendes a otro en su lugar, o pasa el plazo con hueco y no lo haces, la pierde.
- Un aviso agrupado de vez en cuando, en vez de uno por persona.
- Con «tienen paciencia», que es lo de serie, esperar no les quita nada; con «se quejan», van perdiendo lealtad poco a
  poco si no haces nada; con «se pueden ir», además alguien muy poco leal que lleva mucho esperando se marcha a otra banda.

Subsistema p.sis.ascensos; el estado en j.ascensos (estado_evolucion.py). Los números, los grados y las frases, en los
datos (evolucion.json, sección ascensos_banda) y en el editor.
"""
import random

from .i18n import tr
from . import modo_banda, nucleo_lealtad as NL
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .gente import BANDAS
from . import grupo_datos
from .menus import Menu, Opcion

AJ = Ajustes("ascensos_banda", {
    "grados_max": 2, "grado_sueldo_pct": 15, "grado_lealtad": 6, "paga_extra": 300, "paga_lealtad": 8, "encargo_lealtad": 5, "encargo_meritos": 2, "encargo_dias": 7,
    "promesa_lealtad": 15, "promesa_rota": 20, "mando_lealtad": 10, "promesa_dias": 3, "queja_dias": 7, "queja_resta": 3, "irse_dias": 30, "irse_lealtad": 25, "irse_pct": 20, "aviso_dias": 7,
}, {
    "grados": [tr("veterano|veterana"), tr("de confianza|de confianza")],
    "frases_esperan": [tr("En tu banda esperan un ascenso para el que no hay hueco: {lista}. Lo ves en Tu banda, Rangos.")],
    "frases_grado": [tr("{n} pasa a ser {grado}. «No se me olvidará.»")],
    "frases_paga": [tr("{n} recibe {e} euros y lo entiende: «Esperaré mi momento.»")],
    "frases_encargo": [tr("Le das a {n} un encargo de confianza. Se le ve orgullos{o}.")],
    "frases_promesa": [tr("Le prometes a {n} el siguiente hueco. «Te tomo la palabra.»")],
    "frases_cumple": [tr("{n} recuerda que se lo prometiste, y lo has cumplido.")],
    "frases_rota": [tr("{n} se entera de que el hueco que le prometiste es para otro. No lo olvidará.")],
    "frases_mando": [tr("{n} lleva desde hoy la sede de {barrio}. «No te fallaré.»")],
    "frases_queja": [tr("{n} está cansad{o} de esperar su ascenso.")],
    "frases_se_va": [tr("{n} se ha cansado de esperar y se ha ido con {banda}.")],
}, cero=("mando_lealtad", "grado_sueldo_pct", "grado_lealtad", "paga_lealtad", "encargo_lealtad", "encargo_meritos", "promesa_lealtad", "promesa_rota", "queja_resta", "irse_pct"))

MODOS = ("paciencia", "quejas", "se_van")
_SIN_HUECO = "no caben"


def modo(p):
    try:
        v = p.cfg["ascensos_espera"]
    except (KeyError, TypeError, AttributeError):
        v = "paciencia"
    return v if v in MODOS else "paciencia"


def _o(f):
    return "a" if f.get("g") == "m" else "o"


@registrar
class Ascensos(Subsistema):
    nombre = "ascensos"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def _activo(self):
        return hasattr(self.p, "banda_fichas") and hasattr(self.p, "bp_ascenso") and self.p.bp_activa() and not grupo_datos.es_grupo(self.p.j)

    # ------------------------------------------------------------------ quién espera
    def sin_hueco(self, f):
        """El rango al que no puede subir por falta de hueco, o None."""
        sig, motivo = self.p.bp_ascenso(f)
        return sig if sig is not None and motivo and _SIN_HUECO in motivo else None

    def esperan(self):
        """[(ficha, rango, días)] de quien espera, el que más lleva primero."""
        st = self.j.ascensos
        out = []
        for f in self.p.banda_fichas():
            if NL.sin_presion(self.p, f):
                continue
            r = self.sin_hueco(f)
            if r is not None:
                desde = int(st.esperan.setdefault(str(f["id"]), self.p.dia))
                out.append((f, r, self.p.dia - desde))
        return sorted(out, key=lambda x: -x[2])

    def grado(self, f):
        return int(self.j.ascensos.grados.get(str(f["id"]), 0))

    def grado_txt(self, f):
        g = self.grado(f)
        lista = AJ.lista("grados")
        if g <= 0 or not lista:
            return ""
        masc, _, fem = lista[min(g, len(lista)) - 1].partition("|")
        return (fem or masc) if f.get("g") == "m" else masc

    def factor_sueldo(self, f):
        """Lo que sube su paga por su grado (banda_propia.bp_sueldo)."""
        return 1.0 + self.grado(f) * AJ("grado_sueldo_pct") / 100.0

    # ------------------------------------------------------------------ contentarle
    def _leal(self, f, n):
        NL.poner(self.p, f, max(0, min(100, int(f.get("lealtad", 50)) + int(n))))

    def dar_grado(self, f):
        if self.grado(f) >= AJ.entero("grados_max"):
            return tr("{n} ya tiene el grado más alto de su rango.").format(n=f["n"])
        self.j.ascensos.grados[str(f["id"])] = self.grado(f) + 1
        self._leal(f, AJ("grado_lealtad"))
        self.p.son("banda_ascenso", cat="interfaz", vol=0.7)
        return AJ.frase("frases_grado", n=f["n"], grado=self.grado_txt(f))

    def paga(self, f):
        if not self.p.pagar(AJ.entero("paga_extra")):
            return ""
        self._leal(f, AJ("paga_lealtad"))
        self.j.ascensos.esperan[str(f["id"])] = self.p.dia             # vuelve a contar desde hoy
        self.p.son("dinero", cat="interfaz")
        return AJ.frase("frases_paga", n=f["n"], e=AJ.entero("paga_extra"))

    def encargo(self, f):
        hoy = f.setdefault("trato", {})
        if int(hoy.get("encargo_confianza", -99)) + AJ("encargo_dias") > self.p.dia:
            return tr("Ya le diste un encargo de confianza hace poco a {n}.").format(n=f["n"])
        hoy["encargo_confianza"] = self.p.dia
        self._leal(f, AJ("encargo_lealtad"))
        self.p.bp_merito(f, AJ.entero("encargo_meritos"))
        return AJ.frase("frases_encargo", n=f["n"]).replace("{o}", _o(f))

    def prometer(self, f):
        self.j.ascensos.promesa[str(f["id"])] = self.p.dia
        return AJ.frase("frases_promesa", n=f["n"])

    def con_mando(self, f):
        """¿Lleva el mando de una de tus sedes? (sedes_banda.py)"""
        return any(x.get("mando") == f["id"] for x in self.p.sis.sedes.lista() if not x.get("nucleo_leal"))

    def dar_mando(self, f):
        libre = next((x for x in self.p.sis.sedes.lista() if not x.get("nucleo_leal") and not x.get("mando")), None)
        if libre is None:
            return tr("Todas tus sedes tienen ya a alguien al mando.")
        libre["mando"] = f["id"]
        self._leal(f, AJ("mando_lealtad"))
        return AJ.frase("frases_mando", n=f["n"], barrio=self.p.sis.sedes.nombre_barrio(libre))

    def al_ascender(self, f, rango):
        """banda_propia.bp_ascender: se cumple su promesa, o se rompe la de otro que esperaba ese rango."""
        st = self.j.ascensos
        st.esperan.pop(str(f["id"]), None)
        avisos = []
        if st.promesa.pop(str(f["id"]), None) is not None:
            self._leal(f, AJ("promesa_lealtad"))
            avisos.append(AJ.frase("frases_cumple", n=f["n"]))
        for otro, r, _ in self.esperan():
            if str(otro["id"]) in st.promesa and r["id"] == rango["id"] and otro is not f:
                st.promesa.pop(str(otro["id"]))
                self._leal(otro, -AJ("promesa_rota"))
                avisos.append(AJ.frase("frases_rota", n=otro["n"]))
        return " ".join(avisos)

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia):
        p, st = self.p, self.j.ascensos
        if not self._activo():
            return
        if modo_banda.nucleo(p):
            # El tiempo en pausa no cuenta como espera ni incumple una promesa.
            for pendientes in (st.esperan, st.promesa):
                for fid in pendientes:
                    pendientes[fid] = min(dia, int(pendientes[fid]) + 1)
            return
        lista = self.esperan()
        ids = {str(f["id"]) for f, _, _ in lista}
        for k in [k for k in st.esperan if k not in ids]:
            st.esperan.pop(k)
        avisos = []
        for f, r, dias in lista:
            fid = str(f["id"])
            prometido = st.promesa.get(fid)
            if prometido is not None and p.bp_hueco_rango(r) and dia - int(prometido) > AJ("promesa_dias"):
                st.promesa.pop(fid)                              # había hueco y no lo cumpliste
                self._leal(f, -AJ("promesa_rota"))
                avisos.append(AJ.frase("frases_rota", n=f["n"]))
            if modo(p) == "paciencia" or prometido is not None or self.con_mando(f):
                continue
            if dias and dias % AJ.entero("queja_dias") == 0:
                self._leal(f, -AJ("queja_resta"))
                avisos.append(AJ.frase("frases_queja", n=f["n"]).replace("{o}", _o(f)))
            if (modo(p) == "se_van" and dias >= AJ("irse_dias") and int(f.get("lealtad", 50)) <= AJ("irse_lealtad")
                    and random.random() * 100 < AJ("irse_pct")):
                rival = random.choice([b["nombre"] for b in BANDAS if b.get("nombre") != p.j.banda_nombre] or [tr("otra banda")])
                p.banda_echar(f["id"], callar=True)
                st.esperan.pop(fid, None)
                avisos.append(AJ.frase("frases_se_va", n=f["n"], banda=rival))
        if lista and (st.aviso < 0 or dia - st.aviso >= AJ("aviso_dias")):
            st.aviso = dia
            avisos.insert(0, AJ.frase("frases_esperan", lista=", ".join(tr("{n}, {d} días").format(n=f["n"], d=d) for f, _, d in lista[:5])))
        for t in avisos:
            p.decir(t)

    # ------------------------------------------------------------------ menús
    def opciones_rangos(self, Opcion):
        """En Tu banda, Rangos: la lista de quien espera."""
        if not self._activo():
            return []
        return [Opcion(lambda: tr("Esperan ascenso sin hueco: {n}").format(n=len(self.esperan())), self.menu,
                       ayuda=tr("Quien ya lo merece pero no cabe en el rango siguiente. Puedes darle un grado, una paga, un encargo de confianza o prometerle el siguiente hueco."))]

    def menu(self):
        app = self.p.app

        def de_uno(f, r, dias):
            def g():
                def hacer(fn):
                    def h():
                        t = fn(f)
                        app.cerrar(mm)
                        if t:
                            app.decir(t + " " + tr("Lealtad {l} de 100.").format(l=f.get("lealtad", 0)), True)
                        m.refrescar(False)
                    return h
                ops = [Opcion(tr("{n}: merece ser {r} y no cabe. Lleva {d} días esperando. Lealtad {l}.").format(n=f["n"], r=r["nombre"], d=dias, l=f.get("lealtad", 0))
                              + (" " + tr("Es {g}.").format(g=self.grado_txt(f)) if self.grado(f) else "")
                              + (" " + tr("Le prometiste el siguiente hueco.") if str(f["id"]) in self.j.ascensos.promesa else ""), ayuda=tr("Este miembro ya merece el rango siguiente, pero no hay sitio. Intro para darle un encargo de confianza, prometerle el ascenso o dejarle una sede."))]
                if self.grado(f) < AJ.entero("grados_max"):
                    ops.append(Opcion(tr("Darle un grado dentro de su rango"), hacer(self.dar_grado),
                                      ayuda=tr("No necesita hueco. Cobra un {s} por ciento más y gana lealtad.").format(s=AJ.entero("grado_sueldo_pct"))))
                ops += [Opcion(tr("Una paga extra: {e} euros").format(e=AJ.entero("paga_extra")), hacer(self.paga), ayuda=tr("Gana lealtad y vuelve a contar su espera desde hoy.")),
                        Opcion(tr("Un encargo de confianza"), hacer(self.encargo), ayuda=tr("Gana lealtad y algún mérito. Uno cada semana.")),
                        *([Opcion(tr("Darle el mando de una de tus sedes"), hacer(self.dar_mando),
                                  ayuda=tr("Lleva una sede: gana lealtad y, mientras la lleve, no se queja de esperar."))] if any(not x.get("nucleo_leal") for x in self.p.sis.sedes.lista()) and not self.con_mando(f) else []),
                        Opcion(tr("Prometerle el siguiente hueco"), hacer(self.prometer),
                               ayuda=tr("Mientras se lo debas, no se queja. Si asciendes a otro a ese rango, o hay hueco y no le subes en unos días, la pierde."))]
                ops.append(Opcion(tr("Volver"), lambda: app.cerrar(mm), ayuda=tr("Vuelve atrás. También sirve Escape.")))
                mm = Menu(app, f["n"], ops)
                app.abrir(mm)
            return g

        def ops():
            lista = [Opcion(tr("{n}, a {r}: {d} días").format(n=f["n"], r=r["nombre"], d=d), de_uno(f, r, d), ayuda=tr("Un miembro que espera un ascenso: el rango que merece y los días que lleva esperando. Intro para decidir qué hacer.")) for f, r, d in self.esperan()]
            if not lista:
                lista.append(Opcion(tr("Nadie espera ahora un ascenso que no quepa"), ayuda=tr("No hay nadie de tu banda esperando un ascenso.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            return lista
        m = Menu(app, tr("Esperan ascenso"), ops)
        app.abrir(m)


def opciones(lista_p):
    return [lista_p("ascensos_espera", tr("Los de tu banda que esperan un ascenso"),
                    {"paciencia": tr("tienen paciencia"), "quejas": tr("se quejan poco a poco"), "se_van": tr("se pueden ir a otra banda")},
                    tr("En una banda grande solo caben unos pocos capos y un lugarteniente. Quien merece subir y no cabe sale en Tu banda, Rangos, Esperan ascenso, y "
                       "puedes darle un grado dentro de su rango, una paga extra, un encargo de confianza o prometerle el siguiente hueco. De vez en cuando se avisa de "
                       "quién espera, todos juntos. Con tienen paciencia, que es lo de serie, esperar no les quita nada; con se quejan, van perdiendo algo de lealtad "
                       "si no haces nada; con se pueden ir, además alguien muy poco leal que lleva mucho esperando puede marcharse a otra banda."))]
