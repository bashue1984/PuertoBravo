"""Lo que suenos_noche.py guarda del protagonista, en j.suenos_noche: qué ha soñado y cuándo, y su diario de sueños.

Es lo único de un sueño que queda en la partida de verdad (con sus claves sno_*): lo soñado no cuenta para nada más."""
from .subsistemas import Estado


class EstadoSuenosNoche(Estado):
    CAMPOS = (("vistos", "sno_vistos", {}),         # {id del sueño: último día en que se soñó}: no se repite en unos días
              ("noches", "sno_noches", 0),          # cuántas noches has soñado algo
              ("ultima", "sno_ultima", -1),         # el último día en que soñaste: un sueño por noche como mucho
              ("diario", "sno_diario", []))         # [{"dia", "id", "nombre", "tono", "final", "texto"}], de lo más viejo a lo último
