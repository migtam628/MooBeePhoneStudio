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
