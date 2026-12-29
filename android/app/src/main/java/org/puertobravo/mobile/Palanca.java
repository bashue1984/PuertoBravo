package org.puertobravo.mobile;

/** Dirección respecto al punto de apoyo. La histéresis evita alternar ejes en la diagonal. */
final class Palanca {
    static String direccion(float dx, float dy, int distancia, String actual) {
        float ax = Math.abs(dx), ay = Math.abs(dy);
        if (Math.max(ax, ay) < distancia * (actual == null ? 1f : .55f)) return null;
        boolean horizontal = ax > ay;
        if (actual != null && Math.abs(ax - ay) < distancia * .35f)
            horizontal = actual.equals("left") || actual.equals("right");
        if (horizontal) return dx > 0 ? "right" : "left";
        return dy > 0 ? "down" : "up";
    }
}
