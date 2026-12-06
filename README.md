# MooBeePhoneStudio 0.4.2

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
