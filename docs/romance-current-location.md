# Romance in your current location

With adult content enabled, a known adult contact's social menu includes **Spend time together here**. A nearby adult NPC who has shown interest can also receive that proposal through the conversation menu. Existing home and hotel choices remain available.

The current-place choice works outdoors, in an interior, or with a companion travelling in your vehicle. Both people must actually be present, including when the older phone-based relationship mode is enabled. An accompanying partner can participate outside their usual town. This option does not book a hotel, move the player or guarantee acceptance.

Trust, adult age, living participants, impairment, refusal and the existing consent choices still apply. Turning adult content off or losing eligibility while a menu is open prevents the pending action. This update changes availability and adds no scene prose.

# Editable scene text

Scene definitions are editable UTF-8 JSON text:

- `data/datos/noches.json`: `tipos_noche` defines IDs, names, mood/time effects and `frases`; `fantasias` supplies existing proposals and their conditions; `ambientes_noche` selects surroundings by place, time and conditions.
- `data/datos/escenas_privadas.json`: `escenas_privadas` entries contain `id`, `momento`, `despues` and `escenas`; `acuerdos_privados` contains `id` and `texto`; `momentos_privados` contains `id`, `texto` and `opciones`.
- `data/datos/relatos_privados.json`: additional private-scene story definitions used by the existing scene system. Keep personal writing in a separate copy or an appropriate game mod rather than relying on edits surviving a bundled-data update.
- `data/datos/adultos.json`: social profiles, preferences and relationship text.
- `data/idiomas/en/textos.json`: exact original-string-to-English translations. A matching translated string overrides the original when English is selected. Changed originals need matching new translation keys.

Keep IDs, JSON syntax, text placeholders such as `{n}`, and option structures intact. Translation additions for mods can live under `data/idiomas/en/mods/*.json`; they fill missing entries and do not replace existing main-catalog translations. Keep a separate copy of personal edits before updating the game, because updates can replace bundled data.
