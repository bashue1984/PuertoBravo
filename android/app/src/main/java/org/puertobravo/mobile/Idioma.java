package org.puertobravo.mobile;

import android.content.Context;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import org.json.JSONObject;

/** Textos propios de la interfaz móvil. El juego de escritorio traduce el resto. */
final class Idioma {
    static final String[] CODIGOS = {"en","es","pt","de","pl","ru","vi","zh"};
    private static final String[] NOMBRES = {"English","Español","Português (Brasil)","Deutsch",
        "Polski","Русский","Tiếng Việt","简体中文"};
    private static final String[] ETIQUETAS = {"English","Spanish","Brazilian Portuguese","German",
        "Polish","Russian","Vietnamese","Simplified Chinese"};
    private static String codigo = "en";
    private static JSONObject textos = new JSONObject();

    static String codigo() { return codigo; }
    static String nombre(String idioma) {
        for (int i = 0; i < CODIGOS.length; i++) if (CODIGOS[i].equals(idioma)) return NOMBRES[i];
        return NOMBRES[0];
    }
    // Una voz sin el alfabeto de destino también debe poder leer la opción.
    static String opcion(String idioma) {
        for (int i = 0; i < CODIGOS.length; i++) {
            if (CODIGOS[i].equals(idioma)) {
                String etiqueta = t(ETIQUETAS[i]);
                return idioma.equals(codigo) || etiqueta.equalsIgnoreCase(NOMBRES[i])
                    ? NOMBRES[i] : etiqueta + "  ·  " + NOMBRES[i];
            }
        }
        return nombre(idioma);
    }
    static Locale locale() {
        return Locale.forLanguageTag("pt".equals(codigo) ? "pt-BR" : "zh".equals(codigo) ? "zh-CN" : codigo);
    }
    static void cargar(Context contexto, String idioma) {
        if (codigo.equals(idioma)) return;
        codigo = "en";
        textos = new JSONObject();
        if ("en".equals(idioma)) return;
        try (BufferedReader lector = new BufferedReader(new InputStreamReader(
                contexto.getResources().openRawResource(R.raw.idiomas), StandardCharsets.UTF_8))) {
            StringBuilder datos = new StringBuilder();
            String linea;
            while ((linea = lector.readLine()) != null) datos.append(linea);
            textos = new JSONObject(datos.toString()).getJSONObject(idioma);
            codigo = idioma;
        } catch (java.io.IOException | org.json.JSONException error) {
            android.util.Log.w("PuertoBravo", "No se puede leer el catálogo móvil", error);
        }
    }
    static String t(String clave) { return textos.optString(clave, clave); }

    private Idioma() {}
}
