"""Ritmos y opciones compartidos sin cargar los sistemas de jugador o de NPC durante el arranque."""
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("necesidades", {
    "sucio_umbral": 70, "apesta_umbral": 90, "cita_sucio_pct": 50, "vendedor_sucio": 15, "turno_sucio": 15,
    "animo_cada": 120, "animo_baja": 2, "ducha_gimnasio_precio": 3, "mar_limpia": 40, "aseo_minimo": 30, "fuente_sed": 60,
    "ritmo_suave": 0.6, "ritmo_muy_suave": 0.35, "dia_referencia": 48,
}, {
    "locales_exigentes": ["club", "casino"],
    "frases_portero": [tr("El portero te para con la mano: «Así no entras. Date una ducha y vuelve.»"), tr("En la puerta te miran de arriba abajo y arrugan la nariz. Hoy no pasas.")],
    "frases_cita_sucio": [tr("{n} se aparta un poco cuando te acercas. Se nota que no te has duchado."), tr("A {n} no le hace gracia el olor. La cita se queda en menos de lo que podía ser.")],
    "frases_gesto_sucio": [tr("{n} arruga la nariz: «Mejor después de una ducha, ¿vale?»"), tr("«Uf. Primero, una ducha», te dice {n}, medio en broma, medio en serio.")],
    "frases_charla_sucio": [tr("Se echa un poco hacia atrás mientras habláis: hueles mal."), tr("Te contesta, pero sin acercarse mucho. El olor no ayuda.")],
    "frases_animo": [tr("Así no se puede estar: tienes el cuerpo pidiendo a gritos lo que le falta."), tr("Te sientes fatal. El cuerpo se queja.")],
}, cero=("cita_sucio_pct", "vendedor_sucio", "turno_sucio", "animo_baja", "ducha_gimnasio_precio", "mar_limpia", "aseo_minimo"))

HAMBRE_POR_MINUTO = 100.0 / (14 * 60)      # de recién comido a desfallecido, unas catorce horas de juego
SUENO_POR_MINUTO = 100.0 / (20 * 60)       # veinte horas despierto
