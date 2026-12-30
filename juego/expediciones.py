"""Cuaderno de las expediciones del tomo. Cada mapa conserva sus provisiones y sus jornadas."""
from . import alimentos_infinitos, ecologia_local as EL, estado_redes as ER, fenomenos_locales as FL
from .i18n import tr


def valida(f):
    return (f.get("expedicion") in ("valle", "glaciacion", "supererupcion")
            and type(f.get("raciones")) is int and 1 <= f["raciones"] <= 30
            and all(isinstance(f.get(k), str) and f[k] for k in ("hallazgo", "rescate", "provisiones"))
            and all(isinstance(f.get(k), list) and len(f[k]) == 3 and all(isinstance(a, str) and a for a in f[k])
                    for k in ("especies", "sonidos")))


def ayuda():
    return tr("I lee el cuaderno. R repone una ración a cambio de una jornada. En la segunda parada puedes rescatar y proteger la zona por una ración extra.")


class Cuaderno:
    def __init__(self, pagina):
        self.p, self.f, self.d = pagina.p, pagina.f, pagina.d
        self.d.setdefault("raciones", self.f["raciones"])
        self.d.setdefault("jornadas", 0)
        self.d.setdefault("avistados", [])

    def paraje(self):
        if ER.disponible(self.p):
            return EL.Paraje(self.p, self.f["anio"])

    def abrir(self):
        aviso = ""
        if not self.d.get("iniciada"):
            self.d["iniciada"] = True
            e = self.paraje()
            if e and self.f["expedicion"] != "valle":
                aviso = FL.evento(e, self.f["expedicion"])
        return " ".join(filter(None, (aviso, self.resumen())))

    def resumen(self):
        d = self.d
        comida = tr("ilimitadas") if alimentos_infinitos.activo(self.p) else d["raciones"]
        frases = [tr("Jornadas locales, {n}. Raciones, {r}.").format(n=d["jornadas"], r=comida)]
        if d.get("hallazgo"):
            frases.append(tr(self.f["hallazgo"]) + ".")
        if d["avistados"]:
            e = self.paraje()
            if e:
                nombres = [tr(e.fichas[k]["nombre"]) for k in d["avistados"] if k in e.fichas]
                if nombres:
                    frases.append(tr("Especies observadas. {lista}.").format(lista=", ".join(nombres)))
        if d.get("rescate"):
            frases.append(tr("Rescate completado."))
        if d["paso"] == 3:
            frases.append(tr("Expedición terminada."))
        return " ".join(frases)

    def reponer(self):
        if self.d["paso"] == 3 or alimentos_infinitos.activo(self.p):
            return self.resumen()
        if self.d["raciones"] >= self.f["raciones"] + 1:
            return tr("No cabe otra ración.")
        self.d["raciones"] += 1
        self.d["jornadas"] += 1
        e = self.paraje()
        aviso = FL.paso(e) if e else ""
        self.p.son("menu_ok", cat="interfaz")
        return " ".join(filter(None, (tr(self.f["provisiones"]), aviso, self.resumen())))

    def resolver(self, n, rescate):
        """No avanza ni altera la población si falta comida."""
        coste = 2 if rescate else 1
        if not alimentos_infinitos.activo(self.p):
            if self.d["raciones"] < coste:
                return False, tr("Faltan víveres. Pulsa Escape para volver al mapa y R para reponer una ración.")
            self.d["raciones"] -= coste
        self.d["jornadas"] += 1
        if n == 1:
            self.d["hallazgo"] = True
        e = self.paraje()
        mensajes = []
        if rescate:
            self.d["rescate"] = True
            mensajes.append(tr("Rescate completado."))
        if e:
            k = self.f["especies"][n - 1]
            especie = e.fichas.get(k)
            if especie:
                if rescate:
                    e.d.setdefault("reservas", {})[especie["habitat"]] = True
                if e.actual(k) and k not in self.d["avistados"]:
                    self.d["avistados"].append(k)
                    mensajes.append(e.etiqueta(k) + ".")
            if n == 3 and self.f["expedicion"] != "valle":
                mensajes.append(FL.refugio(e))
            mensajes.append(FL.paso(e))
        if self.p.cfg["naturaleza_sonidos"] != "no":
            self.p.son(self.f["sonidos"][n - 1], cat="ambiente", vol=.45)
        return True, " ".join(filter(None, mensajes))
