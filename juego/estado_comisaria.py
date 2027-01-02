"""Lo que se guarda de tus turnos dentro de la comisaría (turno_comisaria.py)."""
from .subsistemas import Estado


class EstadoTurnoComisaria(Estado):
    CAMPOS = (
        ("ultimo", "comisaria_ultimo", -1),       # el día del último turno dentro
        ("turnos", "comisaria_turnos", 0),        # cuántos llevas
        ("meritos", "comisaria_meritos", 0.0),    # lo que aún no llega a un punto para ascender; puede ser negativo
        ("vistos", "comisaria_vistos", []),       # los casos que ya te han salido en esta vuelta
        ("soplos", "comisaria_soplos", 0),        # avisos que te pagarán mejor
        ("rencores", "comisaria_rencores", 0),    # gente que te la guarda
        ("luego", "comisaria_luego", []),         # [{"dia", "texto"}]: cómo acabaron los casos, para contártelo
    )
