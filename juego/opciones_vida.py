"""Acceso por temas a los ajustes de Vida sin perder la lista completa ni sus atajos."""
from . import opciones_dep
from .i18n import tr
from .menus import Menu, Opcion


def opciones_apoyo(si_no, D):
    """Ajustes de ayuda vecinal y bienestar que comparten los menús de Vida."""
    return [
        si_no("avisos_ayuda", tr("Avisos de peticiones de ayuda"),
              tr("Anuncia las peticiones cercanas y los encuentros de apoyo. Aunque desactives los avisos, puedes consultar Peticiones de ayuda en el inventario."), depende=D("vida_realista")),
        si_no("caidas_cotidianas", tr("Caídas y torceduras al caminar"),
              tr("Los peatones pueden sufrir caídas y torceduras. Desactivar esta opción evita nuevos accidentes al caminar. Puedes seguir ayudando a quienes ya se lesionaron."), depende=D("vida_realista")),
        si_no("intervencion_patrullas", tr("Intervención de las rondas en las peticiones de ayuda"),
              tr("Durante una guerra religiosa activa, una ronda inquisitorial o una brigada del sanatorio puede interferir en una consulta. Puedes pedir una revisión independiente."), depende=D("vida_realista")),
        si_no("crisis_cotidianas", tr("Peticiones de apoyo emocional"),
              tr("En la calle y dentro de edificios, alguien puede gritar o hablar a fragmentos. Abre Peticiones de ayuda en el inventario para buscar atención profesional o rezar las oraciones de la Estrella."), depende=D("vida_realista")),
        si_no("influencias_hostiles", tr("Espíritus hostiles"),
              tr("Un espíritu puede intentar controlar a alguien y obligarle a atacar. Es independiente de la salud mental. Puedes interrumpirlo desde Peticiones de ayuda. No ocurre en modo pacifista."), depende=D("vida_realista")),
        si_no("discapacidades", tr("Discapacidades físicas y mentales"),
              tr("Con vida realista, tú y los demás podéis tener una discapacidad desde el nacimiento o adquirirla más adelante. Desactivar esta opción suspende los efectos sin borrar el progreso."), depende=D("vida_realista")),
    ]


def por_tema(ops):
    """Cada opción pertenece a un solo tema. Las nuevas sin tema quedan en Vida cotidiana."""
    temas = (
        (tr("Personaje, reputación e historias"),
         "consecuencias antecedentes prestigio_tope prestigio_olvido origen relaciones casos_investigacion "
         "historias_generadas cronicas cronicas_origen ritmo_experiencia varios_protagonistas barrios_otras_vidas "
         "preguntar_cambio_protagonista estilos_juego estilos_intensidad metas_vida reglas_mundo perfil_juego perfil_esconde "
         "historias_delicadas marli marli_protecciones marli_llamadas marli_rumores marli_coqueteo marli_reloj diario_personal"),
        (tr("Dinero, vivienda y alquileres"),
         "impuestos_facturas intereses_banco aviso_intereses plazos_fijos tope_ingresos credito seguros bolsa_ritmo "
         "mercado_vivo mercado_precios dinero_sin_decir venta_casas inquilinos_trato alquileres taxi_llaves grua_llaves "
         "alquiler_oficio_dias averias_locales heredar_viviendas_familia compras_internet mercadillo "
         "riesgo_banco cuenta_negocios pagar_negocios pagar_medianoche herencia_elegir gasolinera_coste"),
        (tr("Negocios, personal y clientes"),
         "seguridad_privada negocios_vida plantilla_oficina licitaciones puesto_mercado negocios_mas clientela_negocios "
         "reparto_negocios llamadas_plantilla clientela_repone gestion_stock mensajeria_propia taller_piezas_solas "
         "limpieza_automatica produccion_legal clientela_escala eventos_negocios paciencia_clientes llamar_encargados "
         "negocios_vivos ceder_negocios coches_a_la_vista anuncio_radio ampliar_negocios genero_piezas "
         "cocina_negocios cocina_avisos encargos_comida oido_empresa funeraria_negocio ataudes_distancia"),
        (tr("Trabajos, estudios y talleres"),
         "coche_funebre sepulturero sepulturero_noche carpinteria_ataudes "
         "examenes_practica carnes oficios_jugados oficios_oido oido_dificultad oido_reloj oido_palabras oido_consecuencias "
         "periodismo trabajos_mundo vida_talleres taller_avisos taller_formas taller_domicilio taller_chapuzas "
         "taller_orden taller_desgaste taller_pista encargado_vende_restaurados vida_universidad lecciones_clase "
         "turnos_hosteleria turnos_dificultad turnos_reloj taller_perdidos taller_niveles cabina_pintura"),
        (tr("Delitos, justicia y cárcel"),
         "justicia_carcel contactos_carcel contactos_carcel_favores trabajos_turbios juicios_orales juicios_revision "
         "informante_prensa informante_calle mercado_negro precios_receptador localizador_receptadores carcel_fuera funeraria_turbia"),
        (tr("Salud, envejecimiento y descanso"),
         "avisos_ayuda caidas_cotidianas intervencion_patrullas "
         "ayudas_movilidad servicios_mayores cuerpo_cambia velocidad_edad discapacidades crisis_cotidianas influencias_hostiles brotes_ficticios brotes_delictivos enfermedades "
         "farmacia_clinica sueno_calidad dormir_calle dormir_calle_riesgo dormir_calle_donde voces_interiores estres "
         "envejecer muerte_permanente muerte_permanente_relevo suenos_noche suenos_modo suenos_mundo suenos_pesadillas "
         "suenos_sin_logica suenos_cortes suenos_ruidos suenos_huella suenos_diario"),
        (tr("Hogar, ropa y aspecto"),
         "tu_casa compartir_nevera aspecto_personal peinarse ropa_olor ropa_sangre ropa_arreglos joyas_puestas "
         "cesta_ropa puerta_sucio limpiar_casa limpieza_convive patio_casa cocina_pasos vida_en_casa "
         "armas_casa compra_espacio cocinar_comer ventanilla_comida plagas_interiores"),
        (tr("Pareja y citas"),
         "pareja_familiar vida_en_persona citas_interactivas separacion_divorcio contrato_boda juicio_divorcio pareja_se_entera "
         "celos_pareja adicciones_pareja pareja_complice pareja_altibajos pareja_infiel pareja_banda pareja_oficio "
         "noche_casa_pareja mudanza_pareja mudanza_normas mudanza_gastos citas_vuelven boda_iglesia_casados pareja_invita fin_cita "
         "cocinar_pareja suenos_eroticos suenos_humedos"),
        (tr("Familia, hijos y crianza"),
         "familia_prota padrinos tener_hijos familia_ritmo familia_tiempo familia_cuidados ninera instituto permiso_salir "
         "casa_hijos casa_hijos_enfado ropa_hijos hijos_noches embarazo_imprevisto salidas_hijos hijos_adultos embarazo_mimos "
         "abuelos_cuidan cursos_escolares examenes_hijos cursos_propios hijos_max momentos_hijos nietos nietos_cuidar ninera_fija viajes_familia"),
        (tr("Amistades y vida social"),
         "planes_amigos conocidos_mas aspecto_gente social_por_ciudad red_social_movil muelle_gente llevar_conocidos llevar_confianza "
         "llevar_charla agresion_conocidos prestar_coche prestar_coche_plazo prestar_coche_enfado prestar_coche_pide "
         "prestar_coche_cuales prestar_coche_reclamar regalo_recuperar suenos_gente suenos_orgullo suenos_plazo suenos_nuevos "
         "gustos_cumples fans_prensa charla_pasajeros charla_antecedentes encuentros_mundo"),
        (tr("Mascotas y animales"),
         "mascotas_mas animales_traslado gato_comida gato_trucos gato_aranazo mascotas_escapan perros_max perros_guardan "
         "perro_rastreo vecino_animales mascotas_perdidas perro_defensa perro_adiestramiento "
         "establo_casa patio_cria patio_gallo fauna_viva oficios_fauna"),
        (tr("Aficiones, deporte y excursiones"),
         "patrimonio_visitas instalaciones_ocio viajes salidas aficiones aficiones_material deportes naturaleza naturaleza_sonidos "
         "naturaleza_avistamientos espectaculos vida_estadio estadio_lados estadio_aficion estadio_vuvuzela estadio_broncas "
         "combates_gimnasio vida_biblioteca vida_museos emisoras_locales directo sabores_mundo relatos_mundo "
         "estadio_tambor estadio_lesiones estadio_lluvia"),
    )
    destino = {clave: titulo for titulo, claves in temas for clave in claves.split()}
    otros = tr("Vida cotidiana y comunidad")
    grupos = {titulo: [] for titulo, _ in temas}
    grupos[otros] = []
    for o in ops:
        grupos[destino.get(getattr(o, "clave", None), otros)].append(o)
    return grupos


def indice(app, registro, ops):
    """Las vistas usan los mismos objetos que la lista completa. El buscador solo los registra una vez."""
    nombre = tr("Ver las opciones de vida por temas")

    def abrir_tema(titulo, opciones):
        volver = Opcion(tr("Volver"), lambda: app.cerrar(menu), ayuda=tr("Vuelve a la lista de temas."))
        volver.es_volver = True
        menu = opciones_dep.MenuSeccion(app, titulo, opciones + [volver], registro, al_cerrar=app.cfg.guardar,
                                        intro=tr("Cambia cada opción con las flechas izquierda y derecha. F1 explica la opción"))
        app.abrir(menu)

    def abrir():
        def entradas():
            grupos = [Opcion(t, lambda t=t, grupo=grupo: abrir_tema(t, grupo),
                              ayuda=tr("Pulsa Intro para ver las opciones de este tema."))
                      for t, grupo in por_tema(ops).items() if any(registro.visible(o) for o in grupo)]
            grupos.append(Opcion(tr("Volver"), lambda: app.cerrar(menu), ayuda=tr("Vuelve a la lista completa de opciones de vida.")))
            return grupos
        menu = Menu(app, nombre, entradas)
        app.abrir(menu)

    return Opcion(nombre, abrir, ayuda=tr("Pulsa Intro para elegir un tema o baja con la flecha para recorrer la lista completa."))
