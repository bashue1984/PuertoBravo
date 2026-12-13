# Installing updates in the background

Choosing **Download and install now** requests installation as well as downloading. In the community edition, pressing **B** to continue playing while it downloads keeps that request: once the download and preparation finish, the game announces the handoff, closes, installs the verified update and reopens. This does not enable automatic updates or change your saved update settings. Notification-only startup checks still only notify you.

An open editor, insufficient disk space or a server confirmation can postpone installation. The prepared version then appears in the existing **Options → Updates** menu. After resolving the reported problem, choose **Install the downloaded version**. Checking for the same version again reuses and verifies the preparation instead of downloading and extracting it a second time. Only one download or preparation check can own the update folder at a time.

Escape cancels the request. An update worker that is already writing must stop before its files can be cleaned up or another download starts. Cancellation while checking an already prepared update preserves that download.

Prepared updates are reused only during the same running game session. Their package identity, installation target, installer and staged file contents must still match. A new download reserves its own preparation directory. Leftover preparations, loose legacy installer files, component journals and music backups remain in place and do not supply files or commands to the new attempt. An old preparation no longer blocks a fresh verified download merely because it exists.

Each attempt has its own identity tied to the installation and directory. Cancellation cleans only the attempt owned by the finished worker. The installer passes that identity when reopening the game. Once the new application has opened successfully, an accessible progress screen rechecks the installed program against the native installer inventory. It also verifies the attempt, installer plan and full temporary rollback copy. Only then does it remove the completed attempt and rollback copy, leaving the installed game and small completion records. Personal saves, settings, private music and component journals remain outside this cleanup.

Failed or incomplete updates retain their recovery files. A wrong identity, changed ownership, unexpected file or linked path cannot authorize cleanup. If Windows locks a file, the game reports the remaining owned folders and keeps a receipt for a later startup retry. A partially removed copy is retried only while its surviving files still match the verified inventory. New or changed files stop that cleanup. Cancelling the progress screen preserves the pending record. A later download can reserve another directory without overwriting the retained attempt.

Updates still require valid signatures and hashes, safe paths, enough disk space and an orderly shutdown before replacing locked program files. The game reports a genuine verification, storage or file-access failure instead of installing an incomplete update.

The author's edition retains its separate policy: **B** leaves the verified download ready for a later, explicit installation. Its prepared-install menu and reuse checks receive the same fixes.
