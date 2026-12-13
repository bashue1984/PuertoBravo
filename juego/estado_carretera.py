"""Lo que carretera.py y parque_rampas.py guardan del protagonista, en j.carretera: el encargo de carga en curso, las
cuentas del camionero y el récord del parque de rampas."""
from .subsistemas import Estado


class EstadoCarretera(Estado):
    CAMPOS = (("encargo", "cr_encargo", {}),         # {"carga", "nombre", "tipo", "ton", "destino", "mapa", "paga", "estado", "desde", "plazo", "empresa", "sobrepeso", "saltadas", "pesado"}
              ("entregas", "cr_entregas", 0),        # encargos entregados desde siempre
              ("ganado", "cr_ganado", 0),            # lo cobrado por ellos
              ("km", "cr_km", 0.0),                  # kilómetros conducidos por carretera
              ("record_rampas", "cr_record_rampas", 0))   # el récord de saltos limpios en una tanda del parque de rampas
