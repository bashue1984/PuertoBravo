package org.puertobravo.mobile;

public final class PruebaHistorial {
    private static void comprobar(String esperado, HistorialAvisos h, int paso, long ahora) {
        String texto = h.repasar(paso, ahora, "vacío", "primero", "último");
        if (!esperado.equals(texto)) throw new AssertionError(texto);
    }
    public static void main(String[] args) {
        HistorialAvisos h = new HistorialAvisos();
        comprobar("vacío", h, -1, 0);
        h.guardar("uno", 1);
        h.guardar("dos", 2);
        h.guardar("dos", 3);
        comprobar("uno", h, -1, 4);
        comprobar("primero. uno", h, -1, 5);
        h.guardar("tres", 6);
        comprobar("dos", h, 1, 7);
        comprobar("tres", h, 1, 8);
        comprobar("último. tres", h, 1, 9);
        comprobar("dos", h, -1, 10);
        h.guardar("cuatro", 20011);
        comprobar("tres", h, -1, 20012);
        for(int i=0; i<300; ++i) h.guardar("aviso " + i, 50000+i);
        if(h.recientes().size()!=30 || !"aviso 270".equals(h.recientes().get(0))) throw new AssertionError();
        comprobar("aviso 298", h, -1, 51000);
        h.guardar("aviso 300", 51001);
        comprobar("aviso 297", h, -1, 51002);
        h.clear();
        comprobar("vacío", h, 1, 52000);
        System.out.println("Repaso de avisos, bordes, borrado y desplazamiento correctos.");
    }
}
