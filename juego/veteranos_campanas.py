"""Cuadrillas de veteranos del puerto. Cada vecino conserva un solo cuerpo y un solo bolsillo."""
import math

from . import ciclo_vida as C, necesidades_npc as N, inventario_npc as I, mochila
from . import equipo_especial, nucleo_estado, posesion_estado, trucos_robo
from .charla import AL_LADO_HABLAR
from .entidades import Objeto, Persona
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar


MAPA = "puerto_campanas"
# Un punto de reunión por cuadrilla. Pasean por la acera de esa manzana con
# el mismo movimiento, necesidades y conversaciones que el resto del pueblo.
CUADRILLAS = {
    "relevo": (tr("El Último Relevo"), "pdc_muelle"),
    "postales": (tr("Las Postales"), "pdc_plaza"),
}
VECINOS = {
    "nela": ("relevo", "Nela", "Soto", "m", 58, tr("patrona de pesca"),
             tr("En mis años de servicio me tocaba despertar a Bruno para el último relevo. Una noche sonó la campana del Mirlo en la niebla. Bruno ya estaba en el muelle, en pijama y con dos tazas de café.")),
    "bruno": ("relevo", "Bruno", "Rial", "h", 61, tr("relojero"),
              tr("Nela siempre cuenta lo del café de aquella guardia. Nunca dice que, al volver del servicio, me regaló el reloj del comedor. Aún lo pongo en hora cada vez que sale el Mirlo.")),
    "vera": ("postales", "Vera", "Arce", "m", 47, tr("cartera del puerto"),
             tr("Durante mi servicio repartía el correo. A Saúl nunca le llegaba nada. Le mandé una postal de esta plaza, con la promesa de tomar un helado aquí al volver.")),
    "saul": ("postales", "Saúl", "Tena", "h", 49, tr("heladero"),
             tr("Guardé la postal de Vera hasta el último día de servicio. Ahora cada jueves ponemos una silla más junto a la fuente, por si alguien acaba de volver a casa.")),
}

# Solo los cuatro tipos sueltos de la recogida al pasar. Las propiedades
# adicionales pueden ser recibos, encargos, pertenencias o efectos de un mod.
_CAMPOS = frozenset(("id", "tipo", "nombre", "x", "y", "sonido", "canal", "tag", "valor", "recogido", "no_auto"))
_SUELTOS = {"dinero": _CAMPOS, "valor": _CAMPOS | {"item", "robado"},
            "arma": _CAMPOS | {"arma"}, "municion": _CAMPOS | {"arma"}}


def _suelto(p, o):
    if (type(o) is not Objeto or not isinstance(o.tipo, str) or o.tipo not in _SUELTOS
            or not vars(o).keys() <= _SUELTOS[o.tipo] or o.tag is not None
            or getattr(o, "recogido", False) or getattr(o, "no_auto", False)
            or (p.mision or {}).get("objeto") is o or type(o.valor) is not int or o.valor < 0
            or not all(type(v) in (float, int) and (type(v) is int or math.isfinite(v)) and 0 <= v <= limite
                       for v, limite in ((o.x, p.mundo.ancho), (o.y, p.mundo.alto)))):
        return False
    if o.tipo == "valor":
        return (isinstance(getattr(o, "item", None), str) and o.item in mochila.CATALOGO
                and type(getattr(o, "robado", None)) is bool)
    if o.tipo == "dinero":
        return o.valor > 0
    ident = getattr(o, "arma", None)
    return (isinstance(ident, str) and ident in p.armas_d and ident not in ("punos", "pies")
            and (o.tipo == "arma" or o.valor > 0))


def _admite(q, o):
    b = q.tr_bolsillo
    if o.tipo == "valor":
        return isinstance(b.get("objetos"), list)
    if o.tipo == "arma":
        return not q.arma and not b.get("arma_metadatos") and not b.get("municion")
    if o.tipo == "municion":
        return q.arma == o.arma
    return True


def _retirar(p, q, o):
    """Una sola transferencia. Quitar incluso referencias repetidas antes de parar el sonido."""
    b = I.preparar(p, q)
    if o.tipo == "dinero":
        q.dinero = b["dinero"] = b["dinero"] + o.valor
    elif o.tipo == "valor":
        b["objetos"].append({"id": o.item, "robado": o.robado})
    else:
        q.arma = o.arma
        b["municion"] += o.valor
    o.recogido = o._recogido_por_vecino = True
    p.objetos[:] = [otro for otro in p.objetos if otro is not o]
    canal, o.canal = o.canal, None
    if canal is not None:
        canal.parar()


@registrar
class VeteranosCampanas(Subsistema):
    nombre = "veteranos_campanas"

    def _aqui(self):
        p = self.p
        return (p.mundo.id == MAPA and p.app.partida is p and p.mapas.get(MAPA) is p.mundo and not p.mundo.epoca
                and getattr(p, "_combate_interior", None) is None and N.local(p)
                and all(sitio in p.mundo.lugares for _, sitio in CUADRILLAS.values()))

    def miembro(self, q):
        """Ni un nombre igual ni un uniforme convierten a un peatón en veterano."""
        f, c = getattr(q, "ficha", None), getattr(q, "ciclo_vida", None)
        if not isinstance(f, dict) or not isinstance(c, dict) or not N.humano(q):
            return None
        clave = f.get("veterano_campanas")
        registro = (self.j.ciclo_vida or {}).get("veteranos_campanas")
        if (isinstance(clave, str) and clave in VECINOS and isinstance(registro, dict)
                and not c.get("muerto") and not c.get("desaparecido") and c.get("id")
                and registro.get(clave) == [c["id"], getattr(q, "necesidades_id", None)]):
            return clave
        return None

    def _crear(self, clave, registro, lado):
        p = self.p
        grupo, nombre, apellido, genero, edad, oficio, _ = VECINOS[clave]
        banda, punto = CUADRILLAS[grupo]
        l = p.mundo.lugares[punto]
        q = Persona("civil", l.x, l.y, tr("{nombre}, de {grupo}").format(nombre=nombre, grupo=banda))
        q.bloque = p.mundo.bloque(l.x, l.y)
        q.u, q.vel = 25.0 + 3.0 * lado, 1.2
        p._pos_perimetro(q)
        q.tono = 1.24 if genero == "m" else .91
        q.ficha = {"veterano_campanas": clave, "nombre": nombre, "apellido": apellido,
                   "genero": genero, "edad": edad, "oficio": oficio, "caracter": "amable",
                   "confianza": 0, "frases": 0, "disponible": False, "le_atraen": "", "invitado": False,
                   "limosna": False, "presentado": False, "ofendido": False}
        N._preparar(p, q)
        cuerpo = C.cuerpo(p, q)
        q.dinero = 30
        q.tr_bolsillo = {"dinero": q.dinero, "objetos": [], "municion": 0, "control_finito": True}
        # Solo se guarda el vínculo. El actor, su ruta y sus bienes viven en
        # necesidades_npc. Ausente por baja, viaje o reclutamiento no se repone.
        registro[clave] = [cuerpo["id"], q.necesidades_id]
        p.personas.append(q)

    def poblar(self):
        """Se ejecuta al poblar la calle, nunca durante un salto del reloj."""
        if not self._aqui():
            return ()
        p = self.p
        if not p.transicion and not posesion_estado.activa(p):
            registro = C.estado(p).setdefault("veteranos_campanas", {})
            if isinstance(registro, dict):
                for n, clave in enumerate(VECINOS):
                    if clave not in registro:
                        self._crear(clave, registro, n % 2)
        presentes = tuple(q for q in p.personas if self.miembro(q))
        for q in presentes:
            if q.tipo == "civil" and q.tag is None:
                clave = q.ficha["veterano_campanas"]
                grupo, nombre, _, _, _, oficio, _ = VECINOS[clave]
                q.ficha["oficio"] = oficio
                q.nombre = tr("{nombre}, de {grupo}").format(nombre=nombre, grupo=CUADRILLAS[grupo][0])
        if p.objetos and self._pueden_recoger():
            for o in list(p.objetos):
                if not self._pueden_recoger() or not self._aqui():
                    break
                if not _suelto(p, o) or o not in p.objetos:
                    continue
                candidatos = [q for q in presentes if q in p.personas and q.dist(o.x, o.y) < 1.8
                              and self._libre(q) and not trucos_robo.tomado(q) and I.finito(q) and _admite(q, o)]
                if candidatos:
                    _retirar(p, min(candidatos, key=lambda q: (q.dist(o.x, o.y), q.id)), o)
        return presentes

    def _pueden_recoger(self):
        p = self.p
        return (not p.cfg["recoger_al_pasar"] and not p.truco("recoger_todo") and not p.transicion
                and not posesion_estado.activa(p) and not getattr(p, "_recogida_automatica_capacidad", False))

    def _libre(self, q):
        p = self.p
        return (q.tipo == "civil" and q.tag is None and q.activo and not q.hostil and q.estado in ("pasea", "quieto")
                and not getattr(q, "de_banda", False) and not getattr(q, "rehen", False)
                and not getattr(q, "inofensivo", False) and not getattr(q, "veh", None)
                and self.miembro(q) and not N.oculto(p, q) and N.disponible_para_servicio(p, q)
                and not nucleo_estado.estate(p, q) and not equipo_especial.incapacitado(p, q))

    def opciones(self, q):
        p = self.p
        if not self._aqui() or not self._libre(q):
            return []
        clave = self.miembro(q)
        grupo, nombre, _, _, _, _, recuerdo = VECINOS[clave]
        banda = CUADRILLAS[grupo][0]

        def escuchar():
            if (p.app.partida is not p or not self._aqui() or q not in p.personas
                    or not self._libre(q) or self.miembro(q) != clave or p.j.veh
                    or q.dist(*p.pos()) >= AL_LADO_HABLAR or q.ficha.get("ofendido")):
                return p.decir(tr("Ya no puedes hablar con esta persona."), True)
            if not q.ficha.get("recuerdo_escuchado"):
                q.ficha["recuerdo_escuchado"] = True
                p._trato(q.ficha, 3)
            p.son("murmullo", xy=(q.x, q.y), vol=.5)
            p.decir(tr("{nombre}, de {grupo}. {recuerdo}").format(nombre=nombre, grupo=banda, recuerdo=recuerdo), True)

        return [Opcion(tr("Preguntar por los años de servicio de {grupo}").format(grupo=banda), escuchar,
                       ayuda=tr("Escucha un recuerdo de la cuadrilla. La primera vez ganas un poco de confianza."))]
