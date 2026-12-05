# Prepared updates and background downloads

Pressing **B** during an update keeps the game open. Once the download is ready, use **Options → Updates → Install the downloaded version**. The existing Updates menu now refreshes when the download finishes, so you do not need to close and reopen it to find that action.

Checking for the same prepared version again verifies and reuses the staged download. It does not download and extract it a second time. Only one download or preparation check can write to the update folder at a time. An open editor, insufficient disk space or a server confirmation can still postpone installation without losing the preparation.

Escape cancels the request. A worker that is already writing must stop before its files are cleaned up or a new download starts. Cancelling a recheck preserves the previously prepared download. Reuse is limited to this running game session and requires the same package identity, installation target, installer and staged files. Changed or foreign preparation is not silently overwritten or deleted; the game reports manual-update instructions when it cannot safely adopt it.

These fixes do not change the author's background-installation policy or any saved startup update choices.
