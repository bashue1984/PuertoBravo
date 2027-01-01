"""Familias de transporte de Puerto Bravo, solo para partidas sin conexión."""
import re

from . import equitacion, modelos_viajeros, nave_alienigena
from .i18n import es


def _modelo(ident, nombre, descripcion, motor, tono, velocidad, aceleracion, freno, salud,
            deposito, precio, referencia, **opciones):
    return dict(id=ident, nombre=nombre, desc=descripcion, motor=motor, tono=tono,
                vel_max=velocidad, acel=aceleracion, freno=freno, salud=salud,
                deposito=deposito, precio=precio, valor_real_euros=referencia,
                valor=0 if opciones.get("barco") or opciones.get("vuela") else precio // 6,
                solo_sin_conexion=True, **opciones)


SERIE = (
    _modelo("fl_chispa", es("Moto de reparto Chispa"),
            es("Sale deprisa de las esquinas y frena en poco sitio. J inicia el reparto de paquetes."),
            "motor_moto", 1.18, 32, 13, 18, 72, 14, 5100, 9600, trabajo="paqueteria"),
    _modelo("fl_alba", es("Taxi panorámico Alba"),
            es("Taxi de techo alto y marcha suave. J permite recoger pasajeros."),
            "motor_coche", .86, 30, 7.4, 15, 146, 62, 8800, 38200, trabajo="taxi"),
    _modelo("fl_noria", es("Microbús Noria"),
            es("Ágil en los recorridos urbanos. J comienza una línea de autobús."),
            "motor_furgoneta", .88, 24, 6.2, 12, 196, 94, 17600, 84000, trabajo="autobus"),
    _modelo("fl_cumbre", es("Camión de montaña Cumbre"),
            es("Tiene una gran reserva de combustible para viajes largos. J abre los portes entre localidades."),
            "motor_camion", .81, 20, 4.1, 10, 325, 270, 33500, 136000, trabajo="camion", claxon="claxon_camion"),
    _modelo("fl_rueda", es("Grúa de plataforma Rueda"),
            es("Vehículo de asistencia pesado con buena frenada. J inicia el servicio de grúa."),
            "motor_camion", 1.11, 21, 4.8, 13, 280, 164, 28900, 118000, trabajo="grua", claxon="claxon_camion"),
    _modelo("fl_timon", es("Furgón sanitario Timón"),
            es("Transporta pacientes por carretera. Pulsa J para trabajar de ambulancia."),
            "motor_furgoneta", 1.08, 31, 8, 16, 190, 85, 25100, 145000,
            trabajo="ambulancia", sirena="sirena_ambulancia"),
    _modelo("fl_verbena", es("Tanque de desfile Verbena"),
            es("Carroza de orugas para las fiestas del puerto. Mantiene el paso en hierba y arena. J inicia los portes."),
            "motor_tractor", .86, 15, 3.8, 11, 360, 160, 52500, 189000,
            campo=True, todoterreno=True, orugas=True, trabajo="camion", claxon="claxon_trompeta"),
    _modelo("fl_topadora", es("Topadora Roca"),
            es("Cuchilla y orugas. Carga 30 unidades. Duplica el ritmo al preparar el terreno de tu obra. Selecciona los puños y pulsa Control para usar la bola de demolición con cadena."),
            "motor_tractor", .74, 8, 2.6, 8, 415, 270, 41500, 168000, claxon="claxon_camion",
            campo=True, todoterreno=True, orugas=True, carga_obra=30, alquiler_obra=120,
            fases_obra=("terreno",), sonido_obra="motor_tractor"),
    _modelo("fl_excavadora", es("Excavadora Zanja"),
            es("Brazo hidráulico y cazo. Carga 45 unidades. Duplica el ritmo en cimientos e instalaciones. Selecciona los puños y pulsa Control para usar el cazo hidráulico."),
            "motor_tractor", .97, 7, 2.2, 9, 385, 235, 54000, 214000, claxon="claxon_camion",
            campo=True, todoterreno=True, orugas=True, carga_obra=45, alquiler_obra=160,
            fases_obra=("cimientos", "instalaciones"), sonido_obra="palada_mineral"),
    _modelo("fl_grua_obra", es("Grúa móvil Puntal"),
            es("Grúa de obra con pluma telescópica. Carga 80 unidades. Duplica el ritmo al levantar la estructura, las paredes y el tejado. Selecciona los puños y pulsa Control para usar el gancho de la grúa."),
            "motor_camion", .68, 14, 2.9, 10, 445, 340, 82000, 396000, claxon="claxon_camion",
            carga_obra=80, alquiler_obra=240, fases_obra=("estructura", "cerramientos"), sonido_obra="camion_descarga"),
    _modelo("fl_cargadora", es("Cargadora telescópica Faro"),
            es("Horquillas y brazo extensible. Carga 60 unidades. Duplica el ritmo en los acabados de tu obra. Selecciona los puños y pulsa Control para usar la horquilla telescópica."),
            "motor_tractor", .89, 11, 3.2, 9, 330, 190, 63000, 139000, claxon="claxon_camion",
            campo=True, todoterreno=True, carga_obra=60, alquiler_obra=190,
            fases_obra=("acabados",), sonido_obra="camion_descarga"),
    _modelo("fl_segar", es("Tractor cortacésped Prado"),
            es("Dos cuchillas de gasolina y cesto trasero para segar las zonas de hierba."),
            "motor_tractor", 0.89, 8, 2.5, 8, 123, 18, 3300, 4700,
            equipo_limpieza="urb_segar_gasolina", campo=True, todoterreno=True),
    _modelo("fl_giro_cero", es("Cortacésped eléctrico de giro cero Trebolar"),
            es("Los motores independientes mueven las ruedas y el plato de corte a batería."),
            "motor_coche_electrico", 1.24, 7, 3.6, 10, 112, 12, 4800, 7800,
            equipo_limpieza="urb_segar_bateria", electrico=True, campo=True, todoterreno=True, giro_cero=True),
    _modelo("fl_soplador", es("Soplador de hojas autopropulsado Vendaval"),
            es("Plataforma de pie con turbina de gasolina para reunir hojas en grandes extensiones."),
            "motor_tractor", 1.23, 7, 2.4, 8, 98, 14, 3650, 11500,
            equipo_limpieza="urb_soplador_gasolina", campo=True, todoterreno=True),
    _modelo("fl_turbina", es("Soplador de hojas eléctrico Poniente"),
            es("Turbina frontal alimentada por batería para despejar caminos."),
            "motor_coche_electrico", 1.3, 6, 2.5, 8, 106, 14, 4800, 14800,
            equipo_limpieza="urb_soplador_bateria", electrico=True, campo=True, todoterreno=True),
    _modelo("fl_aspirador", es("Aspirador de hojas con manguera Remolino"),
            es("La manguera recoge las hojas de las cunetas y la trituradora reduce su volumen."),
            "motor_furgoneta", 0.85, 15, 3.8, 12, 210, 75, 19000, 69400,
            equipo_limpieza="urb_aspirador_jardin", campo=True, todoterreno=True),
    _modelo("fl_aspirador_rodillos", es("Aspiradora eléctrica de rodillos con asiento Brisa"),
            es("Dos rodillos levantan el polvo de los suelos grandes y lo conducen a la tolva."),
            "motor_coche_electrico", 1.18, 5, 1.9, 7, 98, 8, 3750, 9550,
            equipo_limpieza="urb_aspirador_rodillo", electrico=True),
    _modelo("fl_pulidora", es("Pulidora de suelos con asiento Reflejo"),
            es("Un disco giratorio de alta velocidad abrillanta el suelo en cada pasada."),
            "motor_coche_electrico", 1.16, 4, 1.9, 6, 90, 7, 2850, 8100,
            equipo_limpieza="urb_pulidora_mano", electrico=True),
    _modelo("fl_fregadora", es("Fregadora eléctrica con asiento Espuma"),
            es("Los cepillos giratorios a contrarrotación pulen el suelo y la rasqueta recoge el agua sucia."),
            "motor_coche_electrico", 1.04, 5, 2.1, 7, 105, 10, 4100, 11500,
            equipo_limpieza="urb_pulidora_doble", electrico=True),
    _modelo("fl_mini_barredora", es("Barredora compacta eléctrica Acera"),
            es("Dos cepillos laterales barren las aceras y la boca de aspiración recoge el polvo."),
            "motor_coche_electrico", 0.93, 10, 2.7, 9, 148, 29, 14200, 68200,
            equipo_limpieza="urb_barredora_bateria", electrico=True),
    _modelo("fl_barredora", es("Camión barredora de calles Ronda"),
            es("Una barra de riego, un cepillo cilíndrico y dos discos laterales barren la calzada."),
            "motor_camion", 1.03, 17, 3.8, 11, 300, 140, 25000, 179000,
            equipo_limpieza="urb_barredora_bateria", claxon="claxon_camion"),
    _modelo("fl_basura", es("Camión de basura con compactador Carga"),
            es("El elevador trasero vacía los cubos y una prensa compacta las bolsas."),
            "motor_camion", 0.86, 19, 3.3, 10, 350, 195, 29800, 217000,
            equipo_limpieza="urb_carro", claxon="claxon_camion"),
    _modelo("fl_cisterna", es("Camión de alcantarillado Sumidero"),
            es("Desatasca con un chorro a presión y aspira los lodos a la cisterna."),
            "motor_camion", 0.72, 18, 3.5, 11, 340, 184, 31800, 260000,
            equipo_limpieza="urb_desatascador", claxon="claxon_camion"),
    _modelo("fl_estela", es("Lancha correo Estela"),
            es("Una lancha ligera para encargos urgentes. J acepta repartos en el mar."),
            "motor_lancha", 1.19, 26, 7.2, 8, 94, 86, 9700, 44000, barco=True, trabajo="mensajeria"),
    _modelo("fl_junco", es("Gabarra Junco"),
            es("Transporta carga pesada. Tarda en parar y resiste bien los golpes. J inicia los repartos marítimos."),
            "motor_barco", .76, 12, 2.4, 3.6, 365, 385, 24300, 249000, barco=True, trabajo="mensajeria"),
    _modelo("fl_ria", es("Crucero costero Ría"),
            es("Embarcación de recreo de dos cascos, con buena autonomía para explorar la costa."),
            "motor_barco", 1.09, 20, 4.5, 6, 235, 240, 51400, 490000, barco=True),
    _modelo("fl_titanic", "RMS Titanic",
            es("Trasatlántico histórico. Recorre los camarotes y responde a la alerta de hielo con L."),
            "motor_barco", .61, 13, 1.2, 2.7, 1300, 1850, 410000, 170000000, barco=True),
    _modelo("fl_olympic", "RMS Olympic",
            es("Trasatlántico histórico con piscina y restaurante. Necesita espacio para frenar."),
            "motor_barco", .65, 14, 1.4, 2.9, 1370, 1920, 395000, 155000000, barco=True),
    _modelo("fl_concorde", "Concorde",
            es("Avión supersónico histórico. Requiere pista y responde rápido al acelerador."),
            "motor_avioneta", 1.3, 174, 14, 12, 196, 780, 465000, 78000000, vuela=True),
    _modelo("fl_comet", "De Havilland Comet",
            es("Reactor de pasajeros histórico con cabina y servicio a bordo."),
            "motor_avioneta", .95, 104, 10, 9, 212, 810, 226000, 4300000, vuela=True),
    _modelo("fl_mirlo", es("Helicóptero Mirlo"),
            es("Helicóptero civil que asciende deprisa y puede usar helipuertos. También lo emplea la prensa."),
            "motor_helicoptero", .91, 52, 8.5, 11, 170, 340, 145000, 880000, vuela=True),
    _modelo("fl_nacar", es("Avión regional Nácar"),
            es("Avión de pasajeros de largo alcance. Usa una pista para los vuelos de línea."),
            "motor_avioneta", .83, 83, 9.4, 8, 196, 690, 189000, 1980000, vuela=True),
    _modelo("fl_azahar", es("Carguero aéreo Azahar"),
            es("Avión de carga robusto. Su aceleración es lenta y necesita pista en los vuelos comerciales."),
            "motor_avioneta", .72, 62, 6.1, 7, 260, 820, 211000, 2560000, vuela=True),
)

VUELO = {
    "fl_concorde": dict(crucero=620, alt_crucero=2680, techo=3600, autonomia=1060, ascenso=25, pista=True),
    "fl_comet": dict(crucero=360, alt_crucero=2080, techo=3200, autonomia=920, ascenso=19, pista=True),
    "fl_mirlo": dict(crucero=190, alt_crucero=560, techo=1190, autonomia=315, ascenso=15, pista=False),
    "fl_nacar": dict(crucero=305, alt_crucero=1840, techo=3000, autonomia=890, ascenso=17, pista=True),
    "fl_azahar": dict(crucero=225, alt_crucero=1520, techo=2550, autonomia=710, ascenso=11, pista=True),
}
# Las familias respetan el tipo de tráfico de cada barrio. Ninguna aeronave circula por la calle.
REFERENCIAS = {"moto": "fl_chispa", "taxi": "fl_alba", "autobus": "fl_noria",
               "camion": "fl_cumbre", "grua": "fl_rueda", "furgoneta": "fl_timon",
               "lancha": "fl_estela", "pesquero": "fl_junco", "yate": "fl_ria"}
OBRA = tuple(m["id"] for m in SERIE if m.get("alquiler_obra"))
CLASES = ("tierra", "agua", "aire")
TIPOS = {m["id"]: "aire" if m.get("vuela") else "agua" if m.get("barco") else "tierra" for m in SERIE}
SLUG = re.compile(r"[a-z0-9_]{1,32}")


def _anadir(d, mo, familia):
    ident = mo["id"]
    d["vehiculos"].append(mo)
    fuera = d.setdefault("solo_sin_conexion", {}).setdefault("vehiculos", [])
    if ident not in fuera:
        fuera.append(ident)
    if familia in VUELO:
        naves = d.setdefault("aeronaves", [])
        if not any(isinstance(a, dict) and a.get("id") == ident for a in naves):
            naves.append(dict(VUELO[familia], id=ident))


def instalar(d):
    """Las claves que pertenezcan a un mod no se pisan."""
    existentes = {m["id"] for m in d.setdefault("vehiculos", []) if isinstance(m, dict) and m.get("id")}
    for m in SERIE:
        if m["id"] not in existentes:
            _anadir(d, dict(m, familia_local=m["id"]), m["id"])


def instalar_variantes(d, filas):
    """Nombres agrupados por medio. La familia la elige el jugador en la tienda."""
    cuentas = dict.fromkeys((*CLASES, "fijo"), 0)
    nombres = d.setdefault("nombres_flota_local", {})
    modelos = {m["id"]: m for m in d.get("vehiculos", ()) if isinstance(m, dict) and m.get("id")}
    fuera = d.setdefault("solo_sin_conexion", {}).setdefault("vehiculos", [])
    marcados = set(fuera)
    for fila in filas or ():
        if (not isinstance(fila, (tuple, list)) or len(fila) != 3
                or not all(isinstance(s, str) for s in fila)):
            continue
        slug, nombre, clase = fila
        nombre = nombre.strip()
        if (clase not in CLASES or not SLUG.fullmatch(slug) or not 1 <= len(nombre) <= 104
                or not nombre.isprintable() or any(c in nombre for c in "{}[]<>")):
            continue
        grupo = nombres.setdefault(clase, {})
        if slug in grupo:
            continue
        grupo[slug] = nombre
        cuentas[clase] += 1
        for familia, medio in TIPOS.items():
            if medio != clase or modelos.get(familia, {}).get("familia_local") != familia:
                continue
            ident = familia + "__" + slug
            if ident not in marcados and ident not in modelos:
                fuera.append(ident)
                marcados.add(ident)
    return cuentas


class Catalogo(dict):
    """La partida conserva la pareja familia__nombre, incluso para compras anteriores."""

    def __init__(self, modelos=(), *, nombres=None, viajeros=None):
        super().__init__(modelos)
        self.nombres = nombres or {}
        self._naves = modelos_viajeros.modelos(viajeros)

    def catalogo_completo(self):
        """Incluye modelos ocultos del comercio sin añadirlos al tráfico o a la red."""
        for ident in dict.fromkeys((*self, *self._naves, *equitacion.MONTURAS, *nave_alienigena.FLOTA)):
            mo = self.get(ident)
            if mo and mo.get("id") == ident:
                yield mo

    def etiquetas(self, familia):
        """Las etiquetas son ligeras. Solo se crea el modelo al elegirlo o restaurarlo."""
        medio = TIPOS.get(familia)
        grupo = self.nombres.get(medio, {})
        disponibles = [(familia + "__" + slug, nombre) for slug, nombre in grupo.items()
                       if not dict.__contains__(self, familia + "__" + slug)]
        return sorted(disponibles, key=lambda x: (x[1].casefold(), x[0]))

    def _respaldo(self, ident):
        # Las naves se restauran por su ID sin añadirlas a tiendas, fábricas o tráfico.
        if ident in self._naves:
            return self._naves[ident]
        if ident in equitacion.MONTURAS:
            self._naves[ident] = equitacion.modelo(ident)
            return self._naves[ident]
        if ident in nave_alienigena.FLOTA:
            self._naves[ident] = nave_alienigena.modelo(ident)
            return self._naves[ident]
        if isinstance(ident, str):
            familia, _, slug = ident.partition("__")
            if familia in TIPOS and SLUG.fullmatch(slug):
                original = super().get(familia)
                if original and original.get("familia_local") == familia:
                    nombre = self.nombres.get(TIPOS[familia], {}).get(slug)
                    if nombre:
                        return dict(original, id=ident, nombre=nombre)
                    return original
        return None

    def __missing__(self, ident):
        modelo = self._respaldo(ident)
        if modelo is None:
            raise KeyError(ident)
        return modelo

    def get(self, ident, defecto=None):
        if super().__contains__(ident):
            return super().__getitem__(ident)
        return self._respaldo(ident) or defecto

    def __contains__(self, ident):
        return super().__contains__(ident) or self._respaldo(ident) is not None


def local(p):
    return (not getattr(p, "en_servidor", False) and getattr(p.app, "enlace", None) is None
            and not p.online_activo() and not p.es_anfitrion())


def trafico(p, ids, medio):
    """Como máximo dos plazas más en la selección. No cambia el número de vehículos."""
    if not local(p) or getattr(p.mundo, "epoca", None) or p.mundo.tipo == "recinto":
        return ids
    disponibles = [k for ref, k in REFERENCIAS.items()
                   if ref in ids and TIPOS[k] == medio and p.modelos.get(k, {}).get("familia_local") == k]
    # Los desfiles salen del depósito del puerto y del polígono en días alternos.
    if (medio == "tierra" and "camion" in ids and "grua" in ids and p.dia % 2
            and p.modelos.get("fl_verbena", {}).get("familia_local") == "fl_verbena"):
        extras = ["fl_verbena"]
        if disponibles:
            extras.append(disponibles[(p.dia // 2) % len(disponibles)])
        return ids + extras
    if medio == "tierra" and "camion" in ids and "grua" in ids:
        maquina = OBRA[(p.dia // 2) % len(OBRA)]
        if p.modelos.get(maquina, {}).get("familia_local") == maquina:
            return ids + [maquina] + disponibles[:1]
    if not disponibles:
        return ids
    inicio = p.dia % len(disponibles)
    return ids + (disponibles[inicio:] + disponibles[:inicio])[:2]


def red(modelo):
    if modelo.get("vuela"):
        return "helicoptero" if modelo.get("motor") == "motor_helicoptero" else "avioneta"
    if modelo.get("barco"):
        return "lancha"
    return {"motor_moto": "moto", "motor_camion": "camion", "motor_tractor": "tractor",
            "motor_furgoneta": "furgoneta"}.get(modelo["motor"], "sedan")
