"""Equipo pagado: efectos físicos, tiempo del mundo y autoría real."""
import copy
import pygame
import pytest

from juego import equipo_especial as E, menus_juego as MJ
from juego.entidades import Persona, Vehiculo
from pruebas.test_182_trucos import _partida, _poner, _elegir


def preparar(robot):
    p=_partida(robot,invulnerable=True,vida_realista=False)
    p.j.dinero=100000
    return p


def enemigo(p,x=None,y=None):
    q=Persona("enemigo",p.j.x+3 if x is None else x,p.j.y if y is None else y,"Objetivo real")
    q.hostil=q.activo=q.agresor=True
    q.estado,q.arma,q.salud="ataca","pistola",100.
    p.personas.append(q)
    return q


def estallar(p,tipo,q=None,**extra):
    xyz=E.A.posicion(p,q) if q is not None else E.A.posicion(p)
    p._estallar(dict(arma="especial_"+tipo,x=xyz[0],y=xyz[1],z=xyz[2],radio=8,dano=0,**extra))


@pytest.mark.parametrize("recargar", [False, True])
def test_gas_del_aliado_183_conserva_autor_memoria_tras_guardado_sin_cambiar_dano(robot, recargar):
    import json
    from pruebas.test_171_calle import _al_descubierto
    p = preparar(robot)
    _al_descubierto(p)
    objetivo = enemigo(p, p.j.x+15, p.j.y)
    civil = Persona("civil", objetivo.x, objetivo.y+1, "Testigo ajeno")
    civil.salud, civil.arma = 100., None
    aliado = Persona("aliado", p.j.x, p.j.y, "Guardaespaldas real")
    aliado.activo, aliado.arma = True, "especial_gas_indoloro"
    p.personas.extend([civil, aliado])
    assert E.turno_npc(p, aliado, .1, objetivo, jugador=True)
    proyectil = p.explosiones[-1]
    token = E.fuente_id(aliado)
    assert proyectil["cm_autor_npc"] == token and proyectil["autor"] is aliado
    anterior = copy.deepcopy(p.cm()["delitos_dia"])
    p.actualizar_combate(2)
    assert civil.salud < 100 and p.cm()["delitos_dia"] == anterior
    if recargar:
        datos = json.loads(json.dumps(E.guardar(p)))
        E.cargar(p, datos)
        p.personas.remove(aliado)  # el efecto guardado no necesita recrear al lanzador
    nube = E._nubes(p)[-1]
    assert nube["cm_autor_npc"] == nube["autor_id"] == token
    salud = civil.salud
    E.paso(p, .5)
    assert civil.salud < salud and p.cm()["delitos_dia"] == anterior
    assert getattr(p, "_cm_autor_npc", None) is None
    # Una acción posterior realmente propia no hereda la excepción del aliado.
    estallar(p, "gas_indoloro", civil)
    assert p.cm()["delitos_dia"] != anterior


def test_gas_devuelto_183_sigue_siendo_defensa_y_no_se_confunde_con_un_aliado(robot):
    from juego import defensa_propia
    p = preparar(robot)
    q = enemigo(p, p.j.x+15, p.j.y)
    q.arma = "especial_gas_indoloro"
    q.tr_bolsillo = {"dinero": 0, "objetos": [], "municion": 2}
    _poner(p, "devolver_disparos")
    antes = copy.deepcopy(p.cm()["delitos_dia"])
    assert E.turno_npc(p, q, .1)
    proyectil = p.explosiones[-1]
    assert proyectil["jugador"] and proyectil["autor"] is q
    assert not proyectil.get("cm_autor_npc") and defensa_propia.legitima(p, q)
    p.actualizar_combate(2)
    assert q.salud < 100 and p.cm()["delitos_dia"] == antes
    assert not E._nubes(p)[-1].get("cm_autor_npc")
    assert getattr(p, "_cm_autor_npc", None) is None


def test_catalogo_local_preserva_datos_compartidos_y_colisiones_de_mod(robot,monkeypatch):
    p=preparar(robot)
    assert all(a["id"] in p.armas_d for a in E.ARMAS)
    assert not any(a.get("especial") for a in p.app.datos["armas"])
    assert p.datos["armas"] is p.app.datos["armas"]
    mod=dict(p.armas_d["pistola"],id="especial_humo",nombre="Arma de un mod")
    p.armas_d[mod["id"]]=mod
    E.registrar(p)
    assert p.armas_d[mod["id"]] is mod and E.especial(p,mod["id"]) is None
    monkeypatch.setattr(p.app,"enlace",object())
    assert E.opciones_tienda(p)==[] and E.opciones_armas(p,lambda a:None,1)==[]


def test_compras_reales_equipan_proteccion_y_no_regalan_cargas(robot):
    from juego import inventario
    p=preparar(robot)
    l=next(l for l in p.lugares.values() if l.tipo=="armeria")
    antes=p.j.dinero
    MJ._armeria(p,l)
    _elegir(robot,"Granada aturdidora:")
    assert "especial_aturdidora" in p.j.armas and p.j.dinero<antes
    _elegir(robot,"Máscara de gas:")
    assert p.j.objetos["mascara_gas"]==1
    dinero=p.j.dinero
    _elegir(robot,"Máscara de gas:")
    assert p.j.dinero==dinero and not E.estado(p.j).get("mascara_gas")
    inventario.salud(p)
    _elegir(robot,"Máscara de gas:")
    assert E.estado(p.j)["mascara_gas"]


def test_tecla_de_ataque_lanza_proyectil_nativo_gasta_una_y_estalla_una_vez(robot):
    p=preparar(robot)
    q=enemigo(p)
    p.dar_arma("especial_aturdidora",2)
    p.j.arma,p.objetivo="especial_aturdidora",q
    antes=sum(p.j.armas[p.j.arma].get(k,0) for k in ("cargador","reserva"))
    robot.tecla(pygame.K_SPACE)
    assert len(p.explosiones)==1 and not E.incapacitado(p,q)
    assert sum(p.j.armas[p.j.arma][k] for k in ("cargador","reserva"))==antes-1
    p.actualizar_combate(2)
    assert not p.explosiones and E.incapacitado(p,q) and q.salud==100
    E.paso(p,8)
    assert not E.incapacitado(p,q)


def test_aturdimiento_impide_ataques_reales_pero_no_hace_dano(robot):
    p=preparar(robot)
    q=enemigo(p)
    q.t_disparo=-1
    estallar(p,"aturdidora",q)
    antes=(p.j.salud,q.salud,len(p.explosiones))
    p.actualizar_personas(1)
    p.dar_arma("pistola",10)
    p.j.arma="pistola"
    balas=copy.deepcopy(p.j.armas["pistola"])
    p.atacar()
    assert p.j.armas["pistola"]==balas and antes==(p.j.salud,q.salud,len(p.explosiones))
    E.paso(p,8)
    assert not E.incapacitado(p,p.j)


def test_gas_somnifero_mascara_y_tapones_son_equipamiento_finito(robot):
    p=preparar(robot)
    q=enemigo(p)
    assert E.comprar_equipo(p,"mascara_gas") and E.comprar_equipo(p,"tapones_oidos")
    E.estado(p.j).update(mascara_gas=True,tapones_oidos=True)
    estallar(p,"somnifero")
    estallar(p,"aturdidora")
    assert E.incapacitado(p,q) and not E.incapacitado(p,p.j)
    assert (q.salud,p.j.salud)==(100,100)
    E.estado(p.j)["mascara_gas"]=False
    E.paso(p,1)
    assert E.incapacitado(p,p.j)


def test_humo_obstruye_segmento_visual_y_q_sin_danar_ni_borrar_objetos(robot):
    p=preparar(robot)
    q=enemigo(p,p.j.x+12,p.j.y)
    assert q in p._objetivos(True)
    p._estallar(dict(arma="especial_humo",x=p.j.x+6,y=p.j.y,z=0,radio=8,dano=0))
    assert not E.vision(p,p.j,q) and q not in p._objetivos(True)
    E.paso(p,0)
    assert not E.vision(p,p.j,q) and q.salud==100
    _poner(p,"inmunidad_equipo_especial")
    assert E.vision(p,p.j,q) and not E.vision(p,q,p.j)
    assert q in p._objetivos(True)
    E.paso(p,20)
    assert E.vision(p,p.j,q) and q in p._objetivos(True)


@pytest.mark.parametrize("tipo,dolor",[("gas_doloroso",True),("gas_indoloro",False)])
def test_gas_letal_usa_dano_autoria_y_sonido_de_muerte_nativo(robot,monkeypatch,tipo,dolor):
    p=preparar(robot)
    q=enemigo(p)
    voces=[]
    original=p.voz_persona
    def voz(persona,clase,*a,**kw):
        if persona is q:
            voces.append(clase)
        return original(persona,clase,*a,**kw)
    monkeypatch.setattr(p,"voz_persona",voz)
    estallar(p,tipo,q)
    assert q.salud<100 and not q.muerto and ("dolor" in voces)==dolor
    _poner(p,"espiritu_vampiro","espiritu_letal")
    p.tru()["espiritu"]=100
    E.paso(p,1)
    assert q.muerto and q._causa_baja_jugador is True
    antes=p.j.stats["enemigos"]
    E.paso(p,20)
    assert p.j.stats["enemigos"]==antes


def test_fuente_npc_no_otorga_baja_al_jugador_y_se_guarda_sin_objetos_runtime(robot):
    p=preparar(robot)
    autor=enemigo(p,p.j.x+15,p.j.y)
    victima=enemigo(p)
    victima.agresor=False
    antes=p.j.stats["enemigos"]
    estallar(p,"gas_indoloro",victima,jugador=False,autor=autor)
    d=E.guardar(p)
    assert all("autor" not in e for filas in d.values() for e in filas)
    E.cargar(p,d)
    E.paso(p,10)
    assert any(e.get("autor") is autor for filas in p._equipo_nubes.values() for e in filas)
    assert victima.muerto and victima._causa_baja_jugador is False and p.j.stats["enemigos"]==antes


def test_chaff_no_dana_motor_pausa_guia_y_persiste_en_vehiculo_propio(robot):
    p=preparar(robot)
    v=Vehiculo(p.modelos["utilitario"],p.j.x,p.j.y)
    p.vehiculos.append(v)
    assert p.hacer_mio(v,callar=True)
    p._subir(v,False)
    p.fijar_gps(v.x+100,v.y,"Destino",auto=True)
    salud=v.salud
    _poner(p,"chaff_permanente")
    estallar(p,"chaff",v)
    assert E.electronica(p,v) and not p.piloto_puesto() and v.salud==salud and p.gps
    ficha=p._ficha_garaje(v)
    otro=p._veh_de_dict(ficha)
    assert E.electronica(p,otro)
    E.paso(p,100)
    assert E.electronica(p,otro)
    _poner(p,"inmunidad_equipo_especial")
    assert not E.electronica(p,v) and E.electronica(p,otro)
    p.j.seguro_desde=p.dia
    assert p.seguro_siniestro(v)
    assert "equipo_especial" not in p.j.seguro_pend[-1]["ficha"]


def test_helicoptero_con_interferencias_deja_de_localizar_y_disparar(robot):
    p=preparar(robot)
    _poner(p,"helicopteros_ataque")
    p.poner_busqueda(3)
    p._heli_llega()
    h=p.heli
    h["estado"]="vigila"
    v=h["veh"]
    estallar(p,"chaff",v)
    assert not p.heli_te_tiene() and E.electronica(p,v)
    antes=(p.j.salud,v.salud)
    from juego import trucos_policia
    trucos_policia.helicoptero(p,h,10)
    assert antes==(p.j.salud,v.salud)


def test_patrulla_con_chaff_rueda_sin_seleccionar_la_ruta_del_perseguido(robot,monkeypatch):
    p=preparar(robot)
    p.poner_busqueda(3)
    punto=p._punto_llegada(*p.pos())
    assert punto is not None
    v=Vehiculo(p.modelos["utilitario"],*punto,"policia")
    v.vel=8
    p.vehiculos.append(v)
    estallar(p,"chaff",v)
    llamadas=[]
    original=p._ia_patrulla
    def patrulla(*args):
        llamadas.append(args[0])
        return original(*args)
    monkeypatch.setattr(p,"_ia_patrulla",patrulla)
    antes=(v.x,v.y)
    salud=v.salud
    p.actualizar_vehiculos(.1)
    assert v not in llamadas and (v.x,v.y)!=antes and v.salud==salud
    E.paso(p,30)
    p.actualizar_vehiculos(.1)
    assert v in llamadas


def test_npc_con_granada_asignada_lanza_proyectil_real_y_marca_agresion(robot):
    p=preparar(robot)
    q=enemigo(p)
    q.agresor=False
    q.arma="especial_somnifero"
    p.actualizar_personas(1)
    assert q.agresor and len(p.explosiones)==1 and p.explosiones[0]["autor"] is q
    p.actualizar_combate(2)
    assert E.incapacitado(p,p.j) and p.j.salud==100


def test_devolver_granada_real_roba_antes_y_conserva_un_solo_proyectil(robot):
    from juego import trucos_robo
    p=preparar(robot)
    q=enemigo(p,p.j.x+15,p.j.y)
    q.arma="especial_aturdidora"
    q.tr_bolsillo={"dinero":0,"objetos":[],"municion":2}
    _poner(p,"devolver_disparos")
    municion=copy.deepcopy(p.j.armas)
    p.actualizar_personas(1)
    assert trucos_robo.tomado(q) and q.agresor
    assert all(p.j.armas[k]==v for k,v in municion.items())
    assert set(p.j.armas)==set(municion)|{"especial_aturdidora"}
    assert p.j.armas["especial_aturdidora"]=={"cargador":1,"reserva":1}
    assert q.arma is None and q.tr_bolsillo["municion"]==0
    # El robo entrega sus dos cargas reales; devolver el proyectil no añade otra.
    robado=copy.deepcopy(p.j.armas)
    assert len(p.explosiones)==1 and p.explosiones[0]["jugador"] is True
    assert p.explosiones[0]["autor"] is q
    p.actualizar_combate(2)
    assert E.incapacitado(p,q) and not E.incapacitado(p,p.j)
    assert p.j.armas==robado and not p.explosiones
    p.actualizar_personas(1)
    assert p.j.armas==robado and not p.explosiones


def test_humo_y_granadas_asignadas_rigen_aliados_y_policias_auxiliares(robot):
    p=preparar(robot)
    enemigo_real=enemigo(p,p.j.x+15,p.j.y)
    aliado=Persona("aliado",p.j.x,p.j.y,"Guardaespaldas real")
    aliado.activo=True
    aliado.arma="especial_somnifero"
    aliado.t_disparo=0
    p.personas.append(aliado)
    p._estallar(dict(arma="especial_humo",x=p.j.x+7,y=p.j.y,z=0,radio=8,dano=0))
    p.actualizar_aliado(aliado,1)
    assert not p.explosiones
    E.paso(p,20)
    p.actualizar_aliado(aliado,1)
    assert len(p.explosiones)==1 and p.explosiones[0]["jugador"] is True
    p.explosiones.clear()
    agente=Persona("policia",p.j.x,p.j.y,"Agente auxiliar")
    agente.activo=True
    agente.arma="especial_aturdidora"
    p.personas.append(agente)
    assert p.agente_auxilia(agente,1)
    assert len(p.explosiones)==1 and p.explosiones[0]["autor"] is agente
    assert p.explosiones[0]["jugador"] is False


def test_guardado_real_conserva_proteccion_nubes_y_pausa_en_otro_mapa(robot):
    p=preparar(robot)
    assert E.comprar_equipo(p,"mascara_gas")
    E.estado(p.j)["mascara_gas"]=True
    autor=enemigo(p,p.j.x+20,p.j.y)
    autor.tipo="banda"
    autor.hostil=autor.activo=False
    estallar(p,"humo",jugador=False,autor=autor)
    fuente=E.estado(autor)["id_fuente"]
    d=E.guardar(p)
    assert MJ.escribir_ranura(p,"8")
    MJ.cargar(p.app,"8")
    nuevo=robot.p
    assert E.estado(nuevo.j)["mascara_gas"] and E.guardar(nuevo)==d
    fuente_cargada=next(q for q in E.N.actores(nuevo) if E.estado(q).get("id_fuente")==fuente)
    assert fuente_cargada is not autor
    E.paso(nuevo,.1)
    assert any(e.get("autor") is fuente_cargada for filas in nuevo._equipo_nubes.values() for e in filas)
    d=E.guardar(nuevo)
    mapa=nuevo.mundo
    nuevo.mundo=next(m for m in nuevo.mapas.values() if m is not mapa)
    try:
        E.paso(nuevo,10)
    finally:
        nuevo.mundo=mapa
    assert E.guardar(nuevo)==d


def test_testigos_dormidos_y_humo_no_acusan_pero_cargos_forzados_se_conservan(robot):
    p=preparar(robot)
    p.personas.clear()
    p.vehiculos.clear()
    q=Persona("civil",p.j.x+20,p.j.y,"Testigo real")
    p.personas.append(q)
    p.cfg["sin_policia"]=False
    E.estado(q)["dormido"]=10
    p.delito(8,"prueba")
    assert p.j.estrellas==0
    E.estado(q)["dormido"]=0
    p._estallar(dict(arma="especial_humo",x=p.j.x+10,y=p.j.y,z=0,radio=8,dano=0))
    _poner(p,"inmunidad_equipo_especial")
    p.delito(8,"prueba")
    assert p.j.estrellas==0 and not E.observa(p,q,p.j)
    p.delito(8,"prueba",siempre=True)
    assert p.j.puntos_busqueda>0
    p.actualizar_policia(0)
    assert p.j.estrellas>0
    cargos=p.j.puntos_busqueda
    E.paso(p,20)
    assert E.observa(p,q,p.j) and p.j.puntos_busqueda==cargos


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "helicoptero"])
@pytest.mark.parametrize("tipo", ["gas_doloroso", "gas_indoloro"])
def test_gas_letal_alcanza_tripulacion_real_sin_destruir_vehiculo(robot, modelo, tipo):
    p = _partida(robot, trucos=False, invulnerable=True, vida_realista=False)
    v = Vehiculo(p.modelos[modelo], p.j.x + 6, p.j.y)
    p.vehiculos.append(v)
    if v.modelo.get("vuela"):
        v.fase, v.alt = "vuelo", 40.
    tripulacion = [enemigo(p, v.x + 100, v.y) for _ in range(3)]
    # Uno existe solo a bordo; otro figura también en la escena. Ambos deben
    # recibir el daño una sola vez y en la posición física de su vehículo.
    p.personas.remove(tripulacion[0])
    v.pasajeros = tripulacion
    E.estado(tripulacion[2])["mascara_gas"] = True
    antes = v.salud, v.ardiendo, p.j.stats["enemigos"]
    estallar(p, tipo, tripulacion[0])
    assert [q.salud for q in tripulacion] == pytest.approx([98.8, 98.8, 100.])
    E.paso(p, 10.)
    assert all(q.muerto and q._causa_baja_jugador is True for q in tripulacion[:2])
    assert not tripulacion[2].muerto and tripulacion[2].salud == 100.
    assert v in p.vehiculos and not v.muerto and (v.salud, v.ardiendo) == antes[:2]
    assert p.j.stats["enemigos"] == antes[2] + 2
    E.paso(p, 20.)
    assert p.j.stats["enemigos"] == antes[2] + 2
