fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&["host_platform", "usb_count", "usb_inventory", "usb_interface_inventory", "android_service", "cancel_android_service"]),
    )).expect("failed to build desktop configuration");
}
