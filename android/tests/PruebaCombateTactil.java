package org.puertobravo.mobile;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Simula el reloj de la pantalla incluso con el reloj del juego parado. */
public final class PruebaCombateTactil extends CombateTactil {
    private final Map<Runnable, Long> pendientes = new HashMap<>();
    private final List<String> salida = new ArrayList<>();
    private long ahora;
    private String arma = "space";

    PruebaCombateTactil() { super(32, 15, 96); }

    @Override void programar(Runnable tarea, long ms) {
        if (pendientes.put(tarea, ahora + ms) != null) throw new AssertionError("Doble temporizador");
    }
    @Override void quitar(Runnable tarea) { pendientes.remove(tarea); }
    @Override void ejecutar(Accion accion) { salida.add(accion.name()); }
    @Override boolean pulsar(String tecla) { salida.add("+" + tecla); return arma == null; }
    @Override void soltar(String tecla) { salida.add("-" + tecla); }
    @Override String ataque() { return arma; }

    private void esperar(long ms) {
        long fin = ahora + ms;
        while (!pendientes.isEmpty()) {
            Map.Entry<Runnable, Long> proxima = pendientes.entrySet().stream().min(Map.Entry.comparingByValue()).get();
            if (proxima.getValue() > fin) break;
            ahora = proxima.getValue();
            Runnable tarea = proxima.getKey();
            pendientes.remove(tarea);
            tarea.run();
        }
        ahora = fin;
    }
    private void comprobar(String... eventos) {
        if (!salida.equals(List.of(eventos))) throw new AssertionError(salida + " en lugar de " + List.of(eventos));
        salida.clear();
    }
    private void toque() {
        iniciar(0, 0, ahora);
        esperar(28);
        mover(1, 2, ahora, true);
    }
    private void tocar(float y) {
        iniciar(40, y, ahora, 100);
        esperar(28);
        mover(40, y, ahora, true);
    }
    private void dos(float dx, float dy) { dos(dx, dy, 0); }
    private void dos(float dx, float dy, float limite) {
        iniciar(0, 0, ahora, limite);
        esperar(25);
        dosDedos(60, 40);
        mover(60 + dx, 40 + dy, ahora, false);
        esperar(60);
        mover(60 + dx, 40 + dy, ahora, true);
        mover(120, 80, ahora, true); // Levantar el dedo que queda no activa nada.
    }
    private void toqueCalle(float y, boolean conduce) {
        iniciar(40, y, ahora, 100, true, conduce);
        esperar(28);
        mover(40, y, ahora, true);
    }
    private void barridoCalle(float y, float dx, float dy, boolean conduce) {
        iniciar(40, y - 30, ahora, 100, true, conduce);
        esperar(20);
        dosDedos(50, y);
        mover(50 + dx, y + dy, ahora, false);
        esperar(60);
        mover(50 + dx, y + dy, ahora, true);
        mover(40, y, ahora, true);
    }
    private void probarVehiculo() {
        // Al entrar y salir nunca se dispara, ni siquiera si el segundo toque dura más de 80 ms.
        toqueCalle(200, false);
        iniciar(40, 201, ahora, 100, true, false);
        esperar(200);
        comprobar();
        mover(40, 201, ahora, true);
        comprobar("VEHICULO");
        arma = "lctrl";
        toqueCalle(210, true);
        toqueCalle(215, true);
        esperar(500);
        comprobar("VEHICULO");
        toqueCalle(199, true);
        toqueCalle(200, true);
        esperar(500);
        comprobar("SILENCIAR");
        toqueCalle(150, true);
        toqueCalle(150, true);
        comprobar("+lctrl", "-lctrl");
        toqueCalle(75, true);
        toqueCalle(75, true);
        toqueCalle(75, true);
        comprobar("AUTOMATICO");
        // Importa el centro inicial de los dedos, no su posición al final del barrido.
        barridoCalle(200, 5, -70, true);
        barridoCalle(210, 0, 75, true);
        barridoCalle(210, -60, 10, true);
        barridoCalle(199, 0, 75, true);
        barridoCalle(20, 0, -70, true);
        barridoCalle(20, 60, 0, true);
        comprobar("VELOCIDAD", "PERFIL_PILOTO", "VENTANILLAS", "TIEMPO", "CATEGORIA_ANTERIOR", "RADAR_SIGUIENTE");
        barridoCalle(225, 75, 0, true);
        barridoCalle(85, 0, 70, false);
        comprobar("RADIO", "CATEGORIA_SIGUIENTE");
        toqueCalle(210, true);
        toqueCalle(225, true);
        esperar(250);
        comprobar();
        toqueCalle(220, true);
        esperar(550);
        comprobar("TURNO");
        toqueCalle(235, true);
        toqueCalle(225, true);
        cancelar();
        esperar(500);
        comprobar();
        barridoCalle(200, 0, -70, false);
        barridoCalle(222, 0, 70, false);
        barridoCalle(275, 85, 0, false);
        barridoCalle(201, -80, 5, false);
        barridoCalle(220, 0, 0, false);
        barridoCalle(220, 0, 0, true);
        comprobar("PERRO", "MENU_PERRO", "INVENTARIO", "UBICACION", "INTERACTUAR", "INTERACTUAR");
        toqueCalle(202, true);
        iniciar(40, 205, ahora, 100, true, true);
        mover(40, 130, ahora, true);
        comprobar("+up", "-up");
        toqueCalle(205, true);
        iniciar(40, 205, ahora, 100, true, true);
        cancelar();
        mover(40, 205, ahora, true);
        esperar(500);
        comprobar();
        // Una escena con radar pero sin acceso a vehículos mantiene el combate hasta el borde.
        tocar(255);
        tocar(255);
        comprobar("+lctrl", "-lctrl");
        arma = "space";
        // En interiores, F no está disponible pero sí los cuatro barridos inferiores.
        for (int[] d : new int[][] {{-80, 0}, {75, 4}, {5, -80}, {0, 70}}) {
            iniciar(40, 190, ahora, 100, false, false);
            dosDedos(50, 230);
            mover(50 + d[0], 230 + d[1], ahora, true);
        }
        comprobar("UBICACION", "INVENTARIO", "PERRO", "MENU_PERRO");
    }
    private void probar() {
        // Un barrido tan corto que llega directamente el evento de levantar.
        iniciar(0, 0, ahora);
        mover(0, -80, ahora, true);
        comprobar("+up", "-up");
        iniciar(0, 0, ahora);
        mover(0, 55, ahora, false);
        comprobar("+down");
        esperar(2000);
        comprobar();
        mover(75, 5, ahora, false);
        mover(65, 68, ahora, false); // Histéresis para una diagonal inestable.
        mover(0, 0, ahora, false);
        comprobar("-down", "+right", "-right");
        mover(-48, 0, ahora, false);
        cancelar();
        mover(-48, 0, ahora, true);
        comprobar("+left", "-left");

        // Toque, doble toque y modo automático con el disparador correcto al levantar.
        toque();
        esperar(450);
        comprobar("SILENCIAR");
        toque();
        esperar(90);
        toque();
        esperar(500);
        comprobar("+space", "-space");
        arma = "lctrl";
        toque();
        esperar(120);
        iniciar(0, 0, ahora);
        esperar(85);
        comprobar("+lctrl");
        esperar(2200);
        mover(64, 0, ahora, false);
        comprobar();
        arma = "space";
        mover(64, 0, ahora, true);
        comprobar("-lctrl");
        toque();
        iniciar(0, 0, ahora);
        esperar(80);
        cancelar();
        esperar(500);
        comprobar("+space", "-space");

        // El gesto siguiente a un toque debe poder anularlo sin atacar.
        toque();
        iniciar(0, 0, ahora);
        mover(0, 70, ahora, true);
        comprobar("+down", "-down");
        toque();
        iniciar(150, 150, ahora);
        esperar(700);
        mover(150, 150, ahora, true);
        comprobar("RAPIDAS");
        toque();
        dos(0, 0);
        dos(0, -70);
        dos(0, 70);
        dos(-85, 0);
        dos(85, 0);
        comprobar("INTERACTUAR", "RAPIDAS", "ATRAS", "OBJETIVO", "OBJETIVO");
        iniciar(0, 0, ahora);
        mover(0, 40, ahora, false);
        dosDedos(30, 30);
        mover(30, 30, ahora, true);
        comprobar("+down", "-down");
        iniciar(0, 0, ahora);
        dosDedos(50, 50);
        mover(85, 70, ahora, false);
        mover(50, 50, ahora, true);
        esperar(700);
        comprobar();

        // Un cambio de pantalla impide que quede vivo ningún toque ni temporizador.
        toque();
        cancelar();
        esperar(500);
        toque();
        iniciar(0, 0, ahora);
        cancelar();
        esperar(700);
        iniciar(0, 0, ahora);
        cancelar();
        esperar(700);
        comprobar();

        // El radar usa la altura inicial del centro de los dos dedos.
        dos(-80, 10, 100);
        dos(80, 10, 100);
        dos(80, 10, 40);
        dos(0, -80, 100);
        dos(0, 0, 100);
        comprobar("RADAR_ANTERIOR", "RADAR_SIGUIENTE", "OBJETIVO", "CATEGORIA_ANTERIOR", "INTERACTUAR");
        tocar(30);
        tocar(35);
        esperar(439);
        comprobar();
        esperar(1);
        comprobar("BALIZA");
        tocar(40);
        iniciar(40, 40, ahora, 100);
        esperar(160);
        mover(40, 40, ahora, true);
        esperar(410);
        tocar(55);
        esperar(500);
        comprobar("AUTOMATICO"); // Ni disparo anticipado ni baliza residual.
        tocar(30);
        tocar(40);
        cancelar();
        esperar(500);
        comprobar();
        tocar(99);
        tocar(100);
        esperar(500);
        comprobar("SILENCIAR");
        tocar(100);
        iniciar(40, 120, ahora, 100);
        esperar(80);
        comprobar("+space");
        mover(40, 120, ahora, true);
        comprobar("-space");
        iniciar(40, 50, ahora, 100);
        mover(100, 50, ahora, true);
        comprobar("MIRAR_DERECHA");
        for (int[] d : new int[][] {{0, -90}, {0, 90}, {-90, 0}}) {
            iniciar(40, 50, ahora, 100, true, true);
            mover(40 + d[0], 50 + d[1], ahora, false);
            esperar(800);
            mover(40 + d[0], 50 + d[1], ahora, true);
        }
        comprobar("MIRAR_FRENTE", "MIRAR_DETRAS", "MIRAR_IZQUIERDA");
        // Ni el teléfono antiguo ni un disparo al mantener un solo dedo.
        for (int y : new int[]{50, 150, 250}) {
            for (boolean conduce : new boolean[]{true, false}) {
                iniciar(40, y, ahora, 100, true, conduce);
                esperar(700);
                mover(40, y, ahora, true);
                esperar(500);
                comprobar();
                toqueCalle(y, conduce);
                esperar(500);
                comprobar("SILENCIAR");
            }
        }
        for (int py : new int[]{50, 150, 250}) {
            iniciar(40, py, ahora, 100, true, false);
            dosDedos(50, py);
            esperar(720);
            mover(50, py, ahora, true);
        }
        comprobar("GPS", "MISION", "ESTADO");
        iniciar(40, 150, ahora, 100, true, false);
        dosDedos(50, 150);
        mover(50, 20, ahora, false);
        esperar(800);
        mover(50, 20, ahora, true);
        comprobar("AGACHARSE");
        barridoCalle(115, 70, 0, false);
        barridoCalle(184, -85, 0, false);
        barridoCalle(100, 5, -75, false);
        barridoCalle(199, 0, 60, false);
        comprobar("OBJETIVO", "ARMA", "AGACHARSE", "TIEMPO");
        Recarga recarga = new Recarga(96, 32);
        recarga.iniciar(40, 150, 0, 100);
        if (recarga.terminar(42, 151, 70)) throw new AssertionError("Un toque no recarga");
        recarga.iniciar(45, 157, 120, 100);
        if (!recarga.terminar(45, 158, 200) || recarga.terminar(45, 158, 201))
            throw new AssertionError("El doble toque recarga una sola vez");
        for (int i = 0; i < 7; ++i) {
            recarga.cancelar();
            recarga.iniciar(40, 150, 0, 100);
            recarga.terminar(42, 151, 70);
            float px = i == 0 ? 300 : 40;
            float py = i == 1 ? 99 : i == 2 ? 200 : 150;
            long inicio = i == 3 ? 650 : 140;
            recarga.iniciar(px, py, inicio, 100);
            if (i == 4) recarga.mover(180, 150);
            if (i == 5) recarga.cancelar();
            if (recarga.terminar(px, py, inicio + (i == 6 ? 720 : 40)))
                throw new AssertionError("Recarga accidental " + i);
        }
        VariosDedos varios = new VariosDedos();
        for (int alto : new int[]{20, 140, 260}) {
            int[][] gestos = {{70, 2}, {-80, 1}, {2, -60}, {3, 40}, {2, 2}};
            Accion[] esperado = {Accion.TELEFONO, Accion.LUGARES, Accion.RAPIDAS, Accion.ATRAS, null};
            for (int i = 0; i < gestos.length; i++) {
                varios.iniciar(3, 80, alto);
                if (varios.terminar(3, 80 + gestos[i][0], alto + gestos[i][1], 32) != esperado[i])
                    throw new AssertionError("Tres dedos, gesto " + i);
                if (varios.terminar(3, 190, alto, 32) != null) throw new AssertionError("Repetición");
                varios.iniciar(3, 180, alto);
                varios.iniciar(4, 80, alto);
                Accion aviso = i == 0 ? Accion.AVISO_SIGUIENTE : i == 1 ? Accion.AVISO_ANTERIOR : null;
                if (varios.terminar(4, 80 + gestos[i][0], alto + gestos[i][1], 32) != aviso)
                    throw new AssertionError("Cuatro dedos, gesto " + i);
                if (varios.terminar(3, 10, alto, 32) != null) throw new AssertionError("Gesto residual");
            }
        }
        varios.iniciar(3, 30, 100);
        varios.cancelar();
        if (varios.terminar(3, 210, 100, 32) != null) throw new AssertionError("Gesto cancelado");
        varios.iniciar(3, 30, 100);
        varios.iniciar(4, 80, 100);
        varios.iniciar(5, 100, 100);
        if (varios.terminar(4, 210, 100, 32) != null) throw new AssertionError("Demasiados dedos");
        probarVehiculo();
        // El paseo se mueve por pasos y no tiene disparador.
        arma = null;
        iniciar(0, 0, ahora);
        mover(-110, 0, ahora, false);
        esperar(580);
        mover(-110, 0, ahora, true);
        esperar(400);
        comprobar("+left", "+left", "+left", "-left");
        toque();
        iniciar(0, 0, ahora);
        esperar(140);
        comprobar();
        mover(0, 0, ahora, true);
        comprobar("CONTROLES");
        if (!pendientes.isEmpty()) throw new AssertionError();
    }

    public static void main(String[] args) {
        new PruebaCombateTactil().probar();
        System.out.println("Movimiento, combate, vehículos, piloto, radar, pausa y paseo verificados.");
    }
}
