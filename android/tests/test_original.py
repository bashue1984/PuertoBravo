"""Pruebas del juego sin pantalla ni bibliotecas de escritorio."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "android/app/src/main/python"))
from original import Original


class Historia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.iniciar()

    def iniciar(self):
        self.original = Original(self.carpeta)
        self.ir("inicio")

    def ir(self, tecla):
        datos = self.original.accion(tecla)
        json.dumps(datos, allow_nan=False)
        if "titulo" in datos:
            self.vista = datos
        return datos

    def elegir(self, nombre):
        tecla = next(k for k, v in self.vista["opciones"] if v.startswith(nombre))
        return self.ir(tecla)

    def empezar(self, genero="As female"):
        self.elegir("New game")
        self.elegir("Dani Roca")
        self.elegir(genero)
        self.assertEqual(self.vista["titulo"], "Story")
        self.assertIn("Puerto Bravo", self.vista["texto"])
        self.elegir("Next line")
        self.elegir("Skip scene")
        self.assertIn("tutorial", self.vista["titulo"])
        self.elegir("No, I know how to play")
        self.assertTrue(self.vista["caminar"])
        self.assertTrue(self.vista["calle"])
        self.assertIn("Calle Mayor", self.vista["texto"])
        self.assertIn(["tecla:space", "Attack"], self.vista["opciones"])

    def test_opciones_audio_movil_y_atajo_comparten_ajustes(self):
        from movil_medios import Biblioteca
        indice = self.carpeta / "medios.json"
        indice.write_text(json.dumps({"sonidos/por_defecto/paso_acera0.flac": [.32, 4400]}))
        with patch("movil_motor.Biblioteca", lambda _, ajustes: Biblioteca(indice, ajustes)):
            self.iniciar()
            self.elegir("Options")
            def comprobar_inicio():
                filas = [v for k, v in self.vista["opciones"]]
                self.assertEqual(filas[0], "Game audio", filas)
                self.assertEqual(filas.count("Game audio"), 1)
            comprobar_inicio()
            self.ir("aceptar")
            self.elegir("Street ambience, on")
            self.assertEqual(self.original.app.cfg["vol_ambiente"], 0)
            self.elegir("Effects volume")
            self.elegir("30 percent")
            self.assertEqual(self.original.app.cfg["vol_efectos"], .3)
            self.ir("atras")
            comprobar_inicio()
            self.ir("atras")
            self.elegir("Game audio")
            self.assertIn("Street ambience, off", dict(self.vista["opciones"]).values())
            self.iniciar()
            self.assertFalse(self.original.medios.ajustes["ambiente"])
            self.assertEqual(self.original.app.cfg["vol_efectos"], .3)
            ganancias = []
            for valor in (30, 100):
                self.original.medios.ajustes["efectos"] = valor
                self.original.app.aplicar_volumenes()
                self.original.app.mez.sonar("paso_acera0", vol=.5)
                ganancias.append(self.original.sonidos[-1][1])
            self.assertGreater(ganancias[1], 0)
            self.assertAlmostEqual(ganancias[0] / ganancias[1], .3)
            self.assertEqual(self.original.app.cfg["vol_ambiente"], 0)
            etiquetas = [(k, v) for k, v in self.vista["opciones"] if v == "Game audio"]
            self.assertEqual(len(etiquetas), 1)
            self.assertTrue(etiquetas[0][0].startswith("fila:"))
            self.empezar()
            self.ir("tecla:escape")
            self.elegir("Options")
            comprobar_inicio()
            self.elegir("Game audio")
            self.assertIn("Street ambience, off", dict(self.vista["opciones"]).values())

    def test_foco_hablado_sin_activar_y_seleccion_sincronizada(self):
        primera, segunda = self.vista["opciones"][:2]
        self.assertEqual(primera[1], "New game")
        self.assertEqual(segunda[1], "New game from birth")
        self.assertEqual(primera[0], self.vista["seleccion"])
        mover = segunda[0].replace("fila:", "foco:")
        self.ir(mover)
        self.assertEqual(self.ir("inicio")["seleccion"], segunda[0])
        self.assertEqual(self.ir("arriba")["seleccion"], primera[0])
        self.ir("aceptar")
        self.assertIn("Choose your character", self.vista["titulo"])
        original = self.vista["seleccion"]
        self.ir(mover)
        self.assertEqual(self.ir("inicio")["seleccion"], original)

    def test_barrido_usa_voz_y_sonido_del_menu(self):
        _, serie, _ = self.vista["seleccion"].split(":")
        gesto = "barrido:" + serie + ":"
        self.original.app.cfg["menu_posicion"] = False
        d = self.ir(gesto + "down")
        self.assertEqual(d["texto"], "New game from birth")
        self.assertEqual([a[0] for a in d["sonidos"]], ["menu_mover"])
        self.ir("norte")
        normal = self.ir("sur")
        for key in ("seleccion", "texto", "sonidos"):
            self.assertEqual(normal[key], d[key])
        self.ir(gesto + "up")
        borde = self.ir(gesto + "up")
        self.assertEqual(borde["texto"], "Exit")
        self.assertEqual([a[0] for a in borde["sonidos"]], ["menu_borde"])
        self.ir(gesto + "down")
        elegido = self.ir(gesto + "return")
        self.assertEqual(elegido["titulo"], "Choose your character")
        self.assertEqual([a[0] for a in elegido["sonidos"]], ["menu_ok"])
        for sufijo in ("return", "up", "down", "escape", "space", "up:down"):
            self.assertFalse(self.ir(gesto + sufijo))
        self.assertEqual(self.ir("inicio")["seleccion"], elegido["seleccion"])

    def test_barrido_entre_paginas_y_fila_caducada(self):
        from juego.menus import Menu, Opcion
        a = self.original.app
        elegidos = []
        menu = Menu(a, "Rows", [Opcion(str(i), lambda i=i: elegidos.append(i)) for i in range(24)])
        a.abrir(menu)
        serie = self.ir("inicio")["seleccion"].split(":")[1]
        gesto = "barrido:" + serie + ":"
        for _ in range(20):
            self.ir(gesto + "down")
        self.assertEqual(self.vista["seleccion"], "fila:" + serie + ":20")
        self.assertIn([self.vista["seleccion"], "20"], self.vista["opciones"])
        self.ir(gesto + "return")
        self.assertEqual(elegidos, [20])
        menu.opciones[20] = Opcion("Other", lambda: elegidos.append("other"))
        self.assertIn("changed", self.ir(gesto + "return")["texto"])
        self.assertEqual(elegidos, [20])

    def test_foco_absoluto_en_pagina_intermedia_y_ultima(self):
        from juego.menus import Menu, Opcion
        a = self.original.app
        elegidos = []
        menu = Menu(a, "Rows", [Opcion(str(i), lambda i=i: elegidos.append(i)) for i in range(45)],
                    escapable=False)
        a.abrir(menu)
        serie = self.ir("inicio")["seleccion"].split(":")[1]
        a.cfg["menu_posicion"] = True
        media = self.elegir("Next page")
        self.assertEqual(len(media["opciones"]), 22)
        self.assertEqual(media["totalFilas"], 45)
        self.assertEqual(media["seleccion"], f"fila:{serie}:20")
        self.assertIn("21 of 45", media["texto"])
        self.ir(f"foco:{serie}:35")
        self.assertEqual(self.ir("inicio")["seleccion"], f"fila:{serie}:35")
        self.ir(f"barrido:{serie}:return")
        self.assertEqual(elegidos, [35])
        final = self.elegir("Next page")
        self.assertEqual(final["totalFilas"], 45)
        self.assertEqual(final["seleccion"], f"fila:{serie}:40")
        self.assertIn("41 of 45", final["texto"])
        # La página anterior aún puede tener un toque enviado mientras se dibuja la última.
        self.ir(f"foco:{serie}:35")
        self.assertEqual(menu.i, 40)
        self.ir(f"fila:{serie}:35")
        self.assertEqual(elegidos, [35])
        self.assertEqual(menu.i, 40)

    def test_recorrido_original_y_continuar(self):
        self.empezar()
        p = self.original.app.partida
        self.assertEqual(p.mundo.id, "puerto_bravo")
        y = p.j.y
        self.ir("arriba")
        self.assertGreater(p.j.y, y)
        y = p.j.y
        self.ir("pulsar:up")
        for _ in range(6):
            self.ir("tick")
        self.ir("soltar:up")
        self.assertGreater(p.j.y, y)
        self.assertFalse(self.original.app.teclas)
        self.ir("pulsar:up")
        self.ir("pausa")
        self.assertFalse(self.original.app.teclas)
        self.assertIn("Health", self.ir("estado")["texto"])
        self.elegir("Phone")
        self.assertFalse(self.vista["calle"])
        self.assertIn("Phone", self.vista["titulo"])
        self.elegir("Next page")
        self.elegir("Previous page")
        self.ir("atras")
        self.elegir("Inventory")
        self.ir("atras")
        self.elegir("Quick save")
        self.assertIn("Quick save", self.vista["texto"])
        self.assertTrue(any((self.carpeta / "data/partidas").glob("partida_1.*")))
        self.iniciar()
        self.elegir("Continue")
        self.assertIn("Game loaded", self.vista["texto"])
        self.assertAlmostEqual(p.j.y, self.original.app.partida.j.y)
        self.ir("atras")
        self.assertEqual(self.vista["titulo"], "Pause")
        self.elegir("Resume")
        self.assertTrue(self.vista["reloj"])

    def test_teclas_voz_sonidos_aislamiento(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Offline")):
            self.assertNotIn("Play on a server", dict(self.vista["opciones"]).values())
            self.assertIn("menu_mover", self.ir("abajo")["sonidos"][0])
            self.assertIn("New game", self.ir("arriba")["texto"])
            self.assertTrue(self.ir("ayuda")["texto"])
            self.empezar("As male")
            self.ir("tecla:m")
            self.assertTrue(self.vista["titulo"].startswith("Phone"))
            self.ir("tecla:escape")
            self.assertIn("Calle Mayor", self.ir("tecla:c")["texto"])
            a = self.original.app
            a.mez.oyente = (0., 0., 0.)
            a.mez.sonar("baliza_frente", xy=(-5., 0.))
            a.mez.sonar("baliza_frente", xy=(5., 0.))
            izq, der = self.original.sonidos[-2:]
            self.assertLess(izq[2], 0.)
            self.assertGreater(der[2], 0.)
            self.assertGreater(izq[1], 0.)

    def test_nombre_y_boton_caducado(self):
        viejo = self.vista["opciones"][0][0]
        self.elegir("New game")
        self.ir(viejo)
        self.assertEqual(self.vista["titulo"], "Choose your character")
        self.elegir("Create your own character")
        self.elegir("First name")
        self.assertTrue(self.vista["escribir"])
        self.assertEqual(self.vista["valor"], "")
        campo = self.vista["campo"]
        self.assertNotIn("Windows", self.vista["texto"])
        self.ir("texto:Ána")
        self.assertIn("First name: Ána", dict(self.vista["opciones"]).values())
        self.elegir("First name")
        self.assertEqual(self.vista["valor"], "Ána")
        self.assertGreater(self.vista["campo"], campo)
        self.ir("atras")
        self.ir("atras")
        self.ir("atras")
        pedir = self.original.menus.EntradaTexto(self.original.app, "Code", lambda v: None,
                                                inicial="privado", secreto=True)
        self.original.app.abrir(pedir)
        self.ir("inicio")
        self.assertTrue(self.vista["secreto"])
        self.assertEqual(self.vista["valor"], "")
        self.assertNotIn("privado", json.dumps(self.vista))
        self.ir("atras")
        self.assertTrue(self.elegir("Exit")["salir"])

    def test_menu_personal_de_prision(self):
        p, escena = self.monteferro()
        escena.menu_estado(p)
        menu = p.app.pila[-1]
        self.ir("inicio")
        self.assertIn("Deposit into your prison account", dict(self.vista["opciones"]).values())
        eventos = []
        tecla = menu.tecla

        def registrar(e):
            if e.key == ord("m"):
                eventos.append(e)
            else:
                return tecla(e)

        with patch.object(menu, "tecla", registrar):
            self.elegir("Phone (M)")
            self.elegir("Open the laptop")
        self.assertEqual([e.key for e in eventos], [ord("m"), ord("m")])
        self.assertFalse(eventos[0].mod)
        self.assertTrue(eventos[1].mod)
        self.assertTrue(all(e.nueva_pulsacion for e in eventos))

    def test_infancia(self):
        self.elegir("New game from birth")
        self.elegir("Dani Roca")
        self.elegir("As male")
        self.assertIn("Your childhood", self.vista["titulo"])
        self.elegir("Phone (M)")
        self.assertIn("childhood", self.vista["titulo"])
        self.ir("atras")
        self.assertIn("Your childhood", self.vista["titulo"])

    def monteferro(self):
        from juego import ciclo_vida as C, prision_prologo as PP
        self.elegir("New game from birth")
        self.elegir("Dani Roca")
        self.elegir("As male")
        a = self.original.app
        p = a.partida
        C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
        p.j.infancia.datos["fase"] = "transicion"
        p.cfg["justicia_carcel"] = p.cfg["vida_realista"] = p.cfg["pacifismo"] = False
        p.cfg["permitir_trucos"] = True
        p.truco_alternar("sin_busqueda")
        a.pila[-1].refrescar(False)
        self.assertTrue(PP.ingresar(p.sis.infancia))
        self.ir("atras")
        p.sis.infancia.bloquear()
        self.ir("inicio")
        s = a.pila[-1]
        self.assertIsInstance(s, PP.Escena)
        self.assertTrue(self.vista["calle"])
        self.assertTrue(self.vista["reloj"])
        return p, s

    def test_hablar_entre_vehiculos(self):
        self.empezar()
        from juego import seleccion_robo, ventanillas
        from juego.entidades import Persona
        p = self.original.app.partida
        p.personas = []
        p.vehiculos = []
        x, y = p.pos()
        mio = p.crear_vehiculo("sedan", x, y, 0, None)
        mio.cerrado = False
        p._subir(mio, False, callar=True)
        otro = p.crear_vehiculo("sedan", x + 3, y, 0, "trafico")
        otro.ocupado = True
        chofer, viajera = [Persona("civil", otro.x, otro.y, n) for n in ("Juan", "Marta")]
        chofer.veh = viajera.veh = otro
        otro.conductor = chofer
        otro.pasajeros = [chofer, viajera]
        seleccion_robo.anotar(p, viajera, "radar")
        self.ir("inicio")
        self.assertIn(["tecla:lctrl", "Fire from vehicle"], self.vista["opciones"])
        self.assertIn("Shift+P", self.elegir("Talk")["texto"])
        self.elegir("Vehicle windows")
        self.assertTrue(ventanillas.bajadas(mio))
        self.elegir("Talk")
        self.assertTrue(viajera.ficha["presentado"])
        self.assertFalse(getattr(chofer, "ficha", None))
        self.assertIs(mio, p.j.veh)
        self.assertIs(otro, viajera.veh)

    def test_correr_sin_mayusculas(self):
        p = self._calle()
        self.ir("tecla:escape")
        self.elegir("Options")
        self.elegir("Movement and driving")
        k = next(k for k, v in self.vista["opciones"] if v.startswith("Run by default"))
        self.ir(k)
        if not p.cfg["correr_por_defecto"]:
            self.ir("tecla:right")
        self.assertTrue(p.cfg["correr_por_defecto"])
        for _ in range(3):
            self.ir("atras")
        self.assertIs(p.app.pila[-1], p)
        self.ir("calle:pulsar:up")
        self.assertTrue(p.corriendo_ahora())
        self.ir("calle:soltar:up")
        self.assertFalse(p.corriendo_ahora())
        self.iniciar()
        self.assertTrue(self.original.app.cfg["correr_por_defecto"])

    def test_ritmo_de_pasos_al_andar_y_correr(self):
        from math import dist
        p = self._calle()
        inicio = p.pos()
        with patch("original.monotonic") as reloj:
            for correr, pasos, metros in ((False, 6, 5.2), (True, 8, 12.)):
                p.cfg["correr_por_defecto"] = correr
                p.j.x, p.j.y = inicio
                p.dist_paso = 0
                self.ir("pausa")
                self.ir("reanudar")
                reloj.return_value = 100.
                antes = p.t
                self.ir("calle:pulsar:up")
                golpes = []
                for i in range(48):
                    # El hilo de interfaz se retrasa unos milisegundos. El de juego
                    # debe mantener los mismos pasos por segundo que en escritorio.
                    reloj.return_value = 100 + i / 24 + (0, .008, .002, .012)[i % 4]
                    # Un peatón puede pasar tanto entre dos pisadas del jugador
                    # como en el mismo instante que el jugador apoya el pie.
                    cruce = i in (1, 48 // pasos - 1)
                    if cruce:
                        p.son("paso_npc", xy=p.pos())
                    datos = self.ir("impulso")
                    sonidos = datos.get("sonidos", ())
                    peatones = [s for s in sonidos if s[0] == "paso_npc"]
                    if cruce:
                        self.assertTrue(peatones)
                    for s in peatones:
                        self.assertEqual(len(s), 4)
                    capas = [s for s in sonidos if s[0] != "paso_npc" and s[0].startswith(("paso_", "suela_"))]
                    if capas:
                        self.assertEqual(len(capas), 2)
                        self.assertTrue(all(len(s) == 5 for s in capas))
                        self.assertEqual([s[4] for s in capas], [round((100 + i / 24) * 1000)] * 2)
                        golpes.append(i + 1)
                self.ir("calle:soltar:up")
                self.assertAlmostEqual(p.t - antes, 2.)
                self.assertAlmostEqual(dist(inicio, p.pos()), metros)
                self.assertEqual(golpes, list(range(48 // pasos, 49, 48 // pasos)))

    def test_llegada_corta_solo_las_pisadas_del_paseo(self):
        p = self._calle()
        self.ir("impulso")  # Actualizar la posición del oyente para los sonidos de peatones.
        self.ir("pausa")
        self.ir("reanudar")
        x, y = p.pos()
        p.cfg["correr_por_defecto"] = False
        p.fijar_gps(x, y + 1., "Door", callar=True)
        self.ir("calle:tecla:u")
        self.assertTrue(p.paseo_auto)
        p.dist_paso = .84
        p.t_gps = 0.
        p.son("paso_npc", xy=p.pos())
        with patch("original.monotonic", return_value=100.) as reloj:
            llegada = self.ir("impulso")
            self.assertTrue(llegada.get("detenerPasos"))
            self.assertFalse(p.paseo_auto)
            sonidos = llegada["sonidos"]
            self.assertIn("llegada", [s[0] for s in sonidos])
            self.assertIn("paso_npc", [s[0] for s in sonidos])
            self.assertFalse(any(len(s) >= 5 for s in sonidos))
            parada = p.pos()
            for _ in range(12):
                reloj.return_value += 1 / 24
                self.assertFalse(self.ir("impulso").get("detenerPasos"))
            self.assertEqual(p.pos(), parada)
            p.dist_paso = .84
            self.ir("calle:pulsar:up")
            reloj.return_value += 1 / 24
            paso = self.ir("impulso")
            self.assertEqual(len([s for s in paso["sonidos"] if len(s) >= 5]), 2)
            self.ir("calle:soltar:up")

    def test_pisada_completa_con_efectos_y_recuperacion_de_pulsos(self):
        p = self._calle()
        p.cfg["correr_por_defecto"] = True
        with patch("original.monotonic", return_value=100.) as reloj:
            self.ir("calle:pulsar:up")
            p.dist_paso = 0.
            self.ir("impulso")
            reloj.return_value += 3 / 24
            self.ir("impulso")
            for _ in range(14):
                p.son("paso_npc", xy=p.pos())
            reloj.return_value += 3 / 24
            datos = self.ir("impulso")
            self.ir("calle:soltar:up")
        self.assertEqual(len(datos["sonidos"]), 12)
        suela, suelo, *otros = datos["sonidos"]
        self.assertTrue(suela[0].startswith("suela_"))
        self.assertTrue(suelo[0].startswith("paso_"))
        self.assertEqual((suela[4], suelo[4]), (100208, 100208))
        self.assertTrue(all(len(fila) == 4 for fila in otros))
        self.assertIsNone(p.mez.instante_paso)

    def test_toque_breve_y_cambios_de_direccion_comparten_el_reloj(self):
        p = self._calle()
        inicio = p.t
        y = p.j.y
        with patch("original.monotonic", return_value=100.) as reloj:
            self.ir("calle:pulsar:up")
            self.ir("soltar:up")
            self.assertGreater(p.j.y, y)
            self.ir("impulso")
            self.assertAlmostEqual(p.t - inicio, 1 / 24)
            for i, tecla in enumerate(("right", "up", "left", "up"), 1):
                self.ir("calle:pulsar:" + tecla)
                self.ir("calle:pulsar:" + tecla)
                reloj.return_value = 100 + i / 24
                self.ir("impulso")
                self.ir("soltar:" + tecla)
                self.assertAlmostEqual(p.t - inicio, (i + 1) / 24)
            pos = p.pos()
            reloj.return_value += 30
            self.ir("impulso")
            self.assertEqual(p.pos(), pos)
            self.assertAlmostEqual(p.t - inicio, 6 / 24)
            # Un pulso algo temprano no debe anular el siguiente toque corto.
            reloj.return_value += .032
            self.ir("impulso")
            self.ir("calle:pulsar:up")
            self.ir("soltar:up")
            self.assertGreater(p.j.y, pos[1])
            reloj.return_value += .035
            self.ir("impulso")
            self.assertAlmostEqual(p.t - inicio, 8 / 24)
            reloj.return_value += .35
            self.ir("impulso")
            self.ir("impulso")
            self.assertAlmostEqual(p.t - inicio, 11 / 24)

    def test_pasos_lentos_no_recortan_la_marcha_ni_la_carrera(self):
        from math import dist
        p = self._calle()
        tiempos = [100 + n * .08 for n in range(6)]
        def medir(correr):
            p.cfg.v["correr_por_defecto"] = correr
            self.ir("calle:pulsar:up")
            self.assertEqual(p.corriendo_ahora(), correr)
            inicio = p.pos()
            with patch("original.monotonic", side_effect=tiempos), patch.object(
                    self.original.app, "paso", wraps=self.original.app.paso) as paso:
                self.original._ultimo_pulso = None
                for _ in tiempos:
                    self.ir("impulso")
                self.assertAlmostEqual(sum(c.args[0] for c in paso.call_args_list), .4 + 1 / 24, delta=1 / 48)
                self.assertEqual({c.args[0] for c in paso.call_args_list}, {1 / 24})
            self.ir("calle:soltar:up")
            return dist(inicio, p.pos())
        andando, corriendo = medir(False), medir(True)
        self.assertGreater(andando, 0)
        self.assertGreater(corriendo, andando)
        self.ir("pausa")
        self.ir("reanudar")
        with patch.object(self.original.app, "paso", wraps=self.original.app.paso) as paso:
            self.ir("impulso")
            paso.assert_called_once_with(1 / 24)

    def test_atajos_sin_ordenes_accidentales(self):
        p = self._calle()
        p.cfg["radar_filtro"] = "todo"
        self.ir("calle:tecla:f6")
        self.assertEqual(p.cfg["radar_filtro"], "lugares")
        self.ir("calle:tecla:shift+f6")
        self.assertEqual(p.cfg["radar_filtro"], "todo")
        for orden in ("velocidad", "ventanillas", "radio", "turno"):
            self.assertFalse(self.ir("calle:tecla:" + orden))
        for orden in ("g", "o", "v"):
            self.assertTrue(self.ir("calle:tecla:" + orden)["texto"])
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        v.cerrado = False
        p._subir(v, False, callar=True)
        estado = v.rumbo, v.vel, p.pos()
        for tecla, grados in zip("wdsa", range(0, 360, 90)):
            with patch.object(p, "mirar", wraps=p.mirar) as mirar:
                self.ir("calle:tecla:mirar:" + tecla)
                mirar.assert_called_once_with((p.frente() + grados) % 360)
        self.assertEqual(estado, (v.rumbo, v.vel, p.pos()))
        self.assertTrue(self.ir("calle:tecla:velocidad")["texto"])
        with patch.object(p.sis.radio_propia, "tecla_r") as radio:
            self.ir("calle:tecla:radio")
            radio.assert_called_once_with(False)
        with patch.object(p.sis.ventanillas, "tecla", return_value=True) as ventanas:
            self.ir("calle:tecla:ventanillas")
            ventanas.assert_called_once()
        with patch("juego.trucos_trabajos.menu_j", return_value=False), patch.object(p, "alternar_trabajo") as turno:
            self.ir("calle:tecla:turno")
            turno.assert_called_once_with()
        self.ir("calle:tecla:m")
        self.assertFalse(self.vista["calle"])
        for orden in ("m", "v", "g", "o", "mirar:s", "f6", "ventanillas", "radio", "turno", "velocidad"):
            self.assertFalse(self.ir("calle:tecla:" + orden))

    def test_reloj_de_reflejos(self):
        p = self._calle()
        from juego import duelos, trucos_tiempo
        p.truco_alternar("velocidad_mundo")
        d = duelos.PantallaDuelo(p, {"nombre": "Test"}, lambda *args: None)
        p.app.abrir(d)
        d.fase, d.lado, d.t = "defensa", "I", .17
        self.assertIn("tecla:backspace", dict(self.ir("inicio")["opciones"]))
        self.ir("tecla:backspace")
        self.assertIsInstance(p.app.pila[-1], trucos_tiempo.VelocidadMundo)
        self.ir("tecla:home")
        self.ir("atras")
        for _ in range(6):
            self.ir("tick")
        self.assertEqual(d.t, .17)
        self.ir("tecla:left")
        self.assertEqual(d.fase, "ataque")

    def test_gestos_a_pie(self):
        p = self._calle()
        with patch.object(p, "recargar") as recargar:
            self.ir("calle:tecla:pie:r")
            recargar.assert_called_once_with()
        self.assertTrue(self.ir("calle:tecla:pie:c")["texto"])
        self.ir("calle:tecla:pie:i")
        self.assertFalse(self.vista["calle"])
        self.assertFalse(self.ir("calle:tecla:pie:y"))
        self.assertFalse(self.ir("calle:tecla:pie:r"))
        self.ir("atras")
        self.assertIs(self.original.app.pila[-1], p)
        p.j.dinero = 5000
        self.assertFalse(p.j.perro)
        self.ir("calle:tecla:pie:y")
        self.assertFalse(self.vista["calle"])
        self.elegir("Adopt ")
        self.assertTrue(p.j.perro)
        self.assertLess(p.j.dinero, 5000)
        self.ir("calle:tecla:pie:y")
        self.assertIs(self.original.app.pila[-1], p)
        self.ir("calle:tecla:pie:shift+y")
        self.assertFalse(self.vista["calle"])
        self.assertIn(p.j.perro, self.vista["titulo"])

    def test_gestos_vehiculo(self):
        p = self._calle()
        self.assertTrue(self.vista["accesoVehiculo"])
        self.assertFalse(self.vista["conduciendo"])
        self.assertFalse(self.ir("calle:tecla:y"))
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        v.cerrado = False
        v.propio = True
        self.ir("calle:tecla:f")
        self.elegir("Drive")
        self.assertIs(p.j.veh, v)
        self.assertTrue(self.vista["conduciendo"])
        p.cfg["piloto_gps"] = False
        for tecla in ("i", "c", "y", "shift+y", "r"):
            self.assertFalse(self.ir("calle:tecla:pie:" + tecla))
        self.assertFalse(p.cfg["piloto_gps"])
        self.ir("calle:tecla:y")
        self.assertTrue(p.cfg["piloto_gps"])
        p.cfg["piloto_estilo"] = "normal"
        for perfil in ("prisa", "mucha_prisa", "temerario", "normal"):
            self.ir("calle:tecla:shift+y")
            self.assertEqual(p.cfg["piloto_estilo"], perfil)
        self.ir("tecla:m")
        for tecla in ("f", "y", "shift+y"):
            self.assertFalse(self.ir("calle:tecla:" + tecla))

    def test_gestos_navegacion(self):
        from juego.entidades import Persona
        p = self._calle()
        self.assertTrue(self.vista["radar"])
        x, y = p.pos()
        p.cfg["radar_filtro"] = "personas"
        p.personas = [Persona("civil", x + d, y, n) for d, n in [(8, "Paco"), (12, "Marta")]]
        self.ir("calle:tecla:tab")
        self.assertEqual(p.radar_idx, 0)
        self.ir("calle:tecla:shift+tab")
        self.assertEqual(p.radar_idx, 1)
        self.ir("calle:tecla:b")
        self.assertIs(p.gps["cosa"], p.personas[1])
        self.ir("calle:tecla:u")
        self.assertTrue(p.paseo_auto)
        self.assertTrue(self.ir("calle:tecla:u").get("detenerPasos"))
        self.assertFalse(p.paseo_auto)
        v = p.crear_vehiculo("sedan", x, y, 0, None)
        v.cerrado = False
        p._subir(v, False, callar=True)
        p.cfg["piloto_gps"] = False
        rumbo = v.rumbo
        self.ir("calle:tecla:u")
        self.assertTrue(p.cfg["piloto_gps"])
        self.assertEqual(v.rumbo, rumbo)
        self.ir("tecla:m")
        for tecla in ("tab", "shift+tab", "b", "u"):
            self.assertFalse(self.ir("calle:tecla:" + tecla))
        self.assertTrue(p.cfg["piloto_gps"])

    def test_gestos_navegacion_prision(self):
        p, s = self.monteferro()
        self.assertTrue(self.vista["radar"])
        filtro = p.cfg["radar_filtro"]
        self.ir("calle:tecla:f6")
        self.assertEqual(s.filtro_recinto, "lugares")
        self.ir("calle:tecla:tab")
        self.assertTrue(s._radar and all(isinstance(item[3], dict) for item in s._radar))
        self.ir("calle:tecla:shift+f6")
        self.assertEqual((s.filtro_recinto, p.cfg["radar_filtro"]), ("todo", filtro))
        self.assertTrue(self.ir("calle:tecla:mirar:d")["texto"])
        self.ir("calle:tecla:tab")
        indice = s._indice
        self.ir("calle:tecla:shift+tab")
        self.assertNotEqual(indice, s._indice)
        for _ in s._radar:
            if s.destino and s.destino["id"] == "patio":
                break
            self.ir("calle:tecla:tab")
        self.assertIs(s.destino, s.mundo.plano.por_id["patio"])
        self.assertTrue(self.ir("calle:tecla:b")["texto"])
        self.ir("calle:tecla:u")
        self.assertTrue(s.paseo.activo)
        self.ir("calle:tecla:u")
        self.assertFalse(s.paseo.activo)

    def test_gestos_de_calle_y_disparo_no_aceptan_menus(self):
        from movil_entrada import CODIGO
        p = self._calle()
        self.assertFalse(self.vista["enVehiculo"])
        y = p.j.y
        self.ir("calle:tecla:up")
        self.assertGreater(p.j.y, y)
        with patch("juego.trucos_mandos.ataque") as ataque:
            self.ir("calle:tecla:space")
            self.assertEqual(ataque.call_args.args[1].key, CODIGO["space"])
            vehiculo = p.crear_vehiculo("sedan", *p.pos(), 0, None)
            vehiculo.cerrado = False
            p._subir(vehiculo, False, callar=True)
            self.assertTrue(self.ir("soltar:up")["enVehiculo"])
            self.ir("calle:pulsar:lctrl")
            self.assertEqual(ataque.call_args.args[1].key, CODIGO["lctrl"])
            self.assertEqual(ataque.call_count, 2)
            self.assertIn(CODIGO["lctrl"], p.app.teclas)
            seleccion = self.ir("tecla:m")["seleccion"]
            for clave in ("calle:tecla:down", "calle:pulsar:space", "calle:tecla:return"):
                self.assertFalse(self.ir(clave))
            self.ir("soltar:lctrl")
            self.assertFalse(p.app.teclas)
            self.assertEqual(self.ir("inicio")["seleccion"], seleccion)
            self.assertEqual(ataque.call_count, 2)

    def test_inventario_servicios(self):
        self.empezar("As male")
        p = self.original.app.partida
        p.cfg["vida_realista"] = True
        p.cfg["ir_al_bano"] = "realista"
        self.elegir("Inventory")
        self.elegir("Toilets")
        self.assertEqual(self.vista["titulo"], "Toilets")
        self.elegir("Mark the portable toilet")
        self.assertIsNotNone(p.gps)
        p.cfg["ir_al_bano"] = "no"
        for _ in range(3):
            if p.app.pila[-1] is p:
                break
            self.ir("atras")
        self.assertIs(p.app.pila[-1], p)
        self.elegir("Inventory")
        # La opción permanece disponible aunque se desactiven las necesidades.
        self.elegir("Toilets")
        self.assertEqual(self.vista["titulo"], "Toilets")

    def test_tribuna_tema_libre_pregunta_y_repeticion(self):
        self.empezar()
        p = self.original.app.partida
        self.elegir("Inventory")
        self.elegir("Music, art and gardens")
        self.elegir("Give or hear a talk")
        self.elegir("Give a talk")
        self.assertTrue(self.vista["escribir"])
        self.assertEqual(self.vista["maximo"], 120)
        self.elegir("Suggestion")
        self.assertEqual(self.vista["valor"], "The sound of rain")
        self.ir("texto:Our café in the rain")
        self.assertTrue(self.vista["escribir"])
        self.assertEqual(self.vista["maximo"], 1200)
        self.ir("texto:My sister and I met on the terrace.")
        self.assertIn("Our café in the rain", self.vista["texto"])
        self.elegir("Answer the audience")
        self.ir("texto:Listen to the roof.")
        self.ir("atras")
        self.elegir("Talk history")
        self.elegir(p.j.nombre)
        self.assertIn("Listen to the roof.", self.vista["texto"])
        self.assertEqual(p.j.stats["charlas_dadas"], 1)

    def test_yermos_y_puerta_trasera_sin_teclado(self):
        from juego import ultratumba
        self.empezar()
        p = self.original.app.partida
        p.cfg["permitir_trucos"] = True
        p.trucos_usar()
        inicio = p.pos(), p.mundo, p.j.salud

        def tocar(nombre):
            for _ in range(30):
                filas = [v for _, v in self.vista["opciones"]]
                if any(v.startswith(nombre) for v in filas):
                    self.elegir(nombre)
                    return
                if "Next page" not in filas:
                    break
                self.elegir("Next page")
            self.fail((nombre, self.vista["titulo"], filas))

        tocar("Phone")
        tocar("Spirit and reincarnation")
        tocar("Travel to Hell")
        tocar("Choose a destination on this map")
        tocar("Frozen Wastes")
        tocar("Teleport to the selected destination")
        tocar("Explore this place")
        tocar("Enter the Frozen Wastes")
        tocar("Skip scene")
        self.assertEqual(self.original.app.pila[-1].reino, "cielo")
        self.assertIn("creacion", ultratumba.consultar(p)["visitante"])
        tocar("Spirit options")
        tocar("Return to the mortal world")
        self.assertEqual((p.pos(), p.mundo, p.j.salud), inicio)

    def test_estudio_y_jardines_en_inventario(self):
        from juego import arte_paisaje
        self.empezar("As male")
        self.elegir("Inventory")
        self.elegir("Music, art and gardens")
        filas = dict(self.vista["opciones"]).values()
        for nombre in ("Gardening", "Landscaping", "Competitions and prizes", "Busk here and collect tips"):
            self.assertTrue(any(t.startswith(nombre) for t in filas), nombre)
        self.elegir("Art studio")
        self.elegir("Harbour mist")
        self.elegir("Paint in watercolour")
        self.elegir("Leave the white paper showing")
        self.assertIn("100 out of 100", self.vista["texto"])
        self.assertEqual(arte_paisaje.nivel(self.original.app.partida, "arte"), 33)

    def test_devolucion_placas_nucleo_y_conservar(self):
        from juego import menus_trucos, trucos
        from juego.entidades import Objeto, Persona
        self.empezar()
        p = self.original.app.partida
        p.cfg["sin_policia"], p.cfg["placa_policia"] = False, "normal"
        p.cfg["permitir_trucos"] = True
        q = Persona("policia", *p.pos(), "Vicente")
        q.ficha = {"confianza": 100}
        p.personas.append(q)
        self.assertTrue(p.sis.nucleo.agregar(q))
        p.personas.remove(q)
        p.j.objetos["guitarra"] = 1
        p.j.estrellas = 2
        categoria = next(c for c in trucos.categorias_con_trucos() if c["id"] == "dinero")
        menus_trucos.menu_categoria(p, categoria)
        self.ir("inicio")
        while not any(v.startswith("Keep found badges") for k, v in self.vista["opciones"]):
            self.elegir("Next page")
        self.elegir("Keep found badges")
        self.assertTrue(p.truco("conservar_placas"))
        o = Objeto("placa_policia", "Badge", *p.pos())
        o.tag = {"agente": "Sara", "g": "m", "culpa": False}
        p.objetos.append(o)
        p.recoger(o)
        self.assertTrue(p.sup_tiene_placa())
        self.elegir("Keep found badges")
        self.ir("atras")
        p._sup_placa(.2)
        self.assertFalse(p.sup_tiene_placa())
        self.assertEqual(p.j.stats["placas_devueltas"], 1)
        self.assertEqual((p.j.estrellas, p.j.objetos["guitarra"]), (2, 1))

    def test_guardia_invitacion_sin_pareja(self):
        p, s = self.monteferro()
        from juego import identidad_prision as IP
        p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
        g, otro = [q for q in s.gente if q.prision_guardia][:2]
        s.objetivo = g
        p.truco_alternar("velocidad_mundo")
        p.tru()["velocidad"] = 0
        inicio = p.dia, p.reloj, p.jus_salida_dia()
        confianza = p.jus_confianza(g.prision_id)
        self.elegir("Talk to")
        self.assertEqual(self.vista["titulo"], g.nombre)
        invitar = f"Invite {g.nombre} to your core gang"
        self.assertNotIn(invitar, dict(self.vista["opciones"]).values())
        for n in range(1, 11):
            self.elegir(("Eat with " if n % 2 else "Spend time with ") + g.nombre)
            self.assertEqual(p.j.relaciones[IP.clave(g.prision_id)]["afinidad"], n * 10)
            self.assertEqual(p.jus_confianza(g.prision_id), min(100, confianza + n * 10))
            self.assertEqual((p.dia, p.reloj, p.jus_salida_dia()), inicio)
        self.elegir(invitar)
        self.assertTrue(IP.del_nucleo(p, g.prision_id))
        self.assertFalse(IP.del_nucleo(p, otro.prision_id))
        self.assertNotIn(invitar, dict(self.vista["opciones"]).values())
        self.assertIn("Ask the guard to leave prison with you", dict(self.vista["opciones"]).values())
        self.ir("atras")
        self.assertTrue(s.alertar_guardias(otro))
        self.assertFalse(g.hostil)
        self.assertTrue(otro.hostil)

    def test_tiempo_con_preso(self):
        p, s = self.monteferro()
        from juego import identidad_prision as IP
        preso = next(q for q in s.gente if not q.prision_guardia)
        s.objetivo = preso
        inicio = p.reloj
        confianza = p.jus_confianza(preso.prision_id)
        self.elegir("Talk to")
        self.elegir("Spend time with ")
        self.assertEqual(p.reloj, inicio + 15)
        self.assertEqual(p.jus_confianza(preso.prision_id), min(100, confianza + 10))
        self.assertEqual(p.j.relaciones[IP.clave(preso.prision_id)]["afinidad"], 10)

    def test_prision_controles_y_rendicion(self):
        p, s = self.monteferro()
        desde = s.xy
        self.ir("arriba")
        self.assertNotEqual(desde, s.xy)
        self.assertFalse(p.app.teclas)
        self.elegir("People on the wing")
        self.assertIn("People on the wing", self.vista["titulo"])
        self.ir("atras")
        self.elegir("Prison directions")
        self.assertFalse(self.vista["calle"])
        self.ir("atras")
        guardias = [q for q in s.gente if q.prision_guardia]
        with s.contexto():
            p.danar_persona(guardias[0], 1.)
        self.assertTrue(all(q.hostil for q in guardias))
        self.elegir("Talk to")
        self.assertTrue(all(q.hostil for q in guardias))
        self.elegir("Surrender")
        self.assertFalse(any(q.hostil for q in guardias))

    def test_espera_bano_desde_la_lista_y_tecla_i(self):
        p, _ = self.monteferro()
        from juego import espera_prision as EP
        p.cfg["vida_realista"] = True
        p.cfg["ir_al_bano"] = "realista"
        p.cfg["bano_reaccion"] = "normal"
        p.j.bano.ganas = 94
        pasos = []
        espera = EP.Espera(p, lambda: pasos.append(1) or True)
        p.app.abrir(espera)
        self.ir("inicio")
        self.assertTrue(self.vista["reloj"])
        self.ir("tick")
        self.assertTrue(espera.pausa)
        self.assertFalse(pasos)
        self.assertEqual(sum(n == "Toilets" for _, n in self.vista["opciones"]), 1)
        self.elegir("Toilets")
        self.assertEqual(self.vista["titulo"], "Toilets")
        self.assertFalse(self.vista["reloj"])
        self.ir("atras")
        self.ir("tecla:i")
        self.assertEqual(self.vista["titulo"], "Toilets")
        self.ir("aceptar")
        self.assertLess(p.j.bano.ganas, 10)
        if p.app.pila[-1] is not espera:
            self.ir("atras")
        self.assertIs(p.app.pila[-1], espera)
        self.assertTrue(self.vista["reloj"])
        self.ir("tick")
        self.assertTrue(pasos)

    def test_estacion_prision_y_laboratorio_sin_teclado(self):
        p = self._calle()
        from juego import orbita, prisiones_epocas, menus
        for opcion in ("epoca_orbita", "prisiones_epocas", "tecnologia_orbital", "viajeros_epocas"):
            p.cfg[opcion] = True
        p.app.abrir(menus.Menu(p.app, "2186", orbita.opciones(p, lambda: None)))
        self.ir("inicio")
        self.ir(self.vista["opciones"][0][0])
        s = p.app.pila[-1]
        self.assertIsInstance(s, orbita.Expedicion)
        self.assertTrue(self.vista["calle"] and self.vista["reloj"])
        self.assertNotIn("Negotiate a truce", dict(self.vista["opciones"]).values())
        s.cargar(1)
        self.ir("inicio")
        self.assertTrue(s.patrulla)
        self.elegir("Negotiate a truce")
        self.assertFalse(s.patrulla)
        self.elegir("Locate travellers")
        self.elegir("Wait one turn")
        self.elegir("Orbital laboratory")
        self.assertIsNot(s, p.app.pila[-1])
        self.ir("atras")
        self.assertIs(s, p.app.pila[-1])
        self.elegir("Visit prison")
        carcel = p.app.pila[-1]
        self.assertIsInstance(carcel, prisiones_epocas.Prision)
        self.assertNotIn("Visit prison", dict(self.vista["opciones"]).values())
        self.elegir("Start or stop walking")
        for _ in range(100):
            self.ir("tick")
            if carcel.pos == carcel.puntos[1]:
                break
        self.assertEqual(carcel.pos, carcel.puntos[1])
        self.elegir("Interact")
        self.assertIsNot(carcel, p.app.pila[-1])
        self.ir("atras")
        self.ir("atras")
        self.assertIs(s, p.app.pila[-1])

    def test_radar_orbital_con_gestos_y_sin_vehiculo_de_la_calle(self):
        from juego import menus, orbita
        from movil_entrada import CODIGO, MODS
        p = self._calle()
        p.cfg["epoca_orbita"] = True
        p.app.abrir(menus.Menu(p.app, "2186", orbita.opciones(p, lambda *a: "")))
        self.ir("inicio")
        self.ir(self.vista["opciones"][0][0])
        s = p.app.pila[-1]
        self.assertIsInstance(s, orbita.Expedicion)
        self.assertTrue(self.vista["radar"] and self.vista["orbital"])
        self.assertFalse(self.vista["enVehiculo"] or self.vista["accesoVehiculo"])
        teclas = dict(self.vista["opciones"])
        self.assertEqual(len(teclas), len(self.vista["opciones"]))
        self.assertTrue({"tecla:m", "tecla:tab", "tecla:shift+tab", "tecla:b", "tecla:u",
                         "tecla:f6", "tecla:shift+f6"} <= teclas.keys())
        self.assertFalse({"tecla:shift+q", "tecla:home", "tecla:backspace", "tecla:backquote"} & teclas.keys())
        for truco in ("teletransporte_u", "velocidad_mundo"):
            p.truco_alternar(truco)
        s.cargar(1)
        self.ir("inicio")
        teclas = dict(self.vista["opciones"])
        self.assertTrue({"tecla:q", "tecla:shift+q", "tecla:home", "tecla:backspace", "tecla:backquote"} <= teclas.keys())
        # Espiar el último tramo de la entrada. No confundir las teclas de
        # movimiento, de vehículo o de la calle con la exploración del sector.
        with patch.object(s, "tecla") as entrada:
            for gesto, tecla in (("mirar:w", "w"), ("mirar:d", "d"), ("mirar:s", "s"), ("mirar:a", "a"),
                                 ("tab", "tab"), ("shift+tab", "shift+tab"), ("f6", "f6"), ("shift+f6", "shift+f6"),
                                 ("b", "b"), ("u", "u"), ("m", "m"), ("o", "home"), ("comma", "shift+q"),
                                 ("q", "q"), ("pie:i", "i"), ("pie:c", "c"), ("backspace", "backspace")):
                with self.subTest(gesto=gesto):
                    entrada.reset_mock()
                    self.ir("calle:tecla:" + gesto)
                    entrada.assert_called_once()
                    ev = entrada.call_args.args[0]
                    self.assertEqual(ev.key, CODIGO[tecla.split("+")[-1]])
                    self.assertEqual(bool(ev.mod & MODS["shift"]), tecla.startswith("shift+"))
            entrada.reset_mock()
            for tecla in ("pie:r", "pie:y", "pie:shift+y", "f", "x", "turno", "ventanillas"):
                self.ir("calle:tecla:" + tecla)
            entrada.assert_not_called()
        self.ir("calle:tecla:tab")
        self.assertEqual(s.destino, 1)
        self.elegir("Teleport to target")
        self.assertEqual(s.pos, s.puntos[1])

    def test_cenit_y_rompeolas_sin_teclado(self):
        from juego import alianza_alienigena as AA, cenit, hogar_aurora as H, rompeolas
        from original import CODIGO

        p = self._calle()
        for nombre in ("epoca_orbita", "hogar_aurora", "tecnologia_orbital", "viajeros_epocas", "prisiones_epocas"):
            p.cfg[nombre] = True
        AA.estado(p, crear=True)["aurora"] = dict(aterrizaje=True, repatriacion=True, distritos=list(H.DISTRITOS))
        self.elegir("Phone")
        self._buscar_en_paginas("Life in other eras")
        self._buscar_en_paginas("Explore Zenith")
        ciudad = p.app.pila[-1]
        self.assertIsInstance(ciudad, cenit.Distrito)

        def teclas():
            return dict(self.vista["opciones"])

        self.assertNotIn("tecla:x", teclas())
        self.assertNotIn("tecla:p", teclas())
        self.assertEqual(teclas()["tecla:n"], "Locate travellers")
        self.assertEqual(teclas()["tecla:j"], "Talk to a nearby resident")
        self.assertEqual(teclas()["tecla:o"], "Jobs in Zenith")
        self.elegir("Locate travellers")
        self.elegir("Talk to a nearby resident")
        self.assertIs(p.app.pila[-1], ciudad)
        self.elegir("Jobs in Zenith")
        self.assertEqual(self.vista["titulo"], "Jobs in Zenith")
        self.ir("atras")
        self.assertIs(p.app.pila[-1], ciudad)
        p.cfg["viajeros_epocas"] = False
        self.ir("inicio")
        self.assertFalse({"tecla:j", "tecla:h"} & teclas().keys())
        self.assertIn("tecla:o", teclas())
        p.cfg["viajeros_epocas"] = True
        flechas = {CODIGO[k]: k for k in ("left", "right", "up", "down")}
        for destino in ("Travel to Hanging Garden", "Travel to Arch Observatory", "Explore the Breakwater"):
            for parada in (1, 4):
                for k in ciudad.camino(parada):
                    self.ir("tecla:" + flechas[k])
                self.assertEqual(ciudad.pos, ciudad.puntos[parada])
                self.elegir("Interact")
            self.elegir(destino)
        archivo = p.app.pila[-1]
        self.assertIsInstance(archivo, rompeolas.Archivo)
        self.assertTrue({"tecla:m", "tecla:shift+q", "tecla:home", "tecla:b"} <= teclas().keys())
        self.assertFalse({"tecla:j", "tecla:p", "tecla:n", "tecla:h"} & teclas().keys())
        self.assertEqual(teclas()["tecla:o"], "Current objective")
        self.assertNotIn("Jobs in Zenith", teclas().values())
        self.assertTrue({"tecla:q", "tecla:space", "tecla:t", "tecla:i", "tecla:x"} <= teclas().keys())
        self.elegir("Negotiate a truce")
        self.assertFalse(archivo.patrulla)
        self.elegir("Orbital laboratory")
        self.assertIsNot(p.app.pila[-1], archivo)

    def test_armas_y_sustancias_comparten_una_sola_reserva(self):
        p = self._calle()
        from juego import estado_redes as ER
        p.cfg["adultos"] = p.cfg["servicios_urbanos"] = True
        p.j.objetos["bidon"] = p.j.sustancias["alcohol"] = 1
        p.j.redes.datos["productos"] = {"aerosol": 16}
        p.teletransportar(*ER.punto(p, "selva"))
        self.ir("inicio")
        self.elegir("Inventory")
        self.elegir("Substances")
        textos = [v for _, v in self.vista["opciones"]]
        for nombre in ("Buy Oracle's Tear", "Buy Aurora Echo", "Sell Alcohol", "Discard one unit of Petrol can",
                       "Effects right now: none", "Dependence: none"):
            self.assertTrue(any(v.startswith(nombre) for v in textos), (nombre, textos))
        p.j.dinero = 500
        self.elegir("Buy Aurora Echo")
        self.assertEqual(p.j.sustancias["eco_aurora"], 1)
        pagado = p.j.dinero
        self.elegir("Sell Aurora Echo")
        self.elegir("Sell 1 for")
        self.assertEqual(p.j.sustancias["eco_aurora"], 0)
        self.assertTrue(pagado < p.j.dinero < 500)
        self.ir("atras")
        self.elegir("Weapons")
        self.elegir("Cleaning products")
        self.assertTrue(any(v.startswith("Equip Spray paint can") for _, v in self.vista["opciones"]))
        self.ir("atras")
        self.elegir("Fire and explosives")
        self.elegir("Petrol can, available for a fire")
        self.elegir("Alcohol")
        self.elegir("Confirm combined fire")
        self.assertEqual(p.vc_fuegos[-1]["intensidad"], 3)
        self.assertEqual(p.j.sustancias["alcohol"] + p.j.objetos["bidon"], 0)
        self.assertFalse(any("available for a fire" in v for _, v in self.vista["opciones"]))

    def _buscar_en_paginas(self, nombre):
        for _ in range(40):
            if not any(v == "Previous page" for _, v in self.vista["opciones"]):
                break
            self.elegir("Previous page")
        for _ in range(40):
            if any(v.startswith(nombre) for _, v in self.vista["opciones"]):
                return self.elegir(nombre)
            if not any(v == "Next page" for _, v in self.vista["opciones"]):
                break
            self.elegir("Next page")
        self.fail(nombre)

    def test_festival_sin_teclado(self):
        p = self._calle()
        from juego import festival
        p.j.dinero, p.j.salud = 500, 50
        self.ir("inicio")
        self.elegir("Inventory")
        self._buscar_en_paginas("Sports, games and culture")
        self.elegir("World sports")
        self._buscar_en_paginas("Kabaddi")
        aprendidos = festival.archivo(p)["aprendidos"]
        self.assertNotIn("kabaddi", aprendidos)
        self.elegir("Hear the rules")
        for _ in range(40):
            clave, nombre = self.vista["opciones"][0]
            if nombre == "Play again":
                break
            self.ir(clave)
        self.assertEqual(self.vista["opciones"][0][1], "Play again")
        self.assertIn("kabaddi", aprendidos)
        ingreso = p.j.redes.datos["patrocinios"]["totales"]["jugador"]
        self.assertIn(ingreso, (15, 20, 25))
        self.assertEqual(p.j.dinero, 500 + ingreso)
        self.ir("atras")
        self.ir("atras")
        self.elegir("Food from around the world")
        self._buscar_en_paginas("Uzbek palov")
        self.assertIn("com_palov", aprendidos)
        self.assertGreater(p.j.salud, 50)
        self.assertEqual(p.j.dinero, 492 + ingreso)
        self.ir("atras")
        self.elegir("World cinema")
        self._buscar_en_paginas("The Missing Platform")
        self.assertNotIn("fm_tren", aprendidos)
        self.assertIn("Scene 1 of 3", self.vista["titulo"])
        self.elegir("Next scene")
        self.elegir("Next scene")
        self.assertIn("fm_tren", aprendidos)
        self.elegir("Repeat scene")
        self.assertEqual(p.j.dinero, 484 + ingreso)
        self.elegir("End of performance")
        self.assertEqual(self.vista["titulo"], "World cinema")

    def test_boton_de_cosquillas_en_calle_y_local(self):
        p = self._calle()
        from juego import combate_interiores
        from juego.entidades import Persona
        boton = "Tickle or accept tickle tag"
        self.assertIn(["tecla:semicolon", boton], self.vista["opciones"])
        self.elegir(boton)
        self.assertIn("within two metres", self.vista["texto"])
        q = Persona("civil", *p.pos(), "Eva")
        q.ficha = {"confianza": 75, "edad": 28}
        p.personas.append(q)
        p.cfg["cosquillas"] = True
        p.cfg["cosquillas_amor"] = "amistad"
        p.sis.cosquillas.espera = 0
        self.ir("tick")
        self.assertIn(boton, self.vista["texto"])
        self.assertIn("twelve seconds", self.vista["texto"])
        self.assertNotIn("semicolon", self.vista["texto"])
        self.elegir(boton)
        self.assertIn("Your turn!", self.vista["texto"])
        self.assertIn(boton, self.vista["texto"])
        self.assertNotIn("semicolon", self.vista["texto"])
        self.elegir(boton)
        self.assertIn("Eva agrees", self.vista["texto"])
        self.assertIsNone(p.sis.cosquillas.propuesta)
        p.personas.clear()
        l = p.lugares["tienda_paco"]
        p.teletransportar(l.x, l.y)
        self.assertTrue(combate_interiores.abrir(p, l))
        self.ir("inicio")
        self.assertIn(["tecla:semicolon", boton], self.vista["opciones"])
        with patch.object(p.sis.cosquillas, "usar") as usar:
            self.elegir(boton)
            usar.assert_called_once_with()

    def test_broma_y_desafio_sin_teclado(self):
        p = self._calle()
        from juego.entidades import Persona
        boton = "Offer a playful pat or play tag"
        p.cfg["adultos"] = False
        self.ir("inicio")
        self.assertNotIn("tecla:quote", dict(self.vista["opciones"]))
        p.cfg["adultos"] = p.cfg["cosquillas"] = True
        q = Persona("civil", *p.pos(), "Eva")
        q.ficha = {"confianza": 75, "edad": 28}
        q.hostil, q.estado = True, "ataca"
        p.personas.append(q)
        self.ir("inicio")
        self.assertIn(["tecla:quote", boton], self.vista["opciones"])
        self.elegir(boton)
        self.assertIn("catch me", self.vista["texto"])
        self.assertTrue(q.hostil)
        self.assertIs(self.original.app.pila[-1], p)

    def test_boton_de_cosquillas_ausente_en_vehiculo(self):
        p = self._calle()
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        v.cerrado = False
        p._subir(v, False, callar=True)
        self.ir("inicio")
        self.assertIs(p.j.veh, v)
        self.assertNotIn("tecla:semicolon", dict(self.vista["opciones"]))

    def test_fauna_y_mascotas_sin_teclado(self):
        p = self._calle()
        from juego import fauna_viva
        self.ir("inicio")
        self.elegir("Inventory")
        self._buscar_en_paginas("Wildlife and catches")
        self.elegir("Birds and other flying animals")
        self.elegir("Blackbird")
        self.elegir("Adopt as a pet")
        self.assertEqual(fauna_viva.bolsa(p, "mascota"), {"mirlo": 1})
        self.ir("atras")
        self.ir("atras")
        self._buscar_en_paginas("Adopted pets")
        self.elegir("Blackbird")
        self.elegir("Spend time with your pet")
        self.assertEqual(fauna_viva.bolsa(p, "vinculos")["mirlo"], 3)

    def test_reparacion_remota_desde_propiedades_sin_teclado(self):
        p = self._calle()
        from juego import conservacion_urbana as CU, menus_trucos as MT
        p.cfg["servicios_urbanos"] = p.cfg["conservacion_urbana"] = True
        p.cambiar_mapa("monteferro", 100, 100)
        self.assertEqual(CU.desgaste(p, "mf_armeria", 100, "persona"), 100)
        p.cambiar_mapa("villaseca", 100, 100)
        self.assertFalse(CU.abierto(p, "mf_armeria"))
        dinero = p.j.dinero
        MT.menu_principal(p)
        self.ir("inicio")
        self._buscar_en_paginas("Properties, businesses and gangs")
        self._buscar_en_paginas("Repair all buildings and utilities")
        self.assertTrue(CU.abierto(p, "mf_armeria"))
        self.assertEqual((p.mundo.id, p.j.dinero), ("villaseca", dinero))

    def test_reciclaje_y_prestigio_sin_teclado(self):
        p = self._calle()
        from juego import menus_trucos, reciclaje_local
        p.j.ciudadania = 15
        self.assertTrue(reciclaje_local.entregar(p, resto=7))
        menus_trucos.menu_principal(p)
        self.ir("inicio")
        self._buscar_en_paginas("Town services and technology")
        self._buscar_en_paginas("Zero landfill")
        self.assertTrue(p.truco("reciclaje_total"))
        self.ir("atras")
        self.ir("atras")
        self.ir("inicio")
        self.elegir("Inventory")
        self._buscar_en_paginas("Town services, water and power")
        self._buscar_en_paginas("Sanitation, sewers and shifts")
        self._buscar_en_paginas("Recycling and composting centre")
        self._buscar_en_paginas("Recover the contents of the landfill")
        self.assertEqual(p.j.ciudadania, 16)
        self.assertEqual(reciclaje_local.estado(p)["vertedero"], 0)
        self.assertEqual(reciclaje_local.estado(p)["rescate"], 7)
        self.assertFalse(any(v.startswith("Recover the contents") for _, v in self.vista["opciones"]))

    def test_campo_grabadora_y_radio_sin_teclado(self):
        p = self._calle()
        p.j.dinero = 2000
        from juego import cuaderno_campo, paisajes_sonoros, emisiones_campo
        self.ir("tecla:m")
        self._buscar_en_paginas("The recorder")
        self.elegir("Buy a recorder")
        self.assertTrue(any(x == "Record the ambience here" for _, x in self.vista["opciones"]))
        self.elegir("Record everywhere")
        self.assertGreater(paisajes_sonoros.pendientes(p), 100)
        originales = paisajes_sonoros.total(p)
        self.elegir("Record everywhere")
        self.assertEqual(paisajes_sonoros.total(p), originales)
        self.elegir("Sell the new recordings")
        self.assertGreater(p.j.dinero, 2000)
        self.assertEqual(paisajes_sonoros.pendientes(p), 0)
        self.ir("atras")
        self._buscar_en_paginas("Field research")
        self.elegir("Film a documentary")
        self.elegir("Soil erosion")
        self.ir("atras")
        self.elegir("Edit a documentary")
        self.elegir("Footage. Soil erosion")
        self.elegir("Finish editing")
        self.elegir("Self-publish")
        self.ir("atras")
        self.elegir("Radio. Field documentaries")
        self.elegir("Travel journal")
        self.assertIsInstance(p.app.pila[-1], emisiones_campo.Programa)
        self.elegir("Next line")
        self.assertIn("Soil erosion", self.vista["texto"])
        self.elegir("Skip scene")
        self.ir("atras")
        self.elegir("Television. Field documentaries")
        self.elegir("Travel journal")
        self.elegir("Next line")
        self.assertIn("Shot 1", self.vista["texto"])
        self.assertEqual(len(cuaderno_campo.registros(p)), 2)

    def test_granja_y_restaurante_sin_teclado(self):
        p = self._calle()
        from juego import venta_marisco, menus_lugar
        p.j.dinero = 3000
        p.cfg["acuicultura_cuidados"] = False
        ac = p.sis.acuicultura
        l = p.lugares["lonja"]
        p.cambiar_mapa(l.mapa, l.x, l.y)
        p.j.x, p.j.y = l.x, l.y
        menus_lugar.lugar(p, l)
        self.ir("inicio")
        self._buscar_en_paginas("Your fattening pond")
        self._buscar_en_paginas("Start a batch of prawn")
        self.assertTrue(ac.activo())
        p.j.acuicultura.dia_inicio -= ac.especie("gamba")["dias_engorde"]
        self.ir("inicio")
        self._buscar_en_paginas("Your fattening pond")
        self._buscar_en_paginas("Supply restaurants")
        especie, _, n, _ = next(venta_marisco.ofertas(p))
        self.assertEqual(especie, "gamba")
        self.ir("atras")
        l = p.lugares["bar_gaviota"]
        p.cambiar_mapa(l.mapa, l.x, l.y)
        p.j.x, p.j.y = l.x, l.y
        p.j.salud = 70
        menus_lugar.lugar(p, l)
        self.ir("inicio")
        self._buscar_en_paginas("Farm seafood")
        self.elegir("Rice with prawn")
        self.assertEqual(next(venta_marisco.ofertas(p))[2], n - 1)
        self.assertEqual(p.j.salud, 82)

    def test_excavacion_y_cesion_sin_teclado(self):
        p = self._calle()
        from juego import cuaderno_campo
        self.ir("tecla:m")
        self._buscar_en_paginas("Field research")
        self.elegir("Archaeological digs")
        self.elegir("Three Tides Quay")
        self.elegir("Dig in the east")
        self.elegir("Hand siren")
        self.ir("atras")
        self.ir("atras")
        self.elegir("Field archive")
        self.elegir("Find.")
        self.elegir("Sell the rights")
        saldo = p.j.dinero
        self.elegir("Museum of Early Peoples")
        ficha, = cuaderno_campo.registros(p).values()
        self.assertEqual(p.j.dinero, saldo + ficha["importe"])
        self.assertGreater(ficha["importe"], 0)
        self.assertEqual(ficha["editor"], "Museum of Early Peoples")

    def test_aurora_invitacion_regreso_y_torneos_sin_teclado(self):
        p = self._calle()
        from original import CODIGO
        from juego import alianza_alienigena as AA, nave_alienigena as N, hogar_aurora as H
        p.cfg["hogar_aurora"] = p.cfg["prisiones_epocas"] = True
        l = p.lugares["mirador_puerto"]
        p.teletransportar(l.x, l.y)
        AA.conversion(p)
        self.assertTrue(AA.rescatar(p, "mirador_puerto"))
        v, aviso = N.entregar(p, True)
        self.assertTrue(v, aviso)
        self.ir("calle:tecla:f")
        if not p.j.veh:
            self.elegir("Drive")
        self.assertIs(p.j.veh, v)
        self.elegir("Travel to Aurora")
        flechas = {CODIGO[k]: k for k in ("left", "right", "up", "down")}
        for distrito in H.DISTRITOS:
            s = p.app.pila[-1]
            self.assertIsInstance(s, H.Superficie)
            self.assertTrue(self.vista["radar"] and not self.vista["enVehiculo"])
            self.assertTrue({"tecla:tab", "tecla:shift+tab", "tecla:f6", "tecla:b", "tecla:shift+q",
                             "tecla:home", "tecla:m"} <= dict(self.vista["opciones"]).keys())
            self.assertEqual(s.clave, distrito)
            self.assertNotIn("Visit prison", dict(self.vista["opciones"]).values())
            self.elegir("Negotiate a truce")
            for punto in (1, 4):
                for k in s.camino(punto):
                    self.ir("tecla:" + flechas[k])
                self.assertEqual(s.pos, s.puntos[punto])
                self.elegir("Interact")
        self.assertTrue(H.liberada(AA.estado(p)))
        self.elegir("Aurora arena")
        self.ir("atras")
        self.elegir("Aurora races")
        self.assertTrue(self.vista["opciones"])

    def test_flota_carreras_y_alumbrado_sin_teclado(self):
        p = self._calle()
        p.reloj = 1200
        p.cfg["servicios_urbanos"] = p.cfg["alumbrado"] = True
        self.ir("inicio")
        self.elegir("Inventory")
        self.elegir("Cross-era fleet")
        self.assertTrue(any("zeppelin" in v.lower() for _, v in self.vista["opciones"]))
        self.ir("atras")
        self.elegir("Era races")
        self.assertTrue(self.vista["opciones"])
        self.ir("atras")
        self.elegir("Town services, water and power")
        self.elegir("Street lighting")
        self.assertTrue(any("LED street lamps, lit" in v for _, v in self.vista["opciones"]))

    def test_tarifa_y_centro_de_datos_sin_teclado(self):
        p = self._calle()
        from juego import estado_redes as ER, proveedores, discos
        p.cfg["servicios_urbanos"] = p.cfg["proveedores"] = p.cfg["almacenamiento"] = True
        p.j.dinero = 50000
        p.teletransportar(*ER.punto(p, "costa"))
        self.ir("inicio")
        self.elegir("Inventory")
        self.elegir("Town services, water and power")
        self.elegir("Local providers and plans")
        self.elegir("Internet access")
        self.elegir("Subscribe to Brisa, 56")
        self.assertEqual(proveedores.kbps(p), 56)
        self.ir("atras")
        self.ir("atras")
        self.elegir("Data center")
        self.elegir("Build Seawater intake")
        self.elegir("Build Heat exchanger")
        self.elegir("Build Server rack")
        self.assertEqual(discos.capacidad(p), 32000000000)
        self.assertFalse(discos.fallo(p))

    def test_atracciones_averias_y_efectivo_sin_teclado(self):
        p = self._calle()
        from juego import conservacion_urbana as CU, estado_redes as ER, ferias_vivas as FV
        from juego import menus_trucos as MT, trucos as T
        p.cfg["servicios_urbanos"] = p.cfg["ferias_vivas"] = p.cfg["conservacion_urbana"] = True
        p.j.dinero = 53
        MT.menu_categoria(p, next(c for c in T.categorias_con_trucos() if c["id"] == "dinero"))
        self.ir("inicio")
        self.elegir("Add one trillion in cash")
        self.assertEqual(p.j.dinero, 1_000_000_000_053)
        self.ir("atras")
        p.teletransportar(*ER.punto(p, FV.solar(p.dia, "caravanas")))
        self.ir("inicio")
        self.elegir("Inventory")
        self.elegir("Town services, water and power")
        self.elegir("Parks, fairs and circuses")
        self.elegir("Riverside caravan camp")
        self.elegir("Buy one token")
        self.elegir("Caravan ride")
        for lado in ("Left", "Center", "Right"):
            self.assertIn(lado, dict(self.vista["opciones"]).values(), self.vista["titulo"])
            self.elegir(lado)
        self.assertEqual(FV.estado(p)["cupones"], 4)
        for _ in range(2):
            self.ir("atras")
        CU.desgaste(p, "nudo", 100, "vehiculo")
        self.elegir("City maintenance and repairs")
        self.elegir("Pending repairs")
        self.elegir("Out of service")
        self.elegir("Pay from my pocket")
        self.assertTrue(CU.abierto(p, "nudo"))
        self.assertEqual(p.j.dinero, 999_999_999_851)

    def test_reserva_y_jurasico_sin_teclado(self):
        p = self._calle()
        from juego import cronicas_mundo, ecologia_local, estado_redes
        p.cfg["servicios_urbanos"] = p.cfg["viajeros_epocas"] = True
        p.truco_alternar("teletransporte_u")
        p.teletransportar(*estado_redes.punto(p, "lago"))
        self.ir("inicio")
        self.elegir("Inventory")
        self.elegir("Town services, water and power")
        self.elegir("Wildlife and settlements")
        self.elegir("Lake of the Isles")
        self.elegir("Walk the trail")
        self.elegir("Locate travellers")
        for n in range(3):
            self.elegir("Teleport to target")
            self.elegir("Interact")
        self.assertEqual(ecologia_local.Paraje(p).d["censos"]["lago"], p.dia)
        for _ in range(5):
            if p.app.pila[-1] is p:
                break
            self.ir("atras")
        self.assertIs(p.app.pila[-1], p)
        f = next(x for x in cronicas_mundo.rutas(p) if x.get("expedicion") == "supererupcion")
        pagina = cronicas_mundo.Capitulo(p, f, {"paso": 0}, lambda: True)
        p.app.abrir(pagina)
        pagina.pasear()
        self.ir("inicio")
        self.elegir("Expedition journal")
        self.elegir("Restock one ration")
        self.assertEqual(pagina.d["jornadas"], 1)
        self.assertEqual(pagina.d["raciones"], f["raciones"] + 1)

    def test_frente_y_cronica_sin_teclado(self):
        p = self._calle()
        from juego import cronicas_mundo, senderos, frentes_plano
        p.cfg["epoca_guerras"] = True
        p.truco_alternar("teletransporte_u")
        guerra = senderos.reglas(p)["guerras"][0]
        f = frentes_plano.Plano(p, guerra, "combatiente", {}, lambda: True, lambda: None)
        p.app.abrir(f)
        self.ir("inicio")
        self.assertTrue(self.vista["calle"])
        self.elegir("Teleport to target")
        self.assertEqual(f.xy(), f.puntos["A"])
        self.elegir("Interact")
        self.elegir("Teleport to target")
        self.assertTrue(f.en_defensa())
        self.elegir("Take cover")
        self.assertTrue(f.t["cubierto"])
        self.elegir("Attack")
        self.assertEqual(f.t["defendidos"], 1)
        self.ir("atras")
        pagina = cronicas_mundo.Capitulo(p, next(cronicas_mundo.rutas(p)), {"paso": 0}, lambda: True)
        p.app.abrir(pagina)
        pagina.pasear()
        self.ir("inicio")
        self.assertIn("Use relic", dict(self.vista["opciones"]).values())
        self.elegir("Choose a stop")
        self.assertFalse(self.vista["calle"])

    def test_atajos_en_calle_segun_los_trucos(self):
        self.empezar()
        p = self.original.app.partida
        p.cfg["permitir_trucos"] = True
        for truco, tecla, nombre in (("teletransporte_u", "backquote", "Teleport to target"),
                                     ("convertir_vehiculo", "shift+backquote", "Convert target to money")):
            orden = ["tecla:" + tecla, nombre]
            self.assertNotIn(orden, self.vista["opciones"])
            p.truco_alternar(truco)
            self.ir("inicio")
            self.assertIn(orden, self.vista["opciones"])

    def test_atajos_de_objetivo_en_prision(self):
        p, s = self.monteferro()
        for nombre in ("Teleport to target", "Convert target to money"):
            self.assertNotIn(nombre, dict(self.vista["opciones"]).values())
        s.ronda = False
        s.xy = (50., 44.)
        guardias = [q for q in s.gente if q.prision_guardia]
        for i, q in enumerate(guardias):
            s.posiciones[q] = (52. + i, 47.)
        self.assertTrue(s.alertar_guardias(guardias[0]))
        p.truco_alternar("teletransporte_u")
        p.truco_alternar("convertir_vehiculo")
        self.elegir("Select target")
        q = s.objetivo
        self.assertIn(q, guardias)
        calle, saldo = p.pos(), p.j.dinero
        self.elegir("Teleport to target")
        self.assertEqual(s.xy, s.posiciones[q])
        self.assertEqual((p.pos(), p.j.dinero), (calle, saldo))
        self.elegir("Convert target to money")
        self.assertNotIn(q, s.gente)
        self.assertGreater(p.j.dinero, saldo)
        self.assertEqual(calle, p.pos())

    def test_dos_cerraduras_y_autobus_sin_teclado(self):
        p, s = self.monteferro()
        p.j.objetos["ganzua"] = 2
        for zona in ("principal", "oeste"):
            punto = s.mundo.plano.por_id[zona]
            s.xy = punto["x"], punto["y"]
            self.elegir("Interact")
            self.elegir("Force the lock")
            self.assertTrue(self.vista["reloj"])
            self.assertFalse(self.vista["calle"])
            self.assertIn("Surrender to guards", dict(self.vista["opciones"]).values())
            intento = p.app.pila[-1]
            for _ in range(48):
                self.ir("tick")
                if p.app.pila[-1] is not intento:
                    break
            self.assertNotIn(intento, p.app.pila)
            if zona == "principal":
                self.assertIn("Now the gate!", self.vista["texto"])
        for _ in range(10):
            if self.vista["titulo"] == "Bus to La Gaviota":
                break
            self.ir("tick")
        self.assertEqual("Bus to La Gaviota", self.vista["titulo"])
        self.assertTrue(p.jus()["fugado"])
        self.assertEqual(0, p.j.objetos["ganzua"])
        self.assertFalse(p.jus_presos_modulo())

    def _calle(self):
        self.empezar()
        p = self.original.app.partida
        p.cfg["permitir_trucos"] = p.cfg["invulnerable"] = True
        p.cfg["vida_realista"] = p.cfg["patrullas_calle"] = p.cfg["sucesos"] = False
        p.cfg["movimiento"], p.cfg["horarios"] = "brujula", "nada"
        p.t_evento = p.t_poblar = p.t_policia = 1e9
        p.reloj = 720
        p.personas, p.vehiculos, p.objetos = [], [], []
        p.mision = p.trabajo = None
        return p

    def test_local_a_pie_y_persecucion(self):
        p = self._calle()
        from juego import combate_interiores, calle_ausencia
        from juego.entidades import Persona
        _, titulo, opciones, ayuda = calle_ausencia.opciones(lambda *args: args)[0]
        self.assertEqual(opciones["seguir"], "Enemies enter after you")
        self.assertIn("Realistic Life", ayuda)
        p.cfg["calle_ausencia"] = "seguir"
        l = p.lugares["tienda_paco"]
        p.teletransportar(l.x, l.y)
        q = Persona("enemigo", l.x, l.y)
        q.hostil, q.estado, q.arma = True, "ataca", "pistola"
        p.personas.append(q)
        self.assertTrue(combate_interiores.abrir(p, l))
        s = p.app.pila[-1]
        self.ir("inicio")
        self.assertTrue(self.vista["calle"])
        self.assertIn(l.nombre, self.vista["titulo"])
        self.elegir("Indoor landmarks")
        self.assertEqual(self.vista["titulo"], "Indoor landmarks")
        self.ir("atras")
        self.assertIs(s, p.app.pila[-1])
        antes = s.xy
        self.ir("arriba")
        self.assertNotEqual(s.xy, antes)
        for _ in range(3):
            self.ir("tick")
        self.assertEqual(s.visitantes.count(q), 1)
        self.elegir("Select target")
        self.assertIs(s.objetivo, q)
        self.elegir("Phone")
        self.assertIn("Phone", self.vista["titulo"])
        self.ir("atras")
        self.assertIs(s, p.app.pila[-1])

    def test_empleo_independiente_de_persecucion(self):
        p = self._calle()
        from juego import combate_interiores
        from juego.entidades import Persona
        p.cfg["vida_realista"], p.cfg["calle_ausencia"] = True, "no"
        l = p.lugares["tienda_paco"]
        p.teletransportar(l.x, l.y)
        q = Persona("civil", l.x, l.y)
        q.tr_bolsillo, q.dinero = {"dinero": 0, "objetos": []}, 0
        p.personas.append(q)
        self.assertTrue(combate_interiores.abrir(p, l))
        s = p.app.pila[-1]
        self.ir("inicio")
        for _ in range(6):
            self.ir("tick")
        self.assertEqual(s.visitantes.count(q), 1)
        p.reloj += 60
        for _ in range(240):
            self.ir("tick")
            if q.dinero > 0:
                break
        self.assertGreater(q.dinero, 0)
        self.assertEqual(q.dinero, q.tr_bolsillo["dinero"])
        self.assertEqual(q.ciclo_vida["turno_peaton"]["oficio"], "reponedor")

    def test_mision_aplazada_sin_teclado(self):
        p = self._calle()
        from juego import menus_juego
        l = p.lugares["periodico"]
        p.cfg["mision_al_entrar"] = "preguntar"
        p.teletransportar(l.x, l.y)
        m = dict(id="prueba", titulo="City courier", lugar=l.id, resumen="Visit the bank.",
                 pasos=[{"tipo": "ir", "lugar": "banco", "texto": "Go to the bank."}])
        with patch.object(p, "misiones_disponibles", return_value=[m]), patch.object(menus_juego, "lugar") as entrar:
            self.ir("aceptar")
            self.elegir("Go in and don't ask")
            entrar.assert_called_once_with(p, l)
            self.assertIsNone(p.mision)
            self.elegir("Phone")
            self.elegir("Available missions")
            self.assertEqual(self.vista["opciones"][0][1], "Invitations")
            self.elegir("Invitations")
            self.assertTrue(self.elegir("Postponed: City courier").get("detenerPasos"))
            self.assertIs(p.mision["def"], m)
            self.assertIs(p.app.pila[-1], p)

    def test_mejora_automaticamente_en_menu_sin_reloj(self):
        p = self._calle()
        from juego.menus import Menu, Opcion
        l = p.lugares["mf_ferreteria"]
        p.j.propiedades, p.j.empresa = [l.id], {}
        p.j.ciudadania, p.j.dinero, p.j.cajas = 100, 0, {}
        p.truco_alternar("mejoras_automaticas")
        self.assertTrue(p.truco("mejoras_automaticas"))
        coste = p.hon_mejora_coste(l, p.hon_mejora(2))

        def cobrar():
            p.j.dinero = coste - 10
            p.j.cajas[l.id] = 10

        p.app.abrir(Menu(p.app, "Shop", [Opcion("Accept payment", cobrar)]))
        self.ir("inicio")
        self.assertFalse(self.vista["reloj"])
        reloj = p.reloj
        self.elegir("Accept payment")
        self.assertEqual(p.hon_emp(l)["nivel"], 2)
        self.assertEqual((p.j.dinero, p.j.cajas[l.id]), (0, 0))
        self.assertEqual(p.reloj, reloj)

    def test_primer_destino_de_la_historia(self):
        self.empezar("As male")
        p = self.original.app.partida
        self.ir("pulsar:right")
        inicio = p.t
        sonidos = set()
        for _ in range(105):
            datos = self.ir("tick")
            sonidos.update(fila[0] for fila in datos.get("sonidos", []))
        self.ir("soltar:right")
        self.assertAlmostEqual(p.t - inicio, 105 * .075)
        self.assertTrue(any(nombre.startswith("paso_") for nombre in sonidos))
        self.assertTrue(any(nombre.startswith("baliza") for nombre in sonidos))
        self.ir("aceptar")
        self.assertIn("Welcome Home", self.vista["titulo"])
        self.assertTrue(any("La Gaviota" in nombre for _, nombre in self.vista["opciones"]))
