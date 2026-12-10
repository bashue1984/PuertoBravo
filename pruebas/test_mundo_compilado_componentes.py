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
    assert not mod.get('info',{}).get('sin_conexion')
    data=M.cargar_datos(traducir=False)
    assert not data['errores_mods']
    return mod,data


def test_exported_world_contains_the_installed_component():
    mod,data=loaded()
    world=enlinea.mundo_servidor()
    assert world['huella']==enlinea.huella_datos(data)
    assert 'marisma_negra' in world['mapas']
    for source,destination in (('mapas','mapas'),('armas','armas'),('vehiculos','modelos'),('misiones','misiones')):
        expected={row['id'] for row in mod[source] if row.get('tipo')!='defensa' and not row.get('honrada')}
        assert expected and expected <= set(world[destination]),source
    for weapon in mod['armas']:
        assert world['armas'][weapon['id']]['dano']==weapon['dano']
        assert world['armas'][weapon['id']]['alcance']==weapon['alcance']
    assert 'mn_pb_salida' in {p['id'] for p in world['mapas']['puerto_bravo']['lugares']}
    assert 'mn_mar_muelle' in {p['id'] for p in world['mapas']['mar']['lugares']}
    assert 'gas_pimienta' not in world['armas']
    assert 'joyeria_pb' in {p['id'] for m in data['mapas'] for p in m.get('lugares', [])}
    assert 'joyeria_pb' in M.solo_sin_conexion(data, 'lugares')
    assert 'joyeria_pb' not in {p['id'] for m in world['mapas'].values() for p in m['lugares']}


def test_mod_control_changes_identity_but_defense_does_not(monkeypatch):
    mod,data=loaded()
    world=enlinea.mundo_servidor()
    load=M.cargar_datos
    def no_mods(*args,**kwargs):
        kwargs['con_mods']=False
        return load(*args,**kwargs)
    with monkeypatch.context() as controlled:
        controlled.setattr(M,'cargar_datos',no_mods)
        base_world=enlinea.mundo_servidor()
    assert world['huella']!=base_world['huella']
    assert 'marisma_negra' not in base_world['mapas']
    assert 'mn_fisga' in world['armas'] and 'mn_fisga' not in base_world['armas']
    assert 'mn_barca' in world['modelos'] and 'mn_barca' not in base_world['modelos']
    assert 'mn01' in world['misiones'] and 'mn01' not in base_world['misiones']
    changed=copy.deepcopy(data)
    pepper=next(w for w in changed['armas'] if w['id']=='gas_pimienta')
    assert pepper['tipo']=='defensa'
    pepper.update(dano=9876,alcance=5432,cadencia=.123,precision=.987)
    assert enlinea.huella_datos(changed)==world['huella']
    # Removing the offline jewelry shop also leaves the online world unchanged.
    without_shop=copy.deepcopy(data)
    for game_map in without_shop['mapas']:
        game_map['lugares']=[p for p in game_map.get('lugares', []) if p['id']!='joyeria_pb']
    assert enlinea.huella_datos(without_shop)==world['huella']
    # Positive control prevents a constant/broken fingerprint from passing.
    next(w for w in changed['armas'] if w['id']=='mn_fisga')['dano']+=1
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
