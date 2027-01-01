package org.puertobravo.mobile;

import java.util.ArrayList;
import java.util.List;

/** Reloj de interfaz y descodificador controlables, sin emulador ni salida de audio. */
public final class PruebaPasos implements Pasos.Salida {
    private long hora, plazo, sueloListo;
    private Runnable tarea;
    private final List<Long> golpes = new ArrayList<>();
    private final List<Integer> parados = new ArrayList<>();
    private final Pasos pasos = new Pasos(this);

    public long ahora() { return hora; }
    public void programar(Runnable r, long instante) {
        assert tarea == null && instante >= hora;
        tarea = r;
        plazo = instante;
    }
    public void cancelar(Runnable r) { if (tarea == r) tarea = null; }
    public Integer pedir(String nombre) {
        if (nombre.equals("suela")) return 1;
        return hora >= sueloListo ? Integer.valueOf(2) : null;
    }
    public int tocar(int id, float volumen, float balance, float tono) {
        assert volumen == .5f && balance == -.15f && tono == (id == 1 ? 1.f : 1.2f);
        golpes.add(hora);
        return 40 + golpes.size();
    }
    public void parar(int flujo) { parados.add(flujo); }
    private void avanzar(long hasta) {
        while (tarea != null && plazo <= hasta) {
            Runnable r = tarea;
            tarea = null;
            hora = Math.max(hora, plazo);
            r.run();
        }
        hora = hasta;
    }
    private void pisada(long cuando, long marca) {
        avanzar(cuando);
        pasos.agregar(marca, "suela", .5f, -.15f, 1.f);
        pasos.agregar(marca, "suelo", .5f, -.15f, 1.2f);
    }
    private void marcha() {
        // Andar, correr, cambiar de ritmo y agacharse. La llegada irregular
        // de los mensajes no altera los intervalos del motor.
        int[] marcas = {0, 333, 667, 1000, 1250, 1500, 1750, 2000, 2667};
        int[] retrasos = {0, 25, 9, 38, 4, 30, 0, 17, 0};
        for (int i = 0; i < marcas.length; i++)
            pisada(marcas[i] + retrasos[i], marcas[i] + 23000);
        avanzar(3000);
        assert golpes.size() == 2 * marcas.length;
        for (int i = 0; i < golpes.size(); i++) assert golpes.get(i) == marcas[i / 2] + 40;
    }
    private void cargar() {
        sueloListo = 61;
        pisada(0, 0);
        avanzar(200);
        assert golpes.equals(List.of(64L, 64L));
        sueloListo = 530;
        pisada(250, 250);
        pisada(500, 500);
        avanzar(600);
        assert golpes.equals(List.of(64L, 64L, 330L, 540L, 540L));
        pisada(750, 750);
        pasos.detener();
        avanzar(1000);
        assert golpes.size() == 5;
    }
    private void bloqueo() {
        pisada(0, 0);
        hora = 310;  // El hilo de interfaz no atiende a tiempo la primera tarea.
        pisada(310, 250);
        avanzar(400);
        assert golpes.equals(List.of(310L, 310L));
        pisada(501, 500);
        pisada(503, 750);
        avanzar(650);
        assert golpes.equals(List.of(310L, 310L, 543L, 543L));
        pisada(700, 500);  // Respuesta anterior al último paso.
        avanzar(900);
        assert golpes.size() == 4;
    }
    private void cargaVariable() {
        // El segundo lote llega con 101 ms de retraso. Recuperar despacio
        // la diferencia en vez de precipitar la siguiente pisada.
        pisada(0, 0);
        pisada(351, 250);
        pisada(500, 500);
        pisada(750, 750);
        avanzar(1000);
        assert golpes.equals(List.of(40L, 40L, 351L, 351L, 586L, 586L, 836L, 836L)) : golpes;
    }
    private void llegada() {
        pisada(0, 0);
        pisada(250, 250);
        avanzar(300);
        sueloListo = 900;
        pisada(500, 500);
        avanzar(547);  // Dos pisadas sonando y una tercera aún en el descodificador.
        pasos.detener();
        pasos.detener();
        avanzar(950);
        assert parados.equals(List.of(41, 42, 43, 44));
        assert golpes.size() == 4 && tarea == null;
        pisada(960, 960);  // Se puede volver a andar manualmente enseguida.
        avanzar(1020);
        assert golpes.size() == 6 && golpes.get(4) == 1000;
    }
    public static void main(String[] args) {
        new PruebaPasos().marcha();
        new PruebaPasos().cargar();
        new PruebaPasos().bloqueo();
        new PruebaPasos().llegada();
        new PruebaPasos().cargaVariable();
        System.out.println("Pasos sincronizados, cargas lentas, pausas y bloqueos correctos.");
    }
}
