package org.puertobravo.mobile;

import android.content.Context;
import android.hardware.input.InputManager;
import android.os.Handler;
import android.view.InputDevice;

/** Solo un teclado físico completo sustituye a la cruceta táctil. */
final class TecladoFisico implements InputManager.InputDeviceListener {
    private InputManager entradas;
    private boolean conectado;
    private final Runnable cambio, soltar;

    TecladoFisico(Runnable cambio, Runnable soltar) {
        this.cambio = cambio;
        this.soltar = soltar;
    }

    void iniciar(Context contexto, Handler ui) {
        entradas = contexto.getSystemService(InputManager.class);
        if (entradas != null) {
            entradas.registerInputDeviceListener(this, ui);
            revisar();
        }
    }

    void detener() {
        if (entradas != null) entradas.unregisterInputDeviceListener(this);
        entradas = null;
    }

    boolean presente() { return conectado; }

    private void revisar() {
        if (entradas == null) return;
        boolean hay = false;
        for (int id : entradas.getInputDeviceIds()) {
            InputDevice d = entradas.getInputDevice(id);
            if (d != null && !d.isVirtual() && d.supportsSource(InputDevice.SOURCE_KEYBOARD)
                    && d.getKeyboardType() == InputDevice.KEYBOARD_TYPE_ALPHABETIC) {
                hay = true;
                break;
            }
        }
        if (conectado == hay) return;
        conectado = hay;
        if (!hay) soltar.run();
        cambio.run();
    }

    @Override public void onInputDeviceAdded(int id) { revisar(); }
    @Override public void onInputDeviceChanged(int id) { revisar(); }
    @Override public void onInputDeviceRemoved(int id) { revisar(); }
}
