"""Relatos de ficción para la terraza, el puente, el estanque y la campana."""
from typing import NamedTuple

from .i18n import tr
from .menus import Opcion


class Paso(NamedTuple):
    nombre: str
    relato: str
    sonido: str


def _encuentro(reino, zona):
    if reino == "cielo" and zona == "hindu":
        return (
            Paso(tr("Hablar con Kavita, la tejedora de guirnaldas"),
                 tr("Kavita te pone en las manos una guirnalda de jazmín. Una flor se deshace. «Hasta la alegría de Svarga pasa. Llega una barca y solo nos queda esta guirnalda. ¿Cómo les damos la bienvenida?»"), "olas_casco"),
            (
                Paso(tr("Desatar el hilo y repartir las flores"),
                     tr("Cada viajero recibe una flor. La última se deshace en la palma de un anciano. Se lleva la mano a la nariz y sonríe. «El perfume sigue aquí»."), "paso_hierba0"),
                Paso(tr("Colgar la guirnalda sobre el embarcadero"),
                     tr("La brisa lleva el jazmín hasta la barca. Oyes que alguien pregunta quién adornó el embarcadero. Kavita te pasa un nuevo ovillo y seguís trabajando sin dar vuestros nombres."), "viento_playa"),
            ),
            Paso(tr("Practicar el servicio desinteresado con Kavita"),
                 tr("Preparas una cesta de flores para quien haga el próximo turno. La dejas junto al telar sin esperar a que te den las gracias."), "paso_hierba1"),
        )
    if reino == "infierno" and zona == "hindu":
        return (
            Paso(tr("Escuchar a Arun, el carpintero del puente"),
                 tr("Arun te hace escuchar dos golpes en la madera de Naraka. «El primero es mi martillo. El segundo es el bastón de alguien a quien cobré por arreglar un tablón que nunca cambié». Se acercan los pasos. El tablón cruje."), "paso_muelle0"),
            (
                Paso(tr("Avisar del peligro y ofrecer otro camino"),
                     tr("La viajera te pide que le indiques el desvío. Al fin está a salvo. Arun corre a devolverle lo cobrado y vuelve a medir el hueco en silencio."), "paso_muelle1"),
                Paso(tr("Sostener la tabla nueva mientras Arun la fija"),
                     tr("El bastón tantea la tabla firme. Arun pide perdón. La viajera cruza sin contestar. «No me debe una respuesta», dice él, y va a revisar el siguiente tramo."), "paso_muelle0"),
            ),
            Paso(tr("Practicar una reparación anónima con Arun"),
                 tr("Junto al río descubrís una cuerda suelta. La atáis para que nadie pierda el equilibrio en la niebla. El puente queda abierto para quien venga después."), "agua_limpia"),
        )
    if reino == "cielo" and zona == "budista":
        return (
            Paso(tr("Sentarte junto al estanque con Mali"),
                 tr("Mali deja caer un pétalo de loto en un cuenco. «¿Has oído el agua? En este cielo de los devas a veces deseo que una sola nota dure para siempre». Una segunda gota cae a lo lejos."), "agua_limpia"),
            (
                Paso(tr("Seguir la onda hasta que se apague"),
                     tr("La onda roza el borde y se desvanece. En el silencio distingues el vuelo de un pájaro. «Si me hubiera aferrado a la primera nota, me habría perdido esta», murmura Mali."), "pajaro"),
                Paso(tr("Pasar el cuenco a quien acaba de llegar"),
                     tr("Un viajero hace girar el cuenco. El agua suena distinta en sus manos. Mali ríe. «Hasta el cielo cambia mientras lo compartimos»."), "agua_limpia"),
            ),
            Paso(tr("Meditar con Mali sobre el cambio"),
                 tr("Escuchas cómo nace y se apaga un sonido del jardín. Si tu atención se va, vuelves a escuchar. Mali deja que el último silencio dure cuanto quieras."), "pajaro"),
        )
    if reino == "infierno" and zona == "budista":
        return (
            Paso(tr("Acercarte a la campana con Tenzin"),
                 tr("Tenzin apoya una mano en la campana. Dos voces se devuelven la misma ofensa. Con cada réplica, el bronce retumba. «Aquí una discusión puede parecer eterna. ¿A quién escuchamos primero?»"), "campanadas"),
            (
                Paso(tr("Acompañar a quien intenta alejarse"),
                     tr("Os alejáis unos pasos. La voz que temblaba consigue decir «necesito espacio». Tenzin se queda junto a la campana para que nadie os siga."), "paso_arena0"),
                Paso(tr("Pedir a quien grita que haga una pausa"),
                     tr("«Me daba miedo quedarme a solas», admite la voz. Tenzin se sienta cerca. El eco cesa y la otra persona puede marcharse en paz."), "paso_arena1"),
            ),
            Paso(tr("Practicar la benevolencia, metta, con Tenzin"),
                 tr("Deseas seguridad para ti y para las dos personas que discutían. Tenzin señala un camino tranquilo. Puedes desearles el bien y mantener la distancia."), "estres_alivio"),
        )


def opciones(p, reino, zona, e, aplicar):
    """La elección y la práctica se recuerdan por lugar, sin repetir premios ni cambiar creencias."""
    encuentro = _encuentro(reino, zona)
    if not encuentro:
        return []
    saludo, respuestas, practica = encuentro
    clave = reino + "_" + zona
    datos = e.get("oriente", {}).get(clave, {})
    fase = datos.get("fase", 0)

    def opcion(paso, cambio=None, nombre=None):
        def realizar():
            # Una respuesta guardada antes de elegir no puede sustituir la decisión.
            actual = e.get("oriente", {}).get(clave, {})
            if actual.get("fase", 0) != fase:
                return ""
            if cambio:
                e.setdefault("oriente", {}).setdefault(clave, {}).update(cambio)
            p.son(paso.sonido, cat="ambiente", vol=.35)
            return paso.relato
        if not cambio:
            pista = tr("Repite la escena sin cambiar tu elección.")
        elif "eleccion" in cambio:
            pista = tr("Elige cómo ayudar. Tu decisión se recuerda en este lugar.")
        elif "practica" in cambio:
            pista = tr("Puedes practicar ahora, dejarlo para otro día o repetirlo cuando quieras.")
        else:
            pista = tr("Conoce a tu guía y escucha su propuesta. Podrás decidir cómo responder.")
        return Opcion(nombre or paso.nombre, aplicar(realizar), ayuda=pista)

    if not fase:
        return [opcion(saludo, {"fase": 1})]
    if fase == 1:
        return [opcion(saludo, nombre=tr("Repetir la invitación del guía")),
                *[opcion(paso, {"fase": 2, "eleccion": i}) for i, paso in enumerate(respuestas)]]
    elegida = respuestas[1 if datos.get("eleccion") == 1 else 0]
    nombre = (tr("Repetir la práctica. {nombre}").format(nombre=practica.nombre) if datos.get("practica") else practica.nombre)
    return [opcion(elegida, nombre=tr("Recordar tu elección. {nombre}").format(nombre=elegida.nombre)),
            opcion(practica, {"practica": True}, nombre)]
