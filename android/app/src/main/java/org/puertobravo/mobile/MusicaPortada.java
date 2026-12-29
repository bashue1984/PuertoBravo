package org.puertobravo.mobile;

import android.content.res.AssetManager;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.concurrent.ThreadLocalRandom;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** La portada aparece antes de arrancar Python y lee los mismos ajustes que el juego. */
final class MusicaPortada {
    private static final String CARPETA = "media/musica/menu";

    static JSONArray leer(AssetManager recursos, File raiz) {
        File f = new File(raiz, "original/audio-movil.json");
        if (!f.isFile() || f.length() > 32768) return null;
        try {
            JSONObject ajustes = new JSONObject(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
            if (!Boolean.TRUE.equals(ajustes.opt("fondo"))) return null;
            int volumen = ajustes.optInt("musica", 40);
            if (volumen <= 0 || volumen > 100) return null;
            String[] lista = recursos.list(CARPETA);
            if (lista == null) return null;
            ArrayList<String> temas = new ArrayList<>();
            for (String n : lista) {
                String archivo = CARPETA + "/" + n;
                if (Canales.valida(archivo)) temas.add(archivo);
            }
            if (temas.isEmpty()) return null;
            String pista = temas.get(ThreadLocalRandom.current().nextInt(temas.size()));
            // Volumen del menú de la historia, por debajo de la síntesis de voz.
            double v = .8 * .5 * .6 * .7 * volumen / 100.;
            return new JSONArray().put(new JSONArray().put(1).put(pista).put(v).put(v).put(1).put(true));
        } catch (IOException | JSONException e) {
            return null;
        }
    }
}
