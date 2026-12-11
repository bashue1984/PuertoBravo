# Voluntary senior care and activities

This is source work for the next community build, not a published release.

Players aged 65 or older can voluntarily join the existing residence programme at a hospital or another venue that already provides it. The player remains the current protagonist; admission creates no duplicate NPC or new family relationship. Immortality does not make a younger player eligible.

The residence uses the existing 45-euro daily price, the venue's native care worker, their health and quality, and the shared supplies and accounting. Care requires 24 hours of actual eligible time in that venue. On completion it reduces the player's hunger, thirst, tiredness and dirt according to the worker's current quality, and improves mood. No care is invented when the worker is unavailable or supplies are missing.

The player pays on admission and each new calendar day while remaining enrolled and present. Midnight does not reset progress. Leaving voluntarily or moving away stops care and future charges; previous payments are not refunded. Returning on the same date does not charge twice or repeat that date's completed benefit. Groundhog Day therefore cannot repeatedly award the same care or free meal.

The stay action advances the normal world clock, including its usual needs, NPC life, calendar and natural death. It refuses a stopped clock. Saving and loading preserve partial care and payment records. Vehicle, network, location, death and stale-protagonist checks apply to the actions and clock callbacks.

The existing civic centre offers a senior conversation group and the normal chess and ludo activities. The existing park offers quiet outdoor time. The existing community kitchen offers a free senior meal and drink once per day. These activities add no new venues or mobility equipment.

## Integration

The new source files deliberately leave shared integration files to the parent change:

- `juego/entidades.py`: import `EstadoCuidadosMayores` from `estado_cuidados_mayores`, and initialize `self.cuidados_mayores = EstadoCuidadosMayores()` alongside the other player states. Its saved key is `cuidados_mayores_datos`, distinct from the attribute.
- `juego/subsistemas.py`: add `"cuidados_mayores"` to `MODULOS`. It registers listeners for existing `tiempo`, `dia_nuevo` and `jugador` events. No new clock loop or Partida base class is needed.
- `juego/menus_lugar.py`: import `menus_cuidados_mayores`. In `_ampliar_edificio`, add the keyed `ampliar_menu(menu, "cuidados_mayores", lambda: menus_cuidados_mayores.opciones_lugar(p, l))`. Before the generic no-menu fallback, when `f is None` and the player is on foot and `menus_cuidados_mayores.es_suyo(p, l)`, select `menus_cuidados_mayores.menu_lugar` as `f`. The native menu's existing admission/opening checks remain in force.
- `juego/mundo.py`: load `data/datos/cuidados_mayores.json` with its `actividades_mayores` section in the same way as the childhood activity data.
- `editor/esquema.py`: call `esquema_cuidados_mayores.aplicar(ESQUEMAS, SECCIONES)` at the same layer as the existing childhood schemas.
- Preserve `cuidados_mayores_datos` in the Partida load language-preservation tuple, like other identifiers and receipt state.
- English UI and activity translations are supplied in `data/idiomas/en/mods/cuidados_mayores.json`.

Public subsystem API: `inscribir(l)`, `usar(l)`, `salir(l)`, `estado(l)`, `actividades(l)`, `actividad(l, id)`, and `vigente(jugador, cuerpo_id)`. The menu module exposes `opciones_lugar(p, l)`, `es_suyo(p, l)` and `menu_lugar(p, l)`.

The focused tests use the native robot/game, its real save loading, calendar, payments, staff, natural death and menus. They require the shared hooks above. They have been authored but have not been executed in this work branch.
