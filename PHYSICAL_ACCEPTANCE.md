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
