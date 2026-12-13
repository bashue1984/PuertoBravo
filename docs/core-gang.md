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

NPCs do not have the player's full skill sheet. This foundation does not synthesize every player action cheat: player teleport menus, all-weapons grants, education menus, player inventory/container expansion, projectile-return controls, vehicle sale shortcuts and arbitrary player-only minigame outcomes have no general NPC adapter. Native non-player vehicles currently have no universal owner identity; merely riding in a vehicle does not make it a member's property. Further action-cheat and vehicle-owner integration remains explicit follow-up work.

## Social plans

Missed invitations and accepted plans from canonical core social contacts remain pending instead of applying a no-show penalty. Rescheduling checks the actual NPC work hours, venue opening, player agenda and other accepted plans. An active player shift reserves the current day; the game does not invent fixed work hours for quota-based employment. Special events use native event slots. If no slot is available in the search horizon, the same plan waits and is retried, with no duplicate outcome.

Groundhog Day keeps the date fixed; a plan for the next clock cycle becomes reachable on that same date after midnight. The repeated weekday is used for work/opening checks. A stopped world clock does not consume an invitation. Calendar and era simulation still use the native clock; no independent wall-clock scheduler is added.

## Validation

Native suites: test_nucleo_leal.py and test_nucleo_agenda.py, plus the separate core gifts, passive possession and NPC-spirit suites. The tests exercise real damage/robbery/menus/save-load/invitation handlers and compare actual belongings and side effects. Fault controls:
- python herramientas/comprobar_nucleo_leal.py --control proteccion
- python herramientas/comprobar_nucleo_leal.py --control agenda

These commands deliberately break mutual protection or pending-plan retention and require the matching native test to fail with an assertion. CI and manual play evidence must be reported separately.
