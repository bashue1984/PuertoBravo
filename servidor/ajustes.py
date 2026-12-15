"""Los ajustes del servidor sin tocar archivos (issue 163). Mixin del servidor.

- La orden «ajustes» (en inglés settings o serversettings), en la consola, en el panel y en el chat con una barra delante:
  sin nada, las secciones; con una sección, sus opciones con su valor; con una opción, su ayuda, sus valores y el actual;
  con una opción y un valor, la cambia, la aplica si se puede en marcha y la guarda en servidor.conf.
- El mensaje «ajustes» del juego, solo para quien administra: «pedir» devuelve la descripción de todas las opciones (con
  los textos en español, para que el juego de cada uno los diga en su idioma) y «aplicar» cambia las que lleva y, con
  «guardar», las escribe en servidor.conf. A quien no administra no se le contesta: solo se apunta en el registro.

Todo sale de la descripción única de opciones.py: una opción nueva aparece sola en la orden y en el panel del juego. Lo
que necesita reiniciar se guarda para el próximo arranque. Cada cambio queda en el registro de administración con
quién, la opción, el valor de antes y el nuevo, con lo secreto oculto. Solo la biblioteca de serie.
"""
import os
import time

from . import idioma, opciones
from .idioma import es, tr

ORDENES_EN_AJUSTES = {"settings": "ajustes", "serversettings": "ajustes"}
AYUDA_AJUSTES = (
    ("ajustes", tr("las opciones del servidor sin tocar archivos: sin nada, las secciones; ajustes y una sección, sus opciones con su valor; ajustes "
                   "y una opción, su ayuda y su valor; ajustes, la opción y el valor la cambia, la aplica si se puede sin reiniciar y la guarda en "
                   "servidor.conf. Para dejar un texto vacío, dos comillas seguidas")),
)
AVISO_SIN_PERMISO = 60.0          # segundos entre dos apuntes del mismo jugador que pide ajustes sin administrar


class AjustesServidor:
    """Mixin del servidor."""

    # ------------------------------------------------------------------ estado
    def _aj(self):
        """Lo cambiado que aún no está en el archivo, y lo que espera a que se reinicie el servidor."""
        if not hasattr(self, "_aj_st"):
            self._aj_st = {"sin_guardar": {}, "reinicio": {}, "avisado": {}}
        return self._aj_st

    def _aj_actual(self, clave):
        """El valor que tiene la opción: el que espera al reinicio si lo hay; si no, el que se usa."""
        st = self._aj()
        o = opciones.POR_CLAVE[clave]
        return st["reinicio"].get(clave, self.cfg.get(clave, o.defecto))

    def _aj_ruta(self):
        return self.ruta_conf or getattr(self, "ruta_destino", None)

    # ------------------------------------------------------------------ cambiar
    def ajustes_cambiar(self, cambios, quien, guardar=False):
        """Cambia opciones. Devuelve un diccionario con lo hecho: «aplicadas» (al momento), «reinicio» (esperan a que se
        reinicie), «errores» ({clave: por qué no}), «avisos» (lo que conviene saber), «guardado» (si se ha escrito el
        archivo) y «no_guardado» (por qué no, si se pidió y no se pudo). Los textos van en español: los usa el juego."""
        st = self._aj()
        validos, errores, avisos = {}, {}, []
        with idioma.espanol():
            for clave, valor in (cambios or {}).items():
                clave = str(clave).strip().lower()
                if clave not in opciones.POR_CLAVE:
                    errores[clave[:40]] = tr("no existe ninguna opción con ese nombre")
                    continue
                v, error = opciones.validar_valor(clave, valor)
                if error:
                    errores[clave] = error
                    continue
                validos[clave] = v
            if validos:                                       # las reglas entre opciones (una contraseña para entrar con clave...)
                actual = {c: self._aj_actual(c) for c in opciones.POR_CLAVE}
                limpio, problemas = opciones.validar(dict(actual, **validos), completar=False)
                for c in validos:
                    validos[c] = limpio.get(c, validos[c])
                avisos += problemas[:6]
        cambiadas = {c: v for c, v in validos.items() if str(v) != str(self._aj_actual(c))}
        al_momento = {c: v for c, v in cambiadas.items() if not opciones.POR_CLAVE[c].reinicio}
        con_reinicio = {c: v for c, v in cambiadas.items() if opciones.POR_CLAVE[c].reinicio}
        antes = {c: self._aj_actual(c) for c in cambiadas}
        if al_momento:
            self.aplicar_config(al_momento)
        for c, v in con_reinicio.items():
            if str(v) == str(self.cfg.get(c, opciones.POR_CLAVE[c].defecto)):
                st["reinicio"].pop(c, None)                   # vuelve al que ya se usa: ya no espera a nada
            else:
                st["reinicio"][c] = v
        st["sin_guardar"].update(cambiadas)
        for c in cambiadas:
            self.registrar_admin(quien, tr("ajustes: %s, de %s a %s") % (c, opciones.mostrar(c, antes[c]), opciones.mostrar(c, cambiadas[c])))
            self._auditar(quien, "ajustes", c)
        r = {"aplicadas": sorted(al_momento), "reinicio": sorted(con_reinicio), "errores": errores, "avisos": avisos, "guardado": False}
        if guardar:
            ruta = self._aj_ruta()
            if not ruta:
                r["no_guardado"] = es("Este servidor no se arrancó con un archivo de configuración: lo cambiado vale hasta que se pare.")
            else:
                try:
                    base = opciones.leer(ruta)[0] if os.path.exists(ruta) else {c: self.cfg.get(c, o.defecto) for c, o in opciones.POR_CLAVE.items()}
                    opciones.guardar(ruta, dict(base, **st["sin_guardar"]))
                    st["sin_guardar"].clear()
                    self.ruta_conf = os.path.abspath(ruta)
                    r["guardado"] = True
                    if cambiadas:
                        self.registrar_admin(quien, tr("ajustes: guardados en %s") % os.path.basename(ruta))
                except (OSError, ValueError) as e:
                    self.log(tr("No se han podido guardar los ajustes en %s: %s: %s") % (ruta, type(e).__name__, e))
                    r["no_guardado"] = es("No se ha podido escribir el archivo de configuración. Lo cambiado vale hasta que se pare el servidor.")
        if cambiadas:
            self.log(tr("%s cambia los ajustes: %s.") % (quien, ", ".join(sorted(cambiadas))))
        return r

    def ajustes_pendientes(self):
        return dict(self._aj()["reinicio"])

    # ------------------------------------------------------------------ la orden
    def orden_ajustes(self, resto, quien="consola"):
        """La orden ajustes: secciones, una sección, una opción o cambiar una opción. El texto, en el idioma del servidor."""
        partes = resto.split(None, 1)
        if not partes:
            return (tr("Secciones: ") + "; ".join("%s (%s)" % (t, i) for i, t, _ in opciones.SECCIONES)
                    + ". " + tr("Escribe ajustes y el nombre de una sección para ver sus opciones, o el de una opción para ver su ayuda."))
        nombre = partes[0].lower()
        valor = partes[1].strip() if len(partes) > 1 else None
        seccion = next((s for s in opciones.SECCIONES if s[0] == nombre), None)
        o = opciones.POR_CLAVE.get(nombre)
        if valor is None and seccion is not None:
            texto = "%s: %s " % (seccion[1], seccion[2]) + "; ".join(self._aj_linea(x) for x in opciones.de_seccion(seccion[0])) + "."
            return texto + ((" " + tr("También hay una opción con ese nombre: %s") % self._aj_ficha(o)) if o is not None else "")
        if o is None:
            return tr("No hay ninguna sección ni opción que se llame %s. Escribe ajustes para ver las secciones.") % nombre
        if valor is None:
            return self._aj_ficha(o)
        if valor in ('""', "''"):
            valor = ""
        r = self.ajustes_cambiar({o.clave: valor}, quien, guardar=True)
        if r["errores"]:                                     # otra vez, para decirlo en el idioma de la consola
            _, error = opciones.validar_valor(o.clave, valor)
            return tr("%s (%s) %s. No se ha cambiado nada.") % (o.etiqueta, o.clave, error)
        if not r["aplicadas"] and not r["reinicio"]:
            dicho = tr("%s (%s) ya tenía ese valor.") % (o.etiqueta, o.clave)
        elif r["reinicio"]:
            dicho = tr("%s (%s) queda en %s. Necesita reiniciar el servidor: se aplicará en el próximo arranque.") % (
                o.etiqueta, o.clave, opciones.mostrar(o.clave, self._aj_actual(o.clave)))
        else:
            dicho = tr("%s (%s) queda en %s, ya aplicado.") % (o.etiqueta, o.clave, opciones.mostrar(o.clave, self._aj_actual(o.clave)))
        if r["guardado"]:
            dicho += " " + tr("Guardado en %s.") % os.path.basename(self._aj_ruta())
        elif r.get("no_guardado"):
            dicho += " " + tr("No se ha podido guardar en el archivo: vale hasta que se pare el servidor.")
        return " ".join([dicho] + [tr("Ojo: %s") % a for a in r["avisos"]])

    def _aj_linea(self, o):
        pendiente = o.clave in self._aj()["reinicio"]
        valor = opciones.mostrar(o.clave, self.cfg.get(o.clave, o.defecto))
        txt = "%s (%s) = %s" % (o.etiqueta, o.clave, valor)
        if pendiente:
            txt += " " + tr("(tras reiniciar, %s)") % opciones.mostrar(o.clave, self._aj()["reinicio"][o.clave])
        return txt

    def _aj_ficha(self, o):
        partes = ["%s (%s): %s" % (o.etiqueta, o.clave, o.ayuda), o.descripcion_valores(),
                  tr("Valor actual: %s.") % opciones.mostrar(o.clave, self.cfg.get(o.clave, o.defecto))]
        if o.clave in self._aj()["reinicio"]:
            partes.append(tr("Tras reiniciar: %s.") % opciones.mostrar(o.clave, self._aj()["reinicio"][o.clave]))
        partes.append(tr("Necesita reiniciar el servidor.") if o.reinicio else tr("Se aplica sin reiniciar el servidor."))
        return " ".join(partes)

    # ------------------------------------------------------------------ el panel del juego
    def es_orden_de_admin(self, palabra):
        """¿Es una orden de administración (en español o en inglés)? Las de rol no lo son."""
        from .nucleo import orden_espanola
        que = orden_espanola(palabra)
        return que in ("?", "mantenimiento") or any(o.split()[0] == que for o, _ in self.AYUDA_ORDENES)

    def sin_permiso(self, j, que):
        """Alguien que no administra pide algo de administración: no se le contesta ni se reenvía; solo se apunta, una vez
        por minuto como mucho."""
        st = self._aj()
        ahora = time.monotonic()
        if ahora - st["avisado"].get(j.id, -AVISO_SIN_PERMISO) < AVISO_SIN_PERMISO:
            return
        st["avisado"][j.id] = ahora
        if len(st["avisado"]) > 500:
            st["avisado"].clear()
        self.registrar_admin(j.nombre, tr("orden de administración sin permiso: %s") % str(que)[:40])

    def _m_ajustes(self, j, m):
        if not j.admin:
            return self.sin_permiso(j, "ajustes")
        que = m.get("que")
        r = None
        if que == "aplicar":
            cambios = m.get("cambios")
            if not isinstance(cambios, dict) or len(cambios) > len(opciones.OPCIONES):
                return
            r = self.ajustes_cambiar(cambios, j.nombre, guardar=bool(m.get("guardar")))
        elif que != "pedir":
            return
        self._enviar(j, {"t": "ajustes", "que": "desc", "secciones": opciones.describir(self.cfg, self.ajustes_pendientes()),
                         "guardar": bool(self._aj_ruta()), "sin_guardar": sorted(self._aj()["sin_guardar"]), "hecho": r})
