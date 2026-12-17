//! Live terminal dashboard over the plan-coder harness state dir.
//!
//! Usage: plan-coder-dashboard [STATE_DIR]
//! The state dir can also come from the PLAN_CODER_STATE_DIR environment
//! variable. With neither, it defaults to the conventional state dir under
//! the user's home (~/workspace/goals/token-plan-coding-manager-setup/
//! hidden_files); pass the path explicitly when your deployment differs
//! (deployment values live in config/deployment.local.json, not here).
//!
//! Read-only: the program never writes anywhere. It polls the state files'
//! mtimes every 250 ms and redraws when the signature changes. Press q to
//! quit.

use std::io;
use std::path::PathBuf;
use std::time::Duration;

use crossterm::event::{self, Event, KeyCode, KeyEventKind, KeyModifiers};
use plan_coder_dashboard::{draw, load_snapshot, state_signature};

fn state_dir() -> PathBuf {
    if let Some(arg) = std::env::args().nth(1) {
        return PathBuf::from(arg);
    }
    if let Ok(env) = std::env::var("PLAN_CODER_STATE_DIR") {
        if !env.is_empty() {
            return PathBuf::from(env);
        }
    }
    let home = std::env::var("HOME").unwrap_or_default();
    PathBuf::from(home)
        .join("workspace/goals/token-plan-coding-manager-setup/hidden_files")
}

fn main() -> io::Result<()> {
    let dir = state_dir();
    let mut snapshot = load_snapshot(&dir);
    let mut signature = state_signature(&dir);

    let mut terminal = ratatui::init();
    let result = run(&mut terminal, &dir, &mut snapshot, &mut signature);
    ratatui::restore();
    result
}

fn run(
    terminal: &mut ratatui::DefaultTerminal,
    dir: &std::path::Path,
    snapshot: &mut plan_coder_dashboard::Snapshot,
    signature: &mut Vec<(u64, u64)>,
) -> io::Result<()> {
    loop {
        terminal.draw(|frame| draw(frame, snapshot))?;
        // Poll for input up to 250 ms; that timeout is also the refresh
        // cadence for state-file change detection.
        if event::poll(Duration::from_millis(250))? {
            match event::read()? {
                Event::Key(key) if key.kind == KeyEventKind::Press => {
                    if key.code == KeyCode::Char('q')
                        || (key.code == KeyCode::Char('c')
                            && key.modifiers.contains(KeyModifiers::CONTROL))
                    {
                        return Ok(());
                    }
                }
                Event::Resize(_, _) => {}
                _ => {}
            }
        }
        let new_signature = state_signature(dir);
        if new_signature != *signature {
            *signature = new_signature;
            *snapshot = load_snapshot(dir);
        }
    }
}
