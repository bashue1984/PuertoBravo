"""Genera con Phonon las voces de las escenas de New Calder, 1929, en español y en inglés.

    .venv\\Scripts\\python.exe componentes_extra\\mod_new_calder\\voces.py es      las españolas, en data\\voces\\new_calder_es
    .venv\\Scripts\\python.exe componentes_extra\\mod_new_calder\\voces.py en      las inglesas, en data\\voces\\new_calder_en
                                                                            (necesita traduccion\\en\\mods\\new_calder.json)
    ... voces.py en mas                                                     repite solo las que no salieron, con más semillas

Usa lo mismo que las voces del juego (adjuntos\\voces_phonon, el modelo de D:\\Antigravity\\PhononAndroid\\modelo, en el
procesador): el protagonista, el narrador y Encarna suenan como en el resto de la historia. Las voces del catálogo de cada
idioma ya las llevan todas los personajes del juego, así que cada personaje de New Calder lleva una mezcla de dos que no
lleva nadie más (ni el protagonista, ni el narrador, ni Encarna entran en las mezclas). Cada frase se genera hasta veinte
veces y se queda la que mejor entiende el reconocedor; por debajo de 0,8 no se guarda. Lo ya hecho no se repite.
Las voces vienen con el juego (data\\voces); el componente mod-new-calder las coge de la misma carpeta.
"""
import itertools
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
COD = sys.argv[1] if len(sys.argv) > 1 else "es"
MAS = "mas" in sys.argv[2:]
FONO = os.path.join(RAIZ, "adjuntos", "voces_phonon")
if not os.path.isdir(FONO):                                    # en una copia de trabajo, adjuntos está en la carpeta principal
    FONO = os.path.join(r"D:\Antigravity\JuegoGTA", "adjuntos", "voces_phonon")
sys.path.insert(0, FONO)
sys.argv = [sys.argv[0], COD]                                 # producir_idioma lee el idioma de aquí al importarse

import soundfile as sf                                        # noqa: E402

import producir as P                                          # noqa: E402

HISTORIA = "new_calder"
MOD = os.path.join(RAIZ, "data", "mods", f"{HISTORIA}.json")
SALIDA = os.path.join(RAIZ, "data", "voces", f"{HISTORIA}_{COD}")
INFORME = os.path.join(AQUI, f"voces_{COD}.json")
# Los personajes de New Calder y si son hombre o mujer. Encarna y el narrador llevan la voz que tienen en el juego.
SEXO = {"Pilar": "mujer", "Remedios": "mujer", "Chema": "hombre", "Lucia": "mujer", "Aurelio": "hombre", "Nunzia": "mujer",
        "Tano": "hombre", "Fergus": "hombre", "Maeve": "mujer", "Callery": "mujer", "Briggs": "hombre", "Pell": "hombre",
        "Isaac": "hombre", "Halvorsen": "hombre", "Ottavio": "hombre"}
DEL_JUEGO = ("Narrador", "Encarna")
# Cuánto pesa la segunda voz de cada mezcla: así dos personajes que compartan una voz no suenan parecidos
PARTES = (0.5, 0.4, 0.6, 0.45, 0.55, 0.35, 0.65)
SEMILLAS = tuple(range(1, 21))
if MAS:                                                        # las que no salieron: solo esas, con más semillas
    SEMILLAS = tuple(range(21, 101))
    if COD != "es":
        # Una frase inglesa que empieza por un nombre español (Íñigo, Brígida) hace que el reconocedor la tome por
        # española y la descarte aunque se oiga en inglés. En este repaso cuenta solo que lo oído se parezca al texto.
        _entender = P.entender
        P.entender = lambda pcm, sr: (_entender(pcm, sr)[0], COD)
# Cómo se le escribe al modelo un nombre que pronuncia mal; el texto del juego no cambia, solo lo que se graba.
# Frases bien dichas que el reconocedor apunta con cifras («200,000» por «two hundred thousand») y por eso no llegan a 0,8:
# se aceptan desde 0,75, oídas una a una.
CIFRAS = {}
PRONUNCIA = {"en": {}}


def lineas_del_mod():
    mod = json.load(open(MOD, encoding="utf-8"))
    for m in mod.get("misiones", []):
        for k, paso in enumerate(m.get("pasos", [])):
            if paso.get("tipo") != "dialogo":
                continue
            for n, linea in enumerate(paso.get("lineas", [])):
                quien, texto = (linea.get("quien"), linea.get("texto")) if isinstance(linea, dict) else (linea[0], linea[1])
                yield m["id"], k, n, quien, texto


def guion():
    if COD == "es":
        for mid, k, n, quien, texto in lineas_del_mod():
            for sufijo, pj, g in P.formas(quien, texto):
                yield {"archivo": f"{mid}_{k + 1}_{n + 1}{sufijo}", "quien": quien, "texto": P.texto_para(texto, pj, g), "pj": pj, "g": g}
        return
    import producir_idioma as PI
    cat = json.load(open(os.path.join(RAIZ, "traduccion", COD, "mods", f"{HISTORIA}.json"), encoding="utf-8"))["textos"]
    for mid, k, n, quien, texto in lineas_del_mod():
        t = cat.get(texto)
        if not t:
            raise SystemExit(f"Falta la traducción de: {texto}")
        for sufijo, pj, g in P.formas(quien, t):
            dicho = PI.texto_para(t, pj, g)
            for a, b in PRONUNCIA.get(COD, {}).items():
                dicho = dicho.replace(a, b)
            yield {"archivo": f"{mid}_{k + 1}_{n + 1}{sufijo}", "quien": quien, "texto": dicho, "pj": pj, "g": g}


def reparto():
    """Las del juego para el protagonista, el narrador y Encarna; para los de New Calder, una mezcla de dos voces del idioma
    que no sea la de nadie más: ni el protagonista, ni el narrador ni Encarna entran, y ninguna pareja se repite (tampoco
    las de los otros componentes con voces)."""
    base = json.load(open(os.path.join(FONO, "reparto_final.json" if COD == "es" else f"reparto_{COD}.json"), encoding="utf-8"))
    cat = [json.loads(l) for l in open(P.CATALOGO, encoding="utf-8")]
    cat = [v for v in cat if (v.get("language") == COD or str(v.get("language", "")).startswith(COD)) and v.get("gender") in ("female", "male")]
    fuera = {e.get("id") for e in base["protagonista"].values()} | {base["personajes"][q].get("id") for q in DEL_JUEGO if q in base["personajes"]}
    vistas = set()
    for otro in os.listdir(os.path.dirname(AQUI)):                # las parejas que ya llevan los otros componentes
        ruta = os.path.join(os.path.dirname(AQUI), otro, f"reparto_{COD}.json")
        if otro != os.path.basename(AQUI) and os.path.exists(ruta):
            for e in json.load(open(ruta, encoding="utf-8")).get("personajes", {}).values():
                if e.get("tipo") == "mezcla":
                    vistas.add(frozenset((e.get("id"), e.get("con_id"))))
    r = {"protagonista": base["protagonista"], "personajes": {q: base["personajes"][q] for q in DEL_JUEGO if q in base["personajes"]}}
    for sexo in ("mujer", "hombre"):
        vs = [v for v in cat if (v["gender"] == "female") == (sexo == "mujer") and v["voice_id"] not in fuera]
        usos = {v["voice_id"]: 0 for v in vs}
        parejas = [p for p in itertools.combinations(vs, 2) if frozenset((p[0]["voice_id"], p[1]["voice_id"])) not in vistas]
        for k, quien in enumerate(q for q, s in SEXO.items() if s == sexo):
            a, b = min(parejas, key=lambda p: (usos[p[0]["voice_id"]] + usos[p[1]["voice_id"]], max(usos[p[0]["voice_id"]], usos[p[1]["voice_id"]])))
            parejas.remove((a, b))
            usos[a["voice_id"]] += 1
            usos[b["voice_id"]] += 1
            r["personajes"][quien] = {"tipo": "mezcla", "id": a["voice_id"], "con_id": b["voice_id"], "parte": PARTES[k % len(PARTES)],
                                      "voz": f"{a['name']} con {b['name']}"}
    return r


def main():
    import ptts
    rep = reparto()
    json.dump(rep, open(os.path.join(AQUI, f"reparto_{COD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    informe = json.load(open(INFORME, encoding="utf-8")) if os.path.exists(INFORME) else {}
    tts = ptts.TTS(P.MODELO, lang=COD)
    puestas = set()
    por_id = {}
    lineas = list(guion())
    os.makedirs(SALIDA, exist_ok=True)
    for i, l in enumerate(lineas, 1):
        salida = os.path.join(SALIDA, l["archivo"] + ".ogg")
        ya = informe.get(l["archivo"])
        if ya and ya.get("texto") == l["texto"] and ya.get("guardada") and os.path.exists(salida):
            continue
        if MAS and ya and ya.get("texto") == l["texto"] and ya.get("guardada"):
            continue
        if l["quien"] == P.PROTA:
            clave, esp = f"prota_{l['pj']}_{l['g']}", rep["protagonista"][f"{l['pj']}_{l['g']}"]
        else:
            clave, esp = f"nc_{COD}_{l['quien']}", rep["personajes"][l["quien"]]
        if clave not in puestas:
            if esp["tipo"] == "pura":
                tts.add_voice(clave, os.path.join(P.MODELO, "voces", esp["id"] + ".safetensors"))
            else:
                P.poner_voz(tts, clave, esp, por_id)
            puestas.add(clave)
        if COD == "es":
            r = P.probar(tts, clave, l["texto"], semillas=SEMILLAS, basta=0.95)
        else:
            import producir_idioma as PI
            r = PI.probar(tts, clave, l["texto"], semillas=SEMILLAS, basta=0.95)
        guardada = r["nota"] >= (0.75 if l["archivo"] in CIFRAS.get(COD, ()) else 0.8)
        if guardada:
            sf.write(salida, r["pcm"], tts.sample_rate, format="OGG", subtype="VORBIS")
        informe[l["archivo"]] = {"texto": l["texto"], "quien": l["quien"], "nota": r["nota"], "oido": r["oido"], "guardada": guardada}
        json.dump(informe, open(INFORME, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"{i}/{len(lineas)} {l['archivo']} {r['nota']}", flush=True)
    archivos = {l["archivo"] for l in lineas}
    malas = [k for k, v in informe.items() if k in archivos and not v.get("guardada")]
    print("FIN", COD, len(lineas), "frases;", len(lineas) - len(malas), "guardadas; sin guardar:", malas)


if __name__ == "__main__":
    main()
