"""Lo que guardan del protagonista los oficios que se trabajan de oído (oficios_oido.py) y la empresa propia de un oficio
(empresa_oficio.py), cada uno en su Estado (juego/subsistemas.py)."""
from .subsistemas import Estado


class EstadoOficiosOido(Estado):
    """j.oficios_oido (oficios_oido.py): cómo te va en cada oficio, las bajas y las cerraduras que has cambiado en tus casas."""
    CAMPOS = (("oficios", "oo_oficios", {}),              # {oficio: {"jornadas", "bien", "categoria", "ultima", "desde", "nota"}}
              ("baja", "oo_baja", -1),                    # el día hasta el que estás de baja por un accidente
              ("suspendido", "oo_suspendido", {}),        # {oficio: el día hasta el que no te dejan trabajar}
              ("cerraduras", "oo_cerraduras", {}))        # {casa: el día hasta el que la cerradura nueva la protege}


class EstadoEmpresaOficio(Estado):
    """j.empresa_oficio (empresa_oficio.py): tu empresa de un oficio, sus encargos y su gente."""
    CAMPOS = (("empresas", "eo_empresas", {}),)           # {oficio: {"nombre", "rep", "empleados", "encargos", "hechos", "fallidos", "ganado"}}
