# Ageing-rate shortcuts

In the playable prison, press Escape and select **Ageing rate**. The ordinary prison menu has the same setting. Outside prison, press M and open **Age, health and family**.

Left and Right use the existing ageing presets: 0.1, 1.0, 12, 365 and 3,650. **1.0 is normal calendar ageing: one biological day for each calendar day.** F1 explains the setting without changing it.

This is the same `velocidad_edad` preference used in Options. Changing it does not advance the calendar, change current ages, shorten a sentence, award work, or activate fast sentence service. The next fast-service preview uses the new value. Player immortality still prevents the player's normal ageing; NPCs retain the normal world rules.

The shared leaf helper retains the native rate/clamping functions without adding another game clock or importing the lifecycle subsystem into prison menus. Each shortcut captures the current game, body, control generation and menu. Prison shortcuts additionally bind the active sentence, so a callback from a closed menu, replaced body, reloaded game or earlier admission cannot change the setting.

Native checks are in `pruebas/test_edad_velocidad_menus.py`; deliberate calendar-rate and stale-menu faults are in `herramientas/comprobar_edad_velocidad.py`. They cover physical-prison Escape, the ordinary prison menu, the actual phone M route, F1, Left/Right, the next fast-service preview, one real calendar day and player immortality. They are authored acceptance checks pending integrated CI.
