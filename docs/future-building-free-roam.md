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
- At least one ordinary NPC who is not a phone contact uses their own parked vehicle for the visit: return to the vehicle, drive, park, enter the shop, complete a real purchase, leave and resume the vehicle routine.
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

## Connected walking, driving and shopping routines

Ordinary NPCs, including people who are not named contacts, should reclaim and use their own parked or stopped vehicles when their routine calls for travel. Ownership must come from the native owner record. A nearby empty vehicle is not automatically theirs, and returning to a vehicle must not manufacture a replacement or transfer somebody else's title.

Treat walking to the vehicle, boarding, driving to a destination, parking, leaving the vehicle, entering a building, shopping or using a service, leaving and returning to the vehicle as one interruptible routine. The same canonical person and vehicle persist throughout. Use native seats, keys or access rules, parking positions and traffic/navigation modes appropriate to the vehicle. Reuse walking where the destination is nearby or the vehicle cannot reach it. A doorway, parked car or completed shop menu must not make the actor disappear without a corresponding location and continuing purpose.

Visits should perform actual outcomes. Customers spend their own finite funds, reduce the shop's real stock or available service capacity, receive actual items, and consume or use those items through native systems when appropriate. Staff income, tills, ownership, receipts and crime consequences keep their existing rules. Merely standing outside a shop, playing a sound or displaying a purchase message does not count as buying something. An unsuccessful or unaffordable purchase must not grant goods, charge twice or reset the NPC's wallet.

Respect interruptions and changed circumstances. If the owner is interrupted, the shop closes, the route becomes blocked, the vehicle is occupied, stolen, inaccessible, damaged or destroyed, retain the real state and choose an appropriate native wait, alternate route, walking journey or abandoned errand. Do not teleport a stolen car back, duplicate it, revive a dead owner or silently repair damage to finish the routine. Preserve existing mission control, lawful pursuit, vehicle ownership and the player's current access rather than forcing every NPC to board immediately.

Keep simulation bounded. Only actors and routes supported by the active simulation should receive detailed navigation work; this proposal does not require every NPC to tick physically while offscreen. Persist enough canonical ownership, destination, parking and transaction state to resume supported routines without an extra actor, vehicle, purchase or reward. Inactive-era routines remain subject to symmetric era pause. Any existing abstract offscreen scheduling must reconcile with the same records before returning to detailed simulation.

## Clear era labels for remote property management

Remote building menus must identify the building's actual era and explain when the entry is management-only:

- While in 1929, an inaccessible present-era building available only through the remote menu is labelled **Present day**.
- While in the present, a remote-only historical building is labelled **1929 / Past era**.

Derive the label from the building's native era metadata, not the current player's name, active calendar or a similarly named building. Keep the building name, ownership and available management actions understandable alongside the era label. F1 help and translations must explain that remote management does not physically take the player there or make its interior, shop counter or services locally accessible.

These labels clarify existing cross-era management. They do not change current titles, purchases, upgrades, property income, genuine round-trip payouts or their saved deduplication receipts. Any separate physical travel action retains its existing requirements and explicit wording.

## Separate movement-direction preferences

Provide four independently saved cardinal-versus-turn settings: **Walking**, **Driving**, **Swimming** and **Flying**. Players may choose a different control style for each; changing one must not change the other three. Walking also governs ordinary running. Turning mode retains the native steering, acceleration, coasting, braking and reversing mechanics. The immediate changes of heading described below apply only to cardinal mode.

In cardinal mode, arrows consistently mean **Up = north, Down = south, Right = east, Left = west**, using the world's cardinal directions rather than the actor's heading. The actual native movement mode selects the saved preference:

- Walking applies while on foot on the ground.
- Driving applies to vehicles moving on the ground, including aircraft and other flyable vehicles until they actually take off.
- Swimming applies to a swimmer and to vehicles operating in their native water-travel mode.
- Flying applies to unassisted flight, jetpacks and vehicles that are actually airborne.

Arming flight mode or selecting a flyable vehicle is not itself a takeoff. Landing, entering or leaving water, boarding, disembarking and changing bodies must select the correct preference without copying it into another setting or losing the saved choices.

For driving, swimming and flying in cardinal mode, the chosen direction sets the horizontal heading while the native scalar speed, acceleration, coasting and braking rules remain in force. Pressing the current direction accelerates normally. Pressing its opposite first brakes to zero, then accelerates in reverse; it must not instantly reverse a moving vehicle or swimmer.

A newly pressed perpendicular direction changes the heading immediately without reducing the current speed. For example, hold North while travelling north, then press East: the vehicle immediately travels east at its existing speed and can continue accelerating normally. It does not retain a separate northward velocity, wait for northward motion to decay, or gain a diagonal speed bonus. This supersedes the earlier independent-component interpretation.

Releasing the active direction without pressing another direction does not turn the actor or vehicle. It keeps its heading and slows according to its native coasting or drag. Pressing East afterward immediately selects east and accelerates from the speed that remains. Apply these rules equally in every direction, to ground vehicles, water and air vehicles, swimmers, unassisted flight and jetpacks, subject to each mode's native limits.

For overlapping keys, use the most recently genuinely pressed direction as the active cardinal command. An older still-held key must not repeatedly reclaim control through operating-system repeat events. When the active key is released, coast until a new genuine direction press; this explicit priority avoids unwanted turns from an older held key. Treat this key-priority rule as an implementation default to validate in play, rather than a separate request from the player. Opposite-direction input always retains the brake-before-reverse rule.

A genuine fresh key press after release should process one permitted native movement update immediately without waiting for the movement cooldown. Where native movement uses discrete walking steps, retain that immediate step. Where it uses acceleration and braking, process those mechanics immediately from the current velocity; bypassing the input cooldown does not grant full speed or skip braking before reversal. Perpendicular heading changes preserve the current scalar speed as specified above. Holding an arrow should continue walking, running, swimming or flying at that mode's normal repeat rate. Operating-system key auto-repeat while the key remains held must not be counted as new manual presses. Base held movement on elapsed player movement time and the native rate, not the number of key events or rendered frames; prevent runaway acceleration and duplicate updates from the same press.

This changes directional input and fresh-press handling, not movement permissions. Preserve collisions, terrain and doorway access, real ability limits, engine and takeoff requirements, vertical controls, native autopilot behavior and existing world-time versus player-time semantics. Blocked movement remains blocked. Menu focus, pauses, focus loss and body or vehicle handoffs must not leave a held key acting on the wrong player, vehicle or screen.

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
| Vehicle routine | An ordinary noncontact owner and a persistent contact each walk to their own parked vehicle, travel, park, shop inside, leave and return to that same vehicle. No actor or vehicle is duplicated or disappears between steps. |
| Real purchases and interruptions | Finite NPC money, shop stock and service capacity change once for a completed transaction; acquired goods are actually used when appropriate. Unaffordable, cancelled, closed-shop, interrupted, stolen/occupied/destroyed-vehicle and save/reload cases conserve ownership and contents. |
| Bounded simulation | Detailed active routes respect native traffic and vehicle modes without forcing all offscreen NPCs to tick. Resume reconciles canonical records; inactive-era routines do not advance. |
| Remote era labels | From 1929, remote-only present buildings say Present day; from the present, remote-only historical buildings say 1929 / Past era. Help distinguishes management from physical access, and titles, upgrades and payout receipts remain unchanged. |
| Movement preferences | Save four independent Walking, Driving, Swimming and Flying settings; verify all four cardinal arrows and existing turn behavior. Real ground/water/air transitions, including a landed aircraft, select the correct preference without changing the others. |
| Acceleration and reversal | Turning retains native handling. In cardinal driving, swimming and flying, each direction accelerates normally; its opposite brakes to zero before reversing. Verify swimmers, unassisted flight, jetpacks and water/air vehicles, including rapid genuine taps without bypassing the applicable acceleration or braking rules. |
| Perpendicular motion | Hold North, then press East: immediately redirect east at the current speed, even while North remains held. Releasing the active direction alone keeps heading and allows native slowing; pressing a new perpendicular direction selects it and accelerates from the remaining speed. Repeat for all directional pairs at rest, partial and maximum speed. No residual diagonal component, automatic braking or extra top speed. Older held-key repeats must not steal the direction back. |
| Fresh and held inputs | One genuine press/release is processed immediately as the applicable native step or acceleration/braking update; held arrows retain the normal mode rate across frame rates and OS repeat settings. Blocked movement, focus loss, menus, body/vehicle handoffs and slow/stopped world time preserve native ownership and movement limits. |
| Work controls | Backspace opens and closes the native time controls during a real grocery order without cancelling or cloning the shift. Existing permission denial still works. |
| Timing | Normal, slow and stopped world time affect patience and shift timers proportionally; valid manual inputs still work, including at zero. Resume and reload do not replay elapsed events or rewards. |
| Accessible presentation | Keyboard and controller paths, screen-reader text, F1 help, landmarks and actual spatial sounds make the interior navigable without sight. |

When implementation begins, run the architecture checks first, then focused tests through real entry, movement, pursuit, work and save handlers. Deliberately break actor transfer, time scaling and transaction deduplication once to prove that those tests detect the failures, then restore the implementation. Do not weaken outdoor controls or timed live broadcasts to make an interior test pass.
