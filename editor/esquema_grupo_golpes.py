"""Esquema del editor para el grupo pequeño y los negocios perdidos (data/datos/grupo_golpes.json): los números y las frases del
grupo (juego/grupo_golpes.py), sus traslados (juego/grupo_traslados.py) y cómo se recupera un negocio que te han quitado
(juego/locales_perdidos.py)."""
from juego.i18n import tr
from juego import grupo_datos, locales_perdidos


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("Por ciento, de 0 a 100.")
_D = tr("Días del juego.")
_E = tr("En euros.")
_L = tr("Puntos de lealtad, de 0 a 100.")
_A = tr("De 0 a 100.")
_V = tr("En veces: 1 es lo normal.")
_UNA = tr("Una por línea; se dice una al azar.")
_G_SITIO = tr("Cuántos caben")
_G_GENTE = tr("Quién se ofrece")
_G_LEALTAD = tr("La lealtad")
_G_REPARTO = tr("El reparto")
_G_TRASLADOS = tr("Los traslados")
_G_PAGAR = tr("Pagar")
_G_PACTO = tr("Pactar")
_G_ASALTO = tr("Echarlos a la fuerza")
_G_JUEZ = tr("Denunciarlo")
_G_OPCION = tr("Según las opciones")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_GRUPO = {
    "plazas_pequeno": (tr("Con el tamaño pequeño"), _G_SITIO, "", 1, 50), "plazas_normal": (tr("Con el tamaño normal"), _G_SITIO, "", 1, 50), "plazas_grande": (tr("Con el tamaño grande"), _G_SITIO, "", 1, 50),
    "plazas_empiezan": (tr("Con cuántas plazas se empieza"), _G_SITIO, tr("Cuando el grupo crece con los trabajos."), 1, 50),
    "plazas_por_trabajo": (tr("Plazas que abre cada trabajo que sale bien"), _G_SITIO, "", 0, 50),
    "ofrecen": (tr("Cuántos se ofrecen a la vez"), _G_GENTE, "", 1, 20), "ofrecen_dias": (tr("Cada cuántos días cambian"), _G_GENTE, _D, 1, 60),
    "precio": (tr("Lo que cobra al entrar quien se ofrece"), _G_GENTE, _E + " " + tr("La tarifa recluta_grupo, si está, manda."), 0, 1000000),
    "precio_conocido": (tr("Lo que cobra al entrar un conocido"), _G_GENTE, _E + " " + tr("La tarifa recluta_grupo_conocido, si está, manda."), 0, 1000000),
    "conocido_valor": (tr("Valor que debe tener un conocido para decir que sí"), _G_GENTE, _A + " " + tr("Lo da su carácter."), 0, 100),
    "bueno_min": (tr("Lo bueno que es en lo suyo, como poco"), _G_GENTE, _A, 0, 100), "bueno_max": (tr("Lo bueno que es en lo suyo, como mucho"), _G_GENTE, _A, 1, 100),
    "resto_min": (tr("Lo demás, como poco"), _G_GENTE, _A, 0, 100), "resto_max": (tr("Lo demás, como mucho"), _G_GENTE, _A, 1, 100),
    "leal_min": (tr("Lealtad con la que entra, como poco"), _G_LEALTAD, _L, 0, 100), "leal_max": (tr("Lealtad con la que entra, como mucho"), _G_LEALTAD, _L, 1, 100),
    "leal_conocido": (tr("Lealtad con la que entra un conocido"), _G_LEALTAD, _L, 1, 100), "leal_bien": (tr("Sube con un trabajo que sale bien"), _G_LEALTAD, _L, 0, 100),
    "leal_mal": (tr("Baja con un trabajo que sale mal"), _G_LEALTAD, _L, 0, 100), "leal_generoso": (tr("Sube de más con el reparto generoso"), _G_LEALTAD, _L, 0, 100),
    "leal_iguales": (tr("Sube de más a partes iguales"), _G_LEALTAD, _L, 0, 100), "leal_tacano": (tr("Sube de menos si el jefe se lleva más"), _G_LEALTAD, _L, 0, 100),
    "enfria_dias": (tr("Días sin trabajo hasta que se enfría"), _G_LEALTAD, _D + " " + tr("Solo si la lealtad se enfría, en Opciones."), 1, 400),
    "enfria_resta": (tr("Lo que baja cada día después"), _G_LEALTAD, _L, 0, 100), "enfria_se_va": (tr("Con esta lealtad o menos, se va"), _G_LEALTAD, _L, 0, 100),
    "generoso_pct": (tr("Generoso: su parte"), _G_REPARTO, tr("Por ciento de la parte de su papel."), 100, 1000),
    "generoso_tope": (tr("Generoso: lo que se llevan entre todos, como mucho"), _G_REPARTO, _P, 1, 100),
    "tacano_pct": (tr("El jefe se lleva más: su parte"), _G_REPARTO, tr("Por ciento de la parte de su papel."), 1, 100),
    "traslado_cada": (tr("Días entre un traslado y otro"), _G_TRASLADOS, _D, 1, 200), "traslados_ofrecen": (tr("Cuántos hay para elegir"), _G_TRASLADOS, "", 1, 20),
    "traslado_parte": (tr("Lo que se lleva cada uno"), _G_TRASLADOS, _P, 0, 100), "traslado_min": (tr("Metros entre los sitios, como poco"), _G_TRASLADOS, "", 50, 5000),
    "traslado_max": (tr("Metros entre los sitios, como mucho"), _G_TRASLADOS, "", 100, 10000),
}
_LOCALES = {
    "pagar_pct": (tr("Lo que pide su dueño"), _G_PAGAR, tr("Por ciento de lo que vale el local."), 0, 1000), "pagar_pct_deuda": (tr("Lo que pide si lo tenías por una deuda"), _G_PAGAR, tr("Por ciento de lo que vale el local."), 0, 1000),
    "facil": (tr("Con recuperarlo fácil, cuesta"), _G_OPCION, _V, 0.1, 5), "dificil": (tr("Con recuperarlo difícil, cuesta"), _G_OPCION, _V, 0.1, 5),
    "pacto_pct": (tr("Lo que se lleva la banda"), _G_PACTO, _P, 0, 95), "pacto_dias": (tr("Cuántas noches"), _G_PACTO, _D, 1, 400), "pacto_rencor": (tr("Rencor que le queda a su dueño"), _G_PACTO, _A, 0, 100),
    "asalto_gente": (tr("Cuántos hay dentro"), _G_ASALTO, "", 1, 20), "asalto_mas": (tr("Cuántos más cada vez que se queda a medias"), _G_ASALTO, "", 0, 20), "asalto_max": (tr("Cuántos, como mucho"), _G_ASALTO, "", 1, 20),
    "asalto_rencor": (tr("Rencor que le queda a su dueño"), _G_ASALTO, _A, 0, 100), "asalto_reputacion": (tr("Lo que os lleváis peor con la banda"), _G_ASALTO, _A, 0, 100),
    "denuncia_coste": (tr("Lo que cuestan los papeles"), _G_JUEZ, _E, 0, 1000000), "denuncia_deuda": (tr("Probabilidad de ganar con los papeles de una deuda"), _G_JUEZ, _P, 0, 100),
    "denuncia_fuerza": (tr("Probabilidad de ganar si lo tomaste a la fuerza"), _G_JUEZ, _P, 0, 100), "denuncia_multa_pct": (tr("Multa si pierdes y lo tomaste a la fuerza"), _G_JUEZ, tr("Por ciento de lo que vale el local."), 0, 100),
    "denuncia_espera": (tr("Días hasta poder volver a denunciar"), _G_JUEZ, _D, 1, 200), "denuncia_rencor": (tr("Rencor que le queda a su dueño"), _G_JUEZ, _A, 0, 100),
    "plazo_dias": (tr("Días para defenderlo, con más plazo"), _G_OPCION, _D + " " + tr("Con la opción de tener más días para defenderlo."), 1, 60),
}
_FR_GRUPO = {
    "nombres": (tr("Nombres de grupo que se proponen"), ""), "frases_formado": (tr("Formas el grupo"), "{grupo}"), "frases_entra": (tr("Entra alguien"), "{n}, {cuantos}"), "frases_no": (tr("Un conocido dice que no"), "{n}"),
    "frases_plaza": (tr("Cabe alguien más"), "{cuantos}"), "frases_enfria": (tr("Alguien se está enfriando"), "{n}"), "frases_se_va": (tr("Alguien se va por falta de trabajo"), "{n}"),
    "frases_banda": (tr("El grupo pasa a ser una banda"), "{grupo}"), "frases_grupo": (tr("La banda se queda en grupo"), "{grupo}, {quienes}"), "frases_sin_barrios": (tr("Pierdes los barrios y se quedan los más leales"), "{quienes}"),
    "frases_cedido": (tr("Dejas el barrio para seguir en grupo"), "{grupo}"), "frases_se_van": (tr("Los que no se quedan"), "{quienes}"), "frases_deshecho": (tr("Deshaces el grupo"), "{grupo}"),
    "frases_plan": (tr("Un golpe planeado"), "{lugar}"), "frases_traslado_aviso": (tr("Aviso de que hay un traslado"), ""), "frases_traslado_bien": (tr("Traslado entregado, con reparto"), "{total}, {partes}, {mio}"),
    "frases_traslado_bien_solo": (tr("Traslado entregado, sin nadie"), "{total}"), "frases_traslado_mal": (tr("Traslado a medias"), ""), "frases_emboscada": (tr("Una emboscada"), "{n}, {objeto}"),
    "frases_control": (tr("Os ve la policía"), ""),
}
_FR_LOCALES = {
    "frases_como": (tr("Al perderlo: cómo recuperarlo"), "{local}, {formas}"), "frases_pagado": (tr("Lo recuperas pagando"), "{dueno}, {local}"), "frases_pactado": (tr("Lo recuperas pactando"), "{local}, {banda}, {pct}, {dias}"),
    "frases_asaltado": (tr("Lo recuperas a la fuerza"), "{banda}, {local}"), "frases_denuncia_si": (tr("El juez te da la razón"), "{local}"), "frases_denuncia_no": (tr("El juez no te da la razón"), "{local}, {dias}"),
    "frases_denuncia_mal": (tr("El juez te multa"), "{local}, {euros}, {dias}"), "frases_barrio": (tr("Vuelve con el barrio"), "{local}"), "frases_parte": (tr("La banda cobra su parte"), "{banda}, {euros}, {local}, {dias}"),
    "frases_parte_fin": (tr("La última noche del trato"), "{banda}, {euros}, {local}"), "frases_asalto_ir": (tr("El asalto: ir al local"), "{local}, {banda}"), "frases_asalto": (tr("El asalto: echarlos"), "{n}, {banda}, {local}"),
    "frases_plazo": (tr("Aviso de que una banda viene, con más plazo"), "{banda}, {local}, {dias}"),
}


def _campos(aj, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        entero = float(serie).is_integer() and maximo > 5
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie) if entero else serie))
    for k in aj._l:
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", _UNA + (tr(" Huecos: ") + huecos + "." if huecos else "") + tr(" [o|a] cambia según seas protagonista hombre o mujer."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_grupo_golpes": {"titulo": tr("El grupo pequeño: números y frases"), "campos": _campos(grupo_datos.AJ, _GRUPO, _FR_GRUPO)},
    "traslado_grupo": {"titulo": tr("Traslado de un grupo"), "resumen": lambda d: str(d.get("nombre", d.get("id", "?"))), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Con el de una entrada que ya existe, la de tu mod la sustituye.")), c("nombre", tr("Nombre"), req=True, ayuda=tr("Lo que se traslada. Sale en la lista.")),
        c("objeto", tr("Cómo se le llama al hablar"), req=True, ayuda=tr("Con su artículo y en minúscula: las cajas de tabaco.")),
        c("paga_min", tr("Lo que paga, como poco"), "entero", _E + " " + tr("En total, antes de repartir."), minimo=0, maximo=1000000, defecto=800), c("paga_max", tr("Lo que paga, como mucho"), "entero", _E, minimo=0, maximo=1000000, defecto=1500),
        c("emboscada", tr("Probabilidad de una emboscada"), "entero", _P, minimo=0, maximo=100, defecto=20), c("gente", tr("Cuántos os esperan"), "entero", minimo=1, maximo=12, defecto=2),
        c("control", tr("Probabilidad de que os vea la policía"), "entero", _P + " " + tr("Con la de la emboscada no debe pasar de 100: el resto de las veces no pasa nada."), minimo=0, maximo=100, defecto=20),
        c("nivel", tr("Nivel de búsqueda"), "entero", minimo=1, maximo=5, defecto=1),
        c("texto", tr("Lo que se dice al empezar"), req=True, ayuda=tr("Huecos: ") + "{lugar}, {destino}, {objeto}."), c("entrega", tr("Lo que se dice al llevarlo"), req=True, ayuda=tr("Huecos: ") + "{lugar}, {destino}, {objeto}.")]},
    "ajuste_locales_perdidos": {"titulo": tr("Recuperar un negocio que te han quitado: números y frases"), "campos": _campos(locales_perdidos.AJ, _LOCALES, _FR_LOCALES)},
}
SECCIONES = [("grupo_golpes", tr("El grupo pequeño: números y frases"), "ajuste_grupo_golpes"), ("traslados_grupo", tr("Los traslados del grupo"), "traslado_grupo"),
             ("locales_perdidos", tr("Recuperar un negocio que te han quitado"), "ajuste_locales_perdidos")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "banda_ajena"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
