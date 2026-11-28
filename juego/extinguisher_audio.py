"""One quiet spray loop shared by acquired extinguishers and fire-engine hoses."""
from importlib import resources
import io
import wave

import pygame

NAME = "_cheat_extinguisher_spray"
VOLUME = 0.18
LEASE = 0.30


def _register(mixer):
    if NAME in mixer.sonidos:
        return True
    if getattr(mixer, "_extinguisher_audio_failed", False):
        return False
    try:
        import numpy as np
        from .audio import SR
        raw = resources.files("juego").joinpath("media", "extinguisher.wav").read_bytes()
        with wave.open(io.BytesIO(raw)) as stream:
            if (stream.getframerate() != SR or stream.getsampwidth() != 2
                    or stream.getnchannels() != 2 or stream.getcomptype() != "NONE"):
                raise ValueError("Unexpected extinguisher recording format")
            data = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2")
        mixer.registrar(NAME, data.reshape(-1, 2).astype(np.float32) / 32768.0)
        return True
    except Exception:
        # A partial source checkout may lack media; a release must ship this resource.
        # Report that concrete failure once instead of silently substituting a reload sound.
        mixer._extinguisher_audio_failed = True
        from . import registro
        registro.excepcion("sonido", "No se pudo cargar la grabación del extintor")
        return False


def stop(p, kind=None):
    state = getattr(p, "_extinguisher_audio", None)
    if state is not None and (kind is None or state["kind"] == kind):
        state["channel"].parar()
        p._extinguisher_audio = None


def pulse(p, kind="tool"):
    """Called only after a real discharge; renewed pulses reuse the same channel."""
    mixer = getattr(p, "mez", None)
    if mixer is None or not hasattr(mixer, "sonidos") or not hasattr(mixer, "registrar"):
        return None  # Some upstream logic-only fixtures intentionally have no audio mixer.
    if not _register(mixer):
        return None
    state = getattr(p, "_extinguisher_audio", None)
    identity = (p.mundo.id, p.j.veh, p.j.arma if kind == "tool" else p.trabajo)
    if state is not None and (state["kind"] != kind or state["identity"] != identity
                              or not state["channel"].activo):
        stop(p)
        state = None
    if state is None:
        channel = mixer.sonar(NAME, vol=VOLUME, bucle=True, cat="efectos")
        state = p._extinguisher_audio = {"kind": kind, "identity": identity,
                                         "channel": channel, "lease": LEASE}
    else:
        state["lease"] = LEASE
    return state["channel"]


def step(p, dt):
    """App calls this even over menus, so a paused world cannot leave a loop alive."""
    state = getattr(p, "_extinguisher_audio", None)
    if state is None:
        return
    app = p.app
    if (getattr(app, "partida", None) is not p or not app.pila or app.pila[-1] is not p
            or getattr(p, "transicion", False) or p.j.salud <= 0
            or state["identity"][0] != p.mundo.id or state["identity"][1] is not p.j.veh):
        stop(p)
        return
    if state["kind"] == "tool":
        weapon = p.armas_d.get(p.j.arma, {})
        keys = (pygame.K_LCTRL, pygame.K_RCTRL) if p.j.veh else (pygame.K_SPACE,)
        from .combat_cheats import fists_required
        if (weapon.get("_cheat_fire_tool") != "extinguisher"
                or state["identity"][2] != p.j.arma or not p.cheat_on("cheat_armas_incendio")
                or (p.j.veh is not None and not p.cheat_on("cheat_armas_vehiculo"))
                or not any(key in app.teclas for key in keys) or fists_required(p)):
            stop(p)
            return
    else:
        job = p.trabajo
        if (job is not state["identity"][2] or not isinstance(job, dict)
                or job.get("tipo") != "bomberos" or not job.get("lugar")
                or not p._parado_en(job["lugar"], 22)):
            stop(p)
            return
    state["lease"] -= max(0.0, dt)
    if state["lease"] <= 0:
        stop(p)
