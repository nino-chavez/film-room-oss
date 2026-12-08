// Film Room native shell (ADR-0003 §3: packaging, not capability; D3 —
// desktop-experience-plan.md — native affordances). Supervises serve.py
// itself, which is what retires the launchd plist, Safari-Add-to-Dock, and
// PATH pinning (audit items 1/9/12): spawn the console server, wait for its
// port, open one window on it, kill the child on exit. Dev skeleton runs
// from the repo tree; the bundled app swaps the python3+repo paths for
// sidecar/resource paths.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use tauri::menu::{
    AboutMetadataBuilder, MenuBuilder, MenuItemBuilder, PredefinedMenuItem, SubmenuBuilder,
};
use tauri::{Manager, PhysicalSize, RunEvent, WebviewUrl, WebviewWindowBuilder, WindowEvent};

// Public display name for every string a user can read in the native chrome.
// Must equal `productName` in tauri.conf.json (which names the .app bundle and
// the macOS menu-bar entry); tests/test_shell_startup_contract.py enforces that
// equality mechanically. The pipeline-side twin is filmroom.APP_NAME.
const APP_NAME: &str = "Cutting Board";

const NATIVE_TEST_ROOT_ENV: &str = "FILMROOM_NATIVE_TEST_ROOT";
const MIN_WIDTH: f64 = 800.0;
const MIN_HEIGHT: f64 = 600.0;
const DEFAULT_ZOOM: f64 = 1.0;
const ZOOM_LEVELS: [f64; 10] = [0.5, 0.67, 0.8, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0];

fn window_state_persistence_enabled(native_test_root: Option<&std::ffi::OsStr>) -> bool {
    native_test_root.is_none()
}

struct ServerChild(Mutex<Option<Child>>);
struct ZoomLevel(Mutex<f64>);

#[derive(Clone, Copy)]
enum RequiredResourceKind {
    File,
    Directory,
}

fn repo_root() -> PathBuf {
    // src-tauri lives at <repo>/apps/shell/src-tauri
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(3)
        .expect("repo root above apps/shell/src-tauri")
        .to_path_buf()
}

fn available_loopback_port() -> Result<u16, Box<dyn std::error::Error>> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    Ok(listener.local_addr()?.port())
}

fn launch_token() -> Result<String, Box<dyn std::error::Error>> {
    let nanos = SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos();
    Ok(format!("{}-{nanos}", std::process::id()))
}

fn wait_service_ready(
    child: &mut Child,
    port: u16,
    ready_file: &Path,
    token: &str,
    timeout: Duration,
) -> Result<(), Box<dyn std::error::Error>> {
    let start = Instant::now();
    while start.elapsed() < timeout {
        if let Some(status) = child.try_wait()? {
            return Err(
                format!("the local {APP_NAME} service exited during startup ({status})").into(),
            );
        }
        let marker_matches = std::fs::read_to_string(ready_file)
            .map(|value| value == token)
            .unwrap_or(false);
        if marker_matches && TcpStream::connect(("127.0.0.1", port)).is_ok() {
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(250));
    }
    Err(format!("the local {APP_NAME} service did not answer within 20 seconds").into())
}

fn release_data_dir(app: &tauri::App) -> Result<PathBuf, Box<dyn std::error::Error>> {
    let Some(value) = std::env::var_os(NATIVE_TEST_ROOT_ENV) else {
        return Ok(app.path().app_data_dir()?);
    };
    let requested = PathBuf::from(value);
    let leaf_is_scoped = requested
        .file_name()
        .and_then(|name| name.to_str())
        .is_some_and(|name| name.starts_with("film-room-native-test-"));
    if !requested.is_absolute() || !leaf_is_scoped {
        return Err(format!(
            "{NATIVE_TEST_ROOT_ENV} must be an absolute film-room-native-test-* directory"
        )
        .into());
    }
    std::fs::create_dir_all(&requested)?;
    let requested = requested.canonicalize()?;
    let temp = std::env::temp_dir().canonicalize()?;
    if !requested.starts_with(&temp) || requested == temp {
        return Err(format!(
            "{NATIVE_TEST_ROOT_ENV} must resolve beneath the system temporary directory"
        )
        .into());
    }
    Ok(requested)
}

fn diagnostic_data_dir(app: &tauri::App) -> Result<PathBuf, Box<dyn std::error::Error>> {
    if cfg!(debug_assertions) {
        Ok(app.path().app_data_dir()?)
    } else {
        release_data_dir(app)
    }
}

fn require_resource(
    resource_dir: &Path,
    component: &str,
    relative: &Path,
    kind: RequiredResourceKind,
) -> Result<PathBuf, Box<dyn std::error::Error>> {
    let expected = resource_dir.join(relative);
    let present = match kind {
        RequiredResourceKind::File => expected.is_file(),
        RequiredResourceKind::Directory => expected.is_dir(),
    };
    if !present {
        let expected_kind = match kind {
            RequiredResourceKind::File => "file",
            RequiredResourceKind::Directory => "directory",
        };
        return Err(format!(
            "bundled {component} {expected_kind} is missing at {}",
            expected.display()
        )
        .into());
    }
    Ok(expected)
}

fn required_resource(
    app: &tauri::App,
    component: &str,
    relative: &str,
    kind: RequiredResourceKind,
) -> Result<PathBuf, Box<dyn std::error::Error>> {
    let resource_dir = match app.path().resource_dir() {
        Ok(path) => path,
        Err(resolver_error) => {
            let executable = std::env::current_exe().map_err(|executable_error| {
                format!(
                    "could not locate bundled {component} at {relative}: the resource \
                     resolver reported {resolver_error}, and the running executable \
                     could not be identified: {executable_error}"
                )
            })?;
            let contents = executable.parent().and_then(Path::parent).ok_or_else(|| {
                format!(
                    "could not locate bundled {component} at {relative}: the resource \
                         resolver reported {resolver_error}, and the running executable \
                         is not inside a macOS Contents/MacOS directory: {}",
                    executable.display()
                )
            })?;
            let fallback = contents.join("Resources");
            if !fallback.is_dir() {
                return Err(format!(
                    "{APP_NAME}'s resource directory is missing at {} while resolving \
                     bundled {component} at {relative}; the resource resolver reported \
                     {resolver_error}",
                    fallback.display()
                )
                .into());
            }
            fallback
        }
    };
    require_resource(&resource_dir, component, Path::new(relative), kind)
}

fn write_native_window_receipt(
    path: &Path,
    physical: PhysicalSize<u32>,
    scale_factor: f64,
) -> std::io::Result<()> {
    let logical = physical.to_logical::<f64>(scale_factor);
    let body = format!(
        concat!(
            "{{\n",
            "  \"schema\": 1,\n",
            "  \"evidence_boundary\": \"test-root-only native window dimensions; ",
            "not a visual, zoom, assistive-technology, or human-comprehension receipt\",\n",
            "  \"declared_minimum_logical\": [{:.1}, {:.1}],\n",
            "  \"observed_physical\": [{}, {}],\n",
            "  \"observed_logical\": [{:.3}, {:.3}],\n",
            "  \"scale_factor\": {:.3}\n",
            "}}\n"
        ),
        MIN_WIDTH,
        MIN_HEIGHT,
        physical.width,
        physical.height,
        logical.width,
        logical.height,
        scale_factor,
    );
    std::fs::write(path, body)
}

fn adjacent_zoom(current: f64, direction: i8) -> f64 {
    let current_index = ZOOM_LEVELS
        .iter()
        .position(|level| (*level - current).abs() < f64::EPSILON)
        .unwrap_or_else(|| {
            ZOOM_LEVELS
                .iter()
                .enumerate()
                .min_by(|(_, left), (_, right)| {
                    (*left - current).abs().total_cmp(&(*right - current).abs())
                })
                .map(|(index, _)| index)
                .unwrap_or(3)
        });
    let next_index = if direction > 0 {
        (current_index + 1).min(ZOOM_LEVELS.len() - 1)
    } else {
        current_index.saturating_sub(1)
    };
    ZOOM_LEVELS[next_index]
}

fn write_native_zoom_receipt(path: &Path, command: &str, zoom: f64) -> std::io::Result<()> {
    let body = format!(
        concat!(
            "{{\n",
            "  \"schema\": 1,\n",
            "  \"evidence_boundary\": \"test-root-only native content-zoom command result; ",
            "proves the packaged shell applied the requested factor, not visual reflow, ",
            "assistive-technology output, or human comprehension\",\n",
            "  \"command\": \"{}\",\n",
            "  \"zoom_factor\": {:.2},\n",
            "  \"zoom_percent\": {}\n",
            "}}\n"
        ),
        command,
        zoom,
        (zoom * 100.0).round() as u16,
    );
    std::fs::write(path, body)
}

fn apply_zoom(
    app: &tauri::AppHandle,
    command: &str,
    zoom_receipt: Option<&Path>,
) -> tauri::Result<()> {
    let current = *app.state::<ZoomLevel>().0.lock().unwrap();
    let zoom = match command {
        "zoom-in" => adjacent_zoom(current, 1),
        "zoom-out" => adjacent_zoom(current, -1),
        "actual-size" => DEFAULT_ZOOM,
        _ => return Ok(()),
    };
    let window = ["settings", "help", "console"]
        .into_iter()
        .filter_map(|label| app.get_webview_window(label))
        .find(|window| window.is_focused().unwrap_or(false))
        .or_else(|| app.get_webview_window("console"));
    if let Some(window) = window {
        window.set_zoom(zoom)?;
        *app.state::<ZoomLevel>().0.lock().unwrap() = zoom;
        if let Some(path) = zoom_receipt {
            if let Err(error) = write_native_zoom_receipt(path, command, zoom) {
                eprintln!("{APP_NAME} native zoom receipt failed: {error}");
            }
        }
    }
    Ok(())
}

fn utility_url(
    app: &tauri::AppHandle,
    path: &str,
    return_context: Option<&str>,
    section: Option<&str>,
    topic: Option<&str>,
) -> Result<tauri::Url, String> {
    let console = app
        .get_webview_window("console")
        .ok_or_else(|| format!("{APP_NAME}'s main window is unavailable"))?;
    let mut url = console.url().map_err(|error| error.to_string())?;
    url.set_path(path);
    url.set_query(None);
    {
        let mut query = url.query_pairs_mut();
        query.append_pair("mode", "window");
        if let Some(value) = return_context {
            query.append_pair("from", value);
        }
        if let Some(value) = section {
            query.append_pair("section", value);
        }
        if let Some(value) = topic {
            query.append_pair("topic", value);
        }
    }
    Ok(url)
}

fn present_utility_window(
    app: &tauri::AppHandle,
    utility: &str,
    return_context: Option<&str>,
    section: Option<&str>,
    topic: Option<&str>,
) -> Result<(), String> {
    let (label, title, path) = match utility {
        "settings" => ("settings", format!("{APP_NAME} Settings"), "/setup"),
        "help" => ("help", format!("{APP_NAME} Help"), "/help"),
        _ => return Err("Unknown Film Room utility window.".into()),
    };

    if let Some(window) = app.get_webview_window(label) {
        window.show().map_err(|error| error.to_string())?;
        window.unminimize().map_err(|error| error.to_string())?;
        window.set_focus().map_err(|error| error.to_string())?;
        return Ok(());
    }

    let url = utility_url(app, path, return_context, section, topic)?;
    let window = if utility == "settings" {
        WebviewWindowBuilder::new(app, label, WebviewUrl::External(url))
            .title(title)
            .inner_size(980.0, 760.0)
            .min_inner_size(720.0, 540.0)
            .minimizable(false)
            .maximizable(false)
            .build()
    } else {
        WebviewWindowBuilder::new(app, label, WebviewUrl::External(url))
            .title(title)
            .inner_size(1040.0, 780.0)
            .min_inner_size(760.0, 560.0)
            .build()
    }
    .map_err(|error| error.to_string())?;
    window.set_focus().map_err(|error| error.to_string())?;
    Ok(())
}

#[tauri::command]
fn open_utility_window(
    app: tauri::AppHandle,
    utility: String,
    return_context: Option<String>,
    section: Option<String>,
    topic: Option<String>,
) -> Result<(), String> {
    let context = return_context.as_deref().filter(|value| {
        matches!(
            *value,
            "ingest" | "review" | "deliver" | "handoff" | "library"
        )
    });
    let section = section
        .as_deref()
        .filter(|value| matches!(*value, "storage" | "identity" | "machine" | "recovery"));
    let topic = topic.as_deref().filter(|value| {
        matches!(
            *value,
            "start"
                | "review"
                | "deliver-handoff"
                | "library"
                | "recovery"
                | "privacy"
                | "compatibility"
                | "data-recovery"
                | "keys"
        )
    });
    present_utility_window(&app, &utility, context, section, topic)
}

#[tauri::command]
fn close_utility_window(app: tauri::AppHandle, utility: String) -> Result<(), String> {
    if !matches!(utility.as_str(), "settings" | "help") {
        return Err("Only a Film Room utility window can use Done.".into());
    }
    let window = app
        .get_webview_window(&utility)
        .ok_or_else(|| format!("The {utility} window is already closed."))?;
    if let Some(console) = app.get_webview_window("console") {
        console.show().map_err(|error| error.to_string())?;
        console.set_focus().map_err(|error| error.to_string())?;
    }
    // A command invoked by the utility webview cannot reliably await a
    // close-request round trip through that same webview. Destroy only this
    // validated auxiliary window after the main console has focus.
    window.destroy().map_err(|error| error.to_string())?;
    Ok(())
}

fn instrument_native_window(
    app: &tauri::App,
    window: &tauri::WebviewWindow,
) -> Result<(), Box<dyn std::error::Error>> {
    if std::env::var_os(NATIVE_TEST_ROOT_ENV).is_none() {
        return Ok(());
    }
    let receipt = release_data_dir(app)?.join("native-window-dimensions.json");
    write_native_window_receipt(&receipt, window.inner_size()?, window.scale_factor()?)?;
    let observed = window.clone();
    window.on_window_event(move |event| {
        let (physical, scale_factor) = match event {
            WindowEvent::Resized(size) => (*size, observed.scale_factor().unwrap_or(1.0)),
            WindowEvent::ScaleFactorChanged {
                scale_factor,
                new_inner_size,
                ..
            } => (*new_inner_size, *scale_factor),
            _ => return,
        };
        if let Err(error) = write_native_window_receipt(&receipt, physical, scale_factor) {
            eprintln!("{APP_NAME} native window receipt failed: {error}");
        }
    });
    Ok(())
}

// Builds the app menu (D3: File/Edit/View/Window/Help). macOS treats the
// FIRST submenu of the menubar as the app menu regardless of its title —
// `set_menu` replaces ALL platform defaults, so the app submenu (About/
// Hide/Quit) and Edit (copy/paste/cut/undo/redo) must be rebuilt explicitly
// or ⌘Q, ⌘H, ⌘C/V die along with them (verified against Tauri 2 docs).
fn build_menu(app: &tauri::App, help_doc: PathBuf) -> Result<(), Box<dyn std::error::Error>> {
    let handle = app.handle();
    let zoom_receipt = if std::env::var_os(NATIVE_TEST_ROOT_ENV).is_some() {
        Some(release_data_dir(app)?.join("native-window-zoom.json"))
    } else {
        None
    };

    let about = PredefinedMenuItem::about(
        handle,
        None,
        Some(
            AboutMetadataBuilder::new()
                .name(Some(APP_NAME))
                .version(Some(env!("CARGO_PKG_VERSION")))
                .build(),
        ),
    )?;
    let settings = MenuItemBuilder::with_id("settings", "Settings…")
        .accelerator("CmdOrCtrl+,")
        .build(app)?;
    let app_menu = SubmenuBuilder::new(handle, APP_NAME)
        .item(&about)
        .separator()
        .item(&settings)
        .separator()
        .item(&PredefinedMenuItem::hide(handle, None)?)
        .item(&PredefinedMenuItem::hide_others(handle, None)?)
        .item(&PredefinedMenuItem::show_all(handle, None)?)
        .separator()
        .item(&PredefinedMenuItem::quit(handle, None)?)
        .build()?;

    let edit_menu = SubmenuBuilder::new(handle, "Edit")
        .item(&PredefinedMenuItem::undo(handle, None)?)
        .item(&PredefinedMenuItem::redo(handle, None)?)
        .separator()
        .item(&PredefinedMenuItem::cut(handle, None)?)
        .item(&PredefinedMenuItem::copy(handle, None)?)
        .item(&PredefinedMenuItem::paste(handle, None)?)
        .item(&PredefinedMenuItem::select_all(handle, None)?)
        .build()?;

    let nav_ingest_new = MenuItemBuilder::with_id("nav-ingest-new", "Add Footage…")
        .accelerator("CmdOrCtrl+O")
        .build(app)?;
    let export_clipmap =
        MenuItemBuilder::with_id("export-clipmap", "Export Clip Map…").build(app)?;
    let close_window = PredefinedMenuItem::close_window(handle, None)?;
    let file_menu = SubmenuBuilder::new(handle, "File")
        .item(&nav_ingest_new)
        .separator()
        .item(&export_clipmap)
        .separator()
        .item(&close_window)
        .build()?;

    // Destination switches — the same nav the smoke suite already asserts
    // (`nav button[data-v="..."]`), driven from Rust via eval rather than an
    // event/listen round-trip: zero frontend changes needed ahead of D2.
    let nav_ingest = MenuItemBuilder::with_id("nav-ingest", "Ingest")
        .accelerator("CmdOrCtrl+1")
        .build(app)?;
    let nav_review = MenuItemBuilder::with_id("nav-review", "Review")
        .accelerator("CmdOrCtrl+2")
        .build(app)?;
    let nav_publish = MenuItemBuilder::with_id("nav-publish", "Deliver")
        .accelerator("CmdOrCtrl+3")
        .build(app)?;
    let nav_handoff = MenuItemBuilder::with_id("nav-handoff", "Handoff")
        .accelerator("CmdOrCtrl+4")
        .build(app)?;
    let nav_library = MenuItemBuilder::with_id("nav-library", "Library")
        .accelerator("CmdOrCtrl+5")
        .build(app)?;
    let zoom_in = MenuItemBuilder::with_id("zoom-in", "Zoom In")
        .accelerator("CmdOrCtrl+=")
        .build(app)?;
    let zoom_out = MenuItemBuilder::with_id("zoom-out", "Zoom Out")
        .accelerator("CmdOrCtrl+-")
        .build(app)?;
    let actual_size = MenuItemBuilder::with_id("actual-size", "Actual Size")
        .accelerator("CmdOrCtrl+0")
        .build(app)?;
    let view_menu = SubmenuBuilder::new(handle, "View")
        .item(&nav_ingest)
        .item(&nav_review)
        .item(&nav_publish)
        .item(&nav_handoff)
        .item(&nav_library)
        .separator()
        .item(&zoom_in)
        .item(&zoom_out)
        .item(&actual_size)
        .build()?;

    let window_menu = SubmenuBuilder::new(handle, "Window")
        .item(&PredefinedMenuItem::minimize(handle, None)?)
        .item(&PredefinedMenuItem::maximize(handle, None)?)
        .build()?;

    let help_guide = MenuItemBuilder::with_id("help-guide", format!("{APP_NAME} Help"))
        .accelerator("CmdOrCtrl+Shift+/")
        .build(app)?;
    // Operator Terms opens the 26-term glossary that DESIGN.md treats as canon.
    let help_terms = MenuItemBuilder::with_id("help-terms", "Operator Terms").build(app)?;
    // The console is server-rendered (serve.py reads app.html fresh per
    // request), so a bounded refresh remains useful recovery. Keep it named as
    // an application action, out of View, and without the browser's Cmd-R.
    let refresh_ui =
        MenuItemBuilder::with_id("refresh-ui", format!("Refresh {APP_NAME}")).build(app)?;
    let help_menu = SubmenuBuilder::new(handle, "Help")
        .item(&help_guide)
        .item(&help_terms)
        .separator()
        .item(&refresh_ui)
        .build()?;

    let menu = MenuBuilder::new(app)
        .items(&[
            &app_menu,
            &file_menu,
            &edit_menu,
            &view_menu,
            &window_menu,
            &help_menu,
        ])
        .build()?;
    app.set_menu(menu)?;

    app.on_menu_event(move |app, event| {
        let id = event.id().0.as_str();
        let dest = match id {
            "nav-ingest" | "nav-ingest-new" => Some("ingest"),
            "nav-review" => Some("review"),
            "nav-publish" => Some("publish"),
            "nav-handoff" | "export-clipmap" => Some("handoff"),
            "nav-library" => Some("library"),
            _ => None,
        };
        if let Some(dest) = dest {
            if let Some(win) = app.get_webview_window("console") {
                let _ = win.show();
                let _ = win.set_focus();
                let _ = win.eval(format!(
                    "document.querySelector('nav button[data-v=\"{dest}\"]')?.click();"
                ));
                if id == "nav-ingest-new" {
                    // Add Footage… is a task, not just a destination.
                    // In the native shell, Cmd-O opens the same authorized
                    // directory panel as the visible Choose… button. A plain
                    // browser retains the typed-path fallback.
                    let _ = win.eval(
                        "setTimeout(() => {\
                           const choose = document.getElementById('i-choose');\
                           if (choose && getComputedStyle(choose).display !== 'none') choose.click();\
                           else document.getElementById('i-dir')?.focus();\
                         }, 60);",
                    );
                }
            }
        } else if id == "settings" {
            if let Err(error) =
                present_utility_window(app, "settings", None, None, None)
            {
                eprintln!("{APP_NAME} Settings failed to open: {error}");
            }
        } else if id == "refresh-ui" {
            let focused = ["settings", "help", "console"]
                .into_iter()
                .filter_map(|label| app.get_webview_window(label))
                .find(|window| window.is_focused().unwrap_or(false))
                .or_else(|| app.get_webview_window("console"));
            if let Some(win) = focused {
                let _ = win.eval("location.reload();");
            }
        } else if matches!(id, "zoom-in" | "zoom-out" | "actual-size") {
            if let Err(error) = apply_zoom(app, id, zoom_receipt.as_deref()) {
                eprintln!("{APP_NAME} native zoom failed: {error}");
            }
        } else if id == "help-guide" {
            if let Err(error) = present_utility_window(app, "help", None, None, None) {
                eprintln!("{APP_NAME} Help failed to open: {error}");
            }
        } else if id == "help-terms" {
            let _ = Command::new("open").arg(&help_doc).spawn();
        }
    });
    Ok(())
}

fn main() {
    let native_test_root = std::env::var_os(NATIVE_TEST_ROOT_ENV);
    let mut builder = tauri::Builder::default().plugin(tauri_plugin_dialog::init());
    if window_state_persistence_enabled(native_test_root.as_deref()) {
        builder = builder.plugin(tauri_plugin_window_state::Builder::default().build());
    }

    builder
        .invoke_handler(tauri::generate_handler![
            open_utility_window,
            close_utility_window
        ])
        .setup(|app| {
            app.manage(ServerChild(Mutex::new(None)));
            app.manage(ZoomLevel(Mutex::new(DEFAULT_ZOOM)));
            let start_result = (|| -> Result<(), Box<dyn std::error::Error>> {
                // Dev: repo tree + system python3 + seeded fixture DB.
                // Bundled: vendored CPython + pipeline source from Resources,
                // GPL ffmpeg sidecar injected via PATH (arms-length: exec'd,
                // never linked), DB in the per-user app-data dir.
                let (python, pipeline_dir, db, ffmpeg_dir, help_doc) = if cfg!(debug_assertions) {
                    let root = repo_root();
                    let db = root.join("data").join("shell-dev.db");
                    if !db.exists() {
                        return Err(format!(
                            "dev DB missing: {} — seed it with \
                             `cp tests/golden/fixtures/filmroom-jpo.db data/shell-dev.db`",
                            db.display()
                        )
                        .into());
                    }
                    let dev_python = if cfg!(windows) { "python" } else { "python3" };
                    (
                        PathBuf::from(dev_python),
                        root.join("pipeline"),
                        db,
                        None,
                        root.join("docs").join("terminology.md"),
                    )
                } else {
                    let python_rel = if cfg!(windows) {
                        "vendor/python-runtime/python.exe"
                    } else {
                        "vendor/python-runtime/bin/python3"
                    };
                    let ffmpeg_rel = if cfg!(windows) {
                        "vendor/ffmpeg-bin/ffmpeg.exe"
                    } else {
                        "vendor/ffmpeg-bin/ffmpeg"
                    };
                    let ffprobe_rel = if cfg!(windows) {
                        "vendor/ffmpeg-bin/ffprobe.exe"
                    } else {
                        "vendor/ffmpeg-bin/ffprobe"
                    };
                    let python = required_resource(
                        app,
                        "Python runtime executable",
                        python_rel,
                        RequiredResourceKind::File,
                    )?;
                    let pipeline_dir = required_resource(
                        app,
                        "pipeline",
                        "pipeline",
                        RequiredResourceKind::Directory,
                    )?;
                    let ffmpeg = required_resource(
                        app,
                        "FFmpeg executable",
                        ffmpeg_rel,
                        RequiredResourceKind::File,
                    )?;
                    let _ffprobe = required_resource(
                        app,
                        "FFprobe executable",
                        ffprobe_rel,
                        RequiredResourceKind::File,
                    )?;
                    let help_doc = required_resource(
                        app,
                        "operator terminology",
                        "docs/terminology.md",
                        RequiredResourceKind::File,
                    )?;
                    let ffmpeg_dir = ffmpeg
                        .parent()
                        .expect("bundled FFmpeg executable has a parent")
                        .to_path_buf();
                    let data_dir = release_data_dir(app)?;
                    std::fs::create_dir_all(&data_dir)?;
                    (
                        python,
                        pipeline_dir,
                        data_dir.join("filmroom.db"),
                        Some(ffmpeg_dir),
                        help_doc,
                    )
                };
                let port = available_loopback_port()?;
                let token = launch_token()?;
                let runtime_dir = db.parent().expect("db has parent").join("runtime");
                std::fs::create_dir_all(&runtime_dir)?;
                let ready_file = runtime_dir.join(format!("service-ready-{token}.txt"));
                let mut cmd = Command::new(&python);
                cmd.arg(pipeline_dir.join("serve.py"))
                    .arg("--port")
                    .arg(port.to_string())
                    .arg("--db")
                    .arg(&db)
                    .current_dir(&pipeline_dir)
                    .env("FILMROOM_READY_FILE", &ready_file)
                    .env("FILMROOM_READY_TOKEN", &token);
                if let Some(ffmpeg_dir) = ffmpeg_dir {
                    let inherited = std::env::var_os("PATH").unwrap_or_default();
                    let path_value = std::env::join_paths(
                        std::iter::once(ffmpeg_dir.clone())
                            .chain(std::env::split_paths(&inherited)),
                    )?;
                    cmd.env("PATH", path_value);
                    let app_data_root = db.parent().expect("db has parent");
                    let config_dir = app_data_root.join("config");
                    cmd.env("FILMROOM_APP_DATA_ROOT", app_data_root);
                    cmd.env("FILMROOM_DATA_DIR", app_data_root);
                    cmd.env("FILMROOM_CONFIG_DIR", &config_dir);
                    cmd.env("FILMROOM_PYTHON", &python);
                    cmd.env("FILMROOM_PROFILE", "release");
                    cmd.env("PYTHONDONTWRITEBYTECODE", "1");
                }
                let mut child = cmd.spawn().map_err(|e| {
                    format!("failed to start {APP_NAME} via {}: {e}", python.display())
                })?;
                if let Err(error) = wait_service_ready(
                    &mut child,
                    port,
                    &ready_file,
                    &token,
                    Duration::from_secs(20),
                ) {
                    let _ = child.kill();
                    let _ = child.wait();
                    let _ = std::fs::remove_file(&ready_file);
                    return Err(error);
                }
                let _ = std::fs::remove_file(&ready_file);
                *app.state::<ServerChild>().0.lock().unwrap() = Some(child);
                let url = format!("http://127.0.0.1:{port}/")
                    .parse()
                    .expect("loopback url");
                let window = WebviewWindowBuilder::new(app, "console", WebviewUrl::External(url))
                    .title(APP_NAME)
                    .inner_size(1440.0, 900.0)
                    .min_inner_size(MIN_WIDTH, MIN_HEIGHT)
                    .build()?;
                instrument_native_window(app, &window)?;
                build_menu(app, help_doc)?;
                Ok(())
            })();

            if let Err(error) = start_result {
                if let Some(mut child) = app.state::<ServerChild>().0.lock().unwrap().take() {
                    let _ = child.kill();
                    let _ = child.wait();
                }
                eprintln!("{APP_NAME} startup failed: {error}");
                if let Ok(data_dir) = diagnostic_data_dir(app) {
                    let _ = std::fs::create_dir_all(&data_dir);
                    let _ = std::fs::write(
                        data_dir.join("startup-error.txt"),
                        format!("{APP_NAME} startup failed\n\n{error}\n"),
                    );
                }
                WebviewWindowBuilder::new(
                    app,
                    "startup-error",
                    WebviewUrl::App("startup-error.html".into()),
                )
                .title(format!("{APP_NAME} — startup problem"))
                .inner_size(760.0, 560.0)
                .min_inner_size(680.0, 500.0)
                .build()?;
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("shell failed to start")
        .run(|app, event| {
            if let RunEvent::Exit = event {
                if let Some(state) = app.try_state::<ServerChild>() {
                    if let Some(mut child) = state.0.lock().unwrap().take() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn native_test_root_disables_window_state_persistence() {
        assert!(!window_state_persistence_enabled(Some(
            std::ffi::OsStr::new("/tmp/film-room-native-test-audit")
        )));
    }

    #[test]
    fn normal_launch_keeps_window_state_persistence() {
        assert!(window_state_persistence_enabled(None));
    }

    #[test]
    fn zoom_steps_reach_and_leave_two_hundred_percent_exactly() {
        let mut zoom = DEFAULT_ZOOM;
        for _ in 0..4 {
            zoom = adjacent_zoom(zoom, 1);
        }
        assert_eq!(zoom, 2.0);
        assert_eq!(adjacent_zoom(zoom, -1), 1.75);
    }

    #[test]
    fn zoom_steps_are_bounded() {
        assert_eq!(adjacent_zoom(ZOOM_LEVELS[0], -1), ZOOM_LEVELS[0]);
        assert_eq!(
            adjacent_zoom(*ZOOM_LEVELS.last().unwrap(), 1),
            *ZOOM_LEVELS.last().unwrap()
        );
    }

    #[test]
    fn required_resource_errors_name_component_and_expected_path() {
        let root = std::env::temp_dir().join(format!(
            "film-room-resource-diagnostic-{}",
            launch_token().expect("test launch token")
        ));
        std::fs::create_dir_all(&root).expect("test resource root");
        let relative = Path::new("vendor/python-runtime/bin/python3");
        let error = require_resource(
            &root,
            "Python runtime executable",
            relative,
            RequiredResourceKind::File,
        )
        .expect_err("missing resource must fail")
        .to_string();
        assert!(error.contains("Python runtime executable"));
        assert!(error.contains(&root.join(relative).display().to_string()));
        std::fs::remove_dir_all(&root).expect("remove scoped test resource root");
    }

    #[test]
    fn required_resource_distinguishes_files_and_directories() {
        let root = std::env::temp_dir().join(format!(
            "film-room-resource-diagnostic-{}",
            launch_token().expect("test launch token")
        ));
        let pipeline = root.join("pipeline");
        std::fs::create_dir_all(&pipeline).expect("test pipeline resource");
        assert_eq!(
            require_resource(
                &root,
                "pipeline",
                Path::new("pipeline"),
                RequiredResourceKind::Directory,
            )
            .expect("directory resource"),
            pipeline
        );
        assert!(require_resource(
            &root,
            "pipeline entry",
            Path::new("pipeline"),
            RequiredResourceKind::File,
        )
        .expect_err("directory must not satisfy file resource")
        .to_string()
        .contains("pipeline entry"));
        std::fs::remove_dir_all(&root).expect("remove scoped test resource root");
    }
}
