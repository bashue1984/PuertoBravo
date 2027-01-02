"""Qué has pescado: la especie, lo que mide y pesa, si es un récord y lo que vale.

- Cada captura tiene su tamaño, entre el mínimo y el máximo de su especie (los peces de los datos dicen kilos y
  centímetros), y vale según ese tamaño. Lo que no es un pez, o no dice cuánto pesa, se dice por su nombre y su valor.
- El libro de capturas guarda el mejor ejemplar de cada especie: está en el móvil, en El campo, y en la lonja.
- En la lonja hay una pizarra con el récord de cada especie y quién lo tiene, distinto en cada partida: si lo bates, tu
  nombre va a la pizarra y te dan un premio.
- El concurso de pesca dice también la especie, y lo que sacas en él cuenta para tu libro.

Opción «pesca_detalle»: como_antes (la frase de siempre), corto, normal o completo. Que han picado se dice siempre, además
de sonar. Los números y las frases, en mar_abierto.json, sección pesca_capturas. Subsistema p.sis.capturas, en j.capturas."""
import random

from . import contenido
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

GRADOS = ("como_antes", "corto", "normal", "completo")

AJ = Ajustes("pesca_capturas", {
    "suerte_min": 0.8, "suerte_max": 1.3, "marca_min": 0.8, "marca_max": 0.97, "premio_veces": 1.5, "premio_min": 25, "premio_prestigio": 0.5,
}, {
    "frases_pican": [tr("¡Pican!")],
    "frases_primera": [tr("Es el primero de su especie que sacas."), tr("No habías sacado ninguno así: va a tu libro de capturas.")],
    "frases_record": [tr("Es tu récord de esta especie."), tr("Nunca habías sacado uno tan grande de esta especie.")],
    "frases_pizarra": [tr("Y bate el récord de la lonja, que era de {quien}, con {kilos}: tu nombre va a la pizarra y te dan {euros}."),
                       tr("En la lonja no han visto otro igual: le quitas el récord a {quien}, que lo tenía con {kilos}, y te llevas {euros} de premio.")],
    "duenos": [tr("la patrona del Gaviota"), tr("un viejo de Cala Brava"), tr("el farero"), tr("la cuadrilla del muelle"), tr("una bióloga de paso"), tr("el cocinero de la taberna")],
}, cero=("premio_veces", "premio_min", "premio_prestigio"))


def num(d, k, serie=0.0):
    try:
        n = float(d.get(k, serie))
        return n if n == n else serie
    except (TypeError, ValueError, AttributeError):
        return serie


def decimal(n, cifras=1):
    """Un número con coma, sin ceros de más: 2,3 o 12."""
    t = f"{float(n):.{cifras}f}"
    return (t.rstrip("0").rstrip(".") if "." in t else t).replace(".", ",")


def kilos(kg):
    """Lo que pesa, dicho: en gramos lo pequeño y en kilos lo demás."""
    kg = float(kg)
    if kg < 1:
        g = max(1, int(round(kg * 1000)))
        g = g if g < 100 else int(round(g / 10.0)) * 10
        return tr("1 gramo") if g == 1 else tr("{n} gramos").format(n=g) if g < 1000 else tr("1 kilo")
    t = decimal(kg, 0 if kg >= 30 else 1)
    return tr("1 kilo") if t == "1" else tr("{n} kilos").format(n=t)


def largo(cm):
    """Lo que mide: en centímetros, y desde el metro y medio, en metros."""
    cm = float(cm)
    if cm >= 150:
        return tr("{n} metros").format(n=decimal(cm / 100.0))
    return tr("{n} centímetros").format(n=int(round(cm)))


def entre(pez, que, parte):
    """El valor de un pez entre su mínimo y su máximo, según la parte (de 0, el más pequeño, a 1); None si los datos no lo dicen."""
    a, b = sorted((num(pez, que + "_min"), num(pez, que + "_max")))
    if a <= 0:
        return None
    return a * (b / a) ** max(0.0, min(1.0, parte))              # los grandes, los menos: como en el mar


def en_frase(nombre):
    """El nombre con mayúscula, para empezar."""
    return nombre[:1].upper() + nombre[1:]


@registrar
class Capturas(Subsistema):
    nombre = "capturas"

    def grado(self):
        g = self.p.cfg["pesca_detalle"]
        return g if g in GRADOS else "normal"

    def st(self):
        return self.j.capturas

    # ------------------------------------------------------------------ pescar
    def pican(self):
        """Que han picado, dicho además de sonar: quien no oiga bien el sonido también llega a tiempo."""
        self.p.decir(AJ.frase("frases_pican"), True)

    def medir(self, pez):
        """Lo que sale del agua: {"nombre", "suerte", "kg", "cm"}. La suerte dice el tamaño y, con él, lo que vale."""
        a, b = sorted((AJ("suerte_min"), AJ("suerte_max")))
        suerte = random.uniform(a, b)
        parte = (suerte - a) / (b - a) if b > a else 0.5
        kg, cm = entre(pez, "kg", parte), entre(pez, "cm", parte)
        out = {"nombre": pez["nombre"], "suerte": suerte}
        if kg is not None:
            out["kg"] = round(kg, 3)
        if cm is not None:
            out["cm"] = round(cm, 1)
        return out

    def pescado(self, captura, aviso=""):
        """Ya es tuya (va en j.pescado): se apunta en el libro y se dice. `aviso` es lo de la veda, en la misma frase."""
        p = self.p
        marca = self.apuntar(captura)
        n = len(self.j.pescado)
        if self.grado() == "como_antes":
            t = tr('¡Has pescado {nombre}! Llevas {len} capturas. Véndelas en una pescadería o en la lonja.').format(nombre=captura["nombre"], len=n)
            p.decir((t + " " + aviso).strip(), True)
            return
        partes = [self.una_txt(captura, True), marca["texto"], aviso]
        if self.grado() == "normal":
            partes.append(tr("Es tu única captura.") if n == 1 else tr("Llevas {n} capturas.").format(n=n))
        elif self.grado() == "completo":
            total = sum(int(x.get("valor", 0) or 0) for x in self.j.pescado)
            partes += [marca["antes"], tr("Es tu única captura. Se vende en una pescadería o en la lonja.") if n == 1 else
                       tr("Llevas {n} capturas, que valen {euros} en una pescadería o en la lonja.").format(n=n, euros=euros(total))]
        p.decir(" ".join(t for t in partes if t), True)

    def una_txt(self, c, recien=False):
        """Una captura, con el detalle de la opción: «Una lubina de 2,3 kilos. Vale 40 euros»."""
        g = self.grado()
        cuanto = [kilos(c["kg"])] if c.get("kg") else []
        if c.get("cm") and g == "completo":
            cuanto.append(largo(c["cm"]))
        nombre = en_frase(str(c.get("nombre", "")))
        if len(cuanto) == 2:
            t = tr("{pez}, de {kilos} y {largo}").format(pez=nombre, kilos=cuanto[0], largo=cuanto[1])
        elif cuanto:
            t = tr("{pez}, de {kilos}").format(pez=nombre, kilos=cuanto[0])
        else:
            t = nombre
        t = tr("¡{captura}!").format(captura=t) if recien and g != "corto" else t + "."
        if g != "corto" or not recien:
            t += " " + tr("Vale {euros}.").format(euros=euros(int(c.get("valor", 0) or 0)))
        return t

    # ------------------------------------------------------------------ el libro y la pizarra
    def apuntar(self, c):
        """Al libro. Devuelve {"texto": lo que se dice del récord, "antes": el anterior, para quien lo quiere todo}."""
        out = {"texto": "", "antes": ""}
        kg = float(c.get("kg") or 0)
        libro = self.st().especies
        ficha = libro.get(c["nombre"])
        ficha = ficha if isinstance(ficha, dict) else None
        antes = num(ficha, "kg") if ficha else 0.0
        if ficha is None:
            ficha = libro[c["nombre"]] = {"n": 0, "kg": 0.0, "cm": 0.0, "valor": 0, "dia": self.p.dia, "mapa": self.p.mundo.id}
            out["texto"] = AJ.frase("frases_primera") if kg else ""
        ficha["n"] = int(num(ficha, "n")) + 1
        if kg <= 0:
            ficha["valor"] = max(int(num(ficha, "valor")), int(c.get("valor", 0) or 0))
            return out
        if kg > antes:
            ficha.update(kg=kg, cm=float(c.get("cm") or 0), valor=int(c.get("valor", 0) or 0), dia=self.p.dia, mapa=self.p.mundo.id)
            if antes > 0:
                out["texto"] = AJ.frase("frases_record")
                out["antes"] = tr("El anterior pesaba {kilos}.").format(kilos=kilos(antes))
            out["texto"] = (out["texto"] + " " + self._pizarra(c, kg)).strip()
            if out["texto"] and (antes > 0 or c["nombre"] in self.st().pizarra):
                self.p.son("logro", cat="interfaz", vol=0.5)
        elif self.grado() == "completo":
            out["antes"] = tr("Tu récord sigue en {kilos}.").format(kilos=kilos(antes))
        return out

    def _pez(self, nombre):
        return next((x for x in self.p.datos.get("peces") or [] if isinstance(x, dict) and x.get("nombre") == nombre), None)

    def marca(self, nombre):
        """El récord de la lonja para una especie al empezar la partida: (quién lo tiene, kilos), o None. Cada partida, el suyo."""
        pez = self._pez(nombre)
        if pez is None or entre(pez, "kg", 1.0) is None or num(pez, "valor") <= 0:
            return None
        r = random.Random("{}-pizarra-{}".format(getattr(self.j, "semilla", 0), nombre))
        return r.choice(AJ.lista("duenos")), entre(pez, "kg", AJ.entre("marca_min", "marca_max", r))

    def _pizarra(self, c, kg):
        """Si bates el récord de la lonja, a la pizarra, con su premio: una vez por especie."""
        p, st = self.p, self.st()
        if p.en_servidor or c["nombre"] in st.pizarra:
            return ""
        m = self.marca(c["nombre"])
        if m is None or kg <= m[1]:
            return ""
        st.pizarra.append(c["nombre"])
        premio = int(max(AJ("premio_min"), AJ("premio_veces") * int(c.get("valor", 0) or 0)))
        contenido.ingreso(p, "pesca", premio)
        p.dar_dinero(premio)
        p.cambiar_ciudadania(AJ("premio_prestigio"))
        return AJ.frase("frases_pizarra", quien=m[0], kilos=kilos(m[1]), euros=euros(premio))

    def ficha_txt(self, nombre):
        """Una especie del libro: cuántas llevas y la mejor."""
        f = self.st().especies.get(nombre) or {}
        n = int(num(f, "n"))
        cuantas = tr("una") if n == 1 else str(n)
        if num(f, "kg") <= 0:
            return tr("{pez}: {n}. La de más valor, {euros}.").format(pez=en_frase(nombre), n=cuantas, euros=euros(int(num(f, "valor"))))
        mapa = self.p.mapas.get(f.get("mapa"))
        t = tr("{pez}: {n}. La mejor, {kilos}").format(pez=en_frase(nombre), n=cuantas, kilos=kilos(num(f, "kg")))
        if num(f, "cm") > 0:
            t += tr(" y {largo}").format(largo=largo(num(f, "cm")))
        return t + (tr(", en {sitio}, el {dia}.").format(sitio=mapa.nombre, dia=self.p.fecha_txt(int(num(f, "dia")))) if mapa is not None else ".")

    def marca_txt(self, nombre):
        if self.p.en_servidor:
            return ""
        if nombre in self.st().pizarra:
            return tr("El récord de la lonja es tuyo.")
        m = self.marca(nombre)
        return tr("El récord de la lonja lo tiene {quien}, con {kilos}.").format(quien=m[0], kilos=kilos(m[1])) if m else ""

    def menu_libro(self):
        """El libro de capturas: cada especie, tu mejor ejemplar y el récord de la lonja."""
        app, libro = self.p.app, self.st().especies
        ops = [Opcion(lambda x=x: self.ficha_txt(x), lambda x=x: app.decir(self.marca_txt(x) or self.ficha_txt(x), True),
                      ayuda=lambda x=x: self.marca_txt(x) or tr("Lo mejor que has sacado de esta especie."), callado=True)
               for x in sorted(libro, key=lambda x: -num(libro[x], "kg"))]
        faltan = self.sin_pescar()
        if faltan:
            ops.append(Opcion(tr("Te faltan {n} especies").format(n=len(faltan)) if len(faltan) > 1 else tr("Te falta una especie"),
                              lambda: app.decir(", ".join(faltan) + ".", True), callado=True, ayuda=tr("Intro dice cuáles. Cada una vive en unas aguas: el mar, alta mar, los ríos o los lagos.")))
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
        m = Menu(app, tr("Tu libro de capturas: {n} especies").format(n=len(libro)) if len(libro) != 1 else tr("Tu libro de capturas: una especie"), ops)
        app.abrir(m)
        return m

    def sin_pescar(self):
        """Las especies de tus mapas que aún no has sacado nunca."""
        return [x["nombre"] for x in self.p.datos.get("peces") or [] if isinstance(x, dict) and num(x, "valor") > 0 and entre(x, "kg", 0) and x.get("nombre")
                and x["nombre"] not in self.st().especies and (not x.get("mapas") or any(m in self.p.mapas for m in x["mapas"]))]

    def menu_capturas(self, refrescar=None):
        """En la lonja: lo que traes sin vender, una a una, y el libro."""
        app = self.p.app

        def cerrar():
            app.cerrar(m)
            if refrescar:
                refrescar()
        ops = [Opcion(self.una_txt(x) + (" " + tr("Está en veda.") if x.get("veda") else ""), ayuda=self.marca_txt(x.get("nombre")) or tr("Lo que has sacado y aún no has vendido."))
               for x in self.j.pescado if isinstance(x, dict)]
        ops += self.opciones_campo(Opcion)
        ops.append(Opcion(tr("Volver"), cerrar, ayuda=tr("Vuelve atrás. También sirve Escape.")))
        m = Menu(app, tr("Tus capturas: {n}").format(n=len(self.j.pescado)), ops)
        app.abrir(m)
        return m

    def opciones_campo(self, Opcion_):
        """En el móvil, en El campo."""
        n = len(self.st().especies)
        if not n:
            return []
        return [Opcion_(tr("Libro de capturas: {n} especies").format(n=n) if n != 1 else tr("Libro de capturas: una especie"), self.menu_libro,
                        ayuda=tr("El mejor ejemplar que has pescado de cada especie, dónde y cuándo, y el récord de la lonja."))]

    # ------------------------------------------------------------------ el concurso de pesca (torneos.py)
    def de_concurso(self, kg, rng=random):
        """Qué especie es una pieza del concurso que pesa esos kilos, y se apunta en el libro. Devuelve lo que se dice."""
        peces = [x for x in self.p.datos.get("peces") or [] if isinstance(x, dict) and "mar" in (x.get("aguas") or ["mar"]) and not x.get("mapas")
                 and num(x, "valor") > 0 and entre(x, "kg", 0) and entre(x, "kg", 0) <= kg <= entre(x, "kg", 1)]
        if not peces or self.grado() == "como_antes":
            return tr("¡Uno de {k} kilos!").format(k=str(kg).replace(".", ","))
        pez = rng.choices(peces, weights=[max(0.1, num(x, "peso", 1)) for x in peces])[0]
        a, b = entre(pez, "kg", 0), entre(pez, "kg", 1)
        parte = (kg - a) / (b - a) if b > a else 0.5
        c = {"nombre": pez["nombre"], "kg": kg, "cm": entre(pez, "cm", parte) or 0, "valor": int(num(pez, "valor"))}
        t = tr("¡{pez}, de {kilos}!").format(pez=en_frase(pez["nombre"]), kilos=kilos(kg))
        libro = self.st().especies
        antes = num(libro.get(pez["nombre"]) or {}, "kg")
        ficha = libro.setdefault(pez["nombre"], {"n": 0, "kg": 0.0, "cm": 0.0, "valor": 0, "dia": self.p.dia, "mapa": self.p.mundo.id})
        ficha["n"] = int(num(ficha, "n")) + 1
        if kg > antes:
            ficha.update(kg=kg, cm=c["cm"], valor=c["valor"], dia=self.p.dia, mapa=self.p.mundo.id)
            if antes > 0 and self.grado() != "corto":
                t += " " + tr("Tu récord.")
        return t


def opciones(si_no, lista_p, D):
    return [lista_p("pesca_detalle", tr("Cuánto se dice de lo que pescas"),
                    {"como_antes": tr("como antes"), "corto": tr("corto"), "normal": tr("normal"), "completo": tr("completo")},
                    tr("Al sacar un pez. Con normal, que es lo de serie, se dicen la especie, lo que pesa, si es un récord tuyo o de la lonja, lo que vale y cuántas capturas llevas. "
                       "Con corto, solo la especie, lo que pesa y si es un récord. Con completo, además lo que mide, tu récord anterior y lo que vale todo lo que llevas. "
                       "Con como antes, solo la especie y cuántas llevas. Vale al pescar desde la orilla, desde un muelle, desde un barco y en el concurso de pesca. "
                       "Que han picado se dice siempre, además de sonar."))]
