"""Repostar en tu propia gasolinera: pagas lo que te cuesta a ti el combustible, no lo que cobras a los clientes.

Vale en la que compraste, en la que construiste y en un local tomado que llevas tú. Opción «Repostar a precio de coste en
tu gasolinera» (gasolinera_coste). Los números, en negocios_ampliar.json (ajuste_gasolinera_propia)."""
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("ajuste_gasolinera_propia", {"litro_pct": 60, "kwh_pct": 60, "bidon_pct": 60})


def es_tuya(p, l):
    e = (p.j.locales or {}).get(l.id)
    return l.id in p.j.propiedades or (isinstance(e, dict) and e.get("modo") == "propio")


def factor(p, l, que):
    """Por cuánto se multiplica el precio en esta gasolinera: 1 si no es tuya. `que`: litro, kwh o bidon."""
    if p.en_servidor or not p.cfg["gasolinera_coste"] or not es_tuya(p, l):
        return 1.0
    return min(100.0, AJ(que + "_pct")) / 100.0


def opciones(si_no, lista_p, D):
    return [si_no("gasolinera_coste", tr("Repostar a precio de coste en tu gasolinera"),
                  tr("En una gasolinera que sea tuya, el combustible, la carga eléctrica y los bidones te salen por lo que te cuestan a ti, más baratos que a los clientes. "
                     "Con no, pagas lo mismo que cualquiera."))]
