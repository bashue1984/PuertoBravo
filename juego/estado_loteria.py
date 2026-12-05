"""Lo que la lotería guarda del jugador, en j.loteria (issue 102, 1.8.5: antes eran cuatro atributos sueltos de Jugador).

En la partida guardada sigue con las claves de siempre (boletos, lot_bote, lot_ultimo y lot_botes), así que las partidas
y los personajes de los servidores se leen igual con cualquier versión."""
from .subsistemas import Estado


class EstadoLoteria(Estado):
    CAMPOS = (("boletos", "boletos", []),            # [{"n": "04712", "sorteo": día, "donde": lugar}]
              ("bote", "lot_bote", 20000),           # el bote del próximo sorteo
              ("ultimo", "lot_ultimo", -1),          # último sorteo celebrado; -1, todavía sin poner en hora
              ("botes", "lot_botes", {}))            # el bote que había en cada sorteo reciente, para pagar a quien lo acierte
