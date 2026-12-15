"""Propietarios y compras físicas: un cuerpo y un coche por ruta."""
from juego.i18n import tr


def aplicar(esquemas, c, secciones):
    esquemas["rutina_vehiculo"] = {
        "titulo": tr("Ruta de compra con coche"), "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [
            c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
            c("activo", tr("Activado"), "si_no", defecto=True),
            c("mapa", tr("Mapa exterior"), "ref", ref="mapa", req=True),
            c("lugar", tr("Lugar exterior"), "ref", ref="lugar", req=True),
            c("modelo", tr("Modelo"), "ref", ref="modelo", req=True),
            c("radio_aparicion", tr("Radio para activar la presencia"), "decimal", minimo=20, maximo=1000, req=True),
            c("distancia_origen", tr("Distancia inicial al comercio"), "decimal", minimo=40, maximo=500, req=True),
            c("dinero_inicial", tr("Dinero inicial del propietario"), "entero", minimo=0, maximo=10000, req=True),
            c("hambre_inicial", tr("Hambre inicial del propietario"), "decimal", minimo=0, maximo=100, req=True),
            c("pausa_minutos", tr("Espera mínima entre compras, en minutos del mundo"), "decimal", minimo=1, maximo=1440, req=True),
        ],
    }
    if not any(k == "rutinas_vehiculos" for k, _, _ in secciones):
        secciones.append(("rutinas_vehiculos", tr("Rutinas de propietarios de vehículos"), "rutina_vehiculo"))
