"""Prueba el cambio explícito de idioma en ambos modos con el contenido empaquetado."""
import json
from pathlib import Path
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base / 'generated/python'), str(base / 'app/src/main/python')]
import puente
import movil_idioma


TITULOS = {'en': 'New game', 'es': 'Nueva partida', 'pt': 'Novo jogo', 'de': 'Neues Spiel', 'pl': 'Nowa gra',
           'ru': 'Новая игра', 'vi': 'Ván chơi mới', 'zh': '新游戏'}


def probar():
    with tempfile.TemporaryDirectory() as carpeta:
        def enviar(modo, clave, idioma):
            return json.loads(puente.accion(modo, clave, carpeta, idioma) or '{}')

        import data
        from string import Formatter
        catalogo = Path(next(iter(data.__path__))) / 'idiomas_movil.json'
        diccionario = json.loads(catalogo.read_text(encoding='utf-8'))
        assert set(diccionario) == set(TITULOS) - {'en'}
        def variables(texto):
            return sorted(k for _, k, _, _ in Formatter().parse(texto) if k)
        for tablas in diccionario.values():
            assert tablas.keys() == diccionario['es'].keys()
            for clave, traduccion in tablas.items():
                assert traduccion and variables(clave) == variables(traduccion)
        for codigo in (*TITULOS, 'en'):
            historia = enviar('original', 'inicio', codigo)
            from juego import i18n
            assert i18n.actual() == codigo
            from original import _indicaciones
            pista = i18n.tr("Usa las flechas arriba y abajo para moverte y pulsa Intro para elegir")
            assert _indicaciones(pista) == movil_idioma.t("Swipe right or left, then double tap to choose.")
            assert movil_idioma.t('On board') == diccionario.get(codigo, {}).get('On board', 'On board')
            from movil_medios import Biblioteca
            raiz = Path(carpeta)
            voces = {f'voces/prueba_{c}/uno.ogg': [] for c in ('en', 'es', 'de', 'pl')}
            (raiz / 'prueba.json').write_text(json.dumps(voces), encoding='utf-8')
            biblioteca = Biblioteca(raiz / 'prueba.json', raiz / 'audio.json')
            assert biblioteca.ajustes['idioma'] == (codigo if codigo in ('en', 'es', 'de', 'pl') else '')
            assert TITULOS[codigo] in (v for _, v in historia['opciones']), (codigo, historia['opciones'])
            assert enviar('original', 'pausa', codigo) == {}
            paseo = enviar('paseo', 'inicio', codigo)
            from paseo_pb import i18n as calle
            assert calle.actual() == codigo
            ruta = dict(paseo['opciones'])['seguir']
            assert ruta and (ruta == 'Follow route one step') == (codigo == 'en'), (codigo, ruta)
            for accion, nombre in (('trabajo', 'Courier jobs'), ('viajar', 'Travel'), ('trucos', 'Cheats')):
                vista = enviar('paseo', accion, codigo)
                assert vista['titulo'] == movil_idioma.t(nombre), vista
                enviar('paseo', 'atras', codigo)
            if codigo == 'es':
                enviar('paseo', 'este', codigo)
                posicion = puente._sesiones['paseo'].posicion
            elif codigo == 'pt':
                assert puente._sesiones['paseo'].posicion == posicion
            print(codigo, TITULOS[codigo], ruta, flush=True)
        try:
            enviar('original', 'inicio', '../en')
        except ValueError:
            return
        raise AssertionError('Se aceptó un código no permitido')


if __name__ == '__main__':
    probar()
