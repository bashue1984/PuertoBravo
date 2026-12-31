"""Encuentros ficticios en el atrio, el umbral y los patios judíos."""
from .i18n import tr
from .menus import Opcion


def _historia(reino, zona):
    # Apertura, dos respuestas posibles, desenlace de cada respuesta.
    if reino == "cielo" and zona == "cristiana":
        return (
            (tr("Hablar con Inés junto a las lámparas"), "campanas_misa",
             tr("Inés, la panadera, cuenta las sillas. «Me falta una. La visita que esperaba ha traído al hombre que le pidió pan en la puerta. ¿Dónde los sentamos?»")),
            (tr("Ceder al recién llegado tu sitio junto a Inés"), "paso_npc",
             tr("El hombre te oye apartarte. «Soy Simón. Espera, esa silla tan larga era un banco en el taller de mi padre. ¿Me ayudas a moverlo?»")),
            (tr("Llevar dos platos al umbral y cenar allí"), "plato_servido",
             tr("«Soy Simón. Me quedaría aquí», dice el visitante. «Cuando llega alguien tarde siempre da vergüenza entrar a solas». Inés te acerca una lámpara.")),
            (tr("Acercar el banco a la mesa y compartir el pan"), "plato_servido",
             tr("El banco cruje bajo los tres. Inés le pasa el pan a Simón. «Al oír a Cristo hablar del banquete, siempre me preguntaba dónde me sentaría. No pensé que nos tocaría hacer sitio».")),
            (tr("Alzar la lámpara para quienes aún están de camino"), "paso_npc",
             tr("Llegan más pasos. La cena se alarga hasta el patio, plato a plato. «Eso me gusta del banquete del que habló Jesús», dice Inés. «Aquí nadie debe una invitación a cambio».")),
        )
    if reino == "infierno" and zona == "cristiana":
        return (
            (tr("Hacer la vigilia con Tomás ante la puerta cerrada"), "paso_npc",
             tr("Tomás te hace una seña. Al otro lado de la puerta, Elías susurra: «Yo eché el cerrojo. Cada vez que oigo sus platos recuerdo al vecino que dejé pasar hambre».")),
            (tr("Preguntar a Elías cómo se llamaba su vecino"), "plato_servido",
             tr("«Gabriel. Cuando llamaba, yo hacía ruido con los platos para fingir que no lo oía». De golpe ya no suena nada. Tomás espera contigo.")),
            (tr("Sentarte en silencio al pie de la puerta"), "paso_npc",
             tr("Tras un rato oyes el roce de una silla. Elías se sienta a tu lado, con la madera entre los dos. «¿Te quedarás si me cuesta hablar?»")),
            (tr("Escuchar lo que Elías quiere decirle a Gabriel"), "puerta_iglesia",
             tr("«Gabriel, te oí todas las noches». Elías descorre el cerrojo. Tomás deja que termine la frase sin ofrecerle el perdón que solo Gabriel puede darle.")),
            (tr("Prometerle otra hora de compañía"), "campanas_misa",
             tr("Suena la hora. «Pensaba que apartarme de todos me libraría de la vergüenza», dice Elías. Desliza una nota bajo la puerta. Es la primera carta que escribe a su vecino.")),
        )
    if reino == "cielo" and zona == "judia":
        return (
            (tr("Estudiar con Yael bajo los olivos"), "hojas_rama",
             tr("Yael te invita a estudiar en pareja. «En Pirkei Avot, el rabí Yaakov compara esta vida con la antesala del mundo venidero. Si ya cruzamos la puerta, ¿para qué seguimos aprendiendo?»")),
            (tr("Preguntarle si el jardín es Gan Eden"), "hojas_rama",
             tr("«Para mi abuelo lo era. Mi tía siempre preguntaba quién regaba los olivos. Cuando discutían, yo era quien traía el agua». Yael te ofrece el asa de una jarra.")),
            (tr("Preguntarle quién sigue en la antesala"), "paso_npc",
             tr("Yael escucha unas pisadas que se detienen en el umbral. «Mi hermano, quizá. Nunca ha entrado en una casa de estudio. ¿Con qué pregunta lo recibirías?»")),
            (tr("Regar el olivo más joven y devolverle la pregunta"), "agua_limpia",
             tr("El agua se filtra entre las raíces. «Quizá seguimos aprendiendo para notar cuándo tiene sed un árbol», dice Yael. Desde el otro lado del patio su tía pide la palabra.")),
            (tr("Invitarle a preguntar qué hay al otro lado"), "pasar_pagina",
             tr("«¿De qué lado hablamos?», contesta él. Yael ríe y vuelve a la primera página. Esta vez hay tres voces en el estudio.")),
        )
    if reino == "infierno" and zona == "judia":
        return (
            (tr("Abrir con Noa el libro de los nombres borrados"), "pasar_pagina",
             tr("Noa, la encuadernadora, encuentra una raspadura. «En esta historia de Guehinom, Ezra se atribuyó el trabajo de Miriam. Quiere hacer teshuvá. ¿Cómo puede empezar a reparar el daño?»")),
            (tr("Buscar en el margen la firma de Miriam"), "pasar_pagina",
             tr("Bajo el hilo del lomo asoma una M. Noa lee una nota de Miriam. «En todas las copias falta mi nombre». Ezra cuenta las copias en voz baja. Son doce.")),
            (tr("Pedir a Ezra que escuche primero a Miriam"), "paso_npc",
             tr("Miriam decide hablar desde el umbral. «Me quitaron el jornal y tuve que vender mis herramientas». Ezra baja el libro. Noa espera a que Miriam termine.")),
            (tr("Ayudar a Ezra a corregir las doce copias"), "pasar_pagina",
             tr("Noa abre el último ejemplar. «Miriam, autora». Ezra firma debajo la rectificación. Cuando llega otra persona a estudiar, pide la obra por el nombre de Miriam.")),
            (tr("Acompañar a Ezra a devolver el jornal"), "puerta_entrar",
             tr("Miriam recoge lo que se le debía. «Hoy estoy dispuesta a recoger mi dinero. Mañana decidiré si hablamos». Noa asiente. Ezra guarda su discurso y respeta el plazo.")),
        )
    return ()


def opciones(p, reino, zona, e, aplicar):
    historia = _historia(reino, zona)
    if not historia:
        return []
    clave = reino + ":" + zona
    fase = e.get("patio", {}).get(clave, 0)

    def opcion(indice, siguiente, titulo=None):
        texto, sonido, narracion = historia[indice]

        def actuar():
            if e.get("patio", {}).get(clave, 0) != fase:
                return tr("Esta conversación ya ha avanzado.")
            e.setdefault("patio", {})[clave] = siguiente
            p.son(sonido, cat="interfaz", vol=0.5)
            return narracion

        return Opcion(titulo or texto, aplicar(actuar), ayuda=tr("Puedes volver más tarde y seguir el relato donde lo dejaste. Tus respuestas no cambian tu karma."))

    if fase == 1:
        return [opcion(1, 2), opcion(2, 3)]
    if fase in (2, 3):
        return [opcion(fase + 1, fase + 2)]
    if fase in (4, 5):
        return [opcion(fase - 1, fase, tr("Volver a escuchar el desenlace")),
                opcion(0, 1, tr("Volver a empezar el relato"))]
    return [opcion(0, 1)]
