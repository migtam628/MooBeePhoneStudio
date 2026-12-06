#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

// Fixed, read-only host facts. No filesystem, process, or device access.
#[tauri::command]
fn host_platform() -> [String; 4] {
    [std::env::consts::OS.to_string(), std::env::consts::ARCH.to_string(), usize::BITS.to_string(), (if cfg!(debug_assertions) { "debug" } else { "release" }).to_string()]
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![host_platform])
        .run(tauri::generate_context!())
        .expect("desktop runtime failed");
}

#[cfg(test)]
mod tests {
    #[test]
    fn host_facts_are_fixed() {
        let facts = super::host_platform();
        assert_eq!(facts[0], std::env::consts::OS);
        assert_eq!(facts[1], std::env::consts::ARCH);
        assert_eq!(facts[2], usize::BITS.to_string());
        assert_eq!(facts[3], if cfg!(debug_assertions) { "debug" } else { "release" });
    }
}
