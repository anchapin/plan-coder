//! Measurement helper for the dashboard PR (not part of the TUI):
//!
//!   cargo run --example measure -- <state-dir>
//!
//! Prints, on this machine:
//! - startup: wall time to load the state dir and render the first frame
//!   into ratatui's TestBackend (headless; labeled as such, a real terminal
//!   adds its own draw time),
//! - memory: this process's peak RSS after load plus first frame,
//! - refresh latency: time from a state file changing on disk to the
//!   change being detected by the mtime signature poll, reloaded, and
//!   redrawn into the TestBackend. The example polls at 5 ms so the number
//!   reflects load plus render; the TUI binary polls at 250 ms, which adds
//!   up to 250 ms of detection wait in real use.

use std::io::Read;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use plan_coder_dashboard::{draw, load_snapshot, state_signature};
use ratatui::backend::TestBackend;
use ratatui::Terminal;

fn peak_rss_kb() -> Option<u64> {
    let mut text = String::new();
    std::fs::File::open("/proc/self/status")
        .ok()?
        .read_to_string(&mut text)
        .ok()?;
    text.lines()
        .find(|l| l.starts_with("VmHWM:"))
        .and_then(|l| l.split_whitespace().nth(1))
        .and_then(|n| n.parse().ok())
}

fn render_once(dir: &Path) -> Duration {
    let start = Instant::now();
    let snap = load_snapshot(dir);
    let backend = TestBackend::new(80, 24);
    let mut terminal = Terminal::new(backend).unwrap();
    terminal.draw(|frame| draw(frame, &snap)).unwrap();
    start.elapsed()
}

fn main() {
    let dir = std::env::args()
        .nth(1)
        .map(PathBuf::from)
        .expect("usage: measure <state-dir>");

    // Startup: median of 5 load plus first-frame renders.
    let mut times: Vec<Duration> = (0..5).map(|_| render_once(&dir)).collect();
    times.sort();
    let startup = times[times.len() / 2];
    println!("startup_load_plus_first_frame_ms={:.1}", startup.as_secs_f64() * 1000.0);
    if let Some(kb) = peak_rss_kb() {
        println!("peak_rss_mb={:.1}", kb as f64 / 1024.0);
    }

    // Refresh latency against a scratch copy so the real state dir is
    // never written to.
    let scratch = std::env::temp_dir().join(format!("dash-measure-{}", std::process::id()));
    std::fs::create_dir_all(&scratch).unwrap();
    for name in plan_coder_dashboard::STATE_FILES {
        let src = dir.join(name);
        if src.exists() {
            std::fs::copy(&src, scratch.join(name)).unwrap();
        }
    }
    let before = state_signature(&scratch);
    let start = Instant::now();
    // Change a state file the way the harness does: new content, new mtime.
    let workers = scratch.join("workers.json");
    let mut content = std::fs::read_to_string(&workers).unwrap_or_else(|_| "{}".to_string());
    content.push('\n');
    std::fs::write(&workers, content).unwrap();
    let latency = loop {
        if state_signature(&scratch) != before {
            let snap = load_snapshot(&scratch);
            let backend = TestBackend::new(80, 24);
            let mut terminal = Terminal::new(backend).unwrap();
            terminal.draw(|frame| draw(frame, &snap)).unwrap();
            break start.elapsed();
        }
        if start.elapsed() > Duration::from_secs(10) {
            panic!("state change was not detected within 10s");
        }
        std::thread::sleep(Duration::from_millis(5));
    };
    println!(
        "refresh_detect_reload_redraw_ms={:.1} (5 ms poll; the TUI polls at 250 ms)",
        latency.as_secs_f64() * 1000.0
    );
    std::fs::remove_dir_all(&scratch).ok();
}
