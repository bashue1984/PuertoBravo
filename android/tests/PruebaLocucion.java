package org.puertobravo.mobile;

import java.util.List;

/** Reloj y motores controlados para probar fallos sin Android ni altavoces. */
public final class PruebaLocucion {
    private static void comprobar(boolean valor) {
        if (!valor) throw new AssertionError();
    }

    private static final class Servicio implements Locucion.Motor {
        String texto, turno, paquete;
        boolean cerrado, parado, reintento, interrumpe;
        Locucion.Canal canal;
        public void decir(String texto, String turno, boolean interrumpir, Locucion.Canal canal) {
            this.canal = canal;
            comprobar(!cerrado);
            interrumpe = interrumpir;
            this.texto = texto;
            this.turno = turno;
        }
        public void parar() { parado = true; }
        public void cerrar() { cerrado = true; }
    }

    private static final class Voz extends Locucion {
        Servicio actual;
        Runnable plazo;
        int intentos;
        long alarmaMs;
        @Override int velocidad(Canal canal) { return canal == Canal.GPS ? 50 : 100; }
        Voz(int[] avisos) { super(10, () -> avisos[0]++, () -> avisos[1]++); }
        Servicio abrir(String paquete, boolean reintento) {
            intentos++;
            actual = new Servicio();
            actual.paquete = paquete;
            actual.reintento = reintento;
            return actual;
        }
        void programar(Runnable tarea, long ms) {
            comprobar(plazo == null && ms > 0 && ms < 20000);
            alarmaMs = ms;
            plazo = tarea;
        }
        void cancelar(Runnable tarea) {
            comprobar(tarea == plazo);
            plazo = null;
        }
        void vencer() { plazo.run(); }
    }

    private static void inicioLento() {
        int[] avisos = {0, 0};
        Voz voz = new Voz(avisos);
        voz.decir("inicio", true);
        Servicio frio = voz.actual;
        voz.vencer();
        comprobar(frio.cerrado);
        voz.decir("opción", true);
        voz.vencer();
        voz.conectado(frio, true, false);
        comprobar(!voz.disponible() && frio.texto == null);
        voz.conectado(voz.actual, true, false);
        comprobar(voz.actual.reintento && "opción".equals(voz.actual.texto));
        voz.reintentar();
        comprobar(voz.intentos == 2);
        String viejo = voz.actual.turno;
        Runnable plazo = voz.plazo;
        voz.decir("siguiente", true);
        voz.error(viejo);
        voz.inicio(viejo);
        voz.fin(viejo);
        comprobar(voz.plazo == plazo && "siguiente".equals(voz.actual.texto));
        voz.callar();
        voz.error(voz.actual.turno);
        comprobar(voz.actual.parado && voz.plazo == null && avisos[0] == 0);
    }

    private static void agotamientoYReintento() {
        int[] avisos = {0, 0};
        Voz voz = new Voz(avisos);
        voz.decir("ayuda", true);
        voz.conectado(voz.actual, true, false);
        voz.vencer(); // speak aceptado sin onStart.
        voz.vencer();
        voz.conectado(voz.actual, true, false);
        comprobar("ayuda".equals(voz.actual.texto));
        voz.inicio(voz.actual.turno);
        voz.error(voz.actual.turno);
        voz.error(voz.actual.turno);
        voz.decir("volver", true);
        comprobar(!voz.disponible() && voz.plazo == null && avisos[0] == 1 && voz.intentos == 2);
        voz.reintentar();
        voz.conectado(voz.actual, true, false);
        comprobar("volver".equals(voz.actual.texto) && avisos[1] == 0);
        voz.inicio(voz.actual.turno);
        voz.fin(voz.actual.turno);
        comprobar(avisos[1] == 1 && voz.plazo == null);
        voz.decir("guardado", true);
        voz.error(voz.actual.turno);
        voz.cerrar();
        comprobar(voz.plazo == null && !voz.disponible());
    }

    private static void idioma() {
        int[] avisos = {0, 0};
        Voz voz = new Voz(avisos);
        voz.decir("menú", true);
        voz.motores(voz.actual, "a", List.of("a", "b"));
        voz.conectado(voz.actual, true, true);
        voz.vencer();
        comprobar("b".equals(voz.actual.paquete));
        voz.conectado(voz.actual, false, false);
        voz.vencer();
        comprobar("a".equals(voz.actual.paquete));
        voz.conectado(voz.actual, true, true);
        voz.inicio(voz.actual.turno);
        comprobar(avisos[0] == 1 && voz.disponible());
        String viejo = voz.actual.turno;
        voz.cerrar();
        voz.decir("idioma", true);
        voz.conectado(voz.actual, true, false);
        voz.error(viejo);
        voz.inicio(voz.actual.turno);
        comprobar(avisos[1] == 1 && voz.disponible());
    }

    private static void fragmentos() {
        Voz voz = new Voz(new int[2]);
        voz.decir("123456789🔔", true);
        voz.decir("fin", false);
        voz.conectado(voz.actual, true, false);
        comprobar("123456789".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar("🔔".equals(voz.actual.texto));
        voz.inicio(voz.actual.turno);
        voz.vencer(); // onStart sin onDone.
        voz.vencer();
        voz.conectado(voz.actual, true, false);
        comprobar("🔔".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar("fin".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar(voz.plazo == null);
    }

    private static void avisosDelReloj() {
        Voz voz = new Voz(new int[2]);
        String frase = "123456789🔔";
        voz.decir(frase, true);
        voz.decir(frase, false);
        voz.conectado(voz.actual, true, false);
        String turno = voz.actual.turno;
        voz.inicio(turno);
        Runnable plazo = voz.plazo;
        voz.decir("aviso", false);
        comprobar(turno.equals(voz.actual.turno) && plazo == voz.plazo);
        voz.fin(turno);
        comprobar("🔔".equals(voz.actual.texto) && !voz.actual.interrumpe);
        voz.decir("aviso", false);
        voz.decir(frase, false); // El mensaje completo se repite durante el segundo fragmento.
        voz.fin(voz.actual.turno);
        comprobar("aviso".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar(voz.plazo == null);
    }

    private static void repetirEntreFragmentos() {
        Voz voz = new Voz(new int[2]);
        String frase = "Continúe hacia la plaza";
        voz.decir(frase, false);
        voz.conectado(voz.actual, true, false);
        comprobar("Continúe ".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        String turno = voz.actual.turno;
        voz.inicio(turno);
        comprobar("hacia la ".equals(voz.actual.texto));
        voz.decir("aviso", false);
        voz.decir(frase, true); // Repetir es una orden expresa, aunque coincida el texto.
        voz.fin(turno);
        comprobar("Continúe ".equals(voz.actual.texto) && voz.actual.interrumpe);
        voz.fin(voz.actual.turno);
        comprobar("hacia la ".equals(voz.actual.texto) && !voz.actual.interrumpe);
        voz.fin(voz.actual.turno);
        comprobar("plaza".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar(voz.plazo == null);
    }

    private static void rafagaYNavegacion() {
        Voz voz = new Voz(new int[2]);
        voz.decir("ayuda", true);
        voz.conectado(voz.actual, true, false);
        String turno = voz.actual.turno;
        voz.inicio(turno);
        for (int i = 0; i < 500; i++) voz.decir("aviso " + i, false, Locucion.Canal.GPS);
        comprobar(turno.equals(voz.actual.turno));
        voz.fin(turno);
        comprobar("aviso 499".equals(voz.actual.texto) && !voz.actual.interrumpe);
        comprobar(voz.actual.canal == Locucion.Canal.GPS);
        turno = voz.actual.turno;
        voz.inicio(turno);
        voz.decir("sobra", false);
        voz.decir("menú", true);
        voz.error(turno);
        voz.fin(turno);
        comprobar("menú".equals(voz.actual.texto) && voz.actual.interrumpe);
        voz.fin(voz.actual.turno);
        comprobar(voz.plazo == null);
    }

    private static void sinMotor() {
        int[] avisos = {0, 0};
        Voz voz = new Voz(avisos);
        voz.decir("menú", true);
        voz.conectado(voz.actual, false, false);
        voz.vencer();
        voz.conectado(voz.actual, false, false);
        comprobar(avisos[0] == 1 && voz.plazo == null && !voz.disponible());
        voz.cerrar();
        voz.decir("volver", true);
        Servicio anterior = voz.actual;
        voz.cerrar();
        voz.conectado(anterior, true, false);
        comprobar(voz.plazo == null && anterior.texto == null && avisos[1] == 0);
        voz.decir("menú", true);
        voz.motores(voz.actual, "a", List.of("b", "a", "b"));
        voz.conectado(voz.actual, true, true);
        voz.vencer();
        voz.conectado(voz.actual, true, false);
        voz.inicio(voz.actual.turno);
        comprobar("b".equals(voz.actual.paquete) && avisos[1] == 1);
        voz.cambiarIdioma();
        voz.decir("idioma", true);
        voz.conectado(voz.actual, true, true);
        voz.inicio(voz.actual.turno);
        comprobar(avisos[0] == 2);
    }

    private static void motoresPorCanal() {
        List<String> lista = List.of("sistema", "personal", "otro");
        comprobar(Locucion.ruta("", "", "sistema", lista) == null);
        comprobar(Locucion.ruta("personal", "personal", "sistema", lista) == null);
        comprobar(Locucion.ruta("personal", "ausente", "sistema", lista) == null);
        comprobar("sistema".equals(Locucion.ruta("personal", "*", "sistema", lista)));
        comprobar("otro".equals(Locucion.ruta("personal", "otro", "sistema", lista)));

        int[] avisos = {0, 0};
        Voz menu = new Voz(avisos), gps = new Voz(avisos), sucesos = new Voz(avisos);
        menu.configurarMotor("personal", null);
        gps.configurarMotor("sistema", menu);
        sucesos.configurarMotor("otro", menu);
        gps.preparar(); // Aún no hay indicaciones que leer.
        gps.conectado(gps.actual, true, false);
        comprobar(gps.plazo == null && gps.disponible() && !gps.ocupada());
        gps.decir("norte", false, Locucion.Canal.GPS);
        gps.inicio(gps.actual.turno);
        sucesos.decir("alerta", false, Locucion.Canal.AVISOS);
        sucesos.conectado(sucesos.actual, true, false);
        sucesos.inicio(sucesos.actual.turno);
        menu.decir("navegar", true);
        menu.conectado(menu.actual, true, false);
        menu.inicio(menu.actual.turno);
        comprobar("personal".equals(menu.motorActivo()) && "otro".equals(sucesos.motorActivo()));
        comprobar("personal".equals(menu.actual.paquete) && "navegar".equals(menu.actual.texto));
        comprobar(gps.ocupada() && sucesos.ocupada() && !gps.actual.parado && !sucesos.actual.parado);
        menu.fin(menu.actual.turno);
        comprobar(!menu.ocupada() && gps.ocupada() && sucesos.ocupada());
        menu.decir("menú", true);
        sucesos.error(sucesos.actual.turno);
        comprobar(sucesos.agotada() && "menú".equals(menu.actual.texto));
        menu.fin(menu.actual.turno);
        comprobar("alerta".equals(menu.actual.texto) && menu.actual.canal == Locucion.Canal.AVISOS);
        menu.fin(menu.actual.turno);
        comprobar(!menu.ocupada() && avisos[0] == 0);
        gps.cerrar();
        gps.decir("gira", true, Locucion.Canal.GPS);
        gps.conectado(gps.actual, false, false);
        comprobar("gira".equals(menu.actual.texto) && menu.actual.canal == Locucion.Canal.GPS);
        menu.fin(menu.actual.turno);
        gps.decir("sur", false, Locucion.Canal.GPS);
        comprobar("sur".equals(menu.actual.texto));
        menu.cerrar();
        menu.decir("guardar", true);
        menu.conectado(menu.actual, false, false);
        menu.vencer();
        comprobar(menu.actual.paquete == null);
        menu.motores(menu.actual, "sistema", lista);
        menu.conectado(menu.actual, true, false);
        comprobar("guardar".equals(menu.actual.texto) && "sistema".equals(menu.motorActivo()));
    }

    public static void main(String[] args) {
        Voz voz = new Voz(new int[2]);
        voz.decir("primero", true);
        voz.conectado(voz.actual, true, false);
        voz.inicio(voz.actual.turno);
        voz.decir("segundo", false);
        voz.decir("tercero", false);
        voz.fin(voz.actual.turno);
        comprobar("segundo".equals(voz.actual.texto));
        voz.fin(voz.actual.turno);
        comprobar("tercero".equals(voz.actual.texto));
        voz.decir("gira", false, Locucion.Canal.GPS);
        voz.decir("peligro", false, Locucion.Canal.AVISOS);
        voz.decir("sigue", false, Locucion.Canal.GPS);
        voz.fin(voz.actual.turno);
        comprobar("peligro".equals(voz.actual.texto) && voz.actual.canal == Locucion.Canal.AVISOS);
        voz.fin(voz.actual.turno);
        comprobar("sigue".equals(voz.actual.texto) && voz.actual.canal == Locucion.Canal.GPS);
        voz.decir("menú", true);
        comprobar(voz.actual.canal == Locucion.Canal.PRINCIPAL && voz.actual.interrumpe);
        for (String paso : List.of("calle:pulsar:up", "pulsar:shift+left", "tecla:right", "soltar:up", "sur", "tick"))
            comprobar(!Locucion.interrumpe(paso, true));
        comprobar(Locucion.interrumpe("tecla:up", false));
        comprobar(Locucion.interrumpe("calle:tecla:q", true));
        comprobar(Locucion.velocidadValida(49) == 100 && Locucion.velocidadValida(1001) == 100);
        for (int i = 50; i <= 1000; i++) comprobar(Locucion.velocidadValida(i) == i);
        motoresPorCanal();
        Voz lenta = new Voz(new int[2]);
        comprobar(!lenta.ocupada());
        lenta.decir("salida", true, Locucion.Canal.GPS);
        comprobar(lenta.ocupada());
        lenta.conectado(lenta.actual, true, false);
        lenta.inicio(lenta.actual.turno);
        comprobar(lenta.alarmaMs == 13600);
        lenta.decir("salida", false, Locucion.Canal.AVISOS);
        lenta.fin(lenta.actual.turno);
        lenta.inicio(lenta.actual.turno);
        comprobar(lenta.ocupada() && lenta.alarmaMs == 11800);
        lenta.fin(lenta.actual.turno);
        comprobar(!lenta.ocupada());
        lenta.decir("salida", true);
        lenta.callar();
        comprobar(!lenta.ocupada());
        inicioLento();
        agotamientoYReintento();
        idioma();
        fragmentos();
        avisosDelReloj();
        repetirEntreFragmentos();
        rafagaYNavegacion();
        sinMotor();
        System.out.println("Voz local, esperas, recuperación y descarte de respuestas tardías correctos");
    }
}
