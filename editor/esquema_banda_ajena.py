"""Esquema del editor para entrar en una banda que ya existe (data/datos/banda_ajena.json; juego/banda_ajena.py): los números
y las frases, los rangos, los encargos, los caracteres y los apuros de tus compañeros, lo que se prepara antes del golpe al
jefe y cómo es cada banda."""
from juego.i18n import tr
from juego.banda_ajena_datos import AJ


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("Por ciento, de 0 a 100.")
_D = tr("Días del juego.")
_E = tr("En euros.")
_R = tr("Puntos de respeto, de 0 a 100. La dureza de Opciones lo cambia.")
_L = tr("Puntos de lealtad, de 0 a 100.")
_REP = tr("De 0 a 100, como te llevas con las bandas.")
_V = tr("En veces: 1 es lo normal.")
_UNA = tr("Una por línea; se dice una al azar.")

_G_ENTRAR = tr("Entrar")
_G_ENCARGOS = tr("Los encargos")
_G_CUENTAS = tr("La parte de la banda")
_G_RESPETO = tr("El respeto y la calle")
_G_GENTE = tr("Los compañeros")
_G_SALIR = tr("Irse")
_G_GOLPE = tr("El golpe al jefe")
_G_RITMO = tr("La dureza")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM = {
    "fama_invitacion": (tr("Fama que hace falta para que te inviten"), _G_ENTRAR, "", 0, 100),
    "fama_presentarte": (tr("Fama que hace falta para presentarte"), _G_ENTRAR, "", 0, 100),
    "pide_robo": (tr("Robos que pide una banda que valora robar"), _G_ENTRAR, tr("Vehículos, atracos, robos en casas y hurtos, sumados."), 0, 10000),
    "pide_disparo": (tr("Enemigos tumbados que pide una banda que valora pelear"), _G_ENTRAR, "", 0, 10000),
    "pide_escape": (tr("Persecuciones escapadas que pide una banda que valora escapar"), _G_ENTRAR, tr("De dos estrellas o más, sin que te detengan."), 0, 10000),
    "presentarte_pct": (tr("Parte de lo anterior que basta si te presentas tú"), _G_ENTRAR, _P, 0, 100),
    "invita_pct": (tr("Probabilidad de una invitación cada día"), _G_ENTRAR, _P, 0, 100),
    "invita_dias": (tr("Días que esperan tu respuesta"), _G_ENTRAR, _D, 1, 60),
    "invita_cada": (tr("Días entre una invitación y otra, como poco"), _G_ENTRAR, _D, 0, 200),
    "rechazo_dias": (tr("Días que no te llama una banda a la que has dicho que no"), _G_ENTRAR, _D, 0, 400),
    "en_persona_pct": (tr("Probabilidad de que la invitación sea en persona"), _G_ENTRAR, tr("Por ciento. Las demás llegan por el móvil."), 0, 100),
    "rep_minima": (tr("Si te llevas así de mal con ellos, no te admiten"), _G_ENTRAR, tr("De -100 a 100."), -100, 100),
    "veto_dias": (tr("Días que no puedes volver tras irte o si te echan"), _G_ENTRAR, _D, 0, 400),
    "prueba_repite_dias": (tr("Días para repetir la prueba"), _G_ENTRAR, _D, 0, 60),
    "prueba_pct": (tr("Lo que se cobra por la prueba, por ciento de su encargo"), _G_ENTRAR, _P, 0, 100),
    "respeto_inicial": (tr("Respeto al entrar"), _G_ENTRAR, _R, 0, 100),
    "rep_entrar": (tr("Cómo te llevas con la banda al entrar, como poco"), _G_ENTRAR, _REP, 0, 100),
    "rep_enemigas": (tr("Lo que cambia con sus enemigas al entrar"), _G_ENTRAR, tr("Negativo, os lleváis peor."), -100, 100),
    "companeros": (tr("Compañeros con nombre"), _G_GENTE, "", 1, 20),
    "lealtad_min": (tr("Lealtad con la que empiezan, como poco"), _G_GENTE, _L, 0, 100), "lealtad_max": (tr("Y como mucho"), _G_GENTE, _L, 0, 100),
    "ofertas_dia": (tr("Encargos que se ofrecen cada día"), _G_ENCARGOS, "", 1, 20), "encargos_dia": (tr("Encargos que se pueden hacer al día"), _G_ENCARGOS, "", 1, 20),
    "fallo_respeto": (tr("Respeto que se pierde al dejar uno a medias"), _G_ENCARGOS, _R, 0, 100),
    "fallo_puntos": (tr("Méritos que se pierden al dejar uno a medias"), _G_ENCARGOS, "", 0, 100),
    "acompana_lealtad": (tr("Lealtad que gana quien va contigo"), _G_ENCARGOS, _L, 0, 100),
    "acompana_reparto_pct": (tr("Lo que se lleva quien va contigo, de lo tuyo"), _G_ENCARGOS, _P, 0, 100),
    "acompana_cae": (tr("Lealtad que pierde si cae"), _G_ENCARGOS, _L, 0, 100),
    "parte_plazo": (tr("Días para entregar la parte de la banda"), _G_CUENTAS, _D, 1, 60),
    "parte_fuera_pct": (tr("Cuánto cuenta lo que ganas fuera de los encargos"), _G_CUENTAS, tr("Por ciento de la parte de tu rango: con 50, la mitad."), 0, 100),
    "parte_minimo": (tr("Deuda desde la que te la piden"), _G_CUENTAS, _E, 0, 100000),
    "parte_respeto": (tr("Respeto que sube al entregarla a tiempo"), _G_CUENTAS, _R, 0, 100),
    "parte_tarde_respeto": (tr("Respeto que baja cada día de retraso"), _G_CUENTAS, _R, 0, 100),
    "respeto_bajo": (tr("Respeto por debajo del que te avisan de que te van a echar"), _G_RESPETO, _R, 0, 100),
    "aviso_dias": (tr("Días para recuperarlo antes de que te echen"), _G_RESPETO, _D, 1, 60),
    "inactivo_dias": (tr("Días sin hacer nada antes de que baje el respeto"), _G_RESPETO, _D, 1, 200),
    "inactivo_respeto": (tr("Respeto que baja cada día sin hacer nada"), _G_RESPETO, _R, 0, 100),
    "rival_respeto": (tr("Respeto por cada enemigo de la banda que tumbas"), _G_RESPETO, _R, 0, 100), "rival_tope": (tr("Cuántos cuentan al día"), _G_RESPETO, "", 0, 100),
    "traicion_respeto": (tr("Respeto que se pierde al tumbar a uno de los tuyos"), _G_RESPETO, _R, 0, 100),
    "traicion_max": (tr("A cuántos de los tuyos hay que tumbar para que te echen"), _G_RESPETO, tr("Con 2, el primero es un aviso."), 1, 20),
    "enemigas_pct": (tr("Probabilidad de que una banda enemiga vaya a por ti cada día"), _G_RESPETO, tr("Por ciento. Se avisa antes."), 0, 100),
    "enemigas_gente": (tr("Cuántos vienen"), _G_RESPETO, "", 0, 10),
    "charla_lealtad": (tr("Lealtad que sube con una charla"), _G_GENTE, _L, 0, 100), "ronda_euros": (tr("Lo que cuesta una ronda"), _G_GENTE, _E, 0, 100000),
    "ronda_lealtad": (tr("Lealtad que sube con una ronda, a todos"), _G_GENTE, _L, 0, 100), "ronda_respeto": (tr("Respeto que sube con una ronda"), _G_GENTE, _R, 0, 100),
    "apuro_pct": (tr("Probabilidad de que alguien tenga un apuro cada día"), _G_GENTE, _P, 0, 100), "apuro_no": (tr("Lealtad que baja al no ayudarle"), _G_GENTE, _L, 0, 100),
    "leal": (tr("Lealtad desde la que te seguiría contra el jefe"), _G_GENTE, _L, 1, 100),
    "refuerzos_espera": (tr("Días entre una llamada a los tuyos y otra"), _G_GENTE, _D, 0, 60),
    "irse_base": (tr("Precio de irse en paz"), _G_SALIR, _E, 0, 1000000), "irse_por_rango": (tr("Y por cada rango que hayas subido"), _G_SALIR, _E, 0, 1000000),
    "irse_rep": (tr("Lo que os lleváis peor al irte en paz"), _G_SALIR, _REP, 0, 200), "fuga_rep": (tr("Lo que os lleváis peor al irte sin pagar, por traición o si falla el golpe"), _G_SALIR, _REP, 0, 200),
    "fuga_gente": (tr("Cuántos vienen a buscarte entonces"), _G_SALIR, tr("Con cero, nadie."), 0, 10), "expulsion_rep": (tr("Lo que os lleváis peor si te echan"), _G_SALIR, _REP, 0, 200),
    "represalia_horas": (tr("Horas que tardan en venir"), _G_SALIR, tr("Horas del reloj del juego."), 1, 200),
    "golpe_rango": (tr("Rangos que hay que haber subido para el golpe"), _G_GOLPE, tr("Con 3, desde el cuarto rango."), 0, 20),
    "golpe_leales": (tr("Compañeros leales que hacen falta"), _G_GOLPE, "", 0, 20), "golpe_base": (tr("Posibilidades de partida"), _G_GOLPE, _P, 0, 100),
    "golpe_por_leal": (tr("Posibilidades que suma cada leal"), _G_GOLPE, tr("Por ciento. Su carácter lo cambia."), 0, 100),
    "golpe_por_respeto": (tr("Posibilidades que suma cada punto de respeto"), _G_GOLPE, _P, 0, 5),
    "golpe_min": (tr("Posibilidades, como poco"), _G_GOLPE, _P, 0, 100), "golpe_max": (tr("Y como mucho"), _G_GOLPE, _P, 1, 100),
    "sospecha_aviso": (tr("Sospecha del jefe con la que te avisan"), _G_GOLPE, tr("De 0 a 100. Con 100, después del aviso, te descubre."), 1, 99),
    "sospecha_dia": (tr("Sospecha que baja cada día"), _G_GOLPE, "", 0, 100),
    "guardias_min": (tr("Gente del jefe a las bravas, con todo a favor"), _G_GOLPE, "", 0, 20), "guardias_max": (tr("Y con todo en contra"), _G_GOLPE, "", 1, 20),
    "barrios_max": (tr("Barrios de la banda que te quedas, como mucho"), _G_GOLPE, tr("Los demás se los reparten las otras bandas."), 1, 50),
    "caja_tomada": (tr("Lo que hay en su caja"), _G_GOLPE, tr("En euros. Pasa a la caja de tu banda."), 0, 1000000), "fama_golpe": (tr("Fama que ganas al quedártela"), _G_GOLPE, "", 0, 100),
    "suave_gana": (tr("Suave: lo que se gana"), _G_RITMO, _V, 0.1, 10), "suave_pierde": (tr("Suave: lo que se pierde, y los plazos al revés"), _G_RITMO, _V, 0.1, 10),
    "exigente_gana": (tr("Exigente: lo que se gana"), _G_RITMO, _V, 0.1, 10), "exigente_pierde": (tr("Exigente: lo que se pierde, y los plazos al revés"), _G_RITMO, _V, 0.1, 10),
    "historias": (tr("No admitir mientras haya una historia a medias con esa banda"), _G_ENTRAR, tr("1, sí; 0, no."), 0, 1),
}
_LISTAS = {
    "admiten_siempre": (tr("Bandas que admiten aunque salgan en una historia a medias"), _G_ENTRAR, tr("El nombre de cada una, una por línea.")),
    "admiten_nunca": (tr("Bandas que nunca admiten a nadie"), _G_ENTRAR, tr("El nombre de cada una, una por línea. Para las bandas de la historia de un mod en las que no se pueda entrar.")),
    "tipos_cuartel": (tr("Tipos de lugar donde tienen el cuartel"), _G_ENTRAR, tr("Uno por línea: bar, taberna, taller... Si en su barrio no hay ninguno, otro sitio del barrio.")),
    "tipos_invita": (tr("Tipos de lugar donde te invitan en persona"), _G_ENTRAR, tr("Uno por línea.")),
}
_FR = {
    "frases_invita_movil": (tr("Te invitan por el móvil"), "{banda}, {jefe}, {motivo}"), "frases_invita_persona": (tr("Te invitan en persona"), "{banda}, {jefe}, {lugar}, {motivo_m}"),
    "frases_motivo_robo": (tr("Por qué: robas bien"), ""), "frases_motivo_disparo": (tr("Por qué: peleas bien"), ""), "frases_motivo_escape": (tr("Por qué: escapas bien"), ""),
    "frases_motivo_fama": (tr("Por qué: tu fama"), ""), "frases_aceptas": (tr("Aceptas"), "{banda}, {jefe}, {lugar}"), "frases_rechazas": (tr("Rechazas"), "{banda}"),
    "frases_luego": (tr("Lo dejas para luego"), "{dia}"), "frases_caduca": (tr("La invitación caduca"), "{banda}"), "frases_presentas": (tr("Te presentas"), "{banda}, {jefe}, {lugar}"),
    "frases_dentro": (tr("Entras"), "{banda}, {jefe}, {rango}"), "frases_dentro_con_banda": (tr("Entras y ya tenías banda"), "{mia}"),
    "frases_barrio_nuevo": (tr("La banda no tenía barrio y se queda uno"), "{banda}, {barrio}"), "frases_enemigas": (tr("Con quién vas ahora"), "{bandas}"),
    "frases_prueba_mal": (tr("La prueba sale mal"), "{dia}"), "frases_ascenso": (tr("Subes de rango"), "{banda}, {jefe}, {rango}"),
    "frases_cumplido": (tr("Un encargo cumplido"), "{banda}, {parte}, {euros}"), "frases_fallado": (tr("Un encargo a medias"), "{banda}"), "frases_con": (tr("Alguien va contigo"), "{n}"),
    "frases_reparto": (tr("Repartes con quien fue contigo"), "{n}, {euros}"), "frases_cae": (tr("Cae quien iba contigo"), "{n}"),
    "frases_deuda": (tr("Te piden su parte"), "{euros}, {banda}, {dia}, {lugar}"), "frases_deuda_tarde": (tr("Se pasa el plazo"), "{euros}, {banda}"),
    "frases_entregas": (tr("Entregas la parte"), "{euros}, {jefe}, {banda}"), "frases_paga": (tr("La paga del día"), "{banda}, {rango}, {euros}"),
    "frases_respeto_bajo": (tr("Aviso de que te van a echar"), "{banda}, {dia}"), "frases_salvado": (tr("Recuperas el respeto"), "{banda}"),
    "frases_inactivo": (tr("Llevas días sin aparecer"), "{dias}, {banda}"), "frases_expulsado": (tr("Te echan"), "{banda}"),
    "frases_traicion_aviso": (tr("Tumbas a uno de los tuyos: aviso"), "{banda}"), "frases_traicion": (tr("Te echan por traición"), "{banda}"),
    "frases_rival": (tr("Tumbas a un enemigo de la banda"), "{rival}, {banda}"), "frases_enemigas_vienen": (tr("Aviso: una banda enemiga te busca"), "{rival}, {banda}"),
    "frases_barrio_mio": (tr("No puedes conquistar el barrio de tu banda"), "{barrio}, {banda}"), "frases_retira": (tr("Tu banda se retira de un barrio tuyo"), "{banda}"),
    "frases_retraso": (tr("La patrulla tarda más en su barrio"), "{banda}"), "frases_refuerzos": (tr("Acuden los tuyos"), "{banda}, {gente}"), "frases_ronda": (tr("Invitas a una ronda"), "{euros}"),
    "frases_apuro_si": (tr("Ayudas a un compañero"), "{n}, {euros}"), "frases_apuro_no": (tr("No le ayudas"), "{n}"),
    "frases_irse_paz": (tr("Te vas pagando"), "{euros}, {jefe}, {banda}"), "frases_irse_fuga": (tr("Te vas sin pagar"), "{banda}"),
    "frases_otra_vida": (tr("Tu otra vida se queda con la banda"), "{banda}, {n}"), "frases_sospecha": (tr("El jefe sospecha: aviso"), "{jefe}"),
    "frases_descubierto": (tr("El jefe te descubre"), "{jefe}, {banda}"), "frases_preparativo": (tr("Un preparativo hecho"), "{que}, {pct}"),
    "frases_golpe_empieza": (tr("Empieza el golpe a las bravas"), "{banda}, {jefe}, {gente}, {cuantos}"), "frases_voto_bien": (tr("La votación sale"), "{jefe}"),
    "frases_voto_mal": (tr("La votación no sale"), "{jefe}, {banda}"), "frases_golpe_mal": (tr("El golpe no sale"), "{jefe}, {banda}"), "frases_golpe_bien": (tr("El golpe sale"), "{jefe}, {banda}"),
    "frases_tomada_sola": (tr("Pasa a ser tu banda"), "{banda}, {barrios}, {gente}"), "frases_tomada_unida": (tr("Se une a la que ya tienes"), "{banda}, {mia}, {barrios}, {gente}"),
    "frases_no_caben": (tr("No caben todos"), "{n}"), "frases_resto_barrios": (tr("Los barrios que no te quedas"), "{banda}"),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and maximo > 10
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie) if entero else serie))
    for k in AJ._l:
        if k in _LISTAS:
            e, grupo, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=grupo))
        else:
            e, huecos = _FR[k]
            campos.append(c(k, e, "textos", _UNA + (tr(" Huecos: ") + huecos + "." if huecos else "") + tr(" [o|a] cambia según seas protagonista hombre o mujer."), grupo=tr("Frases")))
    return campos


def _nombre(d):
    return str(d.get("nombre", d.get("id", "?")))


_ID = c("id", tr("Identificador"), req=True, ayuda=tr("Con el de una entrada que ya existe, la de tu mod la sustituye."))
_TIPOS = [("robo", tr("robar un vehículo y entregarlo")), ("sigilo", tr("entrar sin que te oigan y sacar algo")), ("cobro", tr("cobrar una deuda sin matar al moroso")),
          ("reparto", tr("repartir por varios sitios")), ("despiste", tr("llevarse a la policía detrás")), ("escolta", tr("acompañar a alguien")), ("vigilancia", tr("vigilar un sitio")),
          ("defensa", tr("defender el barrio de la banda")), ("ajuste", tr("pelear con una banda enemiga"))]
_VALORA = [("robo", tr("robar")), ("disparo", tr("pelear")), ("escape", tr("escapar"))]


def _es(*tipos):
    return lambda d: d.get("tipo") in tipos


ESQUEMAS = {
    "ajuste_banda_ajena": {"titulo": tr("Entrar en una banda: números y frases"), "resumen": lambda d: tr("Invitan al {a} por ciento cada día").format(a=d.get("invita_pct", 25)), "campos": _campos()},
    "banda_ajena_rango": {"titulo": tr("Rango de una banda"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre, en masculino"), req=True), c("nombre_f", tr("Nombre, en femenino"), req=True), c("ayuda", tr("Ayuda"), ayuda=tr("Lo que da el rango. Se dice al subir y con F1.")),
        c("puntos", tr("Méritos que hacen falta"), "entero", tr("Los rangos se ordenan por este número; el primero, con 0."), minimo=0, maximo=100000, defecto=0),
        c("respeto", tr("Respeto que hace falta"), "entero", _R, minimo=0, maximo=100, defecto=0), c("paga", tr("Paga diaria"), "entero", _E, minimo=0, maximo=100000, defecto=0),
        c("parte_pct", tr("Parte que se queda la banda"), "entero", _P, minimo=0, maximo=100, defecto=30),
        c("apoyo", tr("Compañeros que acuden si les llamas"), "entero", minimo=0, maximo=10, defecto=0),
        c("retraso", tr("Segundos que tarda de más la patrulla en su barrio"), "entero", minimo=0, maximo=120, defecto=0)]},
    "banda_ajena_encargo": {"titulo": tr("Encargo de una banda"), "resumen": lambda d: _nombre(d) + ", " + dict(_TIPOS).get(d.get("tipo"), "?"), "campos": [
        _ID, c("nombre", tr("Nombre"), req=True), c("tipo", tr("Cómo se juega"), "opcion", ops=_TIPOS, defecto="reparto", req=True),
        c("rango", tr("Rango desde el que sale"), ayuda=tr("El identificador del rango: recadero, miembro, veterano, encargado o mano_derecha.")),
        c("euros", tr("Lo que da"), "entero", tr("En euros, antes de quitar la parte de la banda."), minimo=0, maximo=1000000, defecto=400),
        c("puntos", tr("Méritos que da"), "entero", minimo=0, maximo=1000, defecto=5), c("respeto", tr("Respeto que da"), "entero", _R, minimo=0, maximo=100, defecto=4),
        c("valora", tr("Lo que demuestra"), "opcion", tr("Para elegir la prueba de entrada de cada banda."), ops=_VALORA, defecto="robo"),
        c("prueba", tr("Vale como prueba de entrada"), "si_no"),
        c("gente", tr("Cuántos enemigos o vigilantes"), "entero", si=_es("sigilo", "cobro", "defensa", "ajuste"), minimo=1, maximo=12, defecto=3),
        c("busqueda", tr("Nivel de búsqueda"), "entero", si=_es("robo", "despiste"), minimo=0, maximo=5, defecto=1),
        c("segundos", tr("Segundos que hay que aguantar"), "entero", si=_es("vigilancia", "despiste"), minimo=15, maximo=300, defecto=45),
        c("paradas", tr("Cuántas paradas"), "entero", si=_es("reparto"), minimo=1, maximo=8, defecto=3),
        c("limite", tr("Segundos para el reparto"), "entero", tr("Con cero, sin límite."), si=_es("reparto"), minimo=0, maximo=3600, defecto=600),
        c("objeto", tr("Lo que hay que sacar"), si=_es("sigilo")),
        c("modelos", tr("Vehículos que se piden"), "textos", tr("El identificador de cada modelo, uno por línea. Vacío, los de los encargos del desguace."), si=_es("robo")),
        c("textos", tr("Lo que se dice al empezar"), "textos", _UNA + tr(" Huecos: ") + "{banda}, {jefe}, {lugar}, {base}, {coche}, {rival}, {n}, {destino}.", req=True),
        c("vuelta", tr("Lo que se dice en el segundo paso"), ayuda=tr("Con los mismos huecos."), req=True)]},
    "banda_ajena_caracter": {"titulo": tr("Carácter de un compañero"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre, en masculino"), req=True, ayuda=tr("Va detrás de su nombre: «Lola Ríos, ambiciosa».")), c("nombre_f", tr("Nombre, en femenino"), req=True),
        c("charla", tr("Lo que le gusta hablar"), "decimal", _V, minimo=0, maximo=10, defecto=1.0), c("reparto", tr("Lo que le importa el dinero"), "decimal", _V, minimo=0, maximo=10, defecto=1.0),
        c("encargo", tr("Lo que valora ir contigo a un encargo"), "decimal", _V, minimo=0, maximo=10, defecto=1.0), c("golpe", tr("Lo que aporta en el golpe al jefe"), "decimal", _V, minimo=0, maximo=10, defecto=1.0),
        c("frases", tr("Lo que cuenta al charlar"), "textos", _UNA + tr(" Huecos: ") + "{n}, {banda}, {jefe}.", req=True)]},
    "banda_ajena_apuro": {"titulo": tr("Apuro de un compañero"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Lo que le pasa"), req=True, ayuda=tr("Una frase con el hueco {n}, su nombre.")), c("euros", tr("Lo que cuesta ayudarle"), "entero", _E, minimo=0, maximo=100000, defecto=250),
        c("lealtad", tr("Lealtad que sube"), "entero", _L, minimo=0, maximo=100, defecto=8)]},
    "banda_ajena_preparativo": {"titulo": tr("Preparativo del golpe al jefe"), "resumen": _nombre, "campos": [
        _ID, c("nombre", tr("Nombre"), req=True), c("ayuda", tr("Ayuda"), ayuda=tr("La que se lee con F1.")),
        c("tipo", tr("Cómo se hace"), "opcion", ops=[("", tr("pagando y dejando pasar el tiempo")), ("vigilar", tr("jugando: vigilar al jefe sin que te vean"))], defecto=""),
        c("segundos", tr("Segundos de vigilancia"), "entero", si=_es("vigilar"), minimo=15, maximo=300, defecto=45),
        c("euros", tr("Lo que cuesta"), "entero", _E, minimo=0, maximo=1000000, defecto=0), c("horas", tr("Horas que pasan"), "entero", minimo=0, maximo=24, defecto=0),
        c("suma", tr("Posibilidades que suma"), "entero", _P, minimo=0, maximo=100, defecto=10), c("sospecha", tr("Sospecha que levanta"), "entero", minimo=0, maximo=100, defecto=10)]},
    "banda_ajena_perfil": {"titulo": tr("Cómo es una banda por dentro"), "resumen": _nombre, "campos": [
        c("id", tr("Identificador de la banda"), req=True, ayuda=tr("El mismo de la sección de bandas: calaveras, lagartos... La que no esté tiene lo suyo, siempre igual en cada partida.")),
        c("valora", tr("Lo que valora"), "textos", tr("Uno por línea: robo, disparo o escape.")),
        c("enemigas", tr("Con quién se lleva mal"), "textos", tr("El identificador o el nombre de cada banda, uno por línea.")),
        c("lema", tr("Lo que se dice de ella"), ayuda=tr("Se lee con F1 en la lista de bandas."))]},
}

SECCIONES = [("banda_ajena", tr("Entrar en una banda: números y frases"), "ajuste_banda_ajena"),
             ("banda_ajena_rangos", tr("Entrar en una banda: los rangos"), "banda_ajena_rango"),
             ("banda_ajena_encargos", tr("Entrar en una banda: los encargos"), "banda_ajena_encargo"),
             ("banda_ajena_caracteres", tr("Entrar en una banda: los caracteres de tus compañeros"), "banda_ajena_caracter"),
             ("banda_ajena_apuros", tr("Entrar en una banda: los apuros de tus compañeros"), "banda_ajena_apuro"),
             ("banda_ajena_preparativos", tr("Entrar en una banda: los preparativos del golpe al jefe"), "banda_ajena_preparativo"),
             ("banda_ajena_perfiles", tr("Entrar en una banda: cómo es cada banda"), "banda_ajena_perfil")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "asociacion_bandas"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
