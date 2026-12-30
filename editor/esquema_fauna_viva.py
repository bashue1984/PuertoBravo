"""Fichas de capturas, alimentación y cuidados."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Fauna silvestre y capturas")
    grupos = [("agua", tr("Agua")), ("tierra", tr("Tierra")), ("aire", tr("Aire")), ("reptil", tr("Reptil")),
              ("insecto", tr("Insecto")), ("roedor", tr("Roedor")), ("gusano", tr("Gusano")), ("planta", tr("Planta"))]
    ambientes = [("local", tr("Especie del entorno")), ("suelo", tr("Suelo")), ("cielo", tr("Cielo")),
                 ("mar", tr("Sobre el mar")), ("casa", tr("Edificio"))]
    esquemas["fauna_viva"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="grupo", e=tr("Grupo"), t="opcion", ops=grupos, req=True),
        dict(k="ambiente", e=tr("Entorno"), t="opcion", ops=ambientes, req=True),
        dict(k="cupo", e=tr("Población máxima"), t="entero", minimo=0, maximo=10000, req=True),
        dict(k="desde", e=tr("Primera época"), t="entero", minimo=-250000000, maximo=3000, req=True),
        dict(k="hasta", e=tr("Última época"), t="entero", minimo=-250000000, maximo=3000, req=True),
        dict(k="presas", e=tr("Presas por identificador"), t="textos"),
        dict(k="raciones", e=tr("Raciones por ejemplar"), t="entero", minimo=0, maximo=100, req=True),
        dict(k="precio", e=tr("Precio por ración"), t="entero", minimo=1, maximo=10000, req=True),
        dict(k="adoptable", e=tr("Se puede adoptar"), t="si_no"),
    ])
    secciones.append(("fauna_viva", titulo, "fauna_viva"))
