# Simplified Chinese (zh) — Puerto Bravo 1.8.6

Simplified Chinese language package for **Puerto Bravo: Ley del Asfalto 1.8.6**.

## Download

Latest release: https://github.com/gxmygm-stack/PuertoBravo-zh-CN-Localization/releases/latest

## Contents

- `data/idiomas/zh/textos.json` — main catalog, 59,871 entries
- `data/idiomas/zh/palabras.json` — word list
- `data/idiomas/zh/mando_teclas.json` — key binding names
- `data/idiomas/zh/idioma.json` — language metadata
- `data/docs/*_zh.html` — six Chinese guides
- `traduccion/zh/mods/*.json` — four mod override catalogs

## Installation

Copy `data` into the game root, preserving paths, then select **简体中文** in the language menu.

## Validation

- Key-for-key parity with the English catalog: 59,871 / 59,871; 0 missing, 0 extra, 0 empty values.
- The 1.8.5 reviewed package (52,851 entries) is the sole baseline: of the 52,806 shared keys, 51,843 are byte-identical, 545 differ only in boundary whitespace, and 418 are intentionally changed by the second review — terminology normalization (`GPS` → 导航, `DJ` → 打碟师, `NPC` → 非玩家角色, `ATM` → 自动取款机, `OOC` → 出戏, `AI` → 人工智能, with brand names preserved), name normalization (`Roca` → 罗卡, `Lara` → 拉拉, `Rubén Saldaña` → 鲁本·萨尔达尼亚), and the correction of upstream machine-translated wording. The other 45 keys were removed in 1.8.6, and 7,065 entries are new.
- Content placeholders preserved; Spanish gender/number markers are intentionally omitted where Chinese grammar does not require them.
- The protagonist's name stays as the Latin token **Dani** (full name **Dani Roca**): the game replaces it with the name the player chooses, and the released versions only recognize that form. Writing it as 丹尼 would need an engine change shipped in the same game version. When this review was merged, the few changes that added gender markers absent from the Spanish source (`{h:他|她}`) were also left out, because the game has nothing to fill them with.
- SHA-256 of `textos.json` as stored in the repository (LF): `C53B0BAC3A4F1702E1A26E6C18F144591A9EB3071592990E821754DC91A171F2`.
- Key terminology follows 1.8.6: `La urna` = 《票箱》, `La Fundi` = 熔炉姐, `Cala Brava` = 布拉瓦湾, `La Colina` = 山丘区, `Ensanche` = 新城区, `expansiva` = 空尖弹.
- Runtime identifiers that the engine must recognize remain in their source form: file paths, config field names, sound IDs, gang IDs, keyboard/controller identifiers, brand names, and file extensions. They are not player-facing prose and are documented as such in `data/docs/*_zh.html`.
- No engine code, save files, sound packs or custom mods are included.
