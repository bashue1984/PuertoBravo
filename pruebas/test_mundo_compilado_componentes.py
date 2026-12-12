"""Candidate-only verification of the real export with installed components.

This deliberately does not compare against the source pack set's static world.
The harness must bind the candidate pyc, component bytes and this test's hash.
"""
import copy
import shutil
from pathlib import Path
import sys
import pytest
from juego import cifrado, enlinea, mundo as M, rutas

pytestmark = pytest.mark.skipif(not getattr(sys, 'frozen', False), reason='requires compiled candidate and its signed optional components')


def loaded():
    path=Path(rutas.MODS)/'marisma_negra.pbm'
    assert path.is_file(), 'The reviewed candidate includes signed Marisma'
    mod=cifrado.leer_json(str(path))
    assert mod.get('info',{}).get('sin_conexion') is True
    data=M.cargar_datos(traducir=False)
    assert not data['errores_mods']
    return mod,data


def test_exported_world_contains_the_installed_component():
    mod,data=loaded()
    world=enlinea.mundo_servidor()
    assert world['huella']==enlinea.huella_datos(data)
    assert 'marisma_negra' in {m['id'] for m in data['mapas']}
    assert 'mn_fisga' in {a['id'] for a in data['armas']}
    assert 'marisma_negra' not in world['mapas']
    for source,destination in (('mapas','mapas'),('armas','armas'),('vehiculos','modelos'),('misiones','misiones')):
        excluded={row['id'] for row in mod[source]}
        assert excluded and excluded.isdisjoint(world[destination]),source
    assert 'mn_pb_salida' not in {p['id'] for p in world['mapas']['puerto_bravo']['lugares']}
    assert 'mn_mar_muelle' not in {p['id'] for p in world['mapas']['mar']['lugares']}
    for relative in ('lib/servidor/mundo.json', 'servidor/otros_sistemas/servidor/mundo.json'):
        exported=cifrado.leer_json(str(Path(rutas.base())/relative))
        assert exported['huella']==world['huella']
        assert exported['mapas']==world['mapas']
    assert 'gas_pimienta' not in world['armas']
    assert 'joyeria_pb' in {p['id'] for m in data['mapas'] for p in m.get('lugares', [])}
    assert 'joyeria_pb' in M.solo_sin_conexion(data, 'lugares')
    assert 'joyeria_pb' not in {p['id'] for m in world['mapas'].values() for p in m['lugares']}


def test_offline_mod_and_defense_are_excluded_but_online_weapon_changes_identity():
    mod,data=loaded()
    world=enlinea.mundo_servidor()
    assert 'marisma_negra' not in world['mapas']
    assert 'mn_fisga' not in world['armas']
    assert 'mn_barca' not in world['modelos']
    assert 'mn01' not in world['misiones']
    changed=copy.deepcopy(data)
    for ident in ('gas_pimienta', 'mn_fisga'):
        weapon=next(w for w in changed['armas'] if w['id']==ident)
        weapon.update(dano=9876,alcance=5432,cadencia=.123,precision=.987)
    assert enlinea.huella_datos(changed)==world['huella']
    without_shop=copy.deepcopy(data)
    for game_map in without_shop['mapas']:
        game_map['lugares']=[p for p in game_map.get('lugares', []) if p['id']!='joyeria_pb']
    assert enlinea.huella_datos(without_shop)==world['huella']
    # An ordinary online weapon must still alter the fingerprint.
    normal=next(w for w in changed['armas'] if w['id'] in world['armas'])
    normal['dano']+=1
    assert enlinea.huella_datos(changed)!=world['huella']


def test_mod_escrito_a_mano_se_rechaza_y_el_editor_lo_convierte(tmp_path, monkeypatch):
    """El cargador protegido acepta el mod después de guardarlo con el editor."""
    from editor import modelo

    assert cifrado.COMPILADO
    original = Path(rutas.MODS)
    copia = tmp_path / "mods"
    shutil.copytree(original, copia)
    assert {p.relative_to(copia): p.read_bytes() for p in copia.rglob("*") if p.is_file()} == {
        p.relative_to(original): p.read_bytes() for p in original.rglob("*") if p.is_file()}
    archivo = copia / "a_mano.json"
    try:
        with monkeypatch.context() as control:
            control.setattr(rutas, "MODS", str(copia))
            assert not M.cargar_datos()["errores_mods"]
            cifrado.escribir_json(str(archivo), {"comidas": [{"nombre": "Pan con trampa", "precio": 1, "salud": 999}]}, cifrado=False)
            rechazado = M.cargar_datos()
            assert cifrado.COMPILADO and not cifrado.esta_cifrado(str(archivo))
            assert any("a_mano.json" in e and "editor de mods" in e for e in rechazado["errores_mods"])
            assert not any(c["nombre"] == "Pan con trampa" for c in rechazado["comidas"])
            mod = modelo.Mod.cargar(str(archivo))
            apartado = mod.guardar()
            assert mod.ruta.endswith("a_mano.pbm") and cifrado.esta_cifrado(mod.ruta)
            assert apartado.endswith("a_mano.json.original") and Path(apartado).is_file()
            aceptado = M.cargar_datos()
            assert cifrado.COMPILADO and not aceptado["errores_mods"]
            assert any(c["nombre"] == "Pan con trampa" for c in aceptado["comidas"])
    finally:
        assert rutas.MODS == str(original)
        M.cargar_datos()
