"""Esquema del editor para el mar (data/datos/mar_abierto.json): lo que se dice de lo que pescas (juego/pesca_capturas.py), alta
mar (juego/mar_abierto.py) y las tripulaciones piratas (juego/piratas.py). También, los kilos y los centímetros de cada pez, y
lo que dicen de alta mar las localidades y los lugares."""
from juego.i18n import tr
from juego import mar_abierto, pesca_capturas, piratas_datos
from .esquema_policia_equipo import _campos_de, c

_G_PIEZA = tr("Cómo sale cada pieza")
_G_PIZARRA = tr("La pizarra de la lonja")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_CAPTURAS = {
    "suerte_min": (tr("El más pequeño: por cuánto se multiplica su valor"), _G_PIEZA, tr("Es también el que menos pesa de su especie."), 0.1, 10),
    "suerte_max": (tr("El más grande: por cuánto se multiplica su valor"), _G_PIEZA, tr("Es también el que más pesa de su especie."), 0.1, 10),
    "marca_min": (tr("El récord de la lonja: lo más fácil de batir"), _G_PIZARRA, tr("Entre 0, el más pequeño de la especie, y 1, el más grande. Cada partida sortea el suyo."), 0, 1),
    "marca_max": (tr("El récord de la lonja: lo más difícil de batir"), _G_PIZARRA, tr("Entre 0 y 1."), 0, 1),
    "premio_veces": (tr("El premio: veces el valor de la pieza"), _G_PIZARRA, "", 0, 100),
    "premio_min": (tr("El premio más pequeño"), _G_PIZARRA, tr("En euros."), 0, 100000),
    "premio_prestigio": (tr("El prestigio que da"), _G_PIZARRA, "", 0, 100),
}
_ET_CAPTURAS = {"frases_pican": tr("Cuando pican"), "frases_primera": tr("La primera de su especie"), "frases_record": tr("Bates tu récord"), "frases_pizarra": tr("Bates el récord de la lonja")}

_G_PASO = tr("Pasar de un mar a otro")
_G_MAR = tr("Cómo está la mar")
_G_OLAS = tr("Las olas")
_G_GASOLEO = tr("El gasóleo y el remolque")
_G_VOLVER = tr("La radiobaliza de la costa")
_G_PESCA = tr("La pesca en alta mar")
_PCT = tr("Por ciento.")
_EUR = tr("En euros.")
_SEG = tr("En segundos de juego real, no del reloj de la partida.")
_MAR = {
    "margen_paso": (tr("Metros que entras en el otro mar al cruzar"), _G_PASO, "", 5, 200),
    "aviso_borde": (tr("Metros del borde en que se avisa de que empieza alta mar"), _G_PASO, "", 0, 1000),
    "aviso_cartas": (tr("Metros del final de alta mar en que se avisa"), _G_PASO, "", 0, 2000),
    "minutos_min": (tr("Lo menos que dura la mar como está"), _G_MAR, tr("En minutos del reloj del juego."), 5, 1440),
    "minutos_max": (tr("Lo más que dura la mar como está"), _G_MAR, tr("En minutos del reloj del juego."), 5, 2880),
    "aviso_minutos": (tr("Con cuánto tiempo se avisa de lo que viene"), _G_MAR, tr("En minutos del reloj del juego."), 0, 600),
    "lejos_metros": (tr("Metros de la costa a los que ya es estar lejos"), _G_MAR, tr("Cuanto más lejos, más fácil es que la mar empeore."), 100, 20000),
    "sube_pct": (tr("Probabilidad de que la mar vaya a más"), _G_MAR, _PCT, 1, 100),
    "sube_lejos_pct": (tr("Lo que sube esa probabilidad estando lejos"), _G_MAR, _PCT, 0, 100),
    "ola_cada_gruesa": (tr("Segundos entre olas con mar gruesa"), _G_OLAS, _SEG, 3, 600),
    "ola_cada_temporal": (tr("Segundos entre olas con temporal"), _G_OLAS, _SEG, 3, 600),
    "ola_aviso": (tr("Segundos desde que se avisa de la ola hasta que rompe"), _G_OLAS, _SEG, 0.5, 30),
    "ola_dano_gruesa": (tr("Daño de una ola de costado, con mar gruesa"), _G_OLAS, tr("De popa, menos de la mitad; de proa y despacio, nada."), 0, 200),
    "ola_dano_temporal": (tr("Daño de una ola de costado, con temporal"), _G_OLAS, "", 0, 200),
    "ola_velocidad": (tr("Velocidad hasta la que una ola de proa no hace daño"), _G_OLAS, tr("En metros por segundo."), 1, 60),
    "ola_giro": (tr("Grados que te desvía una ola de costado"), _G_OLAS, "", 0, 180),
    "ola_duro": (tr("Por cuánto se multiplica el daño en el grado duro"), _G_OLAS, "", 1, 10),
    "deposito": (tr("Litros del depósito de un barco que no dice los suyos"), _G_GASOLEO, "", 5, 5000),
    "reserva_vuelta": (tr("Margen con que se avisa de que el gasóleo da justo para volver"), _G_GASOLEO, tr("1,3 es avisar cuando queda para la vuelta y un tercio más."), 1, 5),
    "ritmo_cuenta": (tr("Ritmo con que se calcula hasta dónde llega el gasóleo"), _G_GASOLEO, tr("De 0, muy despacio, a 1, a toda máquina."), 0.1, 1),
    "faro_litro": (tr("El litro de gasóleo en el barco faro"), _G_GASOLEO, _EUR, 0.1, 100),
    "abrigo_metros": (tr("Metros del barco faro o de un muelle en que no rompen las olas"), _G_OLAS, "", 5, 1000),
    "espera_horas": (tr("Horas que se espera al abrigo"), _G_MAR, "", 1, 48),
    "baliza_cada": (tr("Segundos entre los toques de la radiobaliza"), _G_VOLVER, _SEG, 1, 120),
    "baliza_siempre": (tr("Segundos entre los toques, con «seguida»"), _G_VOLVER, _SEG, 1, 120),
    "voz_cada": (tr("Segundos entre las veces que se dice, con «seguida»"), _G_VOLVER, _SEG, 5, 600),
    "remolque_km": (tr("El remolque: lo que cuesta cada kilómetro"), _G_GASOLEO, _EUR, 0, 100000),
    "remolque_base": (tr("El remolque: lo que cuesta salir"), _G_GASOLEO, _EUR, 0, 100000),
    "pesca_banco": (tr("En un banco de pesca, por cuánto se multiplican los peces de valor"), _G_PESCA, "", 1, 20),
    "pesca_banco_metros": (tr("Metros que abarca un banco de pesca"), _G_PESCA, "", 10, 2000),
    "pesca_mar_pct": (tr("Lo que tardan de más en picar por cada grado de mala mar"), _G_PESCA, _PCT, 0, 300),
}
_ET_MAR = {"frases_entra": tr("Sales a alta mar"), "frases_explica": tr("La primera vez, cómo va"), "frases_vuelve": tr("Vuelves al mar de la costa"), "frases_borde": tr("Te acercas al borde"),
           "frases_cartas": tr("El final de alta mar"), "frases_cartas_cerca": tr("Te acercas al final"), "frases_costa": tr("Las rocas de la costa"), "frases_viene_sube": tr("Se acerca mala mar"),
           "frases_viene_baja": tr("La mar irá a menos"), "frases_cambia": tr("La mar ha cambiado"), "frases_olas": tr("Cómo se pasan las olas"), "frases_ola_bien": tr("Una ola de proa y despacio"),
           "frases_ola_regular": tr("Una ola de proa y deprisa"), "frases_ola_popa": tr("Una ola por la popa"), "frases_ola_mal": tr("Una ola de costado"), "frases_gasoil": tr("El gasóleo da justo para volver"),
           "frases_gasoil_faro": tr("El gasóleo solo llega al barco faro"), "frases_lleno": tr("Repostas en el barco faro"), "frases_espera": tr("Esperas al abrigo"), "frases_remolque": tr("Te remolcan")}
_HU_MAR = {"frases_viene_sube": "{mar}", "frases_cambia": "{mar}", "frases_gasoil": "{costa}", "frases_gasoil_faro": "{costa}, {faro}", "frases_lleno": "{litros}, {euros}", "frases_espera": "{horas}, {mar}",
           "frases_remolque": "{lugar}, {euros}"}

_G_ENTRAR = tr("Entrar en la tripulación")
_G_LEALTAD = tr("La lealtad y los méritos")
_G_REPARTO = tr("El reparto y lo que te guardas")
_G_MANDAR = tr("La votación para mandar")
_G_IRSE = tr("Irse, o entregarlos")
_G_PEAJE = tr("El peaje, sin ser de ellos")
_PIRATAS = {
    "ronda_precio": (tr("Invitar a una ronda en la taberna"), _G_ENTRAR, _EUR, 0, 100000),
    "ronda_pct": (tr("Probabilidad de que te hablen de ellos, sin fama"), _G_ENTRAR, _PCT, 1, 100),
    "ronda_fama_pct": (tr("Lo que suma cada punto de fama"), _G_ENTRAR, _PCT, 0, 20),
    "prueba_dias": (tr("Días para pasar la prueba"), _G_ENTRAR, "", 1, 365),
    "lealtad_inicio": (tr("Lealtad al entrar"), _G_LEALTAD, tr("De 0 a 100."), 1, 100),
    "lealtad_golpe": (tr("Lealtad por un golpe que sale bien"), _G_LEALTAD, "", 0, 100),
    "lealtad_fallo": (tr("Lealtad que quita un golpe que sale mal"), _G_LEALTAD, "", 0, 100),
    "lealtad_dejar": (tr("Lealtad que quita dejar ir un barco"), _G_LEALTAD, "", 0, 100),
    "lealtad_entrega": (tr("Lealtad por entregar el botín entero"), _G_LEALTAD, "", 0, 100),
    "lealtad_ocioso": (tr("Lealtad que se pierde cada día sin aparecer"), _G_LEALTAD, "", 0, 100),
    "dias_ocioso": (tr("Días sin aparecer hasta que empieza a bajar"), _G_LEALTAD, "", 1, 365),
    "aviso_lealtad": (tr("Lealtad con la que te avisan de que te echan"), _G_LEALTAD, "", 1, 99),
    "aviso_dias": (tr("Días que te dan para arreglarlo"), _G_LEALTAD, "", 1, 60),
    "convidar_precio": (tr("Pagar una ronda a la tripulación"), _G_LEALTAD, _EUR, 0, 100000),
    "convidar_lealtad": (tr("Lealtad que da esa ronda"), _G_LEALTAD, "", 1, 100),
    "charla_lealtad": (tr("Aprecio que da un rato con un compañero"), _G_LEALTAD, "", 1, 100),
    "charla_cada": (tr("Días entre un rato y otro con el mismo"), _G_LEALTAD, "", 1, 60),
    "golpes_dia": (tr("Golpes al día, como mucho"), _G_LEALTAD, "", 1, 50),
    "meritos_golpe": (tr("Méritos por cada golpe"), _G_LEALTAD, "", 1, 1000),
    "meritos_euros": (tr("Euros de botín por cada mérito de más"), _G_LEALTAD, "", 1, 100000),
    "caracter_parte": (tr("Lo que cambia tu parte según sea quien manda"), _G_REPARTO, tr("Por ciento: se suma si es justo y se resta si es codicioso."), 0, 50),
    "esconder_sospecha": (tr("Sospecha por cada punto que te guardas"), _G_REPARTO, "", 0, 10),
    "esconder_pillado": (tr("Probabilidad de que te pillen, por punto de sospecha"), _G_REPARTO, "", 0, 1),
    "pillado_lealtad": (tr("Lealtad que pierdes si te pillan"), _G_REPARTO, "", 0, 100),
    "sospecha_baja": (tr("Sospecha que se va cada día"), _G_REPARTO, "", 0, 100),
    "sospecha_codicioso": (tr("Por cuánto se multiplica la sospecha si quien manda es codicioso"), _G_REPARTO, "", 1, 10),
    "votar_pct": (tr("Probabilidad de que te vote un compañero que no te aprecia"), _G_MANDAR, _PCT, 0, 100),
    "votar_dias": (tr("Días hasta poder pedir otra votación"), _G_MANDAR, "", 1, 365),
    "votar_compa": (tr("Lo que suma a su voto cada punto de aprecio"), _G_MANDAR, _PCT, 0, 5),
    "votar_pierde": (tr("Lealtad que quita perder la votación"), _G_MANDAR, "", 0, 100),
    "salida_precio": (tr("Irse en paz, por cada rango"), _G_IRSE, _EUR, 1, 1000000),
    "salida_lealtad": (tr("Lealtad con la que no te cobran por irte"), _G_IRSE, "", 1, 101),
    "veto_dias": (tr("Días sin poder volver, si acaba mal"), _G_IRSE, "", 1, 3650),
    "venganza_dias": (tr("Días hasta que empiezan a buscarte"), _G_IRSE, "", 1, 365),
    "venganza_pct": (tr("Probabilidad de que vengan, cada día"), _G_IRSE, _PCT, 0, 100),
    "venganza_gente": (tr("Cuántos vienen"), _G_IRSE, "", 1, 10),
    "trato_golpes": (tr("Golpes que hay que haber dado para poder entregarlos"), _G_IRSE, "", 1, 100),
    "trato_paga": (tr("La recompensa por entregarlos"), _G_IRSE, _EUR, 1, 10000000),
    "trato_prestigio": (tr("El prestigio que da entregarlos"), _G_IRSE, "", 0, 100),
    "trato_fama": (tr("La fama que quita entregarlos"), _G_IRSE, "", 0, 100),
    "limpio_precio": (tr("Untar al cabo de la guardia costera"), _G_IRSE, _EUR, 0, 1000000),
    "limpio_dias": (tr("Días que mira a otro lado"), _G_IRSE, "", 1, 365),
    "peaje_min_seg": (tr("Lo menos que tardan en salirte al paso"), _G_PEAJE, _SEG, 10, 7200),
    "peaje_max_seg": (tr("Lo más que tardan en salirte al paso"), _G_PEAJE, _SEG, 10, 7200),
    "peaje_pct": (tr("El peaje, sobre lo que llevas encima"), _G_PEAJE, _PCT, 0, 100),
    "peaje_min": (tr("El peaje más bajo"), _G_PEAJE, _EUR, 1, 100000),
    "peaje_max": (tr("El peaje más alto"), _G_PEAJE, _EUR, 1, 1000000),
    "peaje_dia": (tr("Veces al día, como mucho"), _G_PEAJE, "", 1, 50),
    "banda_baja": (tr("Días de baja de uno de tu banda herido en un asalto"), _G_LEALTAD, "", 0, 60),
}
_ET_PIRATAS = {"frases_rumor": tr("En la taberna: aún no se fían"), "frases_contacto": tr("En la taberna: te dicen dónde"), "frases_contacto_mar": tr("En alta mar: te dicen dónde"), "frases_alto": tr("No te dejan atracar"),
               "frases_capitan": tr("Quien manda te recibe"), "frases_prueba": tr("En qué consiste la prueba"), "frases_dentro": tr("Entras"), "frases_prueba_tarde": tr("Se acabó el plazo de la prueba"),
               "frases_ascenso": tr("Subes de rango"), "frases_reparto": tr("El reparto"), "frases_escondes": tr("Te guardas algo y no lo notan"), "frases_pillado": tr("Te pillan guardándote algo"),
               "frases_ocioso": tr("Hace días que no apareces"), "frases_aviso": tr("Aviso de que te echan"), "frases_aviso_fin": tr("Ya no te echan"), "frases_fuera": tr("Te echan"),
               "frases_salida": tr("Te vas pagando"), "frases_salida_amigos": tr("Te vas sin pagar, con aprecio"), "frases_salida_bravas": tr("Te vas por las bravas"), "frases_charla": tr("Un rato con un compañero"),
               "frases_convidas": tr("Pagas una ronda"), "frases_voto_si": tr("Ganas la votación"), "frases_voto_no": tr("Pierdes la votación"), "frases_entregas": tr("Los entregas"),
               "frases_entregas_ojo": tr("Alguno ha escapado"), "frases_trato_poco": tr("Aún no sabes bastante"), "frases_limpio": tr("El cabo mira a otro lado"), "frases_venganza": tr("Vienen a por ti"),
               "frases_placa": tr("Saben que eres policía"), "frases_peaje": tr("Una lancha te sale al paso"), "frases_peaje_cogido": tr("Te piden el peaje"), "frases_peaje_paga": tr("Pagas el peaje"),
               "frases_peaje_sin": tr("No tienes para el peaje"), "frases_peaje_ganas": tr("Les plantas cara y ganas"), "frases_peaje_pierdes": tr("Les plantas cara y pierdes"),
               "frases_peaje_escapas": tr("Dejas atrás la lancha"), "frases_vengados": tr("Te reconocen los que traicionaste")}
_TC = "{tripulacion}, {capitan}"
_HU_PIRATAS = {"frases_rumor": _TC, "frases_contacto": _TC, "frases_contacto_mar": _TC, "frases_capitan": _TC, "frases_prueba": "{dias}", "frases_dentro": _TC + ", {rango}, {parte}", "frases_prueba_tarde": _TC,
               "frases_ascenso": "{capitan}, {rango}, {parte}", "frases_reparto": "{valor}, {parte}, {capitan}", "frases_escondes": "{escondido}, {capitan}", "frases_pillado": "{escondido}, {capitan}",
               "frases_ocioso": _TC + ", {dias}", "frases_aviso": _TC + ", {dias}", "frases_aviso_fin": _TC, "frases_fuera": _TC, "frases_salida": _TC + ", {euros}", "frases_salida_amigos": _TC,
               "frases_salida_bravas": _TC, "frases_charla": "{nombre}", "frases_voto_si": _TC + ", {parte}", "frases_voto_no": "{n}, {dias}, {capitan}", "frases_entregas": _TC + ", {euros}",
               "frases_limpio": "{dias}", "frases_venganza": "{tripulacion}", "frases_placa": _TC, "frases_peaje": "{situar}", "frases_peaje_cogido": "{euros}", "frases_peaje_paga": "{euros}",
               "frases_peaje_pierdes": "{euros}", "frases_vengados": "{tripulacion}"}

_G_GRADO = tr("Lo que cambia el grado")
_G_ABORDAR = tr("Abordar un barco")
_G_ASALTO = tr("El asalto en cubierta")
_G_FARDOS = tr("El contrabando de fardos")
_G_BULTOS = tr("La carga a la deriva")
_G_PATRULLA = tr("La patrullera que te persigue")
_MPS = tr("En metros por segundo.")
_GOLPES = {
    "tope_segundos": (tr("Lo más que dura un golpe"), _G_GRADO, _SEG, 60, 7200),
    "suave_pct": (tr("El botín y el riesgo en suave"), _G_GRADO, _PCT, 1, 500),
    "duro_pct": (tr("El botín y el riesgo en duro"), _G_GRADO, _PCT, 1, 500),
    "azar_botin_pct": (tr("Lo que puede variar el botín"), _G_GRADO, _PCT, 0, 90),
    "presa_cerca": (tr("Lo más cerca que aparece el barco"), _G_ABORDAR, tr("En metros."), 50, 2000),
    "presa_lejos": (tr("Lo más lejos que aparece el barco"), _G_ABORDAR, tr("En metros."), 50, 3000),
    "presa_ritmo_pct": (tr("Lo más deprisa que va, respecto al tuyo"), _G_ABORDAR, _PCT, 5, 95),
    "presa_vira_min": (tr("Lo menos que tarda en virar"), _G_ABORDAR, _SEG, 2, 300),
    "presa_vira_max": (tr("Lo más que tarda en virar"), _G_ABORDAR, _SEG, 2, 300),
    "costado_metros": (tr("Metros a los que ya estás al costado"), _G_ABORDAR, "", 5, 100),
    "costado_vel": (tr("Diferencia de velocidad que se admite"), _G_ABORDAR, _MPS, 1, 30),
    "costado_segundos": (tr("Segundos que hay que aguantar al costado"), _G_ABORDAR, _SEG, 0.1, 30),
    "presa_pierde": (tr("Metros a los que se te escapa"), _G_ABORDAR, "", 100, 5000),
    "alarma_metros": (tr("Metros a los que se da cuenta de que le sigues"), _G_ABORDAR, "", 20, 1000),
    "alarma_segundos": (tr("Segundos hasta que pide ayuda por la radio"), _G_ABORDAR, _SEG, 1, 600),
    "alarma_pct": (tr("Probabilidad de que le oigan"), _G_ABORDAR, _PCT, 0, 100),
    "buenas_pct": (tr("Probabilidad de que entreguen la carga por las buenas"), _G_ABORDAR, _PCT, 1, 100),
    "buenas_fama_pct": (tr("Lo que suma cada punto de fama"), _G_ABORDAR, _PCT, 0, 20),
    "buenas_rango_pct": (tr("Lo que suma cada rango"), _G_ABORDAR, _PCT, 0, 100),
    "buenas_parte_pct": (tr("Lo que dan por las buenas, sobre el total"), _G_ABORDAR, _PCT, 1, 100),
    "fuerza_patrulla_pct": (tr("Probabilidad de que un asalto atraiga a una patrullera"), _G_ABORDAR, _PCT, 0, 100),
    "asalto_golpes": (tr("Veces que te atacan"), _G_ASALTO, tr("Más una por cada punto de dureza del barco."), 1, 50),
    "asalto_segundos": (tr("Segundos para responder"), _G_ASALTO, tr("Con más tiempo en Opciones, más."), 0.3, 20),
    "asalto_pausa": (tr("Segundos entre un ataque y otro"), _G_ASALTO, _SEG, 0.1, 20),
    "asalto_dano": (tr("Salud que quita cada golpe"), _G_ASALTO, tr("Un asalto nunca te mata."), 0, 100),
    "asalto_gana_pct": (tr("Ataques que hay que parar para ganar"), _G_ASALTO, _PCT, 1, 100),
    "fardos_cerca": (tr("Lo más cerca que están los fardos"), _G_FARDOS, tr("En metros."), 50, 3000),
    "fardos_lejos": (tr("Lo más lejos que están los fardos"), _G_FARDOS, tr("En metros."), 50, 4000),
    "entrega_cerca": (tr("Lo más cerca que se entregan"), _G_FARDOS, tr("En metros, desde donde se recogen."), 50, 4000),
    "entrega_lejos": (tr("Lo más lejos que se entregan"), _G_FARDOS, tr("En metros, desde donde se recogen."), 50, 5000),
    "carga_metros": (tr("Metros a los que se carga y se descarga"), _G_FARDOS, "", 3, 100),
    "carga_vel": (tr("Velocidad con la que el barco cuenta como parado"), _G_FARDOS, _MPS, 0.5, 20),
    "carga_segundos": (tr("Segundos que se tarda en cargar"), _G_FARDOS, _SEG, 0.1, 120),
    "contrabando_min": (tr("Lo menos que da"), _G_FARDOS, _EUR, 1, 1000000),
    "contrabando_max": (tr("Lo más que da"), _G_FARDOS, _EUR, 1, 1000000),
    "ronda_vel": (tr("Velocidad de la patrullera que ronda"), _G_FARDOS, _MPS, 1, 60),
    "oye_base": (tr("Metros a los que te oye con el barco parado"), _G_FARDOS, "", 1, 1000),
    "oye_vel": (tr("Metros de más por cada metro por segundo que lleves"), _G_FARDOS, "", 1, 200),
    "oye_segundos": (tr("Segundos oyéndote hasta que viene"), _G_FARDOS, _SEG, 0.1, 60),
    "bultos": (tr("Cuántos bultos hay"), _G_BULTOS, "", 1, 20),
    "bulto_cerca": (tr("Lo más cerca que están"), _G_BULTOS, tr("En metros."), 20, 2000),
    "bulto_lejos": (tr("Lo más lejos que están"), _G_BULTOS, tr("En metros."), 20, 3000),
    "bulto_metros": (tr("Metros a los que se engancha un bulto"), _G_BULTOS, "", 2, 100),
    "bulto_vel": (tr("Velocidad hasta la que se puede enganchar"), _G_BULTOS, _MPS, 0.5, 40),
    "bulto_primero": (tr("Segundos hasta que se hunde el primero"), _G_BULTOS, _SEG, 10, 3600),
    "bulto_cada": (tr("Segundos de más que aguanta cada uno de los otros"), _G_BULTOS, _SEG, 1, 3600),
    "bulto_min": (tr("Lo menos que vale un bulto"), _G_BULTOS, _EUR, 1, 100000),
    "bulto_max": (tr("Lo más que vale un bulto"), _G_BULTOS, _EUR, 1, 100000),
    "naufrago_pct": (tr("Probabilidad de que haya alguien agarrado a una tabla"), _G_BULTOS, _PCT, 0, 100),
    "naufrago_prestigio": (tr("Prestigio que da rescatarlo, o que quita pasar de largo"), _G_BULTOS, "", 0, 100),
    "naufrago_animo": (tr("Ánimo que da rescatarlo"), _G_BULTOS, "", 0, 100),
    "persigue_pct": (tr("Su velocidad en normal, respecto a la de tu barco"), _G_PATRULLA, _PCT, 1, 200),
    "persigue_suave_pct": (tr("Su velocidad en suave"), _G_PATRULLA, _PCT, 1, 200),
    "persigue_duro_pct": (tr("Su velocidad en duro"), _G_PATRULLA, _PCT, 1, 200),
    "persigue_dist": (tr("Metros a los que aparece"), _G_PATRULLA, "", 50, 2000),
    "persigue_escapa": (tr("Metros a los que la pierdes"), _G_PATRULLA, "", 100, 5000),
    "persigue_tope": (tr("Segundos hasta que se cansa"), _G_PATRULLA, _SEG, 5, 3600),
    "persigue_coge": (tr("Metros a los que te alcanza"), _G_PATRULLA, "", 3, 100),
    "persigue_segundos": (tr("Segundos que tiene que tenerte a esa distancia"), _G_PATRULLA, _SEG, 0.1, 30),
    "multa": (tr("La multa"), _G_PATRULLA, _EUR, 0, 1000000),
    "multa_pct": (tr("Lo que se suma a la multa, sobre el botín"), _G_PATRULLA, _PCT, 0, 500),
}
_ET_GOLPES = {"frases_presa": tr("Un barco a la vista"), "frases_vira": tr("El barco cambia de rumbo"), "frases_deprisa": tr("Al costado, demasiado deprisa"), "frases_despacio": tr("Al costado, demasiado despacio"),
              "frases_costado": tr("Al costado"), "frases_radio_presa": tr("El barco pide ayuda"), "frases_presa_pierde": tr("Se te escapa"), "frases_buenas_si": tr("Por las buenas, y aceptan"),
              "frases_buenas_no": tr("Por las buenas, y no quieren"), "frases_dejas": tr("Les dejas ir"), "frases_asalto": tr("El asalto: cómo va"), "frases_izquierda": tr("Te atacan por la izquierda"),
              "frases_derecha": tr("Te atacan por la derecha"), "frases_frente": tr("Te atacan de frente"), "frases_paras": tr("Lo paras"), "frases_recibes": tr("Te da"), "frases_asalto_gana": tr("Ganas el asalto"),
              "frases_asalto_pierde": tr("Pierdes el asalto"), "frases_herido_tuyo": tr("Hieren a uno de tu banda"), "frases_fardos": tr("El contrabando: cómo va"), "frases_para": tr("Hay que parar el barco"),
              "frases_cargas": tr("Fardos a bordo"), "frases_entregado": tr("Fardos entregados"), "frases_patrulla": tr("La patrullera está cerca"), "frases_oye": tr("La patrullera te oye"),
              "frases_descubierto": tr("La patrullera te descubre"), "frases_bultos": tr("La carga a la deriva: cómo va"), "frases_enganchas": tr("Enganchas un bulto"), "frases_hunde": tr("Se hunde un bulto"),
              "frases_bulto_rapido": tr("Pasas demasiado deprisa"), "frases_naufrago_ve": tr("Hay alguien agarrado a una tabla"), "frases_naufrago_sube": tr("Lo rescatas"), "frases_naufrago_no": tr("Pasas de largo"),
              "frases_bultos_fin": tr("Se acaban los bultos"), "frases_bultos_nada": tr("Se acaban, y no tienes ninguno"), "frases_botin": tr("El botín a bordo"), "frases_guardia": tr("Te persigue la guardia costera"),
              "frases_cerca": tr("Lo cerca que está quien te persigue"), "frases_guardia_coge": tr("Te coge la guardia costera"), "frases_guardia_limpia": tr("Te registra y no llevas nada"),
              "frases_guardia_pierde": tr("La pierdes"), "frases_tiras": tr("Tiras la carga"), "frases_tarde": tr("Se os hace tarde"), "frases_dejas_golpe": tr("Dejas el golpe")}
_HU_GOLPES = {"frases_presa": "{presa}, {situar}", "frases_vira": "{presa}, {rumbo}", "frases_deprisa": "{presa}", "frases_despacio": "{presa}", "frases_costado": "{presa}", "frases_radio_presa": "{presa}",
              "frases_presa_pierde": "{presa}", "frases_herido_tuyo": "{nombre}", "frases_fardos": "{situar}", "frases_cargas": "{situar}", "frases_patrulla": "{metros}, {donde}", "frases_bultos": "{n}, {situar}",
              "frases_naufrago_ve": "{situar}", "frases_bultos_fin": "{n}", "frases_botin": "{valor}", "frases_guardia": "{situar}", "frases_cerca": "{metros}, {donde}", "frases_guardia_coge": "{euros}"}

CAMPOS_PEZ = [
    c("kg_min", tr("Kilos que pesa el más pequeño"), "decimal", tr("Con 0, al pescarlo no se dice lo que pesa."), minimo=0, maximo=10000),
    c("kg_max", tr("Kilos que pesa el más grande"), "decimal", "", minimo=0, maximo=10000),
    c("cm_min", tr("Centímetros que mide el más pequeño"), "decimal", tr("Con 0, no se dice lo que mide."), minimo=0, maximo=10000),
    c("cm_max", tr("Centímetros que mide el más grande"), "decimal", "", minimo=0, maximo=10000),
]

_G_ALTA = tr("Alta mar")


def _es_monumento(d):
    return d.get("tipo", "monumento") == "monumento"


CAMPOS_LUGAR = [
    c("mar_abierto", tr("Lo que es en alta mar"), "opcion", tr("Paso: se pasa de un mar a otro, adonde digan la localidad y el lugar de destino. Barco faro: gasóleo, el parte y abrigo."),
      ops=[("paso", tr("Paso de un mar a otro")), ("faro", tr("Barco faro"))], si=_es_monumento, grupo=_G_ALTA),
    c("refugio", tr("Es la cala de los piratas"), "si_no", tr("Un muelle donde solo te dejan atracar si ya te han hablado de ellos."), defecto=False, si=lambda d: d.get("tipo") in ("muelle", "embarcadero"), grupo=_G_ALTA),
    c("piratas", tr("Aquí está la tripulación pirata"), "opcion", tr("Donde se entra en la tripulación, se reparte y se deja."), ops=[("patio", tr("El patio"))], si=_es_monumento, grupo=_G_ALTA),
]
_ES_MAR = {"si": lambda d: d.get("tipo") == "mar", "grupo": _G_ALTA}
CAMPOS_MAPA = [
    c("solo_sin_conexion", tr("Solo sin conexión"), "si_no", tr("La localidad entera, con todos sus lugares, no existe en los servidores en línea."), defecto=False),
    c("mar_costero", tr("El mar de la costa que tiene dentro"), "ref", tr("Si este mapa es alta mar, qué mar rodea: por sus bordes se pasa de uno a otro navegando."), ref="mapa", **_ES_MAR),
    c("mar_costero_xy", tr("Dónde empieza ese mar"), "par", tr("Su esquina suroeste, en metros de este mapa."), etiquetas=(tr("Ese mar: metros al este"), tr("Ese mar: metros al norte")), **_ES_MAR),
    c("mar_costero_medidas", tr("Lo que mide ese mar"), "par", tr("Lo mismo que dice su ficha: ancho y alto en metros."), etiquetas=(tr("Ese mar: ancho"), tr("Ese mar: alto")), **_ES_MAR),
]
CAMPO_ENTORNO = c("localidades", tr("Localidades enteras que son de este entorno"), "refs", tr("Con una marcada, el entorno es este en toda ella, salvo cerca de un sitio concreto de otro."), ref="mapa")


def _nombre_id(d):
    return tr("{n} ({i})").format(n=d.get("nombre", "?"), i=d.get("id", "?"))


ESQUEMAS = {
    "ajuste_mar_abierto": {"titulo": tr("Alta mar: números y frases"), "campos": _campos_de(mar_abierto.AJ, _MAR, ("reserva_vuelta", "ritmo_cuenta", "faro_litro", "ola_duro", "pesca_banco", "ola_aviso"),
                                                                                         None, _HU_MAR, _ET_MAR)},
    "ajuste_piratas": {"titulo": tr("Los piratas: la vida en la tripulación"),
                       "campos": _campos_de(piratas_datos.AJ, _PIRATAS, ("ronda_fama_pct", "esconder_sospecha", "esconder_pillado", "sospecha_codicioso", "votar_compa"),
                                            {"lugares_contacto": (tr("Las tabernas donde se pregunta por ellos"), tr("El identificador de cada lugar, uno por línea.")),
                                             "nombres_h": (tr("Nombres de compañeros"), tr("Uno por línea. En cada partida salen dos.")), "nombres_m": (tr("Nombres de compañeras"), tr("Uno por línea. En cada partida salen dos."))},
                                            _HU_PIRATAS, _ET_PIRATAS)},
    "ajuste_piratas_golpes": {"titulo": tr("Los piratas: los golpes y la guardia costera"),
                              "campos": _campos_de(piratas_datos.AJG, _GOLPES, ("costado_segundos", "asalto_segundos", "asalto_pausa", "carga_vel", "carga_segundos", "oye_segundos", "persigue_segundos", "buenas_fama_pct"),
                                                   None, _HU_GOLPES, _ET_GOLPES)},
    "tripulacion_pirata": {"titulo": tr("Tripulación pirata"), "resumen": _nombre_id, "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Sin artículo, como se llama el barco.")), c("capitan", tr("Quién manda"), req=True, ayuda=tr("Nombre y apellido.")),
        c("genero", tr("Es un hombre o una mujer"), "opcion", ops=[("h", tr("Hombre")), ("m", tr("Mujer"))], defecto="h"),
        c("caracter", tr("Cómo es"), "opcion", tr("Justo: tu parte es mayor. Codicioso: es menor, y nota antes lo que te guardas. Supersticioso: no sale los martes, y con temporal saca más."),
          ops=[("justo", tr("Justo")), ("codicioso", tr("Codicioso")), ("supersticioso", tr("Supersticioso"))], defecto="justo"),
        c("desc", tr("Lo que se dice al llegar"))]},
    "rango_pirata": {"titulo": tr("Rango en una tripulación pirata"), "resumen": _nombre_id, "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúsculas; las marcas como [o|a] eligen la forma.")),
        c("meritos", tr("Méritos que hacen falta"), "entero", minimo=0, maximo=100000, defecto=0), c("lealtad", tr("Lealtad que hace falta"), "entero", tr("De 0 a 100."), minimo=0, maximo=100, defecto=0),
        c("parte", tr("Su parte del botín"), "entero", tr("Por ciento."), minimo=1, maximo=95, defecto=10), c("votacion", tr("Se llega por votación"), "si_no", tr("Como el de quien manda."), defecto=False)]},
    "presa_pirata": {"titulo": tr("Barco que se aborda"), "resumen": _nombre_id, "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con artículo y mayúscula: El mercante.")),
        c("vel", tr("Velocidad"), "decimal", tr("En metros por segundo. Nunca va más deprisa que tu barco."), minimo=1, maximo=60, defecto=8),
        c("botin", tr("Lo que lleva"), "par", tr("Lo menos y lo más, en euros."), etiquetas=(tr("Lo que lleva: lo menos"), tr("Lo que lleva: lo más"))),
        c("gente", tr("Cuánta gente va a bordo"), "entero", minimo=1, maximo=100, defecto=2),
        c("dureza", tr("Lo que se resiste"), "entero", tr("Cada punto es un ataque más en el asalto, y hace más difícil que se entreguen por las buenas."), minimo=0, maximo=20, defecto=0),
        c("desde", tr("Desde qué rango sale"), "entero", tr("0 es el primero."), minimo=0, maximo=20, defecto=0)]},
    "ajuste_pesca_capturas": {"titulo": tr("Lo que pescas: récords y lo que se dice"), "resumen": lambda d: tr("Premio de la pizarra: {n} veces el valor").format(n=d.get("premio_veces", 1.5)),
                              "campos": _campos_de(pesca_capturas.AJ, _CAPTURAS, ("suerte_min", "suerte_max", "marca_min", "marca_max", "premio_veces", "premio_prestigio"),
                                                   {"duenos": (tr("Quién puede tener un récord en la lonja"), tr("Uno por línea, con su artículo."))},
                                                   {"frases_pizarra": "{quien}, {kilos}, {euros}"}, _ET_CAPTURAS)},
}
SECCIONES = [("pesca_capturas", tr("Lo que pescas: récords y lo que se dice"), "ajuste_pesca_capturas"),
             ("mar_abierto", tr("Alta mar: números y frases"), "ajuste_mar_abierto"),
             ("piratas", tr("Los piratas: la vida en la tripulación"), "ajuste_piratas"),
             ("piratas_golpes", tr("Los piratas: los golpes y la guardia costera"), "ajuste_piratas_golpes"),
             ("piratas_tripulaciones", tr("Los piratas: las tripulaciones"), "tripulacion_pirata"),
             ("piratas_rangos", tr("Los piratas: los rangos"), "rango_pirata"),
             ("piratas_presas", tr("Los piratas: los barcos que se abordan"), "presa_pirata")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for tipo, campos in (("pez", CAMPOS_PEZ), ("lugar", CAMPOS_LUGAR), ("mapa", CAMPOS_MAPA), ("entorno_suceso", [CAMPO_ENTORNO])):
        suyos = esquemas[tipo]["campos"] if tipo in esquemas else []
        suyos += [dict(x) for x in campos if not any(cp["k"] == x["k"] for cp in suyos)]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "basuras"), len(secciones) - 1) + 1
    secciones[pos:pos] = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
