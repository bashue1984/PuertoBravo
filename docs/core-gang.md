# Core gang — unreleased

Open Phone → Core gang. Invite the selected real person, an eligible social contact, or an eligible family member. An existing affection, love or trust value must reach 100 before they choose to join. Membership is age-neutral; it does not unlock adult actions or turn family affection into romance. In 1929 the historical partner is identified by the existing family storyline's social ID. When the playable ancestor is the grandmother, that partner is the grandfather. The player cannot enroll their own current body.

Membership is separate from ordinary gangs and their payroll. It has a stable member identity and permanent loyalty, with exact current-body binding. Reincarnation requires an authorized transition receipt; an old body or a different person with the same name cannot inherit current powers. Body and controller changes invalidate outstanding menus and gift consent. State is part of the shared world and survives saved games and changes of playable body or era. No hidden duplicate NPC is created.

## Native protection coverage

| Feature | Native integration |
| --- | --- |
| Mutual protection | Player damage, NPC damage, ally damage, special gas/stun, dangerous food, friendly target selection; blocked before damage-related crime, injury, robbery and death effects |
| Personal belongings | Cheat and ordinary pedestrian robbery, disarming, conversion, possession transfer, corpse harvesting and public death loot are blocked; the member keeps real inventory |
| Voluntary gifts | Separate explicit offer/accept path uses the same finite inventory; equipped gear is not silently gifted |
| Enabled invincibility / immortality | Native NPC damage and natural illness/age guards; immortality stops adult aging and permits childhood growth to18 |
| Needs and hygiene | Actual NPC hunger/thirst/sleep/dirt fields, including elapsed-time simulation |
| Disease / special equipment immunity | Native fictional disease, social health, gas/stun and poisoned-food routes |
| Infinite ammunition / explosives | Actual managed NPC ammo ledger and special-grenade firing; disabled source switches restore finite consumption |
| One-hit spirit damage | Native NPC-versus-NPC damage when the source player's enabled lethal-spirit cheat and spirit threshold qualify; no player kill credit is invented |
| First accepted spirit visit | Heals to the real NPC reference, restores native needs/breath/stress reserves and raises existing aim to1; money and gear are unchanged |
| Second accepted spirit visit | Persistent boolean unlimited capability flag; actual NPC need/reserve and aim/movement penalty adapters, never floating infinity |
| Stress switches | Native crime, danger and health stress categories; unrelated stress remains unchanged |
| Spirit lifecycle | Core members can enter spirit, remain their own actor, and reincarnate into a new adult body. The lifecycle module supplies proof-bound restoration and age100 transition. |

Shared options use the source player's saved enabled choices and normal permission checks, without recursively querying the possessed actor's masked player controls. Multiplayer remains excluded. During passive core hosting, the NPC retains native AI and ownership.

NPCs do not have the player's full skill sheet. This foundation does not synthesize every player action cheat: player teleport menus, all-weapons grants, education menus, player inventory/container expansion, vehicle sale shortcuts and arbitrary player-only minigame outcomes have no general NPC adapter. Native non-player vehicles currently have no universal owner identity; merely riding in a vehicle does not make it a member's property. Further action-cheat and vehicle-owner integration remains explicit follow-up work.

## Social plans

Missed invitations and accepted plans from canonical core social contacts remain pending instead of applying a no-show penalty. Rescheduling checks the actual NPC work hours, venue opening, player agenda and other accepted plans. An active player shift reserves the current day; the game does not invent fixed work hours for quota-based employment. Special events use native event slots. If no slot is available in the search horizon, the same plan waits and is retried, with no duplicate outcome.

Groundhog Day keeps the date fixed; a plan for the next clock cycle becomes reachable on that same date after midnight. The repeated weekday is used for work/opening checks. A stopped world clock does not consume an invitation. Calendar and era simulation still use the native clock; no independent wall-clock scheduler is added.

## Validation

Native suites: test_nucleo_leal.py and test_nucleo_agenda.py, plus the separate core gifts, passive possession and NPC-spirit suites. The tests exercise real damage/robbery/menus/save-load/invitation handlers and compare actual belongings and side effects. Fault controls:
- python herramientas/comprobar_nucleo_leal.py --control proteccion
- python herramientas/comprobar_nucleo_leal.py --control agenda

These commands deliberately break mutual protection or pending-plan retention and require the matching native test to fail with an assertion. CI and manual play evidence must be reported separately.

## Loyalty in ordinary gang roles

A core member can also hold an ordinary gang role. Enrollment binds the actual roster entry to that member's stable identity and initial body; a recycled numeric roster ID, matching name or copied dictionary does not inherit the promise. Native wages, ranks, commissions, work proceeds and heist results still apply. The core member does not desert over unpaid wages, neglect, a failed heist or a breakup, skim business proceeds, steal a loaned vehicle or betray the player under interrogation. Core members cannot injure one another through abstract gang-fight events. Existing arrests and ordinary accident risks remain distinct from betrayal.

Romance can still be declined or ended, and ordinary emotions and disagreement remain. A gang roster entry never turns a child into an adult or makes a family relationship romantic. Membership survives leaving an ordinary gang job; such a dismissal does not turn the core member into a rival.

Native regression suite: test_nucleo_lealtad_banda.py, alongside test_181_banda_propia.py, test_183_foro856_banda.py, test_187_banda_negocios.py and test_187_banda_viva.py. The additional negative control, `python herramientas/comprobar_nucleo_leal.py --control lealtad`, disables the exact identity guard and requires the real stash-theft/desertion test to fail.

## Off-map physical risks

The exact bound roster member now uses their active native invincibility/immortality and intrinsic spirit protection when abstract gang tasks, defence, heists or night shifts would injure or kill them. Immortality prevents death but can still leave an injury; invincibility and a spirit body prevent both. Protection does not turn a failed task into a win, generate a reward, reimburse business losses or cancel lawful arrest. The native test_nucleo_riesgos_banda.py suite checks protected and unprotected death paths, actual roster/actor retention, rewards and remaining business losses.

## Native combat ownership

Core NPC firearm return is resolved at actual firing seams, after ammunition is spent and before hit/damage settlement. The actual defender receives the aggressor's finite money, objects and weapon before reflected lethal damage; neither money nor kill credit is attributed to the player. Spare weapons use typed entries in the same native pocket and can later be offered through voluntary gifts. Repeated or already-empty robbery cannot duplicate belongings. No extra actor, player inventory or synthetic unlimited ammo is created.

Core allies use their real equipped weapon and finite native ammunition (unless the corresponding shared cheat is enabled). The range toggle reaches targets across the loaded map through actual ally, police, conflict and actor attack paths. Contact attacks and one-hit damage keep the core NPC as author. Native ally injury/finishing paths obey mutual protection and enabled immortality/invincibility. Children do not acquire adult combat actions from core membership.

Vehicle protection and infinite fuel follow a real current core occupant or driver; they end when the member leaves. This is not a vehicle-ownership claim and grants no authority to steal another person's vehicle.

Native suite: test_nucleo_combate.py. The return and loot ordering controls are `--control retorno` and `--control botin_npc` on herramientas/comprobar_nucleo_leal.py. Special/grenade return remains separate integration work; do not claim it from the hitscan evidence.

## Canonical gang bodies after travel

Sending a core gang member home, lending them a vehicle and later calling them back uses the existing native NPC snapshot ledger. The exact roster binding, enrolled needs ID and current body or authorized body-change receipt are rechecked before restoring one actor. Current health, aim, money, finite ammunition, typed spare weapons and equipment remain theirs; calls do not replace them with a healthy random ally. An existing current actor is reused, and someone aboard a vehicle or in another active scene is not duplicated. Reused roster IDs and unverified saved rows cannot claim a core body. An explicit dismissal from an ordinary gang job leaves the core person and their possessions intact.

The native test_nucleo_banda_cuerpo.py suite covers loan/send-home returns, JSON load, current-actor reuse, occupied-vehicle refusal, forged body/needs/receipt rows, off-map spirit reincarnation and ordinary-job dismissal. It requires the exact roster-row lifecycle adapter in nucleo_espiritu._filas. The `--control cuerpo_banda` negative control resets returned health to the old random-ally default and must be detected by the actual native call test.

Absent job dismissal moves the one verified native snapshot into its saved map before removing the job. A retirement receipt preserves that pending row across a save taken before restoration. On loading the actual map, native bodyguard restoration runs first; the retired member then uses a remaining placeholder or one proof-bound actor at their saved coordinates. No job removal occurs when identity or belongings proof is incomplete. Current-map and other-map JSON round trips check the same body, finite inventory, health and position, alongside an existing ordinary bodyguard.

The core combat and gang snapshot modules defer their native lifecycle dependencies until actual gameplay. They can therefore be imported safely from the early cheat and shop startup paths. This uses explicit cached Python imports, while consolidating repeated entity imports keeps the existing architecture limit unchanged.

The `--control retiro_banda` negative control drops the pending retired row during a real native save. The same-map dismissal round trip must fail its preserved-body assertion; this is separate from the returned-health control.

## Dissolution and custody

Whole-gang dissolution and roster-count reconciliation preflight every exact core member before changing actors, territories, title or money. A missing proof or unresolved core custody case leaves the jobs intact; ordinary gang behavior remains unchanged. The loss-of-territory path uses the same transaction, and a second dissolution cannot repeat the native refund.

An actual core arrest retains the same body and finite belongings in its native snapshot, with a custody receipt. The optional detention interface being disabled does not delete that person or grant immunity: the native sentence and daily release still run, and the core case remains available in the existing detention menu. Switching the option off does not erase this receipt. Release, bail, lawyers and rescue revalidate the exact person; a stale rescue callback cannot release somebody who inherited a reused numeric gang slot. The core member's loyalty stays permanent while lawful custody and ordinary fees remain.

Native suite: test_nucleo_salida_banda.py. Negative controls `--control disolver` and `--control custodia` require the genuine native transaction/return tests to detect deliberately skipped preflight or lost finite cash. Retirement and reincarnation receipts are separate and both survive native save/load. Other abstract-death removal paths still require their own explicit death/estate settlement; these safeguards do not revive an unprotected person or turn an arrest into a win.

Damaged or removed core roster markers do not turn a still-owned body or custody row into an ordinary disposable gang entry. Pending provenance blocks destructive reconciliation and custody charges/clearing without granting core powers. A genuinely retired member's receipt permits unrelated ordinary reuse of that numeric job slot. The additional `--control procedencia` fault deliberately ignores these pending ownership claims and must fail the native disband preflight assertion.

### Living members beyond population range

The local population refresh retains a living core member’s actual current body and finite belongings even beyond the normal 110-metre pedestrian range. This does not depend on realistic needs or an active shopping trip. Native map departure and save/load still serialize that same person. Dead bodies, retired body identities and mismatched physical identities do not gain this retention.

### Checked job exits and real death

Direct gang dismissal now validates a core member’s current body, native possessions and custody before removing the job. A failed proof keeps the job and belongings intact. This is a living retirement, including members currently away from the loaded street.

A genuinely unprotected death during neighbourhood defence, revenge work or the native finishing blow against a downed ally closes the same canonical body and its saved family/social aliases. A body-bound receipt records the outcome once; the existing finite belongings stay in the member’s protected estate. No player reward or public loot is created, and loading or calling the gang cannot revive that body. Normal funeral consequences remain once per settled gang death. Intrinsic core spirits and enabled applicable protection still reject physical death.
