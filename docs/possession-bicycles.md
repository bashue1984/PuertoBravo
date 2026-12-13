# Bicycles while possessing an NPC

F mounts a nearby free, unlocked bicycle using the same controlled NPC and the same vehicle. F dismounts once it is slow enough. M offers the same action and the body's helmet purchase at an open motorcycle dealership. Core members remain autonomous; accompanying them never grants manual control.

The native bicycle keeps its editable vehicle model: speed limit 9, acceleration 4, braking 10 and health 30 by default. Arrow controls use the existing vehicle preference, including cardinal direction changes or normal turning. Space brakes. The world clock governs movement; a stopped world also stops the body.

Pedaling does not consume fuel or add a new stamina system. Old ignition, hotwire and delayed-start fields are cleared when mounting or restoring a bicycle. E explains that it has no engine, and its menu has no engine switch. The existing motor_bici sound plays only while rolling. Mechanical wear, terrain, collisions and vehicle condition still use their native paths.

The existing motorcycle-fall setting also applies to bicycles. A sufficiently hard collision throws the actual NPC off the bicycle, changes that body's health and can injure it under the native rules. Only the NPC's own purchased helmet protects it. A fallen bicycle remains on the ground and can be lifted with F. The spirit's helmet, health, money, skills and personal cheats are not borrowed.

Mounted, dismounted and fallen saves retain one body, one bicycle, finite belongings and the existing driver receipt. A closed receipt cannot put the actor back on an old bicycle snapshot. Ordinary release or death transfers only actual belongings once under the existing possession rules. Protected ownership, network vehicles, missions, passengers and other active controllers retain their entry restrictions.

J does not start the source player's delivery work. This port does not add bicycle travel between maps, aircraft or train control.

## Verification

The native suite is pruebas/test_posesion_bicicletas.py. It exercises real F/E/M/J/F1 input, arrows, normal and slowed frames, native wall and vehicle collisions, actual helmet purchase, fresh save/load and rejected ownership. It also checks held-key changes, one vehicle controller and one-time ordinary release/death settlement.

Run it with the existing possession vehicle, motorcycle, water and control suites and the architecture/import/English gates. The focused negative controls deliberately restore fuel gating, lend the spirit's helmet, remove the saved driver or remove the second-controller exclusion:

- python herramientas/comprobar_posesion_bicicletas.py --control combustible
- python herramientas/comprobar_posesion_bicicletas.py --control casco
- python herramientas/comprobar_posesion_bicicletas.py --control guardado
- python herramientas/comprobar_posesion_bicicletas.py --control controlador

Source and tests are authored here; native execution is the integration gate's responsibility.

## Shared manual and changelog text

English: While possessing an ordinary NPC, F can mount a nearby free, unlocked bicycle. It uses the body's controls and helmet, needs no engine or fuel, and retains native speed, braking and fall rules. E explains that it has no engine. M and F1 describe the controls. Delivery work still belongs to the source player and cannot be started through the possessed body.

Spanish: Durante la posesión de un NPC ordinario, F permite montar una bicicleta cercana, libre y abierta. Usa los mandos y el casco del cuerpo, no necesita motor ni combustible y conserva la velocidad, el frenado y las caídas nativas. E explica que no tiene motor. M y F1 explican los mandos. Los trabajos de reparto siguen perteneciendo al jugador original y no se activan a través del cuerpo poseído.

Chinese: 附身普通 NPC 时，可按 F 骑上附近空闲且未上锁的自行车。自行车使用该身体的操作和头盔，不需要发动机或燃料，并保留原有的速度、制动和跌落规则。按 E 会说明自行车没有发动机。M 和 F1 提供操作说明。送货工作仍属于原来的玩家，不能通过被附身的身体开始。
