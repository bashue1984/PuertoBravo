package org.puertobravo.mobile;

import java.io.IOException;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** GitHub devuelve también versiones de Windows. Las pruebas de Android suelen ser prereleases. */
final class CatalogoAndroid {
    static PaqueteAndroid elegir(JSONArray lista, int instalada) throws IOException, JSONException {
        JSONObject ultima = null;
        int mayor = instalada;
        for (int i = 0; i < lista.length(); i++) {
            JSONObject fila = lista.getJSONObject(i);
            int n = PaqueteAndroid.version(fila.optString("tag_name"));
            if (!fila.optBoolean("draft", true) && n > mayor) {
                mayor = n;
                ultima = fila;
            }
        }
        if (ultima == null) return null;
        JSONArray archivos = ultima.getJSONArray("assets");
        for (int i = 0; i < archivos.length(); i++) {
            JSONObject a = archivos.getJSONObject(i);
            if (PaqueteAndroid.nombre(mayor).equals(a.optString("name")) && "uploaded".equals(a.optString("state")))
                return new PaqueteAndroid(mayor, a.getLong("size"), a.getString("browser_download_url"), a.getString("digest"));
        }
        throw new IOException("No hay APK");
    }
}
