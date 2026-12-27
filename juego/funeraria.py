"""Despedir a los tuyos (versión 1.8.3, lo que pide el foro tras la 1.8.2). Opcional: con la opción «Despedir a los
tuyos que caen» en no, quien cae de tu banda se va sin más, como siempre.

Con la opción en sí, cuando uno de los tuyos cae (defendiendo un barrio, en una pelea, en un asalto a tus barrios), se
apunta. En el cementerio, que ya estaba en el mapa (museos.py: el Cementerio de la Alameda y los demás de los datos), la
funeraria del cementerio le organiza el entierro: el coche fúnebre, las campanas, la banda que viene a despedirle, unas
palabras (recordarle, prometer que no quedará así o callar), las flores y la tierra. Se vive por partes, como una
ceremonia: Intro adelanta, N repite, Tabulador dice el momento y Escape sale. Despedirle sube el ánimo y la lealtad de
la banda; si pasan los días y nadie le despide, la banda lo nota.

Solo sin conexión: en un servidor la banda la lleva el servidor. Los números y las frases están en los datos
(foro_183.json, funeraria) y en el editor de mods.
"""
from . import contenido
from .i18n import tr
from . import nucleo_lealtad as NL
from . import ciclo_vida as C, identidad_prision as IP

from .ajustes import Ajustes

AJ = Ajustes("funeraria", {
    "precio": 1500, "plazo_dias": 7, "banda_lealtad": 4, "olvido_lealtad": 3, "animo": 6, "venganza_fama": 2, "horas": 2,
    "seg_corto": 4, "seg_medio": 7, "seg_largo": 10,
}, {
    "frases_cae": [tr("{n} ha caído. Si quieres despedirle como merece, la funeraria del cementerio se encarga del entierro."),],
    "frases_coche": [tr("El coche fúnebre entra despacio por la avenida de cipreses. Detrás, a pie, los tuyos."),
                     tr("Llega el coche fúnebre con el ataúd de {n}. Lo bajan entre cuatro de la banda.")],
    "frases_banda": [tr("Vienen {cuantos} de los tuyos, con traje oscuro y gafas de sol. Nadie dice nada."), tr("La banda entera está aquí: {cuantos}, en silencio, con las manos cruzadas.")],
    "frases_palabras": [tr("Todos te miran: te toca decir unas palabras por {n}.")],
    "frases_recordar": [tr("Hablas de {n}: de la primera vez que os visteis, de lo que se reía, de lo que hizo por los demás. Alguien deja escapar un sollozo."),],
    "frases_venganza": [tr("«Esto no va a quedar así», dices. «Quien le hizo esto lo va a pagar». La banda asiente: lo han oído todos."),],
    "frases_callar": [tr("No dices nada. Te quedas mirando el ataúd un buen rato. A veces el silencio lo dice todo."),],
    "frases_flores": [tr("Cada uno deja una flor sobre el ataúd. La tuya, la última."),],
    "frases_tierra": [tr("Bajan el ataúd. La primera palada de tierra suena hueca. Luego otra, y otra."),],
    "frases_fin": [tr("Se acabó. Los tuyos se despiden de ti uno a uno, con un apretón de manos o un abrazo: hoy sois más banda que nunca."),],
    "frases_olvido": [tr("Nadie ha despedido a {n}. En la banda se comenta que, si caes, aquí no te llora nadie."),],
}, cero=("precio", "banda_lealtad", "olvido_lealtad", "animo", "venganza_fama"))


def activo(p):
    return bool(p.cfg["funerales_banda"]) and contenido.permite(p, "funeraria")


def euros_txt(n):
    return tr("1 euro") if int(n) == 1 else tr("{n} euros").format(n=int(n))


class Funeraria:
    """Mixin de Partida: los caídos van en j.banda_propia["caidos"]: [{"n", "g", "dia", "hecho"}]."""

    def fun_caidos(self, pendientes=True):
        bp = self.j.banda_propia if isinstance(self.j.banda_propia, dict) else {}
        lista = bp.get("caidos") if isinstance(bp.get("caidos"), list) else []
        return [c for c in lista if isinstance(c, dict) and c.get("n") and (not pendientes or not c.get("hecho"))]

    def fun_caido(self, f, avisar=True):
        """Uno de los tuyos ha caído: se apunta para poder despedirle."""
        if not isinstance(f, dict) or not f.get("n") or NL.protegido(self, f, mortal=True):
            return
        if f.get("preso_id"):
            # Las bajas de encargos pueden producirse sin un actor presente.
            r = IP.expediente(self, f["preso_id"])
            if (r and not r.get("muerto") and not r["cuerpo"].get("muerto")
                    and any(x is f for x in self.j.banda_gente)):
                C.cerrar_cuerpo(self, r["cuerpo"])
        if not activo(self):
            return
        if not isinstance(self.j.banda_propia, dict):
            self.j.banda_propia = {}
        bp = self.j.banda_propia
        if not isinstance(bp.get("caidos"), list):
            bp["caidos"] = []
        bp["caidos"].append({"n": str(f["n"]), "g": f.get("g", "h"), "dia": self.dia, "hecho": False})
        del bp["caidos"][:-30]
        if avisar:
            self.decir(AJ.frase("frases_cae", n=f["n"]))

    def dia_funeraria(self):
        """Los caídos a los que nadie ha despedido a tiempo: la banda lo nota, una vez."""
        if not activo(self):
            return
        for c in self.fun_caidos():
            if not c.get("olvido") and self.dia - int(c.get("dia", self.dia)) > AJ.entero("plazo_dias"):
                c["olvido"] = True
                for o in self.banda_fichas():
                    NL.poner(self, o, max(0, int(o.get("lealtad", 50)) - AJ.entero("olvido_lealtad")))
                if self.j.banda:
                    self.decir(AJ.frase("frases_olvido", n=c["n"]))


def opciones_cementerio(p, l, Menu, Opcion, refrescar=None):
    """En el cementerio: despedir a los tuyos que han caído."""
    if not activo(p):
        return []
    lista = p.fun_caidos()
    if not lista:
        return []
    return [Opcion(tr("La funeraria: despedir a los tuyos que han caído, {n} sin despedir").format(n=len(lista)), lambda: menu_caidos(p, l, Menu, Opcion), callado=True,
                   ayuda=tr("La funeraria del cementerio organiza el entierro de uno de tu banda: el coche fúnebre, los tuyos, unas palabras, las flores y la tierra. "
                            "Sube el ánimo y la lealtad de la banda. Cuesta {e}.").format(e=euros_txt(AJ.entero("precio"))))]


def menu_caidos(p, l, Menu, Opcion):
    app = p.app

    def despedir(c):
        def f():
            if AJ.entero("precio") and not p.pagar(AJ.entero("precio")):
                return
            app.cerrar(m)
            entierro(p, l, c)
        return f
    ops = [Opcion(tr("{n}, caído el día {d}").format(n=c["n"], d=c.get("dia", p.dia)), despedir(c), callado=True,
                  ayuda=tr("Pagas el entierro y empieza: dura un par de horas.")) for c in p.fun_caidos()]
    m = Menu(app, tr("¿A quién despides?"), ops + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


def entierro(p, l, c):
    """El entierro, por partes y con sonido."""
    from .ciudad_viva import Escena
    n = c["n"]
    estado = {"palabras": ""}

    def seg(k):
        return AJ("seg_" + k)

    def fin():
        c["hecho"] = True
        p.pasar_horas(AJ("horas"))
        p.cambiar_animo(AJ.entero("animo"))
        for o in p.banda_fichas():
            NL.poner(p, o, min(100, int(o.get("lealtad", 50)) + AJ.entero("banda_lealtad")))
        if estado["palabras"] == "venganza":
            p.cambiar_reputacion(AJ.entero("venganza_fama"))
        p.j.stats["funerales_banda"] = p.j.stats.get("funerales_banda", 0) + 1
        e.final = AJ.frase("frases_fin")

    e = Escena(p, tr("El entierro de {n}").format(n=n), al_acabar=fin)
    e.al_salir = lambda: setattr(e, "final", tr("Te vas antes de que acabe. Los tuyos te miran irte sin decir nada."))
    e.paso(0.5, tr("la llegada"), lambda: (e.son("coche_funebre", vol=0.7), e.decir(AJ.frase("frases_coche", n=n))))
    e.paso(seg("medio"), tr("las campanas"), lambda: (e.son("toque_difuntos", vol=0.7), e.decir(AJ.frase("frases_banda", cuantos=max(1, p.j.banda)))))

    def palabras():
        def elegir(cual, clave):
            def f():
                estado["palabras"] = cual
                e.decir(AJ.frase(clave, n=n))
            return f
        e.elegir(AJ.frase("frases_palabras", n=n), [
            (tr("Recordarle con cariño"), tr("Unas palabras sobre quién era. Lo que más une a la banda."), elegir("recordar", "frases_recordar")),
            (tr("Prometer que esto no quedará así"), tr("La banda lo oye. Sube algo tu fama en la calle."), elegir("venganza", "frases_venganza")),
            (tr("Guardar silencio"), tr("A veces no hace falta decir nada."), elegir("callar", "frases_callar"))])
    e.paso(seg("medio"), tr("las palabras"), palabras)
    e.paso(seg("largo"), tr("las flores"), lambda: (e.son("flores_tumba", vol=0.7), e.decir(AJ.frase("frases_flores"))))
    e.paso(seg("medio"), tr("la tierra"), lambda: (e.son("tierra_pala", vol=0.8), e.decir(AJ.frase("frases_tierra"))))
    p.app.abrir(e)
    return e
