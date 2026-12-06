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

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![host_platform, usb_count])
        .run(tauri::generate_context!())
        .expect("desktop runtime failed");
}

#[cfg(test)]
mod tests {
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
