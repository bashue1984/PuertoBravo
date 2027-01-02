package org.puertobravo.mobile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Ejecutar con org.json en el classpath y los fuentes de main y preview. */
public final class PruebaCatalogo {
    static JSONObject publicacion(int n) throws Exception {
        JSONObject apk = new JSONObject().put("name", PaqueteAndroid.nombre(n))
                .put("state", "uploaded").put("size", 1366327408)
                .put("browser_download_url", PaqueteAndroid.enlace(n))
                .put("digest", "sha256:2524eb740b4ee655835b6639caafd06634dcba2f3812f1f2ee2422c52ab73553");
        return new JSONObject().put("tag_name", "android-preview-" + n).put("draft", false)
                .put("prerelease", true).put("assets", new JSONArray().put(apk));
    }

    public static void main(String[] args) throws Exception {
        JSONArray lista = new JSONArray().put(publicacion(999).put("tag_name", "v1.8.11.1"))
                .put(publicacion(29).put("draft", true)).put(publicacion(19)).put(publicacion(21)).put(publicacion(20));
        assert CatalogoAndroid.elegir(lista, 20).version == 21;
        assert CatalogoAndroid.elegir(lista, 21) == null;
        assert CatalogoAndroid.elegir(lista, 22) == null;
        for (String clave : new String[]{"state", "name", "digest", "size", "browser_download_url"}) {
            JSONObject incompleta = publicacion(22);
            incompleta.getJSONArray("assets").getJSONObject(0).remove(clave);
            try {
                CatalogoAndroid.elegir(new JSONArray().put(incompleta), 20);
                throw new AssertionError(clave);
            } catch (IOException | JSONException previsto) {}
        }
        if (args.length > 0) {
            JSONArray reales = new JSONArray(Files.readString(Paths.get(args[0])));
            PaqueteAndroid p = CatalogoAndroid.elegir(reales, 18);
            assert p.version >= 19 && p.bytes > 1000000000;
            System.out.println(p.url + " " + p.bytes + " " + p.sha);
        }
        System.out.println("Catálogo de APK correcto");
    }
}
