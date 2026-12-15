"""Fixed real-world-equivalent euro estimates for the optional conversion cheat.

Fictional models have no real market quotation. These are whole-vehicle,
new-equivalent reference values, deliberately independent of the ordinary
game economy, condition, ownership and scrapyard eligibility. See
data/docs/vehicle_reference_values.txt for dated benchmarks and estimates.
No network requests or live currency conversions occur during play.
"""

REFERENCE_DATE = "2026-11-28"
REFERENCE_EUROS = {
    "utilitario": 14500,
    "sedan": 30050,
    "coche_electrico": 30050,
    "autobus_electrico": 550000,
    "taxi_electrico": 35000,
    "furgoneta": 44000,
    "todoterreno": 60000,
    "deportivo": 80000,
    "lujo": 160000,
    "moto": 9000,
    "camion": 120000,
    "taxi": 35000,
    "patrulla": 55000,
    "descapotable": 38000,
    "pickup": 50000,
    "limusina": 150000,
    "autobus": 550000,
    "ambulancia": 150000,
    "bomberos": 500000,
    "quad": 10000,
    "cross": 10000,
    "tractor": 80000,
    "furgon_asalto": 200000,
    "blindado": 300000,
    "lancha": 20000,
    "moto_agua": 16900,
    "pesquero": 180000,
    "lancha_rapida": 110000,
    "velero": 200000,
    "yate": 1000000,
    "helicoptero": 590000,
    "avioneta": 530000,
    "bici": 500,
    "scooter": 3500,
    "buggy": 22200,
    "carreras": 100000,
    "monster": 250000,
    "caravana": 80000,
    "grua": 150000,
    "funebre": 100000,
    "heladero": 75000,
    "remolcador": 3000000,
    "catamaran": 600000,
    "helicoptero_noticias": 800000,
    "helicoptero_medico": 6000000,
    "helicoptero_policia": 1500000,
    "tren": 15000000,
    "tranvia": 4000000,
    "avion_pasajeros": 92000000,
}

# Unknown modded models still have a positive price in every vehicle class.
# A mod may supply its own positive finite valor_real_euros instead.
FALLBACK_EUROS = {"land": 35000, "water": 100000, "air": 590000}

