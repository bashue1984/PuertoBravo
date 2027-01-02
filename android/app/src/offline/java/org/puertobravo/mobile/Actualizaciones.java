package org.puertobravo.mobile;

import java.util.function.BiConsumer;

/** Sin acceso de red ni instalador en las compilaciones de tienda y depuración. */
final class Actualizaciones {
    Actualizaciones(PuertoBravo juego) {}
    boolean disponible() { return false; }
    String estado() { return ""; }
    void acciones(BiConsumer<String, Runnable> agregar) {}
    void cerrar() {}
}
