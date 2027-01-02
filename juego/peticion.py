"""Una petición compartida por los menús de familia, trabajo y teléfono."""
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class Peticion:
    """Algo que espera respuesta. Con `abrir`, ya tiene su menú para contestar; si no, lo que haya de aceptar, rechazar e ir:
    cada uno, (texto, función que devuelve lo que se dice, ayuda)."""
    clave: str
    texto: str
    ayuda: str = ""
    abrir: Optional[Callable] = None
    aceptar: Optional[tuple] = None
    rechazar: Optional[tuple] = None
    ir: Optional[tuple] = None
