package org.puertobravo.mobile;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.util.Log;

/** Instrucciones grabadas que se oyen aunque Android no tenga ningún motor de voz. */
final class AyudaVoz {
    private MediaPlayer aviso;

    private static int recurso() {
        switch (Idioma.codigo()) {
            case "es": return R.raw.ayuda_voz_es;
            case "pt": return R.raw.ayuda_voz_pt;
            case "de": return R.raw.ayuda_voz_de;
            case "pl": return R.raw.ayuda_voz_pl;
            case "ru": return R.raw.ayuda_voz_ru;
            case "vi": return R.raw.ayuda_voz_vi;
            case "zh": return R.raw.ayuda_voz_zh;
            default: return R.raw.ayuda_voz_en;
        }
    }

    void reproducir(Context contexto) {
        parar();
        try {
            AudioAttributes atributos = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_GAME)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
            aviso = MediaPlayer.create(contexto, recurso(), atributos, AudioManager.AUDIO_SESSION_ID_GENERATE);
            if (aviso == null) return;
            aviso.setOnCompletionListener(p -> { if (p == aviso) parar(); });
            aviso.setOnErrorListener((p, tipo, extra) -> {
                if (p == aviso) parar();
                return true;
            });
            aviso.start();
            Log.i("PuertoBravo", "Offline help started");
        } catch (RuntimeException fallo) {
            parar();
            Log.w("PuertoBravo", "Offline help unavailable");
        }
    }

    void parar() {
        if (aviso != null) {
            aviso.release();
            aviso = null;
        }
    }
}
