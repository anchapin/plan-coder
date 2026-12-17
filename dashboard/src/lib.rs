//! Aggregation layer for the plan-coder live terminal dashboard.
//!
//! Read-only: this module only reads the harness state dir
//! (workers.json, shepherd.json, worker_ledger.jsonl, shepherd_ledger.jsonl)
//! and reduces it to a `Snapshot` of the three dashboard panels. The facts
//! mirror bin/dashboard.py and bin/flightdeck.py:
//!
//! - Workers in flight: workers.json entries whose status is "working" or
//!   "collecting" (dashboard.py's IN_FLIGHT_STATUSES). workers.json is a
//!   top-level object keyed by worker slot; a nested "workers" object or a
//!   top-level array is also accepted, matching dashboard.py's fallbacks.
//! - PR funnel: shepherd.json tracked_prs (open tracked), needs_alex
//!   (flagged for Alex), seen_merged (merged total). Held-coverage is not a
//!   shepherd.json field: it is derived from shepherd_ledger.jsonl, where a
//!   tracked PR counts as held when its most recent ledger row's outcome
//!   starts with "held:" (the shepherd's codecov/patch hold rows).
//!   Merged in the last 7 days is counted from shepherd_ledger.jsonl rows
//!   with action merged or merged_by_shepherd, windowed on the newest
//!   shepherd-ledger timestamp.
//! - Token burn: worker_ledger.jsonl tokens_out summed over three windows
//!   anchored on the newest worker-ledger timestamp: trailing 2 hours (the
//!   supervisor cycle approximation dashboard.py labels as such), the
//!   anchor's UTC calendar day, and trailing 7 days.

use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

use serde_json::Value;

pub const STATE_FILES: [&str; 4] = [
    "workers.json",
    "shepherd.json",
    "worker_ledger.jsonl",
    "shepherd_ledger.jsonl",
];

/// Statuses that mean a worker run is still in flight (bin/dashboard.py).
pub const IN_FLIGHT_STATUSES: [&str; 2] = ["working", "collecting"];

#[derive(Debug, Clone, PartialEq)]
pub struct WorkerRow {
    pub repo: String,
    pub issue: Option<i64>,
    pub status: String,
    pub branch: String,
}

#[derive(Debug, Clone, Default, PartialEq)]
pub struct Funnel {
    pub open_tracked: usize,
    pub needs_alex: usize,
    pub held_coverage: usize,
    pub merged_total: usize,
    pub merged_last_7d: usize,
}

#[derive(Debug, Clone, Default, PartialEq)]
pub struct Burn {
    pub out_last_2h: i64,
    pub out_today: i64,
    pub out_last_7d: i64,
    pub runs_last_7d: usize,
    /// Newest worker-ledger timestamp (epoch seconds), the window anchor.
    pub anchor: Option<i64>,
}

#[derive(Debug, Clone, Default, PartialEq)]
pub struct Snapshot {
    pub workers: Vec<WorkerRow>,
    pub funnel: Funnel,
    pub burn: Burn,
}

fn read_json(path: &Path) -> Option<Value> {
    let text = fs::read_to_string(path).ok()?;
    serde_json::from_str(&text).ok()
}

fn read_jsonl(path: &Path) -> Vec<Value> {
    let Ok(text) = fs::read_to_string(path) else {
        return Vec::new();
    };
    text.lines()
        .filter(|l| !l.trim().is_empty())
        .filter_map(|l| serde_json::from_str(l).ok())
        .collect()
}

/// Extract PR URL strings from a shepherd.json list whose entries are either
/// plain URL strings or objects carrying pr_url / url.
fn pr_urls(value: Option<&Value>) -> Vec<String> {
    let Some(Value::Array(items)) = value else {
        return Vec::new();
    };
    items
        .iter()
        .filter_map(|item| match item {
            Value::String(s) => Some(s.clone()),
            Value::Object(map) => map
                .get("pr_url")
                .or_else(|| map.get("url"))
                .and_then(|v| v.as_str())
                .map(str::to_string),
            _ => None,
        })
        .collect()
}

fn worker_entries(raw: &Value) -> Vec<&Value> {
    match raw {
        Value::Object(map) => {
            if let Some(inner) = map.get("workers") {
                return worker_entries(inner);
            }
            map.values()
                .filter(|v| v.is_object() && v.get("status").is_some())
                .collect()
        }
        Value::Array(items) => items.iter().filter(|v| v.is_object()).collect(),
        _ => Vec::new(),
    }
}

/// Parse an ISO-8601 timestamp ("YYYY-MM-DDTHH:MM:SS[.fff][Z|+HH:MM]") to
/// epoch seconds. Returns None on anything it cannot parse.
pub fn parse_ts(text: &str) -> Option<i64> {
    let bytes = text.as_bytes();
    if bytes.len() < 19 {
        return None;
    }
    let num = |from: usize, len: usize| -> Option<i64> {
        text.get(from..from + len)?.parse().ok()
    };
    let (year, month, day) = (num(0, 4)?, num(5, 2)?, num(8, 2)?);
    let (hour, min, sec) = (num(11, 2)?, num(14, 2)?, num(17, 2)?);
    let mut offset: i64 = 0;
    let rest = &text[19.min(text.len())..];
    let rest = rest.trim_start_matches(|c: char| c == '.' || c.is_ascii_digit());
    if let Some(stripped) = rest.strip_prefix('+') {
        let oh: i64 = stripped.get(0..2)?.parse().ok()?;
        let om: i64 = stripped.get(3..5)?.parse().ok()?;
        offset = oh * 3600 + om * 60;
    } else if let Some(stripped) = rest.strip_prefix('-') {
        let oh: i64 = stripped.get(0..2)?.parse().ok()?;
        let om: i64 = stripped.get(3..5)?.parse().ok()?;
        offset = -(oh * 3600 + om * 60);
    }
    // Days from civil (Howard Hinnant's algorithm).
    let y = if month <= 2 { year - 1 } else { year };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let mp = (month + 9) % 12;
    let doy = (153 * mp + 2) / 5 + day - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    let days = era * 146097 + doe - 719468;
    Some(days * 86400 + hour * 3600 + min * 60 + sec - offset)
}

fn ts_of(row: &Value) -> Option<i64> {
    row.get("ts").and_then(|v| v.as_str()).and_then(parse_ts)
}

/// Load and aggregate the full snapshot from a state dir. Missing or
/// unreadable files degrade to empty panels rather than an error, so the
/// dashboard still renders against a partially populated state dir.
pub fn load_snapshot(state_dir: &Path) -> Snapshot {
    let mut snap = Snapshot::default();

    // Panel 1: workers in flight.
    if let Some(raw) = read_json(&state_dir.join("workers.json")) {
        for entry in worker_entries(&raw) {
            let status = entry
                .get("status")
                .and_then(|v| v.as_str())
                .unwrap_or("unknown")
                .to_string();
            if !IN_FLIGHT_STATUSES.contains(&status.as_str()) {
                continue;
            }
            snap.workers.push(WorkerRow {
                repo: entry
                    .get("repo")
                    .and_then(|v| v.as_str())
                    .unwrap_or("(no repo)")
                    .to_string(),
                issue: entry.get("issue").and_then(|v| v.as_i64()),
                status,
                branch: entry
                    .get("branch")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string(),
            });
        }
        snap.workers
            .sort_by(|a, b| (&a.repo, a.issue).cmp(&(&b.repo, b.issue)));
    }

    // Panel 2: PR funnel.
    let shepherd = read_json(&state_dir.join("shepherd.json"));
    let tracked = pr_urls(shepherd.as_ref().and_then(|s| s.get("tracked_prs")));
    let needs_alex = pr_urls(shepherd.as_ref().and_then(|s| s.get("needs_alex")));
    let seen_merged = pr_urls(shepherd.as_ref().and_then(|s| s.get("seen_merged")));
    snap.funnel.open_tracked = tracked.len();
    snap.funnel.needs_alex = needs_alex.len();
    snap.funnel.merged_total = seen_merged.len();

    let shepherd_rows = read_jsonl(&state_dir.join("shepherd_ledger.jsonl"));
    // Held-coverage: the most recent ledger row per tracked PR decides.
    let mut latest_outcome: BTreeMap<String, String> = BTreeMap::new();
    for row in &shepherd_rows {
        if let (Some(url), Some(outcome)) = (
            row.get("pr_url").and_then(|v| v.as_str()),
            row.get("outcome").and_then(|v| v.as_str()),
        ) {
            latest_outcome.insert(url.to_string(), outcome.to_string());
        }
    }
    snap.funnel.held_coverage = tracked
        .iter()
        .filter(|url| {
            latest_outcome
                .get(*url)
                .map(|o| o.starts_with("held:"))
                .unwrap_or(false)
        })
        .count();
    // Merged in the last 7 days, anchored on the newest shepherd-ledger ts.
    if let Some(anchor) = shepherd_rows.iter().filter_map(ts_of).max() {
        let mut merged_prs = std::collections::BTreeSet::new();
        for row in &shepherd_rows {
            let action = row.get("action").and_then(|v| v.as_str()).unwrap_or("");
            if action != "merged" && action != "merged_by_shepherd" {
                continue;
            }
            if let (Some(ts), Some(url)) = (
                ts_of(row),
                row.get("pr_url").and_then(|v| v.as_str()),
            ) {
                if ts >= anchor - 7 * 86400 {
                    merged_prs.insert(url.to_string());
                }
            }
        }
        snap.funnel.merged_last_7d = merged_prs.len();
    }

    // Panel 3: token burn from the worker ledger.
    let worker_rows = read_jsonl(&state_dir.join("worker_ledger.jsonl"));
    if let Some(anchor) = worker_rows.iter().filter_map(ts_of).max() {
        snap.burn.anchor = Some(anchor);
        let anchor_day = anchor.div_euclid(86400);
        for row in &worker_rows {
            let Some(ts) = ts_of(row) else { continue };
            let out = row.get("tokens_out").and_then(|v| v.as_i64()).unwrap_or(0);
            if ts >= anchor - 2 * 3600 {
                snap.burn.out_last_2h += out;
            }
            if ts.div_euclid(86400) == anchor_day {
                snap.burn.out_today += out;
            }
            if ts >= anchor - 7 * 86400 {
                snap.burn.out_last_7d += out;
                snap.burn.runs_last_7d += 1;
            }
        }
    }

    snap
}

/// A cheap change signature over the state files: (mtime, len) per file.
pub fn state_signature(state_dir: &Path) -> Vec<(u64, u64)> {
    STATE_FILES
        .iter()
        .map(|name| {
            let path: PathBuf = state_dir.join(name);
            match fs::metadata(&path) {
                Ok(meta) => {
                    let mtime = meta
                        .modified()
                        .ok()
                        .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
                        .map(|d| d.as_nanos() as u64)
                        .unwrap_or(0);
                    (mtime, meta.len())
                }
                Err(_) => (0, 0),
            }
        })
        .collect()
}

/// Format an integer with thousands separators.
pub fn fmt_num(n: i64) -> String {
    let sign = if n < 0 { "-" } else { "" };
    let digits = n.unsigned_abs().to_string();
    let mut out = String::new();
    for (i, ch) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i) % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    format!("{sign}{out}")
}

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------

use ratatui::layout::{Constraint, Direction, Layout};
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, Borders, Paragraph};
use ratatui::Frame;

fn header(text: &str) -> Line<'static> {
    Line::from(Span::styled(
        text.to_string(),
        Style::default()
            .fg(Color::Cyan)
            .add_modifier(Modifier::BOLD),
    ))
}

pub fn worker_lines(snap: &Snapshot) -> Vec<Line<'static>> {
    let mut lines = vec![header(&format!(
        "Workers in flight: {}",
        snap.workers.len()
    ))];
    if snap.workers.is_empty() {
        lines.push(Line::from("  (none)"));
    }
    for w in &snap.workers {
        let issue = w
            .issue
            .map(|n| format!("#{n}"))
            .unwrap_or_else(|| "#?".to_string());
        lines.push(Line::from(format!(
            "  {} {} [{}] {}",
            w.repo, issue, w.status, w.branch
        )));
    }
    lines
}

pub fn funnel_lines(snap: &Snapshot) -> Vec<Line<'static>> {
    let f = &snap.funnel;
    vec![
        header("PR funnel"),
        Line::from(format!("  Open tracked:    {}", fmt_num(f.open_tracked as i64))),
        Line::from(format!("  NEEDS ALEX:      {}", fmt_num(f.needs_alex as i64))),
        Line::from(format!("  Held-coverage:   {}", fmt_num(f.held_coverage as i64))),
        Line::from(format!("  Merged total:    {}", fmt_num(f.merged_total as i64))),
        Line::from(format!(
            "  Merged last 7d:  {}",
            fmt_num(f.merged_last_7d as i64)
        )),
    ]
}

pub fn burn_lines(snap: &Snapshot) -> Vec<Line<'static>> {
    let b = &snap.burn;
    vec![
        header("Token burn (tokens_out, worker ledger)"),
        Line::from(format!("  Last 2h:   {}", fmt_num(b.out_last_2h))),
        Line::from(format!("  Today UTC: {}", fmt_num(b.out_today))),
        Line::from(format!(
            "  Last 7d:   {}  ({} runs)",
            fmt_num(b.out_last_7d),
            b.runs_last_7d
        )),
    ]
}

/// Draw the three panels into the frame. Pure rendering over a Snapshot, so
/// tests can drive it with ratatui's TestBackend.
pub fn draw(frame: &mut Frame, snap: &Snapshot) {
    let chunks = Layout::default()
        .direction(Direction::Vertical)
        .constraints([
            Constraint::Length(8),
            Constraint::Length(8),
            Constraint::Length(6),
            Constraint::Min(1),
        ])
        .split(frame.area());
    let panels: [(Vec<Line>, &str); 3] = [
        (worker_lines(snap), "Workers"),
        (funnel_lines(snap), "Funnel"),
        (burn_lines(snap), "Burn"),
    ];
    for (i, (lines, title)) in panels.into_iter().enumerate() {
        let widget = Paragraph::new(lines).block(
            Block::default()
                .borders(Borders::ALL)
                .title(format!(" {} ", title)),
        );
        frame.render_widget(widget, chunks[i]);
    }
    let footer = Paragraph::new(Line::from(
        "Read-only. Windows anchor on the newest ledger timestamps. Press q to quit.",
    ));
    frame.render_widget(footer, chunks[3]);
}
