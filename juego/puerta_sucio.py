"""Sitios donde no te dejan pasar si vas hecho un asco (opción «puerta_sucio», apagada de serie; solo sin conexión).

Que el portero del club o del casino te pare oliendo mal ya va con la vida realista (necesidades.py). Con esta opción se
fijan en más sitios y en más cosas: el olor, una mancha que se ve y la ropa o el calzado inservibles.

- «suave»: los restaurantes caros, las joyerías, el casino y el club.
- «realista»: también los de tipos_realista, y basta con la ropa muy gastada.

Nunca pasa en una misión ni trabajando, ni en lo tuyo, ni donde te aseas, te vistes o te curan. Se dice por qué no entras
y cómo se arregla. Los sitios y las frases, en los datos (tiendas_casa.json, sección puerta_sucio) y en el editor.
"""
from .i18n import tr
from .ajustes import Ajustes, quien_es
from .subsistemas import Subsistema, registrar
from . import acceso_propietarios, necesidades, vestuario, vida_sigue as VS

AJ = Ajustes("puerta_sucio", {}, {
    "tipos_suave": ["joyeria", "casino", "club"], "tipos_realista": ["concesionario", "cine"],
    "lugares_siempre": ["ninguno"], "lugares_nunca": ["ninguno"],
    "frases_olor": [tr("En la puerta arrugan la nariz: «Así no puedes pasar». Dúchate en casa, en un hotel o en el gimnasio.")],
    "frases_mancha": [tr("Te miran la ropa, manchada de {mancha}, y no te dejan pasar. Lávala en casa o en la lavandería, o ponte otra.")],
    "frases_gastada": [tr("Miran cómo vas, con esa ropa tan gastada, y te cierran el paso. Ponte otra cosa, arréglala o cómprala nueva.")],
})
# Donde nunca se mira cómo vas: ahí es donde se arregla, o hace falta.
NUNCA = ("casa", "casa_pareja", "hotel", "gimnasio", "ropa", "hospital", "farmacia", "comisaria", "tienda", "ong", "salida", "estacion", "tren", "tranvia", "embarcadero",
         "muelle", "aeropuerto")


@registrar
class PuertaSucio(Subsistema):
    nombre = "puerta_sucio"

    def modo(self):
        v = self.p.cfg["puerta_sucio"]
        return v if v in ("suave", "realista") and not self.p.en_servidor else "no"

    def mira(self, l):
        """¿En ese sitio se fijan en cómo vas?"""
        if self.modo() == "no" or l.tipo in NUNCA or l.id in AJ.lista("lugares_nunca"):
            return False
        return (l.id in AJ.lista("lugares_siempre") or l.tipo in AJ.lista("tipos_suave") or (l.tipo == "comida" and bool(l.get("caro")))
                or (self.modo() == "realista" and l.tipo in AJ.lista("tipos_realista")))

    def _gastada(self, clase, nombre):
        ru = self.p.sis.ropa_usada
        return (ru.inservible(clase, nombre) or (self.modo() == "realista" and VS.ropa_activa(self.p)
                                                and ru.desgaste(nombre, clase) >= VS.AJR("gastada")))

    def asear_titular(self, l, *, reservado=False):
        """Solo al entrar o reservar, nunca al consultar horarios, rutas o menús a distancia."""
        p, j = self.p, self.j
        if (not l or p.en_servidor or p.transicion or j.salud <= 0 or p.mundo.id != l.mapa
                or not acceso_propietarios.permite(p, l)):
            return
        exigente = self.mira(l)
        olor = p.apesta() and (exigente or l.tipo in necesidades.AJ.lista("locales_exigentes"))
        ropa = exigente and (p.vs_mancha_visible() or self._gastada("prendas", j.ropa)
                             or self._gastada("calzado", j.calzado))
        if not (olor or ropa or reservado and p.sucio()):
            return
        p.ha_duchado()
        p.son("salpicadura", cat="interfaz", vol=.45)
        avisos = [tr("Te aseas antes de entrar en tu negocio.")]
        if VS.ropa_activa(p):
            ru = p.sis.ropa_usada
            if p.vs_ropa()["m"] and not ru.inservible("prendas", j.ropa):
                p.vs_lavar_prenda(p.vs_ropa())
                p.son("lavadora", cat="interfaz", vol=.6)
                avisos.append(tr("Se lava la ropa que llevas puesta."))
            for clase, nombre, buscar, basico in (("prendas", j.ropa, vestuario.prenda, "calle"),
                                                   ("calzado", j.calzado, vestuario.calzado, "zap_calle")):
                if not (ru.inservible(clase, nombre) or exigente and self._gastada(clase, nombre)):
                    continue
                # Si el modelo ya no se vende, el básico de la tienda. No fiar compras automáticas.
                pieza = buscar(p, nombre) or next((x for x in p.datos.get(clase, []) if x.get("id") == basico), None)
                precio = pieza.get("precio") if pieza else None
                if type(precio) is not int or precio < 0 or precio > j.dinero or not p.pagar(precio):
                    avisos.append(tr("No se pudo renovar {nombre}. Puedes entrar igualmente.").format(nombre=nombre))
                    continue
                ru.nueva(clase, pieza["nombre"])
                if clase == "prendas":
                    vestuario.poner_prenda(p, pieza, despistar=False)
                else:
                    vestuario.poner_calzado(p, pieza)
                avisos.append(tr("Compras y estrenas {nombre} por {precio} euros.").format(nombre=pieza["nombre"], precio=precio))
        p.decir(" ".join(avisos))

    def no_deja(self, l):
        """La frase de por qué no entras, o cadena vacía."""
        p = self.p
        if not self.mira(l) or p.mision or p.trabajo or l.id in p.j.propiedades or p.mision_en_lugar(l.id) is not None:
            return ""
        if p.apesta():
            return quien_es(AJ.frase("frases_olor"))
        m = p.vs_mancha_visible()
        if m is not None:
            return quien_es(AJ.frase("frases_mancha", mancha=m["nombre"]))
        for clase, nombre in (("prendas", p.j.ropa), ("calzado", p.j.calzado)):
            if self._gastada(clase, nombre):
                return quien_es(AJ.frase("frases_gastada"))
        return ""


def opciones(si_no, lista_p, D):
    return [lista_p("puerta_sucio", tr("No dejarte entrar si vas con mala pinta"),
                    {"no": tr("no"), "suave": tr("suave"), "realista": tr("realista")},
                    tr("Con no, que es lo de serie, entras en todas partes, salvo oliendo mal en el club o el casino con la vida realista. Con suave, en los restaurantes caros, las "
                       "joyerías, el casino y el club no te dejan pasar si hueles mal o llevas una mancha a la vista. Con realista, tampoco en los concesionarios y el cine, y basta con ir "
                       "con la ropa o el calzado muy gastados. Te dicen por qué y cómo arreglarlo. Nunca en una misión, trabajando ni en lo tuyo. El olor cuenta con la vida "
                       "realista; las manchas y el desgaste, con Ropa sucia y olor. En un servidor en línea no cuenta."))]
