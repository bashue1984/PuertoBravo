package org.puertobravo.mobile;

import java.util.ArrayList;
import java.util.List;

/** Repaso táctil. Un aviso nuevo no desplaza el cursor durante el repaso. */
final class HistorialAvisos {
    private static final int MAXIMO = 300;
    private static final long PAUSA = 20000;
    private final List<String> textos = new ArrayList<>();
    private int cursor;
    private long hasta;

    void clear() {
        textos.clear();
        cursor = 0;
        hasta = 0;
    }
    boolean isEmpty() { return textos.isEmpty(); }
    List<String> recientes() { return textos.subList(Math.max(0, textos.size()-30), textos.size()); }

    void guardar(String texto, long ahora) {
        if (texto.isEmpty() || (!textos.isEmpty() && texto.equals(textos.get(textos.size()-1)))) return;
        if (textos.size() == MAXIMO) {
            textos.remove(0);
            cursor = Math.max(0, cursor-1);
        }
        textos.add(texto);
        if (ahora >= hasta) cursor = textos.size()-1;
    }

    String repasar(int paso, long ahora, String vacio, String primero, String ultimo) {
        if (textos.isEmpty()) return vacio;
        int nuevo = cursor + paso;
        cursor = Math.max(0, Math.min(textos.size()-1, nuevo));
        hasta = cursor == textos.size()-1 ? 0 : ahora + PAUSA;
        String borde = nuevo < 0 ? primero : nuevo > cursor ? ultimo : "";
        return (borde.isEmpty() ? "" : borde + ". ") + textos.get(cursor);
    }
}
