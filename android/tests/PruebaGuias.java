package org.puertobravo.mobile;

import java.util.HashMap;
import java.util.Map;

public final class PruebaGuias implements Guias.Salida {
    private int siguiente;
    private final Map<Integer, Float> niveles = new HashMap<>();

    public int tocar(int id, float izq, float der, float tono) {
        if (id == 1) assert izq > 0 && der == 0;
        if (id == 2) assert izq < .00001f && der > 0;
        ajustar(++siguiente, izq, der);
        return siguiente;
    }

    public void ajustar(int flujo, float izq, float der) {
        niveles.put(flujo, (float)Math.hypot(izq, der));
    }

    public void parar(int flujo) { niveles.remove(flujo); }

    private void probar() {
        Guias g = new Guias(this);
        g.tocar(0, "radar", 320, 1, .8f, -1, 1);
        assert niveles.size() == 1 && niveles.get(1) == .5f;
        g.tocar(100, "radar", 320, 2, .25f, 1, 1);
        assert niveles.size() == 1 && niveles.get(2) == .25f;
        for (int n = 0; n < 500; n++) {
            g.tocar(100 + n, "baliza" + (n % 4), 500, 3, 1, 0, 1);
            float suma = 0;
            for (float nivel : niveles.values()) suma += nivel;
            assert suma <= .72001f && niveles.size() <= 5 : suma;
            if (n == 340) niveles.remove(2);  // 100 + duración de 320 ms y cola de 20 ms.
        }
        g.detener();
        assert niveles.isEmpty();
        g.tocar(600, "mision", 230, 3, .15f, 0, 1);
        assert Math.abs(niveles.get(siguiente) - .15f) < .0001;
    }

    public static void main(String[] args) {
        new PruebaGuias().probar();
        System.out.println("Radar, balizas y misiones sin picos por superposición.");
    }
}
