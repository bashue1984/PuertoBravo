"""Nombres y efectos de las habilidades básicas, sin cargar acciones."""
from .i18n import tr


HABILIDADES = {
    "conduccion": (tr("Conducción"), tr("Cada nivel sube un uno por ciento la velocidad máxima y reduce los daños de tu vehículo.")),
    "punteria": (tr("Puntería"), tr("Cada nivel sube tu probabilidad de acertar.")),
    "resistencia": (tr("Resistencia"), tr("Cada nivel te hace correr más y recibir menos daño.")),
    "pesca": (tr("Pesca"), tr("Cada nivel hace que piquen antes y que tus capturas valgan más.")),
}
