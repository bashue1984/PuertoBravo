"""Cobro y consumo de un plato en la calle, de viaje o desde el inventario."""
from . import afecto_cotidiano as AC, cafeina, estres_personas as EP, trucos_supervivencia as TS
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def comprar(p, c, factor=1.0, *, cobrar=None):
    """Comer o beber en el local. Lo de una carta (vida.json, cartas) dice en los datos cuánta hambre y cuánta sed quita;
    lo de la lista general de comidas, solo la salud, y el hambre la quita el comer."""
    de_carta = "hambre" in c or "sed" in c
    bebida = c.get("tipo") == "bebida"

    def f():
        alivio = EP.preparar_alivio(p)
        precio = int(c["precio"] * factor)
        j = p.j
        if de_carta:
            apetece = p.vida_realista() and ((j.hambre >= 15 and c.get("hambre", 0) > 0) or (j.sed >= 15 and c.get("sed", 0) > 0))
        else:
            apetece = p.vida_realista() and j.hambre >= 15           # con vida realista se come por hambre, aunque la salud esté entera
        apetece = apetece or (cafeina.unidades(c) > 0 and cafeina.activo(p))     # un café se toma sin sed (cafeina.py)
        if j.salud >= j.salud_max and not apetece and not TS.alimentacion_libre(p, comida=not bebida):
            if not p.vida_realista():
                p.app.decir(tr("No tienes hambre: tu salud está al máximo."), True)
            elif bebida:
                p.app.decir(tr("Ahora no tienes sed. La tecla V te dice cómo vas de hambre, de sed y de sueño."), True)
            else:
                p.app.decir(tr("Ahora no tienes hambre. La tecla V te dice cómo vas de hambre y de sueño."), True)
            return
        if (cobrar or p.pagar)(precio):
            j.salud = min(j.salud_max, j.salud + c.get("salud", 0))
            if de_carta:
                p.mez.sonar("beber" if bebida else "comer", cat="interfaz")      # sin el hambre de serie de p.son: la dicen los datos
                p.tomar(c.get("hambre", 0), c.get("sed", 0))
            else:
                p.son("comer", cat="interfaz")
            cafe = cafeina.tomar(p, c)                           # el café, el té o la bebida energética (cafeina.py)
            p.sis.salud.al_comer(c, getattr(p, "_local", None))      # lo de un puesto de la calle a veces sienta mal (salud.py)
            EP.aliviar_actividad(p, alivio)
            if not bebida:
                AC.comida(p, alivio)
            p.app.decir(tr('{nombre}. Salud {int}.{hambre}').format(nombre=(c['nombre']), int=(int(j.salud)), hambre=(p.necesidades_txt())) + cafe, True)
    return f


def carta_limitada(p, origen, titulo, ayuda, agotado, ofertas, consumir, vigente, comprar_plato=comprar):
    """Una mesa con existencias. Al confirmar se vuelven a comprobar la visita, el plato y el precio."""
    if not next(ofertas(), None):
        return []
    app, j, mundo = p.app, p.j, p.mundo

    def activo(m):
        return (app.partida is p and p.j is j and p.mundo is mundo and app.pila and app.pila[-1] is m
                and vigente() and not p.transicion and p.j.salud > 0)

    def abrir():
        padre = origen or (app.pila[-1] if app.pila else None)
        if not activo(padre) or entrada not in padre.opciones:
            return

        def pedir(o, ident, plato, precio):
            if not activo(menu) or o not in menu.opciones or padre not in app.pila:
                return

            def cobrar(total):
                if not any(k == ident and importe == total for k, _, _, importe in ofertas()):
                    menu.refrescar(False)
                    p.decir(tr("Ha cambiado la carta. Revisa el precio y las raciones."), True)
                    return False
                if not p.pagar(total):
                    return False
                if not consumir(ident):
                    j.dinero += total
                    return False
                menu.refrescar(False)
                return True

            comprar_plato(p, dict(nombre=plato, precio=precio, hambre=45, sed=5, salud=12), cobrar=cobrar)()

        def opcion(ident, plato, n, precio):
            o = Opcion(tr("{plato}. {precio}. Raciones, {n}").format(plato=plato, precio=euros(precio), n=n),
                       lambda: pedir(o, ident, plato, precio),
                       ayuda=tr("Intro paga el plato y lo consume aquí. Se descuenta una ración de la cocina."))
            return o

        def filas():
            return [opcion(*fila) for fila in ofertas()] or [Opcion(agotado, ayuda=ayuda)]

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    entrada = Opcion(titulo, abrir, ayuda=ayuda)
    return [entrada]
