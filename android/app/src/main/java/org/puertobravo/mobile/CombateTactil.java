package org.puertobravo.mobile;

/** Gestos de la partida, independientes del cursor de menús y del reloj del mundo.
 * Todos los eventos y temporizadores se ejecutan en el mismo hilo. */
abstract class CombateTactil {
    enum Accion { REPETIR, RAPIDAS, INTERACTUAR, OBJETIVO, ATRAS, CONTROLES }

    abstract void programar(Runnable tarea, long ms);
    abstract void quitar(Runnable tarea);
    abstract void ejecutar(Accion accion);
    abstract boolean pulsar(String tecla);
    abstract void soltar(String tecla);
    abstract String ataque();  // Sin disparador en el paseo guiado.

    private static final int DOBLE = 440;
    private final int distancia, margen, radio;
    private float x, y;
    private long inicio, anterior = -1;
    private boolean activo, segundo, dos, arrastre, disparando;
    private String tecla;
    private final Runnable simple = this::leer, largo = this::abrir,
        disparar = this::disparar, repetir = this::seguir;

    CombateTactil(int distancia, int margen, int radio) {
        this.distancia = distancia;
        this.margen = margen;
        this.radio = radio;
    }

    void iniciar(float px, float py, long t) {
        boolean doble = anterior >= 0 && t >= anterior && t - anterior <= DOBLE
            && Math.hypot(px - x, py - y) <= radio;
        cancelar();
        activo = true;
        segundo = doble;
        x = px;
        y = py;
        inicio = t;
        // Dar margen a que caiga el otro dedo o empiece un barrido. Si el segundo
        // toque ya se levantó antes de ese plazo, el disparo se hace al levantar.
        if (!segundo) programar(largo, 620);
        else if (ataque() != null) programar(disparar, 80);
    }

    void dosDedos(float centroX, float centroY) {
        if (!activo || dos || disparando || arrastre) {
            cancelar();
            return;
        }
        quitar(disparar);
        quitar(largo);
        segundo = false;
        dos = true;
        x = centroX;
        y = centroY;
    }

    private void leer() {
        if (anterior < 0) return;
        anterior = -1;
        ejecutar(Accion.REPETIR);
    }

    private void abrir() {
        if (!activo || arrastre || dos || segundo) return;
        cancelar();
        ejecutar(Accion.RAPIDAS);
    }

    private void disparar() {
        if (!activo || !segundo || dos || arrastre || disparando) return;
        tecla = ataque();
        if (tecla == null) {
            cancelar();
            ejecutar(Accion.CONTROLES);
        } else {
            disparando = true;
            pulsar(tecla);
        }
    }

    private void seguir() {
        // El motor de historia ya mantiene sus propias teclas. Solo se repite el
        // paso en el paseo guiado, que procesa exclusivamente órdenes discretas.
        if (activo && !disparando && tecla != null && pulsar(tecla)) programar(repetir, 285);
    }

    private void liberar() {
        quitar(repetir);
        if (tecla != null) soltar(tecla);
        tecla = null;
    }

    void cancelar() {
        liberar();
        quitar(largo);
        quitar(simple);
        quitar(disparar);
        anterior = -1;
        activo = dos = segundo = arrastre = disparando = false;
    }

    /** Con dos dedos las coordenadas son las del centro, incluso al levantar el primero. */
    void mover(float px, float py, long t, boolean fin) {
        if (!activo) return;
        float dx = px - x, dy = py - y;
        float recorrido = Math.max(Math.abs(dx), Math.abs(dy));
        if (disparando) {
            if (fin) cancelar();
            return;
        }
        if (recorrido > margen) {
            quitar(largo);
            quitar(disparar);
            arrastre = true;
        }
        if (dos) {
            if (fin) {
                boolean toque = !arrastre && t - inicio <= DOBLE;
                cancelar();
                if (toque) ejecutar(Accion.INTERACTUAR);
                else if (recorrido >= distancia)
                    ejecutar(Math.abs(dx) > Math.abs(dy) ? Accion.OBJETIVO : dy < 0 ? Accion.RAPIDAS : Accion.ATRAS);
            }
            return;
        }
        String rumbo = Palanca.direccion(dx, dy, distancia, tecla);
        if (!java.util.Objects.equals(tecla, rumbo)) {
            liberar();
            tecla = rumbo;
            if (tecla != null) seguir();
        }
        if (!fin) return;
        if (segundo && !arrastre) {
            disparar();
            cancelar();
        } else if (arrastre || t - inicio > DOBLE) {
            cancelar();
        } else {
            cancelar();
            anterior = t;
            programar(simple, DOBLE);
        }
    }
}
