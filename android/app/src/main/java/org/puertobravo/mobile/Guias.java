package org.puertobravo.mobile;

import java.util.LinkedHashMap;
import java.util.Map;

/** El radar comparte margen con las balizas, sin cambiar la voz, los pasos ni el volumen general. */
final class Guias {
    interface Salida {
        int tocar(int id, float izquierda, float derecha, float velocidad);
        void ajustar(int flujo, float izquierda, float derecha);
        void parar(int flujo);
    }

    private static final class Canal {
        long fin;
        int flujo;
        float izq, der, nivel;
    }

    private static final float MARGEN = .72f;
    private final Map<String, Canal> activos = new LinkedHashMap<>();
    private final Salida salida;

    Guias(Salida salida) { this.salida = salida; }

    void tocar(long ahora, String nombre, long ms, int id, float volumen, float balance, float tono) {
        // Cada toma comparte el canal de su aviso. Una recarga no debe sumar
        // dos copias idénticas ni dos direcciones contradictorias.
        float suma = 0;
        for (java.util.Iterator<Map.Entry<String, Canal>> it = activos.entrySet().iterator(); it.hasNext();) {
            Map.Entry<String, Canal> entrada = it.next();
            Canal c = entrada.getValue();
            if (c.fin <= ahora) it.remove();
            else if (nombre.equals(entrada.getKey())) {
                salida.parar(c.flujo);
                it.remove();
            } else suma += c.nivel;
        }
        float nivel = Math.min(.5f, volumen);
        float factor = Math.min(1f, MARGEN / (suma + nivel));
        if (factor < 1f) for (Canal c : activos.values()) {
            c.nivel *= factor;
            salida.ajustar(c.flujo, c.izq *= factor, c.der *= factor);
        }
        double angulo = (1 + Math.max(-1, Math.min(1, balance))) * Math.PI / 4;
        Canal actual = new Canal();
        actual.nivel = nivel * factor;
        actual.izq = actual.nivel * (float)Math.cos(angulo);
        actual.der = actual.nivel * (float)Math.sin(angulo);
        actual.fin = ahora + Math.max(60, ms) + 20;
        actual.flujo = salida.tocar(id, actual.izq, actual.der, Math.max(.5f, Math.min(2f, tono)));
        if (actual.flujo != 0) activos.put(nombre, actual);
    }

    void detener() {
        for (Canal c : activos.values()) salida.parar(c.flujo);
        activos.clear();
    }
}
