"""Ajustes numéricos del vehículo propio: pasos, entrada exacta y extremos."""
import math

from .i18n import tr
from .menus import Opcion, EntradaTexto
from . import sistemas, vehiculo_ajustado

CAMPOS = {
    'vel_max': (5.0, 5.0, 200.0),
    'acel': (.5, .5, 60.0),
    'freno': (1.0, 1.0, 80.0),
    'salud': (50.0, 50.0, 5000.0),
}


def valor(v, clave):
    return float(v.modelo[clave])


def poner(v, clave, numero):
    _, lo, hi = CAMPOS[clave]
    numero = float(numero)
    if not math.isfinite(numero) or not lo <= numero <= hi:
        raise ValueError('range')
    numero = round(numero, 2)
    vehiculo_ajustado.aplicar(v, dict(vehiculo_ajustado.ajuste(v), **{clave: numero}))
    if hasattr(v, '_truco_modelo') and isinstance(v._truco_modelo, dict):
        v._truco_modelo = dict(v._truco_modelo, **{clave: numero})
    if clave == 'salud':
        v.salud_max = numero * sistemas.factor_blindaje(v)
        v.salud = min(v.salud_max, max(float(v.salud), 1.0))
    v._tr_ajustes = vehiculo_ajustado.ajuste(v)


def maximos(modelo):
    """Nunca rebajar un modelo especial que ya supere el límite del regulador."""
    return {k: tope for k, (_, _, tope) in CAMPOS.items() if float(modelo.get(k, 0)) <= tope}


def al_maximo(v):
    modelo = getattr(v, "_truco_modelo", None) or v.modelo
    antes = vehiculo_ajustado.ajuste(v)
    for k, tope in maximos(modelo).items():
        if antes.get(k) != tope:
            poner(v, k, tope)
    return antes != vehiculo_ajustado.ajuste(v)


def guardar(v, ficha):
    datos = vehiculo_ajustado.ajuste(v)
    if datos:
        ficha['ajustes_truco'] = dict(datos)
        ficha['ajuste'] = dict(datos)
    return ficha


def cargar(v, ficha):
    datos = vehiculo_ajustado.limpio(ficha.get('ajuste'))
    if not datos:
        datos = vehiculo_ajustado.limpio(ficha.get('ajustes_truco'))
    for clave, n in datos.items():
        poner(v, clave, n)


def registrar(p, v):
    """Un préstamo, un vehículo de misión y el de otra persona del núcleo siguen siendo suyos."""
    if (p.es_mio(v) or getattr(v, "alquilado", False) or p.sis.rutinas_vehiculos.protegido(v)
            or getattr(v, "tag", None) or getattr(v, "cliente_taller", False)):
        return False
    return p.hacer_mio(v, callar=True)


def abrir(p, v):
    from .menus_trucos import _lista
    from . import trucos as T
    app = p.app
    nombres = {'vel_max': tr('Velocidad máxima, en metros por segundo'), 'acel': tr('Aceleración'),
               'freno': tr('Frenada'), 'salud': tr('Resistencia')}
    pasos = p.tru().setdefault('ajustes_pasos', {})

    def disponible():
        return v is p.j.veh and not v.muerto and not p.trucos_motivo(T.POR_ID['ajustar_vehiculo'])

    def paso(clave):
        base, lo, hi = CAMPOS[clave]
        try:
            n = float(pasos.get(clave, base))
        except (TypeError, ValueError, OverflowError):
            n = base
        return n if math.isfinite(n) and .01 <= n <= hi-lo else base

    def aplicar(clave, n):
        if not disponible():
            app.son('error')
            return
        poner(v, clave, n)
        nuevo = registrar(p, v)
        p.trucos_usar()
        aviso = tr("{nombre} queda a tu nombre: se guarda así y lo tienes en Mis vehículos.").format(nombre=v.nombre) if nuevo else ""
        app.decir(('{n}: {v:g} '.format(n=nombres[clave], v=valor(v, clave)) + aviso).strip(), True)

    def ajustar(clave, d):
        _, lo, hi = CAMPOS[clave]
        aplicar(clave, max(lo, min(hi, valor(v, clave) + paso(clave)*d)))

    def editar(clave, incremento=False):
        _, lo, hi = CAMPOS[clave]
        if incremento:
            lo, hi = .01, hi-lo
        titulo = tr('Escribe el incremento de {nombre}').format(nombre=nombres[clave]) if incremento else nombres[clave]
        ayuda = tr('Escribe un número entre {minimo} y {maximo}. Admite punto o coma decimal. Escape cancela.').format(minimo=lo, maximo=hi)
        def aceptar(texto):
            if not disponible():
                app.son('error')
                return
            try:
                n = float(texto.strip().replace(',', '.'))
                if not math.isfinite(n) or not lo <= n <= hi:
                    raise ValueError('range')
            except (TypeError, ValueError, OverflowError):
                app.son('error')
                app.decir(ayuda, True)
                return
            if incremento:
                pasos[clave] = round(n, 2)
                app.decir(tr('Incremento: {n}').format(n=pasos[clave]), True)
            else:
                aplicar(clave, n)
        app.abrir(EntradaTexto(app, titulo, aceptar, inicial=f'{paso(clave) if incremento else valor(v,clave):g}',
                              maximo=24, ayuda=ayuda))

    def detalle(clave):
        base, lo, hi = CAMPOS[clave]
        def cambiar_paso(d=1):
            valores = sorted({min(hi-lo, base*n) for n in (1, 5, 10, 50)})
            actual = paso(clave)
            indice = valores.index(actual) if actual in valores else -1
            pasos[clave] = valores[(indice + (1 if d >= 0 else -1)) % len(valores)]
            app.decir(tr('Incremento: {n}').format(n=pasos[clave]), True)
        _lista(p, nombres[clave], [
            Opcion(lambda: tr('Valor: {n}. Intro para escribirlo').format(n=valor(v,clave)), lambda: editar(clave), ajuste=lambda d: ajustar(clave,d),
                   ayuda=tr('Flechas: ajustar con el incremento elegido. Intro: escribir el valor exacto.')),
            Opcion(lambda: tr('Incremento de las flechas: {n}').format(n=paso(clave)), cambiar_paso, ajuste=cambiar_paso,
                   ayuda=tr('Elige pasos normales o cinco, diez o cincuenta veces mayores.')),
            Opcion(tr('Escribir un incremento personalizado'), lambda: editar(clave,True),
                   ayuda=tr('Escribe cuánto cambia este ajuste con cada pulsación de las flechas.')),
            Opcion(tr('Mínimo: {n}').format(n=lo), lambda: aplicar(clave,lo),
                   ayuda=tr('Pone este ajuste en su valor mínimo permitido.')),
            Opcion(tr('Máximo: {n}').format(n=hi), lambda: aplicar(clave,hi),
                   ayuda=tr('Pone este ajuste en su valor máximo permitido.')),
        ])
    return _lista(p, tr('Ajustar {nombre}').format(nombre=v.nombre), [
        Opcion(lambda c=c: '{n}: {v:g}'.format(n=nombres[c],v=valor(v,c)), lambda c=c: detalle(c),
               ajuste=lambda d,c=c: ajustar(c,d),
               ayuda=tr('Flechas: ajustar. Intro: escribir el valor, cambiar el incremento o poner el mínimo o máximo. Solo cambia este vehículo.'))
        for c in CAMPOS])
