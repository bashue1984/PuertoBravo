package org.puertobravo.mobile;

import static android.view.KeyEvent.*;
import java.util.Locale;

final class Teclas {
    static String nombre(int code) {
        if(code>=KEYCODE_A && code<=KEYCODE_Z)return ""+(char)('a'+code-KEYCODE_A);
        if(code>=KEYCODE_0 && code<=KEYCODE_9)return ""+(code-KEYCODE_0);
        if(code>=KEYCODE_F1 && code<=KEYCODE_F12)return "f"+(1+code-KEYCODE_F1);
        return switch(code) {
            case KEYCODE_DPAD_UP -> "up";
            case KEYCODE_DPAD_DOWN -> "down";
            case KEYCODE_DPAD_LEFT -> "left";
            case KEYCODE_DPAD_RIGHT -> "right";
            case KEYCODE_ENTER,KEYCODE_DPAD_CENTER,KEYCODE_NUMPAD_ENTER,KEYCODE_BUTTON_A -> "enter";
            case KEYCODE_ESCAPE,KEYCODE_BUTTON_B -> "escape";
            case KEYCODE_DEL -> "backspace";
            case KEYCODE_FORWARD_DEL -> "delete";
            case KEYCODE_MOVE_HOME -> "home";
            case KEYCODE_MOVE_END -> "end";
            case KEYCODE_PAGE_UP -> "pageup";
            case KEYCODE_PAGE_DOWN -> "pagedown";
            case KEYCODE_SPACE -> "space";
            case KEYCODE_TAB -> "tab";
            case KEYCODE_GRAVE -> "backquote";
            case KEYCODE_COMMA,KEYCODE_PERIOD,KEYCODE_SLASH,KEYCODE_MINUS,KEYCODE_EQUALS,
                 KEYCODE_LEFT_BRACKET,KEYCODE_RIGHT_BRACKET,KEYCODE_SEMICOLON,KEYCODE_BACKSLASH ->
                    keyCodeToString(code).substring(8).replace("_","").toLowerCase(Locale.ROOT);
            case KEYCODE_APOSTROPHE -> "quote";
            default -> null;
        };
    }
    static String rumbo(String tecla) {
        return switch(tecla){
            case "up" -> "norte";
            case "down" -> "sur";
            case "left" -> "oeste";
            case "right" -> "este";
            default -> null;
        };
    }
}
