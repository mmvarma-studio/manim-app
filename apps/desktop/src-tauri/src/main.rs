// Universal Animation Studio Desktop Shell (Tauri v2, Zero-AI, Offline-first)
// Launches bundled Python + Manim + FFmpeg sidecar on loopback with random per-session API key,
// validates dependencies, supports consent-only backup/recovery updates, and cleans up on exit.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs;
use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};

use rand::Rng;
use serde::Serialize;
use tauri::{Manager, State};

struct SidecarState {
    child: Mutex<Option<Child>>,
    port: u16,
    api_key: String,
    active_renders: Mutex<u32>,
}

#[derive(Serialize)]
struct DependencyReport {
    ok: bool,
    python_found: bool,
    ffmpeg_found: bool,
    renderer_found: bool,
    latex_optional_found: bool,
    data_dir: String,
    notes: Vec<String>,
}

fn app_data_root() -> PathBuf {
    let base = std::env::var_os("APPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."));
    let root = base.join("UniversalAnimationStudio");
    let _ = fs::create_dir_all(root.join("projects"));
    let _ = fs::create_dir_all(root.join("media"));
    let _ = fs::create_dir_all(root.join("backups"));
    let _ = fs::create_dir_all(root.join("plugins"));
    let _ = fs::create_dir_all(root.join("logs"));
    root
}

fn resolve_runtime_dir(app: &tauri::AppHandle) -> PathBuf {
    app.path()
        .resource_dir()
        .unwrap_or_else(|_| PathBuf::from("."))
        .join("runtime")
}

fn random_key() -> String {
    let mut rng = rand::thread_rng();
    (0..32)
        .map(|_| format!("{:x}", rng.gen_range(0..16)))
        .collect()
}

#[tauri::command]
fn get_sidecar_info(state: State<'_, SidecarState>) -> serde_json::Value {
    serde_json::json!({
        "baseUrl": format!("http://127.0.0.1:{}", state.port),
        "apiKey": state.api_key,
        "offlineMode": true,
        "policy": "strict_no_ai"
    })
}

#[tauri::command]
fn check_dependencies(app: tauri::AppHandle) -> DependencyReport {
    let rt = resolve_runtime_dir(&app);
    let py = rt.join("python").join("python.exe").is_file()
        || which_exists("python");
    let ff = rt.join("ffmpeg").join("ffmpeg.exe").is_file()
        || which_exists("ffmpeg");
    let renderer = rt.join("renderer").join("app").join("main.py").is_file();
    let latex = which_exists("pdflatex") && which_exists("dvisvgm");

    let mut notes = Vec::new();
    if !latex {
        notes.push("Optional LaTeX pack not installed — using bundled Unicode/Noto Sans Telugu fallback.".to_string());
    }
    if !py {
        notes.push("Bundled Python runtime missing — run installer Repair.".to_string());
    }
    if !ff {
        notes.push("Bundled FFmpeg binary missing — run installer Repair.".to_string());
    }

    DependencyReport {
        ok: py && ff,
        python_found: py,
        ffmpeg_found: ff,
        renderer_found: renderer,
        latex_optional_found: latex,
        data_dir: app_data_root().to_string_lossy().to_string(),
        notes,
    }
}

#[tauri::command]
fn backup_before_update(state: State<'_, SidecarState>) -> Result<String, String> {
    let active = *state.active_renders.lock().unwrap();
    if active > 0 {
        return Err("Cannot update while active rendering is in progress.".to_string());
    }
    let root = app_data_root();
    let stamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let backup_dir = root.join("backups").join(format!("pre_update_{}", stamp));
    fs::create_dir_all(&backup_dir).map_err(|e| e.to_string())?;
    let db_src = root.join("local.db");
    if db_src.is_file() {
        fs::copy(&db_src, backup_dir.join("local.db")).map_err(|e| e.to_string())?;
    }
    Ok(backup_dir.to_string_lossy().to_string())
}

fn which_exists(cmd: &str) -> bool {
    Command::new("where")
        .arg(cmd)
        .output()
        .map(|o| o.status.success())
        .unwrap_or(false)
}

fn spawn_local_sidecar(app: &tauri::AppHandle, port: u16, api_key: &str) -> Option<Child> {
    let rt = resolve_runtime_dir(app);
    let py_exe = rt.join("python").join("python.exe");
    let renderer_dir = rt.join("renderer");
    if !py_exe.is_file() || !renderer_dir.is_dir() {
        return None;
    }
    Command::new(py_exe)
        .args([
            "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1",
            "--port", &port.to_string(),
        ])
        .current_dir(renderer_dir)
        .env("RENDERER_API_KEY", api_key)
        .env("ALLOW_CUSTOM_PYTHON", "true")
        .spawn()
        .ok()
}

fn main() {
    let port: u16 = 18765;
    let api_key = random_key();

    tauri::Builder::default()
        .manage(SidecarState {
            child: Mutex::new(None),
            port,
            api_key: api_key.clone(),
            active_renders: Mutex::new(0),
        })
        .setup(move |app| {
            let _ = app_data_root();
            if let Some(child) = spawn_local_sidecar(app.handle(), port, &api_key) {
                let state = app.state::<SidecarState>();
                *state.child.lock().unwrap() = Some(child);
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            get_sidecar_info,
            check_dependencies,
            backup_before_update
        ])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { .. } = event {
                let state = window.state::<SidecarState>();
                if let Some(mut child) = state.child.lock().unwrap().take() {
                    let _ = child.kill();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running Universal Animation Studio");
}
