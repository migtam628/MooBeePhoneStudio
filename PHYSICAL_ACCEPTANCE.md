# MooBeePhoneStudio v0.35.0 — installed application acceptance

Use the installer from the matching successful CI run, not an earlier build or an unsigned artifact from an unknown source. These are development candidates, not signed production releases. Keep an encrypted portable case backup before changing versions. Do not disable Gatekeeper, endpoint security, ACL checks, or anti-theft verification.

## Apple Silicon first

1. Verify `uname -m` returns `arm64`. Record macOS version using `sw_vers`.
2. Download the macOS distribution artifact from the matching CI run. Extract its ZIP. From the extracted artifact directory run `shasum -a 256 -c SHA256SUMS.txt`. Compare the digest to the trusted CI manifest. Stop on mismatch.
3. Mount the DMG with Finder and copy the application to Applications. Eject the DMG. Launch from Finder, without Vite, npm, or `launch.py`. Record any macOS security prompt verbatim; do not bypass security policy. Confirm application version and architecture.
4. If diagnostics report ADB missing, install official Android Platform Tools in a supported conventional location, e.g. `$HOME/Library/Android/sdk/platform-tools`. No arbitrary executable selection. Do not enable debugging on a locked phone.
5. With your normally unlocked Samsung A13 and already-approved USB debugging connection, open the Android service tab, confirm authorization, and perform the checklist below. If the device requests ordinary USB debugging approval, approve only on your unlocked owned device. Never attempt to bypass account verification.

## Windows and Linux

Verify the installer checksums in the trusted CI artifact before installation. Windows PowerShell: `Get-FileHash -Algorithm SHA256 -LiteralPath <installer>` (compare to manifest). Linux: `sha256sum -c SHA256SUMS.txt`. Choose MSI or NSIS on Windows, DEB or AppImage on compatible Linux; install only using normal OS-approved procedures. Run the same checklist after launch. The runtime needs official ADB in a conventional SDK location and a supported system WebView. Do not run as administrator/root for ordinary diagnostics.

## Checklist (record PASS / FAIL / NOT TESTED)

- [ ] Installer checksum matches trusted manifest
- [ ] Installation and launch through OS UI; no development server
- [ ] Version and CPU architecture correct
- [ ] Host USB count updates on cable disconnect/reconnect
- [ ] Missing ADB is reported clearly (if applicable; no need to remove working tools)
- [ ] Without authorization, diagnostic request is rejected
- [ ] Normally unlocked authorized SM-A135U: device and firmware metadata returned
- [ ] Battery and storage reports both `ok`
- [ ] Third-party application inventory and search work
- [ ] Diagnostic export and re-import work
- [ ] Immediate cancellation and repeat scan work; no late results
- [ ] Known local firmware file SHA-256 matches independent reference
- [ ] Encrypted case save, close application, reopen, restore with correct passphrase
- [ ] Incorrect passphrase rejected; revocation clears active cases
- [ ] Portable encrypted backup remains usable
- [ ] English and Spanish interfaces work
- [ ] No device modification or anti-theft changes

## Evidence to return

Report build version/commit, platform and architecture, package type, checksum result, checklist outcomes, exact error messages, and sanitized diagnostic JSON if needed. Use synthetic case data. Remove serial numbers, account identifiers, private app lists and passphrases from shared reports. Never send encrypted backup passwords. Do not call a test PASS if it was not performed.

## v0.37.0 additions
- On macOS, verify the signed mounted app using `codesign --verify --deep --strict --verbose=4` and record Gatekeeper assessment; never disable system protections.
- In Host Diagnostics, authorize the session, scan detailed USB inventory before and after connecting an ordinary unlocked phone, and confirm the expected VID/PID group count changes. Do not infer device identity or protocol support from the group.
- Run authorized Android service diagnostics, verify storage percentages against reported byte counts, export a report and compare it with a same-model report. Reject different-model reports. Confirm the OEM reference comparison rejects a near-match variant. No device changes are required.
- Compare optional battery charge-counter and cycle-count values only when actually reported by the device; unavailable fields must remain blank. Disconnect during a scan and confirm that the partial evidence is discarded. Verify that charging-source flags and exported JSON agree with the report.

### v0.38.0 additions
- On Apple Silicon, build the candidate and capture the inner framework and outer
  signature verification logs. Verify the actual mounted DMG before installing;
  record Gatekeeper result separately from ad-hoc signature integrity. Do not
  disable security protections.
- With one normally unlocked, already-authorized USB phone, verify reported CPU
  ABI, total/available RAM and ordinary third-party app version codes. Missing
  metrics must remain unavailable. Disconnect during a scan; stale results must
  not appear. Export and re-import the service JSON to verify optional fields.
- Inspect a benign local APK and verify that the UI reports only directory metadata,
  not a cryptographic signature verdict. Use the official SDK apksigner separately
  for actual signature verification. No device modifications.

## v0.39.0 additions (normal unlocked, owner-authorized phone)

- Verify host cached interface groups (class/subclass/protocol); compare plugged
  and unplugged results. Empty groups are not proof of missing device support.
- Run Android service on a single already-authorized SM-A135U. Compare reported
  thermal status, aggregate counters, codename/board and disabled ordinary apps
  with device/SDK observations where available. Do not force unsupported fields.
- Verify report export/re-import, cancellation and disconnect invalidation.
- Run `apk_sdk_review.py` on a known benign signed test APK with trusted SDK and
  Java; compare manifest fields and signer digest with the independent test
  signing certificate; test unsigned/corrupted APK rejection. This is offline;
  never install the fixtures or use a device as part of the APK test.
- Recheck installed GUI and vault persistence. Do not disable Gatekeeper/SIP;
  an ad-hoc DMG is not a notarized public release.

## v0.40.0 — source-only ADB servicing acceptance (normal unlocked test phone)

Keep the existing acceptance gates. Use a consenting owner-present, normally
unlocked test phone, with USB debugging already approved through Android's
normal UI. Disconnect all other Android devices. Never use on setup, lock or
account-verification screens. Do not reset the phone to test recovery.

- [ ] Confirm fixed catalog is available in both languages only after current owner authorization; revocation clears the panel.
- [ ] `python3 adb_servicing.py connection-check --authorized-unlocked` reports a single authorized USB transport without exposing the serial.
- [ ] With owner confirmation, `server-start` starts the local server; no network pairing is enabled.
- [ ] `app-inventory` lists ordinary apps and reported version codes; compare against the device's normal Settings UI.
- [ ] Select a harmless, non-sensitive screen; with explicit owner consent run `screenshot` with `--confirm --output` to a new absolute PNG path. Verify the file visually, delete when no longer needed. Do not test protected content.
- [ ] Create a non-sensitive `sample.txt` in the normal Downloads UI; with consent use `export-download --confirm --filename sample.txt --output` to a new absolute host path and compare bytes. No private data, no concurrent changes to the file.
- [ ] Repeat with an existing output path and confirm no overwrite; disconnect and confirm operation fails without a new file.
- [ ] With the owner ready to unlock again normally, save active work and run `normal-reboot --confirm`; confirm return through normal unlock, reconnect and check again. Dispatch alone is not proof of completion.
- [ ] Compare app inventories after owner-controlled installation/removal of a benign ordinary app via normal UI; no system/admin/security changes.
- [ ] Review official Google and Samsung recovery links and proof-of-ownership readiness; do not collect credentials or intentionally lock/reset a test device.

On Windows use `python` and an absolute output path. The source-only tools are
not available inside the standalone installer; the native panel is a catalog and
manual workflow, not an execution surface. Preserve private outputs locally.

## v0.41.0 increment

- With a normally unlocked, owner-authorized USB phone, open ADB Servicing,
  attest owner approval and start the native read-only scan. Confirm inventory
  and cancellation, and that revocation/tab change discards late data.
- Compare two same-model reports with known app versions and disabled states;
  compare missing-field reports and confirm unknown is not shown as zero.
- Compare manually observed Settings model/CSC/full build against independent
  OEM documentation. A mismatch stops the assessment; no match grants install.
- With the owner present on a non-sensitive normal screen, run the short
  source CLI recording to a new H.264 file; check playback locally and discard
  sensitive captures. Confirm unsupported recording or unplugging saves nothing.
- Owner-guided screen sharing and USB file transfer are not integrated features.
  Record actual observations; do not claim hardware acceptance from mocks.

## v0.50.0 candidate — increment A

- [ ] On a normally unlocked authorized USB phone, compare reported swap total/free with the OS-visible read-only source; absent values stay unavailable, zero stays zero. Verify JSON export/reimport and disconnect invalidation.
- [ ] Compare native inventory reported-disabled filters with normal Settings for a benign ordinary app; no system/security changes. Unknown state must not be shown as enabled.
- [ ] Generate a local SDK report for a benign signed fixture using trusted installed tools; import it and select the exact APK. Verify matching SHA-256 and bytes, then try a different APK and confirm signature evidence is withheld. Compare independently known certificate; verify malformed JSON is rejected and clearing cancels stale results. No installation required.
- [ ] Repeat existing screen/file/recovery acceptance separately; source CLI and manual workflows are not native device-operation integration.

All new physical items are NOT TESTED until technician evidence is returned. No production release claim.

## v0.50.0 increment B

- [ ] Compare independently obtained OEM reference fields and SHA-256 with locally inspected firmware; mismatching model, region or digest must stop the assessment. Missing values must not be interpreted as compatibility. Changing reference fields clears documentary attestations. No flashing or device change.
- [ ] With owner consent, prepare a synthetic official-support handoff, check no serial, credentials, OTP or documents are recorded, and confirm revocation clears the display. A prepared record does not mean a support request was submitted or recovery completed.
- [ ] Verify both interfaces in English and Spanish on installed candidate. All physical items remain NOT TESTED pending technician evidence.

## v0.50.0 increment C

- [ ] Use a benign public sample file on a normally unlocked owner-authorized phone. Transfer it through the normal supported file browser, select local original and copy in the servicing workspace, and compare. Verify identical, different-size and different-content examples; cancellation and authorization revocation clear results. This checks selected local bytes, not the transfer protocol or file origin.
- [ ] Select an owner-approved nonsensitive PNG screenshot, compare reported IHDR dimensions with normal image viewer, and reject a corrupted header. Verify the UI does not claim decoding or device capture.
- [ ] Confirm the existing APK review tools are accessible within the attested servicing workspace and are cleared on revocation. No installation, screen capture or device write is performed by these additions.
- [ ] Repeat on installed macOS, Windows and Linux candidates in both languages. NOT TESTED until technician evidence is returned.
