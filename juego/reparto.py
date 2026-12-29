"""El reparto de una misión o de una escena: quién sale, cómo se llama, cómo le hablan y con qué voz (issue 175).

Una misión (o un paso de diálogo, que manda sobre su misión) puede declarar:

    "reparto": [{"rol": "heroina", "nombre": "Vera", "apellido": "Luz", "genero": "m", "voz": "cris", "actor": "..."},
                {"rol": "jefe", "personaje": "sam"}],
    "protagonista": "heroina"

- `reparto` (o `elenco`): los papeles. Cada uno con su identificador (`rol`) y, si no lo saca de un personaje de la lista
  (`personaje`) o de una persona (`persona`), su nombre. Además: apellido, género (h o m), voz, retrato y actor.
- `protagonista` (o `punto_de_vista`): a quién sigue la escena. `jugador` (lo de siempre: quien juega, con su nombre, su
  trato y su voz), un papel del reparto (un protagonista fijo: nada depende de quién juegue) o `narrador` (la cuenta un
  narrador, y tampoco depende de quién juegue).

En las frases, quien habla puede ser un papel (`["jefe", "..."]`): se lee con su nombre. `protagonista` es quien
protagoniza la escena y `narrador`, la narración. Cualquier otra cosa se lee tal cual, como antes. En los textos:

    {jefe}                 el nombre de ese papel
    {nombre} {apellido}    los del protagonista; {protagonista}, los dos juntos
    [jefe:o|a]             la forma que toca al género de ese papel
    [o|a]                  la del protagonista, como siempre (en una escena con narrador, la primera)

Los nombres del reparto no se tocan al poner el nombre del jugador en los textos escritos para Dani Roca, y con un
protagonista fijo esos textos llevan su nombre. Una misión sin reparto ni protagonista se lee y suena como siempre.
"""
import re

from .i18n import tr
from . import genero, i18n, voces, ugarte

CLAVES_REPARTO = ("reparto", "elenco")
CLAVES_PROTA = ("protagonista", "punto_de_vista")
JUGADOR, NARRADOR, PROTAGONISTA = "jugador", "narrador", "protagonista"
VISTAS = {"jugador": JUGADOR, "player": JUGADOR, "narrador": NARRADOR, "narrator": NARRADOR}
QUIEN_PROTA = ("protagonista", "jugador", "player")            # en una frase, quien protagoniza la escena
QUIEN_NARRADOR = ("narrador", "narrator")
RESERVADOS = frozenset(VISTAS) | frozenset(QUIEN_PROTA) | {"nombre", "apellido"}
TOKENS_PROTA = ("nombre", "apellido", "protagonista")
GENEROS = genero.GENEROS
CAMPOS_TEXTO = ("nombre", "apellido", "voz", "retrato", "actor", "personaje", "persona")
NOMBRE_DATOS, APELLIDO_DATOS = "Dani", "Roca"                  # así nombran los datos al protagonista
NOMBRES_LOCALES = (("丹尼·罗卡", "丹尼"),)                     # y así, traducidos (chino): (nombre completo, nombre)
_ID = re.compile(r"[a-z0-9_]+\Z")
_TOKEN = re.compile(r"\{([a-z0-9_]+)\}")
_MARCA_PAPEL = re.compile(r"\[([a-z0-9_]+):([^\[\]|]*)\|([^\[\]|]*)\]")
_DANI = re.compile(r"\bDani\b")
_ROCA = re.compile(r"(?<!Dani )\bRoca\b")                     # el apellido de serie suelto: un protagonista fijo no lo cambia


def _primera(d, claves):
    if not isinstance(d, dict):
        return None
    return next((d[k] for k in claves if d.get(k) not in (None, "", [])), None)


def declara(m, paso=None):
    """¿La misión (o ese paso) declara un reparto o a quién sigue? Si no, todo va como siempre."""
    return any(_primera(x, CLAVES_REPARTO + CLAVES_PROTA) is not None for x in (m, paso))


def vista_de(valor):
    """El protagonista declarado, por dentro: jugador, narrador o el identificador de un papel."""
    if not isinstance(valor, str) or not valor.strip():
        return JUGADOR
    v = valor.strip()
    return VISTAS.get(v.lower(), v)


def _ficha(datos, papel):
    """El personaje de la lista o la persona en que se basa un papel: {nombre, apellido, genero}, o {}."""
    if not isinstance(datos, dict):
        return {}
    if papel.get("personaje"):
        x = next((p for p in datos.get("personajes") or [] if isinstance(p, dict) and p.get("id") == papel["personaje"]), None)
        if x:
            return x
    if papel.get("persona"):
        x = next((p for p in (datos.get("adultos") or {}).get("personas") or [] if isinstance(p, dict) and p.get("id") == papel["persona"]), None)
        if x:
            return x
    return {}


def papeles(m, paso=None, datos=None):
    """{rol: papel} de la misión, con lo que declare el paso encima. Cada papel, con su nombre, apellido, género y voz."""
    out = {}
    for fuente in (m, paso):
        lista = _primera(fuente, CLAVES_REPARTO)
        for x in lista if isinstance(lista, list) else []:
            if not isinstance(x, dict) or not isinstance(x.get("rol"), str) or not x["rol"].strip():
                continue
            p = {k: x[k] for k in ("rol",) + CAMPOS_TEXTO + ("genero",) if isinstance(x.get(k), str) and x[k].strip()}
            p["rol"] = p["rol"].strip()
            f = _ficha(datos, p)
            p.setdefault("nombre", str(f.get("nombre") or p.get("personaje") or p.get("persona") or p["rol"]))
            if f.get("apellido") and "apellido" not in p:
                p["apellido"] = str(f["apellido"])
            g = p.get("genero") or f.get("genero")
            p["genero"], p["genero_dicho"] = (g, True) if g in GENEROS else ("h", False)
            if "voz" not in p and p.get("personaje") in voces.PERSONAJES:
                p["voz"] = p["personaje"]
            out[p["rol"]] = p
    return out


def completo(p):
    return f"{p.get('nombre', '')} {p.get('apellido', '')}".strip()


class Escena:
    """El reparto de una misión (y de su paso) frente a quien juega: resuelve quién habla y cómo se dicen los textos."""

    def __init__(self, m, paso=None, j=None, datos=None):
        self.papeles = papeles(m, paso, datos)
        self.vista = vista_de(_primera(paso, CLAVES_PROTA) or _primera(m, CLAVES_PROTA))
        self.prota = self.papeles.get(self.vista)
        if self.prota is None and self.vista not in (JUGADOR, NARRADOR):
            self.vista = JUGADOR                                  # un protagonista que no está en el reparto: el jugador (lo avisa el comprobador)
        self.j = j

    @property
    def del_jugador(self):
        """¿Depende la escena de quién juega? Solo si la protagoniza el jugador."""
        return self.vista == JUGADOR

    @property
    def narrada(self):
        return self.vista == NARRADOR

    def rol(self, quien):
        """Qué es quien dice una frase: un papel del reparto (su rol), PROTAGONISTA, NARRADOR o None (un nombre suelto)."""
        if not isinstance(quien, str):
            return None
        for q in (quien, quien.strip(), i18n.original(quien)):
            if q in self.papeles:
                return q
        bajo = quien.strip().lower()
        if bajo in QUIEN_PROTA:
            return PROTAGONISTA
        if bajo in QUIEN_NARRADOR or quien in ("Narrador", tr("Narrador")):
            return NARRADOR
        if (quien == voces.PROTA or i18n.original(quien) == NOMBRE_DATOS) and not self.del_jugador and self.prota is not None:
            return PROTAGONISTA                                   # «Dani», como escriben los datos al protagonista
        return None

    # ---------------------------------------------------------------- textos
    def _marcas_papel(self, t):
        def elegir(mt):
            p = self.papeles.get(mt.group(1))
            if p is None:
                return mt.group(0)
            return mt.group(3) if p["genero"] == "m" else mt.group(2)
        return _MARCA_PAPEL.sub(elegir, t)

    def _tapar(self, t):
        """Tapa los nombres del reparto para que no los toque el cambio de nombre. Devuelve (texto, lo tapado)."""
        nombres = sorted({n for p in self.papeles.values() for n in (completo(p), p.get("nombre", "")) if n}, key=len, reverse=True)
        tapados = []
        for n in nombres:
            if n in t:
                tapados.append(n)
                t = t.replace(n, f"\x00{len(tapados) - 1}\x00")
        return t, tapados

    @staticmethod
    def _destapar(t, tapados):
        for k, n in enumerate(tapados):
            t = t.replace(f"\x00{k}\x00", n)
        return t

    def _nombres_fijo(self, t):
        """Los nombres con que los datos llaman al protagonista, cambiados por los del protagonista fijo."""
        nombre, todo = self.prota.get("nombre", ""), completo(self.prota)
        for largo, corto in ((f"{NOMBRE_DATOS} {APELLIDO_DATOS}", NOMBRE_DATOS),) + NOMBRES_LOCALES:
            t = t.replace(largo, todo)
            t = _DANI.sub(nombre, t) if corto == NOMBRE_DATOS else t.replace(corto, nombre)
        return t

    def _huecos_jugador(self, t):
        """{nombre}, {apellido} y {protagonista} escritos como los datos llaman al protagonista, Dani Roca: así les pone el
        nombre de quien juega lo mismo que al resto del texto, y la búsqueda de grabaciones sabe que la frase le nombra."""
        huecos = {"nombre": NOMBRE_DATOS, "apellido": APELLIDO_DATOS, "protagonista": f"{NOMBRE_DATOS} {APELLIDO_DATOS}"}
        return _TOKEN.sub(lambda mt: huecos.get(mt.group(1), mt.group(0)) if mt.group(1) not in self.papeles else mt.group(0), t)

    def _tokens(self, t, prota):
        def poner(mt):
            k = mt.group(1)
            if k in self.papeles:
                return self.papeles[k].get("nombre", k)
            if prota is not None and k in TOKENS_PROTA:
                return {"nombre": prota.get("nombre", ""), "apellido": prota.get("apellido", ""), "protagonista": completo(prota)}[k]
            return mt.group(0)
        return _TOKEN.sub(poner, t)

    def texto(self, t, sustituir=None):
        """Un texto de la escena tal como se dice. `sustituir` pone el nombre (y, si quiere, el trato) de quien juega en lo
        escrito para Dani Roca: solo se usa si la escena la protagoniza el jugador."""
        if not isinstance(t, str):
            return t
        t = self._marcas_papel(t)
        if self.del_jugador:                                     # sus huecos, con el nombre de los datos: el cambio de nombre los pone
            t = self._huecos_jugador(t)
        t, tapados = self._tapar(t)
        if self.del_jugador and sustituir is not None:
            t = sustituir(t)
        elif self.prota is not None:
            t = self._nombres_fijo(t)
        t = self._tokens(self._destapar(t, tapados), self.prota)
        if self.prota is not None:
            t = genero.resolver(t, self.prota["genero"])
        elif self.narrada:
            t = genero.resolver(t, "h")
        return t

    def quien(self, q, sustituir=None):
        """Cómo se anuncia quien dice una frase: el nombre de su papel, el del protagonista o Narrador."""
        r = self.rol(q)
        if r == NARRADOR:
            return tr("Narrador")
        if r == PROTAGONISTA:
            if self.prota is not None:
                return self.prota.get("nombre", "")
            return self.texto(voces.PROTA, sustituir) if self.del_jugador else tr("Narrador")
        if r is not None:
            return self.papeles[r].get("nombre", r)
        return self.texto(q, sustituir)

    def para_forma(self, q, t):
        """Lo que mira la búsqueda de grabaciones (voces.forma): (quien, texto) con lo del reparto ya puesto y sus nombres
        tapados, para saber si la frase cambia con quien juega. None si no depende de quien juega: su grabación es una."""
        if not self.del_jugador:
            return None
        r = self.rol(q)
        quien = voces.PROTA if r == PROTAGONISTA else q
        if not isinstance(t, str):
            return quien, t
        t = self._marcas_papel(t)
        t = _TOKEN.sub(lambda mt: "\x00" if mt.group(1) in self.papeles else mt.group(0), self._huecos_jugador(t))
        return quien, self._tapar(t)[0]

    def voz_de(self, q):
        """La voz declarada para quien dice una frase, y su género: (voz, género), o (None, None)."""
        r = self.rol(q)
        p = self.prota if r == PROTAGONISTA else self.papeles.get(r) if r else None
        return (p.get("voz"), p["genero"]) if p else (None, None)


def de_partida(p, m, paso=None):
    """La escena de una misión para una partida."""
    return Escena(m, paso, p.j, getattr(p, "datos", None))


def dialogo(p, m, k, paso):
    """Las frases de un paso de diálogo tal como se leen [(quien, texto)] y sus grabaciones (None si no hay ninguna)."""
    frases, grabadas = _dialogo_base(p, m, k, paso)
    cambios = ugarte.cambios(p, m, k)
    if cambios:
        # Las grabaciones de serie se buscan por índice y dirían la versión de la otra vida.
        frases = [(q, cambios.get(i, t)) for i, (q, t) in enumerate(frases)]
        if grabadas:
            grabadas = [None if i in cambios else voz for i, voz in enumerate(grabadas)]
            if not any(grabadas):
                grabadas = None
    # Se intercala después de resolver las voces originales para que Pilar conserve la suya.
    if m.get("id") == "nc00" and k == 5 and len(frases) == 3 and paso["lineas"][1][0] == "Encarna":
        aviso = ugarte.aviso_encarna(p)
        if aviso:
            frases.insert(2, (frases[1][0], aviso))
            if grabadas:
                grabadas = [*grabadas[:2], None, *grabadas[2:]]
    return frases, grabadas


def _dialogo_base(p, m, k, paso):
    lineas = paso["lineas"]
    if not declara(m, paso):
        return [(p.txt(q), p.txt(tx)) for q, tx in lineas], (voces.de_dialogo(m["id"], k, lineas, p.j, p=p) if p.voces_activas() else None)
    e = de_partida(p, m, paso)
    return ([(e.quien(q, p.txt_jugador), e.texto(tx, p.txt_jugador)) for q, tx in lineas],
            voces.de_dialogo(m["id"], k, lineas, p.j, escena=e, p=p) if p.voces_activas() else None)


# ------------------------------------------------------------------ el comprobador
def _lineas(paso):
    for linea in paso.get("lineas") or []:
        if isinstance(linea, dict):
            yield linea.get("quien"), linea.get("texto")
        elif isinstance(linea, (list, tuple)) and len(linea) >= 2:
            yield linea[0], linea[1]


def _problemas_reparto(lista, datos, errores, avisos, donde):
    if lista is None:
        return
    if not isinstance(lista, list):
        errores.append(tr("{donde}: el reparto tiene que ser una lista de papeles.").format(donde=donde))
        return
    vistos = set()
    for n, x in enumerate(lista, 1):
        if not isinstance(x, dict):
            errores.append(tr("{donde}: el papel {n} del reparto no es una ficha entre llaves.").format(donde=donde, n=n))
            continue
        rol = x.get("rol")
        if not isinstance(rol, str) or not rol.strip():
            errores.append(tr("{donde}: el papel {n} del reparto no tiene identificador (rol).").format(donde=donde, n=n))
            continue
        cual = tr("{donde}, papel «{rol}»").format(donde=donde, rol=rol)
        if not _ID.match(rol):
            errores.append(tr("{cual}: el identificador solo puede llevar minúsculas sin acentos, números y guiones bajos.").format(cual=cual))
        if rol in RESERVADOS:
            errores.append(tr("{cual}: ese identificador está reservado; elige otro.").format(cual=cual))
        if rol in vistos:
            errores.append(tr("{cual}: hay dos papeles con el mismo identificador.").format(cual=cual))
        vistos.add(rol)
        for k in CAMPOS_TEXTO:
            if k in x and not isinstance(x[k], str):
                errores.append(tr("{cual}: «{k}» tiene que ser un texto.").format(cual=cual, k=k))
        if x.get("genero") not in (None, "") and x.get("genero") not in GENEROS:
            errores.append(tr("{cual}: el género tiene que ser h (le hablan en masculino) o m (en femenino).").format(cual=cual))
        tiene = isinstance(x.get("nombre"), str) and x["nombre"].strip()
        if not tiene and not (x.get("personaje") or x.get("persona")):
            errores.append(tr("{cual}: falta el nombre, o el personaje o la persona de los que sale.").format(cual=cual))
        elif not tiene and datos is not None and not _ficha(datos, x):
            errores.append(tr("{cual}: no existe el personaje o la persona de los que saca el nombre.").format(cual=cual))


def problemas(m, datos=None):
    """Lo que está mal en el reparto de una misión: (errores, avisos), en frases enteras. Vacío si no declara reparto.
    Vale con las frases como pares [quien, texto] (los datos) o como fichas {quien, texto} (el editor)."""
    errores, avisos = [], []
    if not isinstance(m, dict):
        return errores, avisos
    donde = tr("Misión «{id}»").format(id=m.get("id", tr("sin nombre")))
    _problemas_reparto(_primera(m, CLAVES_REPARTO), datos, errores, avisos, donde)
    for n, paso in enumerate(m.get("pasos") or [], 1):
        if not isinstance(paso, dict):
            continue
        aqui = tr("{donde}, paso {n}").format(donde=donde, n=n)
        _problemas_reparto(_primera(paso, CLAVES_REPARTO), datos, errores, avisos, aqui)
        if not declara(m, paso):
            continue
        e = Escena(m, paso, None, datos)
        pv = _primera(paso, CLAVES_PROTA) or _primera(m, CLAVES_PROTA)
        lugar = aqui if _primera(paso, CLAVES_PROTA) is not None else donde
        if pv is not None and (not isinstance(pv, str) or vista_de(pv) not in (JUGADOR, NARRADOR) and vista_de(pv) not in e.papeles):
            errores.append(tr("{donde}: el protagonista «{p}» no está en el reparto. Pon jugador, narrador o el rol de un papel.").format(donde=lugar, p=pv))
        elif e.prota is not None and not e.prota["genero_dicho"]:
            avisos.append(tr("{donde}: el protagonista «{p}» no dice su género; se le hablará en masculino.").format(donde=lugar, p=e.vista))
        if e.prota is not None and any(isinstance(t, str) and _ROCA.search(t) for t in [paso.get("texto")] + [t for _, t in _lineas(paso)]):
            avisos.append(tr("{donde}: dice Roca, el apellido del protagonista de serie, y la misión tiene el suyo, «{p}». El juego cambia Dani y "
                             "Dani Roca por {nombre}, pero no un Roca suelto, que se oiría tal cual: escribe {{apellido}}.").format(
                donde=aqui, p=e.vista, nombre=e.prota.get("nombre", "")))
        if paso.get("tipo") != "dialogo":
            continue
        for k, (q, t) in enumerate(_lineas(paso), 1):
            frase = tr("{donde}, frase {k}").format(donde=aqui, k=k)
            r = e.rol(q)
            if r is None and isinstance(q, str) and _ID.match(q.strip()):
                errores.append(tr("{frase}: la dice «{q}», que no está en el reparto.").format(frase=frase, q=q))
            if r == PROTAGONISTA and e.narrada:
                errores.append(tr("{frase}: la dice el protagonista, pero la escena la cuenta un narrador y no tiene protagonista.").format(frase=frase))
            for campo in (q, t):
                if not isinstance(campo, str):
                    continue
                for tok in _TOKEN.findall(campo):
                    if tok in e.papeles:
                        continue
                    if tok in TOKENS_PROTA:
                        if e.narrada:
                            errores.append(tr("{frase}: {{{t}}} es el protagonista, y una escena con narrador no tiene.").format(frase=frase, t=tok))
                        continue
                    errores.append(tr("{frase}: el hueco {{{t}}} no es ningún papel del reparto.").format(frase=frase, t=tok))
                for rol, _a, _b in _MARCA_PAPEL.findall(campo):
                    if rol not in e.papeles:
                        errores.append(tr("{frase}: la marca de género de «{rol}» no es de ningún papel del reparto.").format(frase=frase, rol=rol))
                if e.narrada and genero.marcas(_MARCA_PAPEL.sub("", campo)):
                    avisos.append(tr("{frase}: con narrador no hay protagonista; pon delante el papel de quien depende la marca de género, como [rol:o|a].").format(frase=frase))
    return list(dict.fromkeys(errores)), list(dict.fromkeys(avisos))
