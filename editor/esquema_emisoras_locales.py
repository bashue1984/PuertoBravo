"""Emisoras y franjas de atención pública configurables."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    def c(k, etiqueta, t="texto", **kw):
        return dict(k=k, e=tr(etiqueta), t=t, **kw)
    esquemas["emisora_local"] = dict(titulo=tr("Emisora de local"), resumen=lambda d: d.get("nombre", d.get("id", "")),
        campos=[c("id", "Identificador", req=True), c("nombre", "Nombre", req=True),
                c("lugar", "Local anfitrión", req=True), c("mapa", "Mapa", req=True),
                c("desde", "Hora inicial de emisión", "decimal", minimo=0, maximo=24),
                c("hasta", "Hora final de emisión", "decimal", minimo=0, maximo=24),
                c("atencion_desde", "Apertura pública si el local no tiene horario", "decimal", minimo=0, maximo=24),
                c("atencion_hasta", "Cierre público si el local no tiene horario", "decimal", minimo=0, maximo=24),
                c("cerrado", "Emitir solo fuera de la atención pública", "si_no"),
                c("musica", "Identificador de emisora musical", req=True), c("programa", "Descripción del programa", "largo")])
    if not any(k == "emisoras_locales" for k, _, _ in secciones):
        secciones.append(("emisoras_locales", tr("Emisoras de locales"), "emisora_local"))
