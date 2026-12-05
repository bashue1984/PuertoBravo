# Voice component updates

The component menu now downloads and verifies voice packages without replacing the running voice engine's files. After the selected batch is ready, it uses the game's existing save, server confirmation, shutdown and native installer flow. Automatic component installation still starts only in the main menu.

The component mode of the existing BAT copies explicit voice/model paths, backs up existing targets, applies retirements, and commits the component receipt last. A copy failure restores backups and removes newly created files. It does not mirror `lib`, remove obsolete core files or announce a new core version. Retained music backups survive startup cleanup.

Escape cancels preparation, removes only that transaction's staging, and never launches the installer. An existing pending game update must finish or be cancelled first. The original signed sources, hashes, component path limits and same-version missing-file repair remain in force. No additional executable is downloaded.

The exact 1.8.4 baseline was reproduced using a real Windows share lock on the second file of a signed synthetic voice package: the old installer replaced the first file, then failed at the second. The repair's tests verify staging without live writes, cancellation, changed files, native BAT copy/rollback, and receipt ordering. File-operation fixtures suppress application relaunch; they do not claim a live game restart.

The published 1.8.4 voice component roots contain voice/model data, not native DLLs under `lib`. This repair does not broaden component permissions to update core libraries. Core DLL updates continue through the ordinary full game installer.
