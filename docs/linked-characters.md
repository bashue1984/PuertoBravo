# Taking a character between Puerto Bravo and Frente Sonoro

This is a development feature. The public Puerto Bravo cheats 1.8.6.1 release and [Héctor’s original Frente Sonoro 1.4.10](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.10) do not include the character link.

## Which edition do I have?

Open Frente Sonoro. If the second entry on the main menu is **Puerto Bravo. Character and local practice**, you have the linked edition. The military base in Puerto Bravo can also open the original game. If it offers to download Frente Sonoro, that download is the original game from Héctor’s release. It checks the version and file digest and leaves existing installations alone.

Both games keep their own story, difficulty, missions and settings. Opening the other game from a military base pauses Puerto Bravo. Close Frente Sonoro to return to the base. If you choose to record a result, a newly completed local replay outside the tutorial can count once at the base. A win can reinforce the gate up to its limit. Linked practice does not create a scored replay.

## Start in Puerto Bravo

1. In an offline game with cheats enabled, use an adult character in their own living body. Open the Frente Sonoro character link on the phone. Confirm **Send to Frente Sonoro** and save Puerto Bravo. The save records the outgoing revision. Keep that save for your return.
2. In the linked edition, choose **Puerto Bravo. Character and local practice** and **Load shared character**. Select the character summary to review the shared locker.
3. Choose **Unranked practice** and a map. Practice uses the local Conquest rules. For the ordinary story, choose **Play** and **Campaigns** in the main menu. An optional setting uses your name for a generic soldier. It preserves named story roles and custom names. The campaign still starts or resumes through Frente Sonoro’s own menus.
4. During practice, press **Escape** and choose **Character and cheats**. The following options apply only to this local practice session.
   - **Rob selected bot** collects 25 euros from a visible opposing bot you selected with **Tab**. Each opponent pays once per round. Automatic collection uses the same limit. Neither method takes money from teammates or human players.
   - **Use a first aid kit** restores up to a quarter of maximum health. **Reusable first aid kit** lets you keep your last kit. You must have at least one.
   - **Restore health while active** refills health while you are standing. It does not revive you.
5. Choose **Send to Puerto Bravo** before quitting. Unsent changes are held in memory. The link works without an account. It is unavailable on a server, in network play, while spectating or during replay.
6. Load the same Puerto Bravo save, open the link and confirm **Receive changes from Frente Sonoro**. Save again. The amounts earned or used apply once to that character. Money spent on the Puerto Bravo side is still spent.

## Start in Frente Sonoro

Choose **New Frente Sonoro character**, enter a name and choose a character. New local characters begin with two first aid kits. Send the character. With cheats enabled, use **New game from Frente Sonoro** in Puerto Bravo to begin a separate new story. To continue an existing linked story, use the phone in the original save.

## What travels?

| Part of the character | How the link handles it |
| --- | --- |
| Name, health, cash and kits | Practice starts with your health percentage. The return uses the last active percentage, money and first aid kit changes. |
| Carried items, equipment and skill values | The locker retains identifiers and counts. Some names appear as internal identifiers. The other game can use only the items it understands. |
| Local practice | Records completed rounds, bot collections, acquired class kits and personal document discoveries. The stored items do not complete missions. |
| Vehicles, mounted turrets and buildings | World objects stay in their own game. A mounted turret does not become a portable item. |
| Progress | No campaign flags, save slots, online profiles, rankings or mission objectives are exchanged. Using the link marks the Puerto Bravo save as using cheats. |

There is one exchange slot at `data/enlace_personaje.json` in the linked installation. Replacing it asks for confirmation. If it has changed, reload the latest revision before sending. If a Puerto Bravo save is older than its own last export, return to the save made immediately after sending. If you have already spent the last kit in Puerto Bravo and the incoming transfer needs one, obtain a replacement before trying again.

## For developers

The optional adapter targets the [official 1.4.10 source](https://github.com/hxebolax/FrenteSonoro/tree/e79008abfd3ffce2ee8e94fdd0313f70f36cca74). From the community repository with Python 3.15 and a clean, full Git checkout at that commit, use separate directories for each original and the new output.

```powershell
python -B herramientas/preparar_enlace_frente.py --source C:\src\FrenteSonoro --check
python -B herramientas/preparar_enlace_frente.py --source C:\src\FrenteSonoro --output C:\build\FrenteSonoroEnlace
```

The output parent must exist and the destination must be new. The first command checks the original Git commit, tree, files and insertion points, and compiles the changes in memory. The second prepares source in a fresh folder. Use the build tools of that copy for a Windows executable. Put the resulting linked game in `FrenteSonoroEnlace` beside or inside Puerto Bravo. Do not point test data or settings at a live game. Keep saves in their own games.

The Windows test job uses an isolated copy with dummy audio and video. It opens the original and linked menu paths, enters practice, uses a first aid kit and checks the return file. This is source testing. A packaged build, physical keyboard and screen reader playthrough still need verification.

Original games by Héctor J. Benítez Corredera and contributors. Community integration and tests developed with OpenAI Codex. The adapter preserves separate work and notices. Check the respective [Frente Sonoro license](https://github.com/hxebolax/FrenteSonoro/blob/v1.4.10/LICENSE), [content notices](https://github.com/hxebolax/FrenteSonoro/blob/v1.4.10/LICENSES_en.md) and [Puerto Bravo license](https://github.com/hxebolax/PuertoBravo/blob/v1.8.7/LICENSE) before distributing a build. No Frente Sonoro distribution is included here.
