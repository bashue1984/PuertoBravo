"""Controles deliberados, solo para la rama de validación."""
from pathlib import Path
import subprocess
import sys

CASOS = [
    [
        "impedimento",
        "        if not puede_lanzar(p):",
        "        if False:",
        "test_lanzamiento_respeta_impedimentos_nativos_incluso_desde_menu_abierto[aturdido]"
    ],
    [
        "cantidad",
        "    lote[\"n\"] = int(lote[\"n\"]) - 1",
        "    lote[\"n\"] = int(lote[\"n\"])",
        "test_vuelo_al_reloj_del_jugador_y_consumo_real_diferido"
    ],
    [
        "autoria",
        "        propio = fuente.get(\"jugador\") is True and fuente.get(\"cuerpo\") == _cuerpo(p)",
        "        propio = False",
        "test_asesinato_se_completa_solo_despues_de_la_muerte_real"
    ],
    [
        "custodia",
        "    _estado(q).pop(\"comida\")",
        "    pass",
        "test_robar_custodia_cancela_consumo_y_conserva_marca_exacta"
    ],
    [
        "impacto",
        "math.dist(A.posicion(p, q), e[\"destino\"]) > AJ(\"radio_impacto\")",
        "False",
        "test_porcion_lanzada_no_causa_efecto_si_no_impacta[movido]"
    ],
    [
        "cuerpo",
        "        estado.clear()",
        "        pass",
        "test_nueva_comida_antes_del_primer_tick_no_reetiqueta_veneno_anterior"
    ],
    [
        "tiempo",
        "transcurrido = minutos if any(efecto is x for x in previos) else sobrantes",
        "transcurrido = minutos if any(efecto is x for x in previos) else 0.",
        "test_intervalo_compuesto_equivale_a_minutos_separados"
    ]
]

ruta = Path("juego/comida_peligrosa.py")
for nombre, antes, despues, caso in CASOS:
    original = ruta.read_text(encoding="utf-8")
    assert original.count(antes) == 1, nombre
    try:
        ruta.write_text(original.replace(antes, despues), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_comida_peligrosa.py::" + caso,
                            "-q", "--tb=short"], capture_output=True, text=True, encoding="utf-8")
        print(r.stdout, r.stderr)
        assert r.returncode == 1 and "1 failed" in r.stdout and ("AssertionError" in r.stdout or "E   assert " in r.stdout), nombre
        print("CONTROL_DETECTADO", nombre)
    finally:
        ruta.write_text(original, encoding="utf-8")
ruta = Path("juego/combate.py")
original = ruta.read_text(encoding="utf-8")
antes = "and not self.sis.comida_peligrosa.dano_pendiente(p)"
assert original.count(antes) == 1
try:
    ruta.write_text(original.replace(antes, "and True"), encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_comida_peligrosa.py::test_veneno_autorizado_sigue_en_espiritu_sin_permitir_nuevos_ataques", "-q", "--tb=short"],
                       capture_output=True, text=True, encoding="utf-8")
    print(r.stdout, r.stderr)
    assert r.returncode == 1 and "1 failed" in r.stdout and ("AssertionError" in r.stdout or "E   assert " in r.stdout)
    print("CONTROL_DETECTADO observador")
finally:
    ruta.write_text(original, encoding="utf-8")
subprocess.run([sys.executable, "-m", "pytest", "pruebas/test_comida_peligrosa.py", "-q", "--tb=short"], check=True)
