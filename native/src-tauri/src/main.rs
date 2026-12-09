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

// Host-visible VID/PID and device class groups only. No serials, paths,
// control transfers, opening devices, or inferred device/lock state.
#[tauri::command]
async fn usb_inventory(authorized: bool) -> Result<Vec<(u16, u16, u8, u32)>, &'static str> {
    if !authorized { return Err("authorization_required"); }
    tauri::async_runtime::spawn_blocking(|| {
        use nusb::MaybeFuture;
        let devices = nusb::list_devices().wait().map_err(|_| "unavailable")?;
        let mut groups = std::collections::BTreeMap::new();
        for (i, device) in devices.enumerate() {
            if i >= 4096 { return Err("inventory_limit"); }
            let count = groups.entry((device.vendor_id(), device.product_id(), device.class())).or_insert(0u32);
            *count += 1;
        }
        Ok(groups.into_iter().map(|((vid, pid, class), count)| (vid, pid, class, count)).collect())
    }).await.map_err(|_| "unavailable")?
}

// Cached active-configuration interface summaries. No device opens or strings.
#[tauri::command]
async fn usb_interface_inventory(authorized: bool) -> Result<Vec<(u16, u16, u8, u8, u8, u32)>, &'static str> {
    if !authorized { return Err("authorization_required"); }
    tauri::async_runtime::spawn_blocking(|| {
        use nusb::MaybeFuture;
        let devices = nusb::list_devices().wait().map_err(|_| "unavailable")?;
        let mut groups = std::collections::BTreeMap::new();
        let mut total = 0usize;
        for (i, device) in devices.enumerate() {
            if i >= 4096 { return Err("inventory_limit"); }
            for interface in device.interfaces() {
                total += 1;
                if total > 16384 { return Err("inventory_limit"); }
                *groups.entry((device.vendor_id(), device.product_id(), interface.class(), interface.subclass(), interface.protocol())).or_insert(0u32) += 1;
            }
        }
        Ok(groups.into_iter().map(|((vid, pid, class, sub, protocol), count)| (vid, pid, class, sub, protocol, count)).collect())
    }).await.map_err(|_| "unavailable")?
}

// Fixed read-only service entry point. The renderer cannot supply commands,
// arguments, executable paths, or device identifiers.
const SERVICE_BOOTSTRAP: &str = r#"import sys, types, threading, os
module = types.ModuleType('moobee_android_health')
exec(compile(sys.argv[1], 'moobee_android_health.py', 'exec'), module.__dict__)
sys.modules[module.__name__] = module
cancel = threading.Event()
def watch():
    os.read(0, 1)
    cancel.set()
threading.Thread(target=watch, daemon=True).start()
original_run = module.run
def guarded_run(*args):
    if cancel.is_set():
        raise ValueError('cancelled')
    result = original_run(*args)
    if cancel.is_set():
        raise ValueError('cancelled')
    return result
module.run = guarded_run
source = sys.argv[2]
sys.argv = ['android_service.py', '--authorized-unlocked']
try:
    exec(compile(source, 'android_service.py', 'exec'), {'__name__': '__main__'})
except SystemExit as error:
    if error.code != 1:
        raise
"#;
use std::sync::{Arc, Mutex, atomic::{AtomicBool, Ordering}};
use std::io::{Read, Write};
use std::time::{Duration, Instant};
use std::process::{Command, Stdio};
#[cfg(feature = "bundled-worker")]
static PACKAGED_WORKER: std::sync::OnceLock<std::path::PathBuf> = std::sync::OnceLock::new();
static SERVICE_JOB: Mutex<Option<(String, Arc<AtomicBool>)>> = Mutex::new(None);
struct ServiceGuard;
impl Drop for ServiceGuard {
    fn drop(&mut self) { if let Ok(mut slot) = SERVICE_JOB.lock() { *slot = None; } }
}
fn valid_job(id: &str) -> bool {
    id.len() == 36 && id.bytes().all(|c| c.is_ascii_hexdigit() || c == b'-')
}
#[tauri::command]
fn cancel_android_service(job_id: String) -> Result<bool, &'static str> {
    if !valid_job(&job_id) { return Err("invalid_job"); }
    let slot = SERVICE_JOB.lock().map_err(|_| "service_unavailable")?;
    if let Some((id, flag)) = slot.as_ref() {
        if id == &job_id { flag.store(true, Ordering::Release); return Ok(true); }
    }
    Ok(false)
}
#[tauri::command]
async fn android_service(authorized: bool, job_id: String) -> Result<String, &'static str> {
    if !authorized { return Err("authorization_required"); }
    if !valid_job(&job_id) { return Err("invalid_job"); }
    let cancelled = Arc::new(AtomicBool::new(false));
    {
        let mut slot = SERVICE_JOB.lock().map_err(|_| "service_unavailable")?;
        if slot.is_some() { return Err("busy"); }
        *slot = Some((job_id, Arc::clone(&cancelled)));
    }
    let guard = ServiceGuard;
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = guard;
        if cancelled.load(Ordering::Acquire) { return Err("cancelled"); }
        let cmd = service_command()?;
        run_worker(cmd, cancelled, Duration::from_secs(120), Duration::from_secs(12))
    }).await.map_err(|_| "service_unavailable")?
}

// Packaged builds never consult an environment-supplied Python executable.
fn service_command() -> Result<Command, &'static str> {
    #[cfg(feature = "bundled-worker")]
    {
        let path = PACKAGED_WORKER.get().ok_or("packaged_worker_unavailable")?;
        if !path.is_absolute() || !path.is_file() { return Err("packaged_worker_unavailable"); }
        let mut cmd = Command::new(path);
        cmd.arg("--authorized-unlocked");
        return Ok(cmd);
    }
    #[cfg(not(feature = "bundled-worker"))]
    {
        let executable = std::env::var_os("MOOBEE_PYTHON").ok_or("use_primary_launcher")?;
        let executable = std::path::PathBuf::from(executable);
        if !executable.is_absolute() || !executable.is_file() { return Err("python_unavailable"); }
        let mut cmd = Command::new(executable);
        cmd.args(["-I", "-c", SERVICE_BOOTSTRAP,
            include_str!("../../../moobee_android_health.py"),
            include_str!("../../../android_service.py")]);
        Ok(cmd)
    }
}

// Private process runner: only the fixed service command reaches this in production.
fn run_worker(mut cmd: Command, cancelled: Arc<AtomicBool>, deadline: Duration, grace: Duration) -> Result<String, &'static str> {
    if cancelled.load(Ordering::Acquire) { return Err("cancelled"); }
    cmd.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x08000000);
    }
    let mut child = cmd.spawn().map_err(|_| "service_unavailable")?;
    let mut input = child.stdin.take();
    let stdout = child.stdout.take().expect("piped stdout");
    let reader = std::thread::spawn(move || {
        let mut bytes = Vec::new();
        stdout.take(1_048_577).read_to_end(&mut bytes).map(|_| bytes)
    });
    let start = Instant::now();
    let mut stopping: Option<(Instant, &'static str)> = None;
    let exit_status = loop {
        if stopping.is_none() {
            let reason = if cancelled.load(Ordering::Acquire) { Some("cancelled") }
                else if start.elapsed() >= deadline { Some("service_timeout") } else { None };
            if let Some(reason) = reason {
                if let Some(mut pipe) = input.take() { let _ = pipe.write_all(b"x"); }
                stopping = Some((Instant::now(), reason));
            }
        }
        match child.try_wait() {
            Ok(Some(status)) => break Some(status),
            Ok(None) => {},
            Err(_) => { let _ = child.kill(); let _ = child.wait(); return Err("service_unavailable"); }
        }
        if let Some((since, _)) = stopping {
            if since.elapsed() >= grace {
                let _ = child.kill(); let _ = child.wait(); break None;
            }
        }
        std::thread::sleep(Duration::from_millis(50));
    };
    drop(input);
    if let Some((_, reason)) = stopping { return Err(reason); }
    if cancelled.load(Ordering::Acquire) { return Err("cancelled"); }
    if !exit_status.is_some_and(|status| status.success()) { return Err("worker_failed"); }
    // A child exit does not guarantee EOF if a descendant retained the pipe.
    // Keep the caller bounded even in that case; no waiting on a stuck reader.
    let drain_start = Instant::now();
    while !reader.is_finished() {
        if cancelled.load(Ordering::Acquire) { return Err("cancelled"); }
        if start.elapsed() >= deadline || drain_start.elapsed() >= grace { return Err("service_timeout"); }
        std::thread::sleep(Duration::from_millis(20));
    }
    let output = reader.join().map_err(|_| "service_unavailable")?.map_err(|_| "service_unavailable")?;
    if output.is_empty() || output.len() > 1_048_576 { return Err("invalid_result"); }
    String::from_utf8(output).map_err(|_| "invalid_result")
}

fn main() {
    let builder = tauri::Builder::default();
    #[cfg(feature = "bundled-worker")]
    let builder = builder.setup(|app| {
        use tauri::Manager;
        let name = if cfg!(windows) { "moobee-worker.exe" } else { "moobee-worker" };
        let path = app.path().resource_dir()?.join("runtime").join("worker").join(name);
        let _ = PACKAGED_WORKER.set(path);
        Ok(())
    });
    builder.invoke_handler(tauri::generate_handler![host_platform, usb_count, usb_inventory, usb_interface_inventory, android_service, cancel_android_service])
        .run(tauri::generate_context!())
        .expect("desktop runtime failed");
}

#[cfg(test)]
mod tests {
    // CI installs Python explicitly. These are synthetic local workers, no ADB.
    fn fixture(code: &str) -> std::process::Command {
        let mut cmd = std::process::Command::new(if cfg!(windows) { "python" } else { "python3" });
        cmd.args(["-I", "-c", code]);
        cmd
    }
    #[test]
    fn synthetic_worker_success_and_failure() {
        use super::*;
        let run = |code| run_worker(fixture(code), Arc::new(AtomicBool::new(false)), Duration::from_secs(10), Duration::from_secs(1));
        assert_eq!(run("print('ok')").unwrap().trim(), "ok");
        assert_eq!(run("raise SystemExit(7)"), Err("worker_failed"));
        assert_eq!(run("pass"), Err("invalid_result"));
        assert!(matches!(run("import sys; sys.stdout.write('x' * 1048577)"), Err("invalid_result") | Err("worker_failed")));
    }
    #[test]
    fn synthetic_worker_cancel_and_timeout() {
        use super::*;
        let flag = Arc::new(AtomicBool::new(false));
        let signal = Arc::clone(&flag);
        let sender = std::thread::spawn(move || { std::thread::sleep(Duration::from_millis(150)); signal.store(true, Ordering::Release); });
        let start = Instant::now();
        let result = run_worker(fixture("import sys; sys.stdin.buffer.read(1)"), flag, Duration::from_secs(10), Duration::from_secs(2));
        sender.join().unwrap();
        assert_eq!(result, Err("cancelled"));
        assert!(start.elapsed() < Duration::from_secs(8));
        assert_eq!(run_worker(fixture("import time; time.sleep(30)"), Arc::new(AtomicBool::new(false)), Duration::from_millis(150), Duration::from_millis(150)), Err("service_timeout"));
    }

    #[test]
    fn unauthorized_service_is_rejected() {
        assert_eq!(tauri::async_runtime::block_on(super::android_service(false, String::new())), Err("authorization_required"));
    }

    #[test]
    fn unauthorized_scan_is_rejected() {
        assert_eq!(tauri::async_runtime::block_on(super::usb_count(false)), Err("authorization_required"));
    }

    #[test]
    fn unauthorized_inventory_is_rejected() {
        assert_eq!(tauri::async_runtime::block_on(super::usb_interface_inventory(false)), Err("authorization_required"));
        assert_eq!(tauri::async_runtime::block_on(super::usb_inventory(false)), Err("authorization_required"));
    }

    #[test]
    fn native_inventory_groups_are_bounded_and_unique() {
        let rows = tauri::async_runtime::block_on(super::usb_inventory(true)).expect("host USB inventory unavailable");
        let mut previous = None;
        let mut total = 0u32;
        for (vid, pid, class, count) in rows {
            let key = (vid, pid, class);
            assert!(previous.map_or(true, |p| p < key));
            assert!(count > 0);
            total += count;
            previous = Some(key);
        }
        assert!(total <= 4096);
    }

    #[test]
    fn native_interface_inventory_is_bounded_and_unique() {
        let rows = tauri::async_runtime::block_on(super::usb_interface_inventory(true)).expect("host interface inventory unavailable");
        let mut previous = None;
        let mut total = 0u32;
        for (vid, pid, class, sub, protocol, count) in rows {
            let key = (vid, pid, class, sub, protocol);
            assert!(previous.map_or(true, |p| p < key));
            assert!(count > 0);
            total += count;
            previous = Some(key);
        }
        assert!(total <= 16384);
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
