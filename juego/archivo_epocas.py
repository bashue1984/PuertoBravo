"""Pasajes breves y notas de lectura. Las referencias completas están en docs/fuentes_archivo.md."""
from .i18n import tr
from .menus import Menu, Opcion


def fichas():
    """La fecha del primer título es la del sitio. Las otras indican la publicación de cada obra."""
    return (
        (tr("1521. Refugio en Tlatelolco"),
         tr("Durante el sitio, familias de Tenochtitlan huyeron a Tlatelolco. Un relato nahua recuerda cómo se llenaron hasta las azoteas."),
         tr("«Vinieron a refugiarse en nuestras casas»."),
         tr("¿Qué cambia cuando quienes abrieron sus casas cuentan la historia del sitio?"),
         tr("Anónimo de Tlatelolco. Versión del náhuatl de Ángel María Garibay, en Memoria mexica de la conquista, UNAM, página 295.")),
        (tr("1552. La denuncia de Bartolomé de las Casas"),
         tr("El fraile atribuyó la violencia de la conquista española a la codicia de los conquistadores. Así describió su motivo."),
         tr("«por tener por su fin último el oro»"),
         tr("¿Cómo difiere la voz de un fraile que denuncia la violencia de la de quienes buscaron refugio?"),
         tr("Bartolomé de las Casas, Brevísima relación de la destrucción de las Indias. Lecturas históricas mexicanas, UNAM, página 165.")),
        (tr("1925. Cómo apela la propaganda nazi a las emociones"),
         tr("En Mein Kampf, Adolf Hitler promovió el racismo y el antisemitismo. Al describir la propaganda, explicó cómo buscaba manipular las emociones de su público."),
         tr("«el camino hacia la atención y, de ahí, al corazón de la multitud»"),
         tr("Si un discurso te empuja a sentir miedo, ¿qué pruebas faltan y a quién culpa sin ellas?"),
         tr("Adolf Hitler, Mein Kampf, tomo primero. El Museo Histórico Alemán cita este fragmento en alemán. «{cita}».").format(
             cita="den Weg zur Aufmerksamkeit und weiter zum Herzen der breiten Masse")),
    )


def opciones(p):
    app = p.app
    titulo = tr("Sala de lectura histórica")
    ayuda = tr("Elige una lectura con Intro. Dentro, usa las flechas para leer, Intro para repetir, F1 para consultar la fuente y Escape para volver.")

    def abrir():
        if app.partida is not p:
            return

        def leer(ficha):
            if app.partida is not p or not app.pila or app.pila[-1] is not sala:
                return
            nombre, contexto, pasaje, pregunta, fuente = ficha
            textos = [Opcion(t, ayuda=fuente) for t in (contexto, pasaje, pregunta)]
            textos.append(Opcion(fuente, ayuda=ayuda))
            app.abrir(Menu(app, nombre, textos, espiritu=True))

        lista = [Opcion(f[0], lambda f=f: leer(f), ayuda=f[-1]) for f in fichas()]
        sala = Menu(app, titulo, lista, intro=ayuda, espiritu=True)
        app.abrir(sala)

    return [Opcion(titulo, abrir, ayuda=ayuda)]
