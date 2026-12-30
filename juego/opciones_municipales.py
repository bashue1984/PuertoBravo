"""Los servicios de la ciudad, sus instalaciones y los peligros del entorno."""
from . import opciones_ciudad
from .i18n import tr


def seccion_ciudad(seccion, si_no, catastrofes):
    ops = opciones_ciudad.opciones(si_no)
    ops.append(si_no("alumbrado", tr("Alumbrado de las calles"),
                     tr("Los faroleros hacen su ronda al anochecer y al amanecer. Las farolas eléctricas dependen de la red pública.")))
    ops.append(si_no("servicios_urbanos", tr("Servicios urbanos y suministros"),
                     tr("Redes, averías, instalaciones propias, saneamiento y turnos de limpieza. Sin conexión. Al desactivarlo no hay cortes.")))
    ops.append(si_no("recogida_selectiva", tr("Recogida selectiva y compostaje"),
                     tr("Activa los cubos de cada edificio, la recogida municipal y el aprovechamiento de los residuos. Requiere los servicios urbanos.")))
    ops.append(si_no("fauna_poblados", tr("Fauna en los poblados"),
                     tr("Los animales desplazados llegan a los asentamientos. Puedes alimentarlos o llamar al rescate. Requiere los servicios urbanos.")))
    ops.append(si_no("fenomenos_locales", tr("Fenómenos naturales y crisis"),
                     tr("Activa los avisos y las consecuencias de tormentas, sequías, terremotos y erupciones. Requiere los servicios urbanos.")))
    ops.append(si_no("colecciones_vivas", tr("Museos y parques de fauna"),
                     tr("Visita las salas y los parques de animales desde Servicios urbanos.")))
    ops.append(si_no("ferias_vivas", tr("Parques, ferias y circos"),
                     tr("Activa las atracciones y los espectáculos fijos e itinerantes de la localidad.")))
    ops.append(si_no("conservacion_urbana", tr("Mantenimiento de la ciudad"),
                     tr("Los edificios, vías y redes se desgastan y pueden quedar fuera de servicio. Desactívalo para suspender el deterioro y sus efectos.")))
    ops.append(si_no("emergencias_edificios", tr("Derrumbes y evacuación por incendio"),
                     tr("Las averías pueden causar incendios. Sal del edificio al oír la alarma. Un derrumbe o quedarse entre las llamas puede ser mortal.")))
    ops.append(si_no("proveedores", tr("Compañías y tarifas locales"),
                     tr("Gestiona los contratos, los proveedores rivales y los servicios gratuitos de la alcaldía. Al desactivarlo se suspenden los cobros.")))
    ops.append(si_no("cuadrilla_urbana", tr("Cuadrillas de mantenimiento"),
                     tr("Las brigadas vecinales reparan las instalaciones que más lo necesitan cada día.")))
    ops.append(si_no("danos_urbanos", tr("Daños a las instalaciones"),
                     tr("Las personas, los vehículos y la fauna pueden dañar la ciudad. El desgaste diario se configura por separado.")))

    por_clave = {o.clave: o for o in ops}

    def tomar(*claves):
        return [por_clave.pop(k) for k in claves]

    grupos = tomar("servicios_urbanos")
    grupos += [
        seccion(tr("Infraestructuras y mantenimiento"),
                tomar("conservacion_urbana", "alumbrado", "cuadrilla_urbana", "danos_urbanos", "averias_mineras"),
                tr("Ajusta el desgaste de edificios, redes y equipos, los daños y las reparaciones.")),
        seccion(tr("Emergencias y naturaleza"), [catastrofes] +
                tomar("fenomenos_locales", "desastres_urbanos", "emergencias_edificios", "averias_red", "incendios_campo", "fauna_poblados"),
                tr("Configura las catástrofes, los derrumbes, la evacuación, los incendios y la fauna desplazada.")),
        seccion(tr("Compañías y tecnología local"),
                tomar("proveedores", "clientes_servicios", "almacenamiento", "clientes_nube"),
                tr("Configura las compañías, los clientes, el almacenamiento y los centros de datos.")),
    ]
    grupos += tomar("colecciones_vivas", "ferias_vivas")
    grupos += por_clave.values()
    return seccion(tr("Servicios urbanos y entorno"), grupos,
                   tr("Aquí están los suministros, el mantenimiento, las emergencias, las compañías, los museos y las ferias. Pulsa Intro para abrir un grupo."))
