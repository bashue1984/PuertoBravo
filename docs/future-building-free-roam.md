# Proposed next update: populated building interiors

Status: planned for the next community update. This document records agreed scope; it does not describe implemented or released behavior. It is separate from the current 1.8.6.1 release and does not wait for another release from the original author. The separate religion and celebration proposal keeps its own later scheduling condition.

## Intended behavior

Replace the isolated, usually empty walking-and-combat spaces with populated interiors. Rename the relevant entry option to **Free roam inside the building**, with matching F1 help and translations. The building's normal business, mission and service menus remain available.

Staff, customers, visitors, police and hostile NPCs should enter and leave for real reasons. They should use the same identities, possessions, relationships and crime records they have outside. Indoor free roam should support the ordinary interactions that make sense there, including navigation around tables, counters and shelves, conversation, shopping and permitted combat.

An empty room is not an automatic way to cancel a police search or clear wanted status. Police follow the existing pursuit and evidence rules: an officer who sees an entry can follow or search; an officer who genuinely loses the trail must not gain knowledge of the player's location merely because an interior exists. Hiding can work through normal loss of detection.

## First achievable delivery

Start with one existing grocery shop and its adjacent street as a complete route through the real game. Provide a modest, data-defined interior with a public entrance, counter, shelves, walking space and an exit. Reuse its existing shop stock, till, ownership and manual work-shift systems.

The first delivery must demonstrate all of the following together:

- The actual employee and a bounded number of actual customers enter, navigate, interact and leave according to opening hours and their current purpose.
- A pursuing officer or hostile NPC can cross the same doorway when the existing access and pursuit rules allow it.
- The player can move, select people and objects, use normal relevant interactions, open the building's ordinary menus and return to the street.
- The grocery work shift retains its manual order controls and gains consistent world-time behavior described below.
- Saving, loading, leaving, returning and changing playable body preserve the same people, stock, receipts and building state without duplication.

After this complete route passes native acceptance, extend the common interior adapter to other compatible shops and food venues. Larger buildings, multiple floors and unusual premises can follow through their existing layouts. Do not claim that every building has been populated merely because its menu has been renamed.

## Navigation, access and sound

Interior layouts belong in native game data with editor support: rooms or walkable areas, obstacles, doorways, entrances, exits and usable landmarks. Pathfinding must route around counters, shelves and tables, respect closed or locked doors, and avoid spawning or trapping an actor inside an obstacle. Entering and leaving must preserve the correct building, street, floor and position.

Keep the existing restrictions on opening hours, private areas, sealed premises, vehicle entry and mode permissions. NPC purposes and lawful pursuit must use explicit native access rules; they do not gain universal permission to enter every locked room. Existing interior combat and free-travel permissions remain authoritative.

Provide keyboard-only navigation, understandable position and landmark announcements, target selection, F1 help and spatial cues for footsteps, doors and actual people. Use existing suitable sounds first. Indoor distance and occlusion must inform audible cues and detection; an ambient sound must not invent an actor, a witness or a crime. Preserve independent control of music and speech and the protected player music folders.

## Canonical NPC ownership and schedules

An actor crossing the doorway transfers between the existing street and interior contexts; it is not replaced with a decorative copy. Use stable canonical identity and a single authoritative owner for each active actor. The same NPC must not tick, age, consume needs, receive wages, witness an incident or drop possessions twice because two contexts retain references.

Store interior presence, position and purpose where native persistence can restore them. Re-entry and reload must not replenish the same person's wallet, duplicate a corpse or repeat a pickup. Keep named family, employees, mission targets and persistent visitors distinct from replaceable background population.

Schedules must use the building's actual hours and the actor's existing needs or assignment. Use bounded population and pathfinding work; do not create new crowds every frame or every menu visit. Loading a room must not advance an inactive era's population. Preserve the existing symmetric era pause and its explicitly supported property-accounting exceptions.

Indoor interactions reuse the native ownership, inventory, stock, payment, mission, witness and damage systems. A shelf or table is not an unlimited loot source. Q, Tab and B selection, E actions and stale-target rejection must remain consistent across the doorway, including an observer spirit's existing restrictions.

## Manual shifts and world-time controls

Manual work screens, starting with the grocery shift, must leave **Backspace** available for the existing world-time controls whenever their current permissions allow it. Opening that control must not abandon the shift, discard an order, replace its active player or create a second shift. Returning restores the same order and menu context. Do not grant time cheats to a mode or player that currently lacks permission.

Customer patience, customer arrival intervals and timed shift events must use the same effective world-time progression as the surrounding world:

- Normal world speed retains the existing timing.
- Slow world speed slows those timers by the same factor.
- At zero world speed, patience and timed shift events stop.
- Manual order selection, quantity entry, confirmation, cancellation and other permitted player inputs remain usable while the world is slowed or stopped.
- A valid manual transaction may commit its ordinary result once; a frozen timer must not fabricate customers, complete timed tasks, repeat wages or replay a reward.
- Real time spent in a time-control menu must not unexpectedly become a backlog of expired customers when the menu closes.

Use the native separation between world time and player input. Do not add an unrelated wall-clock timer to the shift. Preserve the current automatic/manual work distinction, save behavior, interrupted-action handling and existing calendar cheats, including Groundhog Day. A repeated calendar date is not evidence that the same elapsed shift event should run twice.

## Acceptance before implementation can be called complete

| Area | Required native evidence |
| --- | --- |
| Doorway continuity | The same staff member, customer, pursuer and hostile NPC cross in both directions with unchanged canonical identity and possessions. |
| Access and pathfinding | Open, closed, locked and sealed entrances behave according to native permissions; obstacles are avoided and exits remain reachable. |
| Detection and pursuit | A visible pursuit continues indoors; a genuinely lost trail does not reveal the player; an empty interior does not automatically clear a search. |
| Ordinary interactions | Indoor shopping, accepted conversation, permitted attacks and finite pickups use the existing transaction and crime paths. Repeating a stale callback cannot repeat an outcome. |
| Scheduling and ownership | Opening hours, need-driven visits and bounded occupancy work without duplicate spawning, double ticking or teleporting unrelated mission actors. |
| Persistence | Save/load, re-entry, body changes and era travel preserve actor ownership, building stock and receipts; inactive-era NPCs stay paused. |
| Work controls | Backspace opens and closes the native time controls during a real grocery order without cancelling or cloning the shift. Existing permission denial still works. |
| Timing | Normal, slow and stopped world time affect patience and shift timers proportionally; valid manual inputs still work, including at zero. Resume and reload do not replay elapsed events or rewards. |
| Accessible presentation | Keyboard and controller paths, screen-reader text, F1 help, landmarks and actual spatial sounds make the interior navigable without sight. |

When implementation begins, run the architecture checks first, then focused tests through real entry, movement, pursuit, work and save handlers. Deliberately break actor transfer, time scaling and transaction deduplication once to prove that those tests detect the failures, then restore the implementation. Do not weaken outdoor controls or timed live broadcasts to make an interior test pass.
