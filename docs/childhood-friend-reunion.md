# Childhood friend after the initial sentence

The friend from the guided childhood activities now has a persistent social identity. The first confirmed friendship activity (including a classroom note) records one peer at the protagonist's current age. The regular life calendar then ages that person, including during the three-year prison sentence. The player's immortality does not freeze the friend.

The initial prison release introduces that same living adult at Bar Gaviota. A save that only contains the earlier narrative friendship creates its missing peer once, when entering the initial sentence; it retains the recorded friendship score and childhood diary. A score of zero stays zero. No romance, completed activity or extra affection is awarded. A deceased or disappeared friend is never replaced.

The adult contact participates in the existing social menu and has a real physical avatar in the bar's free-roam interior. Its native relationship, age, cash, pocket contents, health and equipment survive saving and map changes. This is an unrelated peer, not a family member. Normal adult consent and relationship rules still apply.

## Ownership and integration

- `infancia.datos.amistad_persona` stores the stable peer ID and originating protagonist ID. The actual life belongs to the native `ciclo_vida.sociales` record.
- `amistad_liberada` is committed only by the first prologue release. Later arrests do not repeat the greeting or relocate the person.
- The tagged avatar has the same lifecycle dictionary as that social record. Its physical snapshot excludes a second lifecycle copy. Generic map population and need snapshots therefore cannot duplicate it.
- Native save/map events preserve actual possessions before leaving. A live cached avatar that disappears without an ownership transition is not silently recreated. A same-name pedestrian is never adopted.
- Core membership keeps the existing stable social binding. Verified spirit transitions update physical condition without losing belongings; a roster-owned member is not independently respawned by the reunion subsystem.
- The existing childhood guard restores the avatar on game activation after loading. No additional Partida base class, constructor dependency or source-player substitution is introduced.
- `encuentros.presente` uses this person's actual recorded bar presence, rather than a randomly generated workday schedule.

Content location is `infancia_amistad` in `data/datos/infancia.json`, exposed by the childhood editor schema. Names use the existing native name lists. The reunion adds no sounds or generated voice assets.

## Validation

`pruebas/test_amistad_infancia.py` exercises native prison release, social menu entry, confirmed childhood choices, chronological aging, initial/repeated release, saving before and after release, bar interiors, map travel, actual death, stale owners, identity collisions and core reincarnation. `herramientas/comprobar_amistad_infancia.py` deliberately breaks zero-affinity preservation and one-time completion. These are authored acceptance checks; execution results are reported by the integrated CI gate.

## Native walks

The existing social walk controller remains responsible for its route, timing, dialogue and ordinary reward. A narrow bridge binds that walk's receipt to the friend's current body, physical needs identity and the current player body. Its position belongs to the same Persona; aboard a player vehicle it is the actual passenger. Leaving the walk keeps that person at the real endpoint. Missing bodies, death or a stale player body cancel the pending walk without rewarding completion.

Only the friend's simple native walk fields are saved; vehicle objects and delayed sound callbacks are reconstructed by the existing controller. Loading and a native map transition rebind the same owned actor and finite possessions. The focused native suite includes start/end/repeated-end, missing custody, fresh load, map travel and actual passenger ownership, plus explicit editor validation of both a valid stock destination and an invalid place reference.
