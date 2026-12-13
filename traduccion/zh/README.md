# Simplified Chinese (zh) — Puerto Bravo 1.8.5

Simplified Chinese language package for **Puerto Bravo: Ley del Asfalto 1.8.5**.

## Download

Latest release: https://github.com/gxmygm-stack/PuertoBravo-zh-CN-Localization/releases/latest

## Contents

- `data/idiomas/zh/textos.json` — main catalog, 52,839 entries
- `data/idiomas/zh/palabras.json` — word list
- `data/idiomas/zh/mando_teclas.json` — key binding names
- `data/idiomas/zh/idioma.json` — language metadata
- `data/docs/*_zh.html` — six Chinese guides
- `traduccion/zh/mods/*.json` — four mod override catalogs

## Installation

Copy `data` into the game root, preserving paths, then select **简体中文** in the language menu.

## Validation

- Key-for-key parity with the English catalog: 52,839 / 52,839; 0 missing, 0 extra, 0 empty values.
- Content placeholders preserved; 233 Spanish gender/number markers intentionally omitted where Chinese grammar does not require them.
- The player-name text is localized as **“Dani”**. No Latin player-name remains in Chinese values or Chinese docs; the unrelated surname `萨尔达尼亚` is preserved.
- SHA-256 of `textos.json`: `20F514E9197953B460C14768C64DE8791F9B936A20AA96D8CED2F4EBBA42B521`.
- No game code, save files, sound packs, or custom mods are included.
