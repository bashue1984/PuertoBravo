# Possession: native body-control checkpoint

The ordinary possession controller operates the existing canonical adult NPC.
It does not replace the player with a cloned profile. The player retains their
identity, memories, progression and account.

## Ordinary NPCs

Activate Spirit powers, select an eligible adult and choose Possess selected
person from Spirit and reincarnation. This checkpoint supports ordinary outdoor
civilians, enemies, gang members and police who have no competing controller.
Start outdoors on foot. Mission roles, network actors and people who already
have another controller remain unavailable.

Use arrows to walk, Shift to run with the body's finite stamina, Q to select,
Space to attack and Enter to pick up nearby money, ammunition for the current
weapon, or a weapon when unarmed. M, I and Escape open the body menu. F1 describes
the controls. The menu offers release, fists/current weapon, native medical
attention and voluntary surrender.

Personal cheats are masked without changing their saved choices. The body
retains its actual health, age, disease, injuries, needs, weapon, cash and
ammunition. It does not borrow the player's skills, range or equipment.
World clock, calendar, faction and ambient simulation toggles continue.
The body moves and attacks on world time; a stopped clock stops it too.
Native smoke, height, reach and firing cadence still apply. Unsupported weapon
types announce their limit instead of borrowing a player weapon implementation.

Finite ammunition is held in the NPC's existing pocket, shared by control, AI,
robbery and death loot. Its initial amount is the same magazine that native
robbery could already recover, materialized once. Re-entering or previously
robbing a body does not refill it.

## Release and death

Both voluntary release and host death transfer the ordinary NPC's actual cash,
pocket items, weapon, remaining ammunition, protective equipment and held food
portion to the spirit. The owner is emptied before delivery, without a robbery
event or a free weapon magazine. Death then follows the native NPC settlement;
the same assets cannot also become ground loot. Newly acquired assets can be
transferred once on a later visit. Unknown mod items or incompatible weapon
metadata remain with their owner instead of being erased.

Returning to spirit does not heal the corpse, create a double, grant
reincarnation progress or invoke the player's hospital/heir path. Voluntary
release leaves the NPC alive with their actual condition and consequences.
Control generations invalidate old menus and held input across both transitions.

## Loyal core members

A canonical core member is an explicit exception, including younger members
following their native age-appropriate routines. The spirit accompanies and
oversees them while their native AI retains control. Player movement, attacks,
forced pickups, medical purchases, surrender and weapon-switch commands cannot
drive that member. Q observes targets; status and the body menu remain available.
M, I or Escape allow the spirit to leave.

The core member keeps all belongings. Ordinary possession transfer refuses core
membership before touching the pocket. Voluntary gifts use a separate consentful
transaction. Shared source protections remain available through the core
membership rules, without enabling the player's personal cheats on an ordinary
host.

Only a genuinely accepted visit calls the core blessing entry point. Loading a
saved visit does not count as another visit. Leaving does not remove the
blessing or change the member's own decisions. A second accepted visit marks
the core's persistent unlimited-benefits state; the core subsystem owns its
actual physiological adapters.

## Persistence and remaining acceptance

The possession state stores canonical body/source IDs and context references,
never a second NPC inside the player's account. Native NPC serialization owns
the actual body and inventory. Rebinding waits until the new Partida is active,
then requires exactly one matching saved actor. Invalid or unsupported contexts
return safely to spirit without creating or reviving a body.

Use M to enter an open building or check groceries. Press Enter on suitable
food or drink to use one serving. See [Grocery checkout](possession-shopping.md).

On foot, stand by an open train station and choose **Travel by train with this
body** from M. Each ticket costs the normal fare from the body's cash and
advances the game clock by half an hour per hop. Strikes and a search for that
person prevent boarding. The spirit normally emerges where the passenger is
released. See [Flying with a body](posesion-vuelo-local.md) for the flight
return rule. Both kinds of trip stay within the current era. A service that
cannot safely leave the current map prevents departure without charging you.

See [Driving with a controller](possession-vehicles.md#driving-with-a-controller)
for Xbox and PlayStation controls and how the driver can pay for fuel or charge.

The posesion data section and editor form configure running speed, stamina
cost/recovery, turning and selection range. Ordinary world physiology and
justice remain enabled. Tests are authored for native control, damage, resource
ownership, stale callbacks and fresh save/load; execution is reported separately.
