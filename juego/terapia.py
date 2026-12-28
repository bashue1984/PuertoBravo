"""Una misma ayuda emocional en consultas, centros religiosos y por teléfono."""
from . import ciclo_vida as C, espiritu_estado as E, familia_cuidados as F, mente as M, iglesias as I
from . import comunidades_datos as CD, sanatorios_datos
from .ajustes import quien_es
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

MEDICOS = ("hospital", "farmacia", "consultorio", "clinica", "centro_medico")
RELIGIOSOS = ("iglesia", "templo", "mezquita", "sinagoga", "capilla", "monasterio")


@registrar
class Terapia(Subsistema):
    nombre = "terapia"

    def activo(self):
        p = self.p
        return C.local(p) and p.app.partida is p and E.puede_actuar(p)

    def religioso(self, l):
        return l is not None and (l.tipo in RELIGIOSOS or I.templo(l) is not None
                                  or getattr(l, "d", {}).get("sede_comunitaria") in CD.CULTOS
                                  and self.p.cfg["vida_comunidades"])

    def lugar(self, l):
        return l is not None and (l.tipo in MEDICOS or sanatorios_datos.es_centro(l) or self.religioso(l) or l.id in M.AJE.lista("lugares_terapia"))

    def contexto(self, l):
        return (self.activo() and l is not None and self.p.lugares.get(l.id) is l
                and F._aqui(self.p, l) and self.p.lugar_abierto(l) and self.lugar(l))

    def aliviar(self):
        if not self.activo():
            return False
        p, d = self.p, self.p.mv()
        d["estres"] = max(0., d["estres"] - M.AJE("terapia_alivio"))
        d["afronta"]["terapia"] = int(d["afronta"].get("terapia", 0)) + 1
        d["secuelas"].pop("temblor", None)
        d["secuelas"].pop("insomnio", None)
        p.son("estres_alivio", cat="interfaz", vol=.6)
        p.cambiar_animo(3)
        a = M.afrontar("terapia")
        if a is not None and d["afronta"]["terapia"] >= M.AJE.entero("habito_veces"):
            d["habitos"].setdefault("terapia", p.dia)
        return True

    def sesion(self, l=None, telefono=False, permiso=None):
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        if l is None and not telefono:
            l = next((l for l in p.mundo.lugares.values() if self.contexto(l)), None)
        def valido():
            return (self.activo() and p.j is j and C.cuerpo(p)["id"] == ident
                    and (bool(permiso and permiso()) and not p.sis.movil.sin_bateria()
                         if telefono else self.contexto(l) and (permiso is None or permiso())))
        if getattr(self, "_ocupada", False) or not valido():
            return False, ""
        gratis = self.religioso(l)
        if not gratis and not p.pagar(M.AJE.entero("terapia_precio")):
            return False, ""
        self._ocupada = True
        observado = [0., True]
        def tiempo(minutos, dt=0.0):
            observado[0] += max(0., minutos)
            observado[1] = observado[1] and valido()
        p.eventos.escuchar("tiempo", tiempo)
        try:
            horas = max(0., M.AJE("terapia_horas"))
            p.pasar_horas(horas)
            if not observado[1] or not valido() or observado[0] + .001 < horas * 60:
                return False, ""
            return self.aliviar(), quien_es(M.AJE.frase("frases_terapia"))
        finally:
            p.eventos.dejar("tiempo", tiempo)
            self._ocupada = False

    def confesion(self, l, cuerpo):
        if not self.contexto(l) or C.cuerpo(self.p)["id"] != cuerpo or not self.religioso(l):
            return False
        c = C.cuerpo(self.p)
        if c.get("terapia_confesion_dia", -1) >= self.p.dia:
            return False
        c["terapia_confesion_dia"] = self.p.dia
        return self.aliviar()

    def opcion_lugar(self, l, menu, presente=None):
        if not self.activo() or not self.lugar(l):
            return None
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        def permiso():
            return (p.j is j and C.cuerpo(p)["id"] == ident
                    and p.app.pila and p.app.pila[-1] is menu and (presente is None or presente()))
        def hacer():
            ok, frase = self.sesion(l, permiso=permiso)
            if ok:
                p.decir(frase, True)
        texto = (tr("Apoyo emocional gratuito en el centro religioso") if self.religioso(l)
                 else tr("Terapia: una hora con la terapeuta, {e} euros").format(e=M.AJE.entero("terapia_precio")))
        opcion = Opcion(texto, hacer, callado=True,
            ayuda=tr("Una sesión reduce el estrés y alivia temblores e insomnio. Pasa tiempo real del juego. Confesarse ofrece el mismo alivio una vez al día."))
        opcion.terapia_comunidad = True
        return opcion

    def opcion_telefono(self):
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        def abrir():
            if self.activo() and p.j is j and C.cuerpo(p)["id"] == ident:
                self.menu_telefono()
        return Opcion(tr("Llamar a una terapeuta"), abrir,
            ayuda=tr("Consulta por teléfono con el mismo precio, duración y alivio que en un centro médico. Necesita batería."))

    def menu_telefono(self):
        p, j, ident = self.p, self.j, C.cuerpo(self.p)["id"]
        menu = None
        def permiso():
            return (p.j is j and C.cuerpo(p)["id"] == ident
                    and p.app.pila and p.app.pila[-1] is menu)
        def hacer():
            ok, frase = self.sesion(telefono=True, permiso=permiso)
            p.decir(frase if ok else tr("No se pudo completar la sesión."), True)
        menu = Menu(p.app, tr("Consulta telefónica"),
            [Opcion(tr("Iniciar terapia: {e} euros").format(e=M.AJE.entero("terapia_precio")), hacer,
                    ayuda=tr("Se cobra al empezar. La sesión requiere permanecer en este cuerpo y con la llamada disponible hasta terminar."))])
        p.app.abrir(menu)
        return menu
