# Primary workspace — v0.23.0

Use the native Tauri workspace as the primary desktop app. From an equipped development host, install Node/Rust/Tauri prerequisites and run `cd native && npm install`, return to the repository root, then run `python3 launch.py`. The old Tkinter utility is explicitly labeled legacy and remains available using `python3 launch.py --legacy`. No automatic fallback. Use `python3 launch.py --repair` to explicitly authorize dependency installation when the preflight detects a problem.

The native workspace groups live host USB monitoring, validated JSON evidence (both diagnostic and hardware schemas), official recovery sessions, and local OEM package SHA-256 analysis (maximum 32 MiB). Host-wide native USB counts differ from filtered mobile-vendor inventory. Imported evidence is not live device access. Detailed live ADB/firmware, durable cases/history and actual MTP sessions are not yet migrated. Existing USB engine and Rust IPC permissions are unchanged. No bypass or device modifications.

---

# MooBeePhoneStudio v0.17.0 — Synthetic FRP Laboratory

- Python exports record `scan_completed_utc` at scan completion, not export time. Re-exporting a scan does not refresh that timestamp. Authorization revocation invalidates the scan.
- Native FRP sessions require a timestamped initial report and a strictly newer reported scan completion timestamp plus a new import and technician checklist to complete. Legacy reports with `created_utc` may start a session, but cannot complete one. This is a consistency check, not cryptographic provenance or device identity proof.
- Native FRP dashboard includes the existing authorized host-wide USB count (read-only; no device identifiers or pairing). It clears the result on authorization revocation and discards late responses.
- Both assessments reject setup-complete claims when a supplied reference model is invalid or differs from the detected model. Firmware metadata remains format-only.
- Official Google, Samsung, and enterprise recovery routes remain unchanged. No FRP bypass, account credentials, flashing, device modification, or direct FRP-state reads. Windows persistence stays session-only due to the outstanding rollback-journal ACL failure.

Run `python3 app.py` or from `native/`, `npm install` then `npm run tauri -- dev`. For native completion import a newly scanned v0.16.0 Python report after official recovery.

# MooBeePhoneStudio 0.15.0

Owner-authorized FRP account recovery and mobile diagnostics. This is not an FRP bypass engine. It does not circumvent account verification, modify devices, flash firmware, install drivers, or collect passwords. A USB vendor match is not a device-model match or proof of FRP status. Official firmware recovery does not remove FRP.

## Launch
Python 3.10+ with Tkinter; no external Python packages. On Windows: `py app.py`. On macOS/Linux: `python3 app.py`. Linux may need its distribution's Python Tk package. Install official Google Platform Tools and add adb to PATH if authorized ADB diagnostics are needed. Windows: install signed OEM USB drivers from the official link in the application; no unsigned drivers or automated elevation. macOS and Linux: use normal OS USB support; Linux permissions may require distribution-provided Android udev rules. See https://developer.android.com/studio/run/device.

## New features
- OS-native, read-only USB enumeration: Windows PnP inventory, macOS system_profiler, Linux sysfs. Recognizes a limited set of known USB vendor IDs; other devices and shared vendor IDs may be missed or misclassified. No direct protocol interaction with locked devices.
- Windows reported PnP parent-device health; other platforms report driver status unknown. A healthy device is not proof an ADB driver works. Driver downloads and installation remain manual.
- Firmware metadata (model, manufacturer, Android version, build, security patch, baseband) when already-authorized ADB is available. If not available, leave fields unknown. ADB and USB lists are separate; no inferred device correlation.
- Official Google recovery, Samsung Smart Switch/emergency recovery documentation and manufacturer support links for Pixel, Motorola, Xiaomi and OnePlus. Smart Switch is external, Windows/macOS only, and recovery availability varies by model and issue; backup where possible. No firmware binaries or flashing implementation. Additional USB recognition includes Huawei, HTC, LG, Sony, OPPO and vivo; not a compatibility certification.
- English/Spanish UI switch, technician screen observation and local JSON export. No USB serial numbers or ADB IDs exported. Declared model is technician-provided; avoid entering personal data. Reports are machine-readable in English.

## Physical acceptance (owner-authorized test device)
1. Launch on your host with no phone connected. Select owner authorization and scan; verify status codes and absence of the target device. An existing peripheral of a recognized vendor can appear.
2. Connect an owned Samsung A13 with a known data-capable cable; scan again. Record whether Samsung appears in USB inventory, and whether Windows shows a PnP error. If missing, check OS visibility, cable and port, and official driver instructions.
3. Record the actual model variant from the device label or settings. If the phone displays Google verification, select that manual observation. ADB may be absent or unauthorized, and firmware fields may be unavailable. Do not try to bypass the verification screen or enable debugging by circumventing it.
4. On a separate accessible owner-authorized Android test phone, enable USB debugging normally and accept the device prompt, then scan. Compare reported model/build/patch against Settings. Verify unauthorized ADB does not trigger shell queries.
5. Switch to Spanish, unplug and rescan, and export JSON. Verify no serial, account email, password, or unverified FRP success claim appears. Do not perform a destructive reset solely for this test.
6. For an actual FRP lock, use the previously associated Google account or official account recovery; if unsuccessful contact the OEM with proof of purchase. Official software recovery only for applicable firmware faults, following the manufacturer's instructions. It is not FRP removal.

## Validation
`python3 -m unittest -v` (Windows: `py -m unittest -v`): 13 tests passed in Linux container, including mocked Windows/macOS inventory and unauthorized ADB checks. Python compilation passed. Linux Tk GUI smoke with virtual display and simulated data passed in both languages. Host USB inventory unavailable and ADB absent in the test container; no physical phone, Windows/macOS runtime, actual driver installation or firmware restoration verified. No Git repository created or modified.

## Sprint 003 — v0.3.0 bundle
The desktop GUI and engine are unchanged from v0.2.0. This bundle adds an offline acceptance reviewer. Run `python3 acceptance.py diagnostic.json` (Windows: `py acceptance.py diagnostic.json`) on a locally exported report. It rejects inconsistent inventory status, missing owner attestation and unsupported FRP removal or device modification claims. It emits coarse status only, not raw identifiers. A passing review is not proof of physical acceptance or ownership. Original reports may contain technician-entered data: inspect before sharing. Run `python3 -m unittest -v` for all 19 tests. Local Linux test suite and compilation passed; hardware and Windows/macOS runtime testing remain pending. GitHub PR #1 contains only the new companion and its tests; the full GUI baseline is bundled separately here.

## Sprint 004 — v0.4.0
macOS USB enumeration now prefers the native I/O Registry XML property list, with System Profiler as fallback. Only recognized vendor IDs and valid numeric product IDs are reported; raw registry data, serials and locations are not exported. The USB inventory does not infer a relationship with an ADB device. The bilingual firmware note clarifies that recovery/sideload does not provide authorized ADB shell access. The application title and report version now match v0.4.0. No changes to device communication or FRP protection.

Physical test evidence from the technician: macOS registry listed SM-A135U, ADB listed it in sideload mode, and two v0.3 diagnostic reviews passed. The original app USB inventory was empty. Actual VID/PID was not supplied. New registry parser is tested against synthetic plist data; it has not been run on the technician's Mac yet. A recognized VID/PID is required for display. No physical firmware or FRP recovery validated. GitHub has not been updated with this bundle.

Retest: extract to a separate directory, run `python3 app.py`, attest authorization, scan USB/ADB, inspect the USB inventory and export a new JSON report. Run `python3 acceptance.py diag.json` using your exported filename. If USB remains empty, report the relevant product name, numeric idVendor and idProduct only, without serials. Run `python3 -m unittest -v` for 26 local regression tests.


## v0.4.1 status display correction

Separates scan command status from filtered inventory counts in English and Spanish. An empty filtered USB inventory is not proof of disconnection. No device communication, firmware, or account verification behavior changed. Physical retest pending.

## v0.4.2 — macOS registry property fallback

Requests explicit registry properties in XML and falls back to the plain-text registry when the XML scan yields no recognized devices, then to System Profiler. The USB vendor-ID mapping and the reported vendor descriptor are displayed separately. Only allowlisted vendor labels are retained, and no raw registry text or serial numbers are exported. No change to ADB communication or account verification.

The technician's output showed a numeric vendor ID of 6353 and product ID of 53249, with a Samsung vendor descriptor. The vendor ID was already supported, so filtering by an unrecognized ID was not the established cause. The exact failure of the earlier XML scan remains unconfirmed. A reconstructed, redacted text fixture using the observed fields passes the new parser.

All 36 local unit tests and Python compilation passed. These are Linux-container tests with simulated macOS command results, not a physical macOS retest. Extract the bundle in a fresh directory, run `python3 app.py`, scan with authorization, open USB inventory and export a new JSON report. Review it with `python3 acceptance.py diag042.json` if saved under that name. GitHub has not been updated with this bundle.

## v0.5.0 development batch

Run `python3 app.py` (or `py app.py` on Windows). Existing USB/ADB engine is unchanged except the version string. Enable owner authorization, then optionally enable 10-second polling. The unified inventory is an evidence view: USB and ADB observations are not assumed to belong to the same physical device. The USB reported vendor takes precedence in the display, while raw VID mapping is retained in the original USB tab and report. A scan in progress prevents overlapping polling. The history tab saves only counts, coarse connection states and UTC timestamps on explicit request, keeps at most 100 records and supports clearing. It does not save credentials, serials or models. POSIX history permissions are checked; Windows ACL enforcement is not implemented.

Official OEM driver and account recovery pages are retained; no automatic installer or firmware flashing is included. Native event-driven USB hotplug is not implemented; polling is the interim method. The new `native/` Tauri 2 / React / Rust source is an offline report-review prototype with no device-control bridge. Build dependencies are not installed or verified. On a supported machine with Node, Rust and Tauri prerequisites, run `cd native`, `npm install`, then `npm run tauri -- dev`. The Python desktop application remains the hardware testing target.

Validation commands: `python3 -m unittest discover -v`, `python3 -m compileall -q .`, `node --test native/src/report.test.mjs`. Retest your physical phone: enable authorization and scan, inspect unified inventory, enable auto refresh and disconnect/reconnect during a completed scan, verify updated counts, save and clear local history, switch languages, export a fresh report and review with `python3 acceptance.py report.json`. Do not change the device state just to test the app. FRP is not determined by USB/ADB; account verification remains required.

## Sprint 006 / v0.6.0

The v0.5.0 Python USB/ADB engine is byte-identical. The app/report version is now 0.6.0 and exported reports also identify engine_version 0.5.0. No new device commands or anti-theft bypass features were added.

Run `python3 app.py` (Windows: `py app.py`). After attesting authorization and completing a scan, the Cases tab can open, list, close and delete a case. Only an application-generated UUID, UTC time, status and coarse scan counts/states are stored. Closing a case is administrative, not proof of recovery. Case persistence is disabled on Windows until ACL enforcement is validated. The existing history and new case tables share the existing private SQLite database. To use the standalone CLI on macOS/Linux: `python3 cases.py create report.json --authorized`, `python3 cases.py list`, `python3 cases.py close CASE_ID`, `python3 cases.py delete CASE_ID`. Case creation rejects invalid reports or unsupported FRP claims; limit 100 cases. Revoking GUI authorization clears displayed scan data, disables auto-refresh and invalidates in-flight scan results; it does not cancel a read-only scan already running.

Linux USB notifications are received through a nonblocking kernel uevent socket; only USB add/remove events from the kernel request a refresh, with 500 ms draining and 10 s polling retained. No device paths or identifiers are persisted by the watcher. macOS and Windows still use the existing polling fallback. This is not cross-platform native hotplug acceptance.

The Tauri/React prototype includes bilingual report review, local host OS/architecture, official driver resources and official account recovery guidance. A fixed read-only Rust command is scoped to the local main window. No shell/filesystem/device bridge, driver installation, flashing or account credential collection. Open official resource addresses in your browser. The Python application remains the live hardware test target. Native source has not been compiled in the local environment (Rust and dependency access unavailable). The validation workflow requests Linux/macOS/Windows non-bundled builds and Rust tests; no installers or release publication. npm/Cargo dependency resolution is not yet locked or verified.

Local verification: `xvfb-run -a python3 -m unittest discover -v` (54 tests including two Tk integration tests); `python3 -m compileall -q .`; `node --test native/src/*.test.mjs` (7 tests). The existing Samsung report was replayed locally in the GUI; this does not constitute a new physical test. Linux kernel socket bind passed; real USB add/remove delivery not tested. For native build on an equipped host: `cd native && npm install && npm run tauri -- build --debug --no-bundle` (see https://v2.tauri.app/start/prerequisites/). `cargo test --manifest-path src-tauri/Cargo.toml` after frontend build.

## Sprint 007 / v0.7.0

Baseline CI run 47611688768 at 9283330d3ee57838d61c65a8b47d5da497561869 passed Windows and Ubuntu Tauri debug/no-bundle builds and Cargo tests; Python CI passed. macOS cancelled on both initial and retry attempts; the original cancellation log was unavailable. These results apply to Sprint 006, not the new head.

The Python engine remains byte-identical. Windows now uses Configuration Manager USB-interface arrival/removal notifications, with the existing polling fallback. Callbacks coalesce notifications without reading device payloads. Windows signature inspection is opt-in for an explicitly selected EXE, MSI or CAT file and uses Authenticode trust status. It does not install or execute packages, and a valid signature alone does not establish OEM identity. Always acquire packages from official OEM resources and verify the expected publisher before installation. Windows history and cases are session-only, held in SQLite memory, never opening the persistent database; this is a fail-closed interim policy until persistent ACL validation is available. Existing Windows files are not migrated or deleted. The CLI case manager refuses Windows operations because the CLI cannot preserve session-only records across invocations. macOS/Linux retain the existing private-storage policy. History access in the GUI now requires authorization, and revocation clears displayed history. The recovery checklist explains official account recovery and proof-of-purchase escalation; no change to FRP or device commands.

Run `python3 app.py` on macOS/Linux or `py app.py` on Windows. Run `xvfb-run -a python3 -m unittest discover -v` on Linux, `py -m unittest discover -v` on Windows, and `node --test native/src/*.test.mjs`. Local Linux: 58 Python cases discovered (56 passed, 2 Windows-only skipped), 7 JavaScript passed, Python compilation passed. Windows registration and unsigned-package tests require actual Windows execution. USB physical event delivery remains untested; macOS native notifications remain pending. The new CI includes Windows Python tests. No new native compilation or physical recovery is claimed, and no releases or installers are produced.

## Sprint 008 / v0.8.0

Prior CI run 47612619188 at f4a52084cfc3c06f4d05e07cd0b31c4ddd926e5b passed Windows and Linux native builds and Linux Python tests. Windows Python reported 56 passes, one error (PowerShell signature inspection on malformed input), and one skip; Windows native notification registration passed. The macOS job was cancelled and its log could not be retrieved. No cause is established.

Signature inspection now fails closed as `Unverified` on subprocess failures, timeouts, malformed responses or unknown status. This is not a signature trust assertion, OEM identity verification or installation. Native macOS USB first-match and termination notifications use IOKit on a dedicated thread and coalesce refresh signals without reading device descriptors or retaining notification payloads. The tested Python USB engine is unchanged, and 10-second polling remains the fallback. Native IOKit registration and physical event delivery require macOS acceptance; Windows/Linux physical event delivery is also pending. The React report viewer now includes official manufacturer and enterprise administrator recovery resources. Windows history and cases remain session-only until persistent ACL isolation is validated; automatic driver installation remains disabled. Account verification remains required.

Local Linux validation: `xvfb-run -a python3 -m unittest discover -v` (62 discovered, 60 passed, 2 Windows-only skipped); `node --test native/src/*.test.mjs` (7 passed); `python3 -m compileall -q .`. CI now requests macOS Python tests and explicitly checks out the PR head for validation. Native Rust compilation for this revision is pending. No device changes, installers, releases or new physical-device acceptance are claimed.

Mac testing: run `python3 app.py`; after owner authorization, scan and enable auto-refresh. Confirm the label shows USB events + polling, disconnect/reconnect an authorized device and verify counts and refresh. If fallback is displayed, run `python3 -m unittest test_sprint008 -v` and share the test output (no serials or credentials). No factory reset or account bypass is required for this test.


## Sprint 009 / v0.9.0

Baseline PR #2 exact head 87e4d86f845eea5251190212d1985abd3b089298: GitHub Actions run 47614601729 completed Windows/Linux Tauri debug/no-bundle builds, Cargo tests and Python jobs successfully. Windows Python discovered 62 cases (61 passed, one skipped); both signature failure and unsigned-package tests passed. macOS hosted jobs cancelled. GitHub retired macos-14 on 2026-11-02 (https://github.com/actions/runner-images); both matrices now use macos-15 ARM64. New runner execution is pending. The technician reported 10/10 physical macOS checks with v0.8.0 and Samsung SM-A135U, including automatic rediscovery on reconnect. This proves the combined watcher/polling path, not isolated IOKit event delivery. No v0.9.0 physical device acceptance is claimed.

The app now counts drained/coalesced USB event batches separately from scheduled polling requests during an authorized auto-refresh session. Counters reset on authorization revocation. Exported reports contain only the coarse monitoring counts and watcher availability, not event payloads. On the Mac, run `python3 app.py`, authorize, enable auto-refresh, disconnect/reconnect the phone, and observe whether Events increases independently of polls. Run `python3 -m unittest test_sprint008 -v` for IOKit registration.

Windows driver inspection now displays the SHA-256 fingerprint of a valid signer certificate, and can compare it with an explicitly supplied independent OEM reference (64 hexadecimal characters). A match does not establish independent OEM provenance, and no software is installed. Do not use the package itself as the source of its trusted reference. The native Rust host command adds target pointer width and build profile to OS/architecture; no device access, new process execution, or generic IPC is exposed.

Windows ACL persistence is an experimental lab-only path (`windows_acl_lab=True` with an explicit temporary directory), not enabled for normal application or CLI use. The guard requires a local fixed NTFS drive, existing non-reparse ancestry, an owner-only protected directory ACL, expected SQLite files and validated file ACLs/link counts before opening the DB. It rejects inherited or unexpected permissions instead of changing an existing directory. It is not protection against administrators, the same account, or concurrent hostile changes to the directory ancestry; the caller must supply a trusted private parent. Native Windows fixtures exercise reopen/persistence and rejection of inherited permissions and unexpected files. Normal Windows case/history storage stays session-only until native ACL tests and review are complete. Do not use live records in the lab.

Local regression: `xvfb-run -a python3 -m unittest discover -v` (69 discovered, 65 passed, 4 Windows-only skipped), `node --test native/src/*.test.mjs` (7 passed), `python3 -m compileall -q .`; USB engine byte-identical. Native Rust compilation for this new head requires CI; no local Rust toolchain. No hardware test on Windows/Linux, no device modification, anti-theft circumvention, automated driver installation, installer or release.

## Sprint 010 / v0.10.0

Baseline run 47615170876 passed native Tauri compilation and Cargo tests on Windows, Linux and macOS 15. macOS Python passed, including IOKit registration. Windows ACL lab persistence failed before opening SQLite; the original PowerShell error was hidden. The lab now uses encoded PowerShell input and emits only allowlisted failure stages. No ACL checks were relaxed; normal Windows storage remains session-only. Exact underlying rejection and Windows persistence remain unverified.

Run `python3 probe_usb_events.py --authorized` on macOS and follow the two prompts, keeping other USB devices unchanged. It waits only for IOKit notifications, without inventory polling or device modifications. Events are not independently tied to a specific device. The native report viewer validates and displays coarse monitoring counters without retaining payloads; no device scanning or installation is added. Use independently trusted OEM certificate references, not the package itself. No account verification bypass, release or installer.


## Sprint 011 / v0.11.0

Baseline PR #2 head e230fc57de1bb08b58f365a63aceaf2f0cb72ab8, CI run 47619235765: all three native Tauri builds and Cargo tests passed; macOS/Linux Python passed; Windows Python 70 passed, 1 error, 1 skip. Windows lab ACL rejected at acl_policy before opening SQLite. New stages distinguish directory/file owner, protection, rule count, principal, access type, rights, propagation and inheritance. No relaxation or confirmed ACL fix; normal Windows records remain memory-only.

Technician reported a successful isolated IOKit probe on macOS on 2026-12-06: registration true, inventory_polling false, disconnect_event true, reconnect_event true, device_identity_verified false. This confirms reported physical USB event delivery independent of inventory polling, not device-specific event identity. The native Host diagnostics tab can import the probe JSON and displays only the allowed coarse fields; this is offline evidence review, not live device scanning.

For OEM package integrity, run `python3 package_review.py /path/to/package EXPECTED_SHA256` (Windows: `py package_review.py ...`) with the 64-hex SHA-256 from an independently trusted OEM reference. The tool hashes the selected file without executing it, refuses malformed references and oversized inputs, and returns match/mismatch separately from signer identity. A digest match is not proof of OEM identity, and does not authorize installation. Existing Authenticode certificate-reference checks remain separate. No official OEM package tested or installed.

Local Linux: 76 Python tests discovered, 72 passed/4 Windows-only skipped, 12 Node tests passed, Python compilation passed. The Python USB engine is byte-identical. Native frontend build for this revision and Windows ACL validation require CI. No anti-theft bypass, device modification, release, or installer.


## Sprint 012 / v0.12.0

Prior PR #2 head df5319eb3b0bbcec4f2488489cb9eda32bd2b4b8, run 47619998488: all native build and Cargo steps passed, Linux/macOS Python passed; Windows Python 74 passed, 1 error, 1 skip. Windows lab rejection narrowed to `file_owner`. This revision creates only missing database files with an explicit owner-only FileSecurity descriptor using the .NET Framework FileStream CreateNew overload. Existing files are never repaired or overwritten; owner and permissions are still verified. Windows storage remains lab-only pending Windows CI and review; residual journal ownership after abnormal shutdown is not validated. No live records in lab.

Native Host Diagnostics now has an explicit authorization button for a host-wide USB count using nusb 0.2.9, with no device open/claim, commands, identifiers, or pairing; counts may differ from filtered Python inventories. Native compilation and runtime tests pending CI. Drivers tab can review an imported `package_review.py` JSON result, not independently authenticate an OEM. Python USB engine and earlier technician-reported isolated macOS event acceptance are preserved. Windows/Linux physical USB acceptance and authorized recovery remain unverified.

Local tests: 79 Python discovered, 74 passed, 5 Windows-only skipped; 14 Node tests passed; Python compilation passed. No anti-theft circumvention, device changes, installers, release or merge.

## Sprint 013 / v0.13.0

Prior CI run 47620487231 at 1ed269ad7326b1955108ef5a574675bdbb6757ef: all native builds passed; macOS/Linux Rust tests passed (3 each); Windows Rust runtime test failed because nusb awaited a blocking syscall without an enabled async runtime. Windows Python passed (78 passed, 1 skipped), including protected database persistence, ownership and unsafe-entry rejection. The native count now calls `MaybeFuture::wait()` on Tauri's blocking pool rather than awaiting nusb directly. No new USB permissions or dependencies. Windows ACL policy remains unchanged and persistence remains explicitly lab-only. A forced-exit synthetic SQLite test checks hot-journal recovery, integrity and uncommitted case rollback; it passes locally on Linux, but Windows journal ownership and recovery require native CI. A failed ACL check must prevent SQLite opening; do not use live records in the lab.

Native Drivers includes bilingual Authenticode evidence comparison against a separately supplied certificate SHA-256 reference; imported data is untrusted and cannot prove OEM identity or authorize installation. On Windows, generate evidence using `py signature_review.py "C:\path\package.exe" > signature.json` (PowerShell 7 or cmd; ensure UTF-8 JSON when redirecting). Import the JSON in the native Drivers tab and enter the independently sourced certificate fingerprint. The command does not run the package. The existing digest and official support resources remain separate. No real OEM package validation is claimed.

Technician-supplied v0.11.0 macOS report review passed locally (USB and ADB observed, native_available true, event_batches 1, poll_requests 1; no FRP status determination or modification). Earlier independent IOKit physical probe remains valid. The Python USB engine is byte-identical. Local tests: 80 Python discovered (75 passed, 5 Windows-only skipped), 17 Node tests passed, Python compilation passed. New Rust builds/runtime and native Windows crash recovery require CI. No device modification, anti-theft circumvention, release, installer or merge.

## Sprint 014 — FRP recovery module (Python desktop)

The first tab is now a bilingual, owner-authorized recovery assessment dashboard for Samsung SM-A135U. Scan with the unchanged USB/ADB engine, select the observed screen, choose an official recovery route, and review the evidence. The optional reference model compares exact model codes only; a match is not proof of firmware compatibility, signature, carrier or build suitability. Sideload mode does not expose an authorized shell. The module never changes device state, collects credentials or claims direct FRP removal.

- Google: use the official account recovery page, then sign in on the device with a previously synced account.
- Samsung: contact an authorized service center with proof of purchase if account recovery fails.
- Enterprise: consult the authorized EMM administrator regarding the existing FRP account policy.
- After legitimate recovery, turn off automatic refresh, perform a fresh authorized scan, select the actual observed screen, and complete the four same-device/setup checks. The result is technician-reported setup completion only, never a direct FRP state reading. New scans, route changes and authorization revocation clear the checklist. Export a separate recovery assessment JSON from the first tab.

Offline assessment: `python3 frp.py diagnostic.json --authorized --reference-model SM-A135U --route account`.

Official sources: https://support.google.com/android/answer/9459346 ; https://www.samsung.com/us/support/answer/ANS10003349/ ; https://support.google.com/work/android/answer/14549362 .

Local validation: 91 Python tests discovered, 86 passed and 5 Windows-only skipped under Xvfb; 17 unchanged JavaScript tests passed. The supplied SM-A135U report was replayed successfully, with Google verification observed, firmware compatibility not verified, and FRP not removed. No new physical recovery was performed. Existing Tauri app remains v0.13.0. Baseline CI 47622112530 passed all three native jobs but Windows Python failed the hot-journal owner check; persistent storage remains lab-only.

## Sprint 015 — FRP Recovery Phase 2 (0.15.0)

Both the Python GUI and native React/Tauri interface now offer a dedicated Samsung SM-A135U owner-authorized recovery workflow. The Tauri workflow imports Python diagnostic JSON locally; it does not invoke Python, launch ADB, or read phone security controls. The existing Rust count-only USB diagnostic remains available. Native recovery resources are fixed official URLs for opening in the user's normal browser; no new IPC permissions.

1. Attest current owner authorization. Connect the SM-A135U and scan in Python, selecting Google verification only when actually observed. In Tauri, import that diagnostic report. Select the official Google account, Samsung service, or enterprise administrator route. A matching single ADB model record is required to start a session; an optional valid OEM model reference is compared by exact normalized equality, not firmware compatibility.
2. Start a recovery session. The route is locked until cancellation or completion. Use the official route outside the app. Do not provide account credentials to this app, reset solely to test FRP, or attempt to enable debugging through a locked screen.
3. After the owner/administrator completes recovery, make a new authorized scan (or import its report in Tauri). Confirm the same physical device, official recovery, normal setup and home-screen access. Completion requires an authorized `device` ADB record for SM-A135U, normal-setup observation and every attestation. A new local scan/import revision is required, but this is not cryptographic freshness or physical identity proof. Sideload cannot complete the session.
4. Export coarse session JSON explicitly if needed. Python offers a file dialog; Tauri displays copyable JSON. Up to 20 sessions stay in memory per app instance, cleared on authorization revocation or exit; there is no persistent FRP database or automatic transfer between apps. Exported files remain outside the app's control. No account credentials or device serial numbers are retained in session records. Completed means technician-reported successful setup, not an independently verified FRP security state.

Firmware metadata checks report only unavailable / format valid / invalid format for Android release, build, calendar-valid patch date, and baseband from a single authorized ADB record for the target. These are syntactic checks only, not authenticity, signed package compatibility, or carrier/bootloader compatibility verification. Firmware fields stay unavailable in sideload.

Validation: exact baseline local Git tree 53c7557ca81b3589414a8efb5cc1138838519830; original engine.py SHA-256 a436cf956fbb8632da48ca46ff86121bf12deaa37179590edaee826bb1644670 unchanged. Linux virtual-display suite: 100 discovered, 95 passed, 5 Windows-only skipped; Node suite: 22 passed; Python compileall and JSX syntax checks passed. Physical v0.12.0 Samsung diagnostic report replayed: SM-A135U, sideload, observed Google verification, one event batch and one poll, firmware metadata unavailable, Samsung service session active/pending. No new physical recovery or native platform build performed locally. Previous CI run 47624499866 had macOS/Linux Python successes and Windows hot-journal ownership failure; Windows persistence remains lab-only. Native v0.15.0 compilation/GUI acceptance requires CI or an equipped host.

## v0.17.0 synthetic FRP laboratory (Python desktop)

Run `python3 app.py`, attest authorization and select **FRP Lab (simulation)**.
Choose a fictional official recovery route and outcome; exercise successful,
rejected, unavailable and verification-return scenarios. These are synthetic
state transitions, not device operations. No credentials, real device state,
third-party scripts, firmware, or USB commands enter the lab. All outcomes are
explicitly simulated and cannot complete a physical recovery case. Revoking
authorization clears the panel. The native Tauri app remains at v0.16.0.

Run `python3 -m unittest test_frp_lab -v` for the focused regression suite.

### v0.18.0 physical USB cable acceptance (Python)

Run `python3 physical_usb_check.py --authorized` with permission to test the connected phone (use `--lang es` for Spanish prompts). Connect, disconnect and reconnect only the test phone, pressing Enter after each connection state stabilizes. Optionally redirect stdout to `usb-cable-check.json`; prompts are on stderr. The tool uses the existing read-only USB inventory function, not ADB or device commands. A consistent cycle requires exactly one recognized USB descriptor record to disappear and the original inventory multiset to return. It does not identify a unique physical phone, verify FRP status or perform account recovery. Unavailable inventory, no observed change and ambiguous changes are separate non-success outcomes. Other USB devices must remain unchanged; mode changes or multiple records may produce an ambiguous result. No raw identifiers are exported. The native Tauri version remains unchanged. Physical test on the user's phone remains pending.

## v0.19.0 — host portable-device inventory

Run `python3 hardware_inventory.py --authorized` for read-only host USB and
portable-device counts. Linux reports udev MTP classifications, Windows reports
WPD devices (not necessarily MTP), and macOS has no portable-device adapter in
this revision. A missing tag or zero count is not proof that a device lacks MTP.
No MTP session is opened and no content is accessed. For a normally unlocked,
owner-authorized phone only, `--observed normal_unlocked` additionally reuses the
existing ADB device-list parser (no shell commands) and compares a single reported Samsung model
with SM-A135U. Recovery and verification screen observations are technician
annotations only; they do not initiate ADB diagnostics or device operations.
The new tool does not prove firmware compatibility, identity or recovery.

Previous technician-reported v0.18.0 physical cable evidence: counts 1, 0, 1;
consistent_cable_cycle; identity and recovery not verified. This is historical
acceptance evidence, not a physical test of v0.19.0.

## v0.20.0 — host inventory reporting

macOS now queries the built-in System Profiler USB inventory and counts only
product-label hints explicitly mentioning MTP. This is not MTP protocol
identification, device access, or an MTP session. A zero result means no such
labels in that inventory, not that a phone lacks MTP. System Profiler can omit
hardware; the original registry-based USB engine remains unchanged.

Run `python3 hardware_inventory.py --authorized --format text --lang es`
for the Spanish summary, or `--lang en` for English. JSON remains the default.
On an already normally unlocked and authorized phone only, the existing
`--observed normal_unlocked` option performs device-list diagnostics, and now
distinguishes an empty recognized list from a non-normal connection. No shell,
new pairing, or additional firmware acquisition is introduced.

Historical v0.19.0 Mac acceptance: one USB inventory entry; portable adapter
unsupported in that version; normal authorized Android connection not
established. This evidence does not validate the new macOS product-label
adapter, device identity, or recovery. Windows storage remains restricted.

## v0.21.0 — physical hardware report and normal-use imaging inventory

The technician's v0.20.0 macOS report recorded one USB inventory entry, zero MTP product-label hints, no ADB request and no established identity, MTP session or recovery. The result confirms that the label adapter executed, not that MTP is unavailable.

The optional imaging-class interface summary uses cached host metadata on macOS and Linux only after a normal-unlocked observation and a single already-authorized ADB listing. It is host-wide, not a device-specific count, and does not establish MTP capability, access or identity. Windows reports unsupported. No interface is opened, no transfer is performed, no new pairing or shell command is issued. The existing engine is unchanged.

Run `python3 hardware_inventory.py --authorized` for the existing basic inventory; the new summary remains not requested unless a normally unlocked device already has legitimate USB debugging authorization. For that normal-use case, use `python3 hardware_inventory.py --authorized --observed normal_unlocked`. Use `--format text --lang es` for Spanish. Native Host diagnostics now accepts the JSON report locally, including v0.20.0 reports, without additional IPC permissions. The native Rust engine remains v0.16.0; new frontend changes require CI compilation. No physical interface acceptance is claimed.

### v0.22.0 — Live native host USB monitoring

Host Diagnostics now has an explicit **Authorize and start** control that polls the existing read-only `usb_count` IPC command, then waits two seconds after each completion. Stop and clear (or leaving the tab) cancels future polls and ignores late results. A failed query clears the previous count; the next successful query becomes a new baseline. Increases and decreases are host-wide count changes, not verified phone connection events. No additional permissions, USB engine modifications, device commands, ADB access, or protocol sessions are introduced.

Technician evidence from v0.21.0 (2026-12-06): macOS CLI scans showed counts 0 then 1, exported JSON showed count 1, and Spanish diagnostics printed successfully. Imaging-interface inventory and ADB were not requested; MTP, device identity, and recovery were unverified. This evidence does not establish native monitoring acceptance.

Native acceptance on macOS: from `native`, run `npm install --no-audit --no-fund`, then `npm run tauri -- dev`. Open Host Diagnostics, authorize monitoring, record the baseline, unplug/reconnect the test phone and record the count changes (other USB devices may affect counts). Stop and clear, then change tabs and confirm a fresh authorization is needed on return. Change the language and repeat. Do not interpret any count as proof of recovery or device identity.

### v0.24.0 — Unified session cases

Launch with `python3 launch.py` (same native workspace). A single current-owner authorization gate covers live host monitoring, diagnostic report review, official recovery and cases. Revocation clears in-memory evidence and case history, unmounts monitoring and recovery, and invalidates pending report loads. OEM package analysis remains local and independent. Open a case under **Cases and history**, then record a live host count or imported report summary in the relevant tab. Close the case and manually copy the session JSON if needed. Host-wide and mobile-filtered counts are kept distinct. Limits: 20 cases, 100 snapshots per case; no automatic persistence, credentials, device identity or recovery claims. Durable case migration and live detailed Android/firmware access remain unimplemented. No new IPC permissions or device operations.

## v0.27.0 — Android service engine

Use `python3 launch.py` from the source root (Windows: `python launch.py`) after installing native prerequisites and Android Platform Tools. The primary launcher passes its Python interpreter path to the native application. In Android service, approve the shared session and explicitly attest normal unlocked use, owner permission, and already-approved USB debugging before starting a live scan. Connect only one USB Android phone. The fixed read-only backend returns device/build metadata, battery and data-filesystem counters, and third-party package IDs. No arbitrary command entry, app changes, FRP operations, network devices, pairing, or firmware flashing. The Python v1.2 health source is preserved verbatim; it passed physical battery and storage testing on SM-A135U (technician output, 2026-12-07). The combined service and native display require separate acceptance. ADB state `device` is not proof of an unlocked screen or ownership; the attestation remains necessary.

CLI fallback: `python3 android_service.py --authorized-unlocked > android-service.json`. Import the JSON in Android service if the native bridge is unavailable; imported data is explicitly labeled. Reports include private third-party app IDs; keep them local. Clearing or leaving the panel discards its displayed results; an already running read-only scan may finish in the background and its late result is ignored. Persistent cases, detailed mobile USB inventory and actual MTP remain outside this increment. Native launcher required for live execution; direct `npm run tauri -- dev` does not configure the Python path. The bridge executes only fixed embedded source using isolated Python, not a general shell plugin. No existing USB engine or USB IPC command was changed.

### v0.27.0 service tools

Android service adds searchable third-party application inventory, sanitized re-importable JSON export, and local ZIP central-directory metadata inspection. Filename model hints are not firmware compatibility or authenticity verification. ZIP64 and oversized directories are rejected; no payload is extracted or installed. Discard result clears the UI and ignores late results; it does not terminate the underlying read-only scan. Use the primary launcher. Application modification and full native process cancellation remain pending.

### v0.27.0 service reliability and archive review

Use `python3 launch.py` as the primary launcher. Android service supports a job-specific cancellation request and a 120-second worker deadline, with a 12-second cooperative shutdown grace period. A running read-only ADB query may finish during shutdown (existing 10-second command timeout); cancellation prevents subsequent queries after the worker receives the signal. Native compilation and physical cancellation must be verified on a supported host.

Local firmware inspection supports bounded single-disk ZIP64 and ordinary USTAR/TAR.MD5 metadata. Extended TAR formats and unrecognized trailers are rejected. An MD5 text trailer is detected, not validated. Independently compare a trusted OEM SHA-256 for a large local file using `python3 firmware_checksum.py FILE --expected-sha256 HEX`. A matching checksum is not proof of publisher identity or installation compatibility. No extraction, flashing or device changes. Persistent case storage remains restricted; session export remains available.

Cases now support manually saved passphrase-encrypted backups (AES-256-GCM, PBKDF2-SHA-256, 310,000 iterations). Restore only into an empty authorized session. Existing manual plaintext export is still available; no automatic case database or Windows ACL relaxation.

### v0.28.0 integrity and lifecycle

The Android service includes local 1 MiB streaming SHA-256 and recognized block-aligned TAR.MD5 trailer checks using pinned `@noble/hashes`. MD5 is only a corruption check; independent SHA-256 is optional and neither establishes publisher identity. No extraction, flashing or device changes. The checksum helper rejects malformed references and short reads, and cancellation stops further chunk reads. Native service now checks worker exit success and keeps the UI busy until the outstanding request settles after cancellation. Encrypted backup creation requires a matching passphrase confirmation. Existing USB, health and Windows ACL code are unchanged. Native compilation and real WebView hashing require CI/technician validation.

### v0.29.0 integrity and lifecycle hardening

TAR checksum comparison now requires a supported, structurally reviewed USTAR archive and checks cancellation during metadata reads. Trailer bytes are checked again during the streaming pass. A checksum match remains an integrity indication, not publisher authentication. Native cancellation requests retry the same pending job for up to 20 attempts, and report acknowledgment failure separately from completion. Case backup ignores results after authorization revocation. Windows experimental storage failures now identify database/journal/WAL/SHM policy stages without exposing identifiers; no ACL or owner policy has been relaxed, and crash recovery is still a Windows validation blocker. Native cases still use explicit encrypted backups, not an automatic database.

### v0.31.0 crash recovery and runtime validation

Windows CI identified `journal_owner`. The synthetic crash worker explicitly sets and verifies its own token default owner to the current user before SQLite creates a rollback journal. It reports whether the default owner changed. The parent still verifies the existing journal before reopening; no existing owner or ACL is repaired, no ownership rule is relaxed, and Windows production remains session-only. This is an isolated lab remediation candidate, not a verified Windows production fix.

The native runner now bounds the post-exit stdout drain, and native CI installs Python for real synthetic subprocess success, failure, output-cap, cancellation and timeout tests. The IPC still exposes only fixed authorized read-only diagnostics. Encrypted manual backups discard completion if the case session changes during encryption. No automatic database persistence or installers are enabled.

### v0.31.0 encrypted local case vault

Explicit save/restore/delete in the local WebView storage profile, using the same authenticated encrypted format as portable backups. Requires current authorization and a passphrase; restoration requires an empty session. Revocation clears the active session, not the encrypted vault. No automatic unlock or save. Replacement/deletion require explicit confirmation. Storage quota, OS profile loss and dev/packaged origin differences can prevent access; keep portable encrypted backups. This is not a multi-process transactional database or OS keychain. No change to the strict Windows SQLite lab policy; production Windows Python history remains session-only. Physical WebView persistence across restarts remains to be tested.

Standalone packaging remains disabled: the primary launcher supplies an explicit Python interpreter, and a packaged app needs a tested interpreter provisioning strategy and platform-specific signing/installation acceptance. CI builds without bundles; do not distribute those builds as installers.

### v0.32.0 startup and release build preflight

Run `python3 launch.py --check` for a non-installing prerequisite check. The launcher verifies Node/npm/Rust tools, npm dependency resolution and the actual SHA-256/MD5 imports. `python3 launch.py --repair` permits npm installation only when the dependency check fails, then checks again. The default never silently downloads dependencies. `python3 launch.py --release` builds and launches a compiled, unbundled native executable (no Vite development server), with the same explicit Python interpreter path. `--build-release` compiles without launching. Windows: use `python` instead of `python3`. Node 22 and Rust stable are recommended as in CI. The CI matrix now exercises preflight and unbundled release compilation. This is a source-based release path, not a self-contained installer: Python and Android Platform Tools remain external prerequisites. No DMG/MSI/AppImage bundle or signing is enabled. Existing device authorization, USB engine, ACL and encrypted vault are unchanged.

### v0.33.0 distribution candidate

The normal source launcher is unchanged. For unsigned installer candidates, install the platform build prerequisites, Python 3.12, `PyInstaller==6.22.3`, and native npm dependencies, then run `python build_distribution.py`. The builder packages a fixed read-only Python worker using PyInstaller onedir, smoke-tests it with an empty PATH and packages DMG (Apple Silicon CI), MSI/NSIS, or AppImage/DEB on the matching OS. The packaged Rust feature resolves only the bundled worker path, not `MOOBEE_PYTHON`. ADB is not included: install official Android Platform Tools and ensure ADB is visible in the GUI process environment. No network download or arbitrary command interface at runtime. Portable backups are still required; profile migration is not verified. No signing, notarization or installed-app runtime acceptance is claimed. To repeat a packaging build, remove only the generated `native/src-tauri/runtime/worker` directory first. Packaged worker subprocess cleanup and resource executability need physical validation. Valid partial/no-device diagnostic reports now return through the native bridge rather than being discarded as process errors.

### v0.35.0 distribution verification

Distribution npm installation now runs in `native/` on every OS. Package verification extracts each installer into a temporary directory and runs the exact packaged diagnostic worker in a no-ADB smoke environment. DMG mounting is read-only; MSI uses administrative extraction and NSIS uses 7-Zip extraction, not installation. These checks do not establish installed GUI or physical-device acceptance. SHA256SUMS.txt lists candidate installer hashes, not signatures.

Packaged GUI ADB lookup is limited to conventional SDK and system locations, not arbitrary PATH entries, downloads or renderer-provided executable paths. Install official Android Platform Tools in the conventional SDK folder (macOS `~/Library/Android/sdk/platform-tools`, Linux `~/Android/Sdk/platform-tools`, Windows `%USERPROFILE%/AppData/Local/Android/Sdk/platform-tools`), or a supported Unix system binary directory. Only normally unlocked, already-authorized USB devices are eligible for the existing read-only queries.

### v0.35.0 distribution acceptance

The macOS verifier checks the mounted DMG rather than the intermediate .app, which Tauri may remove after bundling. It checks the expected application identifier and bundle layout and runs the bundled worker. See `PHYSICAL_ACCEPTANCE.md` for the consolidated acceptance procedure. A successful installer smoke test does not prove GUI or physical hardware operation.

### v0.36.0 macOS signing and packaging
Use Python 3.12 (CI baseline), then `python build_distribution.py --repair --recover`
to repair missing native npm dependencies and preserve old generated directories.
Preflight executes the actual Tauri CLI before PyInstaller runs. Development DMGs
use explicit ad-hoc signing, verify the mounted app's resource seal and nested
Mach-O code, and report Gatekeeper assessment. Ad-hoc signatures are not
Developer ID signatures and do not guarantee acceptance of downloaded apps.
Do not disable Gatekeeper or SIP.

For a public macOS release, install your Developer ID Application certificate
in the build machine keychain and configure a notarytool keychain profile
using Apple's documentation. Set `APPLE_SIGNING_IDENTITY` to the exact
Developer ID Application identity, then run
`python build_distribution.py --macos-release --notary-profile YOUR_PROFILE --recover`.
The worker receives the same signing identity. The DMG is submitted to Apple,
stapled and validated; the mounted app and native runtime must satisfy the
Developer ID requirement and Gatekeeper assessment before checksums are written.
Credentials are not stored in this repository. This release path requires
real Apple credentials and macOS acceptance testing; development CI does not
establish notarization or public release readiness.

### v0.37.0 consolidated diagnostics and macOS validation
The prior CI (48255632257) sealed and verified the outer app, but failed while
verifying the Python framework's versioned main executable as a bare Mach-O.
The verifier now checks that executable in its containing framework's versioned
bundle context (`--bundle-version`), retains strict deep verification, verifies
other Mach-O files independently, and requires Developer ID checks in release
mode. Failed checks still prevent installer acceptance. Actual macOS CI must
confirm the correction; ad-hoc signing is not public-release authorization.

Host diagnostics now offers an explicitly requested, authorized native USB
snapshot grouped by VID/PID and device class (maximum 4096 host records). No
serial numbers, paths, device opening or transfers; Samsung VID is a vendor hint,
not a device identity, capability or operating mode. Existing count polling is
unchanged. Android service also parses optional reported cycle count, charge counter and
charging-source flags from the already permitted battery response (no new ADB
queries). Missing or ambiguous metrics are not estimated. It adds derived
storage percentages, local comparison
of validated application-inventory reports for matching model/manufacturer,
and comparison with an operator-entered OEM model reference. These are inventory
and evidence comparisons, not app installation/removal, firmware compatibility
certification or recovery. The health backend, ACL, worker and vault are unchanged.
Physical acceptance and native build validation remain separate requirements.

### v0.38.0 diagnostic and packaging candidate

macOS distribution now builds the intermediate Tauri app, restores the exact
PyInstaller runtime tree with symlinks preserved, signs its native code from the
inside out, verifies the complete app, then creates a DMG with `hdiutil` and
strictly verifies the mounted image again. The v0.37 CI framework failure and
cross-platform path-alias fixture failures motivated this change. The hypothesis
that resource copying damaged framework layout requires actual macOS CI evidence.
Developer ID signing and notarization gates remain in force for public releases.

The authorized normal-use Android report adds optional reported CPU ABI, RAM total
and available bytes, and version codes only for the exact third-party package
inventory. Unsupported or inconsistent responses remain unavailable; all commands
are fixed, pinned to the same authorized USB device, and read-only. No CPU load,
SoC temperature, network metrics or app modifications are claimed. The v1.2
health module, USB engine, Windows ACL and encrypted vault remain unchanged.

Local APK review shows bounded ZIP directory metadata, declared manifest and DEX
entries, declared native-library ABIs and v1 signature metadata. It does not parse
binary XML or verify signatures or payloads. To verify an APK offline with the
installed official Android SDK Build Tools, use `apksigner verify --verbose
--print-certs app.apk` and independently compare the expected signer certificate.
No APK installation or device access is performed by this reviewer. Actual SDK
signature verification and physical acceptance are still outstanding.

### v0.39.0 — advanced read-only diagnostics and offline SDK review

Run the existing native launcher. Under authorized Android service, optional
thermal severity (0–6), cumulative non-loopback interface byte counters,
Samsung product codename and board platform, and reported disabled third-party
packages appear only if returned and validated. Network counters can double-count
virtual interfaces and are not speed or billing measurements. Absent or denied
queries are unavailable; device changes invalidate the full result. Host
Diagnostics includes cached USB interface class/subclass/protocol groups;
Windows may omit interfaces. No device opens, protocol inference or transfers.

For actual APK manifest and signature review, install Android SDK Build Tools
and Java from trusted official sources. From this source checkout, run (absolute
paths required; choose your installed build-tools version):

```sh
python3 apk_sdk_review.py /absolute/path/sample.apk \
  --build-tools /absolute/path/Android/sdk/build-tools/VERSION \
  --java /absolute/path/java
```

This source-only CLI uses `aapt2 dump badging` and `java -jar lib/apksigner.jar
verify --verbose --print-certs` against one private temporary snapshot (maximum
512 MiB). The JSON includes the snapshot SHA-256, basic manifest metadata and
verified signer certificate digests when SDK verification succeeds. Optionally
pass `--expected-signer HEX` from an independently trusted publisher reference;
a single reference cannot match a multi-signer APK. A valid APK signature does
not establish publisher identity, safety, or device compatibility. Nonzero
exit indicates failure or incomplete verification. No ADB or app installation,
no downloads, no GUI execution of external tools. The SDK wrapper is covered by
synthetic tests; real SDK acceptance is still required.

### v0.40.0 ADB servicing and official recovery

The native workspace adds a bilingual **ADB toolkit** catalog and Google/Samsung
account-recovery readiness panel. The catalog provides reviewed Terminal examples,
not a renderer command executor. Run the separate source-only `adb_servicing.py`
from the repository root with official Android Platform Tools in the conventional
SDK location. Every action requires `--authorized-unlocked`: owner permission,
normal unlocked home screen and existing legitimate USB debugging approval. The
technician must verify these facts; ADB authorization alone cannot prove them.
Never run during setup, lock or verification screens.

```sh
python3 adb_servicing.py connection-check --authorized-unlocked
python3 adb_servicing.py app-inventory --authorized-unlocked
```

Other fixed operations: `server-start`, `screenshot`, `export-download`,
`normal-reboot`. Each requires explicit `--confirm`. The screenshot command
requires a new absolute `.png` output path; file export requires the exact simple
public Download filename (`--filename`) and a new absolute local `--output`.
Read limits are 16 MiB PNG and 32 MiB file; never overwrite an existing file.
Transport ID is pinned and rechecked; an interrupted or changed device causes
rejection. File export is for an ordinary, stable file on a trusted normal phone,
not an atomic filesystem authorization check. Normal reboot interrupts work and
requires the owner to unlock again; report records dispatch, not completion.
Host subprocess commands have output limits and timeouts; Ctrl+C terminates the
current host child, but cannot undo an already dispatched reboot. No private
app data, ADB shell prompt, arbitrary scripts, protected-content capture, app
writes, remote ADB server selection, factory reset or security-state changes.

For app installation/removal and file uploads, the owner uses the normal Android
UI. For account recovery, use the official previously synced Google account
recovery page or Samsung account help; Samsung account recovery is distinct
from Google FRP. The owner enters credentials only on official sites. Existing
recovery sessions remain unchanged and no bypass is supported. See the roadmap
and physical acceptance kit for pending automation and physical gates.

### v0.41.0 native servicing and reference assessment

The ADB servicing workspace now exposes the existing native full read-only
Android diagnostics (including ordinary app inventory and cancellation) after
current owner authorization. This does not execute the selected CLI command.
App comparisons show reported version and disabled-state differences only when
both same-model reports contain the relevant fields. Manual OEM model, CSC and
full build comparison is reference-only, not permission to install firmware.
For an authorized normal unlocked phone, the source CLI supports an explicitly
confirmed ten-second raw H.264 capture (`screen-record`); support and playback
must be checked on-device. Protected screens remain protected by Android; do not
capture credentials or verification screens. The destination must be new.
Mirroring and broader file transfer use owner-approved normal OS/OEM interfaces;
no integrated mirroring or device writes are added.
