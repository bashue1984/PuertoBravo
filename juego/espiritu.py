"""Alma persistente y cuerpos nuevos dentro del mismo mundo."""
import copy
import uuid

from . import ciclo_vida as C, doble_recompensa as R, espiritu_estado as E, infancia_diario as D, discapacidad
from . import progreso_protegido as PP, mundo_compartido as MC, posesion_estado as PE, familia_origen
from .ajustes import Ajustes
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("espiritu", {"edad_nueva": 18, "edad_espiritu": 100, "doblamientos": 10}, {
    "frases_entrada": ["Vuelves al espíritu. Puedes observar y viajar; tus poderes requieren su propio truco."],
    "frases_revelacion": ["Ahora recuerdas tus vidas paralelas. Este conocimiento permanecerá contigo."],
    "frases_reencarnar": ["Te reencarnas en un cuerpo adulto de {edad} años. El mundo y tus pertenencias continúan."],
})
en_espiritu, observador, puede_actuar = E.en_espiritu, E.observador, E.puede_actuar


def _entero(clave, defecto, minimo, maximo):
    n = AJ(clave)
    return max(minimo, min(maximo, int(n))) if E.finito(n) else defecto


def edad_nueva():
    return _entero("edad_nueva", 18, 18, 100)


def edad_espiritu():
    return max(edad_nueva(), _entero("edad_espiritu", 100, 65, 1000))


def envejecimiento(p):
    return E.local(p) and p.truco("envejecimiento_espiritual") and not p.truco("inmortal")


def estado(p):
    a = E.datos(p)
    cuerpo = C.cuerpo(p)["id"]
    if not a:
        a = p.j.comunidad.alma = {"v": 1, "id": str(uuid.uuid4()), "revelada": False,
            "fin_1929": False, "reencarnaciones": 0, "formas": {}, "vidas": {}}
    a["cuerpo"] = cuerpo
    a.setdefault("formas", {}).setdefault(cuerpo, {"modo": "cuerpo", "ilimitados": False})
    return a


def _frase(p, clave, **kw):
    texto = tr(AJ.frase(clave))
    for nombre, valor in kw.items():
        texto = texto.replace("{" + nombre + "}", str(valor))
    p.decir(texto, True)


@registrar
class Espiritu(Subsistema):
    nombre = "espiritu"

    def en_espiritu(self):
        return en_espiritu(self.p)

    def observador(self):
        return observador(self.p)

    def puede_actuar(self):
        return puede_actuar(self.p)

    def desbloquear_1929(self):
        if not E.local(self.p):
            return False
        estado(self.p)["fin_1929"] = True
        return True

    def entrar(self, motivo="voluntario", truco=False):
        p = self.p
        if (not E.local(p) or en_espiritu(p) or PE.activa(p) or infancia_activa(p) or C.edad(p) < 18
                or motivo not in ("voluntario", "muerte", "vejez")):
            return False
        if motivo == "voluntario":
            if not (E.datos(p).get("fin_1929") or truco and p.truco_vale_aqui("volver_espiritu")):
                return False
        elif not envejecimiento(p):
            return False
        p.eventos.emitir("espiritu_entrando", motivo=motivo)
        a = estado(p)
        a["formas"][a["cuerpo"]].update(modo="espiritu", retorno=True)
        familia_origen.actualizar_trato(p)
        c = C.cuerpo(p)
        discapacidad.entrar(c)
        c["muerto"] = False
        C.estado(p).pop("muerte_pendiente", None)
        for clave in ("agonia", "desaparecido", "muerte_pendiente"):
            c.pop(clave, None)
        p.j.salud = max(1.0, p.j.salud)
        p._herencia_iniciada = p._herencia_consumida = False
        if E.forma(p).get("poderes"):
            p.decir(tr("Vuelves al espíritu y conservas tus poderes."), True)
        else:
            _frase(p, "frases_entrada")
        if not a.get("revelada"):
            a["revelada"], a["recuerdo"] = True, "vidas_paralelas"
            _frase(p, "frases_revelacion")
        p.eventos.emitir("espiritu_cambia", antes="cuerpo", despues="espiritu", motivo=motivo)
        return True

    def _archivar(self):
        p = self.p
        a = estado(p)
        ident = a["cuerpo"]
        datos = p.j.infancia.datos
        titular = datos.setdefault("expediente_persona", ident) if datos else ident
        a["vidas"][ident] = {"cuerpo": copy.deepcopy(C.cuerpo(p)),
            "nombre": p.j.nombre, "apellido": p.j.apellido, "dia": p.dia,
            "expediente": {"persona": ident, "filas": D.entradas(datos, ident),
                "totales": {k: datos[k] for k in D.CONTADORES if k in datos and titular == ident}}}
        return a

    def expedientes(self):
        """Copias consultables; conservan la identidad que realmente cursó cada actividad."""
        a = E.datos(self.p)
        return [dict(copy.deepcopy(v), id=k) for k, v in a.get("vidas", {}).items()
                if isinstance(v, dict) and isinstance(v.get("expediente"), dict)
                and (v["expediente"].get("filas") or v["expediente"].get("totales"))]

    def preparar_cambio(self):
        """Solo el alma del mundo activo puede reemplazar la copia de un protagonista inactivo."""
        if not E.local(self.p):
            return {}
        # Las personas y los vehículos vivos sincronizan sus registros antes de copiarlos.
        self.p.eventos.emitir("antes_guardar")
        alma = self._archivar()
        alma["mundo_compartido"] = MC.capturar(self.j)
        return copy.deepcopy(alma)

    def cambiar(self, anterior, cuerpo_anterior=None, *, id_origen=None):
        p = self.p
        if not E.local(p) or not isinstance(anterior, dict):
            return False
        p.j.comunidad.alma = copy.deepcopy(anterior)
        MC.restaurar(p.j, anterior.get("mundo_compartido"))
        if isinstance(cuerpo_anterior, dict):
            vida = p.j.comunidad.alma.get("vidas", {}).get(cuerpo_anterior.get("id"))
            if isinstance(vida, dict):
                vida["cuerpo"] = copy.deepcopy(cuerpo_anterior)
        if anterior:
            origen = anterior.get("formas", {}).get(id_origen or anterior.get("cuerpo"), {})
            a = estado(p)
            if p.truco("legado_epocas") and origen.get("ilimitados"):
                forma = a["formas"][a["cuerpo"]]
                forma["ilimitados"] = True
                minimos = forma.setdefault("minimos", {})
                for grupo, valores in origen.get("minimos", {}).items():
                    if isinstance(valores, dict):
                        m = minimos.setdefault(grupo, {})
                        for clave, n in valores.items():
                            if E.finito(n):
                                m[clave] = max(m.get(clave, 0), n)
        familia_origen.actualizar_trato(p)
        if isinstance(cuerpo_anterior, dict):
            from . import carga_epocas
            carga_epocas.relevar(p, cuerpo_anterior.get("id"))
        p.eventos.emitir("espiritu_cambia", antes="cuerpo", despues="espiritu" if en_espiritu(p) else "cuerpo",
                        motivo="relevo")
        return True

    def _renovar(self, premio):
        p = self.p
        if PE.activa(p) or not E.local(p) or premio and not en_espiritu(p):
            return False
        doble = p.sis.doble_jugador.preparar_cambio()
        antes = "espiritu" if en_espiritu(p) else "cuerpo"
        a = self._archivar()
        viejo = a["cuerpo"]
        forma_anterior = copy.deepcopy(a["formas"][viejo])
        if antes == "espiritu":
            forma_anterior.update(retorno=True, poderes=E.poderes(p))
        if forma_anterior.get("retorno"):
            # Solo las claves que ya estaban en el árbol. No se reescribe la filiación.
            archivo = forma_anterior.setdefault("personas_arbol", [])
            archivo.extend(k for k, f in C.estado(p)["familia"].items() if isinstance(f, dict)
                           and viejo in f.get("padres", ()) and k not in archivo)
        puntos = R.capturar(p)
        cuerpo_viejo = C.cuerpo(p)
        cuerpo_viejo["muerto"] = True
        for grupo in ("familia", "sociales", "personal_cuidados", "residentes"):
            for familiar in C.estado(p).get(grupo, {}).values():
                if isinstance(familiar, dict) and familiar.get("cuerpo", {}).get("id") == viejo:
                    familiar.update(cuerpo=cuerpo_viejo, muerto=True, jugador=False)
        a["vidas"][viejo]["cuerpo"] = copy.deepcopy(cuerpo_viejo)
        nuevo = C.nuevo_cuerpo(p, edad_nueva())
        discapacidad.renovar(cuerpo_viejo, nuevo)
        if p.truco("legado_epocas") and isinstance(cuerpo_viejo.get("magia"), dict):
            nuevo["magia"] = copy.deepcopy(cuerpo_viejo["magia"])
        fusion = cuerpo_viejo.get(PP.FUSION)
        if (p.truco("legado_epocas") and isinstance(fusion, dict)
                and fusion.get("persona") == viejo and fusion.get("v") == 1):
            # Cambia el titular sin volver a cobrar una mejora por la misma prenda.
            nuevo[PP.FUSION] = dict(copy.deepcopy(fusion), persona=nuevo["id"])
        C.estado(p)["jugador"] = nuevo
        C.estado(p).pop("muerte_pendiente", None)
        a["cuerpo"] = nuevo["id"]
        forma = copy.deepcopy(forma_anterior)
        forma["modo"] = "cuerpo"
        a["formas"][nuevo["id"]] = forma
        p._herencia_iniciada = p._herencia_consumida = False
        for nombre in PP.MAPAS:
            setattr(p.j, nombre, copy.deepcopy(getattr(p.j, nombre)))
        mente = p.mv()
        mente.update(edad=edad_nueva(), edad_dia=p.dia, estres=0.)
        # La historia mental permanece; el cuerpo nuevo no repite la crisis fatal.
        for secuela in ("temblor", "insomnio"):
            mente["secuelas"].pop(secuela, None)
        if premio:
            n = a.get("reencarnaciones", 0)
            n = n if type(n) is int and n >= 0 else 0
            limite = _entero("doblamientos", 10, 1, 10)
            if n < limite:
                R.aplicar(p, puntos)
            a["reencarnaciones"] = min(n + 1, 2147483647)
            if a["reencarnaciones"] >= limite:
                forma["ilimitados"] = True
                forma["minimos"] = R.capturar(p)
                for grupo, valores in forma["minimos"].items():
                    if isinstance(valores, dict):
                        for clave, valor in valores.items():
                            valores[clave] = max(valor, 6000.0 if grupo == "hab" else 100.0)
        p.j.salud = max(1.0, p.j.salud_max)
        p.j.lesion, p.j.efectos, p.j.its = {}, [], 0
        heridas = getattr(p.sis, "heridas", None)
        if heridas is not None:
            heridas.curar(todo=True)
        salud = getattr(p.sis, "salud", None)
        if salud is not None:
            salud.curar(hablar=False)
            salud.st().muletas = 0
        vida_mas = getattr(p.sis, "vida_mas", None)
        if vida_mas is not None:
            vida_mas.restablecer_cuerpo()
        p.aire = p.aliento = 100.0
        p.al_agotado = p.al_avisado = False
        if premio:
            p.j.hambre = p.j.sed = p.j.sueno = p.j.suciedad = 0.0
            p.j.adiccion, p.j.ultima_dosis = {}, {}
        p.sis.progreso_protegido.sincronizar()
        p.sis.doble_jugador.cambiar(doble)
        from . import carga_epocas
        carga_epocas.relevar(p, viejo)
        motivo = "reencarnar" if premio else "hospital"
        p.eventos.emitir("espiritu_cambia", antes=antes, despues="cuerpo", motivo=motivo)
        if premio:
            _frase(p, "frases_reencarnar", edad=edad_nueva())
        return True

    def reencarnar(self):
        return self._renovar(True)

    def renacer_hospital(self):
        return self._renovar(False)
