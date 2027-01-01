package org.puertobravo.mobile;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.List;

/** Cola y recuperación de voz. Todas las respuestas del motor pasan por el hilo principal. */
abstract class Locucion {
    enum Canal { PRINCIPAL, GPS, AVISOS }
    private static final class Frase {
        final String texto;
        final Canal canal;
        Frase(String texto, Canal canal) { this.texto = texto; this.canal = canal; }
    }
    interface Motor {
        void decir(String texto, String id, boolean interrumpir, Canal canal);
        void parar();
        void cerrar();
    }

    abstract Motor abrir(String paquete, boolean reintento);
    abstract void programar(Runnable tarea, long ms);
    abstract void cancelar(Runnable tarea);

    private final Runnable sinVoz, recuperada;
    private final int limite;
    private String mensaje;
    private Canal canal;
    private final ArrayDeque<Frase> pendientes = new ArrayDeque<>();
    private static final int MAX_PENDIENTES = 12;
    private int desde, hasta;
    private final List<String> paquetes = new ArrayList<>();
    private String preferido;
    private Locucion respaldo;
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
        if (preferido != null) paquetes.add(preferido);
        if (respaldo == null) paquetes.add(null); // Motor del sistema tras fallar la elección principal.
        indice = 0;
        reserva = -1;
        ultimo = agotado = false;
    }

    boolean disponible() { return lista; }
    boolean ocupada() { return mensaje != null && !agotado; }
    boolean agotada() { return agotado; }
    String motorActivo() { return lista ? paquetes.get(indice) : null; }

    void configurarMotor(String paquete, Locucion principal) {
        cerrar();
        preferido = paquete;
        respaldo = principal;
        reiniciar();
    }

    // Permite explorar las voces de GPS o sucesos antes del primer aviso.
    void preparar() {
        if (motor == null && alarma == null && !agotado) conectar();
    }

    static String ruta(String principal, String canal, String sistema, Collection<String> disponibles) {
        if (canal.isEmpty()) return null;
        String base = principal.isEmpty() || !disponibles.contains(principal) ? sistema : principal;
        String destino = canal.equals("*") ? sistema : canal;
        return destino == null || destino.equals(base) || !disponibles.contains(destino) ? null : destino;
    }

    // El plazo de una voz lenta debe cubrir todo el fragmento.
    int velocidad(Canal canal) { return 100; }
    static int velocidadValida(int porcentaje) {
        return porcentaje >= 50 && porcentaje <= 1000 ? porcentaje : 100;
    }

    /** Deslizar, soltar y cambiar de rumbo no deben cortar un aviso a mitad de frase. */
    static boolean interrumpe(String clave, boolean caminando) {
        if ("tick".equals(clave) || "reanudar".equals(clave) || clave.startsWith("soltar:") ||
            clave.startsWith("foco:")) return false;
        if (!caminando) return true;
        if (clave.startsWith("calle:")) clave = clave.substring(6);
        if (clave.startsWith("pulsar:") || clave.startsWith("tecla:")) {
            String tecla = clave.substring(Math.max(clave.lastIndexOf('+'), clave.lastIndexOf(':')) + 1);
            return !("up".equals(tecla) || "down".equals(tecla) || "left".equals(tecla) || "right".equals(tecla)
                || "lshift".equals(tecla) || "rshift".equals(tecla));
        }
        return !("norte".equals(clave) || "sur".equals(clave) || "este".equals(clave) || "oeste".equals(clave));
    }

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
        if (origen != motor || paquetes.get(indice) != null || respaldo != null) return;
        paquetes.set(indice, predeterminado);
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
            if (mensaje == null) esperar(null, 0);
            else enviar();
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
        if (respaldo != null) {
            // No volver a pasar por el enrutador ni interrumpir una orden principal.
            agotado = true;
            if (mensaje != null) respaldo.encolar(mensaje.substring(desde), false, canal);
            for (Frase f : pendientes) respaldo.encolar(f.texto, false, f.canal);
            cambiarMensaje(null);
            return;
        }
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
        if (mensaje != null) conectar();
    }

    void callar() {
        cambiarMensaje(null);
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
        cambiarMensaje(null);
        soltar();
        reiniciar();
    }

    void cambiarIdioma() {
        cerrar();
        avisado = false;
    }

    private void cambiarMensaje(Frase frase) {
        mensaje = frase == null ? null : frase.texto;
        canal = frase == null ? Canal.PRINCIPAL : frase.canal;
        if (frase == null) pendientes.clear();
        desde = 0;
    }

    void decir(String texto, boolean interrumpir) { decir(texto, interrumpir, Canal.PRINCIPAL); }

    void decir(String texto, boolean interrumpir, Canal destino) {
        if (agotado && respaldo != null) respaldo.encolar(texto, false, destino);
        else encolar(texto, interrumpir, destino);
    }

    private void encolar(String texto, boolean interrumpir, Canal destino) {
        if (texto == null || texto.trim().isEmpty()) return;
        if (!interrumpir && mensaje != null) {
            // Al moverse caduca el rumbo anterior. Los demás avisos distintos conservan el orden.
            if (destino == Canal.GPS) pendientes.removeIf(f -> f.canal == Canal.GPS);
            Frase ultima = pendientes.peekLast();
            if ((canal == destino && mensaje.equals(texto)) ||
                (ultima != null && ultima.canal == destino && ultima.texto.equals(texto))) return;
            if (pendientes.size() >= MAX_PENDIENTES) pendientes.removeFirst();
            pendientes.addLast(new Frase(texto, destino));
            return;
        }
        pendientes.clear();
        cambiarMensaje(new Frase(texto, destino));
        if (lista) {
            enviar();
        } else if (!agotado && motor == null && alarma == null) conectar();
    }

    private int corte() {
        if (mensaje.length() - desde <= limite) return mensaje.length();
        int fin = desde + limite;
        for (int i = fin - 1; i > desde + limite / 2; i--)
            if (".!?。！？".indexOf(mensaje.charAt(i)) >= 0) return i + 1;
        int espacio = mensaje.lastIndexOf(' ', fin - 1);
        if (espacio > desde + limite / 2) return espacio + 1;
        return Character.isHighSurrogate(mensaje.charAt(fin - 1)) ? fin - 1 : fin;
    }

    private void enviar() {
        boolean interrumpir = turno != null;
        // Los gestos sucesivos cambian el texto, pero no prolongan la espera de un motor mudo.
        if (!interrumpir || hablando) esperar(this::fallo, 6000);
        hablando = false;
        turno = Long.toString(++secuencia);
        hasta = corte();
        motor.decir(mensaje.substring(desde, hasta), turno, interrumpir, canal);
    }

    void inicio(String id) {
        if (turno == null || !turno.equals(id) || hablando) return;
        hablando = true;
        int ritmo = Math.min(100, velocidadValida(velocidad(canal)));
        esperar(this::fallo, 10000 + 30000L * (hasta - desde) / ritmo);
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
        desde = hasta;
        if (desde == mensaje.length()) cambiarMensaje(pendientes.pollFirst());
        if (mensaje != null) enviar();
    }
}
