package org.puertobravo.mobile;

import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CompoundButton;
import java.util.ArrayList;
import java.util.List;

/** Un cursor por ventana. El gesto se aplica al botón leído, sin depender de sus coordenadas. */
final class Gestos {
    private final PuertoBravo juego;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final int distancia, tolerancia;
    private static final int POR_PAGINA = 3;
    private final Rect visible = new Rect();
    private final int[] posicion = new int[2];
    private boolean explorando, dosDedos;
    private Button bajoDedo;
    private final List<Button> base = new ArrayList<>(), modal = new ArrayList<>();
    private Button principal, dialogo;
    private View ventana, raizActual, opcionesActuales;
    private Button elegidaPendiente;
    private boolean controles, reconstruir;
    private final CombateTactil calle;
    private final CombateTactil.Recarga recarga;
    private final CombateTactil.VariosDedos varios = new CombateTactil.VariosDedos();
    private boolean recogiendo;
    private boolean movimiento, recibido, sostenido, deslizado;
    private float x, y;
    private static final int PLAZO_DOBLE = 440;
    private long anterior = -1;
    private final Runnable confirmarToque = this::toqueSimple;
    private String rumbo;
    private final Runnable mantener = () -> mantener();
    private final Runnable seguir = () -> seguir();

    Gestos(PuertoBravo juego, Controles c) {
        this.juego = juego;
        distancia = c.dp(32);
        tolerancia = c.dp(15);
        recarga = new CombateTactil.Recarga(c.dp(96), distancia);
        calle = new CombateTactil(distancia, tolerancia, c.dp(96)) {
            @Override void programar(Runnable tarea, long ms) { ui.postDelayed(tarea, ms); }
            @Override void quitar(Runnable tarea) { ui.removeCallbacks(tarea); }
            @Override String ataque() { return juego.enHistoria() ? juego.teclaAtaque() : null; }
            @Override boolean pulsar(String tecla) { return juego.paso(tecla, true); }
            @Override void soltar(String tecla) { juego.finPaso(tecla); }
            @Override void ejecutar(Accion accion) {
                if (!moviendo() || !juego.puedeCaminar()) return;
                switch (accion) {
                    case SILENCIAR: silenciar(); break;
                    case RAPIDAS: juego.rapidas(); break;
                    case INTERACTUAR: juego.interactuar(); break;
                    case OBJETIVO: if (juego.enHistoria()) juego.objetivo(); break;
                    case ARMA: juego.navegar("comma"); break;
                    case AGACHARSE: juego.navegar("x"); break;
                    case TIEMPO: juego.navegar("backspace"); break;
                    case RADAR_ANTERIOR: juego.navegar("shift+tab"); break;
                    case RADAR_SIGUIENTE: juego.navegar("tab"); break;
                    case BALIZA: juego.navegar("b"); break;
                    case AUTOMATICO: juego.navegar("u"); break;
                    case VEHICULO: if (juego.accesoVehiculo()) juego.navegar("f"); break;
                    case CATEGORIA_ANTERIOR: juego.navegar("shift+f6"); break;
                    case CATEGORIA_SIGUIENTE: juego.navegar("f6"); break;
                    case MIRAR_FRENTE: juego.navegar("mirar:w"); break;
                    case MIRAR_DETRAS: juego.navegar("mirar:s"); break;
                    case MIRAR_IZQUIERDA: juego.navegar("mirar:a"); break;
                    case MIRAR_DERECHA: juego.navegar("mirar:d"); break;
                    case INVENTARIO: juego.navegar("pie:i"); break;
                    case UBICACION: juego.navegar("pie:c"); break;
                    case PERRO: juego.navegar("pie:y"); break;
                    case MENU_PERRO: juego.navegar("pie:shift+y"); break;
                    case GPS: juego.navegar("g"); break;
                    case MISION: juego.navegar("o"); break;
                    case ESTADO: juego.navegar("v"); break;
                    case TURNO: if (juego.conduciendo()) juego.navegar("turno"); break;
                    case VELOCIDAD: if (juego.conduciendo()) juego.navegar("velocidad"); break;
                    case VENTANILLAS: if (juego.conduciendo()) juego.navegar("ventanillas"); break;
                    case RADIO: if (juego.conduciendo()) juego.navegar("radio"); break;
                    case PERFIL_PILOTO: if (juego.conduciendo()) juego.navegar("shift+y"); break;
                    case ATRAS: juego.retroceder(); break;
                    case CONTROLES: alternarMovimiento(); break;
                }
            }
        };
    }

    private void recoger(View v, List<Button> botones) {
        if (v == null || v.getVisibility() != View.VISIBLE || !v.isEnabled()) return;
        if (v instanceof Button && v.isClickable()) botones.add((Button)v);
        if (v instanceof ViewGroup) {
            ViewGroup grupo = (ViewGroup)v;
            for (int i = 0; i < grupo.getChildCount(); i++) recoger(grupo.getChildAt(i), botones);
        }
    }

    private static void mostrarTodos(List<Button> lista) {
        for (Button b : lista) b.setVisibility(View.VISIBLE);
    }

    void pantalla(View raiz, View acciones, Button elegida) {
        raizActual = raiz;
        opcionesActuales = acciones;
        // Un resultado que llega bajo un diálogo no debe cambiar sus controles.
        reconstruir = ventana != null;
        if (reconstruir) {
            elegidaPendiente = elegida;
            return;
        }
        elegidaPendiente = null;
        if (!juego.puedeCaminar() || !juego.navegacionHablada()) suspender();
        else if (!movimiento) {
            cancelar();
            movimiento = !controles;
        }
        if (principal != null) principal.setSelected(false);
        // Volver a recoger toda la lista, incluidas las páginas que no están a la vista.
        mostrarTodos(base);
        base.clear();
        juego.presentarControles();
        if (movimiento) {
            principal = null;
            juego.indicador("", true);
            return;
        }
        // Primero las elecciones de la partida, después la cruceta y los controles permanentes.
        recoger(acciones, base);
        List<Button> todos = new ArrayList<>();
        recoger(raiz, todos);
        for (Button b : todos) if (!base.contains(b)) base.add(b);
        // En toque directo la ayuda para cambiar de modo no desplaza el primer elemento del juego.
        juego.ordenPortada(base);
        principal = base.contains(elegida) ? elegida : base.isEmpty() ? null : base.get(0);
        if (ventana == null) marcar();
    }

    void abrir(View raiz) {
        cancelar();
        if (principal != null) principal.setSelected(false);
        ventana = raiz;
        mostrarTodos(modal);
        modal.clear();
        recoger(raiz, modal);
        dialogo = modal.isEmpty() ? null : modal.get(0);
        marcar();
    }

    void cerrar(View raiz) {
        if (ventana != raiz) return;
        cancelar();
        modal.clear();
        ventana = null;
        dialogo = null;
        if (reconstruir) pantalla(raizActual, opcionesActuales, elegidaPendiente);
        else {
            juego.presentarControles();
            if (movimiento) juego.indicador("", true);
            else marcar();
        }
    }

    private List<Button> botones() { return ventana == null ? base : modal; }
    Button actual() { return ventana == null ? principal : dialogo; }
    boolean moviendo() { return movimiento && ventana == null; }

    private void marcar() {
        Button b = actual();
        if (b == null) return;
        if (juego.usaGestos()) {
            List<Button> lista = botones();
            int indice = lista.indexOf(b);
            // Mantener tres opciones estables bajo el dedo hasta pasar de página.
            int inicio = indice / POR_PAGINA * POR_PAGINA;
            for (int i = 0; i < lista.size(); i++) {
                Button opcion = lista.get(i);
                opcion.setVisibility(i >= inicio && i < inicio + POR_PAGINA ? View.VISIBLE : View.GONE);
            }
            if (ventana == null) juego.indicador(posicion(b), false);
        }
        b.setSelected(juego.navegacionHablada());
        if (b.isSelected()) b.post(() -> {
            if (b == actual() && b.isAttachedToWindow() && b.isSelected())
                b.requestRectangleOnScreen(new Rect(0, 0, b.getWidth(), b.getHeight()), true);
        });
    }

    private String posicion(Button b) {
        // El índice de la etiqueta fila:serie:índice es absoluto. Los botones de
        // paginación, la cruceta y los atajos no forman parte del menú del juego.
        int numero = botones().indexOf(b) + 1, total = botones().size();
        if (ventana == null && juego.totalFilas() > 0 && b.getTag() instanceof String) {
            String clave = (String)b.getTag();
            if (clave.startsWith("fila:")) {
                numero = Integer.parseInt(clave.substring(clave.lastIndexOf(':') + 1)) + 1;
                total = juego.totalFilas();
            }
        }
        return numero + " " + Idioma.t("of") + " " + total;
    }

    String etiqueta() {
        Button b = actual();
        if (b == null) return "";
        String estado = b instanceof CompoundButton ? (((CompoundButton)b).isChecked() ? ", " + Idioma.t("on") : ", " + Idioma.t("off")) : "";
        String ayuda = juego.ayudaFila(b.getTag());
        return b.getText() + estado + "." + (juego.contarOpciones() ? " " + posicion(b) + "." : "")
            + (ayuda.isEmpty() ? "" : " " + ayuda);
    }

    void foco() {
        if (moviendo()) {
            juego.avisoMovimiento();
            return;
        }
        Log.i("PuertoBravo", "Spoken gesture focus");
        juego.leerControl(etiqueta());
    }

    private void avanzar(int paso) {
        if (ventana == null && juego.navegarMenu(paso)) return;
        List<Button> lista = botones();
        if (lista.isEmpty()) return;
        elegir(Math.floorMod(lista.indexOf(actual())+paso, lista.size()));
    }

    private void elegir(int i) {
        List<Button> lista = botones();
        Object clave = lista.get(i).getTag();
        if (ventana == null && clave instanceof String && ((String)clave).startsWith("fila:")
                && !juego.seleccionar((String)clave)) return;
        Button b = actual();
        if (b != null) b.setSelected(false);
        if (ventana == null) principal = lista.get(i);
        else dialogo = lista.get(i);
        marcar();
        foco();
    }

    Button botonEn(MotionEvent e) {
        // Los cuadros de diálogo tienen su propio origen de ventana. Usar coordenadas de pantalla.
        for (Button b : botones()) {
            if (!b.isShown() || !b.getLocalVisibleRect(visible)) continue;
            b.getLocationOnScreen(posicion);
            if (visible.contains((int)e.getRawX()-posicion[0], (int)e.getRawY()-posicion[1])) return b;
        }
        return null;
    }

    private void explorar(MotionEvent e) {
        Button b = botonEn(e);
        if (b == bajoDedo) return;
        bajoDedo = b;
        if (b == null) return;
        if (b == actual()) foco();
        else elegir(botones().indexOf(b));
    }

    void barrido(float dx, float dy) {
        if (Math.abs(dx) > Math.abs(dy)) avanzar(dx > 0 ? 1 : -1);
        else if (dy > 0) juego.retroceder();
        else if (ventana == null) juego.rapidas();
        else juego.instrucciones();
    }

    void alternarMovimiento() {
        if (!juego.puedeCaminar() || !juego.navegacionHablada() || ventana != null) return;
        cancelar();
        controles = movimiento;
        movimiento = !controles;
        pantalla(raizActual, opcionesActuales, null);
        if (movimiento) juego.avisoMovimiento();
        else juego.leerControl(Idioma.t("Controls.") + " " + etiqueta());
    }

    private void mantener() {
        if (!recibido || deslizado || explorando) return;
        anterior = -1;
        sostenido = true;
        if (ventana == null && juego.enPortada()) juego.recuperarGestos();
        else if (ventana == null && juego.puedeCaminar()) alternarMovimiento();
        else juego.instrucciones();
    }

    private void seguir() {
        if (!recibido || rumbo == null || !dosDedos || !juego.puedeCaminar()) return;
        sostenido = true;
        if (juego.paso(rumbo, true)) ui.postDelayed(seguir, 285);
    }

    private void soltar() {
        ui.removeCallbacks(seguir);
        ui.removeCallbacks(mantener);
        if (rumbo != null) juego.finPaso(rumbo);
        dosDedos = false;
        sostenido = false;
        explorando = false;
        bajoDedo = null;
        rumbo = null;
        recibido = false;
    }

    void cancelar() {
        recarga.cancelar();
        cancelarOtros();
    }

    private void cancelarOtros() {
        recogiendo = false;
        varios.cancelar();
        calle.cancelar();
        soltar();
        ui.removeCallbacks(confirmarToque);
        anterior = -1;
    }

    void suspender() {
        cancelar();
        controles = movimiento = false;
    }

    void silenciar() { juego.silenciarLectura(); }

    private void toqueSimple() {
        if (anterior < 0) return;
        anterior = -1;
        silenciar();
    }

    private void toque(long t) {
        if (anterior < 0 || t-anterior > PLAZO_DOBLE) {
            // No cortar el resultado de una selección con el primer toque del doble.
            anterior = t;
            ui.postAtTime(confirmarToque, t + PLAZO_DOBLE);
            return;
        }
        anterior = -1;
        activar();
    }

    void activar() {
        Button b = actual();
        if (b == null || !b.isAttachedToWindow() || !b.isEnabled() || !b.isShown()) return;
        if (ventana == null && b.getTag() instanceof String && ((String)b.getTag()).startsWith("fila:")
                && juego.confirmarMenu()) return;
        b.performClick();
        if (b instanceof CompoundButton && b == actual()) foco();
    }

    private boolean partida(MotionEvent e) {
        int tipo = e.getActionMasked();
        int dedos = e.getPointerCount();
        if (!juego.puedeCaminar() || dedos > 2 || tipo == MotionEvent.ACTION_CANCEL) {
            calle.cancelar();
        } else if (tipo == MotionEvent.ACTION_DOWN) {
            float limite = juego.admiteRadar() ? juego.getWindow().getDecorView().getHeight() / 3f : 0;
            calle.iniciar(e.getX(), e.getY(), e.getEventTime(), limite, juego.accesoVehiculo(), juego.conduciendo());
        } else {
            float px = dedos == 2 ? (e.getX(0) + e.getX(1)) / 2 : e.getX();
            float py = dedos == 2 ? (e.getY(0) + e.getY(1)) / 2 : e.getY();
            if (tipo == MotionEvent.ACTION_POINTER_DOWN) calle.dosDedos(px, py);
            else if (tipo == MotionEvent.ACTION_MOVE || tipo == MotionEvent.ACTION_POINTER_UP
                    || tipo == MotionEvent.ACTION_UP)
                calle.mover(px, py, e.getEventTime(), tipo != MotionEvent.ACTION_MOVE);
        }
        return true;
    }

    private static float centro(MotionEvent e, boolean horizontal) {
        float total = 0;
        for (int i = 0; i < e.getPointerCount(); i++) total += horizontal ? e.getX(i) : e.getY(i);
        return total / e.getPointerCount();
    }

    boolean procesar(MotionEvent e) {
        int tipo = e.getActionMasked();
        int dedos = e.getPointerCount();
        if (tipo == MotionEvent.ACTION_DOWN) recogiendo = false;
        boolean combate = moviendo() && juego.puedeCaminar() && juego.enHistoria() && juego.admiteRadar()
                && !juego.enOrbita();
        if (!combate || tipo == MotionEvent.ACTION_CANCEL || dedos > 3
                || (!recogiendo && tipo == MotionEvent.ACTION_UP)) recarga.cancelar();
        if (tipo == MotionEvent.ACTION_POINTER_DOWN && dedos >= 3) {
            if (!recogiendo) cancelarOtros();
            else if (dedos == 3) return true;
            recogiendo = true;
            varios.iniciar(dedos, centro(e, true), centro(e, false));
            if (combate && dedos == 3)
                recarga.iniciar(centro(e, true), centro(e, false), e.getDownTime(),
                    juego.getWindow().getDecorView().getHeight() / 3f);
            return true;
        }
        if (recogiendo) {
            if (tipo == MotionEvent.ACTION_MOVE && dedos == 3) recarga.mover(centro(e, true), centro(e, false));
            if (tipo == MotionEvent.ACTION_CANCEL || tipo == MotionEvent.ACTION_UP) {
                varios.cancelar();
                recogiendo = false;
            }
            if (tipo == MotionEvent.ACTION_POINTER_UP && dedos >= 3) {
                CombateTactil.Accion orden = varios.terminar(dedos, centro(e, true), centro(e, false), distancia);
                if (orden != null) recarga.cancelar();
                else if (combate && dedos == 3 && recarga.terminar(centro(e, true), centro(e, false), e.getEventTime()))
                    juego.accesoHistoria("pie:r");
                if (orden == CombateTactil.Accion.AVISO_SIGUIENTE) juego.historialAviso(1);
                else if (orden == CombateTactil.Accion.AVISO_ANTERIOR) juego.historialAviso(-1);
                else if (orden == CombateTactil.Accion.ATRAS) juego.retroceder();
                else if (ventana == null && orden == CombateTactil.Accion.RAPIDAS) juego.rapidas();
                else if (ventana == null && juego.puedeCaminar() && juego.enHistoria()) {
                    if (orden == CombateTactil.Accion.TELEFONO) juego.accesoHistoria("m");
                    else if (orden == CombateTactil.Accion.LUGARES) juego.accesoHistoria("l");
                }
            }
            return true;
        }
        if (moviendo()) return partida(e);
        if (tipo == MotionEvent.ACTION_DOWN) {
            ui.removeCallbacks(confirmarToque);
            soltar();
            recibido = true;
            deslizado = false;
            x = e.getX();
            y = e.getY();
            ui.postDelayed(mantener, 620);
        } else if (tipo == MotionEvent.ACTION_POINTER_DOWN && recibido && !deslizado && !explorando
                && e.getPointerCount() == 2 && juego.puedeCaminar() && juego.enHistoria() && ventana == null) {
            ui.removeCallbacks(mantener);
            dosDedos = true;
            anterior = -1;
            x = (e.getX(0) + e.getX(1)) / 2;
            y = (e.getY(0) + e.getY(1)) / 2;
        } else if (tipo == MotionEvent.ACTION_CANCEL || tipo == MotionEvent.ACTION_POINTER_DOWN) {
            cancelar();
        } else if (recibido) {
            float dx = e.getX()-x, dy = e.getY()-y;
            if (dosDedos && e.getPointerCount() == 2) {
                dx = (e.getX(0) + e.getX(1)) / 2 - x;
                dy = (e.getY(0) + e.getY(1)) / 2 - y;
            }
            float largo = Math.max(Math.abs(dx), Math.abs(dy));
            if (largo > tolerancia) ui.removeCallbacks(mantener);
            if (dosDedos) {
                if (!juego.puedeCaminar()) {
                    suspender();
                    return true;
                }
                String siguiente = Palanca.direccion(dx, dy, distancia, rumbo);
                if (!java.util.Objects.equals(rumbo, siguiente)) {
                    ui.removeCallbacks(seguir);
                    if (rumbo != null) juego.finPaso(rumbo);
                    rumbo = siguiente;
                    if (rumbo != null) {
                        anterior = -1;
                        deslizado = true;
                        seguir(); // No esperar al fin del gesto para acelerar o girar.
                    }
                }
                if (tipo == MotionEvent.ACTION_POINTER_UP || tipo == MotionEvent.ACTION_UP) {
                    boolean simple = !sostenido && !deslizado && largo <= tolerancia;
                    soltar();
                    if (simple && e.getEventTime()-e.getDownTime() < PLAZO_DOBLE) juego.interactuar();
                }
                return true;
            }
            // Un barrido rápido siempre navega. Un arrastre pausado explora, sin activar al levantar.
            if (!sostenido && !deslizado && tipo == MotionEvent.ACTION_MOVE &&
                    largo > tolerancia && e.getEventTime()-e.getDownTime() >= 230) {
                explorando = true;
                anterior = -1;
            }
            if (explorando) {
                if (tipo == MotionEvent.ACTION_UP) soltar();
                else explorar(e);
                return true;
            }
            if (!deslizado && largo >= distancia && !sostenido) {
                deslizado = true;
                anterior = -1;
            }
            if (tipo == MotionEvent.ACTION_UP) {
                boolean hecho = sostenido;
                soltar();
                if (hecho) return true;
                if (deslizado && largo >= distancia) {
                    barrido(dx, dy);
                } else if (!deslizado && largo <= tolerancia) toque(e.getEventTime());
                else anterior = -1;
            }
        }
        return true;
    }
}
