"""Los materiales de obra que lleva cada vehículo (constructor.py, menus_constructor.py, descarga_obra.py y carretera.py).

La carga va en el vehículo (v.carga_obra, con cuántas unidades de cada material, y v.carga_robada), y se guarda con su ficha
(realismo.averias_a_dict): se queda en él al aparcarlo, al meterlo en el garaje o al cambiar de localidad. Antes iba en la
partida, y en cualquier coche al que subías decía que llevabas ladrillos. La de una partida antigua pasa al primer vehículo de
carga que tengas al lado (heredar).

Lo que pesa cada material está en los datos (constructor.json, materiales_constructor, kg): con la carga se acelera menos
(vehiculos_mas.py) y las básculas de las carreteras la cuentan (carretera.py). Se descarga en la obra, se devuelve en un
almacén por parte de lo que vale o se deja en la calle."""
import math

from .i18n import tr

KG_SIN_DECIR = 30                  # lo que pesa una unidad de un material de un mod que no lo dice


def _n(x):
    try:
        return max(0, int(x))
    except (TypeError, ValueError):
        return 0


def parte_que_cabe(ya, pedido, hueco):
    """De un pedido, {material: unidades} de lo que entra en `hueco`: primero lo de `ya`, que es lo que pide la fase de ahora."""
    parte = {}
    for tope in (ya, pedido):
        for m, n in pedido.items():
            k = min(n - parte.get(m, 0), int(tope.get(m, 0)), hueco)
            if k > 0:
                parte[m] = parte.get(m, 0) + k
                hueco -= k
    return parte


def lleva(v):
    """{material: unidades} de ese vehículo; vacío si no lleva nada o no hay vehículo."""
    c = getattr(v, "carga_obra", None)
    return c if isinstance(c, dict) else {}


def unidades(v):
    return sum(lleva(v).values())


def poner(v, material, n, robado=False):
    c = v.carga_obra = lleva(v)
    c[material] = c.get(material, 0) + int(n)
    if robado:
        v.carga_robada = _n(getattr(v, "carga_robada", 0)) + int(n)


def vaciar(v):
    """Se queda sin carga. Devuelve ({material: unidades}, cuántas eran robadas)."""
    c, robadas = lleva(v), _n(getattr(v, "carga_robada", 0))
    v.carga_obra, v.carga_robada = {}, 0
    return c, robadas


def txt(v):
    return C.materiales_txt(lleva(v))


def kilos(v):
    c = lleva(v)
    if not c:
        return 0.0
    total = 0.0
    for m, n in c.items():
        try:
            kg = float((C.material(m) or {}).get("kg", KG_SIN_DECIR))
        except (TypeError, ValueError):
            kg = KG_SIN_DECIR
        total += n * (kg if math.isfinite(kg) and kg >= 0 else KG_SIN_DECIR)
    return total


def heredar(estado, v):
    """La carga de una partida antigua, que iba en la partida, pasa a este vehículo de carga."""
    vieja, robadas = estado.get("carga"), _n(estado.get("robado_carga"))
    if vieja:
        for m, n in (vieja.items() if isinstance(vieja, dict) else ()):
            if _n(n):
                poner(v, str(m), _n(n))
        v.carga_robada = _n(getattr(v, "carga_robada", 0)) + robadas
    estado["carga"], estado["robado_carga"] = {}, 0


def tope_kilos(modelo):
    """Los kilos de material que puede llevar ese modelo por la carretera sin ir con sobrepeso."""
    return next((C._num(x.get("carga"), 0) for x in C.CARGA if x.get("id") == (modelo or {}).get("id")), 0) * C.AJ("carga_kg_hueco")


def devolver_material(p):
    """En un almacén: lo cargado vuelve a la tienda por parte de lo que vale. Lo robado no lo quieren, y se queda en el vehículo."""
    v = C.vehiculo_carga(p)[0]
    todo, robadas = lleva(v), int(getattr(v, "carga_robada", 0) or 0)
    if not todo or robadas:
        p.app.son("error")
        p.decir(tr("Sin factura no te cogen nada: parte de lo que llevas no es tuyo.") if robadas else tr("No llevas nada que devolver."), True)
        return False
    dinero = int(round(C.coste_materiales(p, todo) * C.AJ("devolver_pct") / 100.0))
    vaciar(v)
    p.son("camion_descarga", cat="interfaz", vol=0.6)
    p.dar_dinero(dinero)
    p.decir(tr("Devuelves {m} y te dan {e}.").format(m=C.materiales_txt(todo), e=C.euros(dinero)), True)
    return True


def dejar_material(p, v):
    """Tirar lo cargado donde estás: el vehículo queda libre, pero se pierde, y a los vecinos no les gusta."""
    todo = vaciar(v)[0]
    if not todo:
        return ""
    p.son("camion_descarga", vol=0.6)
    p.cambiar_ciudadania(-C.AJ("dejar_ciudadania"))
    return tr("Dejas en la calle {m}. El vehículo queda vacío.").format(m=C.materiales_txt(todo))


# ------------------------------------------------------------------ con la ficha del vehículo que se guarda
def a_dict(v, d):
    c = {m: n for m, n in lleva(v).items() if n > 0}
    if c:
        d["materiales"] = c
        if _n(getattr(v, "carga_robada", 0)):
            d["materiales_robados"] = _n(v.carga_robada)
    return d


def de_dict(v, d):
    c = d.get("materiales")
    v.carga_obra = {str(m): _n(n) for m, n in c.items() if _n(n)} if isinstance(c, dict) else {}
    v.carga_robada = min(_n(d.get("materiales_robados")), unidades(v))


def vaciar_ficha(d):
    """Lo que no vuelve con un vehículo que ha explotado, aunque el seguro lo devuelva."""
    d.pop("materiales", None)
    d.pop("materiales_robados", None)


from . import constructor as C  # noqa: E402  al final: constructor.py importa este módulo en su cabecera
