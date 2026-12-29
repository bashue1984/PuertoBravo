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
    private View ventana;
    private boolean movimiento, recibido, sostenido, deslizado;
    private float x, y;
    private static final int PLAZO_DOBLE = 440;
    private long anterior = -1;
    private final Runnable repetirToque = this::leerToqueSimple;
    private String rumbo;
    private final Runnable mantener = () -> mantener();
    private final Runnable seguir = () -> seguir();

    Gestos(PuertoBravo juego, Controles c) {
        this.juego = juego;
        distancia = c.dp(32);
        tolerancia = c.dp(15);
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
        if (!movimiento || !juego.puedeCaminar()) suspender();
        if (principal != null) principal.setSelected(false);
        // Volver a recoger toda la lista, incluidas las páginas que no están a la vista.
        mostrarTodos(base);
        base.clear();
        juego.presentarControles();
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
        marcar();
    }

    private List<Button> botones() { return ventana == null ? base : modal; }
    Button actual() { return ventana == null ? principal : dialogo; }
    boolean moviendo() { return movimiento; }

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
            if (ventana == null) juego.indicador(indice, lista.size(), movimiento);
        }
        b.setSelected(juego.navegacionHablada());
        if (b.isSelected()) b.post(() -> {
            if (b == actual() && b.isAttachedToWindow() && b.isSelected())
                b.requestRectangleOnScreen(new Rect(0, 0, b.getWidth(), b.getHeight()), true);
        });
    }

    String etiqueta() {
        Button b = actual();
        if (b == null) return "";
        String estado = b instanceof CompoundButton ? (((CompoundButton)b).isChecked() ? ", " + Idioma.t("on") : ", " + Idioma.t("off")) : "";
        return b.getText() + estado + ". " + (botones().indexOf(b)+1) + " "+Idioma.t("of")+" " + botones().size() + ".";
    }

    void foco() {
        Log.i("PuertoBravo", "Spoken gesture focus");
        juego.leerControl(etiqueta());
    }

    private void avanzar(int paso) {
        List<Button> lista = botones();
        if (lista.isEmpty()) return;
        elegir(Math.floorMod(lista.indexOf(actual())+paso, lista.size()));
    }

    private void elegir(int i) {
        List<Button> lista = botones();
        Button b = actual();
        if (b != null) b.setSelected(false);
        if (ventana == null) principal = lista.get(i);
        else dialogo = lista.get(i);
        marcar();
        if (ventana == null && actual().getTag() instanceof String) {
            String clave = (String)actual().getTag();
            if (clave.startsWith("fila:")) juego.seleccionar(clave);
        }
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
        cancelar();
        movimiento = !movimiento && juego.puedeCaminar();
        juego.indicador(base.indexOf(principal), base.size(), movimiento);
        juego.leerControl(movimiento
            ? Idioma.t("Movement. Swipe in a direction to move. Swipe and hold to keep moving. Double tap for controls.")
                + " " + Idioma.t("Drag to steer. Lift to stop pressing the controls.")
            : Idioma.t("Controls.")+" " + etiqueta());
    }

    private void mantener() {
        if (!recibido || deslizado || explorando) return;
        anterior = -1;
        sostenido = true;
        if (ventana == null && juego.enPortada()) juego.recuperarGestos();
        else if (ventana == null && juego.puedeCaminar()) {
            alternarMovimiento();
            // Se puede arrancar sin levantar el dedo después del aviso.
            recibido = sostenido = movimiento;
        }
        else juego.instrucciones();
    }

    private void seguir() {
        if (!recibido || rumbo == null || (!movimiento && !dosDedos) || !juego.puedeCaminar()) return;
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
        soltar();
        ui.removeCallbacks(repetirToque);
        anterior = -1;
    }

    void suspender() {
        cancelar();
        if (movimiento) {
            movimiento = false;
            juego.indicador(base.indexOf(principal), base.size(), false);
        }
    }

    private void leerToqueSimple() {
        if (anterior < 0) return;
        anterior = -1;
        if (movimiento) juego.repetirMensaje();
        else foco();
    }

    private void toque(long t) {
        if (anterior < 0 || t-anterior > PLAZO_DOBLE) {
            // Un doble toque solo debe anunciar el resultado, sin repetir primero el botón.
            anterior = t;
            ui.postAtTime(repetirToque, t + PLAZO_DOBLE);
            return;
        }
        anterior = -1;
        if (movimiento) {
            alternarMovimiento();
            return;
        }
        activar();
    }

    void activar() {
        Button b = actual();
        if (b == null || !b.isAttachedToWindow() || !b.isEnabled() || !b.isShown()) return;
        b.performClick();
        if (b instanceof CompoundButton && b == actual()) foco();
    }

    boolean procesar(MotionEvent e) {
        int tipo = e.getActionMasked();
        if (tipo == MotionEvent.ACTION_DOWN) {
            ui.removeCallbacks(repetirToque);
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
            if (dosDedos || movimiento) {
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
                    boolean doble = dosDedos;
                    boolean simple = !sostenido && !deslizado && largo <= tolerancia;
                    soltar();
                    if (simple && doble && e.getEventTime()-e.getDownTime() < 440) juego.interactuar();
                    else if (simple && !doble) toque(e.getEventTime());
                }
                return true;
            }
            // Un barrido rápido siempre navega. Un arrastre pausado explora, sin activar al levantar.
            if (!movimiento && !sostenido && !deslizado && tipo == MotionEvent.ACTION_MOVE &&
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
