"""Las opciones de las mecánicas que se suman a una sección ya existente de Opciones, sin tocar menus_opciones.py, que ya
no cabe más.

Cada módulo da las suyas con opciones(si_no, lista_p, D), como los del campo (opciones_campo.py), y se apunta en la lista
de su sección. Salen al final de ella, en el orden en que se leen aquí."""
from . import acciones_lugar, alarma_golpes, asaltos, aspecto_vehiculos, avisar, aviso_pendientes, avisos_voz, captura, carretera_entorno, casa_limpia, cesta_ropa, cielo_ambiente, coche_pareja, cocina_pasos, dinero_movimientos, distancias, encargos_red, ferrocarril_sucesos, fijar_filtro, fin_cita, gente_conocida, helicoptero_ataque, huida_agua, mascaras, negocios_mas, nombres_gente, patio_casa, perfil_juego, policia_mapa, por_contestar, prision_fuera, puerta_sucio, recuperar_regalo, sucesos_fases, turnos_hosteleria, vehiculo_puerta, ventanilla_comida, vida_en_casa
from .i18n import tr


def _por_seccion():
    """{título de la sección: módulos}. Los títulos son los mismos textos con que menus_opciones.py abre cada una."""
    return {
        tr("Voz"): (avisos_voz,),
        tr("Movimiento y conducción"): (carretera_entorno, ferrocarril_sucesos, vehiculo_puerta),
        tr("Orientación y avisos"): (distancias, aspecto_vehiculos),
        tr("Combate y dificultad"): (fijar_filtro,),
        tr("La calle: gente, policía y bandas"): (nombres_gente, gente_conocida, aviso_pendientes, helicoptero_ataque, policia_mapa, cielo_ambiente, alarma_golpes, huida_agua, asaltos, mascaras, captura),
        tr("Vida, reputación y consecuencias"): (perfil_juego, dinero_movimientos, sucesos_fases, acciones_lugar, cesta_ropa, puerta_sucio, casa_limpia, patio_casa, cocina_pasos, turnos_hosteleria, ventanilla_comida, coche_pareja, recuperar_regalo, vida_en_casa, fin_cita, prision_fuera, negocios_mas),
        tr("El móvil y el portátil"): (avisar, por_contestar),
        tr("Jugar en línea"): (encargos_red,),
    }


def extra(titulo, si_no, lista_p, D):
    """Las opciones que se suman a la sección de ese título."""
    ops = []
    for modulo in _por_seccion().get(titulo, ()):
        ops += modulo.opciones(si_no, lista_p, D)
    return ops


def combate(lista_p, si_no):
    """Los rivales y el botín de los enemigos caídos."""
    return [
        lista_p("rivales", tr("Rivales que te recuerdan"),
                {"normal": tr("normal"), "muchos": tr("muchos"), "pocos": tr("pocos"), "nunca": tr("nunca")},
                tr("Un pandillero, un sicario o un policía corrupto al que hieres y que sale vivo del encuentro puede volverse tu rival: con su nombre, su voz y un apodo "
                   "que nace de cómo acabó, como el Cojo si le atropellaste. Vuelve más tarde, en un tiroteo de barrio, en un golpe, de noche por la calle o en el patio "
                   "de la cárcel: suena su sintonía y te dice una frase sobre lo que pasó. Si lo vences de verdad, se acaba; si se te vuelve a escapar, su fama crece. En "
                   "el móvil, La calle y la policía, Quién te la tiene jurada, está lo que se sabe de cada uno. Con normal, que es lo de serie, se te queda casi la mitad de "
                   "los que escapan, y como mucho cuatro a la vez; con muchos, más y hasta siete; con pocos, menos y hasta dos; con nunca, no hay rivales. En un servidor "
                   "en línea no hay rivales.")),
        si_no("soltar_municion", tr("Los enemigos caídos sueltan munición"),
              tr("Con sí, un enemigo que llevaba un arma de fuego igual que una de las tuyas deja a veces en el suelo munición de esa arma. Se recoge sola al pasar a pie por encima, como el dinero, "
              "y se oye un cargador. Con no, solo sueltan dinero, como antes.")),
        si_no("recoger_al_pasar", tr("Recoger al pasar por encima lo que hay en el suelo"),
              tr("Con sí, que es como viene, el dinero, la munición, las armas y los objetos de valor que sueltan los enemigos se recogen solos al pasar a pie por encima. "
              "Con no, se recogen con Intro al lado, y nada se te mete en la mochila sin querer. Lo que suelta alguien que te ha atacado cuenta como robado: "
              "en la casa de empeños dan menos por ello, y si te detienen, te lo quitan; al recogerlo, el juego lo dice.")),
        si_no("soltar_armas", tr("Dificultad: los enemigos caídos sueltan a veces su arma"),
              tr("Con sí, un enemigo caído deja a veces en el suelo el arma que llevaba, si tú no la tienes: te la quedas al pasar por encima. Hace el juego más fácil y la armería menos necesaria, "
              "por eso viene apagada. En un servidor en línea no cuenta.")),
    ]
