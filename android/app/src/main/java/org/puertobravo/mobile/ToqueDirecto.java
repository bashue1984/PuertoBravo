package org.puertobravo.mobile;

import android.os.Handler;
import android.view.MotionEvent;
import android.widget.Button;

/** En la botonera completa, un toque pulsa el botón y un doble toque confirma el cursor hablado.
 * Un arrastre lento deja desplazar la lista y una flecha mantenida sigue funcionando como antes. */
final class ToqueDirecto {
    interface Destino { boolean enviar(MotionEvent e); }

    private final Handler ui;
    private final Gestos gestos;
    private final int umbral, margen, radio;
    private Button debajo, pendiente, objetivo;
    private float x, y;
    private boolean segundo, tocando, dos, arrastre;
    private long primero = -1;
    private static final int DOBLE = 440;

    ToqueDirecto(Handler ui, Gestos gestos, Controles c) {
        this.ui = ui;
        this.gestos = gestos;
        umbral = c.dp(32);
        margen = c.dp(15);
        radio = c.dp(96);
    }

    private final Runnable confirmar = this::simple;

    private void simple() {
        Button b = pendiente;
        cancelarToque();
        if (b == null) gestos.silenciar();
        else if (b.isAttachedToWindow() && b.isShown() && b.isEnabled()) b.performClick();
    }

    private void cancelarToque() {
        ui.removeCallbacks(confirmar);
        pendiente = objetivo = null;
        primero = -1;
    }

    void cancelar() {
        cancelarToque();
        tocando = segundo = dos = false;
        debajo = null;
    }

    private static void anularBoton(Destino destino, MotionEvent e) {
        MotionEvent fin = MotionEvent.obtain(e);
        fin.setAction(MotionEvent.ACTION_CANCEL);
        try { destino.enviar(fin); } finally { fin.recycle(); }
    }

    boolean procesar(MotionEvent e, Destino destino, boolean calle) {
        int tipo = e.getActionMasked();
        if (gestos.moviendo()) return gestos.procesar(e);
        if (tipo == MotionEvent.ACTION_CANCEL) {
            cancelar();
            gestos.cancelar();
            return destino.enviar(e);
        }
        if (tipo == MotionEvent.ACTION_DOWN) {
            segundo = primero >= 0 && e.getEventTime() - primero <= DOBLE
                && Math.hypot(e.getX()-x, e.getY()-y) <= radio && objetivo == gestos.actual();
            if (segundo) ui.removeCallbacks(confirmar);
            else if (primero >= 0) simple();
            x = e.getX();
            y = e.getY();
            tocando = true;
            dos = arrastre = false;
            debajo = gestos.botonEn(e);
            // El segundo toque nunca pulsa un botón por posición.
            if (!segundo) destino.enviar(e);
            return true;
        }
        if (!tocando) return destino.enviar(e);
        if (!dos && tipo == MotionEvent.ACTION_POINTER_DOWN) {
            cancelarToque();
            if (!segundo) anularBoton(destino, e);
            dos = true;
            if (calle) {
                MotionEvent inicio = MotionEvent.obtain(e.getDownTime(), e.getDownTime(),
                    MotionEvent.ACTION_DOWN, x, y, 0);
                try { gestos.procesar(inicio); } finally { inicio.recycle(); }
            }
        }
        if (dos) {
            if (tipo == MotionEvent.ACTION_UP) tocando = false;
            return gestos.procesar(e);
        }
        float dx = e.getX()-x, dy = e.getY()-y;
        float distancia = Math.max(Math.abs(dx), Math.abs(dy));
        long duracion = e.getEventTime()-e.getDownTime();
        if (distancia > margen) arrastre = true;
        if (tipo != MotionEvent.ACTION_UP) {
            if (!segundo) destino.enviar(e);
            return true;
        }
        tocando = false;
        boolean rapido = duracion < 265;
        if (distancia >= umbral && (rapido || (Math.abs(dx) > Math.abs(dy) && duracion < 500))) {
            if (!segundo) anularBoton(destino, e);
            cancelarToque();
            gestos.barrido(dx, dy);
        } else if (segundo) {
            boolean mismo = objetivo == gestos.actual();
            cancelarToque();
            if (mismo && !arrastre && duracion <= DOBLE) gestos.activar();
        } else if (rapido && !arrastre && debajo == gestos.botonEn(e)) {
            // No ejecutar el primer toque hasta distinguirlo de un doble, incluso encima de otro botón.
            if (debajo == null) destino.enviar(e);
            else anularBoton(destino, e);
            pendiente = debajo;
            objetivo = gestos.actual();
            primero = e.getEventTime();
            ui.postDelayed(confirmar, DOBLE);
        } else destino.enviar(e);
        return true;
    }
}
