#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

// Fixed, read-only host facts. No filesystem, process, or device access.
#[tauri::command]
fn host_platform() -> [String; 2] {
    [std::env::consts::OS.to_string(), std::env::consts::ARCH.to_string()]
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
        assert_eq!(super::host_platform(), [std::env::consts::OS, std::env::consts::ARCH].map(str::to_owned));
    }
}
