# Competitive servicing roadmap — v0.37.0

Scope: normal unlocked, owner-authorized mobile device diagnostics and manufacturer-supported recovery. Do not defeat verification, modify security state or expose a general-purpose privileged command interface. Implementation is not physical acceptance.

| Workstream | Current evidence | Remaining acceptance / work |
|---|---|---|
| Distribution | v0.36 outer macOS seal passed, framework verifier failed; v0.37 framework-aware verifier has synthetic tests | Full mounted DMG verification, installed GUI, signing/notarization, all-platform CI |
| USB | Existing counts and v0.37 grouped VID/PID/class snapshot | Native build and disconnect/reconnect acceptance on all platforms; safe driver and interface diagnostics; protocol availability must be independently evidenced |
| Device diagnostics | Basic metadata, verified v1.2 health, optional reported battery fields, storage breakdown | A13 physical tests; public device metadata, battery health and capacity only if supported and independently validated; other OEM profiles and RAM/CPU/thermal diagnostics |
| Applications | Existing search/export and new same-model inventory comparison | Detailed ordinary user-app metadata and local APK package/integrity review; separately scoped authorized normal-use application management with explicit confirmation and system/security-app exclusion; tests |
| Firmware | Bounded ZIP/TAR/MD5 and SHA-256, OEM model-reference comparison | Independently trusted manufacturer references, region/build and rollback compatibility checks, official recovery paths; no flashing implementation in this sprint |
| Technician workflow | Encrypted local vault, portable backups, bilingual UI | Installed-profile persistence, report and queue improvements, device matrix, recovery documentation, signed distribution |

Unimplemented features remain tracked, not marked complete. No anti-theft bypass, FRP removal or security-state modification is included in the parity target.

## v0.38.0 increment and remaining gates

- Distribution: three path-alias-sensitive signature fixtures corrected; candidate
  preserves the generated worker layout and signs nested code before the outer
  app, then verifies both the staged app and actual mounted DMG. macOS CI and
  Developer ID notarization remain pending; no signature failures are ignored.
- Diagnostics: optional CPU ABI, RAM total/available and exact ordinary app
  version codes, with bounded validation and same-device pinning. Physical A13
  acceptance remains pending. CPU load, thermal sensors beyond battery, network
  diagnostics, richer Samsung profiles, USB interface/driver details remain open.
- APK: local bounded directory inspection implemented; real cryptographic signature
  verification requires official SDK apksigner (manual path documented). Binary
  manifest metadata, native integration of the verifier, and application writes
  remain open; no arbitrary commands or security-state changes.
- Firmware and technician workflow: existing functions preserved; all previous
  outstanding acceptance items remain tracked.

## v0.39.0 increment and remaining gates

- Distribution: v0.38 CI macOS mounted DMG signature checks (outer app, Python
  framework, other Mach-O and worker) and worker smoke passed; Gatekeeper
  rejected the ad-hoc candidate as recorded. Keep the packaging implementation
  unchanged. Developer ID/notarization and installed GUI acceptance remain open.
- Device diagnostics: optional thermal status, non-loopback interface counters,
  Samsung-reported product codename/board platform, reported disabled ordinary
  apps. All queries fixed, subject to existing single authorized USB pinning,
  cancellation and deadline. No IP/MAC, interface names or sensor names saved.
  No throughput, true battery capacity, or hardware identity claims. Actual A13
  field availability, CPU load and deeper sensor/driver diagnostics remain open.
- USB: separate cached interface class/subclass/protocol groups, no device
  opens, transfers or string fetch. Windows metadata may be incomplete. Native
  compile and physical testing pending for this increment.
- APK: source-only offline SDK review CLI uses trusted installed aapt2 and
  apksigner.jar on a bounded private copy, reports manifest summary, SHA-256,
  verification result and signer digests; optional single signer comparison.
  No APK execution/installation. GUI external tool execution not introduced;
  SDK integration acceptance requires actual installed tools and signed fixtures.
- All other outstanding v0.38 work remains open, including application writes,
  official firmware region/build assessment, multi-device queues, reports, signed
  public release and physical acceptance. No bypass or security-state changes.

## v0.40.0 — controlled ADB servicing and official recovery

Baseline v0.39 CI: seven successful jobs (including all three distribution
jobs), two cancelled macOS regression/native jobs; no confirmed failing step.
Keep the validated packaging implementation and existing Android Health, USB,
case-vault, ACL and packaged-worker restrictions unchanged.

| Workstream | v0.40 implementation | Remaining work / evidence |
|---|---|---|
| Script catalog | Fixed bilingual UI registry; six source-only CLI operations, no custom scripts or renderer execution | Native GUI validation and separately reviewed packaged integration; physical testing |
| ADB connection | Single authorized USB transport check and explicit local server start; no network pairing, debugging approval or automatic restart | Connection troubleshooting, explicit server-stop/restart impact review, driver and multiple-device workflows |
| Ordinary applications | Third-party inventory/version codes and owner-guided normal UI installation/removal; offline APK review preserved | Integrated SDK verification, physical ordinary-app management acceptance; automated installs/removals remain unimplemented pending independently verified eligibility and a separately scoped security review; no system/admin/security-app changes |
| File management | One-way bounded public Download file export (simple filename, canonical-path/size check, no overwrite) | Normal-device acceptance; owner-controlled USB file transfer for uploads/folders, MTP implementation and broader transfers pending; no private app-data access |
| Screen tools | Explicit single PNG screenshot of normal unlocked phone, local new file | Owner-consented screen recording and mirroring, protected-content behavior acceptance; no protected screen capture |
| Maintenance | Normal reboot only, explicit confirmation; dispatch is not recovery or reboot completion | Physical reboot/reconnect; deeper ordinary hardware checks, bounded/redacted diagnostic log collection, CPU load/sensors and maintenance reports |
| FRP and account recovery | Bilingual guided Google, Samsung and managed-device routes; ownership/proof-of-purchase checklist, official URLs; existing recovery sessions preserved | OEM support handoff and actual owner-reported completion; no passwords/OTP capture, FRP status inference, bypass, removal or security-state changes |
| Firmware | Existing offline review and model references preserved | Trusted OEM region/build catalog, official update preparation/recovery paths; no anti-theft or security-state modification |
| Technician workspace | Existing encrypted vault and reports preserved | Queue and multi-device authorization design, customer service records, report integration, update signing and public notarized installers |

All new CLI operation tests use synthetic device responses; only host subprocess
bounds are exercised with a real process. No physical phone operations performed
in development. Untrusted/malicious device filesystems are not supported: remote
file path checks are not an atomic guarantee against concurrent replacement.

## v0.41.0 — native diagnostic integration and device management

Baseline v0.40 CI 48388400020 passed all nine jobs. Reuse the existing native
read-only Android service and cancellation in the servicing workspace; the
selected source CLI command is not executed from the renderer. No new IPC or
worker permissions. Add reported version/disabled-state inventory comparison
and exact manual OEM model/region/build reference comparison; no installation
compatibility or rollback conclusions. A seventh source CLI operation uses the
standard Android screen recorder for ten seconds, raw H.264, bounded output,
explicit normal-unlocked authorization and transport checks. Format checking is
not playback validation; test on the actual phone. Built-in recording, owner-
approved OEM mirroring and normal USB file transfer remain guided. No native
screen capture, mirroring process, arbitrary commands, automated app writes,
security-state changes, firmware flashing or recovery circumvention. All earlier
backlog and physical acceptance gates remain open where not explicitly tested.

## v0.50.0 — consolidated development candidate, increment A

- Existing native read-only diagnostic worker now parses optional swap total/free from the already authorized, pinned meminfo query; GUI and JSON validation preserve absent versus reported zero. No new ADB command, permission or worker entry point.
- Native app inventory has reported-disabled state filters. App changes remain owner-controlled through normal Settings/Play Store; no automatic app writes.
- Native APK evidence review imports bounded SDK JSON and hashes the local APK using existing chunked SHA-256; digest and size must match before reported signature/manifest display. Imported evidence is not independently authenticated; no SDK execution or installation permission. Independent signer reference is optional and multi-signer input cannot satisfy a single reference.
- Existing screen and public Download operations remain source-only; mirroring/MTP, APK SDK execution in packaged UI, OEM trusted catalog/rollback assessment, official recovery completion and installed physical acceptance remain outstanding. No anti-theft changes, arbitrary commands, firmware flashing or production release. CI and hardware acceptance must be recorded separately.

## v0.50.0 increment B — firmware evidence and official support handoff

Increment A CI run 48429079059 passed all nine jobs (Python, native and distribution on macOS, Windows and Linux). Increment B adds an offline OEM documentary review: model/region/build and manually entered SHA-256 references, with explicit source and rollback-documentation review attestations. Mismatches stop assessment, missing evidence stays unknown, and no result authorizes installation. Adds a local, credential-free official support handoff record limited to fixed routes, reported Samsung model and technician observation; no request is sent to an OEM and no recovery is inferred. Native screen/file and app-write operations, trusted OEM catalog, packaged SDK execution and production acceptance remain open. No new device commands or IPC permissions.

## v0.50.0 increment C — local servicing verification

Increment B CI 48699072944 passed all nine jobs. Add functional local byte-for-byte file comparison after owner-controlled transfers (512 MiB per file, bounded 1 MiB reads, cancellation, no paths or device access). Add bounded PNG IHDR/CRC inspection for manually selected nonsensitive screenshots; no decoding or capture claim. Surface existing APK structure and imported SDK evidence tools directly inside the owner-attested servicing workspace. Revocation/tab change unmounts local tools and discards results. No new IPC, device writes, transfer protocol, screen capture or SDK execution. Five new local regression tests exercise matching/mismatching bytes, limits, cancellation, short reads and PNG headers. Native screen/file operations and ordinary app writes remain open, as do production signing and installed hardware acceptance.
