"""Vidas del presente y de 1929, con perfiles y genealogía independientes."""
import copy

from . import alimentos_infinitos, anillo_tiempo, ciclo_vida as C, espiritu_estado as E, vidas_epocas as V
from . import familia_historica as F, grimorio_marli, menus_historica as UI, viajes_temporales as VT, menus_ugarte
from .historia_ajustes import AJ
from . import reloj_epocas as RE, inventario_epocas as IE, travesia_1912, epocas
from .i18n import tr
from .subsistemas import Subsistema, registrar


@registrar
class Historica(Subsistema):
    nombre = "historica"

    def __init__(self, p):
        super().__init__(p)
        self.pendiente = None
        self.cambiando = False

    def conectar(self, eventos):
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("jugador", self.actualizar)
        eventos.escuchar("mapa_cargado", self.cargado)
        eventos.escuchar("espiritu_cambia", self.cuerpo_cambia)
        eventos.escuchar("mision_completada", self.mision_completada)
        eventos.escuchar("dia_nuevo", self.dia)
        eventos.escuchar("tiempo", self.tiempo)

    def activa(self):
        if not E.local(self.p) or V.epoca(self.p) != V.PASADO:
            return False
        linea = V.actual(self.p)
        return bool(linea is not None and linea.get("familia_activa", True))

    def guardar(self):
        if not self.cambiando and E.local(self.p):
            guardar = getattr(getattr(self.p, "_combate_interior", None), "guardar_travesia", None)
            if guardar:
                guardar()
            RE.guardar(self.p)
            V.guardar_actual(self.p)

    def diario_pendiente(self):
        return travesia_1912.pendiente(self.p) is not None

    def llegada_diario(self):
        return epocas.guia_llegada(self.p, self.p.mundo) or ""

    def preparar_mapa(self, mapa_id, salida=None):
        p = self.p
        if not E.local(p) or mapa_id not in p.mapas or V.epoca(p) == V.epoca(p, mapa_id):
            return False
        if getattr(p.mapas[mapa_id], "epoca", None) not in (None, 1929):
            return False
        linea = V.actual(p) or V.crear_linea(p)
        origen, destino = V.epoca(p), V.epoca(p, mapa_id)
        jugador, cuerpo, mundo = p.j, C.cuerpo(p), p.mundo
        viaje = VT.preparar(p, linea, origen, destino)
        if viaje is not None:
            p.eventos.emitir("viaje_temporal_preparar", viaje=copy.deepcopy(viaje))
            if (p.app.partida is not p or p.j is not jugador or C.cuerpo(p) is not cuerpo
                    or p.mundo is not mundo or V.actual(p) is not linea or not VT.salida_vigente(p, viaje)):
                return False
        self.guardar()
        # El transporte explícito se prepara antes de guardar el cuerpo de origen.
        if p.j.veh is not None:
            p.salir_vehiculo(forzado=True)
        alma = p.sis.espiritu.preparar_cambio()
        doble = p.sis.doble_jugador.preparar_cambio()
        if (p.app.partida is not p or p.j is not jugador or C.cuerpo(p) is not cuerpo
                or p.mundo is not mundo or V.actual(p) is not linea
                or viaje is not None and not VT.salida_vigente(p, viaje)):
            return False
        diario = (getattr(salida, "id", "") == "pb_baul_new_calder" and destino == V.PASADO
                  and destino not in linea["perfiles"] and "fl_titanic" in p.modelos)
        self.pendiente = {"linea": linea["id"], "origen": origen, "destino": destino, "viaje": viaje, "diario": diario,
            "alma": alma, "doble": doble, "jugador": jugador, "cuerpo_id": cuerpo["id"]}
        return True

    def cambiar_epoca(self, antes, despues, textos):
        if not self.pendiente or not E.local(self.p):
            return False
        p, cambio = self.p, self.pendiente
        self.pendiente = None
        e = V.estado(p)
        linea = e["lineas"].get(cambio["linea"])
        clave = cambio["destino"]
        if (linea is None or RE.epoca(p) != clave
                or cambio.get("jugador", p.j) is not p.j
                or cambio.get("cuerpo_id", C.cuerpo(p)["id"]) != C.cuerpo(p)["id"]
                or cambio.get("viaje") is not None and not VT.traslado_vigente(p, cambio["viaje"])):
            return False
        jugador, identidad = p.j, C.cuerpo(p)["id"]
        fecha, relojes = RE.reloj(p), copy.deepcopy(RE.consultar(p))
        # Preparar la nueva vida añade datos al alma después de la captura inicial.
        alma = copy.deepcopy(e)
        mundo_alma = cambio["alma"]
        mundo_alma["eras"] = alma
        self.cambiando = True
        aplicado = False
        try:
            dia_salida = p.dia
            RE.entrar(p, clave)
            nuevo = clave not in linea["perfiles"]
            if nuevo:
                linea["perfiles"][clave] = V.nuevo_pasado(p)
                mundo_alma["eras"] = copy.deepcopy(e)
            mundo_alma["mundo_compartido"]["empresa_temporal"]["relojes"] = copy.deepcopy(RE.consultar(p))
            perfiles = mundo_alma["eras"]["lineas"][linea["id"]]["perfiles"]
            legado = p.truco("legado_epocas")
            compartir = p.truco("inventario_epocas")
            if legado:
                IE.legado(p, perfiles[cambio["origen"]], perfiles[clave], dia_salida, nuevo)
            else:
                grimorio_marli.pasar_libro(perfiles[cambio["origen"]], perfiles[clave])
                if compartir:
                    IE.compartir(p, perfiles[cambio["origen"]], perfiles[clave], dia_salida)
            cuerpo = V.activar(p, linea["id"], clave, perfiles[clave], mundo_alma, cambio["doble"])
            if not isinstance(cuerpo, dict) or cuerpo.get("id") == identidad:
                return False
            aplicado = True
            alimentos_infinitos.reiniciar_dia(p)
            if clave == V.PASADO:
                F.iniciar(self)
            F.aplicar_casa(self)
            if cambio.get("viaje") is not None:
                VT.llegar(p, cambio["viaje"])
            if cambio.get("diario") and not E.observador(p):
                travesia_1912.comenzar(p)
            V.guardar_actual(p)
        finally:
            if (not aplicado and p.app.partida is p and p.j is jugador
                    and C.cuerpo(p)["id"] == identidad):
                RE.restaurar_provisional(p, fecha, relojes)
            self.cambiando = False
        aviso = (tr("Cambias de vida terrenal: {nombre}. Compartes inventario con tu otra vida.") if compartir else
                 tr("Cambias de vida terrenal: {nombre}. Cada persona conserva su edad, sus relaciones y sus pertenencias."))
        if legado:
            aviso = tr("Cambias de vida terrenal: {nombre}. Te acompañan tus recuerdos, bienes y habilidades.")
        textos.append(aviso.format(nombre=(p.j.nombre + " " + p.j.apellido).strip()))
        if not legado and not E.datos(p).get("revelada"):
            textos.append(tr("Para quien vive esta vida, la otra época todavía es desconocida."))
        return True

    def cuerpo_cambia(self, antes, despues, motivo):
        if self.cambiando or not E.local(self.p) or motivo not in ("hospital", "reencarnar"):
            return
        e = V.consultar(self.p)
        a = e.get("actual", {})
        linea = e.get("lineas", {}).get(a.get("linea"))
        if isinstance(linea, dict):
            ident = C.cuerpo(self.p)["id"]
            if ident not in linea["identidades"]:
                linea["identidades"].append(ident)
            V.guardar_actual(self.p)

    def completada(self):
        p = self.p
        hechas = set(p.completadas) - set(p.saltadas)
        return bool(hechas.intersection(AJ.lista("finales")))

    def mision_completada(self, ident):
        if ident == "nc00":
            anillo_tiempo.legar(self.p)
        if ident == "nc01":
            menus_ugarte.ofrecer(self.p, ahora=True)
        if ident in AJ.lista("finales") and self.completada() and E.local(self.p):
            self.p.sis.espiritu.desbloquear_1929()

    def tiempo(self, minutos, dt):
        RE.avanzar(self.p, minutos)

    def dia(self, dia):
        RE.guardar(self.p)
        if self.activa():
            F.actualizar(self)

    def cargado(self):
        anillo_tiempo.actualizar_baul(self.p)
        F.aplicar_casa(self)
        self.actualizar(0)
        VT.llegar(self.p)

    def actualizar(self, dt):
        p = self.p
        if self.cambiando or not E.local(p):
            return
        if dt > 0 and p.mundo.id == "new_calder" and travesia_1912.abrir(p):
            return
        if self.completada():
            p.sis.espiritu.desbloquear_1929()
        # Un guardado antiguo en 1929 aún llevaba el cuerpo del presente:
        # se conserva como presente y se inaugura una vida histórica propia.
        if V.epoca(p) == V.PASADO and V.actual(p) is None:
            linea = V.crear_linea(p)
            origen = linea["perfiles"][V.PRESENTE]
            baul = p.lugares.get("pb_baul_new_calder") or p.lugares.get("casa_abuela")
            if baul is not None:
                origen.update(mapa=baul.mapa, x=baul.x, y=baul.y)
            self.pendiente = {"linea": linea["id"], "origen": V.PRESENTE, "destino": V.PASADO,
                "alma": p.sis.espiritu.preparar_cambio(),
                "doble": p.sis.doble_jugador.preparar_cambio()}
            textos = []
            self.cambiar_epoca(None, 1929, textos)
            p.decir(" ".join(textos), True)
        if self.activa():
            F.actualizar(self)

    def opciones_movil(self):
        p = self.p
        if not E.local(p):
            return []
        from . import menus_empresa_temporal
        # Una escritura crea la línea presente, pero no descubre la otra vida.
        if "nc00" not in p.completadas and V.PASADO not in (V.actual(p) or {}).get("perfiles", {}):
            if not E.puede_actuar(p) or p.j.salud <= 0 or C.edad(p) < 18:
                return []
            return menus_empresa_temporal.opciones_movil(p, solo_inmuebles=True)
        return UI.opciones_movil(self) + menus_empresa_temporal.opciones_movil(p) + anillo_tiempo.opciones(p)

    def casa_baul_presente(self):
        linea = V.actual(self.p)
        if linea is None:
            return None
        perfil = linea["perfiles"].get(V.PRESENTE, {})
        ident = perfil.get("baul_epoca", {}).get("casa")
        lugar = self.p.lugares.get(ident)
        return lugar if ident in perfil.get("propiedades", []) and lugar is not None else None
