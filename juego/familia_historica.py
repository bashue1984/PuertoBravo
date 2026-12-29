"""Familia histórica consentida, obra y crianza basada en hechos guardados."""
import copy
import math

from . import ciclo_vida as C, espiritu_estado as E, familia_cuidados as FC, vidas_epocas as V
from . import infancia_diario as D, reloj_epocas as RE
from .historia_ajustes import AJ, numero
from .i18n import tr


def linea(s):
    return V.actual(s.p)


def datos(s):
    l = linea(s)
    return l.get("familia", {}) if l else {}


def _lugar(s, clave):
    return next((s.p.lugares[k] for k in AJ.lista(clave) if k in s.p.lugares), None)


def _vivo(r):
    return bool(r and not r.get("muerto") and not r.get("desaparecido")
                and not r.get("cuerpo", {}).get("muerto") and not r.get("cuerpo", {}).get("desaparecido"))


def _aqui(p, l):
    return l is not None and p.mundo.id == l.mapa and math.dist(p.pos(), (l.x, l.y)) <= numero("distancia_lugar", 1, 100)


def permitido(s):
    return s.activa() and C.adulto(s.p) and E.puede_actuar(s.p) and not C.cuerpo(s.p).get("muerto")


def iniciar(s):
    p, l = s.p, linea(s)
    if l is None or V.epoca(p) != V.PASADO:
        return False
    f = l["familia"]
    if f.get("iniciada"):
        return True
    hogar, vecinos = _lugar(s, "lugares_hogar"), _lugar(s, "lugares_vecinos")
    if hogar is None or vecinos is None:
        return False
    pid = "historia:" + l["id"] + ":pareja"
    g = "m" if p.j.genero == "h" else "h"
    nombre = AJ.lista("nombres_pareja_" + g)[0]
    contacto = {"id": pid, "nombre": nombre, "apellido": AJ.lista("apellidos_pareja")[0],
                "genero": g, "edad": 18, "lugar": hogar.id, "mapa": hogar.mapa,
                "descripcion": tr("Una persona adulta de 1929, sin parentesco contigo."),
                "gustos": [], "regalos": [], "horario": [], "voz": p.j.voz}
    p.j.relaciones[pid] = {"estado": "conocida", "afinidad": numero("afinidad_inicial", 0, 100), "contacto": contacto, "ultimo": p.dia}
    pareja = C.social(p, pid)
    pareja["cuerpo"]["padres"] = []
    padres = l.get("padres_presentes", [])
    primero = next((r for r in padres if r.get("parentesco") == "padre"), padres[0] if padres else None)
    segundo = next((r for r in padres if r is not primero), None)
    futuros = []
    for i, fuente in enumerate((primero, segundo)):
        fuente = fuente or {}
        futuros.append({"id": fuente.get("id") or "historia:" + l["id"] + ":progenitor:" + str(i),
            "nombre": fuente.get("nombre") or AJ.lista("nombres_padres")[i],
            "apellido": fuente.get("apellido") or (p.j.apellido if i == 0 else AJ.lista("otros_apellidos")[0]),
            "genero": fuente.get("genero") or ("h" if i == 0 else "m"),
            "parentesco": fuente.get("parentesco") or ("padre" if i == 0 else "madre")})
    otros = []
    for i, g in enumerate(("m", "h")):
        r = FC._crear(p, AJ.lista("otros_nombres")[i], 18, vecinos, [], "historia",
            ident="historia:" + l["id"] + ":otra_familia:" + str(i), genero=g)
        r["apellido"] = AJ.lista("otros_apellidos")[0]
        otros.append(r["id"])
    f.update(iniciada=True, pareja=pid, futuros=futuros, otros=otros, citas=[],
             obra=None, nacimiento=None, hijo=None, otro_hijo=None, ultimo_resumen=None)
    return True


def pareja(s):
    return C.social(s.p, datos(s).get("pareja")) if datos(s).get("pareja") else None


def cita(s):
    if not permitido(s) or not _vivo(pareja(s)):
        return False
    f, p = datos(s), s.p
    hogar = _lugar(s, "lugares_hogar")
    if not _aqui(p, hogar):
        return False
    r = p.j.relaciones[f["pareja"]]
    if C.edad(p, pareja(s)) < 18:
        return False
    cuerpo = C.cuerpo(p)
    p.pasar_horas(numero("minutos_cita", 1, 1440) / 60)
    if C.cuerpo(p) is not cuerpo or not permitido(s) or not _vivo(pareja(s)):
        return False
    r["afinidad"] = min(100, r.get("afinidad", 0) + numero("afinidad_cita", 1, 100))
    f["citas"].append({"dia": p.dia, "persona": f["pareja"], "consentida": True})
    p.decir(tr("Compartís un paseo y una conversación. Ambos decidís conoceros mejor."), True)
    return True


def formalizar(s):
    if not permitido(s) or not _vivo(pareja(s)) or C.edad(s.p, pareja(s)) < 18:
        return False
    p, f = s.p, datos(s)
    r = p.j.relaciones[f["pareja"]]
    if r.get("afinidad", 0) < numero("afinidad_pareja", 70, 100) or p.j.pareja not in ("", f["pareja"]):
        return False
    r.update(estado="pareja", consentimiento=True, ultimo=p.dia)
    p.j.pareja = f["pareja"]
    p.decir(tr("Ambos aceptáis una relación. Sois dos personas adultas sin parentesco."), True)
    return True


def construir(s):
    p, f = s.p, datos(s)
    hogar = _lugar(s, "lugares_hogar")
    if not permitido(s) or not _aqui(p, hogar) or f.get("obra"):
        return False
    propietario = V.estado(p).setdefault("casas", {}).get(hogar.id)
    if propietario and propietario != linea(s)["id"]:
        return False
    coste = int(numero("precio_obra"))
    if not p.pagar(coste):
        return False
    V.estado(p)["casas"][hogar.id] = linea(s)["id"]
    f["obra"] = {"desde": p.dia, "hasta": p.dia + max(1, int(numero("dias_obra", 1))),
                 "pagado": coste, "terminada": False, "dueno": C.cuerpo(p)["id"]}
    if RE.activo(p):
        f["obra"]["minutos_inicio"] = RE.transcurrido(p)
        f["obra"]["minutos_total"] = (f["obra"]["hasta"] - p.dia) * 1440
    p.decir(tr("Contratas la construcción de la casa familiar. La obra avanzará con el calendario."), True)
    return True


def aplicar_casa(s):
    l, f = linea(s), datos(s)
    hogar = _lugar(s, "lugares_hogar")
    if l is None or hogar is None:
        return
    obra = f.get("obra") or {}
    if obra.get("terminada"):
        hogar.tipo = "casa"
        retirados = s.p.j.comunidad.empresa_temporal.get("patrimonio", {}).get("lineas", {}).get(l["id"], {}).get("retirados", [])
        if V.epoca(s.p) == V.PASADO and hogar.id not in s.p.j.propiedades and hogar.id not in retirados:
            s.p.j.propiedades.append(hogar.id)


def nacimiento(s):
    p, f = s.p, datos(s)
    hospital = _lugar(s, "hospitales")
    if not permitido(s) or not _aqui(p, hospital) or not (f.get("obra") or {}).get("terminada") or f.get("nacimiento"):
        return False
    destino = f["futuros"][0]
    if not FC.esperar_nacimiento(p, hospital, destino["nombre"],
            ident=destino["id"], genero=destino["genero"]):
        return False
    n = C.estado(p)["nacimientos"][-1]
    n["vence"] = C.estado(p)["tiempo_edad"] + numero("dias_gestacion", 1, 3650)
    f["nacimiento"] = {"id": n["id"], "vence": n["vence"], "pareja": f["pareja"],
                      "madre": C.cuerpo(p)["id"] if p.j.genero == "m" else pareja(s)["id"]}
    p.decir(tr("Acordáis esperar un nacimiento. La otra familia también prepara la llegada de su hijo; cada criatura tendrá sus propios progenitores."), True)
    return True


def _futuro(s, r, destino):
    """Enlaza la identidad; una vista del futuro ya existente conserva edad y salud."""
    r.update(nombre=destino["nombre"], apellido=destino["apellido"], genero=destino["genero"])
    l, p = linea(s), s.p
    perfil = l["perfiles"][V.PRESENTE]
    e = perfil["ciclo_vida"]
    if destino["id"] not in e["familia"]:
        c = C.nuevo_cuerpo(p, edad=numero("edad_padres_futuro", 18, 100), ident=destino["id"])
        c.update(marca=e.get("tiempo_edad", 0.), marca_salud=e.get("tiempo_salud", 0.))
        e["familia"][destino["id"]] = dict(copy.deepcopy(r), cuerpo=c, origen="historia_futura",
            lugar="casa_abuela", mapa="puerto_bravo", parentesco=destino["parentesco"])
    e["familia"][destino["id"]]["padres"] = list(r.get("padres", []))
    e["familia"][destino["id"]]["origen_historico"] = l["id"]
    padres = e["jugador"].setdefault("padres", [])
    if destino["id"] not in padres:
        padres.append(destino["id"])


def _crianza(s):
    p, l, f = s.p, linea(s), datos(s)
    hijos = [C.estado(p)["familia"].get(f.get(k)) for k in ("hijo", "otro_hijo")]
    hijos = [h for h in hijos if _vivo(h) and C.edad(p, h) < 18]
    if not hijos or f.get("ultimo_resumen") == p.dia:
        return
    f["ultimo_resumen"] = p.dia
    edad = min(int(C.edad(p, h)) for h in hijos)
    diario = l.get("diario", [])
    if not diario:
        # Otras líneas antiguas podían quedar sin copia. Se respeta el diario
        # del titular, incluso si se vació, y nunca se escribe sobre él.
        compartida = D.compartida(p)
        if compartida["persona"] != l.get("origen"):
            diario = compartida["filas"]
    filas = [x for x in diario if
        isinstance(x.get("primera"), dict) and int(x["primera"].get("edad_dias", -C.ANIO) / C.ANIO) == edad]
    fuente = filas[(p.dia - 1) % len(filas)] if filas else None
    registro = {"dia": p.dia, "hijos": [h["id"] for h in hijos], "edad": edad,
                "fuente": copy.deepcopy(fuente)}
    l["resumenes"].append(registro)
    if fuente is None:
        p.decir(tr("La crianza continúa. No hay elecciones de infancia guardadas para esta edad: el diario no inventa lo que falta."))
    else:
        ficha = next((x for x in p.datos.get("infancia_actividades", []) if x.get("id") == fuente.get("actividad")), {})
        nombre = ficha.get("nombre") or fuente.get("actividad", "")
        p.decir(tr("Hoy los niños comparten una actividad reflejada en tus elecciones guardadas: {actividad}. El registro conserva el resultado original, sin inventar calificaciones.").format(actividad=nombre))


def obra_ausencia(s):
    """La casa ya pagada continúa; no adelanta embarazo ni edades de la familia."""
    p, l = s.p, linea(s)
    if not RE.activo(p) or l is None:
        return
    obra = l.get("familia", {}).get("obra")
    if not isinstance(obra, dict) or obra.get("terminada") or not obra.get("pagado"):
        return
    ahora = RE.transcurrido(p)
    reloj = RE.reloj(p, V.PASADO)
    dia = p.dia if V.epoca(p) == V.PASADO else (reloj or {}).get("dia", obra["desde"])
    # Migrar obras antiguas sin regalar trabajo no observado.
    inicio = obra.setdefault("minutos_inicio", ahora)
    plazo = obra.setdefault("minutos_total", max(0, obra["hasta"] - dia) * 1440)
    if ahora + 1e-7 >= inicio + plazo:
        obra["terminada"] = True
        aplicar_casa(s)
        p.decir(tr("La casa familiar está terminada. Ya puedes vivir en ella y criar a tu familia."), True)


def actualizar(s):
    obra_ausencia(s)
    if not s.activa():
        return
    p, f = s.p, datos(s)
    if not f.get("iniciada"):
        iniciar(s)
        f = datos(s)
    obra = f.get("obra") or {}
    if obra and not obra.get("terminada") and not RE.activo(p) and p.dia >= obra["hasta"]:
        obra["terminada"] = True
        aplicar_casa(s)
        p.decir(tr("La casa familiar está terminada. Ya puedes vivir en ella y criar a tu familia."), True)
    n = f.get("nacimiento") or {}
    if n:
        e = C.estado(p)
        propio = next((x for x in e["nacimientos"] if x.get("id") == n["id"]), {})
        if propio.get("hijo") and not f.get("hijo"):
            f["hijo"] = propio["hijo"]
            _futuro(s, e["familia"][f["hijo"]], f["futuros"][0])
        if e["tiempo_edad"] >= n["vence"] and not f.get("otro_hijo"):
            padres = [e["familia"].get(k) for k in f["otros"]]
            hogar = _lugar(s, "lugares_vecinos")
            if hogar is not None and all(_vivo(r) for r in padres):
                destino = f["futuros"][1]
                r = FC._crear(p, destino["nombre"], 0, hogar, f["otros"], "nacimiento",
                              ident=destino["id"], genero=destino["genero"])
                f["otro_hijo"] = r["id"]
                _futuro(s, r, destino)
    _crianza(s)
