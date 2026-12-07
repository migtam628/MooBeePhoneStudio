#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

// Fixed, read-only host facts. No filesystem, process, or device access.
#[tauri::command]
fn host_platform() -> [String; 4] {
    [std::env::consts::OS.to_string(), std::env::consts::ARCH.to_string(), usize::BITS.to_string(), (if cfg!(debug_assertions) { "debug" } else { "release" }).to_string()]
}

// Enumerate host-visible USB records only; never open devices or return descriptors.
#[tauri::command]
async fn usb_count(authorized: bool) -> Result<u32, &'static str> {
    if !authorized {
        return Err("authorization_required");
    }
    // Windows enumeration requires a blocking syscall. Keep it off the async executor.
    tauri::async_runtime::spawn_blocking(|| {
        use nusb::MaybeFuture;
        let devices = nusb::list_devices().wait().map_err(|_| "unavailable")?;
        u32::try_from(devices.count()).map_err(|_| "unavailable")
    }).await.map_err(|_| "unavailable")?
}

// Fixed read-only service entry point. The renderer cannot supply commands,
// arguments, executable paths, or device identifiers.
const SERVICE_BOOTSTRAP: &str = r#"import sys, types
module = types.ModuleType('moobee_android_health')
exec(compile(sys.argv[1], 'moobee_android_health.py', 'exec'), module.__dict__)
sys.modules[module.__name__] = module
source = sys.argv[2]
sys.argv = ['android_service.py', '--authorized-unlocked']
exec(compile(source, 'android_service.py', 'exec'), {'__name__': '__main__'})
"#;
static SERVICE_BUSY: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
struct ServiceGuard;
impl Drop for ServiceGuard {
    fn drop(&mut self) {
        SERVICE_BUSY.store(false, std::sync::atomic::Ordering::Release);
    }
}
#[tauri::command]
async fn android_service(authorized: bool) -> Result<String, &'static str> {
    if !authorized { return Err("authorization_required"); }
    if SERVICE_BUSY.swap(true, std::sync::atomic::Ordering::AcqRel) {
        return Err("busy");
    }
    let guard = ServiceGuard;
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = guard;
        let executable = std::env::var_os("MOOBEE_PYTHON").ok_or("use_primary_launcher")?;
        let executable = std::path::PathBuf::from(executable);
        if !executable.is_absolute() || !executable.is_file() { return Err("python_unavailable"); }
        let mut cmd = std::process::Command::new(executable);
        cmd.args(["-I", "-c", SERVICE_BOOTSTRAP,
            include_str!("../../../moobee_android_health.py"),
            include_str!("../../../android_service.py")]);
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x08000000);
        }
        let output = cmd.output().map_err(|_| "service_unavailable")?;
        if output.stdout.is_empty() || output.stdout.len() > 1_048_576 { return Err("invalid_result"); }
        // Partial reports intentionally exit nonzero; the UI validates the JSON.
        String::from_utf8(output.stdout).map_err(|_| "invalid_result")
    }).await.map_err(|_| "service_unavailable")?
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![host_platform, usb_count, android_service])
        .run(tauri::generate_context!())
        .expect("desktop runtime failed");
}

#[cfg(test)]
mod tests {
    #[test]
    fn unauthorized_service_is_rejected() {
        assert_eq!(tauri::async_runtime::block_on(super::android_service(false)), Err("authorization_required"));
    }

    #[test]
    fn unauthorized_scan_is_rejected() {
        assert_eq!(tauri::async_runtime::block_on(super::usb_count(false)), Err("authorization_required"));
    }

    #[test]
    fn native_enumeration_returns_host_count() {
        let count = tauri::async_runtime::block_on(super::usb_count(true)).expect("host USB enumeration unavailable");
        println!("Host USB enumeration count: {count}");
    }

    #[test]
    fn host_facts_are_fixed() {
        let facts = super::host_platform();
        assert_eq!(facts[0], std::env::consts::OS);
        assert_eq!(facts[1], std::env::consts::ARCH);
        assert_eq!(facts[2], usize::BITS.to_string());
        assert_eq!(facts[3], if cfg!(debug_assertions) { "debug" } else { "release" });
    }
}
