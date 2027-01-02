"""Nombres del prólogo. Nunca son claves de personas, cuerpos, parentescos ni plazas."""
from . import gente, nucleo_estado as NE
from .i18n import tr


FAMILIA = {"madre": ("Isabel", ""), "padre": ("Diego", ""), "tutora": ("Lucía", "Serrano")}
AMISTAD = {"nombre": "Clara", "apellido": "Molina", "genero": "m"}


def identificar(p, m, actor, genero):
    """Fija el nombre al ingresar, con independencia de la clase de plaza."""
    m["alta_infancia"] = True
    d = p.j.infancia.datos
    nombre = m.get("nombre")
    f = getattr(actor, "ficha", None) or {}
    if NE.anonimo(nombre) or nombre == tr("Una persona"):
        if f.get("nombre") and not NE.anonimo(f["nombre"]):
            m["nombre"] = f["nombre"]
        else:
            i = d.get("anonimos_nucleo", 0)
            d["anonimos_nucleo"] = i + 1
            lista = d.get("nombres_reservados", [])
            if i < len(lista) and lista[i]:
                m["nombre"] = lista[i]
            else:
                nombres = sorted(gente.nombres("m" if genero == "m" else "h"))
                apellidos = sorted(gente.lista("apellidos"))
                m["nombre"] = nombres[i % len(nombres)] + " " + apellidos[(i // len(nombres)) % len(apellidos)]
        if actor is not None:
            actor.nombre = m["nombre"]
            if isinstance(getattr(actor, "ficha", None), dict):
                actor.ficha["nombre"] = m["nombre"]


def disponible(s):
    return (s.p.app.partida is s.p and s.p.j is s.j and s.datos.get("fase") == "infancia"
            and s.edad < 1 and not s.avanzando and NE.local(s.p))


def fichas(s):
    """El nombre de la amistad se puede elegir sin crear su ficha social antes de conocerla."""
    p = s.p
    familia = (p.j.ciclo_vida or {}).get("familia", {})
    conocidos = set()
    for k in s.datos.get("familia_ids", ()):
        r = familia.get(k)
        if not isinstance(r, dict):
            continue
        rol = next((d["nombre"] for d in p.datos["infancia_familia"] if d["id"] == r["parentesco"]), "")
        conocidos.add(k)
        yield k, tr(rol), r
    amistad = p.sis.amistad_infancia.registro_actual()
    if amistad or not s.datos.get("amistad_persona"):
        k = amistad["id"] if amistad else "amistad"
        conocidos.add(k)
        yield k, tr("Amistad de la infancia"), amistad or s.datos.get("nombre_amistad", AMISTAD)
    for k, r in NE.miembros(p).items():
        if r.get("alta_infancia") and k not in conocidos and not r.get("plaza_historia") and not r.get("plaza_fija"):
            yield k, tr("Miembro del núcleo"), r


def cambiar(s, clave, campo, texto):
    if not disponible(s) or not texto or campo not in ("nombre", "apellido"):
        return False
    r = next((f for k, _, f in fichas(s) if k == clave), None)
    if r is None:
        return False
    if clave == "amistad":
        r = s.datos.setdefault("nombre_amistad", dict(AMISTAD))
    r[campo] = texto
    nombre = (r["nombre"] + " " + r.get("apellido", "")).strip()
    if s.datos.get("guardian_id") == clave:
        s.datos["guardian"] = nombre
    m = NE.miembros(s.p).get(clave)
    if m is not None:
        m["nombre"] = nombre
        m["nombre_elegido"] = True
    for q in s.p.personas:
        if NE.identidad(s.p, q) == clave:
            q.nombre = r["nombre"]
            if isinstance(getattr(q, "ficha", None), dict):
                q.ficha[campo] = texto
    return True
