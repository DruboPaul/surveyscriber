use tauri::Manager;
use std::process::Command;
use std::fs::File;
use std::io::Write;

// Custom command to write files (bypasses JS plugin permission issues)
#[tauri::command]
fn write_file_bytes(path: String, contents: Vec<u8>) -> Result<String, String> {
  match File::create(&path) {
    Ok(mut file) => {
      match file.write_all(&contents) {
        Ok(_) => Ok(format!("File saved to: {}", path)),
        Err(e) => Err(format!("Failed to write file: {}", e))
      }
    },
    Err(e) => Err(format!("Failed to create file: {}", e))
  }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .plugin(tauri_plugin_dialog::init())
    .plugin(tauri_plugin_fs::init())
    .invoke_handler(tauri::generate_handler![write_file_bytes])
    .setup(|app| {
      // Spawn the backend sidecar process
      let resource_path = app.path().resource_dir()
        .expect("failed to get resource directory");
      
      #[cfg(target_os = "macos")]
      let backend_path = resource_path.join("binaries").join("surveyscriber-backend-aarch64-apple-darwin");
      
      #[cfg(target_os = "windows")]
      let backend_path = resource_path.join("binaries").join("surveyscriber-backend-x86_64-pc-windows-msvc.exe");
      
      #[cfg(all(not(target_os = "macos"), not(target_os = "windows")))]
      let backend_path = resource_path.join("binaries").join("surveyscriber-backend");
      
      if backend_path.exists() {
        println!("🚀 Starting backend from: {:?}", backend_path);
        match Command::new(&backend_path).spawn() {
          Ok(_) => println!("✅ Backend started successfully"),
          Err(e) => eprintln!("⚠️ Failed to start backend: {}", e),
        }
      } else {
        eprintln!("⚠️ Backend binary not found at {:?}", backend_path);
      }
      
      if cfg!(debug_assertions) {
        app.handle().plugin(
          tauri_plugin_log::Builder::default()
            .level(log::LevelFilter::Info)
            .build(),
        )?;
      }
      Ok(())
    })
    .run(tauri::generate_context!())
    .expect("error while running tauri application");
}
