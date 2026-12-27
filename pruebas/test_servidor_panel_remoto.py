"""El panel de Windows llevando un servidor remoto: el cliente, la libreta, el motor y sus ventanas.

El servidor es de verdad y está en este mismo equipo, pero se le habla solo por su administración remota, como si
estuviera en otro. La parte del servidor se prueba en test_servidor_remota.py.
"""
import json
import os
import socket
import threading
import time

import pytest

from panel_servidor import cliente_remoto as C, motor as M
from panel_servidor.motor_remoto import MotorRemoto
from servidor import opciones, remota_acceso as acceso
from test_servidor_capacidad import Ligero
from test_servidor_panel import VENTANA, Banquito, _bombear, _conf, _esperar, wxapp  # noqa: F401
from test_servidor_remota import CLAVE, MALA, Sitio, deprisa, sitio  # noqa: F401


def _apunte(s, **mas):
    return dict({"nombre": "El de casa", "equipo": "127.0.0.1", "puerto": s.puerto, "cifrado": bool(s.servicio.cifrado), "huella": "", "clave": ""}, **mas)


# ==================================================================== el cliente
def test_direcciones():
    e = C.entender_direccion
    assert e(" 192.168.1.20 ") == ("192.168.1.20", 47830) and e("https://casa.example:5000/algo") == ("casa.example", 5000)
    assert e("::1") == ("::1", 47830) and e("[2001:db8::1]:99") == ("2001:db8::1", 99) and e("casa", 12) == ("casa", 12)
    for mala in ("", "a b", "usuario@casa", "casa:0", "casa:70000", "casa:x", "[casa"):
        with pytest.raises(ValueError):
            e(mala)
    assert C.es_este_equipo("127.0.0.1") and C.es_este_equipo("localhost") and C.es_este_equipo("::1") and not C.es_este_equipo("127.0.0.1.example")
    with pytest.raises(C.ErrorRemoto) as x:
        C.ClienteRemoto("192.168.1.20", 47830, cifrado=False)
    assert x.value.codigo == "sin_cifrar"


def test_la_huella_se_comprueba_antes_de_mandar_nada(sitio, monkeypatch):  # noqa: F811
    s = sitio(cifrado="auto")
    vistas = []
    leer = __import__("servidor.remota_http", fromlist=["leer"]).leer

    async def espia(lector, *a):
        p = await leer(lector, *a)
        if p is not None:
            vistas.append(p.camino)
        return p
    monkeypatch.setattr("servidor.remota_http.leer", espia)
    # la primera vez no se conoce: se dice cuál es, y al servidor no le llega nada
    with pytest.raises(C.HuellaDistinta) as x:
        C.ClienteRemoto("127.0.0.1", s.puerto).entrar(CLAVE)
    assert x.value.antes == "" and x.value.ahora == s.servicio.huella
    # si cambia, tampoco
    with pytest.raises(C.HuellaDistinta) as x:
        C.ClienteRemoto("127.0.0.1", s.puerto, "0" * 64).entrar(CLAVE)
    assert x.value.antes == "0" * 64 and vistas == [] and "clave mala" not in s.auditoria()
    c = C.ClienteRemoto("127.0.0.1", s.puerto, s.servicio.huella)
    assert c.entrar(CLAVE)["permiso"] == "todo" and c.accion("estado")["datos"]["cifrado"]
    # cada conexión nueva se comprueba otra vez, también la que se abre sola tras un corte
    c.cerrar()
    c.huella = "0" * 64
    n = len(vistas)
    with pytest.raises(C.HuellaDistinta):
        c.accion("aviso", {"texto": "hola"})
    assert len(vistas) == n


def test_lo_que_no_es_un_servidor_nuestro():
    def responder(datos):
        x = socket.socket()
        x.bind(("127.0.0.1", 0))
        x.listen(1)

        def atender():
            c, _ = x.accept()
            c.recv(65536)
            c.sendall(datos)
            c.close()
            x.close()
        threading.Thread(target=atender, daemon=True).start()
        return x.getsockname()[1]
    for datos in (b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\nhola", b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]", b"SSH-2.0-nada\r\n"):
        with pytest.raises(C.ErrorRemoto) as x:
            C.ClienteRemoto("127.0.0.1", responder(datos), cifrado=False).entrar(CLAVE)
        assert x.value.codigo in ("otro", "red") and CLAVE not in str(x.value)


def test_una_accion_no_se_repite_si_se_corta_a_medias():
    """Si se corta después de mandarla, no se sabe si se ha hecho: se dice, y no se manda otra vez."""
    recibidas = []
    x = socket.socket()
    x.bind(("127.0.0.1", 0))
    x.listen(5)

    def atender():
        while True:
            try:
                c, _ = x.accept()
            except OSError:
                return
            recibidas.append(c.recv(65536))
            c.close()
    threading.Thread(target=atender, daemon=True).start()
    c = C.ClienteRemoto("127.0.0.1", x.getsockname()[1], cifrado=False)
    with pytest.raises(C.ErrorRemoto) as e:
        c.accion("borrar_cuenta", {"cuenta": 1})
    x.close()
    assert e.value.codigo == "red" and len([r for r in recibidas if b"borrar_cuenta" in r]) <= 1


def test_la_libreta_no_guarda_la_clave_en_claro(tmp_path):
    lib = C.Libreta(str(tmp_path))
    assert lib.servidores == [] and not lib.aviso
    s = {"nombre": "Casa", "equipo": "::1", "puerto": 47830, "cifrado": True, "huella": "a" * 64, "clave": ""}
    if lib.puede_guardar_clave():
        s["clave"] = lib.proteger(CLAVE)
        assert lib.clave_de(s) == CLAVE
    lib.servidores.append(s)
    lib.guardar()
    texto = open(lib.ruta, encoding="utf-8").read()
    assert CLAVE not in texto and C.Libreta(str(tmp_path)).servidores == [s]
    assert lib.clave_de(dict(s, clave="bm8=")) == "" and lib.clave_de(dict(s, clave="%%%")) == ""       # de otra cuenta de Windows o estropeada: se pide
    with open(lib.ruta, "w", encoding="utf-8") as f:
        f.write("{roto")
    otra = C.Libreta(str(tmp_path))
    assert otra.servidores == [] and otra.aviso and os.path.exists(lib.ruta + ".danada")


# ==================================================================== el motor
def test_el_motor_remoto_conecta_pide_y_vuelve_tras_un_reinicio(sitio, monkeypatch):  # noqa: F811
    monkeypatch.setattr("panel_servidor.motor_remoto.ENTRE_INTENTOS", 0.2)
    s = sitio(remota_refresco=1)
    puerto = s.puerto
    avisos, lineas, r = [], [], []
    m = MotorRemoto(_apunte(s), registrar=lineas.append, avisar=lambda que, dato: avisos.append((que, dato)))
    assert m.accion("guardar", {}, lambda v, e: r.append((v, e))) is False and r.pop() == (None, "parado")
    # con la clave mala, la pide
    m.arrancar(MALA)
    assert _esperar(lambda: any(q == "pide_clave" for q, _ in avisos), 15) and m.estado == M.PARADO
    avisos.clear()
    assert m.arrancar(CLAVE) and _esperar(m.en_marcha, 15) and m.permiso == "todo"
    assert m.foto["nombre"] == "Servidor de pruebas del panel" and abs(m.foto["inicio"] - s.srv.resumen()["inicio"]) < 5
    assert any("Administración remota: entra alguien" in l for l in lineas)
    # las acciones van por orden; un fallo de una no corta
    m.accion("vetar", {"cuenta": 999}, lambda v, e: r.append((v, e)))
    m.accion("aviso", {"texto": "Hola"}, lambda v, e: r.append((v, e)))
    assert _esperar(lambda: len(r) == 2, 10) and "ya no existe" in r[0][1] and r[1][1] is None and r[1][0]["texto"]
    # lo que cambia en el servidor se ve al cabo de un momento, sin preguntar
    ana = Ligero(Banquito(m.foto["puerto"]), "Ana")
    assert ana.ok and _esperar(lambda: m.foto and [g["nombre"] for g in m.foto["jugadores"]] == ["Ana"], 10)
    # se reinicia: se pierde la conexión y se recupera sola, con la misma clave
    s.en_hilo(lambda srv: srv.ajustes_cambiar({"remota_puerto": puerto}, "consola", guardar=True))
    avisos.clear()
    m.accion("reiniciar", {"aviso": 0}, lambda v, e: r.append((v, e)))
    assert s.m.esperar_parado(30)
    s.m.hilo.join(10)
    assert _esperar(lambda: m.estado == M.ARRANCANDO and m.perdida, 15)
    s.arrancar()
    assert _esperar(m.en_marcha, 30) and avisos == [("estado", M.ARRANCANDO), ("estado", M.EN_MARCHA)]
    # la sesión caduca: se pide la clave, no se entra otra vez a escondidas
    s.servicio.sesiones.reloj = lambda: time.monotonic() + 100000
    assert _esperar(lambda: any(q == "pide_clave" for q, _ in avisos), 15) and m.estado == M.PARADO
    # apagarlo desde aquí termina la conexión sin quedarse insistiendo
    s.servicio.sesiones.reloj = time.monotonic
    m.arrancar(CLAVE)
    assert _esperar(m.en_marcha, 15)
    m.accion("apagar")
    assert _esperar(lambda: m.estado == M.PARADO, 30) and m.apagado and m.fin_de == ""
    m.desconectar()


def test_desconectar_cierra_la_sesion_y_no_para_el_servidor(sitio):  # noqa: F811
    s = sitio()
    m = MotorRemoto(_apunte(s))
    m.arrancar(CLAVE)
    assert _esperar(m.en_marcha, 15) and len(s.servicio.sesiones) == 1
    m.desconectar()
    assert m.esperar_parado(10) and _esperar(lambda: len(s.servicio.sesiones) == 0, 5) and s.m.en_marcha()


# ==================================================================== las ventanas
def test_los_dialogos_y_la_ventana_se_manejan_con_teclado(sitio, wxapp, tmp_path, monkeypatch):  # noqa: F811
    import wx
    from editor.accesibilidad.revision_teclado import informe, revisar_teclado
    from panel_servidor import ventana as V, ventana_remota as R
    errores = []
    monkeypatch.setattr(R, "mostrar_error", lambda padre, mensaje, titulo="": errores.append(mensaje))
    lib = C.Libreta(str(tmp_path))
    v = R.VentanaRemota({"nombre": "Casa", "equipo": "127.0.0.1", "puerto": 9, "cifrado": True, "huella": "", "clave": ""}, lib, hablar=False)
    dialogos = []
    try:
        problemas = revisar_teclado(v)
        assert not problemas, informe(problemas)
        barra = v.GetMenuBar()
        textos = [i.GetItemLabel() for n in range(barra.GetMenuCount()) for i in barra.GetMenu(n).GetMenuItems()]
        assert "&Conectar\tF5" in textos and not any("router" in t or "carpeta" in t or "Ctrl+T" in t for t in textos)
        assert v.GetTitle().startswith("Casa: sin conexión") and v.estado.GetValue().startswith("Sin conexión. Para conectarte pulsa F5")
        assert not v.b_parar.IsEnabled() and v.b_arrancar.IsEnabled()
        d = R.DialogoServidores(v, lib)
        dialogos.append(d)
        assert not d.b_conectar.IsEnabled() and not d.botones[1].IsEnabled() and d.botones[0].IsEnabled()
        lib.servidores.append({"nombre": "Casa", "equipo": "10.0.0.2", "puerto": 47830, "cifrado": True, "huella": "", "clave": ""})
        d._poner(0)
        assert d.lista.GetStrings() == ["Casa, en 10.0.0.2, puerto 47830"] and d.b_conectar.IsEnabled()
        s = R.DialogoServidor(v)
        dialogos += [s, V.DialogoAuditoria(v, [{"cuando": "2026-12-26 10:00:00", "quien": "consola", "que": "vetar", "resto": "Luis"}]), V.DialogoAuditoria(v, []),
                     V.DialogoCopias(v, [("copia.zip", 0, 2048, False)], otro_archivo=False)]
        assert dialogos[2].lista.GetString(0) == "vetar Luis, consola, 2026-12-26 10:00:00"
        for x in dialogos:
            problemas = revisar_teclado(x)
            assert not problemas, informe(problemas)

            def todos(w):
                for h in w.GetChildren():
                    yield h
                    yield from todos(h)
            for h in todos(x):
                if isinstance(h, (wx.TextCtrl, wx.ListBox, wx.SpinCtrl, wx.CheckBox)):
                    assert h.GetHelpText(), h.GetName()
        # el diálogo de los datos comprueba lo que se escribe
        cerrados = []
        monkeypatch.setattr(s, "EndModal", cerrados.append)
        s._aceptar(None)
        assert "no se entiende" in errores[-1]
        s.direccion.SetValue("https://10.0.0.5:5000")
        s.huella.SetValue("abc")
        s._aceptar(None)
        assert "sesenta y cuatro" in errores[-1]
        s.huella.SetValue(" ".join(["ABCD"] * 16))
        s.sin_cifrar.SetValue(True)
        s._aceptar(None)
        assert "Sin cifrar" in errores[-1] and not cerrados
        s.sin_cifrar.SetValue(False)
        s._aceptar(None)
        assert cerrados == [wx.ID_OK] and s.servidor["equipo"] == "10.0.0.5" and s.servidor["puerto"] == 5000 and s.servidor["huella"] == "abcd" * 16 and s.servidor["nombre"] == "10.0.0.5"
        # al cambiar la dirección, la huella y la clave del de antes no valen para el nuevo
        t = R.DialogoServidor(v, dict(s.servidor, clave="algo"))
        dialogos.append(t)
        monkeypatch.setattr(t, "EndModal", cerrados.append)
        t.direccion.SetValue("10.0.0.6")
        t._aceptar(None)
        assert t.servidor["huella"] == "" and t.servidor["clave"] == ""
    finally:
        for x in dialogos:
            x.Destroy()
        v.cerrar()
        _bombear(lambda: False, 0.2)


def test_la_ventana_lleva_un_servidor_remoto(sitio, wxapp, tmp_path, monkeypatch):  # noqa: F811
    from panel_servidor import ventana as V, ventana_remota as R
    s = sitio(cifrado="auto", remota_refresco=1)
    lib = C.Libreta(str(tmp_path))
    apunte = _apunte(s, recordar=True)
    lib.servidores.append(apunte)
    v = R.VentanaRemota(apunte, lib, hablar=False)
    VENTANA[:] = [v]
    dichos, pedidos, elegidos, errores = [], [CLAVE], [0], []
    monkeypatch.setattr(v, "anunciar", dichos.append)
    monkeypatch.setattr(R, "pedir_texto", lambda *a, **k: pedidos.pop(0))
    monkeypatch.setattr(V, "pedir_texto", lambda *a, **k: pedidos.pop(0))
    for donde in (V, R):
        monkeypatch.setattr(donde, "elegir_opcion", lambda padre, mensaje, titulo, ops: (dichos.append(mensaje), elegidos.pop(0))[1])
        monkeypatch.setattr(donde, "mostrar_error", lambda padre, mensaje, titulo="": errores.append(mensaje))
        monkeypatch.setattr(donde, "confirmar", lambda *a, **k: __import__("wx").ID_YES)
    try:
        # la primera vez enseña la huella; al darla por buena se guarda y se conecta, y la clave queda protegida
        v.arrancar()
        assert _bombear(lambda: v.motor.en_marcha() and "remoto" in v.estado.GetValue(), 20), (dichos, errores)
        assert any(C.huella_legible(s.servicio.huella) in d for d in dichos) and any("Conectado con" in d for d in dichos)
        guardado = json.load(open(lib.ruta, encoding="utf-8"))["servidores"][0]
        assert guardado["huella"] == s.servicio.huella and CLAVE not in json.dumps(guardado)
        if lib.puede_guardar_clave():
            assert lib.clave_de(guardado) == CLAVE
        assert v.GetTitle().startswith("El de casa: en marcha") and "Lo que se te deja hacer: hacer todo." in v.estado.GetValue()
        v.invitar_visto = []
        monkeypatch.setattr(V, "mostrar_mensaje", lambda padre, mensaje, titulo="": v.invitar_visto.append(mensaje))
        monkeypatch.setattr(v, "_al_portapapeles", lambda t: True)
        v.invitar()
        assert _bombear(lambda: v.invitar_visto and v.invitaciones, 10) and v.invitaciones[0]["codigo"] in v.invitar_visto[0]
        pedidos.append("Buenas a todos")
        v.anuncio()
        assert _bombear(lambda: "aviso" in s.auditoria(), 10) and "remota panel" in s.auditoria()
        # la configuración: se lee del servidor, se manda solo lo que cambia y lo delicado se pregunta
        mandado = []
        accion = v.motor.accion
        monkeypatch.setattr(v.motor, "accion", lambda nombre, datos=None, *a, **k: (mandado.append((nombre, datos)), accion(nombre, datos, *a, **k))[1])

        def en_la_configuracion(dlg):
            assert "Servidor de pruebas" in dlg.controles["nombre"].GetValue() and set(dlg.controles) == {o.clave for o in opciones.OPCIONES}
            dlg.controles["max_jugadores"].SetValue(9)
            dlg.controles["clave"].SetValue("para los jugadores")
            dlg._aceptar(None)
            return 0
        cerrados = []
        monkeypatch.setattr(R.DialogoConfiguracion, "ShowModal", en_la_configuracion)
        monkeypatch.setattr(R.DialogoConfiguracion, "EndModal", lambda self, r: cerrados.append(r))
        v.configurar()
        assert _bombear(lambda: s.m.srv.cfg["max_jugadores"] == 9, 10), (errores, dichos)
        assert ("ajustar", {"cambios": {"max_jugadores": 9, "clave": "para los jugadores"}}) in mandado
        vistos = []
        monkeypatch.setattr(R.DialogoConfiguracion, "ShowModal", lambda dlg: vistos.append(dlg.controles["clave"].GetValue()))
        v.configurar()
        assert _bombear(lambda: vistos, 10) and vistos == [R.PUESTA]       # la contraseña de los jugadores no viaja: solo que la hay
        # cambiar la clave: la sesión sigue y la guardada se pone al día
        pedidos += [CLAVE, "otra frase bien larga", "otra frase bien larga"]
        v.clave_remota()
        assert _bombear(lambda: v.motor.clave == "otra frase bien larga", 15), errores
        assert _bombear(lambda: not lib.puede_guardar_clave() or lib.clave_de(apunte) == "otra frase bien larga", 5) and v.motor.en_marcha()
        # la huella cambia: no se manda nada si se dice que no, y no se guarda la nueva
        v.motor.desconectar()
        assert _bombear(lambda: v.motor.estado == M.PARADO, 15)
        v.motor.esperar_parado(10)
        apunte["huella"] = "0" * 64
        entradas = s.auditoria().count("entrar")
        dichos.clear()
        elegidos[:] = [0]                                       # el primer botón, el de por defecto, es no conectar
        v.arrancar()
        assert _bombear(lambda: "No se ha conectado." in dichos, 15), dichos
        assert any("Atención" in d for d in dichos) and apunte["huella"] == "0" * 64 and s.auditoria().count("entrar") == entradas
        assert s.m.en_marcha()
    finally:
        VENTANA[:] = []
        v.cerrar()
        _bombear(lambda: False, 0.3)


def test_poner_la_clave_desde_el_panel_de_este_equipo(wxapp, tmp_path, monkeypatch):  # noqa: F811
    from panel_servidor import ventana as V
    v = V.VentanaPanel(_conf(tmp_path), hablar=False)
    VENTANA[:] = [v]
    dichos, errores, pedidos = [], [], [CLAVE, "otra distinta y larga"]
    monkeypatch.setattr(V, "pedir_texto", lambda *a, **k: pedidos.pop(0))
    monkeypatch.setattr(V, "mostrar_error", lambda padre, mensaje, titulo="": errores.append(mensaje))
    monkeypatch.setattr(v, "decir", lambda t, *a, **k: dichos.append(t))
    try:
        v.clave_remota()
        assert "no son iguales" in errores[-1] and acceso.leer(str(tmp_path / "datos_servidor")) is None
        pedidos[:] = ["corta"]
        v.clave_remota()
        assert "al menos" in errores[-1]
        pedidos[:] = [CLAVE, CLAVE]
        v.clave_remota()
        assert _bombear(lambda: dichos, 10) and "está apagada" in dichos[-1]
        assert acceso.comprobar(CLAVE, acceso.leer(str(tmp_path / "datos_servidor")))
    finally:
        VENTANA[:] = []
        v.reloj.Stop()
        v.Destroy()
        _bombear(lambda: False, 0.2)
