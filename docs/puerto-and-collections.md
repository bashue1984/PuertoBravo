# Visiting the coast in Puerto Bravo

These features are on the development branch. The **Local road vehicles**, **Local boats** and **Local aircraft** menus, the new port and the shared seats all work without launching Frente Sonoro. They are for offline play. The optional [character exchange](linked-characters.md) is a separate way to play a practice round in the other game.

## Visit Puerto de las Campanas

Follow the east coast road from Ronda de Levante or look for a connection by bus, train or small plane. From the sea, look for the dock between Puerto Bravo and Cala Brava. Explore four neighbourhoods and 24 places, including two fishing spots, a fish market, lodging, a home and a bell foundry. An air journey stays in the era in which it began. This also applies to changes of destination, scenery announcements and unplanned landings. This is an original Puerto Bravo town. It does not load Frente Sonoro maps, campaigns or missions.

## Meet the veterans

Look for **Nela Soto and Bruno Rial** from El Último Relevo at Las Boyas Pier. **Vera Arce and Saúl Tena** from Las Postales spend time in Las Arcadas. Use **J** to ask each about their years in the service. Each person has a different memory, and earns a little trust the first time you listen.

These are original local residents with persistent belongings. They start as friendly groups. When both pickup on passing and the collect-everything cheat are off, the four can collect nearby loose cash, valuables and compatible equipment. They leave mission objects and reserved belongings alone.

## Choose a vehicle

Visit a road dealer, a boat shop or an airport. Find the local fleet entry for that type of travel. Press F1 on a model to hear its description. The seven land models include the **Verbena parade tank**. The Verbena costs 52,500 game euros before any shop adjustments. It uses Puerto Bravo’s heavy vehicle driving controls and can carry freight. There are also three boats and three aircraft. The original vehicles can appear in local road and sea traffic. The Mirlo can cover a news flight. There are no new fixed-wing NPC routes.

## Optional names from your own catalogue

The collection reads display names and broad vehicle categories. It does not copy audio, maps, character files, simulation rules, or online profiles. The equipment entries are editions of Puerto Bravo items. They share the underlying item’s controls and stock. The vehicle names can be paired with compatible Puerto Bravo models.

If you already keep your local Frente Sonoro game in a folder called `FrenteSonoro` or `FrenteSonoroEnlace` beside or inside Puerto Bravo, its `data/datos` folder is recognised at startup. No second process is needed. Alternatively, the game recognises personal catalogue files in these locations under Puerto Bravo.

- `data/catalogos_locales/FrenteSonoro/armas.json`
- `data/catalogos_locales/FrenteSonoro/vehiculos.json`

The personal directory takes priority. Each file is optional. Restart after changing catalogues. The reader accepts bounded JSON objects. Each entry needs a stable key and a short display name in `nombre`. Vehicle entries also use `categoria`, which accepts `tierra`, `agua`, `aire` or `fijo`. No program or script is accepted. Missing files leave the original game models available. Restoring the original keys brings back the matching equipment collection.

The [1.4.10 catalogue](https://github.com/hxebolax/FrenteSonoro/tree/v1.4.10/data/datos) compatibility check counts 263 equipment entries and 197 vehicle records. The 197 consist of 76 land, 50 air, 21 water and 50 fixed entries. These are catalogue names. The number of different playable vehicle models added by Puerto Bravo is 13.

## Browse your collection

- In a gun shop, open **Frente Sonoro collection**. Pick an edition, then the Puerto Bravo model you want it to use. Check the quoted price before pressing Enter. Escape cancels. If you already own that model the edition costs a tenth of the normal price, with a one-euro minimum.
- The all-weapons cheat also grants the loaded collection. Open **I → Weapons → Frente Sonoro collection** to choose an owned edition or restore the original names. Repeated names are numbered. Each equipment page contains up to 12 entries and a Back option.
- For a vehicle, choose **Custom names** for the model you want. You pay for one vehicle. A custom name does not change what the model can do.
- Choose **Fixed installations** in the collection and select an owned entry at a military base. The first installation gives one reinforcement up to the base limit. Changing its name cannot earn repeated reinforcements.

## Where to find a fixed seat

Every gang base that is visible on the map has a post outside, including rival bases before a takeover. You can also use a seat without joining a gang at these four landmarks.

- Garden of Four Chimes in Puerto de las Campanas
- Villaseca Square Fountain in Villaseca
- Lion Fountain in San Lucero
- Ashford Park in New Calder in 1929

Listen for the cue as you approach on foot or press **C** nearby. Press **F** to sit down and **F** again to stand. A nearby vehicle has priority, so the base menu also offers **Take the seat**. Another person can take a free seat for a short turn. Auto-pickup only affects loose items. Changing places releases the seat. Sitting does not give you the property, add anything to your bag or change your equipped model. While seated you stay in place. Use the usual on-foot action key. If you sit with a portable post already in hand, the two count as one action with double the usual game effect. Press **0** to put away just the portable post or **F** to leave just the seat. If you stand up with the portable post still out, press **0** before walking. Press **V** for your current status.

## Use a portable post

Choose an eligible model you already own and open **I → Weapons → Use as a portable post**. On foot you stay in place while it is in hand. Press **0** to put it away and move again. Press **0** again to bring it back. If you remapped the holster key, use that key instead. To carry the model normally again, choose **Remove the portable post** while it is in hand. This works without another game installed.

With a personal catalogue, **I → Weapons → Frente Sonoro collection → Fixed installations** also lets you pair an owned entry with a model you have. This turns on the portable stance and uses that edition’s name. The post uses a shared Puerto Bravo game effect. Your model stays in your inventory with its existing supply. No shared seat is taken. Removing the portable edition keeps your collection entry available.

## In a vehicle

Press **0** to turn the temporary roof post on or off. In the driver's seat, press or hold **Ctrl** to use it. Either Ctrl key works. Space keeps its usual vehicle action. The roof post is independent of the item in your hand and adds no permanent upgrade. Leaving the vehicle ends the effect. Your portable selection is still available on foot.

## Dreams on a repeating date

Sleeping can trigger a dream before the first midnight, even during a nap. Once the game records a dream, automatic dreams wait until the calendar advances. This includes dreams the character does not remember. With Groundhog Day enabled the clock can keep running on that same date. Turn it off until the date changes if you want another automatic dream. Choosing **Every night** increases the chance of getting an eligible dream when sleeping.

Original games by Héctor J. Benítez Corredera and their contributors. Community additions and tests developed with OpenAI Codex.
