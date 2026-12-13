"""El presente en pausa mientras estás en otra época (1.8.5, foro 965).

En New Calder, en 1929, eres tu bisabuelo o tu bisabuela leyendo su diario: lo del presente no debería seguir corriendo
ni llamarte. Con la opción «El presente mientras estás en otra época» (Opciones, Las épocas) en «en pausa», que es lo de
serie, mientras estás en una localidad de otra época:

- No pasan los días del presente: ni tus negocios, ni tu trabajo, ni tu pareja, ni tu familia, ni la política, ni los
  pagos (todo lo que la partida hace al cambiar de día, en Partida._cobrar_negocios). Nada te despide, nada se cobra ni
  se paga, y por eso tampoco baja tu ciudadanía, lo que piensan de ti los vecinos.
- No te llega nada del presente: ni los avisos de la agenda, ni las llamadas e invitaciones de la gente de tu vida
  social, ni las noticias de la radio de hoy.
- Al volver, los días que has pasado fuera no cuentan como días sin ver a nadie: se corren las marcas de la última vez
  que viste a tu gente, a tus hijos, tus negocios, tus locales y tus barrios.

Con «sigue», el presente corre igual que antes de la 1.8.5. En un servidor en línea no hay épocas que pausar.

Subsistema p.sis.presente, con su estado en j.presente (subsistemas.py). Escucha el evento «epoca_cambia», que emite
epocas.al_cambiar_mapa. La frase de la vuelta está en los datos (foro_183.json, sección epocas) y en el editor de mods.
"""
from .subsistemas import Estado, Subsistema, registrar
from . import reloj_epocas as RE, propiedades_pausa as PP


class EstadoPresente(Estado):
    CAMPOS = (("desde", "presente_desde", None),)    # el día en que dejaste el presente, o None si estás en él


def pausado(p):
    """¿Está el presente en pausa? Para los avisos del presente: la agenda, las llamadas, las noticias de la radio..."""
    s = getattr(getattr(p, "sis", None), "presente", None)
    return bool(s is not None and s.pausado())


def _correr(d, clave, n, hoy):
    """Corre n días una marca de «la última vez» (sin pasarse de hoy)."""
    if isinstance(d, dict) and isinstance(d.get(clave), (int, float)) and not isinstance(d.get(clave), bool):
        d[clave] = min(hoy, d[clave] + n)


@registrar
class PresenteEnPausa(Subsistema):
    nombre = "presente"

    def conectar(self, eventos):
        eventos.escuchar("epoca_cambia", self._al_cambiar)

    def pausado(self):
        """¿Está el presente en pausa ahora? Solo jugando en solitario, en otra época y con la opción en «en pausa»."""
        p = self.p
        if getattr(p, "en_servidor", False) or p.cfg["epoca_presente"] != "pausa":
            return False
        from . import epocas
        return epocas.en_otra(p)

    def dia(self, lo_del_presente):
        """Lo que la partida hace cada día en el presente (Partida._cobrar_negocios), salvo con el presente en pausa."""
        if not self.pausado():
            lo_del_presente()
        elif RE.activo(self.p):
            PP.dia(self.p)

    def _al_cambiar(self, antes, despues, textos):
        p, e = self.p, self.j.presente
        if RE.activo(p):
            e.desde = None
            return
        if antes is None and despues is not None:            # te vas del presente
            e.desde = p.dia
        elif antes is not None and despues is None:          # vuelves
            desde, e.desde = e.desde, None
            if desde is None or p.cfg["epoca_presente"] != "pausa" or getattr(p, "en_servidor", False):
                return
            n = p.dia - int(desde)
            if n > 0:
                self.correr_marcas(n)
            from . import epocas
            textos.append(epocas.AJ.frase("frases_presente_vuelta"))

    def correr_marcas(self, n):
        """Los días fuera no cuentan como días sin ver a nadie: se corren las marcas de la última vez."""
        j, hoy = self.j, self.p.dia
        for r in (j.relaciones or {}).values():
            _correr(r, "ultimo", n, hoy)                         # tu pareja y tu gente (adultos.py)
        _correr(j.convive_hoy, "visto", n, hoy)                  # quien vive contigo (convivencia.py)
        for e in (j.empresa or {}).values():
            _correr(e, "visto", n, hoy)                          # tus negocios (honrado.py)
        for e in (j.locales or {}).values():
            _correr(e, "visto", n, hoy)                          # los locales que has tomado (locales.py)
        for st in ((j.reconquista or {}).get("barrios") or {}).values():
            _correr(st, "pisado", n, hoy)                        # la lealtad de tus barrios (reconquista.py)
        for h in ((getattr(j, "familia", None) or {}).get("hijos") or []):
            _correr(h, "ultimo", n, hoy)                         # tus hijos (familia.py)
