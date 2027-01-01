package org.puertobravo.mobile;

/** Gestos de la partida, independientes del cursor de menús y del reloj del mundo.
 * Todos los eventos y temporizadores se ejecutan en el mismo hilo. */
abstract class CombateTactil {
    enum Accion { SILENCIAR, RAPIDAS, INTERACTUAR, OBJETIVO, ATRAS, CONTROLES,
        AVISO_ANTERIOR, AVISO_SIGUIENTE, INVENTARIO, UBICACION, PERRO, MENU_PERRO,
        ARMA, AGACHARSE, TIEMPO, LUGARES,
        RADAR_ANTERIOR, RADAR_SIGUIENTE, BALIZA, AUTOMATICO, VEHICULO, VELOCIDAD, PERFIL_PILOTO,
        CATEGORIA_ANTERIOR, CATEGORIA_SIGUIENTE, TELEFONO, GPS, MISION, ESTADO, RADIO, VENTANILLAS, TURNO,
        MIRAR_FRENTE, MIRAR_DETRAS, MIRAR_IZQUIERDA, MIRAR_DERECHA }

    /** Una pulsación de tres dedos no hace nada. Medir el centro de cada grupo
     * y descartar barridos, aunque los dedos vuelvan al punto de partida. */
    static final class Recarga {
        private long anterior = -1, inicio;
        private float x, y, previoX, previoY, limite;
        private final int radio, margen;
        private boolean activo;

        Recarga(int radio, int margen) { this.radio = radio; this.margen = margen; }
        void cancelar() { activo = false; anterior = -1; }
        void iniciar(float px, float py, long tiempo, float tercio) {
            if (tercio <= 0 || py < tercio || py >= 2 * tercio) {
                cancelar();
                return;
            }
            inicio = tiempo;
            x = px;
            y = py;
            limite = tercio;
            activo = true;
        }
        void mover(float px, float py) {
            if (activo && (Math.hypot(px - x, py - y) >= margen || py < limite || py >= 2 * limite))
                cancelar();
        }
        boolean terminar(float px, float py, long tiempo) {
            mover(px, py);
            if (!activo || tiempo < inicio || tiempo - inicio > DOBLE) {
                cancelar();
                return false;
            }
            activo = false;
            if (anterior >= 0 && inicio >= anterior && inicio - anterior <= DOBLE
                    && Math.hypot(previoX - x, previoY - y) <= radio) {
                cancelar();
                return true;
            }
            previoX = x;
            previoY = y;
            anterior = tiempo;
            return false;
        }
    }

    /** El cuarto dedo sustituye al tercero. Solo el primer levantamiento da una orden. */
    static final class VariosDedos {
        private float x, y;
        private int dedos;
        void iniciar(int cantidad, float px, float py) {
            if (cantidad != 3 && !(cantidad == 4 && dedos == 3)) {
                cancelar();
                return;
            }
            x = px;
            y = py;
            dedos = cantidad;
        }
        void cancelar() { dedos = 0; }
        Accion terminar(int cantidad, float px, float py, int distancia) {
            boolean valido = dedos != 0 && cantidad == dedos;
            cancelar();
            if (!valido) return null;
            float dx = px - x, dy = py - y;
            if (Math.max(Math.abs(dx), Math.abs(dy)) < distancia) return null;
            if (cantidad == 4) {
                if (Math.abs(dx) <= Math.abs(dy)) return null;
                return dx > 0 ? Accion.AVISO_SIGUIENTE : Accion.AVISO_ANTERIOR;
            }
            if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? Accion.TELEFONO : Accion.LUGARES;
            return dy < 0 ? Accion.RAPIDAS : Accion.ATRAS;
        }
    }

    abstract void programar(Runnable tarea, long ms);
    abstract void quitar(Runnable tarea);
    abstract void ejecutar(Accion accion);
    abstract boolean pulsar(String tecla);
    abstract void soltar(String tecla);
    abstract String ataque();  // Sin disparador en el paseo guiado.

    private static final int DOBLE = 440;
    private final int distancia, margen, radio;
    private float x, y, limiteRadar;
    private boolean arriba, doblePendiente, tercero;
    private boolean abajo, accesoVehiculo, conduciendo;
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

    void iniciar(float px, float py, long t) { iniciar(px, py, t, 0); }

    void iniciar(float px, float py, long t, float limite) {
        iniciar(px, py, t, limite, false, false);
    }

    void iniciar(float px, float py, long t, float limite, boolean acceso, boolean alVolante) {
        boolean radar = py < limite;
        boolean vehiculo = acceso && limite > 0 && py >= 2 * limite;
        boolean doble = anterior >= 0 && t >= anterior && t - anterior <= DOBLE
            && arriba == radar && abajo == vehiculo && accesoVehiculo == acceso && conduciendo == alVolante
            && Math.hypot(px - x, py - y) <= radio;
        boolean triple = doble && doblePendiente;
        cancelar();
        limiteRadar = limite;
        arriba = radar;
        abajo = vehiculo;
        accesoVehiculo = acceso;
        conduciendo = alVolante;
        activo = true;
        segundo = doble;
        tercero = triple;
        x = px;
        y = py;
        inicio = t;
        // Dar margen a que caiga el otro dedo o empiece un barrido. Si el segundo
        // toque ya se levantó antes de ese plazo, el disparo se hace al levantar.
        if (!segundo && limite <= 0) programar(largo, 620);
        if (segundo && !arriba && !abajo && ataque() != null) programar(disparar, 80);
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
        arriba = centroY < limiteRadar;
        // El inventario y la ubicación también sirven dentro, aunque F no esté disponible.
        abajo = limiteRadar > 0 && centroY >= 2 * limiteRadar;
        x = centroX;
        y = centroY;
        if (limiteRadar > 0) programar(largo, 620);
    }

    private void leer() {
        if (anterior < 0) return;
        anterior = -1;
        boolean doble = doblePendiente;
        doblePendiente = false;
        ejecutar(!doble ? Accion.SILENCIAR : arriba ? Accion.BALIZA : Accion.VEHICULO);
    }

    private void abrir() {
        if (!activo || arrastre || segundo) return;
        Accion accion = limiteRadar <= 0 ? Accion.RAPIDAS :
            arriba ? Accion.GPS : y >= 2 * limiteRadar ? Accion.ESTADO : Accion.MISION;
        cancelar();
        ejecutar(accion);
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
        tercero = doblePendiente = false;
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
                else if (recorrido >= distancia) {
                    if (Math.abs(dx) <= Math.abs(dy)) {
                        if (arriba) ejecutar(dy < 0 ? Accion.CATEGORIA_ANTERIOR : Accion.CATEGORIA_SIGUIENTE);
                        else if (abajo && conduciendo) ejecutar(dy < 0 ? Accion.VELOCIDAD : Accion.PERFIL_PILOTO);
                        else if (abajo) ejecutar(dy < 0 ? Accion.PERRO : Accion.MENU_PERRO);
                        else if (limiteRadar > 0 && y < 2 * limiteRadar)
                            ejecutar(dy < 0 ? Accion.AGACHARSE : Accion.TIEMPO);
                        else ejecutar(dy < 0 ? Accion.RAPIDAS : Accion.ATRAS);
                    }
                    else if (arriba) ejecutar(dx < 0 ? Accion.RADAR_ANTERIOR : Accion.RADAR_SIGUIENTE);
                    else if (abajo && conduciendo) ejecutar(dx < 0 ? Accion.VENTANILLAS : Accion.RADIO);
                    else if (abajo) ejecutar(dx < 0 ? Accion.UBICACION : Accion.INVENTARIO);
                    else if (limiteRadar > 0 && y < 2 * limiteRadar && dx < 0) ejecutar(Accion.ARMA);
                    else ejecutar(Accion.OBJETIVO);
                }
            }
            return;
        }
        // El escáner nunca mantiene una tecla de movimiento ni gira un vehículo.
        if (arriba && arrastre) {
            if (fin) {
                cancelar();
                if (recorrido >= distancia) {
                    if (Math.abs(dx) > Math.abs(dy)) ejecutar(dx < 0 ? Accion.MIRAR_IZQUIERDA : Accion.MIRAR_DERECHA);
                    else ejecutar(dy < 0 ? Accion.MIRAR_FRENTE : Accion.MIRAR_DETRAS);
                }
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
        if (segundo && !arrastre && abajo && !conduciendo) {
            cancelar();
            if (t - inicio <= DOBLE) ejecutar(Accion.VEHICULO);
        } else if (segundo && !arrastre && !arriba && !abajo) {
            disparar();
            cancelar();
        } else if (arrastre || t - inicio > DOBLE) {
            cancelar();
        } else if (tercero) {
            cancelar();
            ejecutar(arriba ? Accion.AUTOMATICO : Accion.TURNO);
        } else {
            // Esperar al tercer toque sin marcar una baliza ni salir del vehículo antes de tiempo.
            boolean doble = segundo;
            cancelar();
            doblePendiente = doble;
            anterior = t;
            programar(simple, DOBLE);
        }
    }
}
