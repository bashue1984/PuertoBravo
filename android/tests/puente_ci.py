"""Carga las dos modalidades con los ficheros exactos preparados por Gradle."""
from pathlib import Path
import json
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base / "generated/python"), str(base / "app/src/main/python")]
import puente

with tempfile.TemporaryDirectory() as carpeta:
    for modo in ("paseo", "original", "paseo"):
        info = json.loads(puente.accion(modo, "inicio", carpeta))
        assert info["titulo"] and info["opciones"] and info["texto"], info
        print(modo, info["titulo"], len(info["opciones"]), "actions")
    assert "juego" in sys.modules and "paseo_pb" in sys.modules
    from juego import guardias_prision, custodia_prision, pactos_penal, hablar_vehiculos, servicios_calle
    from juego.i18n import tr
    assert tr("Autobús a La Gaviota") == "Bus to La Gaviota"
    assert tr("Forzar la cerradura") == "Force the lock"
    assert tr("Reintentar el favor. {favor}") == "Retry the favour. {favor}"
    assert tr("Baños") == "Toilets"
    assert tr("Comer con {nombre}") == "Eat with {nombre}"
    assert tr("Pasar tiempo con {nombre}") == "Spend time with {nombre}"
    assert tr("Confianza del guardia, {n} de 100.") == "Guard trust, {n} out of 100."
    assert tr("Hablar con {n}, asiento {puesto}") == "Talk to {n}, seat {puesto}"
    from juego import calle_ausencia, mejoras_automaticas, viajeros_peatones, turnos_peatones
    assert tr("Aplazada: {texto}") == "Postponed: {texto}"
    assert tr("Puntos del interior") == "Indoor landmarks"
    assert "Realistic Life" in calle_ausencia.opciones(lambda *args: args)[0][3]
    assert tr("Los enemigos entran detrás de ti") == "Enemies enter after you"
    print("English prison, bus, street, indoor and mission controls available")
    assert Path(sys.modules["juego"].__file__).resolve().is_relative_to(base / "generated/python")
