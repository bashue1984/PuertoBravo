"""Mapas y valores de la expedición de Meridiano."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Estación Meridiano, 2186")
    esquemas["orbitas"] = dict(titulo=titulo, resumen=lambda d: d.get("nombre", ""), campos=[
        dict(k="id", e=tr("Identificador"), t="opcion", req=True,
             ops=[("aduana", tr("Aduana del asteroide")), ("remolcador", tr("Remolcador Sol de Sal")),
                  ("refugio", tr("Refugio de cristal")), ("puerto", tr("Puerto Eclipse"))]),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="filas", e=tr("Mapa"), t="textos", req=True),
        dict(k="paradas", e=tr("Paradas"), t="textos", req=True),
        dict(k="tripulante", e=tr("Tripulante de guardia"), t="texto"),
        dict(k="codigo", e=tr("Código del laboratorio"), t="texto"),
        dict(k="enemigos", e=tr("Patrulla"), t="opcion", req=True,
             ops=[(0, tr("Nadie")), (1, tr("Corsario humano")), (2, tr("Corsario de la Flota Sable")), (3, tr("Ambos"))]),
    ])
    secciones.append(("orbitas", titulo, "orbitas"))
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True)]
    for k, nombre in (("salud", tr("Salud del enemigo")), ("dano", tr("Daño del enemigo")),
                      ("alcance", tr("Alcance del radar")), ("ataque", tr("Daño del emisor")),
                      ("distancia", tr("Alcance del emisor")), ("precio", tr("Precio del lote")),
                      ("confianza", tr("Confianza alienígena"))):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=10000, req=True))
    esquemas["equipo_orbital"] = dict(titulo=tr("Equipo de la expedición"), resumen=lambda d: d.get("id", ""), campos=campos)
    secciones.append(("equipo_orbital", tr("Equipo de la expedición"), "equipo_orbital"))
