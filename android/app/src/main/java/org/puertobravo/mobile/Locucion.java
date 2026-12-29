package org.puertobravo.mobile;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Cola y recuperación de voz. Todas las respuestas del motor pasan por el hilo principal. */
abstract class Locucion {
    interface Motor {
        void decir(String texto, String id);
        void parar();
        void cerrar();
    }

    abstract Motor abrir(String paquete, boolean reintento);
    abstract void programar(Runnable tarea, long ms);
    abstract void cancelar(Runnable tarea);

    private final Runnable sinVoz, recuperada;
    private final int limite;
    private final ArrayDeque<String> mensajes = new ArrayDeque<>();
    private final List<String> paquetes = new ArrayList<>();
    private int indice, reserva;
    private boolean ultimo, agotado, lista, otroIdioma, avisado;
    private Motor motor;
    private Runnable alarma;
    private long secuencia;
    private String turno;
    private boolean hablando;

    Locucion(int limite, Runnable sinVoz, Runnable recuperada) {
        this.limite = limite;
        this.sinVoz = sinVoz;
        this.recuperada = recuperada;
        reiniciar();
    }

    private void reiniciar() {
        paquetes.clear();
        paquetes.add(null); // Preferido del sistema.
        indice = 0;
        reserva = -1;
        ultimo = agotado = false;
    }

    boolean disponible() { return lista; }

    private void esperar(Runnable tarea, long ms) {
        if (alarma != null) cancelar(alarma);
        alarma = tarea;
        if (tarea != null) programar(tarea, ms);
    }

    private void conectar() {
        motor = abrir(paquetes.get(indice), ultimo);
        esperar(this::fallo, 10000);
    }

    void motores(Motor origen, String predeterminado, List<String> instalados) {
        if (origen != motor || paquetes.get(0) != null) return;
        paquetes.set(0, predeterminado);
        for (String paquete : instalados) {
            if (paquetes.size() >= 4) break;
            if (!paquetes.contains(paquete)) paquetes.add(paquete);
        }
    }

    void conectado(Motor origen, boolean local, boolean otroIdioma) {
        if (origen != motor || lista) return;
        if (local && otroIdioma && !ultimo && (reserva >= 0 || indice + 1 < paquetes.size())) {
            // Antes de leer en otro idioma, buscar el elegido en los demás motores.
            if (reserva < 0) reserva = indice;
            fallo();
        } else if (!local) {
            fallo();
        } else {
            lista = true;
            this.otroIdioma = otroIdioma;
            enviar();
        }
    }

    private void soltar() {
        esperar(null, 0);
        if (motor != null) motor.cerrar();
        motor = null;
        lista = hablando = false;
        turno = null;
    }

    private void fallo() {
        soltar();
        if (ultimo) {
            agotado = avisado = true;
            sinVoz.run();
            return;
        }
        if (++indice == paquetes.size()) {
            ultimo = true;
            indice = Math.max(0, reserva);
        }
        esperar(this::conectar, ultimo ? 750 : 100);
    }

    void reintentar() {
        if (lista || motor != null || alarma != null) return;
        reiniciar();
        if (!mensajes.isEmpty()) conectar();
    }

    void callar() {
        mensajes.clear();
        if (!lista) {
            soltar();
            reiniciar();
            return;
        }
        esperar(null, 0);
        turno = null;
        hablando = false;
        motor.parar();
    }

    void cerrar() {
        mensajes.clear();
        soltar();
        reiniciar();
    }

    void cambiarIdioma() {
        cerrar();
        avisado = false;
    }

    void decir(String texto, boolean interrumpir) {
        if (interrumpir) mensajes.clear();
        if (mensajes.size() >= 8) mensajes.removeLast();
        mensajes.addLast(texto);
        if (lista) {
            if (interrumpir || turno == null) enviar();
        } else if (!agotado && motor == null && alarma == null) conectar();
    }

    private int corte(String texto) {
        if (texto.length() <= limite) return texto.length();
        int espacio = texto.lastIndexOf(' ', limite - 1);
        if (espacio > limite / 2) return espacio + 1;
        return Character.isHighSurrogate(texto.charAt(limite - 1)) ? limite - 1 : limite;
    }

    private void enviar() {
        String texto = mensajes.getFirst();
        // Los gestos sucesivos cambian el texto, pero no prolongan la espera de un motor mudo.
        if (turno == null || hablando) esperar(this::fallo, 6000);
        hablando = false;
        turno = Long.toString(++secuencia);
        motor.decir(texto.substring(0, corte(texto)), turno);
    }

    void inicio(String id) {
        if (turno == null || !turno.equals(id) || hablando) return;
        hablando = true;
        esperar(this::fallo, 10000 + 300L * corte(mensajes.getFirst()));
        if (otroIdioma != avisado) {
            avisado = otroIdioma;
            if (avisado) sinVoz.run();
            else recuperada.run();
        }
    }

    void error(String id) {
        if (turno != null && turno.equals(id)) fallo();
    }

    void fin(String id) {
        if (turno == null || !turno.equals(id)) return;
        esperar(null, 0);
        turno = null;
        hablando = ultimo = false;
        // Sólo un fragmento terminado renueva los intentos. Algunos motores fallan tras onStart.
        Collections.swap(paquetes, 0, indice);
        indice = 0;
        reserva = -1;
        String texto = mensajes.removeFirst();
        int fin = corte(texto);
        if (fin < texto.length()) mensajes.addFirst(texto.substring(fin));
        if (!mensajes.isEmpty()) enviar();
    }
}
