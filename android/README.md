# Puerto Bravo on Android, Preview 20

This is an eight-language development preview based on the community codebase of **Puerto Bravo, Law of the Asphalt**. It runs offline, uses the community game's Python code and stores its own progress on the phone. The Windows release and its updates are independent.

## Before you try it

Use a 64-bit ARM phone running Android 8.0 or newer. The test package also includes x86-64 for the Android emulator. It does not need a Windows installation. Use headphones at a comfortable volume for the direction cues. For self-voicing, install an offline voice for your chosen language in Android’s text-to-speech settings before playing. No screen reader or keyboard is required in this mode. TalkBack is still supported.

Download [PuertoBravo-Android-preview-20.apk](https://github.com/bashue1984/PuertoBravo/releases/download/android-preview-20/PuertoBravo-Android-preview-20.apk). Look for **Puerto Bravo** on your phone. If you have the signed GitHub Preview 2 through 19, save your story and install Preview 20 over it to keep your progress. Preview 1 remains separate. Uninstalling or clearing the app's storage removes its saves. There is no supported way to transfer saves between this preview and Windows.

## Updates in Preview 20

Install Preview 20 manually once. Previews through 19 cannot check GitHub. In the signed community APK, choose **Updates** on the home screen, after **Help and credits**. Play remains offline. **Manual only** is the default. Choose **Check GitHub now** for a one-time check, or choose one of these startup options.

- **Check GitHub at startup** checks for new Android previews when you open the app.
- **Check at startup and download on unmetered networks** also fetches the complete APK automatically when Android reports an unmetered connection. A manual download can use mobile data. The menu shows the download size. Leave space for the full download and for Android to install it. Reopen Updates for progress or to cancel. Interrupted downloads restart from the beginning.

Checks contact the community repository on GitHub. No saves or player settings are sent. The app checks the file size, GitHub SHA-256, package name, newer preview number and signing certificate. **Remove downloaded APK** frees the cached download without changing the game. **Save first. Open Android installer** starts installation only at your request. If Android asks you to allow installs from Puerto Bravo, allow it, return to Updates and choose the installer again. Confirm the upgrade in Android. You can turn that permission off again afterwards. Store builds use their store for updates.

## Other changes in Preview 20

The Android story uses the community 1.8.11.1 game data and updated district, recruitment and vehicle systems. Eight expansions have revised data. The signed package keeps all eight sound packs and the previous music and adds 382 recordings. Use the same movement gestures in Aurora and the city. The Orbital actions menu includes radar targets and categories, beacon, travellers, status and mission controls. The world speed shortcut respects the cheat setting.

## What changed in Preview 19

### Sound in the city

The game combines duplicate radar, mission and location cues and limits their combined volume. Left and right still tell you where to go. Sounds that finish loading too late are dropped. These changes apply when entering the city in both new and continued games. No setting is needed.

Footsteps get priority when sounds load and play. After a slow frame, the game smooths the spacing between steps. Long recordings receive fewer repeated volume changes. The full offline recording library stays in the APK.

### Explore Zenith

Aurora, Meridian Station, Zenith and the Breakwater share the same local radar. In Movement mode, start walking swipes below the top third of the screen. In the top third, swipe one finger to scan. Swipe two fingers left or right to cycle targets, or up and down to change category. Double tap to mark a target. Triple tap to start or stop walking. **Teleport to target** appears when the teleport cheat is enabled. Your street GPS and the ship you boarded stay separate.

Swipe three fingers right for **Orbital actions**. Tap with two fingers to interact. In combat, swipe two fingers left or right in the middle of the screen to select an enemy. Hold both fingers still there to hear the selected enemy again. With the world speed cheat enabled, swipe two fingers down in the middle to adjust the speed. Use **Back** to leave the map.

Once the people of Aurora have returned home, choose **Explore Zenith**. Start at Tide Pier, then restore radio contact through the Hanging Garden and Arch Observatory. Stop 4 in each district lets you travel to another one.

Choose **Jobs in Zenith** for deliveries. With travellers enabled, choose **Talk to a nearby resident** when someone is within reach. Visit each café to hear a memory. After repairing the radio, explore the breakwater and decide where the recordings should go.

### Testing

The checks use simulated audio timing and game controls. We haven’t tested this version on a physical phone. If you still hear a volume spike or uneven footsteps, please include your phone model, Android version and where it happens.

## What changed in Preview 18

The launcher name stays **Puerto Bravo** across updates. In **Quick actions → Speech settings** or **Options → Speech settings**, choose **Announce version at startup** if you want to hear the version. It starts off.

Choose a **Speech engine** and **Speech rate** for the Main, GPS and Event channels. To hear navigation while another channel is speaking, assign different installed engines. Channels on one engine share its speech queue. If a secondary engine is unavailable, the game falls back to Main. Rates range from 50% to 1,000%. Use a preset or adjust by one or ten percentage points. Actual speed depends on the installed engine. TalkBack keeps its own speech settings.

In the game's touch controls on foot, double-tap the middle third with three fingers to reload. Footsteps follow the walking or running rhythm, including when loading a sound takes longer than a step. During timed challenges the **World speed** action is available when the cheat is on.

For remote repairs open **Cheats → Properties, businesses and gangs → Repair all buildings and utilities**. Read the [shared gameplay notes](../docs/core-gang-and-travel.md) for more details. Keyboard shortcuts there refer to Windows.

## What changed in Preview 17

Thanks to Sky gamer for testing Preview 16 and reporting the difference between recorded dialogue and synthesised speech.

Open **Quick actions → Speech settings** or **Options → Speech settings**.

- **Read story subtitles aloud** is on by default. Double-tap to advance the story and hear the actor and the spoken text together. To hear just the actor where a recording exists, turn this off. For speech alone, open **Game audio → Recorded story voices → Off, use text to speech**.
- **Auto-advance story lines** is off by default. Turn it on to continue when the recording and built-in speech finish. The game waits for the playback signal from Android. Timing for an external screen reader is estimated. Choose **Pause or resume story** to take a break. The game still waits for your choices.
- The **Main**, **GPS** and **Event** voices each have their own **Speech rate**, from 50% to 300%. The default is 100%. The game remembers the rates per language. These settings apply to the game's own Android speech. TalkBack uses its own settings.

With spoken gestures, tap once to stop synthetic speech. Swipe four fingers left to hear the previous announcement or right to hear the next. You can also use **Quick actions → Previous announcement** or **Next announcement** during play. The history holds up to 300 messages.

On foot, swipe two fingers in the bottom third of the screen. Right opens inventory and left reads your location. Outdoors, up opens the adoption menu or asks your dog to search by scent. Down opens the dog menu. The standard donation and dog limit apply. Use three fingers right for the phone. Vehicle controls are unchanged.

Footsteps now play the shoe and ground sounds together in time with movement. If sound loading falls behind, the game drops late steps instead of playing them in a burst.

## What changed in Preview 16

Preview 16 shares the game code of Windows community edition **1.8.10.13**.

Open **Phone → Parking meters, permits and tickets** to mark the nearest meter or the municipal impound lot on your GPS, pay for parking, buy a 30-day permit from the local authority for your neighbourhood zone or settle a ticket. With parking enforcement active, the first 15 game minutes are free. Parking costs €2 per hour. If you overstay, you get a €25 ticket. If you leave the vehicle there for another 15 minutes without paying, police can impound it. Collect it at the municipal lot for €50. Police can also impound vehicles flagged for a reported crime, independently of the parking timer.

Other people can drive away in unattended parked vehicles. Breaking into a locked car can set off its alarm. Vehicles in your inventory and those reserved for active jobs or missions are protected from this kind of theft.

## Paper phone book

With urban services enabled, open **Inventory → Tools and equipment → Paper phone book** to get a free paper phone book. Record a friend’s details and read the book without a battery or signal. Send written messages from a messenger station. From 1890, you can also use a payphone. Calls stay in the same era.

Once the town has a powered private satellite link or a self-contained network, talk to a friend to teach three lessons. Start with mobile calls, then computer messages, then other connected devices and planning outings. An earlier introduction of the technology in 1929 also counts. The devices still need network coverage.

## Aurora in the afterlife

In Heaven, choose **Observatory of Aurora’s skies** to meet Naira and learn to recognise her home by ear. In Hell, visit **The trench of lost signals** to hear the distress beacon and help Orun. Use **Choose a destination on this map**, then **Explore this place** when you arrive.

## Speech, controls and driving from Preview 15

Open **Options → Speech settings** or **Quick actions → Speech settings**. Turn spoken positions such as “1 of 3” on or off and enable detailed descriptions to hear each option’s help when available. Choose an offline **Main voice**, **GPS voice** and **Event voice** from the active Android speech engine. GPS and events use the main voice until you choose another. Voice choices are saved for each game language. With touch exploration enabled, your screen reader handles speech.

Walking and changing direction now let speech finish. Different notifications wait their turn. Updated GPS directions replace outdated directions in the queue. You can still interrupt speech by navigating menus or choosing a target.

- In the middle third during story movement, swipe **two fingers** right to cycle targets (Q), left for the next weapon or spell (comma), up to crouch or stand (X), or down for slow motion (Backspace). Tap with two fingers to interact.
- Swipe **three fingers** anywhere during story movement. Right opens the phone (M), left opens Places and GPS (L), up opens Quick actions, and down opens Pause or goes back. In a menu, swipe up with one finger for Quick actions.
- **Run by default** applies both to manual movement and automatic GPS travel. Running footsteps have a distinct pitch. Saved Shift lock no longer overrides your touch preference.
- Hostiles, police, owners or thieves can pull drivers out of stopped or slow vehicles. After being pulled out, you can be arrested if you stay still. Moving resets the arrest timer. Wanted status and arrest settings still apply.

## What changed in Preview 14

Preview 14 shares the game code of Windows community edition **1.8.10.12**.

- During story movement, swipe in the middle or bottom third to move. A one-finger swipe in the top third now scans without moving. Triple-tap the top third to start or stop automatic travel.
- In Preview 14 you could hold one finger still to open the phone. From Preview 17, swipe right with three fingers during story movement.
- On the phone, open **Spirit and reincarnation** to see your karma. Visit Heaven or Hell as a spirit, or as an adult with cheats enabled. Choose a destination, follow the step guidance and choose **Explore this place**. Both realms have ten stops. At the Frozen Wastes you can turn back or pass through the Fire of Creation to Heaven’s back door. These are fictional encounters.
- Each spell has its own mastery. When a spell reaches 100%, ordinary casts have no accidental mishaps.
- People around town can ask for help with daily needs. This preview also includes changes to relationships, business ownership, gang bases, equipment and found items.

Preview 14 keeps walking and running at a steadier pace when updates arrive late. Automatic speech waits for the current line to finish. You can still interrupt speech by navigating. Long menus keep your selection when you change pages or return from another menu.

## What changed in Preview 13

Preview 13 shares the community game code with Windows **1.8.10.11**. The opening screen now takes the preview number from the installed app.

- Choose **Inventory → Music, art and gardens**. Try busking, buy instruments, enter a competition or exhibit your work. You can also create a garden or design a landscape. Performances use spoken descriptions and existing sounds.
- Choose **Give or hear a talk → Give a talk**. Type a topic, confirm it, then type and confirm your talk. You can also use **Suggestion** for each field. After you speak, choose **Answer the audience**. The twenty latest talks stay in your save.
- Open **Core gang** on the phone to call a member. Hostile conversation choices disappear for members. In Monteferro you can ask a guard in your core gang to leave with you. A guard who stays can still marry you if you both agree.
- A core police officer or guard can return badges you found. Enable **Keep found badges** in Cheats to keep them. Other belongings and unrelated police charges remain unchanged.
- Large transfers and personal donations to the town are available. Review the amount before confirming.

## Movement, driving and sound

Open **Play Puerto Bravo → Options** to hear **Game audio** first. For faster travel on foot, turn on **Run by default** under **Movement and driving**. Swipe and keep your finger down to run. Lift to stop.

Movement uses small steps to catch up after a delayed update. Pausing or changing scenes resets the timer.

On the street, double-tap the **bottom third** to get in or out of a vehicle. Double-tap the **middle third** to attack. The top third still handles navigation. See [Movement and navigation](#movement-and-navigation) for the two-finger driving gestures.

## Swimmers and boat crews

Across eras, listen for people described as **swimming**, **at the helm** or **boat passenger**. Local boats slow down near you when you swim or slow your own boat. Get close and choose **Talk or vehicle jobs**. If several people are on board, choose whom to speak to.

With adult content enabled, two consenting adults can share a short date in a courtyard, in the sanatorium garden or while both are swimming at the surface. In conversation, listen for **Suggest a courtyard date**, **Suggest a date in the sanatorium garden** or **Suggest a date in the water**. These dates have no hotel charge or time skip. Boats also have their own scenes.

Under **Options → Adult content → Private encounters at places of worship**, switch off the courtyard option if you wish. You can still talk, share meals and spend time together there. Garden and swimming dates remain available.

## Sports, games and culture

Open **Inventory → Sports, games and culture**. Choose **World sports → Kabaddi** to try a raid or **Board games and puzzles** for a tabletop challenge. Swipe between moves and double tap to play. **Hear the position** and **Hear the rules** repeat the current situation and instructions. Your turn waits while you listen. You can also try dishes or visit **World cinema** and choose when to hear the next scene.

Complete a game, eat a dish or finish a story to remember it. In a time or place where it is new, choose **Introduce to this era**. You can teach one activity or everything you know. Aurora has its own games and dishes.

Open **Earnings** to check the last payout and see what competitors, staff, the host community and broadcasters earned. **Game sponsorships** defaults to **Festival only**. You can include other competitions or switch it off. Open **Venue stations** on your phone to replay results on radio or TV.

Conversations and the core gang list give spoken gender descriptions when known. Your attraction settings apply to invitations involving you, including invitations from core members. **When someone tickles you** lets you keep all responses friendly, follow attraction settings or keep the default of tickle tag with people of your gender.

On foot, **Tickle or accept tickle tag** is beside the talk button outdoors and inside buildings. You can ask a nearby adult within two metres. They can decline. If a trusted adult asks you, choose the same button within twelve seconds to accept or let the invitation expire. When you hear “Your turn!”, you have another twelve seconds to tickle back.

## Wildlife and waste collection

Open **Inventory → Wildlife and catches** to study animals, catch them alive, adopt pets or hire workers. Visit different habitats to find more species. Birds eat insects and worms. Soil, pollination and pests affect your crops. Check buildings for pests and keep rooms clean.

Each building has bins for organic waste, recycling and general waste. The daily collection covers unvisited buildings too. Open **Inventory → Town services, water and power → Sanitation, sewers and shifts → Recycling and composting centre**. Request compost for fallow land or transfer building materials to your industrial warehouse.

Turn on **Cheats → Town services and technology → Zero landfill** to separate residual waste automatically. You can also choose **Recover the contents of the landfill** at the centre. Each load diverted from landfill counts as a good deed. You get one point of public standing up to 100. Above that, the usual standing settings apply. This requires separate waste collection and works offline.

## Recording, research and aquaculture

On the phone, choose **The recorder** and buy one. **Record everywhere** catalogues maps, districts, buildings, journeys and vehicles by day and night, with and without rain. Use **Your archive** to browse and play the available sounds. **Sell the new recordings** pays for each new soundscape once. You can still record one location.

Open **Field research** on your phone, in an era menu or on Aurora after landing. Visit habitats by GPS. Study wildlife and water quality, film the weather, record a seismic reading, collect specimen cards or investigate **Archaeological digs**. Your field archive follows you through time. Compare rights offers on other worlds and in other eras before choosing a buyer. You can also donate to a publisher.

Use **Film a documentary** for footage. Under **Edit a documentary**, select scenes in order, then finish editing. Publish the result to make it available on both **Radio. Field documentaries** and **Television. Field documentaries**. Programmes have narrated scenes and sound effects. The TV version includes shot descriptions.

At the fish market, grow a batch in **Your fattening pond**. **Supply restaurants** makes portions available under **Farm seafood** at participating venues. The turtle sanctuary has a separate release activity.

## Aurora, racing and street lamps

Board an allied Aurora, Centella or Horizon craft and choose **Travel to Aurora**. If you defer, open Alien contact aboard the craft. In each district use **Choose a stop**, **Start or stop walking** and **Interact** to repair its first installation and reach the exit. Defeat the patrol or select **Negotiate a truce**. Once the convoy returns, rescues end and you can visit the districts, arena and race circuits at any time.

Choose **Inventory → Cross-era fleet** to buy a mount, carriage, pod, shuttle, airliner or airship on land. **Era races** includes loan vehicles and spoken decisions at each gate. For lamps choose **Inventory → Town services, water and power → Street lighting**. Select a street to set the GPS. In older towns meet the lamplighter on foot within twelve metres at dusk or dawn to earn a fee. The chapter services menu uses the local clock.

## Services and emergencies

From **Inventory → Town services, water and power**, compare **Local providers and plans**, check outages, or open **Data center** near the coast. The mayor can combine providers and fund free services. Listen for evacuation warnings, leave unsafe buildings and avoid falling debris. City maintenance, emergency settings and personal cheats have separate controls.

Choose **Weapons** to use a spray can or select flammable items. **Substances** includes sale, disposal and fire options. On turn-based maps, choose **Traveller’s supplies**. Local events and graffiti stay in that era.

## Attractions and town upkeep

Open **Inventory → Town services, water and power**. Choose **Museums and wildlife parks** to explore four exhibits at each site, or **Parks, fairs and circuses** to buy tokens, take a ride, work a shift or redeem vouchers. Listen to the venue listing before setting out. The touring carnival, circus and caravan camp move every three days. Childhood includes school visits and a toy shop with a basket.

Choose **City maintenance and repairs** to check a building, street or utility. Repair on site or pay a crew. Mayors can use town funds for repairs and personal cash to buy a map's infrastructure. Owners with cheats enabled can turn on **Prevent all deterioration** and **Unlimited renewable power** separately. The offline **Add one trillion in cash** action is under **Cheats → Money and items**. Tuition debt is paid first.

## Wildlife and expeditions

In the offline game, choose **Inventory → Town services, water and power → Wildlife and settlements**. Choose a mountain, cave, polar fjord, pond, lake or volcano for directions. Reopen the menu there and choose **Walk the trail**. Use **Choose a stop**, **Start or stop walking** and **Interact** at each of the three stops. **Locate travellers** finds the local guide when travellers are enabled. Completing the trail counts as a survey. You can pay to establish a permanent reserve on the survey day.

At a wildlife alert, help the rescue team or offer food in the game. Residents can also provide food. A fed animal becomes a guardian and the emergency response ends. Check **Natural hazards and shelters** for warnings, food donations and repairs.

For an adult character, open **Life in other eras → Journeys through history** on the phone. Choose the Early Jurassic, Late Jurassic or Ice Age, then **Explore the map**. Select **Expedition journal** for progress or **Restock one ration** to spend one turn on supplies. The second stop offers a rescue. The present-day clock stays paused.

## Movement and navigation

**Change the sound before you start.** Choose **Play Puerto Bravo**, then **Options**. **Game audio** is the first item. You can also open it from **Pause** under **Options**. Your previous settings carry over.

**Navigate and fight without opening a menu.** Turn touch exploration off if you want the game to handle gestures itself. Choose Play Puerto Bravo and continue your story. As soon as you can walk, the buttons disappear. Start in the middle or bottom third and swipe up, down, left or right to move. Keep your finger down to keep moving. Drag to change direction and lift to stop.

- **Scan without moving** by swiping with one finger in the top third. Swipe up to scan ahead, down to check behind you, or sideways to check left or right. This works while driving too.
- **Choose a destination** in the top third. Swipe left with two fingers for the previous radar target (Shift+Tab) or right for the next (Tab). Swipe up or down with two fingers for the previous or next category, including indoor landmarks.
- **Mark the target** by double-tapping with one finger in the top third (B). Wait about half a second for confirmation. Indoors, cycling already marks each landmark. Double-tap to hear it again or open its guide where available.
- **Start or stop automatic travel** by triple-tapping with one finger in the top third. This uses auto-walk on foot (U) or autopilot in a vehicle (Y).
- **Run by default** in **Options → Movement and driving** lets you swipe and hold a direction on foot to run. Lift to stop. Stamina, injury and posture still matter.
- **Vehicle access** on the street uses a one-finger double-tap in the bottom third. It acts like F. Choose **Drive** or board as a passenger when offered. Locked vehicles use the usual break-in prompt.
- **On foot**, swipe with two fingers in the bottom third. Right opens your backpack (Inventory) and left reads your location. These also work in interiors with radar. Outside, swipe up to open the shelter's adoption menu or have your dog search by scent (Y). Swipe down for the dog menu (Shift+Y).
- **At the wheel**, triple-tap the bottom third with one finger for vehicle work shifts. A double-tap waits briefly for a possible third tap before exiting. Swipe with two fingers in the bottom third, left for windows, right for radio, up for speed or down to change driving style.
- **Attack** by double-tapping in the middle third. In interiors without a vehicle shortcut you can also use the bottom third. Hold the second tap to keep firing. This uses Space on foot and left Control in a vehicle. Your weapon still determines the firing rate.
- **Combat** uses two-finger swipes in the middle third. Swipe right to cycle targets, left for the next weapon, up to crouch or down for slow motion. Tap with two fingers to interact.
- **Directions and status** use a two-finger hold. Hold at the top for directions or the indoor guide, in the middle for the current objective or at the bottom for character status.
- **Phone and menus** use three-finger swipes anywhere during story movement. Swipe right for the phone, left for Places and GPS, up for Quick actions or down for Pause or Back.
- **Speech** stops when you tap once with one finger in spoken gesture mode. Recorded voices continue playing. Swipe left with four fingers for the previous announcement or right for the next one.
- **Controls** in Quick actions restores the action buttons. Open Quick actions again with a one-finger swipe up and choose **Movement** to switch back. The guided walk has no combat, so double-tapping while walking there brings back the buttons.
- **Menus** keep their own gestures. Swipe right for the next option or left for the previous one. Double-tap to choose. Swipe up with one finger for Quick actions and down to go back. In a story menu, swiping uses the same game commands as the down and up arrows. It follows the game's sound and speech settings. Game audio and Surrender to guards also appear in Quick actions when available on those menus.

In Direct touch you can tap a visible control once. Drag slowly to scroll. Hold on the home screen to restore the spoken layout. Touch exploration keeps the standard Android buttons and your screen reader's controls.

**If you hear two voices**, check whether your screen reader is still exploring by touch. With touch exploration on, use its normal gestures. With it off, the game uses the Android voice and filters repeated navigation events from its own buttons. The game does not mute or change your screen reader. Please tell us your Android and screen reader versions and which mode you used if the echo persists.

The story includes the historical archive, both wartime campaigns, new prison choices, the Meridiano expedition and the new spells. The guided walk remains a separate introduction.

Hold on the opening screen twice. You should hear the spoken welcome each time. Swipe right once for **Guided city walk**, then double-tap to enter. You can do this with your screen reader off. With touch exploration enabled, use the screen reader’s own gestures.

- **Language** on the home screen switches the game, guided walk and gesture prompts between English, Spanish, Brazilian Portuguese, German, Polish, Russian, Vietnamese and Simplified Chinese. Save before switching. Changing language closes the current session. Recorded voices are available in four languages. For the others, install the matching Android speech voice. Some keyboard names and credits stay in English.
- With touch exploration off, use **Use spoken gestures** or hold still on the home screen to leave Direct touch. A connected physical keyboard hides the direction pad. Touch exploration retains native controls.
- **Game audio** is a spoken row beside **Options** on the main menu. It shares its settings with the first row inside **Options**, including during play. Under **Game audio**, switch on **Background music** to hear the main menu theme. Radio music has its own switch. Both start off. Try starting the engine, accelerating and easing off. Engine pitch changes continuously and ticketed journeys have their own engine audio.
- Use the vehicle control to **Drive** or **Board as a passenger**. Small vehicles have a passenger seat. On a bus, airliner or ship, choose **On board** for places to visit. Use the interaction command to sit or stand, or try a facility. **Return to controls or leave** exits. On supported ticketed trips choose **Walk around on board**. While in custody, open **Prison menu** from Pause to revisit prison activities.
- The story now includes all 16 bundled Windows expansions. The first inheritance diary visit starts aboard RMS Titanic in 1912. Work on deck, stand watch and run a drill to challenge the fictional captain. Choose **Play through 1913 to 1928** for sixteen annual transport contracts. Open the list of rooms to find the assignment. Use **Interact** to do each task and return to the diary to collect your pay. Two tasks pay the full rate and a third earns another 50%. You can save between tasks. **Continue in 1929** skips unpaid work. Look for **Press clippings** under **Life and family in 1929** on the game phone. Existing historical characters skip the prologue. At a seaport or airport, visit a historic vehicle without buying it. In the on-board list, choose **Iceberg ahead** or **Engine failure**. You can avoid the danger, coordinate repairs or lead an evacuation. The emergencies are fictional scenarios.
- After all sixteen contracts, choose **Command the Ciudad de Brava into New Calder**. Open **On board** and choose the bridge order. Use **Interact** three times to bring your fleet into harbour. Remedios will remember your career. If you arrived with money, honouring the old note is voluntary. Paying 300 euros when you return the suitcase earns 50 trust points. Paying later earns 25. Find the note at the boarding house or under **Life and family in 1929** on the game phone.

## Getting around, talking and waiting

When a portable toilet is out of reach, mark it in **Inventory** under **Toilets**. With the teleport cheat on, choose **Teleport to target** from the street controls. The game tries to reach your destination directly. If it needs a waypoint, use the same command again to continue along the route.

In Monteferro, **Toilets** is a spoken choice during a wait when bathroom needs are active. Swipe right or left to hear the choices, then double-tap to open one. You can also press **I** on a keyboard. The wait pauses when you need the toilet. After using it, return to the wait to continue. You can also choose automatic breaks for this wait only.

Buildings and vehicles have facilities or a portable kit. Bathroom settings let you decide what happens as a need becomes urgent. Check **Inventory** for refilling options.

Use **Talk or vehicle jobs** to share a meal or spend time with an available friend. During a pursuit, a partner can ask you to come back once the police have gone.

Gang bases are easier to find through the underworld menu. The list of downed people includes casualties of fights between other characters. The new gang war option lets a feud escalate into a sustained pursuit.

## Playing by ear

A fresh install starts with spoken gestures when touch exploration is off. Updates from Previews 8 and 9 keep your Direct touch choice. Updates from an earlier preview start with spoken gestures. Saves and language choices stay in place. You can play by ear without finding a button. In spoken menus, up to three choices appear at once, with the arrow pad and command bars hidden. Wait for “Spoken gestures. Play Puerto Bravo selected.” Start gestures away from the very edges, where Android may handle them.

- Swipe right or left to hear the next or previous control. Lists wrap. Keep swiping to hear all the choices. Double-tap anywhere to choose the selected item.
- Tap once with one finger anywhere in spoken gesture mode to stop the game's speech. This leaves the recorded actors, music and sound effects playing. In Direct touch, tap an empty area to stop speech. Buttons still respond to a single tap.
- Swipe with four fingers to review announcements. Left goes back (Page Up) and right moves forward (Page Down). You can also use **Previous announcement**, **Next announcement** or **Repeat message** in Quick actions.
- You can also drag a finger slowly across the visible choices to hear them. Lift your finger to leave a choice selected. Double-tap anywhere to activate it. A quick swipe moves through the list as usual.
- Swipe down to go back or close a dialog. On the home screen this repeats the instructions. Android Back exits from there.
- Swipe up for **Quick actions**, including **Repeat message**, **Keys** in a game, and **Gesture help**. The **Keys** panel includes recent messages and, in story mode, extra commands and keyboard shortcuts. Select a modifier such as Shift, then select a key. A swipe down closes the panel. For adjustable items, select the row by swiping to it, then swipe up and choose **Adjust left** or **Adjust right**.
- During story movement, swipe in the middle or bottom third to move. Swipe up with three fingers anywhere for **Quick actions**. During story movement, double-tap in the top third to mark a target or in the middle third to attack. In the guided walk, double-tap to return to the controls.
- In a text field, choose **Next character**, **Previous character** or **Next group** and double-tap as often as needed. Return to **Add** to enter the selected character. You can add a space, delete, clear, review or **Submit**. For example, the first Add button inserts a lowercase A. Secret fields give a count when reviewed.
- Hold one finger still on the home screen for about a second to restore spoken gestures. Holding again leaves gestures on, resets the selection to **Play Puerto Bravo** and repeats the welcome. To use ordinary buttons, swipe up for **Quick actions** on the home screen, swipe right until you hear **Direct touch**, then double-tap. You can return with the hold or the **Use spoken gestures** button. Your choice carries over when you restart.

In the steps below, **tap** means find the named control and double-tap in spoken mode, or touch it directly in direct mode.

## First five minutes

1. From the starting selection swipe right once and double-tap to choose **Guided city walk**. You start by La Gaviota Bar. The phone tells you the next turn and distance.
2. Swipe left to go west. The turn should be three metres closer. Swipe right to go back, then double-tap to return to the controls. With TalkBack use **West** and **East**.
3. Choose **Courier jobs**, then **Grandma's Apartment for 14 euros**.
4. Press **Follow route one step** until you reach Grandma's apartment. You can also walk using the four directions. A sound on the left indicates west and one on the right indicates east.
5. Select **Deliver parcel and collect 14 euros**. Check **Wallet and transport**. Your balance should be 14 euros and the delivery count should be one.
6. Close and reopen the app and choose **Guided city walk**. Check your wallet again. The walk saves whenever you move or complete an action.

**Places** lists destinations nearby, by neighbourhood or alphabetically. **Travel** takes you to the other maps once you've finished or cancelled your current delivery. The bicycle costs 10 euros to hire. **Cheats** in this mode offers optional teleportation to the selected destination. This mode has a separate save and its own tasks.

## Play the original story

Choose **Play Puerto Bravo**, then **New game** or **New game from birth**. The story uses the community game's menus, characters and simulation. Swipe to the item you want, then double-tap. With direct touch, tap the item or use **Up**, **Down** and **Select**. Select **Next page** for more entries in long menus. At a story scene choose **Next line**, **Repeat line** or **Skip scene**.

On the street, swipe in the middle or bottom third to move. Swipe up with three fingers anywhere for **Quick actions**. Choose **Phone**, **Inventory** or **Quick save**. Use **Quick save** before leaving the app. To resume a saved story after a restart, choose **Play Puerto Bravo** and **Continue**. Swipe down anywhere with three fingers or press **Back** to open Pause. Choose **Home** in Quick actions to return to the launcher. The current session stays in memory while the app is open. This does not create a story save.

## Missions, indoor movement and business upgrades

In **Play Puerto Bravo**, choosing **Go in and don't ask again here today** at an establishment silences its prompt until midnight. Open **Phone**, choose **Available missions**, then choose a **Postponed** offer. At the entrance this starts the mission. From elsewhere it sets GPS directions. Once you arrive, use **Interact**. Available offers stay on the phone across saves and days.

In a shop’s free roam mode, swipe in the middle or bottom third to move. Swipe up with three fingers anywhere and choose **Controls** for the action list. Choose **Indoor landmarks** to hear the door, shelves and counter with distances and bearings. **Interact** uses the point within reach. At the door it lets you leave. **Talk**, **Select target**, **Phone** and **Inventory** work indoors.

Under **Options**, choose **The street: people, police and gangs**. Set **When hours pass indoors, the street goes on** to **Enemies enter after you** to let pursuers follow a witnessed entry, even when you return to prison. In spoken mode, swipe to the option, swipe up and choose **Adjust left** or **Adjust right**. The original default is unchanged.

Pedestrians can visit open buildings and cross connected maps regardless of that option. With **Realistic Life** enabled, available adults can take paid shifts.

With **Your businesses upgrade themselves with what they earn** enabled, each business uses its own available takings first and your cash covers any shortfall. This also works during a menu transaction with time stopped. Outstanding instalments, spending limits, reserves, qualifications and standing still matter.

## Conversations and street services

On the street, choose **Select target** (Q), **Next radar target** (Tab) or **Set radar beacon** (B) to pick a person or vehicle. **Talk or vehicle jobs** sends J. You can also swipe up and choose **Talk (J)**. Slow down and get close. If you are in a car, **Vehicle windows** (Shift+P) lowers or raises the windows. Lower yours to speak to another vehicle. You can talk to your own passengers with the windows up. When several people are available, choose the driver or a passenger by seat. In a work vehicle, J also gives access to vehicle jobs.

Choose **Inventory** (I), then **Toilets**. This menu is available even when you have no urgent need. Mark the nearest portable toilet on the GPS, then open Toilets within five metres to use it for free.

In eligible conversations, **Eat with** and **Spend time with** each add 10 affinity, up to 100. You can repeat these actions. Each takes 15 game minutes, or no time with world speed set to 0%.

## Monteferro Prison

In prison, swipe in the middle or bottom third to move. Swipe up with three fingers anywhere and choose **Controls** for the action list. With TalkBack, use the arrow buttons. Try **Where am I?**, **Prison directions**, **People on the wing** and **Talk to target or nearest person**.

Choose **Select target**, then **Talk to target or nearest person**. The first chat of the day builds a guard’s trust. Eating or spending time with a guard or inmate also gives 10 trust each time, up to 100. At 100 trust or affinity, you can invite a friendly guard to your core gang without starting a romance. They keep their job and belongings and stay loyal during an escape. Other guards can still respond to the alarm.

- Choose **Interact** at the main door, then **Force the lock**. Stay still while the lock opens. **Cancel** stops the attempt. When you hear “Now the gate!”, move south and repeat at either outer gate. Inmates who can get out escape with you. Take the bus now or call it later from **Phone** while you are still a fugitive.
- Fighting one guard alerts the others. Their attacks use your police setting. **Talk** is for conversation. **Surrender to guards** ends the fight and remains available during a lock attempt. With a keyboard, press Shift+H to surrender.
- Choose **Select target** to pick someone on the prison map. **Teleport to target** moves you there with the teleport cheat. **Convert target to money** cashes in the selection with the conversion cheat. Each button appears when its cheat is on. On a keyboard these are backquote and Shift+backquote, respectively.
- To return after escaping, use **Fight inside the building** at the prison. Choose **Interact** at the entrance for services. You can talk to inmates and retry an unfinished favour. **Leave prison** takes you outside again.

## Speech and controls

- With TalkBack touch exploration enabled, swipe between the native controls and double-tap to activate the focused item. The app sends messages to the screen reader and suppresses its own speech.
- With touch exploration off, the game speaks through an installed offline Android voice in the selected language, using media volume. It retries a slow or unresponsive service and can try another installed engine. If the selected language is unavailable it can use another local voice. If no voice works, a recorded help message plays in the selected language. Install an offline voice in Android text-to-speech settings, then return to the game. Holding on the opening screen retries speech. The recorded help covers recovery only. Menu narration needs a working voice.
- In menus swipe up, or during story movement swipe up with three fingers anywhere, for **Quick actions** and choose **Repeat message**. With direct touch or TalkBack, use **Repeat**. **Keys** offers recent messages and a keyboard panel for additional commands. **Help** provides context. **Back** returns to the previous menu.
- A hardware keyboard can send the original shortcuts, including Shift, Ctrl and Alt combinations. Android or your keyboard may reserve some keys. Use **Keys** for those combinations.
- The app stores the story and guided walk separately. Playing and saving do not require a network connection.

## Game audio

In **Play Puerto Bravo**, choose **Options**, then **Game audio**. The existing **Game audio** shortcuts on the story menu and street use the same settings. Changes save automatically. Use **Back** to return to the previous screen. Choose **Sound pack** to select one of eight packs, then **Test sound pack**. **Recorded story voices** offers English, German, Spanish, Polish and **Off, use text to speech**. Try **Test recorded voice** to check speech. When a line is unavailable in your chosen language, the game uses Android speech. In Preview 17, you can turn off **Read story subtitles aloud** in **Speech settings** if you prefer the recording alone. The story also uses sound effects, ambient loops and the mosque call. The APK includes 22,196 audio files. **Background music** and **Music on the radio** are off by default. Enable each separately if you want to hear it. You can adjust volume for effects, street ambience, recorded speech and music separately. On the street, the actions now include **Attack** or **Fire from vehicle** and **Holster or draw weapon**.

**Guided city walk** keeps its own directional cues and progress. This preview runs offline. The Android mixer uses stereo placement and up to eight long recordings or loops at once. Windows save transfers, the desktop updater, multiplayer and desktop voice generation are unavailable. Some inherited menus and instructions still mention desktop features.

The Android preview uses the Windows story, maps and language catalogues, including community translations. This preview is for testing on phones. Please report menus that still require a desktop key, lose focus or fail to speak.

## Feedback for testing

Please include your phone model, Android version, screen reader and speech engine. Mention whether you used touch, a hardware keyboard, wired headphones, Bluetooth or speakers. Tell us which button you chose, what you heard and what you expected. It helps to know if menu speech overlaps, if a control loses focus, or if a sound arrives late or on the wrong side. Please keep personal information and saved games out of public reports.

## Building from source

### Building the community APK with the local recording library

The public APK uses the same local media as the Windows community edition. For a matching build, start with a fresh Android checkout, Python 3.12, soundfile 0.13.1 and the toolchain above. Set `WINDOWS_REPO` to the path of an existing, complete community Windows Git checkout containing commit `de2925eb549ace279ec253b7c06b9ed12dd7b141`. The extraction script reads that commit without changing the checkout or contacting any server. It checks the versioned files and component hashes and rejects personal folders. Use an empty output location outside the repository.

```sh
python android/recursos_locales.py "$WINDOWS_REPO" ../media
python android/preparar.py --media-local
python android/medios.py ../media ../media.json
python -S android/tests/puente_ci.py
python -S android/tests/medios_ci.py
python -S android/tests/idiomas_ci.py
gradle -p android --offline -PmediaLocal=true :app:assemblePreview
python android/medios.py ../media ../media.json --apk android/app/build/outputs/apk/preview/app-preview-unsigned.apk --output ../payload.apk
zipalign -P 16 4 ../payload.apk ../aligned.apk
```

Use a populated Gradle cache for the offline command. Sign the aligned APK with the intended Android signing identity. For a public upgrade, use the same certificate as the published app. Verify the signed APK with `apksigner verify --verbose --print-certs` and check each `assets/media/` entry against `../media.json`. The media must remain uncompressed so Android can seek to it without copying a second library into private storage. Use an isolated emulator with test progress for installation and upgrade checks.

### Smaller developer and CI smoke test

See the [Android workflow](../.github/workflows/android-preview.yml) for the tested toolchain. It uses JDK 17, Gradle 8.9, the Android 35 SDK and Python 3.12. Run the following from a fresh checkout with the original game data present.

```sh
python -m unittest discover -s android/tests -v
python -m pip install numpy==2.2.6 soundfile==0.13.1
python android/preparar.py
python -S android/tests/puente_ci.py
cd android
gradle :app:assemblePreview
python tests/apk.py app/build/outputs/apk/preview/app-preview.apk
```

This smaller test build copies the game's modules and stock data into an empty generated directory, converts the default effects into short mono Ogg Vorbis samples for stereo placement on Android and includes the licence. The guided walk uses the game's own map geometry and routes. The build excludes personal settings, desktop saves and third-party sound packs. The automated Gradle build uses a temporary test signature. Only the full build above includes the Android audio settings and local recording library. The Android build job uses a fresh emulator with test progress only. Never run its device test against a personal device.

## Optional store build for maintainers

The optional store build uses the smaller developer resource set. A separate unsigned bundle can be built with Android SDK Platform 36 and `gradle -PpuertoStore=true :app:bundleRelease` inside `android` after preparing the assets. It is in `app/build/outputs/bundle/release/app-release.aab`. It uses the separate application ID `org.puertobravo.mobile.preview2.store` to avoid a signature conflict with either GitHub preview. Progress is independent. Agree on the final store ID and on distribution terms before the first upload. Review content ratings, device compatibility and current Play requirements. The publisher signs the bundle with their own upload key and keeps it private. No store account or signing credentials are included. See [Android app signing](https://developer.android.com/studio/publish/app-signing).

## Credits and licence

[Puerto Bravo](https://github.com/hxebolax/PuertoBravo) is by Héctor J. Benítez Corredera and contributors. This community adaptation adds an Android interface, offline input and audio support, and a guided walk based on the original city maps. Development assistance by OpenAI Codex. The game and adaptation are available for noncommercial use under [Creative Commons Attribution-NonCommercial 4.0 International](../LICENSE). Python, Chaquopy and their dependencies retain their respective licences.

The eight short recovery instructions were synthesized locally with eSpeak NG. The app plays these recordings if Android speech fails. No external voice service or network connection is required.
