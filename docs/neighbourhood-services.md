# Neighbourhood services: community 1.8.5.6

This development batch adds a paid milk round and a finite-stock rag-and-bone collector. Release availability and local installation must be checked separately. The [English manual](../data/docs/manual_en.html#community-neighbourhood-services) explains player controls.

## Milk round

Mercado Central offers a round to four existing Puerto Bravo homes: piso_centro, piso_playa, casa_ronda and casa_puerto. The player buys actual ordinary milk lots, delivers the requested quantities on foot and returns for the reserved completion wage. Existing vehicles can be used between stops, and the menu can mark the next GPS destination.

The initial depot holds 64 units and €128, with a base completion wage of €8. Each household starts with €20 and orders one unit. These are game-economy design values, not researched historical prices. Native price and wage adjustments still apply. Funds and goods are saved; calendar changes do not replenish them. Accepted rounds are limited to genuinely later dates. Household pantries retain delivered lots.

Cancellation keeps purchased milk and returns only the unpaid wage reserve to the depot. Completed or cancelled contracts cannot pay again. Adult-heir continuation preserves world accounts and carried food, settles the former worker's unfinished contract and retains the native expiry-rebasing policy. Genuine NG+ resets the world ledger. Native job progress must be committed once, together with payment, before sound or speech feedback.

## Collector

The Polígono Hierro frontage is at block [2,6], east side, position36. It uses the existing city streets and shop sound. The place is local-only and has its own identity.

Initial stock is 20 real vehicle components plus the portable valuables herramientas and aparejos. The till starts at €2,000 and capacity is 80 units. Components are bought for €12 and sold for €18; accepted valuables use native market valuation with a 25% resale margin. All settings are editable in the data. Neither stock nor cash resets with the day.

The player selects the exact carried item, including otherwise-equal duplicate entries. Trading preserves the complete item payload and theft flag. Native theft accounting and market saturation apply once. Components can repair real vehicle damage. The valuable called herramientas is a collectible, not a source of repair components.

Installed furniture, remote storage, weapons, ammunition, jewellery equipment and food are excluded from this first collector. Existing data does not provide portable furniture condition or a furniture repair operation.

## Integration boundaries

Use registered subsystems and leaf Estado objects; no additional Partida base class is introduced. Preserve flat state keys across language conversion, world ledgers through adult-heir continuation and reset them for genuine NG+. Current body, location, menu generation, price, stock and cash are checked at confirmation. Malformed finite accounts must not silently reseed.

The first batch does not add NPC delivery routes, dedicated milk floats, bottle deposits or a battery-charging simulation. Native electric-motorcycle data currently uses the ordinary fuel abstraction; merely marking a vehicle electric disables that consumption and does not create a battery system.

No music or external sound assets are added. Existing music choice and local-track preservation remain in effect.
