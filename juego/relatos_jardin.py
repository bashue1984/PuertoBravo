"""Encuentros ficticios junto a los arroyos y al pozo de la comunidad musulmana.

Motivos del Corán: los ríos y los frutos (47:15), la generosidad y el perdón
(3:134), el sonido del fuego (67:7) y la esperanza en la misericordia (39:53).
"""
from .i18n import tr
from .menus import Opcion


def _arroyos(paso):
    if not paso:
        return [(tr("Seguir a Salma hasta el embarcadero del jardín"), "muelle", "agua_limpia",
                 tr("El agua golpea los escalones de piedra. Salma, la barquera, ata un cabo y te acerca una cesta. «La mujer que viene en la otra barca me daba de comer cuando yo no tenía ni para el pasaje. Hoy invito yo»."))]
    if paso == "muelle":
        return [(tr("Llenar la jarra en el arroyo"), "jarra", "agua_limpia",
                 tr("La jarra canta cada vez más agudo al llenarse. Una mujer en la orilla se ríe. «Conozco ese silbido. ¿Sigues usando mi jarra, Salma?»")),
                (tr("Recoger dátiles para la viajera"), "datiles", "hojas_rama",
                 tr("Apartas una hoja de palma. Los dátiles caen en la cesta. «Deja los más blandos para mí», pide una voz desde la barca. Salma reconoce a su amiga Nura."))]
    if paso in ("jarra", "datiles"):
        gesto = (tr("Nura sirve el agua en tres tazas.") if paso == "jarra"
                 else tr("Nura reparte los dátiles blandos entre los tres."))
        return [(tr("Recibir a Nura con un saludo de paz"), "paz", "plato_servido",
                 gesto + " " + tr("Nura responde a tu saludo. «La primera vez que Salma subió a mi barca venía de polizón. Ahora me ha traído hasta aquí». Junto al agua, las dos se cuentan los años que pasaron lejos.")),
                (tr("Acompañar a Salma en una oración de gratitud"), "gratitud", "pajaro",
                 gesto + " " + tr("Das gracias a Dios por el reencuentro. Entre el canto de los pájaros, Salma te ofrece el timón. «Hoy quiero sentarme al lado de Nura. ¿Nos llevas a dar una vuelta?» Tomas el timón y la barca se desliza bajo las ramas."))]
    return [(tr("Volver a navegar con Salma y Nura"), "muelle", "agua_limpia",
             tr("Salma te espera al pie de los escalones con la jarra y la cesta. A lo lejos, Nura llama desde la otra barca."))]


def _pozo(paso):
    if not paso:
        return [(tr("Acercarse al brocal con Idris"), "brocal", "fuego_propaga",
                 tr("Del pozo sube un bramido. Entre dos ráfagas oyes «¡Ladrón!». Idris, el antiguo aguador, se tapa los oídos. «Acusé a mi aprendiz de robar la recaudación. La encontré en mi bolsillo esa misma noche. Nunca lo dije en voz alta»."))]
    if paso == "brocal":
        return [(tr("Escuchar a Idris sin interrumpirlo"), "escucha", "viento_playa",
                 tr("Dejas que pase otra ráfaga. Idris habla muy despacio. «Se llamaba Sami. Dejé que perdiera el trabajo porque me avergonzaba reconocer mi error».")),
                (tr("Ofrecer a Idris una súplica por la misericordia de Dios"), "suplica", "estres_alivio",
                 tr("Idris asiente. Pides a Dios misericordia y valor para decir la verdad. «Sami», susurra Idris. «Hace años que no digo el nombre de mi aprendiz»."))]
    if paso in ("escucha", "suplica"):
        voz = (tr("Esta vez dejas que Idris hable primero.") if paso == "escucha"
               else tr("Al terminar la súplica, Idris se acerca al brocal."))
        return [(tr("Pedir a Idris que desmienta la acusación ante los demás"), "verdad", "viento_playa",
                 voz + " " + tr("«Sami era inocente. El dinero lo tenía yo». Uno a uno, los antiguos clientes repiten el nombre de Sami. Por primera vez el eco lo devuelve sin el insulto.")),
                (tr("Acompañar a Idris mientras prepara una disculpa"), "disculpa", "estres_alivio",
                 voz + " " + tr("«Sami, te acusé en falso y luego callé. Voy a hablar con cada persona a la que se lo conté». Idris te pide que lo acompañes hasta el primer puesto del mercado."))]
    return [(tr("Volver a escuchar a Idris junto al pozo"), "brocal", "fuego_propaga",
             tr("Vuelve el eco de aquella noche. Idris apoya las manos en el brocal y recuerda cómo encontró la recaudación."))]


def opciones(p, reino, zona, e, aplicar):
    """El menú valida la visita. Cada respuesta vale solo para el paso que se oyó."""
    if zona != "musulmana" or reino not in ("cielo", "infierno"):
        return []
    anterior = e.get("jardin", {}).get(reino)
    paso = anterior.get("paso") if anterior else None
    filas = _arroyos(paso) if reino == "cielo" else _pozo(paso)
    ayuda = tr("Relato de ficción en tres pasos. Puedes participar sin rezar. Tu elección queda guardada para la próxima visita.")

    def avanzar(destino, sonido, texto):
        if e.get("jardin", {}).get(reino) is not anterior:
            return ""
        e.setdefault("jardin", {})[reino] = {"paso": destino}
        p.son(sonido, cat="ambiente", vol=.32)
        return texto

    return [Opcion(nombre, aplicar(lambda d=d, s=s, t=t: avanzar(d, s, t)), ayuda=ayuda)
            for nombre, d, s, t in filas]
