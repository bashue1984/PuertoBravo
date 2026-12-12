# Historic shopping district and guided purchases

Community 1.8.6.1 retains the connected Lyons/Wimpy recreation, distinct food hall and dining counters, stairs and lifts, and neighboring fish-and-chip and sweet shops. They remain composite recreations, not a claim of one exact historic floor plan. The existing finite commerce and native inventory systems are preserved.

The supervised childhood-shopping adapter is now implemented and tested in the current source. From age six, three independent activities use a living canonical adult guardian, a fifteen-minute narrated trip, safe food choices, actual player money, native shop stock and cash, and carried-food lots with expiry. Repeat purchases remain paid and do not duplicate annual progress. Body, guardian, menu and time changes invalidate the pending purchase. It does not grant free roaming or adult business actions.

See [the current guide](community-1.8.6.1.md#childhood), [shopping mechanics](childhood-shopping.md), [heritage research](future-historic-venues.md) and [service-area businesses](service-area-businesses.md). Focused source evidence is not a claim of a published package or verified local installation.

## Archived planning and version record

The text below records the earlier scope and its original evidence. Its future-tense statements and superseded rules are historical, not instructions for community 1.8.6.1. The current section above and the new guide take precedence.


Development follows the published city-life release. This document describes intended acceptance, not completed content or a released build.

## Places and services

Build a clearly labelled composite recreation, rather than claiming an exact historic floor plan or year. The Lyons Corner House has a connected ground-floor food hall and Wimpy counter, with stairs and a lift to a dining room and tea room. A fish-and-chip shop and sweet shop have separate neighbouring street entrances. The source references and historical qualifications remain in [the historic venues proposal](future-historic-venues.md).

Food hall and shop purchases create the game's native carried food lots. Counter service and table service remain distinct; seated food is consumed only when its order completes. A cancelled or interrupted order cannot charge twice or grant a second meal. Stock, prices, quantities and food effects are spoken before confirmation, with keyboard operation and F1 help. Local music remains protected.

## Native integration

- Floors use native map type `interior`, `localidad: puerto_bravo` and `edificio_id: lyons_entrada`. They retain real player position and map in saves. Arena and shooting-gallery saves retain their original return-to-entrance behavior.
- Doors remain native `salida` places with `a_pie`, `a_lugar` and explicit duration, adding `puerta_interior` and the canonical `edificio_id`. Every street, stair and lift route has a valid return route.
- A floor transition within the same locality preserves the current job. Leaving for another locality keeps the game's normal job-ending behavior.
- The existing vehicle-building cheat permits the same occupied vehicle through a door. Without it, the player must disembark. Late callbacks revalidate player, body, map, door, target, opening state, vehicle and top menu; no vehicle is cloned. Flight state is retained while travel speed stops.
- Interior weather and background traffic must behave as indoors, while exterior maps retain their existing weather and traffic.
- Commerce is a registered subsystem with its own saved state. UI selects offers; one transaction owns payment, stock, native item creation or consumption, and any actual owner proceeds. Player and NPC purchases use the same stock ledger. Native passive business income must not be duplicated.

Ordinary shop interactions require the adult stage. Guided child shopping needs an explicit supervised flow and is a later adapter. Historical currency conversion, roadside services, milk delivery, bottle returns and rag-and-bone jobs remain separate batches.

## Acceptance evidence

Verify actual keyboard routes in both directions, stairs and lift, save/reload on each floor, no-cheat refusal, same-vehicle flight preservation, and the original arena behavior. Exercise cancelled, covered, replaced-player, changed-world and closed-venue callbacks.

Verify takeaway receipt, expiry and quantities through save/reload, partial transfer and later consumption. Exercise funds, capacity, sold-out stock, changed prices, duplicate confirmations, interrupted table service, player and NPC purchases, ownership and replenishment. Keep NPC purchases and business payouts from creating duplicate money or stock.

Use architecture checks first and meaningful native tests for the changed paths, with deliberate regressions proving the guards. Then update English and all existing manual/editor languages and the current news entries. A release requires source gates, actual compiled probes and verified packages; development tests alone are not a release or local installation.

## Integrated source validation

The 1.8.5.4 integration retains the acceptance criteria above. Separate Windows runs verified 48 native navigation cases, 73 commerce cases, 77 UI cases, nine focused NPC duration/save cases and the ten-step source rehearsal of the future compiled probe. Architecture gates, strict English and deliberate faulty-control runs also passed in those focused branches. Native food hydration and walking companions were preserved when correcting two mistaken test expectations. Existing cooking/schema and neighbouring NPC/business/heir tests were exercised in the component branches. These counts overlap across runs and are not a combined-suite total.

The assembled source still requires its catalog/header generation, combined source gates, actual compiled probe and authenticated packages before release. No local installation is performed by this workflow.
