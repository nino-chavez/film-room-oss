fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&["open_utility_window", "close_utility_window"]),
    ))
    .expect("failed to build Film Room's Tauri command manifest");
}
