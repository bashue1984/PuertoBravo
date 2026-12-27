"""Los animales muy descuidados que se escapan, si lo has elegido en Opciones («mascotas_escapan», apagada de serie).

Vale para tu gato, para el perro que va contigo y para los que guardan tus sitios. Cada medianoche:

- Un perro sin comer va perdiendo la confianza (escapa_perro_baja); el gato pierde el cariño él solo (mascotas_mas.py).
- Quien amanece con el cariño a cero lo avisa ese día y los siguientes, con los días que quedan. Desde el segundo, además,
  rompe alguna cosa. En cuanto le das de comer y te vuelve a tener algo de cariño, deja de contar.
- Si pasan todos los días de aviso, se escapa. Al día siguiente aparece en la protectora, y allí espera el tiempo que haga
  falta: se le recupera haciendo las paces en varias visitas, una al día. Nunca se pierde ni lo adopta nadie.

Mientras estás en prisión los días no cuentan, ni para los animales a los que da de comer el vecino. Los que se han escapado se guardan enteros, con su nombre y lo que saben, en
j.mascotas_mas.fugados, y los días de cariño a cero en j.mascotas_mas.descuido. Si apagas la opción con uno en la
protectora, se viene a la primera visita. Los números y las frases, en la sección mascotas_mas de los datos.
"""
from . import mascotas_hogar as H
from . import perros_guardia as PG
from .i18n import tr
from .mascotas_aj import AJ
from .menus import Opcion

MODOS = ("no", "normal", "paciente")


def modo(p):
    v = p.cfg["mascotas_escapan"]
    return v if v in MODOS else "no"


def _dias(p):
    """Los días de aviso con el cariño a cero antes de escaparse."""
    return max(1, AJ.entero("escapa_dias_paciente" if modo(p) == "paciente" else "escapa_dias"))


def _visitas(p):
    return 1 if modo(p) == "no" else max(1, AJ.entero("escapa_visitas"))


def fugados(p):
    st = p.j.mascotas_mas
    if not isinstance(st.fugados, list):
        st.fugados = []
    return st.fugados


def fuera(p, *clases):
    """Los que se han escapado de esas clases: «gato», «perro» (el que iba contigo) y «guardian»."""
    return [x for x in fugados(p) if x.get("que") in clases]


def _recuperables(p):
    """Los que se pueden recuperar. Con «mascotas_mas» en no, no hay gato ni perros que guarden: esos esperan, y sigue el tuyo."""
    return [x for x in fugados(p) if H.activo(p) or x.get("que") == "perro"]


# ====================================================================== cada medianoche
def _animales(p):
    """[(clase, clave, nombre, sexo, cariño, su ficha)] de los que tienes."""
    j, st = p.j, p.j.mascotas_mas
    hay = []
    if st.gato:
        hay.append(("gato", "gato", st.gato.get("nombre", ""), st.gato.get("sexo", "h"), float(st.gato.get("vinculo", 0)), st.gato))
    if j.perro:
        hay.append(("perro", "perro", j.perro, st.perro_sexo or "h", float(j.perro_confianza), None))
    for f in PG.lista(p):
        hay.append(("guardian", "g:" + str(f.get("nombre", "")), f.get("nombre", ""), f.get("sexo", "h"), float(f.get("confianza", 60)), f))
    return hay


def al_dia(p, cuida_vecino=False):
    st = p.j.mascotas_mas
    aparecer(p)
    if modo(p) == "no":
        st.descuido = {}
        return
    if p.jus_preso():
        return
    if p.j.perro and p.j.perro_hambre >= 100:                    # sin comer, se va fiando menos de ti
        p.j.perro_confianza = max(0.0, p.j.perro_confianza - AJ("escapa_perro_baja"))
        if p.j.perro_confianza > 0:
            p.decir(H.frase("frases_escapa_hambre", st.perro_sexo or "h", animal=p.j.perro))
    antes, ahora, limite = dict(st.descuido or {}), {}, _dias(p)
    for que, clave, nombre, sexo, carino, ficha in _animales(p):
        if carino > 0 or (cuida_vecino and (que != "perro" or p.j.perro_en_casa)):
            continue
        n = int(antes.get(clave, 0)) + 1
        if n > limite:
            _escapar(p, que, nombre, sexo, ficha)
            continue
        ahora[clave] = n
        quedan = limite - n + 1
        texto = H.frase("frases_escapa_aviso_ultimo" if quedan == 1 else "frases_escapa_aviso", sexo, animal=nombre, dias=quedan)
        if n >= AJ("escapa_rompe_desde"):
            texto = _romper(p, nombre, sexo) + " " + texto
        p.sis.avisos.sonar_y_decir("mascota_gato" if que == "gato" else "mascota_perro", texto)
        p.sis.movil.notificar(texto)
    st.descuido = ahora


def _romper(p, nombre, sexo):
    """Rompe alguna cosa: lo que vale reponerla, si lo llevas encima, y un poco de ánimo."""
    p.son("restaurar_rompe", cat="interfaz")
    euros = min(int(p.j.dinero), AJ.entero("escapa_rompe_euros"))
    p.j.dinero -= max(0, euros)
    p.cambiar_animo(-AJ("escapa_rompe_animo"))
    texto = H.frase("frases_escapa_rompe", sexo, animal=nombre)
    return texto + (" " + tr("Reponerlo te cuesta {e} euros.").format(e=euros) if euros > 0 else "")


def _escapar(p, que, nombre, sexo, ficha):
    st = p.j.mascotas_mas
    if que == "gato":
        datos, st.gato = ficha, {}
    elif que == "perro":
        datos = PG.quitar_compa(p)
    else:
        PG.lista(p).remove(ficha)
        datos = ficha
    fugados(p).append({"que": que, "datos": datos, "desde": p.dia, "visitas": 0, "ultima": -1, "aparecido": False})
    texto = H.frase("frases_escapa_se_va", sexo, animal=nombre)
    p.sis.avisos.sonar_y_decir("mascota_huye", texto)
    p.sis.movil.notificar(texto)


def aparecer(p):
    """Los que se escaparon ayer o antes ya están en la protectora, y te llaman."""
    for x in fugados(p):
        if not x.get("aparecido") and int(x.get("desde", 0)) < p.dia:
            x["aparecido"] = True
            d = x["datos"]
            texto = H.frase("frases_escapa_aparece", d.get("sexo", "h"), animal=d.get("nombre", ""))
            p.sis.avisos.sonar_y_decir("movil", texto)
            p.sis.movil.notificar(texto)


# ====================================================================== en la protectora
def visitar(p, x):
    """Una visita para hacer las paces. Devuelve si se viene ya contigo."""
    d = x["datos"]
    nombre, sexo = d.get("nombre", ""), d.get("sexo", "h")
    if x.get("ultima") == p.dia:
        p.app.decir(H.frase("frases_escapa_manana", sexo, animal=nombre), True)
        return False
    x["ultima"] = p.dia
    x["visitas"] = int(x.get("visitas", 0)) + 1
    p.pasar_horas(AJ("escapa_visita_minutos") / 60.0)
    p.son("mascota_gato" if x["que"] == "gato" else "mascota_perro", cat="interfaz")
    if x["visitas"] < _visitas(p):
        clave = "frases_escapa_visita_primera" if x["visitas"] == 1 else "frases_escapa_visita"
        p.app.decir(H.frase(clave, sexo, animal=nombre) + " " + tr("Visita {k} de {t}: vuelve mañana.").format(k=x["visitas"], t=_visitas(p)), True)
        return False
    return _volver(p, x, nombre, sexo)


def _volver(p, x, nombre, sexo):
    d, st = x["datos"], p.j.mascotas_mas
    casa = H.preferida(p)
    if x["que"] == "gato":
        if st.gato or casa is None:                              # no hay dónde: espera aquí, y la próxima visita se viene
            p.app.decir(tr("{n} ya se vendría contigo, pero le hace falta una casa tuya sin alquilar y sin otro gato. Aquí le cuidan mientras tanto.").format(n=nombre), True)
            return False
        d.update(vinculo=AJ.entero("escapa_vuelve"), hambre=0)
        if not H.es_vivienda(p, d.get("casa")):
            d["casa"] = casa.id
        st.gato = d
        donde = tr("Vuelve a vivir en {c}.").format(c=p.nombre_lugar(p.lug(d["casa"])))
    else:
        d.update(confianza=AJ("escapa_vuelve"), hambre=0.0)
        if x["que"] == "perro" and not p.j.perro and p.mundo.tipo != "mar":
            PG.poner_compa(p, d)
            donde = tr("Vuelve a ir a tu lado.")
        elif not H.activo(p):
            p.app.decir(tr("{n} ya se vendría contigo, pero ahora va otro perro a tu lado. Aquí le cuidan mientras tanto.").format(n=nombre), True)
            return False
        else:                                                    # ya va otro contigo, o era un guardián: guarda lo suyo o una casa tuya
            if not PG.puesto_valido(p, d.get("puesto")):
                d["puesto"] = {"tipo": "lugar", "id": casa.id} if casa is not None else {}
            PG.lista(p).append(d)
            donde = tr("Se queda en {donde}.").format(donde=PG.puesto_txt(p, d["puesto"]))
    fugados(p).remove(x)
    p.app.decir(H.frase("frases_escapa_paces", sexo, animal=nombre) + " " + donde, True)
    return True


def opciones_protectora(p, refrescar=None):
    """Hacer las paces con los que se escaparon y ya han aparecido."""
    ops = []
    for x in _recuperables(p):
        if not x.get("aparecido"):
            continue
        d = x["datos"]

        def ir(x=x):
            visitar(p, x)
            if refrescar:
                refrescar()
        hoy = x.get("ultima") == p.dia
        ops.append(Opcion(tr("Hacer las paces con {n}, que se escapó: visita {k} de {t}").format(n=d.get("nombre", ""), k=min(int(x.get("visitas", 0)) + (0 if hoy else 1), _visitas(p)), t=_visitas(p))
                          + (tr(". Hoy ya habéis estado juntos") if hoy else ""), ir,
                          ayuda=tr("Una visita al día. Cuando os volvéis a fiar el uno del otro, se viene contigo. Mientras tanto aquí le cuidan, y nadie más le adopta.")))
    return ops


def opciones_movil(p, al_gps):
    """En el móvil, Tus animales: los que se han escapado y dónde están."""
    ops = []
    for x in _recuperables(p):
        d = x["datos"]
        if x.get("aparecido"):
            ops.append(Opcion(tr("{n} se escapó y está en la protectora. Intro la marca en el GPS").format(n=d.get("nombre", "")), al_gps,
                              ayuda=tr("Allí hacéis las paces, en varias visitas, una al día, y se vuelve contigo.")))
        else:
            ops.append(Opcion(tr("{n} se ha escapado. Le están buscando").format(n=d.get("nombre", "")), ayuda=tr("Mañana te llamarán de la protectora.")))
    return ops


def opciones_ajuste(lista_p, dep):
    return [lista_p("mascotas_escapan", tr("Tus animales se escapan si los descuidas"),
                    {"no": tr("no, nunca"), "normal": tr("sí, tras {n} días de avisos").format(n=AJ.entero("escapa_dias")),
                     "paciente": tr("sí, con más paciencia: {n} días de avisos").format(n=AJ.entero("escapa_dias_paciente"))},
                    tr("Con no, que es lo de serie, por mucho que los descuides se quedan contigo. Con sí, si tu gato o un perro tuyo tiene el cariño a cero, te avisa cada día de "
                       "los que quedan, rompe alguna cosa y, si no le haces caso, se escapa. Al día siguiente aparece en la protectora, y allí hacéis las paces en {v} visitas, una al día. "
                       "Nunca se pierde para siempre. Un perro solo llega a eso si le dejas días sin comer. Mientras estás en prisión no cuenta, y si un vecino cuida de ellos, "
                       "no les falta de nada.").format(v=AJ.entero("escapa_visitas")), depende=dep)]
