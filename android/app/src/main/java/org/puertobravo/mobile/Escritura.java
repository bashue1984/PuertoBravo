package org.puertobravo.mobile;

import android.text.Editable;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import java.util.function.Consumer;

/** Rueda de escritura para jugar sin explorar el teclado del sistema. */
final class Escritura {
    private final String[] grupos = {
        "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789",
        ".,?!¿¡/-:;@_'\"()+=", letras(), letras().toUpperCase(java.util.Locale.ROOT)
    };
    private static final String[] NOMBRES = {
        "Lowercase", "Uppercase", "Numbers", "Punctuation", "Lowercase accents", "Uppercase accents"
    };
    private static final String[] SIGNOS = {
        "period", "comma", "question mark", "exclamation mark", "inverted question mark",
        "inverted exclamation mark", "slash", "hyphen", "colon", "semicolon", "at sign",
        "underscore", "apostrophe", "double quote", "left parenthesis", "right parenthesis",
        "plus", "equals"
    };

    private static String letras() {
        switch (Idioma.codigo()) {
            case "de": return "äöüß";
            case "pl": return "ąćęłńóśźż";
            case "pt": return "áàâãçéêíóôõúü";
            case "ru": return "абвгдеёжзийклмнопрстуфхцчшщъыьэюя";
            case "vi": return "àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ";
            default: return "áéíóúüñ";
        }
    }

    private final EditText entrada;
    private final boolean secreto;
    private final Consumer<String> decir;
    private int grupo, indice;
    private Button agregar;

    private Escritura(EditText entrada, boolean secreto, Consumer<String> decir) {
        this.entrada = entrada;
        this.secreto = secreto;
        this.decir = decir;
    }

    static void agregar(Controles c, LinearLayout acciones, EditText entrada, boolean secreto,
                        Consumer<String> decir, Runnable aceptar) {
        Escritura rueda = new Escritura(entrada, secreto, decir);
        rueda.agregar = c.accion(acciones, Idioma.t("Add")+" " + rueda.nombre(), () -> rueda.poner(rueda.letra()));
        LinearLayout letras = c.caja(true);
        c.poner(acciones, letras, 7);
        c.accion(letras, Idioma.t("Next character"), () -> rueda.mover(1));
        c.accion(letras, Idioma.t("Previous character"), () -> rueda.mover(-1));
        c.accion(acciones, Idioma.t("Jump five characters"), () -> rueda.mover(5));
        LinearLayout grupos = c.caja(true);
        c.poner(acciones, grupos, 7);
        c.accion(grupos, Idioma.t("Next group"), () -> rueda.cambiar(1));
        c.accion(grupos, Idioma.t("Previous group"), () -> rueda.cambiar(-1));
        c.accion(acciones, Idioma.t("Add space"), () -> rueda.poner(' '));
        c.accion(acciones, Idioma.t("Delete last character"), rueda::borrar);
        c.accion(acciones, secreto ? Idioma.t("Count characters") : Idioma.t("Read text"), rueda::leer);
        c.accion(acciones, Idioma.t("Clear text"), () -> {
            entrada.getText().clear();
            decir.accept(Idioma.t("Text cleared."));
        });
        c.accion(acciones, Idioma.t("Submit"), aceptar);
    }

    private char letra() {
        return grupos[grupo].charAt(indice);
    }

    private String nombre() {
        if (grupo == 3) return Idioma.t(SIGNOS[indice]);
        if (grupo == 2) return Idioma.t("digit")+" " + letra();
        return (Character.isUpperCase(letra()) ? Idioma.t("uppercase")+" " : Idioma.t("lowercase")+" ")
                + Character.toUpperCase(letra());
    }

    private void mover(int salto) {
        indice = Math.floorMod(indice + salto, grupos[grupo].length());
        agregar.setText(Idioma.t("Add")+" " + nombre());
        decir.accept(nombre());
    }

    private void cambiar(int salto) {
        grupo = Math.floorMod(grupo + salto, grupos.length);
        indice = 0;
        agregar.setText(Idioma.t("Add")+" " + nombre());
        decir.accept(Idioma.t(NOMBRES[grupo]) + ". " + nombre());
    }

    // Consultar siempre el campo real, también después de una propuesta o del teclado físico.
    private String cantidad() {
        Editable texto = entrada.getText();
        int n = Character.codePointCount(texto, 0, texto.length());
        return n == 1 ? Idioma.t("1 character.") : n + " "+Idioma.t("characters.");
    }

    private void poner(char letra) {
        Editable texto = entrada.getText();
        int antes = texto.length();
        texto.append(letra);
        entrada.setSelection(texto.length());
        if (texto.length() == antes) decir.accept(Idioma.t("Cannot add another character."));
        else if (secreto) decir.accept(cantidad());
        else decir.accept(letra == ' ' ? Idioma.t("Space added.") : Idioma.t("Added")+" " + nombre());
    }

    private void borrar() {
        Editable texto = entrada.getText();
        if (texto.length() == 0) {
            decir.accept(Idioma.t("Empty."));
            return;
        }
        int fin = texto.length();
        texto.delete(Character.offsetByCodePoints(texto, fin, -1), fin);
        entrada.setSelection(texto.length());
        decir.accept(Idioma.t("Deleted.")+" " + cantidad());
    }

    private void leer() {
        if (secreto) decir.accept(cantidad());
        else decir.accept(entrada.length() == 0 ? Idioma.t("Empty.") : entrada.getText().toString());
    }
}
