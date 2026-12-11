# Signed automatic updates for 1.8.5.3

This activation is separate from creating the manual-download release. It reuses the established community signing key and requires the reviewed, successfully completed publication run for the exact 1.8.5.3 source. The helper refuses an incomplete configuration, an older activation branch or marker, mismatched packages, and a release that is no longer GitHub Latest.

The preserved predecessor is the already verified 1.8.5.2 manifest: stable asset 864914102, 3,029 bytes, SHA-256 `b7e07da4b67f150c1e7df8a130f7154a8bc23d818492aa729340ddf635767355`. Its retained name after a successful switch is `version-backup-1.8.5.2-b7e07da4b67f150c1.json`. The existing 1.8.5.1 backup is explicitly protected, alongside `componentes.json` and `comunidad.json`. No game package or protected component is replaced by activation.

The exact canonical public `version.json` must return the new signed bytes before success. It has a 600-second request-start window with 15-second spacing and at most 41 starts. Other manifest URLs retain their 30-second window. If switching or verification fails, rollback receives its own full canonical verification window. A request already in flight retains its separate transport timeout; no request begins after the window expires. Query-string variants alone cannot satisfy canonical verification.

Only bounded public diagnostics are retained on failure: phase, error type, HTTP status, byte lengths and hashes where available. Secrets, authorization values, manifest bodies and signed redirect queries are never written to failure receipts.

The signing helper retains the reviewed-notes override and records its hash in the signed receipt. The original preparation receipt remains unchanged. Activation verifies all four published package/receipt assets by downloading and hashing them, then signs the verified update information, switches the stable alias last, verifies its backup and protected assets, and updates the visible release status.

The first adaptation rehearsal correctly stopped before any publication because the signing helper's reviewed-notes argument had not been carried across from the successful 1.8.5.2 activation branch. That dependency was restored; 183 focused Windows activation, transport, publication and packaging checks then passed. Final provenance is filled only from the successful 1.8.5.3 release, and the complete adaptation is checked again before the marked activation push. Local installation remains a separate user action.
