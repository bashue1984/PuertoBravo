"""Formularios de las sedes, encuentros y platos del barrio."""
from juego.i18n import tr
from .esquema_infancia import c


def aplicar(esquemas, secciones):
    def anadir(clave, titulo, campos):
        esquemas[clave] = dict(titulo=titulo, resumen=lambda d: d.get("nombre", d.get("id", "")),
                              campos=[c("id", tr("Identificador"), req=True),
                                      c("nombre", tr("Nombre"), req=True)] + campos)
        secciones.append((clave, titulo, clave))

    anadir("comunidades", tr("Comunidades del barrio"), [
        c("presente", tr("Lugar actual"), req=True), c("pasado", tr("Lugar de 1929"), req=True),
        c("actividad", tr("Actividad diaria"), req=True), c("texto", tr("Relato de la actividad"), "largo", req=True),
        c("fiesta", tr("Encuentro festivo"), req=True), c("celebracion", tr("Relato de la fiesta"), "largo", req=True),
        c("lectura", tr("Título de la lectura"), req=True),
        c("dia", tr("Primer día de fiesta"), "entero", minimo=1, maximo=365, req=True),
        c("cada", tr("Días entre fiestas"), "entero", minimo=1, maximo=365, req=True),
        c("minutos", tr("Minutos de actividad"), "entero", minimo=1, maximo=365, req=True),
        c("minutos_fiesta", tr("Minutos de celebración"), "entero", minimo=1, maximo=365, req=True),
        c("animo", tr("Mejora del ánimo"), "entero", minimo=1, maximo=10, req=True)])
    anadir("sedes_comunitarias", tr("Sedes del barrio"), [
        c("mapa", tr("Identificador de la localidad"), req=True), c("desc", tr("Descripción"), "largo", req=True),
        c("x", tr("Coordenada este"), "decimal", minimo=0, req=True),
        c("y", tr("Coordenada norte"), "decimal", minimo=0, req=True)])
    anadir("platos_comunitarios", tr("Platos de la mesa comunitaria"), [
        c("desc", tr("Ingredientes y preparación"), "largo", req=True),
        c("precio", tr("Precio"), "entero", minimo=1, maximo=10000, req=True),
        c("hambre", tr("Hambre que quita"), "entero", minimo=1, maximo=100, req=True),
        c("sed", tr("Sed que quita"), "entero", minimo=0, maximo=100, req=True),
        c("salud", tr("Salud que recupera"), "entero", minimo=0, maximo=100, req=True)])
