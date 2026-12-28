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
    private final List<Button> base = new ArrayList<>(), modal = new ArrayList<>();
    private Button principal, dialogo;
    private View ventana;
    private boolean movimiento, recibido, sostenido, deslizado;
    private float x, y;
    private long anterior = -1;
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

    void pantalla(View raiz, View acciones, Button elegida) {
        if (!movimiento || !juego.puedeCaminar()) suspender();
        if (principal != null) principal.setSelected(false);
        base.clear();
        // Primero las elecciones de la partida, después la cruceta y los controles permanentes.
        recoger(acciones, base);
        List<Button> todos = new ArrayList<>();
        recoger(raiz, todos);
        for (Button b : todos) if (!base.contains(b)) base.add(b);
        principal = base.contains(elegida) ? elegida : base.isEmpty() ? null : base.get(0);
        if (ventana == null) marcar();
    }

    void abrir(View raiz) {
        cancelar();
        if (principal != null) principal.setSelected(false);
        ventana = raiz;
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
        b.setSelected(juego.usaGestos());
        if (b.isSelected()) b.post(() -> {
            if (b == actual() && b.isAttachedToWindow() && b.isSelected())
                b.requestRectangleOnScreen(new Rect(0, 0, b.getWidth(), b.getHeight()), true);
        });
    }

    String etiqueta() {
        Button b = actual();
        if (b == null) return "";
        String estado = b instanceof CompoundButton ? (((CompoundButton)b).isChecked() ? ", on" : ", off") : "";
        return b.getText() + estado + ". " + (botones().indexOf(b)+1) + " of " + botones().size() + ".";
    }

    void foco() {
        Log.i("PuertoBravo", "Spoken gesture focus");
        juego.leerControl(etiqueta());
    }

    private void avanzar(int paso) {
        List<Button> lista = botones();
        if (lista.isEmpty()) return;
        Button b = actual();
        int i = Math.floorMod(lista.indexOf(b)+paso, lista.size());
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

    void alternarMovimiento() {
        cancelar();
        movimiento = !movimiento && juego.puedeCaminar();
        juego.leerControl(movimiento
            ? "Movement. Swipe in a direction to move. Swipe and hold to keep moving. Double tap for controls."
            : "Controls. " + etiqueta());
    }

    private void mantener() {
        if (!recibido || deslizado) return;
        sostenido = true;
        if (ventana == null && juego.enPortada()) juego.cambiarToque();
        else if (ventana == null && juego.puedeCaminar()) alternarMovimiento();
        else juego.instrucciones();
    }

    private void seguir() {
        if (!recibido || rumbo == null || !movimiento || !juego.puedeCaminar()) return;
        sostenido = true;
        if (juego.paso(rumbo, true)) ui.postDelayed(seguir, 285);
    }

    private void soltar() {
        ui.removeCallbacks(seguir);
        ui.removeCallbacks(mantener);
        if (sostenido && rumbo != null) juego.finPaso(rumbo);
        sostenido = false;
        rumbo = null;
        recibido = false;
    }

    void cancelar() {
        soltar();
        anterior = -1;
    }

    void suspender() {
        cancelar();
        movimiento = false;
    }

    private void toque(long t) {
        if (anterior < 0 || t-anterior > 440) {
            anterior = t;
            if (movimiento) juego.repetirMensaje();
            else foco();
            return;
        }
        anterior = -1;
        if (movimiento) {
            alternarMovimiento();
            return;
        }
        Button b = actual();
        if (b == null || !b.isAttachedToWindow() || !b.isEnabled() || !b.isShown()) return;
        b.performClick();
        if (b instanceof CompoundButton && b == actual()) foco();
    }

    boolean procesar(MotionEvent e) {
        int tipo = e.getActionMasked();
        if (tipo == MotionEvent.ACTION_DOWN) {
            soltar();
            recibido = true;
            deslizado = false;
            x = e.getX();
            y = e.getY();
            ui.postDelayed(mantener, 620);
        } else if (tipo == MotionEvent.ACTION_CANCEL || tipo == MotionEvent.ACTION_POINTER_DOWN) {
            cancelar();
        } else if (recibido) {
            float dx = e.getX()-x, dy = e.getY()-y;
            float largo = Math.max(Math.abs(dx), Math.abs(dy));
            if (largo > tolerancia) ui.removeCallbacks(mantener);
            if (!deslizado && largo >= distancia && !sostenido) {
                deslizado = true;
                anterior = -1;
                if (movimiento) {
                    rumbo = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
                    ui.postDelayed(seguir, 330);
                }
            }
            if (tipo == MotionEvent.ACTION_UP) {
                boolean hecho = sostenido;
                String paso = rumbo;
                soltar();
                if (hecho) return true;
                if (deslizado && largo >= distancia) {
                    if (paso != null) juego.paso(paso, false);
                    else if (Math.abs(dx) > Math.abs(dy)) avanzar(dx > 0 ? 1 : -1);
                    else if (dy > 0) juego.retroceder();
                    else if (ventana == null) juego.rapidas();
                    else juego.instrucciones();
                } else if (!deslizado && largo <= tolerancia) toque(e.getEventTime());
                else anterior = -1;
            }
        }
        return true;
    }
}
