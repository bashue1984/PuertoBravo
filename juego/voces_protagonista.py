"""Fill missing existing protagonist lines without delaying their native dialog."""
import os

from . import sonidos_personaje as S, voces, voces_dialogo, voces_revision, vozgen


def _firma(p):
    j = p.j
    return (j.personaje, j.nombre, j.apellido, j.genero, getattr(j, 'voz', 'dani'),
            getattr(j, 'nombre_dicho', ''), S.idiomas())


class Frase:
    """Remains lazy even when the native whole-story reader joins lists."""
    def __init__(self, peticion, permitido):
        self.peticion, self.permitido = peticion, permitido

    def __bool__(self):
        return self.permitido() and self.peticion.datos is not None

    def __fspath__(self):
        if not self:
            raise ValueError('The character voice context is no longer current')
        return self.peticion.ruta

    def datos_audio(self):
        # Keep the already validated immutable buffer. A referenced legacy file
        # can be replaced later; it must never change this actor's queued line.
        return self.peticion.datos if self else None


def completar(p, mision, paso, lineas, grabadas):
    """Completa al protagonista y las frases revisadas del reparto; conserva los audios válidos."""
    salida = list(grabadas)
    app, j = p.app, p.j
    if (getattr(app, 'partida', None) is not p or not p.cfg['voces_grabadas']
            or j.personaje not in (*vozgen.VOCES_PROTA, 'propio')):
        return salida
    firma = _firma(p)
    cod = firma[-1][2]
    if cod is None:
        return salida
    pj = vozgen.Personaje.de_jugador(j)
    reparto = vozgen.reparto()

    def permitido():
        return (getattr(app, 'partida', None) is p and p.j is j
                and bool(p.cfg['voces_grabadas']) and _firma(p) == firma)

    def generar():
        return (permitido() and not getattr(app, 'pruebas', False)
                and bool(p.cfg['voces_propias']))

    estado = getattr(app, '_voces_protagonista', None)
    if estado is None or estado['firma'] != (p, j, firma):
        estado = app._voces_protagonista = dict(firma=(p, j, firma), solicitudes={})
    solicitudes = estado['solicitudes']
    for n, linea in enumerate(lineas):
        if salida[n] is not None:
            continue
        quien, texto = (linea.get('quien'), linea.get('texto')) if isinstance(linea, dict) else linea[:2]
        protagonista = voces.depende(quien, texto)[2]
        if not protagonista and not voces_revision.revisada(mision, paso, n):
            continue
        voz = voces_dialogo._voz(p, vozgen.PROTA if protagonista else quien, reparto)
        if not voz:
            continue
        dicho = pj.texto(vozgen.texto_en_idioma(texto))
        legado = (os.path.join(pj.carpeta(), voces.nombre(mision, paso, n) + '.ogg'),
                  voz, dicho, mision)
        f = S.frase(pj, voz, dicho, tipo='dialogo', idioma=cod, legado=legado)
        if f is None:
            continue
        req = solicitudes.get(f[0])
        if req is None or (req.fin and req.datos is None):
            # Bound both decode workers and native synthesis; no scene-wide boot sweep.
            if sum(not r.fin for r in solicitudes.values()) >= 64:
                continue
            req = solicitudes[f[0]] = S.Peticion(f, permitido, generar)
        salida[n] = Frase(req, permitido)
    if len(solicitudes) > 128:
        for clave, req in list(solicitudes.items()):
            if len(solicitudes) <= 128:
                break
            if req.fin:
                del solicitudes[clave]
    return salida
