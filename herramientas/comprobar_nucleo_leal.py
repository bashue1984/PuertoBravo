"""Comprueba la detección de daño amistoso y pérdida de invitaciones del núcleo."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "retorno": (
        "from juego import nucleo_combate as NC\n"
        "NC.ataque = lambda *a: False\n",
        "test_nucleo_combate.py::test_disparo_devuelto_roba_antes_de_matar_y_pertenece_al_defensor"),
    "botin_npc": (
        "from juego import nucleo_combate as NC\n"
        "NC.robar = lambda *a: False\n",
        "test_nucleo_combate.py::test_disparo_devuelto_roba_antes_de_matar_y_pertenece_al_defensor"),
    "riesgos": (
        "from juego import nucleo_lealtad as NL\n"
        "NL.protegido = lambda *a, **kw: False\n",
        "test_nucleo_riesgos_banda.py::test_venganza_fallida_no_mata_con_proteccion_pero_no_regala_victoria[invencible]"),
    "lealtad": (
        "from juego import nucleo_lealtad as NL\n"
        "NL.leal = lambda *a: False\n",
        "test_nucleo_lealtad_banda.py::test_traicion_nativa_no_roba_ni_deserta_antes_de_efectos"),
    "proteccion": (
        "from juego import nucleo_estado as NE\n"
        "NE.unidos = lambda *a: False\n",
        "test_nucleo_leal.py::test_dano_mutuo_no_causa_heridas_robo_delitos_ni_baja[jugador]"),
    "agenda": (
        "from juego import nucleo_agenda as NA\n"
        "NA.reprogramar = lambda *a: False\n",
        "test_nucleo_agenda.py::test_plan_perdido_no_desaparece_ni_reduce_afinidad"),
}



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=tuple(CONTROLES), required=True)
    clave = parser.parse_args().control
    cambio, caso = CONTROLES[clave]
    seleccion = "pruebas/" + caso
    codigo = cambio + "\nimport pytest\nraise SystemExit(pytest.main(" + repr([seleccion, "-q"]) + "))"
    resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe detectar el fallo con una aserción, no pasar ni fallar al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
