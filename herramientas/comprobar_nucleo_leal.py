"""Comprueba la detección de daño amistoso y pérdida de invitaciones del núcleo."""
import argparse
import os
import subprocess
import sys

os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

CONTROLES = {
    "cierre_muerte": (
        "from juego import ciclo_vida as C\n"
        "C.cerrar_cuerpo = lambda *a, **kw: True\n",
        "test_nucleo_bajas.py::test_muerte_abstracta_cierra_cuerpo_y_conserva_patrimonio_una_vez[defensa-False]"),
    "patrimonio": (
        "from juego.nucleo import Nucleo\n"
        "Nucleo.conservar_bienes = lambda *a, **kw: True\n",
        "test_nucleo_bajas.py::test_muerte_abstracta_cierra_cuerpo_y_conserva_patrimonio_una_vez[defensa-False]"),
    "retiro_directo": (
        "from juego import nucleo_banda as NB\n"
        "NB.dejar_rol = lambda *a: True\n",
        "test_nucleo_bajas.py::test_banda_echar_nativa_retirada_viva_conserva_cuerpo_y_bienes[False]"),
    "distancia": (
        "from juego import necesidades_npc as N\n"
        "N.conservar = lambda p, q: N.humano(q) and (N.justicia_npc.sometido(p, q) or N.activo(p) and bool(getattr(q, 'necesidades_npc', {}).get('fase')))\n",
        "test_nucleo_poblacion.py::test_poblacion_lejana_conserva_cuerpo_bolsillo_y_guardado"),
    "preflight": (
        # Los dos buscadores nativos ya protegen a terceros. Reintroducir
        # el recorrido antiguo de forma explícita para probar la regresión.
        "from juego import nucleo_banda as NB, ciclo_vida as C, necesidades_npc as N\n"
        "def enlazar_a_todos(p, ident, caidos=False):\n"
        "    return [q for q in N.actores(p) if C.cuerpo(p, q).get('id') == ident]\n"
        "NB._actores_preparar = enlazar_a_todos\n",
        "test_nucleo_salida_banda.py::test_preflight_fallido_no_inicializa_cuerpo_ni_alias_social_del_testigo"),
    "procedencia": (
        "from juego import nucleo_banda as NB\n"
        "NB.reclama = lambda *a: False\n",
        "test_nucleo_salida_banda.py::test_procedencia_nucleo_danada_no_se_trata_como_persona_ordinaria[marcador]"),
    "disolver": (
        "from juego import nucleo_banda as NB\n"
        "NB.retirar_grupo = lambda *a: True\n",
        "test_nucleo_salida_banda.py::test_disolver_falla_antes_de_tocar_personas_barrios_o_caja"),
    "custodia": (
        "from juego import nucleo_banda as NB\n"
        "original = NB.custodiar\n"
        "def perder_bienes(p, f, detencion):\n"
        "    ok = original(p, f, detencion)\n"
        "    if ok: p._necesidades_npc['miembros'][str(f['id'])]['cuerpo']['tr_bolsillo']['dinero'] = 0\n"
        "    return ok\n"
        "NB.custodiar = perder_bienes\n",
        "test_nucleo_salida_banda.py::test_arresto_sin_opcion_conserva_custodia_y_libera_el_mismo_cuerpo"),
    "retiro_banda": (
        "from juego import nucleo_banda as NB\n"
        "NB.pendientes = lambda *a: []\n",
        "test_nucleo_banda_cuerpo.py::test_retirar_ausente_conserva_fila_y_restaura_sin_teletransporte_ni_doble[False]"),
    "cuerpo_banda": (
        "from juego import nucleo_banda as NB\n"
        "original = NB.llamar\n"
        "def resetear(p, f):\n"
        "    q = original(p, f)\n"
        "    if q is not None: q.salud = 95.0\n"
        "    return q\n"
        "NB.llamar = resetear\n",
        "test_nucleo_banda_cuerpo.py::test_mandar_a_casa_y_llamar_conserva_cuerpo_salud_punteria_y_bienes"),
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
    if clave == "preflight":
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        print(resultado.stdout)
        if "AssertionError: CORE_PREFLIGHT_READ_ONLY" not in resultado.stdout:
            raise SystemExit("El control debe detectar que se modificó al testigo durante la comprobación.")
    else:
        resultado = subprocess.run([sys.executable, "-c", codigo], check=False)
    if resultado.returncode != 1:
        raise SystemExit("El control debe detectar el fallo con una aserción, no pasar ni fallar al recoger pruebas.")
    print("La prueba detectó el fallo intencionado de " + clave + ".")
