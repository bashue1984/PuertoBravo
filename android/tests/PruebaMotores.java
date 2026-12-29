package org.puertobravo.mobile;

/** Prueba local sin altavoces ni dispositivo para los bucles y la palanca. */
public final class PruebaMotores {
    private static final class Salida implements Motores.Salida {
        Integer muestra;
        int n, cambios, paradas;
        float ultimoTono;
        public Integer pedir(String nombre) { return muestra; }
        public int iniciar(int id, float izq, float der, float tono) {
            ultimoTono = tono;
            return ++n;
        }
        public void cambiar(int flujo, float izq, float der, float tono) {
            if (flujo != 1) throw new AssertionError("Flujo sustituido");
            cambios++;
            ultimoTono = tono;
        }
        public void parar(int flujo) { paradas++; }
    }

    private static void comprobar(boolean valor) {
        if (!valor) throw new AssertionError();
    }

    public static void main(String[] args) {
        Salida s = new Salida();
        Motores m = new Motores(s);
        m.preparar();
        comprobar(m.poner(1, "coche", 1, 1, .5f));
        m.terminar();
        comprobar(s.n == 0 && m.ocupado("coche"));
        s.muestra = 4;
        for (int i = 0; i < 1000; ++i) {
            m.preparar();
            comprobar(m.poner(1, "coche", .5f, 1, 1 + i * .001f));
            m.terminar();
        }
        comprobar(s.n == 1 && s.paradas == 0 && s.cambios == 999 && s.ultimoTono > 1.99f);
        m.preparar();
        comprobar(m.poner(1, "barco", .5f, 1, 1));
        comprobar(m.poner(2, "barco", .2f, 1, 1));
        m.terminar();
        comprobar(!m.ocupado("coche") && s.n == 3 && s.paradas == 1);
        m.preparar();
        comprobar(m.poner(1, "barco", .5f, 1, 1));
        m.terminar();
        comprobar(s.paradas == 2 && m.ocupado("barco"));
        m.detener();
        m.detener();
        comprobar(!m.ocupado("barco") && s.paradas == 3);
        s.muestra = 0;
        m.preparar();
        comprobar(!m.poner(3, "formato_largo", 1, 1, 1));
        m.terminar();
        comprobar(!m.ocupado("formato_largo") && s.n == 3);
        comprobar(Palanca.direccion(28, 0, 32, null) == null);
        comprobar("up".equals(Palanca.direccion(0, -33, 32, null)));
        comprobar("up".equals(Palanca.direccion(33, -32, 32, "up")));
        comprobar("right".equals(Palanca.direccion(50, -32, 32, "up")));
        comprobar("left".equals(Palanca.direccion(-50, 0, 32, "right")));
        comprobar("down".equals(Palanca.direccion(-1, 52, 32, "left")));
        comprobar(Palanca.direccion(10, 0, 32, "right") == null);
        System.out.println("Motor continuo, cambio, parada y dirección táctil correctos");
    }
}
