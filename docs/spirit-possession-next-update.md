# Spirit possession: accepted next-update scope

Status: accepted on 13 December 2026; implementation and native acceptance pending. This joins the current next-update work after the initial updater and control checkpoints. It does not replace them.

## Player behavior

Possession requires the existing **Spirit powers** cheat and an actual spirit state. Ordinary observer spirits do not gain possession after the historical story. The player can select a real eligible NPC, including an enemy or police officer, and enter that person's body. Ordinary hosts use direct player control. Core gang members retain their own control; the spirit is an overseer and enforcer, not their replacement controller.

The possessed person keeps their own health, injuries, disease, age, skills, equipment, possessions and ordinary limits. Player immortality, invincibility and every other player cheat are suppressed for ordinary host gameplay. A core gang member is the explicit exception: they keep their shared core-gang protection while possessed. Preserve the configured choices so they can apply again after returning to the spirit; do not overwrite saved settings or disable realistic-life simulation for everyone.

When the host dies, only that real body dies. The player returns to spirit form unharmed at its location, including the actual interior, vehicle and era context. Do not invoke the player's hospital/heir/New Game route, multiply progression, create a mortal double or count the transfer as a reincarnation.

Add an explicit voluntary release action for a living host. For ordinary hosts, both voluntary release and host death transfer the NPC's actual remaining belongings to the spirit exactly once. Core gang members keep all belongings and cannot be stripped by the player. Consume the canonical cash, equipment, ammunition and item holdings, with no duplicated floor loot or second transfer on repeated callbacks. This supernatural handover is not a robbery event. The released NPC resumes with the consequences of what happened while possessed; releasing them does not restore health, refund spending, refill inventory or reset their crime record.

## Ownership and lifecycle design requirements

- Operate the same canonical NPC, not a copied player profile or disposable duplicate.
- Preserve the spirit's identity, soul memories and permissions. Keep its inventory and money separate during control; add the host's remaining real belongings only at the one-time exit handover.
- Exactly one controller owns the host during possession. For core members this remains the member's native AI; player movement/attack input must not replace it. Suspend its ordinary AI and resolve mission, custody, passenger/driver and other controller conflicts deliberately.
- Host damage and death use native NPC outcomes, including real drops and mission consequences once. The spirit remains unharmed and receives no duplicate inventory or rewards.
- Restore the previous spirit location from the host's actual position at release, not the point where possession began.
- Permission to exit possession must remain available even though gameplay cheats are suppressed for the host. Disabling Spirit powers during possession must release the host safely rather than trap the player.
- Revalidate the selected target, source spirit, body/controller identity and current context at the actual entry action. Dead, missing, removed or ineligible targets cannot be possessed through a stale callback.
- Selection retains existing guided-childhood and adult-content boundaries. Possession must not provide an alternative route to restricted childhood/adult actions.
- Save/load, map changes, interiors, vehicles and era travel need explicit handling. A stale transfer must not attach the spirit to a different person after loading.
- Ordinary host incapacitation, arrest and nonfatal hospital treatment should follow the host's native outcomes until an actual release or death; do not silently grant immunity.
- Do not transfer the player's automatic pickups, limitless containers/ammunition/air, full-stat locks, weapon damage or other passive cheat effects to the host. Audit direct configuration reads as well as central cheat helpers.
- World rules remain world rules. Suppressing player cheats for one ordinary host must not stop NPC physiology, aging, wanted behavior or finite business accounting.

Internal policy still to resolve from the native systems: eligible host/controller conflicts, context transitions that cannot be supported immediately, and how existing actions attribute crimes while a host is controlled. Record any supported limits clearly rather than silently cloning or teleporting the NPC.

## Native acceptance

1. Enter a civilian, hostile NPC and police officer from spirit form with Spirit powers enabled; reject entry without that permission.
2. Verify the same canonical target and real inventory/vehicle relationship before, during and after control.
3. Enable the existing player protection and resource cheats before entry. In the host, normal damage, exhaustion, finite ammunition/items and native action limits still apply.
4. Kill the host through native damage. Its real contents transfer once without duplicated drops; the player is an unharmed spirit at the correct context and position.
5. Release a living host. Its injuries, spending and crime consequences remain; the spirit receives the host's remaining real possessions once without a robbery report.
6. Reject stale target/menu/body callbacks and duplicate release/death notifications.
7. Save/load during supported possession, change vehicle/interior context and disable Spirit powers without losing or duplicating either identity.
8. Confirm no hospital/heir/reincarnation progression, new double, copied NPC body, repeated reward or duplicated loot is created by entry/exit.
9. Prove tests detect both leaked player invincibility and duplicate host-death settlement using controlled temporary faults.

Read the current spirit, canonical lifecycle, NPC controller, death-dispatch and cheat permission code before choosing the implementation. New mechanics belong in a focused subsystem and persistent State, with translated keyboard/F1 controls and documentation. A source prototype alone is not evidence that every cheat path is suppressed.
