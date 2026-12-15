"""Solo se ejecuta en la copia temporal de Frente Sonoro creada por la prueba de integración."""
from pathlib import Path


def test_practica_con_personaje_local(data_temporal, app_robot, monkeypatch):
    import pygame

    from enlace_frente import adaptador_fs as A
    from enlace_frente import pasaporte as P
    from juego.interfaz.pantallas import MenuPrincipal
    from juego.nucleo import rutas
    from pruebas.test_interfaz import frames, tecla

    app = app_robot
    original = P.ruta_frente(Path.cwd())
    assert not original.exists()
    monkeypatch.setattr(rutas, "base", lambda: data_temporal.parent)
    ruta = P.ruta_frente(data_temporal.parent)
    menu = MenuPrincipal(app)
    app.poner(menu)
    frames(app, 2)
    assert menu.opciones[1].texto_completo() == A.opcion_principal(app).texto_completo()
    tecla(app, pygame.K_DOWN)
    tecla(app, pygame.K_RETURN)
    assert len(app.pila) == 2 and app.pila[-1] is not menu
    tecla(app, pygame.K_ESCAPE)
    assert app.pila == [menu] and not ruta.exists()
    perfil = P.nuevo("Luz", "Mar", "m")
    perfil.update(dinero=500, salud=60, objetos={"botiquin": 2, "pasaporte": 1},
                  habilidades={"conduccion": 4}, armas={"equipo": {"cargador": 2, "reserva": 3}})
    inicial = P.guardar(ruta, perfil, "pb", 0)
    c = app._enlace_frente
    c.abrir()
    tecla(app, pygame.K_RETURN)
    assert c.sesion.perfil == inicial
    c.inventario()
    filas = [o.texto_completo() for o in app.pila[-1].opciones]
    assert any("equipo. 5" in item for item in filas)
    assert any("conduccion. 4" in item for item in filas)
    tecla(app, pygame.K_ESCAPE)
    nombre = app.cfg.obtener("general.nombre_jugador")
    c.mapas()
    assert len(app.pila[-1].opciones) >= 2
    tecla(app, pygame.K_RETURN)
    frames(app, 15)
    juego = next(p for p in app.pila if isinstance(p, A._PartidaEnlace))
    assert juego.f.en_red is False and type(app.pila[-1]).__name__ == "MenuAparicion"
    assert juego.app.cfg.obtener("general.nombre_jugador") == "Luz Mar"
    assert app.cfg.obtener("general.nombre_jugador") == nombre
    for _ in range(3):
        tecla(app, pygame.K_DOWN)
    tecla(app, pygame.K_RETURN)
    frames(app, 20)
    assert juego.ronda.iniciada and juego.yo.get("vivo")
    tecla(app, pygame.K_ESCAPE)
    assert juego.red.grabador is None
    assert "Personaje y trucos" in app.pila[-1].opciones[1].texto_completo()
    tecla(app, pygame.K_DOWN)
    tecla(app, pygame.K_RETURN)
    assert "Robar" in app.pila[-1].opciones[0].texto_completo()
    tecla(app, pygame.K_DOWN)
    tecla(app, pygame.K_RETURN)
    assert c.sesion.perfil["objetos"]["botiquin"] == 1
    assert P.leer(ruta) == inicial
    juego.salir_partida()
    frames(app, 2)
    assert app.pila == [menu] and juego.ronda.cerrada
    c.enviar()
    final = P.leer(ruta)
    assert final["revision"] == 2 and final["origen"] == "fs"
    assert final["objetos"]["botiquin"] == 1 and final["dinero"] == 500
    for k in ("armas", "habilidades", "id"):
        assert inicial[k] == final[k]
    assert not original.exists()
