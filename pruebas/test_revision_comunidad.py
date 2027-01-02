"""La revisión local no ocupa una versión oficial ni busca una etiqueta inventada."""
from juego import VERSION, VERSION_BASE, actualizador as A, fuentes_oficiales as F
from pruebas.test_actualizador import _edicion_oficial  # noqa: F401
from pruebas.test_fuentes_oficiales import instalacion, servidor


def test_revision_local_y_siguiente_version_oficial_se_ordenan():
    assert VERSION_BASE == '1.8.11'
    assert VERSION == '1.8.11.1'
    assert A.es_mas_nueva(VERSION, '1.8.10.18')
    assert A.es_mas_nueva(VERSION, '1.8.10.17')
    assert not A.es_mas_nueva('1.8.10.17', VERSION)
    assert A.es_mas_nueva(VERSION, '1.8.10.16')
    assert not A.es_mas_nueva('1.8.10.16', VERSION)
    assert A.es_mas_nueva(VERSION, '1.8.10.15')
    assert not A.es_mas_nueva('1.8.10.15', VERSION)
    assert A.es_mas_nueva(VERSION, '1.8.10.14')
    assert A.es_mas_nueva(VERSION, '1.8.10.13')
    assert A.es_mas_nueva(VERSION, '1.8.10.12')
    assert not A.es_mas_nueva(VERSION, VERSION)
    partes = VERSION.split('.')
    assert len(partes) == 4 and partes[:3] == VERSION_BASE.split('.')
    assert partes[3].isdigit() and int(partes[3]) > 0
    assert A.es_mas_nueva(VERSION, VERSION_BASE)
    assert A.es_mas_nueva(VERSION, '1.8.10.3')
    assert A.es_mas_nueva(VERSION, '1.8.10.4')
    assert A.es_mas_nueva(VERSION, '1.8.10.5')
    assert A.es_mas_nueva(VERSION, '1.8.10.6')
    assert A.es_mas_nueva(VERSION, '1.8.10.7')
    assert A.es_mas_nueva(VERSION, '1.8.10.8')
    assert A.es_mas_nueva(VERSION, '1.8.10.9')
    assert A.es_mas_nueva(VERSION, '1.8.10.11')
    assert A.es_mas_nueva(VERSION, '1.8.10.10')
    assert A.es_mas_nueva('1.8.12', VERSION)
    assert not A.es_mas_nueva(VERSION_BASE, VERSION)


def test_fuentes_predeterminadas_son_la_base_oficial_no_la_revision(instalacion):
    red = servidor(version=VERSION_BASE)
    resultado = F.sincronizar(abrir=red)
    assert resultado['receipt']['tag'] == 'v1.8.11'
    assert any('/git/ref/tags/v1.8.11' in u for u in red.pedidos)
    assert not any('v' + VERSION in u for u in red.pedidos)


def test_catalogo_en_linea_conserva_el_mundo_oficial_y_excluye_los_trenes_locales(datos_de_serie):
    import json
    from pathlib import Path
    from juego import enlinea, rutas
    oficial = json.loads((Path(rutas.base()) / 'servidor/mundo.json').read_text(encoding='utf-8'))
    actual = enlinea.mundo_servidor()
    assert enlinea.mundo_canonico(actual) == enlinea.mundo_canonico(oficial)
    assert actual['version'] == VERSION_BASE
    assert not any(k.startswith('ferro_') for k in actual['modelos'])
