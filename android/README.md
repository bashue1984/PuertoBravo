# Puerto Bravo on Android

This is an early, English-language community preview of **Puerto Bravo, Law of the Asphalt**. It runs offline, uses the community game's Python code and stores its own progress on the phone. The Windows release and its updates are independent.

## Before you try it

Use a 64-bit ARM phone running Android 8.0 or newer. The test package also includes x86-64 for the Android emulator. It does not need a Windows installation. Use headphones at a comfortable volume for the direction cues. An English speech engine on the device or a screen reader is recommended.

The automated build produces **PuertoBravo-Android-preview.apk**. This is a test build. The signing certificate may change between test builds. Do not remove an existing installation containing progress you want to keep. Uninstalling or clearing the app's storage removes its saves. There is no supported way to transfer saves between this preview and Windows.

## First five minutes

1. Choose **Guided city walk**. You start by La Gaviota Bar. The phone tells you the next turn and distance.
2. Tap **West**. The next turn should now be three metres closer. Tap **East** to go back.
3. Choose **Courier jobs**, then **Grandma's Apartment for 14 euros**.
4. Press **Follow route one step** until you reach Grandma's apartment. You can also walk using the four directions. A sound on the left indicates west and one on the right indicates east.
5. Select **Deliver parcel and collect 14 euros**. Check **Wallet and transport**. Your balance should be 14 euros and the delivery count should be one.
6. Close and reopen the app and choose **Guided city walk**. Check your wallet again. The walk saves whenever you move or complete an action.

**Places** lists destinations nearby, by neighbourhood or alphabetically. **Travel** takes you to the other maps once you've finished or cancelled your current delivery. The bicycle costs 10 euros to hire. **Cheats** in this mode offers optional teleportation to the selected destination. This mode has a separate save and its own tasks.

## Play the original story

Choose **Play Puerto Bravo**, then **New game** or **New game from birth**. The story uses the community game's menus, characters and simulation. You can choose an item directly or move through the list with Up and Down and press **Select**. Select **Next page** for more entries in long menus. At a story scene choose **Next line**, **Repeat line** or **Skip scene**.

On the street, tap an arrow to move or hold it to keep moving. Open **Phone** or **Inventory** from the action list. Use **Quick save** before leaving the app. To resume a saved story after a restart, choose **Play Puerto Bravo** and **Continue**. **Back** opens Pause during play. **Home** returns to the launcher and keeps the current session while the app stays in memory. It does not create a story save.

## Speech and controls

- With TalkBack touch exploration enabled, swipe between the native controls and double-tap to activate the focused item. The app sends messages to the screen reader and suppresses its own speech.
- Without touch exploration, the app asks the Android text-to-speech service for an English voice. The latest spoken text is also on screen. If speech is missing, check the Android text-to-speech language and voice installation.
- **Repeat** reads the latest message. **Keys** offers recent messages and a keyboard panel for additional commands. **Help** provides context. **Back** returns to the previous menu.
- A hardware keyboard can send the original shortcuts, including Shift, Ctrl and Alt combinations. Android or your keyboard may reserve some keys. Use **Keys** for those combinations.
- Story and walking progress are independent. This app does not request internet access. The desktop updater, multiplayer, music libraries, desktop voice generation and companion programs are unavailable. Some inherited text and menus still refer to desktop features. Long ambient loops and the full desktop spatial sound engine are still work in progress.

## Feedback for testing

Please include your phone model, Android version, screen reader and speech engine. Mention whether you used touch, a hardware keyboard, wired headphones, Bluetooth or speakers. Tell us which button you chose, what you heard and what you expected. It helps to know if menu speech overlaps, if a control loses focus, or if a sound arrives late or on the wrong side. Please keep personal information and saved games out of public reports.

## Building from source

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

The build copies the game's modules and stock data into an empty generated directory, converts the default effects into short mono Ogg Vorbis samples for stereo placement on Android and includes the licence. The guided walk uses the game's own map geometry and routes. The build excludes personal settings, desktop saves and third-party sound packs. The Android build job uses a fresh emulator with test progress only. Never run its device test against a personal device.

## Credits and licence

[Puerto Bravo](https://github.com/hxebolax/PuertoBravo) is by Héctor J. Benítez Corredera and contributors. This community adaptation adds an Android interface, offline input and audio support, and a guided walk based on the original city maps. Development assistance by OpenAI Codex. The game and adaptation are available for noncommercial use under [Creative Commons Attribution-NonCommercial 4.0 International](../LICENSE). Python, Chaquopy and their dependencies retain their respective licences.
