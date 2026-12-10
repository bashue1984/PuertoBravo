# Cobertura de las pruebas

Medida una vez el 06-12-2026 (issue 125, C17), sobre el código de la 1.8.5 en preparación, con
[coverage.py](https://coverage.readthedocs.io/) 7.18 y Python 3.15.

## Qué se midió

No la batería entera: una **muestra de 40 de los 242 archivos de prueba** (uno de cada seis, por orden alfabético:
`ls pruebas/test_*.py | awk 'NR%6==0'`), que son unos 64 de los 243 minutos de trabajo de la batería. La batería entera
tarda unas dos horas y no cabía en la máquina en ese momento. Las cifras son, por tanto, **un mínimo**: lo que cubre esa
muestra. Un archivo a 0 % aquí puede estar probado en un archivo que no entró en la muestra (de los 15 módulos de
`juego/` a 0 %, todos se nombran en alguna prueba de fuera de la muestra).

Resultado de la muestra: 542 pruebas pasadas y 3 fallidas (ver abajo), en 13 minutos con 6 procesos.

| Carpeta | Archivos | Sentencias | Ejecutadas | Cobertura | Archivos a 0 % |
|---|---:|---:|---:|---:|---:|
| `juego/` | 287 | 115 440 | 48 780 | 42 % | 15 |
| `servidor/` | 18 | 6 684 | 2 892 | 43 % | 3 |
| `editor/` | 69 | 4 495 | 2 789 | 62 % | 9 |
| `herramientas/` | 32 | 5 146 | 612 | 12 % | 22 |

Algunos módulos grandes: `juego/partida.py` 70 %, `juego/conduccion.py` 72 %, `juego/combate.py` 66 %,
`juego/menus_opciones.py` 72 %.

## Lo que ninguna prueba ejecuta

Confirmado con la muestra y buscando en todas las pruebas:

- **`MezcladorAL`, el motor de sonido envolvente** (`juego/audio_al.py`, 14 % en la muestra): las pruebas usan el
  mezclador clásico; de `audio_al` solo se ejecutan `crear`, `entorno_de` y las tablas. El motor de OpenAL solo se prueba a
  mano con `probar_openal.bat` y `herramientas/probar_motor_envolvente.py`.
- **Las herramientas de compilación**: `herramientas/crear_mods_ejemplo.py`, `crear_packs.py`, `pack_generador.py`,
  `pack_genny.py`, `mod_bahia_ocaso.py`, `generar_datos.py`, `cifrar_datos.py`, `poner_numpy_antiguo.py`,
  `preparar_phonon.py`... a 0 %. Las ejecuta `compilar.bat`; ninguna prueba las llama.
- **La ronda en inglés**: de las tres pruebas de `pruebas/en_ronda.py`, dos (todos los lugares y la partida larga) solo se
  lanzaban a mano. Desde el 06-12-2026 las lanza `pruebas/test_172_ingles.py` con las demás. La de todos los lugares ha
  destapado textos sin traducir (está marcada como fallo esperado hasta que se traduzcan).

## Las tres que fallaron durante la medida

- `test_183_hijos.py::test_sonidos_nuevos_en_todos_los_packs`: los packs realista, alternativo, retro y envolvente no
  tienen `cisterna` ni `urna`, los dos sonidos nuevos de serie (806 frente a 804).
- `test_171_foro2.py::test_por_todas_las_salidas_se_sale_en_vehiculo_llegando_por_cualquier_lado` y
  `test_184_mecanico_mas.py::test_medio_turno_dos_coches_media_paga_y_no_cuenta_para_el_contrato`: pasaron en las otras
  pasadas del mismo día; fallan de tarde en tarde (dependen del azar: una detención por el camino, el dinero de la jornada).

## Cómo repetirlo

Con el lanzador de siempre: cada pytest que lanza mide su parte gracias a `COVERAGE_PROCESS_START` y un
`sitecustomize.py` que arranca coverage, y al final se juntan.

1. Instalar coverage en el entorno: `.venv\Scripts\python.exe -m pip install coverage`
2. En una carpeta fuera del proyecto (por ejemplo `%TEMP%\cobertura`), dos archivos:
   - `arranque\sitecustomize.py` con:

         import coverage
         coverage.process_startup()

   - `coveragerc` con:

         [run]
         parallel = true
         source =
             juego
             servidor
             editor
             herramientas
         data_file = C:/ruta/a/cobertura/datos/.coverage

3. Desde la raíz del proyecto (en cmd):

       set COVERAGE_PROCESS_START=C:\ruta\a\cobertura\coveragerc
       set PYTHONPATH=C:\ruta\a\cobertura\arranque
       .venv\Scripts\python.exe herramientas\probar_rapido.py
       set COVERAGE_RCFILE=C:\ruta\a\cobertura\coveragerc
       .venv\Scripts\python.exe -m coverage combine
       .venv\Scripts\python.exe -m coverage report --sort=cover
       .venv\Scripts\python.exe -m coverage html -d C:\ruta\a\cobertura\html

   Sin rutas, `probar_rapido.py` pasa la batería entera; con rutas, solo esos archivos (como en la muestra de arriba).
   Con coverage, cada prueba tarda más o menos el doble.

`herramientas/probar_rapido.py` aparece medido también (el propio lanzador): no cuenta como probado.
