"""Frases nuevas con el reparto y el único generador nativo del juego.

No espera ni cambia las opciones. La escena conserva el lector/braille hasta
que haya un OGG completo con su marca de texto y voz. No usa servicios externos.
"""
import hashlib
import json
import os

from . import genero, i18n, voces, vozgen
from .menus import Dialogo

# Explicit community casting, never a change to the author's reparto.json.
# Ángela keeps her own identity; her new lines reuse the native female Aurora
# preset only until the author supplies a cast entry for Ángela herself.
REPARTO_COMUNIDAD = {'Ángela': 'Aurora'}

def _lineas(p, lineas):
    return [(p.j.nombre if quien in (vozgen.PROTA, 'Dani') else p.txt(quien),
             genero.resolver(p.txt(texto), p.j.genero)) for quien, texto in lineas]


def _voz(p, quien, rep):
    if not isinstance(rep, dict):
        return None
    if quien in (vozgen.PROTA, 'Dani'):
        # Native listed characters do not store their voice in j.voz: that
        # setting belongs to custom characters only (voces.forma uses this too).
        pj = vozgen.Personaje.de_jugador(p.j)
        elegida = p.j.personaje if p.j.personaje in vozgen.VOCES_PROTA else pj.voz
        protagonistas = rep.get('protagonista')
        return protagonistas.get(f'{elegida}_{pj.genero}') if isinstance(protagonistas, dict) else None
    voces = rep.get('personajes', {})
    if not isinstance(voces, dict):
        return None
    original = i18n.original(quien)
    return (voces.get(quien) or voces.get(original)
            or voces.get(REPARTO_COMUNIDAD.get(original)))


def frases(p, clave, lineas):
    """Tuplas nativas (ruta, voz, texto pronunciado, grupo), o None sin reparto."""
    cod = vozgen.idioma()
    if cod is None:
        return [None for _ in lineas]
    pj, rep = vozgen.Personaje.de_jugador(p.j), vozgen.reparto()
    out = []
    for (quien, texto), (_, visible) in zip(lineas, _lineas(p, lineas)):
        voz = _voz(p, quien, rep)
        if (not isinstance(voz, str) or not voz or os.path.basename(voz) != voz
                or any(c in voz for c in '/\\:')):
            out.append(None)
            continue
        # A real cast entry is required; never substitute another character's
        # voice merely because it happens to be installed.
        dicho = pj.texto(vozgen.texto_en_idioma(texto))
        datos = {'version': 1, 'idioma': cod, 'voz': voz, 'quien': quien,
                 'texto': dicho, 'visible': visible, 'dialogo': str(clave)}
        digest = hashlib.sha256(json.dumps(datos, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
        ruta = os.path.join(vozgen.carpeta_generadas(), 'dialogos', cod, digest + '.ogg')
        f = (ruta, voz, dicho, 'dialogo:' + str(clave))
        if (not os.path.isfile(os.path.join(vozgen.carpeta_voces_motor(cod), voz + '.safetensors'))
                and not vozgen.generador._vale(f)):
            out.append(None)
        else:
            out.append(f)
    return out


def _idiomas():
    # Changing auto to a fixed language also invalidates an earlier request,
    # even when both choices currently fall back to the same engine language.
    return i18n.actual(), voces.eleccion(), vozgen.idioma()


def _actor(p):
    j = p.j
    return (j, j.personaje, j.nombre, j.apellido, j.genero,
            getattr(j, 'voz', 'dani'), getattr(j, 'nombre_dicho', ''))


class _Grabadas:
    """Consulta por frase: Intro/Arriba puede usar lo que acaba de completarse."""
    def __init__(self, p, lineas, pendientes, idiomas):
        self.p, self.lineas, self.frases = p, lineas, pendientes
        self.idiomas = idiomas
        self.actor = _actor(p)

    def __len__(self):
        return len(self.frases)

    def __getitem__(self, indice):
        f = self.frases[indice]
        if (f is not None and getattr(self.p.app, 'partida', None) is self.p
                and _idiomas() == self.idiomas and _actor(self.p) == self.actor):
            return vozgen.generador.ruta_generada(f)
        return None


def preparar(p, clave, lineas):
    """Puede llamarse al capturar y al entregar; cada frase se encola una sola vez."""
    lineas = [tuple(l) for l in lineas]
    idiomas = _idiomas()
    pendientes = frases(p, clave, lineas)
    lista = _Grabadas(p, lineas, pendientes, idiomas)
    cod, cfg, app = idiomas[2], p.cfg, p.app

    def permitido():
        return (getattr(app, 'partida', None) is p and not getattr(app, 'pruebas', False)
                and bool(cfg['voces_grabadas'] and cfg['voces_propias'])
                and cod is not None and _idiomas() == idiomas and _actor(p) == lista.actor)

    faltan = [f for f in pendientes if f is not None and not vozgen.generador._vale(f)]
    if faltan and permitido():
        if vozgen.disponible():
            vozgen.generador.pedir_dialogos(faltan, permitido, idioma_motor=cod)
        elif vozgen.probando():
            # Preserve native asynchronous CPU/engine safety probing. The
            # callback checks the same session/options before queuing anything.
            vozgen.cuando_se_sepa(lambda ok: ok and permitido()
                                and vozgen.generador.pedir_dialogos(faltan, permitido, idioma_motor=cod))
    return lista


def crear(p, clave, lineas, al_terminar=None, *, papeles=None):
    """Devuelve el Dialogo nativo; el llamador decide cuándo abrir su escena."""
    lineas = [tuple(l) for l in lineas]
    # El reparto es independiente del nombre que leen el lector y el braille.
    guion = [(papeles.get(quien, quien), texto) for quien, texto in lineas] if papeles else lineas
    return Dialogo(p.app, _lineas(p, lineas), al_terminar,
                   voces=preparar(p, clave, guion))
