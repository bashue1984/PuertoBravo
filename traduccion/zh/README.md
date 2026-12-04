# Simplified Chinese (zh) localization — Puerto Bravo 1.8.3

Runtime localization package for **Puerto Bravo: Ley del Asfalto 1.8.3**. It contains the Simplified Chinese
text catalog, the editor word list, the six in-game HTML guides, and the translation of the mod that ships
outside the base catalog. Drop `data/idiomas/zh/` and `data/docs/*_zh.html` into the game folder and the
language shows up in the selector as **中文**.

## Contents

| Path | What it is | Entries |
|---|---|---:|
| `data/idiomas/zh/textos.json` | Main catalog, `{"textos": {"Spanish source": "Chinese translation"}}` | 45,192 |
| `data/idiomas/zh/palabras.json` | Words used by the editor and the lists | 778 |
| `data/idiomas/zh/idioma.json` | Optional language metadata for older builds (the current engine names `zh` itself) | 1 |
| `data/idiomas/zh/mods/marisma_negra.json` | Translation of the Marisma Negra mod (merged at runtime by `_textos_de_mods()`) | 188 |
| `data/docs/manual_zh.html` | Game manual | 1 |
| `data/docs/teclas_zh.html` | Key bindings | 1 |
| `data/docs/editor_mods_zh.html` | Mod editor manual | 1 |
| `data/docs/servidor_zh.html` | Server and online play | 1 |
| `data/docs/cambiar_sonidos_zh.html` | Sound pack guide | 1 |
| `data/docs/novedades_zh.html` | Changelog (Chinese reference copy) | 1 |
| `traduccion/zh/README.md` | This file (English, for repository maintainers) | 1 |
| `traduccion/zh/README_zh.md` | Chinese package and installation guide | 1 |

## Coverage

- `textos.json`: 45,192 entries, 0 empty values. It covers every key of the current `main` (45,135) plus 57
  strings from the 1.8.3 wording that are kept for compatibility with older builds.
- `palabras.json`: 778 entries, same key set as `data/idiomas/en/palabras.json` (no missing or extra keys).
- `mods/marisma_negra.json`: 188 entries, 0 empty values, complete against the mod's source strings.
- Placeholders: `{nombre}`, `%s`, `%d` and similar are preserved. 141 entries intentionally drop the Spanish
  gender/number markers (`{o}`, `{el}`, `{lo}`, `{pa}`, `{v2}`), which carry no information in Chinese.
- Encoding: UTF-8 without BOM, valid JSON, readable by `juego/i18n.py` as-is.

## Mod coverage

All mods shipped in the repository are localized.

The eleven content mods under `data/mods/` are translated through the main catalog, because their strings are
part of the game's text set:

| Mod | Missions | Localized via |
|---|---:|---|
| Bahía del Ocaso | 34 | `textos.json` |
| Costa Dorada | 8 | `textos.json` |
| El Diablo | 4 | `textos.json` |
| Isla de los Vientos | 5 | `textos.json` |
| Motor y asfalto | 2 | `textos.json` |
| New Calder, 1929 | 40 | `textos.json` |
| Noches de neón | 6 | `textos.json` |
| Oficios y recados | 2 | `textos.json` |
| Peñas Altas | 7 | `textos.json` |
| Rocaviva: Deudas de Sangre | 35 | `textos.json` |
| Valdeolmos | 5 | `textos.json` |

The four components under `componentes_extra/` are handled the same way, except Marisma Negra, whose strings
are not in the base catalog and are therefore shipped as `data/idiomas/zh/mods/marisma_negra.json`:

| Component | Localized via |
|---|---|
| `mod_el_diablo` (El Diablo) | `textos.json` |
| `mod_new_calder` (New Calder, 1929) | `textos.json` |
| `mod_rocaviva` (Rocaviva: Deudas de Sangre) | `textos.json` |
| `mod_marisma_negra` (Marisma Negra) | `mods/marisma_negra.json` |

## Language detection and language names

- The folder code is `zh`, and `juego/i18n.py` already lists `"zh": "中文"` in `NOMBRES`, so the language is
  detected automatically and shown in the selector as **中文**. `idioma.json` is included only as a fallback for
  older engine builds; the current 1.8.3 engine does not require it.
- The selector prints every language in its own language (`English`, `Русский`, `日本語`, `中文`…). Those names
  come from `NOMBRES`; this package does not rename or translate other languages.
- Untranslated keys, if any appear in a future build, fall back to the Spanish source instead of showing a
  blank line.

## Documentation set

- `manual_zh.html` mirrors the Spanish manual section by section (369 headings, same paragraph and list count).
- `teclas_zh.html`, `editor_mods_zh.html`, `servidor_zh.html`, `cambiar_sonidos_zh.html` follow the same
  structure as their Spanish originals.
- `novedades_zh.html` is a Chinese reference copy: the game currently opens the changelog only in Spanish and
  English (`SOLO_ES_EN` in `juego/i18n.py`), so this file is not loaded by the game yet.

## Chinese guide

The player-facing installation, coverage and terminology notes are in [`README_zh.md`](README_zh.md).
That file is intentionally written entirely in Chinese; this English README stays as the maintainer entry point.

## Not included

- Sound packs (`data/sonidos/`).
- Custom mods and their language files.
- Internal build notes, delivery reports or scripts.
