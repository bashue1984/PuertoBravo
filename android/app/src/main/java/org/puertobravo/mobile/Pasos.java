package org.puertobravo.mobile;

import java.util.ArrayList;

/** Un solo golpe por zancada real del jugador, con sus capas sincronizadas. */
final class Pasos implements Runnable {
    interface Salida {
        long ahora();
        void programar(Runnable tarea, long instante);
        void cancelar(Runnable tarea);
        Integer pedir(String nombre);
        int tocar(int id, float volumen, float balance, float tono);
        void parar(int flujo);
    }

    private static final class Capa {
        final String nombre;
        final float volumen, balance, tono;
        Integer id;
        Capa(String nombre, float volumen, float balance, float tono) {
            this.nombre = nombre;
            this.volumen = volumen;
            this.balance = balance;
            this.tono = tono;
        }
    }

    private final Salida salida;
    private final ArrayList<Capa> capas = new ArrayList<>(2);
    // Dos capas por pie. SoundPool admite como mucho 16 flujos simultáneos.
    // Se guardan los flujos, nunca los identificadores de muestras compartidas.
    private final int[] flujos = new int[16];
    private int siguiente;
    private long marca = -1, plazo, ultimo = -1;

    Pasos(Salida salida) { this.salida = salida; }

    void agregar(long instante, String nombre, float volumen, float balance, float tono) {
        if (instante < marca || (instante == marca && capas.isEmpty())) return;
        if (instante != marca) {
            // El intervalo viene de la distancia realmente recorrida, también
            // al cambiar de marcha o seguir al GPS. Absorber hasta un fotograma
            // de variación sin ir sumando la latencia de cada envío de Android.
            long ahora = salida.ahora();
            long intervalo = instante - marca;
            if (!capas.isEmpty()) {
                salida.cancelar(this);
                capas.clear();
            }
            if (marca < 0 || intervalo > 1000 || Math.abs(plazo + intervalo - ahora) > 100)
                plazo = ahora + 40;
            else
                plazo += intervalo;
            marca = instante;
            // Un bloqueo largo del hilo nunca provoca una ráfaga al volver.
            // Si el envío anterior llegó tarde, recuperar como mucho 15 ms
            // por paso. No comprimir dos zancadas al desbloquearse la interfaz.
            if (ultimo >= 0 && intervalo <= 1000 && ultimo + intervalo - plazo > 40) {
                long separacion = Math.max(intervalo * 3 / 4, intervalo - 15);
                plazo = Math.max(plazo, ultimo + separacion);
            }
            if (plazo > ahora + 115) return;
            salida.programar(this, Math.max(ahora, plazo));
        }
        salida.pedir(nombre);
        capas.add(new Capa(nombre, volumen, balance, tono));
    }

    @Override public void run() {
        long ahora = salida.ahora();
        if (ahora <= plazo + 85) {
            boolean cargando = false;
            for (Capa capa : capas) {
                capa.id = salida.pedir(capa.nombre);
                cargando |= capa.id == null;
            }
            if (cargando && ahora < plazo + 35) {
                salida.programar(this, ahora + 8);
                return;
            }
            // Una capa aún sin descodificar se pierde en esta pisada. Nunca
            // lanzarla sola al terminar la carga o parecerán dos pasos.
            for (Capa capa : capas) {
                if (capa.id == null || capa.id == 0) continue;
                int flujo = salida.tocar(capa.id, capa.volumen, capa.balance, capa.tono);
                if (flujo != 0) {
                    flujos[siguiente] = flujo;
                    siguiente = (siguiente + 1) % flujos.length;
                    ultimo = ahora;
                }
            }
        }
        capas.clear();
    }

    void detener() {
        salida.cancelar(this);
        capas.clear();
        for (int i = 0; i < flujos.length; ++i) {
            if (flujos[i] != 0) salida.parar(flujos[i]);
            flujos[i] = 0;
        }
        siguiente = 0;
        marca = ultimo = -1;
    }
}
