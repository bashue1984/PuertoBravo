"""Esquema del editor para las cocinas de tus negocios y los encargos de comida (data/datos/cocina_negocios.json;
juego/cocina_negocios.py y juego/encargos_comida.py): los números y las frases, los ingredientes, qué lleva cada plato, los
proveedores y quién encarga comida."""
from juego.i18n import tr
from juego import cocina_negocios, encargos_comida


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento.")
_EUROS = tr("En euros.")
_NOTA = tr("De 0 a 100.")

# clave: (etiqueta, ayuda)
_COCINA = {
    "raciones_unidad": (tr("Platos que dan de sí una unidad de género de la cocina"), tr("Las unidades son las de los demás estantes del mostrador.")),
    "raciones_producto": (tr("Raciones que salen de una unidad comprada"), tr("Si el ingrediente no dice las suyas.")),
    "mayoreo_pct": (tr("Lo que cuesta al por mayor"), tr("Por ciento del precio de la tienda.")),
    "inicio_pct": (tr("Con cuánto género empieza una cocina"), tr("Por ciento de lo que cabe. También las de una partida de antes.")),
    "poco_pct": (tr("Cuándo queda poco de un ingrediente"), tr("Por ciento de lo que cabe: por debajo se avisa o se repone.")),
    "otro_plato_pct": (tr("Clientes que piden otra cosa si no hay lo que querían"), tr("Por ciento. Los demás se van.")),
    "calidad_serie": (tr("Calidad normal del género"), _NOTA),
    "calidad_propia": (tr("Calidad de lo de tu granja y de tu pesca"), _NOTA),
    "calidad_compra": (tr("Calidad de la compra que dejas en la cocina"), _NOTA),
    "calidad_pct": (tr("Lo que sube o baja el negocio según la calidad"), _PCT),
    "buena": (tr("Calidad desde la que hay elogios"), _NOTA),
    "elogio_pct": (tr("Clientes que elogian un plato bueno"), _PCT),
    "queja_caducado_pct": (tr("Clientes que se quejan de algo caducado"), _PCT),
    "variedad_pct": (tr("Lo que pierde el negocio si quitas toda la carta"), tr("Por ciento. Si quitas la mitad, la mitad de esto.")),
    "precio_varia_pct": (tr("Lo que cambian los precios de un día a otro"), tr("Por ciento, arriba o abajo. Solo con la opción en completo.")),
    "porte_propio": (tr("Porte por traer lo de tu granja"), _EUROS),
    "pesca_valor_racion": (tr("Euros de pesca que hacen una ración"), tr("Una captura que vale 20 euros con 4 aquí da cinco raciones.")),
    "avisa_lista": (tr("Cosas que se dicen en un aviso"), tr("Las demás se cuentan: «y tres más».")),
    "multa_caducado": (tr("Multa de Sanidad por género caducado"), _EUROS),
    "nota_caducado": (tr("Lo que baja la nota del negocio con esa multa"), tr("En estrellas, de 0 a 5.")),
    "clases_local": (tr("Clases de local con cocina"), tr("Los identificadores de las clases de locales propios.")),
    "especiales_local": (tr("Negocios especiales con cocina y su carta"), tr("Uno por línea: clase del negocio, signo igual y el identificador de la carta.")),
}
_ENCARGOS = {
    "abre": (tr("Hora desde la que llaman"), tr("De 0 a 23.")),
    "cierra": (tr("Hora hasta la que llaman"), tr("De 1 a 24.")),
    "prob_hora": (tr("Probabilidad de encargo cada hora"), _PCT),
    "pocos_pct": (tr("Con la opción en pocos"), tr("Por ciento de la probabilidad normal.")),
    "maximo": (tr("Encargos a la vez, como mucho"), ""),
    "contestar_horas": (tr("Horas para contestar"), ""),
    "raciones_nivel": (tr("Raciones de más por cada nivel de cocina"), ""),
    "pago_base": (tr("Lo que pagan por ración por tu trabajo"), _EUROS),
    "pago_ingredientes": (tr("Veces que pagan lo que cuestan los ingredientes"), ""),
    "nota_bien": (tr("Nota de un plato normal"), _NOTA),
    "nota_especial": (tr("Nota de un plato de categoría"), _NOTA),
    "nota_quemado": (tr("Nota de un plato quemado"), _NOTA),
    "pago_minimo_pct": (tr("Lo que pagan aunque esté malo"), _PCT),
    "pago_nota_pct": (tr("Lo que pagan de más según la nota"), tr("Por ciento, con una nota de 100.")),
    "margen_horas": (tr("Horas de margen después de la hora"), tr("Pasadas, se pierde el encargo.")),
    "tarde_pct": (tr("Lo que pagan si llegas tarde"), _PCT),
    "parcial_pct": (tr("Lo que pagan si faltan raciones"), tr("Por ciento de las que llevas.")),
    "fama_bien": (tr("Lo que sube su opinión si queda bien"), ""),
    "fama_mal": (tr("Lo que baja su opinión si queda mal o lo dejas"), ""),
    "fama_falla": (tr("Lo que baja su opinión si no llegas"), ""),
    "fama_pago_pct": (tr("Lo que paga de más un cliente encantado"), _PCT),
    "minutos_racion": (tr("Minutos por ración al cocinar en tu negocio"), tr("Se suman a los de la receta.")),
    "prestigio": (tr("Prestigio por un encargo bien hecho"), tr("Si el cliente no dice el suyo.")),
}
_FRASES = {
    "frases_poco": tr("Queda poco de algo"), "frases_plato_cae": tr("Un plato deja de servirse"), "frases_repone_caja": tr("Repone el encargado, de la caja"),
    "frases_repone_tuyo": tr("Repone el encargado, con tu dinero"), "frases_sin_dinero": tr("No hay con qué pagar el género"), "frases_pedido": tr("Pedido normal"),
    "frases_pedido_urgente": tr("Pedido urgente"), "frases_pedido_ya": tr("Pedido que llega al momento"), "frases_falta_pedido": tr("El proveedor no traía todo"),
    "frases_lleno": tr("No hay nada que pedir"), "frases_propio": tr("Traer lo de tu granja"), "frases_propio_nada": tr("En la granja no hay nada que sirva"),
    "frases_dejas": tr("Dejas lo que llevabas"), "frases_dejas_nada": tr("No llevas nada que sirva"), "frases_tirado": tr("Se tira lo caducado"),
    "frases_inspeccion": tr("Multa de Sanidad por lo caducado"),
    "frases_llega": tr("Llega un encargo"), "frases_acepta": tr("Lo aceptas"), "frases_rechaza": tr("Lo rechazas"), "frases_apartas": tr("Apartas raciones en casa"),
    "frases_cocinas_bien": tr("Lo cocinas en tu negocio: normal"), "frases_cocinas_especial": tr("Lo cocinas en tu negocio: de categoría"),
    "frases_cocinas_quemado": tr("Lo cocinas en tu negocio: quemado"), "frases_entrega_especial": tr("Lo entregas: encantados"), "frases_entrega_bien": tr("Lo entregas: bien"),
    "frases_entrega_mal": tr("Lo entregas: mal"), "frases_tarde": tr("Llegas tarde"), "frases_parcial": tr("Faltan raciones"), "frases_falla": tr("No llegaste"),
    "frases_recuerda": tr("Queda una hora"),
}


def _campos(aj, numeros, propias=None):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda = numeros[k]
        campos.append(c(k, e, "decimal" if float(serie) != int(serie) else "entero", ayuda, minimo=0, maximo=100000, defecto=serie))
    for k in aj._l:
        if k in numeros:
            campos.append(c(k, numeros[k][0], "textos", numeros[k][1]))
        else:
            huecos = sorted({h.split("}")[0] for f in aj._l[k] for h in f.split("{")[1:]})
            campos.append(c(k, (propias or {}).get(k) or _FRASES[k], "textos", tr("Una frase por línea: se dice una al azar.")
                            + (" " + tr("Huecos: {huecos}.").format(huecos=", ".join("{" + h + "}" for h in huecos)) if huecos else "")))
    return campos


ESQUEMAS = {
    "ajuste_cocina_negocios": {"titulo": tr("Cocinas de tus negocios: números y frases"), "campos": _campos(cocina_negocios.AJ, _COCINA)},
    "ingrediente_cocina": {"titulo": tr("Ingrediente"), "resumen": lambda d: str(d.get("nombre") or d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El de un producto de las tiendas, para cambiar algo suyo, o uno nuevo.")),
        c("nombre", tr("Nombre"), ayuda=tr("Vacío, el del producto.")),
        c("producto", tr("Producto de las tiendas que es"), ayuda=tr("Solo si no se llama igual: así vale lo que compras o lo de tu granja.")),
        c("precio", tr("Precio de una unidad"), "decimal", tr("En euros, en la tienda. Vacío, el del producto."), minimo=0, maximo=100000),
        c("caduca", tr("Días que aguanta"), "entero", tr("Cero, no caduca. Vacío, los del producto."), minimo=0, maximo=10000),
        c("raciones", tr("Raciones que salen de una unidad"), "entero", "", minimo=1, maximo=1000, defecto=6),
        c("pesca", tr("Pesca que vale"), "textos", tr("Una por línea: fresca, o el identificador de una receta del ahumadero, como ahumado, salazon o conserva."))]},
    "plato_cocina": {"titulo": tr("Ingredientes de un plato"), "resumen": lambda d: f"{d.get('id', '?')}: {', '.join(d.get('ingredientes') or [])}", "campos": [
        c("id", tr("Plato"), req=True, ayuda=tr("El identificador del plato en las cartas o en el mostrador.")),
        c("ingredientes", tr("Ingredientes"), "textos", tr("Uno por línea, por su identificador: de los ingredientes de cocina o de los productos de las tiendas."), req=True)]},
    "proveedor_cocina": {"titulo": tr("Proveedor de cocina"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: «el mayorista».")),
        c("desc", tr("Cómo es"), ayuda=tr("Se oye con F1 al elegirlo.")),
        c("precio_pct", tr("Precio"), "entero", tr("Por ciento del normal."), minimo=1, maximo=1000, defecto=100),
        c("calidad", tr("Calidad"), "entero", _NOTA, minimo=0, maximo=100, defecto=60),
        c("frescura", tr("Días de más o de menos que aguanta lo fresco"), "entero", "", minimo=-30, maximo=30, defecto=0),
        c("falla_pct", tr("Veces que no trae todo"), "entero", _PCT, minimo=0, maximo=100, defecto=0)]},
    "ajuste_encargos_comida": {"titulo": tr("Encargos de comida: números y frases"), "campos": _campos(encargos_comida.AJ, _ENCARGOS, {"frases_dejas": tr("Dejas un encargo aceptado")})},
    "cliente_encargo": {"titulo": tr("Quien encarga comida"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Quién es"), req=True, ayuda=tr("Con su artículo: «la cocina del hospital».")),
        c("tipos", tr("Tipos de lugar desde los que llama"), "textos", tr("Uno por línea: hospital, hotel, club, bar..."), req=True),
        c("minimo", tr("Raciones, como poco"), "entero", "", minimo=1, maximo=1000, defecto=5),
        c("maximo", tr("Raciones, como mucho"), "entero", tr("Cuanto mejor cocinas, más te piden, hasta esto."), minimo=1, maximo=1000, defecto=10),
        c("horas_min", tr("Plazo más corto"), "entero", tr("En horas del juego."), minimo=1, maximo=1000, defecto=8),
        c("horas_max", tr("Plazo más largo"), "entero", tr("En horas del juego."), minimo=1, maximo=1000, defecto=20),
        c("pago_pct", tr("Lo que paga"), "entero", tr("Por ciento de lo normal."), minimo=1, maximo=10000, defecto=100),
        c("peso", tr("Cada cuánto llama"), "entero", tr("Frente a los demás: el doble, el doble de veces."), minimo=0, maximo=1000, defecto=1),
        c("prestigio", tr("Prestigio si queda bien"), "entero", "", minimo=0, maximo=100),
        c("recetas", tr("Recetas que pide"), "textos", tr("Una por línea, por su identificador. Vacío, cualquiera."))]},
}
SECCIONES = [("ajuste_cocina_negocios", tr("Cocinas de tus negocios: números y frases"), "ajuste_cocina_negocios"),
             ("ingredientes_cocina", tr("Cocinas de tus negocios: ingredientes"), "ingrediente_cocina"),
             ("platos_cocina", tr("Cocinas de tus negocios: qué lleva cada plato"), "plato_cocina"),
             ("proveedores_cocina", tr("Cocinas de tus negocios: proveedores"), "proveedor_cocina"),
             ("ajuste_encargos_comida", tr("Encargos de comida: números y frases"), "ajuste_encargos_comida"),
             ("clientes_encargo", tr("Encargos de comida: quién los hace"), "cliente_encargo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "produccion_legal"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
