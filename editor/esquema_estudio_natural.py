"""El catálogo de campo enlaza las escenas de fauna con las especies locales."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Temas de historia natural")
    esquemas["tema_natural"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Para una especie escribe fauna_ seguido del identificador de la especie local.")),
        dict(k="nombre", e=tr("Título de campo"), t="texto",
             ayuda=tr("En las tomas de fauna se usa el nombre de la especie.")),
        dict(k="detalle", e=tr("Descripción de la toma"), t="texto", req=True),
    ])
    secciones.append(("estudio_natural", titulo, "tema_natural"))
