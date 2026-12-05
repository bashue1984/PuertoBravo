# Installing updates in the background

Choosing **Download and install now** requests installation as well as downloading. In the community edition, pressing **B** to continue playing while it downloads keeps that request: once the download and preparation finish, the game announces the handoff, closes, installs the verified update and reopens. This does not enable automatic updates or change your saved update settings. Notification-only startup checks still only notify you.

An open editor, insufficient disk space or a server confirmation can postpone installation. The prepared version then appears in the existing **Options → Updates** menu. After resolving the reported problem, choose **Install the downloaded version**. Checking for the same version again reuses and verifies the preparation instead of downloading and extracting it a second time. Only one download or preparation check can own the update folder at a time.

Escape cancels the request. An update worker that is already writing must stop before its files can be cleaned up or another download starts. Cancellation while checking an already prepared update preserves that download.

Prepared updates are reused only during the same running game session. Their package identity, installation target, installer and staged file contents must still match. Changed files or preparation left by another session are not silently overwritten or deleted. Follow the reported manual-update instructions when such a preparation cannot safely be adopted.

The author's edition retains its separate policy: **B** leaves the verified download ready for a later, explicit installation. Its prepared-install menu and reuse checks receive the same fixes.
