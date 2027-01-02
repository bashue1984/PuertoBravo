"""Un aviso por vínculo y encargo. La conversación en curso no avanza mientras se avisa."""
import pygame

from . import nucleo_estado as NE, pacto_recompensa as PR, voces_dialogo, vozgen
from .i18n import tr
from .menus import Dialogo, Menu, Opcion


def ayuda():
    return tr("Mayúsculas N permite avisar al núcleo durante un diálogo de misión sin saltar la frase.")


def _pendientes(p, encargo, caza):
    avisados = set(encargo.get("avisados_nucleo", ()))
    grupo = [PR.miembro(p, encargo)] if caza else NE.miembros(p).values()
    return [m for m in grupo if isinstance(m, dict) and m.get("nombre") and m.get("id")
            and m["id"] not in avisados]


def _menu(p, encargo, caza):
    j, app = p.j, p.app
    titulo = encargo["alias"] if caza else encargo["def"]["titulo"]

    def avisar(lista):
        if (app.partida is not p or not NE.local(p) or p.j is not j or p.transicion or app.pila[-1] is not pantalla
                or (j.caza if caza else p.mision) is not encargo):
            return
        actuales = {m["id"]: m for m in _pendientes(p, encargo, caza)}
        grupo = [m for m in lista if actuales.get(m["id"]) is m]
        if not grupo:
            return pantalla.refrescar()
        lineas = [
            (vozgen.PROTA, tr("Perdón por lo que voy a hacer. Si parece que os traiciono o que acabo con alguien del núcleo, será una actuación para cumplir la misión.")),
            (vozgen.PROTA, tr("Cuando termine, os devolveré todo. Nadie del núcleo va a perder nada.")),
            (grupo[0]["nombre"], tr("Mensaje recibido. Sabemos que es un montaje. Cuenta con nosotros."))]
        escena = voces_dialogo.crear(p, "aviso_nucleo", lineas, papeles=PR.papeles(grupo[0]))
        encargo.setdefault("avisados_nucleo", []).extend(m["id"] for m in grupo)
        app.abrir(escena)

    def filas():
        pendientes = _pendientes(p, encargo, caza)
        ops = []
        if len(pendientes) > 1:
            ops.append(Opcion(tr("Avisar a todo el núcleo"), lambda: avisar(pendientes), ayuda=ayuda()))
        ops.extend(Opcion(m["nombre"], lambda m=m: avisar([m]),
                          ayuda=tr("Pide perdón por adelantado y promete devolver todas sus pertenencias."))
                   for m in pendientes)
        return ops or [Opcion(tr("Todos han recibido el aviso."), lambda: app.cerrar(pantalla))]
    pantalla = Menu(app, titulo, filas)
    app.abrir(pantalla)


def opciones(p, vigente):
    if not NE.local(p):
        return []
    ops = []
    for caza, encargo in ((True, getattr(p.j, "caza", None)), (False, getattr(p, "mision", None))):
        if not encargo or not _pendientes(p, encargo, caza):
            continue
        titulo = encargo.get("alias") if caza else (encargo.get("def") or {}).get("titulo")
        if titulo:
            def abrir(caza=caza, encargo=encargo):
                if vigente() and (p.j.caza if caza else p.mision) is encargo:
                    _menu(p, encargo, caza)
            ops.append(Opcion(tr("Avisar al núcleo antes de actuar. {titulo}").format(titulo=titulo), abrir, ayuda=ayuda()))
    return ops


def terminar(p, ms):
    datos = ms.get("def") or {}
    if not ms.get("avisados_nucleo") or not datos.get("id") or not datos.get("titulo"):
        return
    for k in ms.pop("avisados_nucleo"):
        m = NE.miembros(p).get(k)
        if m:
            PR.recordar(m, "mision:" + str(datos["id"]), datos["titulo"])


class DialogoMision(Dialogo):
    def tecla(self, ev):
        p = self.app.partida
        if p and NE.local(p) and p.mision and p.mision.get("pantalla") is self and NE.miembros(p):
            if ev.key == pygame.K_n and ev.mod & pygame.KMOD_SHIFT:
                self._callar_voz()
                self.app.voz.callar()
                _menu(p, p.mision, False)
                return
            if ev.key == pygame.K_F1:
                super().tecla(ev)
                p.decir(ayuda())
                return
        super().tecla(ev)
