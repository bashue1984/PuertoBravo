"""Talleres y salas municipales. Las obras se guardan por clave, nunca por su traducción."""
from . import estres_personas as EP
from .i18n import tr
from .menus import Menu, Opcion
from .partida_local import local


def _talleres():
    # Cada encargo indica qué técnica y acabado responden a su objetivo.
    return {
        "arte": (
            tr("Taller de arte"),
            (tr("Pintar en acuarela"), tr("Tallar en madera"), tr("Estampar con linóleo")),
            (tr("Pulir los bordes del relieve"), tr("Reservar el blanco del papel"),
             tr("Numerar y firmar cada copia")),
            {
                "niebla": (tr("Niebla en el puerto"), tr("Deja que la luz del papel atraviese una capa de color transparente."), 0, 1),
                "rostro": (tr("Retrato bajo los dedos"), tr("Crea un rostro de madera que se pueda recorrer con la mano sin encontrar aristas."), 1, 0),
                "carteles": (tr("Carteles para la feria"), tr("Imprime una edición limitada a partir de una sola plancha."), 2, 2),
            }),
        "jardineria": (
            tr("Jardinería"),
            (tr("Plantar helechos"), tr("Sembrar flores locales"), tr("Plantar romero y tomillo")),
            (tr("Acolchar y mantener la humedad"), tr("Añadir grava para mejorar el drenaje"),
             tr("Escalonar la floración")),
            {
                "abejas": (tr("El rincón de las abejas"), tr("Ofrece néctar de la zona desde la primavera hasta el otoño."), 1, 2),
                "cocina": (tr("El huerto de la cocina"), tr("Cultiva hierbas aromáticas en una terraza soleada donde el agua no se estanque."), 2, 1),
                "sombra": (tr("Patio de sombra"), tr("Cubre el suelo húmedo junto a la fuente con grandes frondas verdes."), 0, 0),
            }),
        "paisaje": (
            tr("Paisajismo"),
            (tr("Trazar un sendero de pendiente suave"), tr("Excavar un estanque"), tr("Crear una pantalla de árboles")),
            (tr("Colocar bancos al abrigo del viento"), tr("Añadir juncos en la orilla"),
             tr("Marcar los bordes con franjas táctiles")),
            {
                "ribera": (tr("La laguna del parque"), tr("Recoge el agua de lluvia en una charca con refugios para las aves."), 1, 1),
                "paseo": (tr("Paseo sin escalones"), tr("Une dos plazas a distinta altura con un camino fácil de seguir con bastón."), 0, 2),
                "mirador": (tr("Mirador del norte"), tr("Protege del viento los asientos del mirador con una barrera viva."), 2, 0),
            }),
    }


def _estado(p, crear=False):
    d = p.j.honra.get("arte_paisaje")
    if isinstance(d, dict):
        return d
    if not crear:
        return {}
    p.j.honra["arte_paisaje"] = {}
    return p.j.honra["arte_paisaje"]


def _obra(p, clave):
    obra = _estado(p).get("obras", {}).get(clave)
    if isinstance(obra, list) and len(obra) == 2 and all(type(i) is int and 0 <= i < 3 for i in obra):
        return obra
    return None


def _puntos(encargo, obra):
    if not obra:
        return 0
    return 40 + 30 * (obra[0] == encargo[2]) + 30 * (obra[1] == encargo[3])


def nivel(p, disciplina):
    taller = _talleres().get(disciplina)
    if not taller:
        return 0
    encargos = taller[3]
    return round(sum(_puntos(encargo, _obra(p, k)) for k, encargo in encargos.items()) / len(encargos))


class Taller:
    def __init__(self, p):
        self.p, self.j, self.mundo = p, p.j, p.mundo
        self.app = p.app
        self.talleres = _talleres()

    def vigente(self, menu=None):
        return (self.app.partida is self.p and self.j is self.p.j and self.p.mundo is self.mundo
                and local(self.p) and not self.p.transicion
                and (menu is None or self.app.pila and self.app.pila[-1] is menu))

    def opciones(self):
        for rama, (nombre, _, _, _) in self.talleres.items():
            yield Opcion(tr("{nombre}. Nivel {n} de 100").format(nombre=nombre, n=nivel(self.p, rama)),
                         lambda rama=rama: self.abrir(rama), ayuda=tr("Completa tres encargos. La media de tus mejores resultados cuenta para los concursos."))

    def abrir(self, rama):
        if not self.vigente():
            return
        titulo, tecnicas, acabados, encargos = self.talleres[rama]

        def filas():
            for k, encargo in encargos.items():
                puntuacion = _puntos(encargo, _obra(self.p, k))
                texto = tr("{nombre}. Mejor resultado: {n} de 100").format(nombre=encargo[0], n=puntuacion)
                yield Opcion(texto, lambda k=k: elegir(k), ayuda=encargo[1])

        def elegir(k, tecnica=None):
            if not self.vigente(m):
                return
            encargo = encargos[k]
            if tecnica is None:
                paso = tr("Elige una técnica.")
                opciones = tecnicas
            else:
                paso = tr("{tecnica}. Elige el acabado.").format(tecnica=tecnicas[tecnica])
                opciones = acabados

            def escoger(i):
                if not self.vigente(pantalla):
                    return
                self.app.cerrar(pantalla)
                if not self.vigente(m):
                    return
                if tecnica is None:
                    return elegir(k, i)
                self.terminar(rama, k, encargo, [tecnica, i])
                if self.vigente(m):
                    m.refrescar(False)

            pantalla = Menu(self.app, encargo[1] + " " + paso,
                            [Opcion(texto, lambda i=i: escoger(i), ayuda=encargo[1]) for i, texto in enumerate(opciones)])
            self.app.abrir(pantalla)

        m = Menu(self.app, titulo, filas)
        self.app.abrir(m)

    def terminar(self, rama, k, encargo, obra):
        p, puntos = self.p, _puntos(encargo, obra)
        recibo = EP.preparar_alivio(p)
        if puntos > _puntos(encargo, _obra(p, k)):
            _estado(p, True).setdefault("obras", {})[k] = obra
            resultado = tr("Tu obra se guarda en la colección.")
        else:
            resultado = tr("Conservas la mejor versión.")
        if obra[0] != encargo[2]:
            resultado += " " + tr("Prueba otra técnica.")
        if obra[1] != encargo[3]:
            resultado += " " + tr("Prueba otro acabado.")
        EP.aliviar_actividad(p, recibo)
        p.son({"arte": "grupo_visita", "jardineria": "frutal_poda", "paisaje": "palada_mineral"}[rama], cat="interfaz", vol=.35)
        p.decir(tr("{titulo}. {n} de 100. {resultado}").format(titulo=encargo[0], n=puntos, resultado=resultado), True)

    def museo(self):
        if not self.vigente():
            return
        piezas = (
            (tr("Sala de grabados. La última barca"), "barco_deriva",
             tr("Una sola incisión blanca separa dos masas de tinta negra. Sigue la línea de izquierda a derecha. Se curva al llegar a la proa y se pierde en la niebla.")),
            (tr("Sala de escultura. El patio de las voces"), "lugar_fuente",
             tr("En la maqueta táctil, tres figuras rodean una fuente. Dos se inclinan para hablar. La tercera, un poco más lejos, vuelve la cabeza para escuchar.")),
            (tr("Jardín del museo. El río de piedra"), "lugar_rio",
             tr("Los cantos del sendero se hacen cada vez más pequeños bajo los pies. Al final solo queda arena. Así cuenta el jardín el viaje del río hasta el mar.")),
        )

        def recorrer(i):
            if not self.vigente(m):
                return
            _, sonido, texto = piezas[i]
            self.p.son(sonido, cat="interfaz", vol=.45)
            vistas = _estado(self.p, True).setdefault("vistas", [])
            if i not in vistas:
                vistas.append(i)
                if len(vistas) == len(piezas):
                    self.j.stats["visitas_museo"] = self.j.stats.get("visitas_museo", 0) + 1
                    texto += " " + tr("Has completado la visita al museo de arte.")
            m.refrescar(False)
            self.p.decir(texto, True)

        def filas():
            for i, (nombre, _, descripcion) in enumerate(piezas):
                if i in _estado(self.p).get("vistas", ()):
                    nombre += tr(". Visitada")
                yield Opcion(nombre, lambda i=i: recorrer(i), ayuda=descripcion)
            yield Opcion(tr("Organizar tu exposición"), lambda: self.organizar(m),
                         ayuda=tr("Expón una obra por disciplina. El público reconoce cada obra una sola vez."))
            for rama, (titulo, tecnicas, acabados, encargos) in self.talleres.items():
                k = _estado(self.p).get("salas", {}).get(rama)
                obra = _obra(self.p, k)
                if k not in encargos or not obra:
                    continue
                texto = tr("{sala}. {nombre}. {tecnica}. {acabado}.").format(
                    sala=titulo, nombre=encargos[k][0], tecnica=tecnicas[obra[0]], acabado=acabados[obra[1]])
                yield Opcion(tr("En exposición: {nombre}").format(nombre=encargos[k][0]),
                             lambda texto=texto: self.p.decir(texto, True) if self.vigente(m) else None, ayuda=texto)

        m = Menu(self.app, tr("Museo de arte y jardines"), filas,
                 intro=tr("Pulsa Intro para escuchar cada audiodescripción. La última sección contiene tus obras."))
        self.app.abrir(m)

    def organizar(self, museo):
        if not self.vigente(museo):
            return

        def cambiar(rama, k, actual):
            if not self.vigente(m) or not _obra(self.p, k):
                return
            d = _estado(self.p, True)
            salas = d.setdefault("salas", {})
            if salas.get(rama) != actual:
                return
            if k == actual:
                del salas[rama]
                mensaje = tr("Retiras la pieza. Sigue en tu colección.")
            else:
                salas[rama] = k
                self.p.son("inauguracion", cat="interfaz", vol=.5)
                mensaje = tr("La obra se expone en la sala.")
                inauguradas = d.setdefault("inauguradas", [])
                if k not in inauguradas:
                    inauguradas.append(k)
                    self.p.cambiar_ciudadania(1)
                    mensaje += " " + tr("Ganas un punto de prestigio ciudadano.")
            m.refrescar(False)
            self.p.decir(mensaje, True)

        def filas():
            disponibles = []
            for rama, (_, _, _, encargos) in self.talleres.items():
                actual = _estado(self.p).get("salas", {}).get(rama)
                for k, encargo in encargos.items():
                    obra = _obra(self.p, k)
                    if not obra:
                        continue
                    verbo = tr("Retirar de la sala") if actual == k else tr("Exponer")
                    texto = tr("{accion}: {nombre}. {n} de 100").format(
                        accion=verbo, nombre=encargo[0], n=_puntos(encargo, obra))
                    disponibles.append(Opcion(texto, lambda rama=rama, k=k, actual=actual: cambiar(rama, k, actual),
                                              ayuda=encargo[1]))
            return disponibles or [Opcion(tr("Completa un encargo en los talleres para exponer tu primera obra."))]

        m = Menu(self.app, tr("Organizar tu exposición"), filas)
        self.app.abrir(m)


def opciones(p):
    return list(Taller(p).opciones())


def museo(p):
    Taller(p).museo()
