package org.puertobravo.mobile;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.SystemClock;
import android.media.AudioAttributes;
import android.os.Handler;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Log;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** El servicio de síntesis puede tardar incluso en responder a speak o shutdown. */
final class VozAndroid extends Locucion {
    private static final String TAG = "PuertoBravo";
    private final Context contexto;
    private final Handler principal;
    private String primeraVoz;
    private final SharedPreferences ajustes;
    private Map<String, String> catalogo = Collections.emptyMap();
    private long ultimoIntento;

    private String clave(Canal canal) { return "tts." + Idioma.codigo() + "." + canal.name(); }
    String elegida(Canal canal) { return ajustes.getString(clave(canal), ""); }
    @Override int velocidad(Canal canal) {
        return velocidadValida(ajustes.getInt(clave(canal) + ".velocidad", 100));
    }
    void ajustarVelocidad(Canal canal, int porcentaje) {
        ajustes.edit().putInt(clave(canal) + ".velocidad", velocidadValida(porcentaje)).apply();
    }
    Map<String, String> voces() { return catalogo; }
    void elegir(Canal canal, String nombre) {
        if (nombre.isEmpty() || catalogo.containsKey(nombre))
            ajustes.edit().putString(clave(canal), nombre).apply();
    }
    @Override void cambiarIdioma() {
        catalogo = Collections.emptyMap();
        super.cambiarIdioma();
    }
    @Override void decir(String texto, boolean interrumpir, Canal canal) {
        // Un servicio desconectado durante la partida puede volver sin regresar al inicio.
        long ahora = SystemClock.elapsedRealtime();
        if (!disponible() && ahora - ultimoIntento >= 15000) {
            ultimoIntento = ahora;
            reintentar();
        }
        super.decir(texto, interrumpir, canal);
    }

    VozAndroid(Context contexto, Handler principal, Runnable sinVoz, Runnable recuperada) {
        // Los motores de algunos teléfonos no terminan textos muy largos. Mantener
        // la frase completa en Locucion y enviar solo fragmentos recuperables.
        super(Math.min(400, TextToSpeech.getMaxSpeechInputLength()), sinVoz, recuperada);
        this.contexto = contexto;
        ajustes = contexto.getSharedPreferences("voz", Context.MODE_PRIVATE);
        this.principal = principal;
    }

    @Override void programar(Runnable tarea, long ms) { principal.postDelayed(tarea, ms); }
    @Override void cancelar(Runnable tarea) { principal.removeCallbacks(tarea); }
    @Override Motor abrir(String paquete, boolean reintento) {
        if (paquete == null && !reintento) primeraVoz = null;
        return new Servicio(paquete, reintento ? primeraVoz : null);
    }

    private static boolean local(Voice v) {
        return v != null && v.getLocale() != null && !v.isNetworkConnectionRequired()
            && (v.getFeatures() == null || !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED));
    }

    private final class Servicio extends UtteranceProgressListener implements Motor {
        private final ExecutorService hilo = Executors.newSingleThreadExecutor(
            tarea -> new Thread(tarea, "PuertoBravo-voz"));
        private final Locale idioma = Idioma.locale();
        private TextToSpeech voz;
        private final Map<String, Voice> locales = new LinkedHashMap<>();
        private Voice automatica, actual;
        private volatile boolean cerrado;
        private volatile String pendiente;

        private final String evitar;

        Servicio(String paquete, String evitar) {
            this.evitar = evitar;
            hilo.execute(() -> {
                if (cerrado) return;
                try {
                    // Incluso si el constructor responde en línea, configurar tras asignar voz.
                    voz = new TextToSpeech(contexto, estado -> principal.post(() -> {
                        if (!cerrado) hilo.execute(() -> configurar(estado));
                    }), paquete);
                } catch (RuntimeException e) {
                    principal.post(() -> conectado(this, false, false));
                    return;
                }
                if (paquete != null) return;
                try {
                    String preferido = voz.getDefaultEngine();
                    List<String> otros = new ArrayList<>();
                    for (TextToSpeech.EngineInfo info : voz.getEngines()) otros.add(info.name);
                    principal.post(() -> motores(this, preferido, otros));
                } catch (RuntimeException e) {
                    Log.w(TAG, "No se pudieron enumerar los motores de voz");
                }
            });
        }

        private boolean coincide(Voice v) {
            return idioma.getLanguage().equals(v.getLocale().getLanguage());
        }

        private int prioridad(Voice v) {
            int grupo = coincide(v) ? 0 : 3;
            if (evitar != null && evitar.equals(v.getName())) return grupo + 2;
            return grupo + (idioma.equals(v.getLocale()) ? 0 : 1);
        }

        private Voice elegir() {
            List<Voice> voces = new ArrayList<>();
            try {
                Voice actual = voz.getVoice();
                if (local(actual)) voces.add(actual);
            } catch (RuntimeException e) {
                Log.w(TAG, "Voz predeterminada no disponible");
            }
            try {
                Set<Voice> instaladas = voz.getVoices();
                if (instaladas != null) for (Voice v : instaladas) {
                    if (local(v) && (voces.isEmpty() || !v.equals(voces.get(0)))) voces.add(v);
                }
            } catch (RuntimeException e) {
                Log.w(TAG, "No se pudieron enumerar las voces");
            }
            // La voz predeterminada gana los empates. No pedir idiomas que requieran descargas.
            voces.sort(Comparator.comparingInt(this::prioridad));
            for (Voice v : voces) locales.put(v.getName(), v);
            for (Voice v : voces) {
                if (cerrado) break;
                try {
                    if (voz.setVoice(v) == TextToSpeech.SUCCESS) return v;
                } catch (RuntimeException e) {
                    Log.w(TAG, "El motor rechazó una voz local");
                }
            }
            return null;
        }

        private void configurar(int estado) {
            if (cerrado) return;
            Voice elegida = null;
            try {
                if (estado == TextToSpeech.SUCCESS &&
                        voz.setOnUtteranceProgressListener(this) == TextToSpeech.SUCCESS &&
                        voz.setAudioAttributes(new AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()) == TextToSpeech.SUCCESS)
                    elegida = elegir();
            } catch (RuntimeException e) {
                Log.w(TAG, "No se pudo configurar el motor de voz");
            }
            automatica = actual = elegida;
            Map<String, String> nombres = new LinkedHashMap<>();
            for (Voice v : locales.values())
                nombres.put(v.getName(), v.getLocale().getDisplayName(idioma) + " · " + v.getName());
            boolean lista = elegida != null, otro = lista && !coincide(elegida);
            String nombre = lista ? elegida.getName() : null;
            principal.post(() -> {
                if (cerrado) return;
                // Si la voz acepta el texto pero falla al leerlo, probar otra local al reconectar.
                if (primeraVoz == null) primeraVoz = nombre;
                if (lista) catalogo = Collections.unmodifiableMap(nombres);
                Log.i(TAG, idioma.getDisplayLanguage(Locale.ENGLISH)
                    + (!lista ? " TTS unavailable" : otro ? " TTS fallback" : " TTS initialized"));
                conectado(this, lista, otro);
            });
        }

        // La misma cola espera a onDone al cambiar de voz. Nunca se solapan dos motores.
        private void seleccionar(String preferida, String principal) {
            Voice v = locales.get(preferida);
            if (v == null) v = locales.get(principal);
            // Si el motor aceptó una voz pero interrumpió la síntesis, el último
            // intento usa la alternativa local aunque se haya elegido otra a mano.
            if (v == null || evitar != null) v = automatica;
            if (v == actual) return;
            try {
                if (voz.setVoice(v) == TextToSpeech.SUCCESS) {
                    actual = v;
                    return;
                }
            } catch (RuntimeException e) {
                Log.w(TAG, "Voz no disponible en este motor");
            }
            if (actual != automatica && voz.setVoice(automatica) == TextToSpeech.SUCCESS) actual = automatica;
        }

        @Override public void decir(String texto, String id, boolean interrumpir, Canal canal) {
            String preferida = elegida(canal), principalElegida = elegida(Canal.PRINCIPAL);
            float ritmo = velocidad(canal) / 100f;
            pendiente = id;
            hilo.execute(() -> {
                if (!id.equals(pendiente)) return;
                try {
                    seleccionar(preferida, principalElegida);
                    // Incluso si dos canales comparten voz, cada uno tiene su ritmo.
                    try {
                        if (voz.setSpeechRate(ritmo) != TextToSpeech.SUCCESS)
                            voz.setSpeechRate(1f);
                    } catch (RuntimeException error) {
                        Log.w(TAG, "El motor no admite cambios de velocidad");
                    }
                    if (!id.equals(pendiente)) return;
                    int modo = interrumpir ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD;
                    if (voz.speak(texto, modo, null, id) == TextToSpeech.SUCCESS) return;
                } catch (RuntimeException e) {
                    Log.w(TAG, "El motor no pudo iniciar la lectura");
                }
                onError(id);
            });
        }

        @Override public void onStart(String id) {
            Log.i(TAG, "Speech synthesis started");
            principal.post(() -> inicio(id));
        }
        @Override public void onDone(String id) { principal.post(() -> fin(id)); }
        @Override public void onError(String id) { principal.post(() -> error(id)); }
        @Override public void onStop(String id, boolean interrumpida) { onError(id); }

        @Override public void parar() {
            pendiente = null;
            hilo.execute(() -> {
                try { voz.stop(); }
                catch (RuntimeException e) { Log.w(TAG, "No se pudo detener la lectura"); }
            });
        }

        @Override public void cerrar() {
            cerrado = true;
            pendiente = null;
            hilo.execute(() -> {
                try { if (voz != null) voz.shutdown(); }
                catch (RuntimeException e) { Log.w(TAG, "No se pudo cerrar el motor de voz"); }
            });
            hilo.shutdown();
        }
    }
}
