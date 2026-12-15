"""La radio con la torre de control: la H en un helicóptero o una avioneta.

En una aeronave el claxon no tiene sentido; con la opción «La H en las aeronaves» en «hablar con la torre», que es lo de
serie, la H abre un menú corto de radio:

- Pedir permiso para despegar. En tierra en un helipuerto, un aeropuerto o un aeródromo, la torre te lo da con el viento
  y por dónde salir, o te pide esperar unos segundos si hay tráfico (un poco de azar, de los datos) y te llama cuando
  puedes. Lejos de un campo, contesta que estás fuera de su zona y que vuelas bajo tu responsabilidad.
- Pedir permiso para aterrizar. El campo más cercano de la localidad donde puede posarse tu aparato, con su rumbo, su
  distancia y el viento, y lo marca en el GPS.
- El parte del tiempo: el cielo, el viento, la lluvia, la niebla y si es de noche, con lo que ya sabe el clima.
- Declarar emergencia. Con el motor parado o tocado, poco combustible o el aparato dañado, la torre te guía al campo más
  cercano, lo marca en el GPS y despeja la pista; sin emergencia, te llama la atención por usar la frecuencia en vano.
- Dónde estoy: sobre qué estás, el rumbo, la altura y el campo más cercano.

Cada respuesta suena como por radio: el chasquido y los dos pitidos de la emisora al abrir, la estática antes de que
hable la torre y los pitidos más graves al cerrar. Con «el claxon, como antes», la H toca el claxon. En tierra, en coche y
en barco, la H no cambia. La torre es de cada jugador: en un servidor funciona igual, sin mandar nada.

Los números y las frases están en vida.json, sección torre, y en el editor. Subsistema p.sis.torre.
"""
import math
import random

from .i18n import tr
from . import mundo as M
from . import vuelo as V
from .ajustes import Ajustes
from .clima import AJ as AJ_CLIMA
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("torre", {
    "radio_campo": 90, "trafico_pct": 25, "espera_min": 6, "espera_max": 15, "dano_pct": 50, "letras_seg": 15,
}, {
    "frases_despegue": [tr("Aquí {torre}: autorizado a despegar. Viento {viento}. Sal por {salida}."),
                        tr("{torre} al habla. Pista libre: puedes despegar. Viento {viento}; sal por {salida}."),
                        tr("Recibido. {torre}: despegue autorizado. Tienes viento {viento}. Salida por {salida}. Buen vuelo.")],
    "frases_espera": [tr("Aquí {torre}: tengo tráfico en la zona. Mantén posición unos {seg} segundos; te aviso yo."),
                      tr("{torre}: espera, hay un aparato en final. Unos {seg} segundos y te doy paso.")],
    "frases_sigue_esperando": [tr("{torre}: sigue en espera, todavía tengo tráfico. Te llamo en unos {seg} segundos.")],
    "frases_tras_espera": [tr("{torre}: tráfico despejado. Autorizado a despegar. Viento {viento}. Sal por {salida}."),
                           tr("Aquí {torre}: ya puedes. Despegue autorizado, viento {viento}, salida por {salida}.")],
    "frases_ya_en_aire": [tr("{torre}: ya te tengo en el aire. El permiso de despegue se pide en tierra."),
                          tr("Aquí {torre}: vuelas ya. No necesitas permiso para despegar.")],
    "frases_fuera_zona": [tr("Aquí {torre}: no estás en ningún campo, estás fuera de mi zona. Despega bajo tu responsabilidad y con cuidado."),
                          tr("{torre}: no te tengo en ningún helipuerto ni en ninguna pista. Si despegas de ahí, es cosa tuya: vuela con cuidado.")],
    "frases_sin_pista": [tr("{torre}: aquí no hay pista para tu aparato. Necesitas la de un aeropuerto o un aeródromo; si sales de aquí, es bajo tu responsabilidad.")],
    "frases_aterrizaje": [tr("Aquí {torre}: autorizado a aproximarte a {campo}. Te queda a {distancia}, rumbo {rumbo}. Viento {viento}. Te lo marco en el GPS."),
                          tr("{torre}: recibido. {campo} está a {distancia}, rumbo {rumbo}. Viento {viento}. Lo tienes en el GPS; frena encima y baja con la F.")],
    "frases_aterrizaje_en_tierra": [tr("{torre}: ya estás en tierra. Si vas a volver a salir, pide permiso para despegar.")],
    "frases_sin_campo": [tr("Aquí {torre}: en {localidad} no hay ningún campo donde pueda posarse tu aparato. Sal volando por el borde de la localidad o busca otra."),
                         tr("{torre}: no tengo campo para ti en {localidad}. Para aterrizar en un campo, vuela a otra localidad.")],
    "frases_parte": [tr("Aquí {torre}, parte del tiempo. {cielo} Viento {viento}. {luz}"),
                     tr("{torre}, el tiempo: {cielo} Tienes viento {viento}. {luz}")],
    "parte_dia": [tr("Hay buena luz."), tr("Es de día: buena visibilidad.")],
    "parte_noche": [tr("Es de noche: las luces de pista están encendidas."), tr("Noche cerrada: vuela con instrumentos.")],
    "parte_niebla": [tr("Hay niebla: la visibilidad es muy mala. Vuela bajo y despacio.")],
    "parte_lluvia": [tr("Llueve: pista mojada, frena con tiempo.")],
    "frases_emergencia": [tr("¡Recibido, {motivo}! Aquí {torre}: despejamos la pista de {campo}. Te queda a {distancia}, rumbo {rumbo}. Te lo marco en el GPS; los servicios de emergencia te esperan."),
                          tr("{torre}: emergencia recibida, {motivo}. Pista de {campo} despejada para ti, a {distancia}, rumbo {rumbo}. Lo tienes en el GPS. Tranquilidad: te esperamos abajo.")],
    "frases_emergencia_sin_campo": [tr("¡Recibido, {motivo}! Aquí {torre}: en {localidad} no hay campo para ti. Busca una calle ancha o un espacio abierto y baja ya, con la F."),
                                    tr("{torre}: emergencia recibida, {motivo}. No tienes campo cerca: posa el aparato en el primer espacio abierto que encuentres.")],
    "frases_emergencia_tierra": [tr("{torre}: recibido, {motivo}. Estás en tierra: apaga el motor y baja del aparato. Que lo revisen antes de volver a volar.")],
    "frases_en_vano": [tr("Aquí {torre}: no veo ninguna emergencia. Esta frecuencia es para cosas serias: no la uses en vano."),
                       tr("{torre}: tu aparato está bien y vuela bien. Deja libre la frecuencia de emergencia, por favor."),
                       tr("{torre}: ¿emergencia? Aquí no consta nada. Si vuelves a usar la frecuencia en vano, te abrimos un expediente.")],
    "motivo_sin_motor": [tr("motor parado")],
    "motivo_averia": [tr("motor averiado")],
    "motivo_combustible": [tr("poco combustible")],
    "motivo_dano": [tr("aparato dañado")],
    "frases_posicion": [tr("Aquí {torre}: te tengo sobre {lugar}. Rumbo {rumbo}, {altura}."),
                        tr("{torre}: estás en {lugar}. Llevas rumbo {rumbo}, {altura}.")],
    "frases_posicion_campo": [tr("{campo} te queda a {distancia}, rumbo {rumbo}.")],
}, cero=("trafico_pct",))

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def opciones(lista_p):
    """La opción, en Movimiento y conducción (menus_opciones.py)."""
    return [lista_p("torre_h", tr("La H en las aeronaves"),
                    {"torre": tr("hablar con la torre"), "claxon": tr("el claxon, como antes")},
                    tr("Lo que hace la H pilotando un helicóptero o una avioneta. Con «hablar con la torre», que es lo de serie, abre la radio con la "
                       "torre de control: pides permiso para despegar, con el viento y por dónde salir, o te piden esperar si hay tráfico; permiso para "
                       "aterrizar, con el campo más cercano, su rumbo y su distancia, que se marca en el GPS; el parte del tiempo; declarar una emergencia "
                       "si el aparato tiene una avería, poco combustible o daños, y la torre te guía al campo más cercano; y dónde estás. Con «el claxon, "
                       "como antes», la H toca el claxon también en el aire. En coche y en barco la H es siempre el claxon. Cámbialo con las flechas "
                       "izquierda y derecha."))]


def viento_txt(kmh, de):
    if kmh < 4:
        return tr("en calma")
    return tr("de {kmh} kilómetros por hora del {cardinal}").format(kmh=int(round(kmh)), cardinal=M.cardinal(de))


def distancia_txt(d):
    return M.metros(d) if d < 1000 else tr("{km} kilómetros").format(km=V.km_txt(d / 1000.0))


@registrar
class Torre(Subsistema):
    nombre = "torre"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        self.espera = None               # el despegue en espera por tráfico: {"t": segundos que faltan, "campo": id}
        self.ultima = ""                 # lo último que dijo la torre, para repetirlo
        self._cierre = None              # segundos hasta los pitidos de cierre de la radio
        self._respondida = False

    # ------------------------------------------------------------------ la tecla
    def tecla_h(self, v):
        """La H al volante (conduccion.tecla_coche). En una aeronave, con la opción de serie, abre la radio con la torre y
        devuelve True; en lo demás devuelve False y la H es el claxon."""
        if v is None or not v.modelo.get("vuela") or self.p.cfg["torre_h"] != "torre":
            return False
        self.abrir()
        return True

    def abrir(self):
        p = self.p
        app = p.app
        self._respondida = False
        p.son("emisora", cat="interfaz", vol=0.5)

        def resp(f):
            def g():
                self._respondida = True
                app.cerrar(m)
                f()
            return g

        ops = [Opcion(tr("Pedir permiso para despegar"), resp(self.despegue), callado=True,
                      ayuda=tr("En tierra en un helipuerto, un aeropuerto o un aeródromo, la torre te autoriza, con el viento y por dónde salir, o te pide "
                               "esperar unos segundos si hay tráfico y te avisa cuando puedes. Fuera de un campo, despegas bajo tu responsabilidad.")),
               Opcion(tr("Pedir permiso para aterrizar"), resp(self.aterrizaje), callado=True,
                      ayuda=tr("La torre te dice el campo más cercano de la localidad donde puede posarse tu aparato, a qué distancia y con qué rumbo, y el "
                               "viento. Te lo marca en el GPS. Encima del campo, frena y pulsa la F.")),
               Opcion(tr("Pedir el parte del tiempo"), resp(self.parte), callado=True,
                      ayuda=tr("El cielo, el viento, la lluvia, la niebla y si es de día o de noche.")),
               Opcion(tr("Declarar emergencia"), resp(self.emergencia), callado=True,
                      ayuda=tr("Con el motor parado o averiado, poco combustible o el aparato dañado, la torre despeja la pista del campo más cercano y te "
                               "lo marca en el GPS. Si no hay emergencia, te llaman la atención por usar la frecuencia en vano.")),
               Opcion(tr("Dónde estoy"), resp(self.posicion), callado=True,
                      ayuda=tr("Sobre qué estás, tu rumbo, tu altura y a qué distancia y con qué rumbo queda el campo más cercano."))]
        if self.ultima:
            ops.append(Opcion(tr("Repetir lo último que dijo la torre"), resp(lambda: self.responder(self.ultima)), callado=True,
                              ayuda=tr("La torre te lo vuelve a decir.")))
        ops.append(Opcion(tr("Cerrar la radio"), lambda: app.cerrar(m), ayuda=tr("Cierra la radio sin decir nada. También con Escape.")))
        m = Menu(app, tr("Radio con la torre. {torre} a la escucha").format(torre=self.quien()), ops, al_cerrar=self._al_cerrar_menu)
        app.abrir(m)

    def _al_cerrar_menu(self):
        if not self._respondida:
            self._cerrar_radio()

    def _cerrar_radio(self):
        self._cierre = None
        self.p.son("emisora", cat="interfaz", vol=0.4, tono=0.75)

    def responder(self, texto):
        """La torre habla: la estática, la frase y, al acabar de decirla, los pitidos de cierre."""
        self.ultima = texto
        self.p.son("radio_cambio", cat="interfaz", vol=0.45)
        self.p.decir(texto, True)
        self._cierre = max(1.5, min(10.0, len(texto) / max(1.0, AJ("letras_seg"))))

    # ------------------------------------------------------------------ dónde y quién
    def _veh(self):
        v = self.j.veh
        return v if v is not None and v.modelo.get("vuela") else None

    def _campos(self, v=None):
        """Los campos de esta localidad, del más cercano al más lejano; con v, solo donde puede posarse ese aparato."""
        p = self.p
        x, y = (v.x, v.y) if v is not None else p.pos()
        pista = v is not None and V.aeronave(v.modelo)["pista"]
        campos = [l for l in p.mundo.lugares.values() if l.tipo in V.CAMPOS and (not pista or l.tipo == "aeropuerto")]
        return sorted(campos, key=lambda l: math.hypot(l.x - x, l.y - y))

    def quien(self, campo=None):
        """Quién contesta: el campo que se le dice, o el más cercano de la localidad, o el control de la localidad."""
        if campo is None:
            cs = self._campos()
            campo = cs[0] if cs else None
        return campo.nombre if campo is not None else tr("Control de {localidad}").format(localidad=self.p.mundo.nombre)

    def viento(self):
        """El viento de esta hora en esta localidad: igual en cada consulta de la misma hora, con más si llueve o hay levante."""
        p = self.p
        rng = random.Random(f"{p.mundo.id}|{int(p.dia)}|{int(p.reloj // 60)}")
        kmh = rng.uniform(0, V.AJ("viento_max")) * (V.AJ("viento_lluvia") / 100.0 if p.lluvia else 1.0) * p.cl_viento()
        return kmh, rng.uniform(0, 360)

    def salida(self, campo, kmh, de):
        """Por dónde salir: contra el viento, por la pista que mira hacia él, o hacia donde quieras si está en calma."""
        if kmh < 4:
            return tr("donde prefieras: no hay viento")
        if campo.tipo == "aeropuerto":
            pista = int(round(de / 10.0)) % 36 or 36
            return tr("la pista {n}, hacia el {cardinal}").format(n=f"{pista:02d}", cardinal=M.cardinal(de))
        return tr("contra el viento, hacia el {cardinal}").format(cardinal=M.cardinal(de))

    # ------------------------------------------------------------------ lo que se pide
    def despegue(self):
        p, v = self.p, self._veh()
        if v is None:
            return
        if p.en_el_aire(v):
            return self.responder(AJ.frase("frases_ya_en_aire", torre=self.quien()))
        cs = [l for l in self._campos() if math.hypot(l.x - v.x, l.y - v.y) <= AJ("radio_campo")]
        if not cs:
            return self.responder(AJ.frase("frases_fuera_zona", torre=self.quien()))
        campo = cs[0]
        if V.aeronave(v.modelo)["pista"] and campo.tipo != "aeropuerto":
            return self.responder(AJ.frase("frases_sin_pista", torre=campo.nombre))
        if self.espera and self.espera["campo"] == campo.id:
            return self.responder(AJ.frase("frases_sigue_esperando", torre=campo.nombre, seg=max(1, int(math.ceil(self.espera["t"])))))
        if _AZAR.random() * 100 < AJ("trafico_pct"):
            seg = int(round(_AZAR.uniform(*sorted((AJ("espera_min"), AJ("espera_max"))))))
            self.espera = {"t": float(seg), "campo": campo.id}
            return self.responder(AJ.frase("frases_espera", torre=campo.nombre, seg=seg))
        self.autorizar(campo, "frases_despegue")

    def autorizar(self, campo, clave):
        kmh, de = self.viento()
        self.espera = None
        self.responder(AJ.frase(clave, torre=campo.nombre, viento=viento_txt(kmh, de), salida=self.salida(campo, kmh, de)))

    def aterrizaje(self):
        p, v = self.p, self._veh()
        if v is None:
            return
        if not p.en_el_aire(v):
            return self.responder(AJ.frase("frases_aterrizaje_en_tierra", torre=self.quien()))
        cs = self._campos(v)
        if not cs:
            return self.responder(AJ.frase("frases_sin_campo", torre=self.quien(), localidad=p.mundo.nombre))
        campo = cs[0]
        kmh, de = self.viento()
        d = math.hypot(campo.x - v.x, campo.y - v.y)
        p.gps_a_lugar(campo, callar=True)
        self.responder(AJ.frase("frases_aterrizaje", torre=campo.nombre, campo=campo.nombre, distancia=distancia_txt(d),
                                rumbo=V.rumbo_txt(M.rumbo_a(campo.x - v.x, campo.y - v.y)), viento=viento_txt(kmh, de)))

    def parte(self):
        p = self.p
        t = p.cl_tiempo()
        cielo = t["cielo"] if t is not None and t["cielo"] else (tr("Llueve.") if p.lluvia else AJ_CLIMA.frase("cielo_despejado"))
        luz = [AJ.frase("parte_noche" if p.es_noche() else "parte_dia")]
        if p.cl_es("niebla"):
            luz.append(AJ.frase("parte_niebla"))
        if p.lluvia:
            luz.append(AJ.frase("parte_lluvia"))
        kmh, de = self.viento()
        self.responder(AJ.frase("frases_parte", torre=self.quien(), cielo=cielo, viento=viento_txt(kmh, de), luz=" ".join(x for x in luz if x)).strip())

    def motivo(self, v):
        """Por qué es una emergencia, o cadena vacía si el aparato está bien."""
        p = self.p
        if getattr(v, "fase", "") == "sin_motor":
            return AJ.frase("motivo_sin_motor")
        if getattr(v, "motor_roto", False) or getattr(v, "motor_aviso", False):
            return AJ.frase("motivo_averia")
        if p.vuelo_con_combustible() and float(getattr(v, "queroseno", 100.0) or 0.0) <= V.AJ("reserva"):
            return AJ.frase("motivo_combustible")
        if v.salud_max > 0 and v.salud * 100.0 / v.salud_max <= AJ("dano_pct"):
            return AJ.frase("motivo_dano")
        return ""

    def emergencia(self):
        p, v = self.p, self._veh()
        if v is None:
            return
        if p.vuelo_real():
            p.vuelo_prep(v)
        motivo = self.motivo(v)
        if not motivo:
            p.son("error", cat="interfaz")
            return self.responder(AJ.frase("frases_en_vano", torre=self.quien()))
        p.son("alarma_cabina", cat="interfaz", vol=0.5)
        if not p.en_el_aire(v):
            return self.responder(AJ.frase("frases_emergencia_tierra", torre=self.quien(), motivo=motivo))
        cs = self._campos(v)
        if not cs:
            return self.responder(AJ.frase("frases_emergencia_sin_campo", torre=self.quien(), motivo=motivo, localidad=p.mundo.nombre))
        campo = cs[0]
        d = math.hypot(campo.x - v.x, campo.y - v.y)
        p.gps_a_lugar(campo, callar=True)
        self.responder(AJ.frase("frases_emergencia", torre=campo.nombre, campo=campo.nombre, motivo=motivo, distancia=distancia_txt(d),
                                rumbo=V.rumbo_txt(M.rumbo_a(campo.x - v.x, campo.y - v.y))))

    def posicion(self):
        p, v = self.p, self._veh()
        if v is None:
            return
        if not p.vuelo_real():
            altura = tr("a la altura de siempre")
        elif not p.en_el_aire(v):
            altura = tr("en tierra")
        else:
            altura = tr("a {m} metros").format(m=int(round(float(getattr(v, "alt", 0.0)))))
        texto = AJ.frase("frases_posicion", torre=self.quien(), lugar=p.mundo.describir(v.x, v.y), rumbo=V.rumbo_txt(getattr(v, "rumbo", 0.0)), altura=altura)
        cs = self._campos(v)
        if cs:
            c = cs[0]
            texto += " " + AJ.frase("frases_posicion_campo", campo=c.nombre, distancia=distancia_txt(math.hypot(c.x - v.x, c.y - v.y)),
                                    rumbo=V.rumbo_txt(M.rumbo_a(c.x - v.x, c.y - v.y)))
        self.responder(texto)

    # ------------------------------------------------------------------ el reloj
    def _al_tiempo(self, minutos=0, dt=0.0):
        if self._cierre is not None:
            self._cierre -= dt
            if self._cierre <= 0:
                self._cerrar_radio()
        e = self.espera
        if not e:
            return
        e["t"] -= dt
        if e["t"] > 0:
            return
        self.espera = None
        v = self._veh()
        campo = self.p.lug(e["campo"])
        if v is None or campo is None or campo.mapa != self.p.mundo.id or self.p.en_el_aire(v) or math.hypot(campo.x - v.x, campo.y - v.y) > AJ("radio_campo"):
            return                                               # ya no esperas allí: la torre no te llama
        self.p.son("emisora", cat="interfaz", vol=0.5)
        self.autorizar(campo, "frases_tras_espera")
