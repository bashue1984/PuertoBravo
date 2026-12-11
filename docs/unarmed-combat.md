# Punches and kicks

Open **I → Weapons → Unarmed combat** and choose **Fists: punch** or **Feet: kick**. Both are available from the start, with no purchase, ammunition or separate weapon item. Your choice is saved separately with each protagonist.

Your usual attack controls perform the selected strike. Q keeps its normal targeting behavior. The standard player cadence, held attacks, manual presses, strength, skill improvement, self-defence and combat cheats use the same combat path as fists. A kick does not automatically attack when selected.

In the standard local-world profile, a kick deals 1.5 times fist damage, reaches 1.1 times as far and takes 1.4 times as long between held attacks. Fist accuracy is retained. Modded fist statistics are respected before these multipliers are applied. Both styles use the game's existing swing and impact recordings.

The player remains unarmed for disarming, police, holstering, storage and throwable-weapon rules. Feet cannot become a dropped, sold or thrown weapon. Ordinary punches-only gym bouts retain punches unless the existing gym weapon cheat permits otherwise. Childhood supervised activities use their own nonlethal activity rules; this selector does not start those activities or bypass childhood combat restrictions.

Kicks are a local community feature. Network games keep the existing server-authoritative fist behavior. The saved preference is retained for returning to local play.

For mod authors, `data/datos/combate_sin_armas.json` contains the kick profile, with an editor section named **Unarmed combat**. The kick profile changes physical fist statistics and the impact sound; they do not replace weapon identity or ammunition rules.
