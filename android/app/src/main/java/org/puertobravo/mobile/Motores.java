package org.puertobravo.mobile;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/** Conserva un flujo por vehículo mientras cambia el tono, la velocidad o el balance. */
final class Motores {
    interface Salida {
        Integer pedir(String nombre);
        int iniciar(int muestra, float izq, float der, float tono);
        void cambiar(int flujo, float izq, float der, float tono);
        void parar(int flujo);
    }

    private static final class Motor {
        final String nombre;
        int flujo;
        boolean vigente;
        float izq, der, tono;

        Motor(String nombre) { this.nombre = nombre; }
    }

    private final Salida salida;
    private final Map<Long, Motor> motores = new HashMap<>();

    Motores(Salida salida) { this.salida = salida; }

    void preparar() {
        for (Motor m : motores.values()) m.vigente = false;
    }

    boolean ocupado(String nombre) {
        for (Motor m : motores.values()) if (m.nombre.equals(nombre)) return true;
        return false;
    }

    // Si el descodificador rechaza la muestra, se conserva el reproductor de pistas largas.
    boolean poner(long id, String nombre, float izq, float der, float tono) {
        Motor m = motores.get(id);
        if (m != null && !m.nombre.equals(nombre)) {
            if (m.flujo != 0) salida.parar(m.flujo);
            motores.remove(id);
            m = null;
        }
        if (m == null) motores.put(id, m = new Motor(nombre));
        if (m.flujo == 0) {
            Integer muestra = salida.pedir(nombre);
            if (muestra != null) {
                if (muestra == 0) return false;
                m.flujo = salida.iniciar(muestra, izq, der, tono);
                if (m.flujo == 0) return false;
            }
        } else if (m.izq != izq || m.der != der || m.tono != tono) {
            salida.cambiar(m.flujo, izq, der, tono);
        }
        m.izq = izq;
        m.der = der;
        m.tono = tono;
        m.vigente = true;
        return true;
    }

    void terminar() {
        for (Iterator<Motor> i = motores.values().iterator(); i.hasNext();) {
            Motor m = i.next();
            if (!m.vigente) {
                if (m.flujo != 0) salida.parar(m.flujo);
                i.remove();
            }
        }
    }

    void detener() {
        preparar();
        terminar();
    }
}
