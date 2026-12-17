//! Snapshot tests: render the three panels from the synthetic fixture
//! state dir through ratatui's TestBackend (fully headless, no terminal)
//! and compare the rendered frame against the expected panel content.

use std::path::PathBuf;

use plan_coder_dashboard::{draw, load_snapshot};
use ratatui::backend::TestBackend;
use ratatui::Terminal;

fn fixture_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/state")
}

fn render_text(width: u16, height: u16) -> String {
    let snap = load_snapshot(&fixture_dir());
    let backend = TestBackend::new(width, height);
    let mut terminal = Terminal::new(backend).unwrap();
    terminal.draw(|frame| draw(frame, &snap)).unwrap();
    let buffer = terminal.backend().buffer().clone();
    let mut out = String::new();
    for y in 0..buffer.area.height {
        for x in 0..buffer.area.width {
            out.push_str(buffer[(x, y)].symbol());
        }
        out.push('\n');
    }
    out
}

#[test]
fn frame_contains_all_three_panels_with_accurate_figures() {
    let text = render_text(80, 24);
    // Panel titles.
    assert!(text.contains("Workers"), "frame:\n{text}");
    assert!(text.contains("Funnel"), "frame:\n{text}");
    assert!(text.contains("Burn"), "frame:\n{text}");
    // Panel 1 content.
    assert!(text.contains("Workers in flight: 2"), "frame:\n{text}");
    assert!(text.contains("plan-coder #301 [working]"), "frame:\n{text}");
    assert!(text.contains("matchline #1500 [collecting]"), "frame:\n{text}");
    // Done and escalated workers must not appear as in flight.
    assert!(!text.contains("#5000"), "frame:\n{text}");
    assert!(!text.contains("#2900"), "frame:\n{text}");
    // Panel 2 content.
    assert!(text.contains("Open tracked:    4"), "frame:\n{text}");
    assert!(text.contains("NEEDS ALEX:      1"), "frame:\n{text}");
    assert!(text.contains("Held-coverage:   1"), "frame:\n{text}");
    assert!(text.contains("Merged total:    3"), "frame:\n{text}");
    assert!(text.contains("Merged last 7d:  1"), "frame:\n{text}");
    // Panel 3 content.
    assert!(text.contains("Last 2h:   3,000"), "frame:\n{text}");
    assert!(text.contains("Today UTC: 7,000"), "frame:\n{text}");
    assert!(text.contains("Last 7d:   15,000  (4 runs)"), "frame:\n{text}");
}

#[test]
fn frame_renders_at_small_size_without_panicking() {
    let text = render_text(40, 12);
    assert!(text.contains("Workers in flight: 2"), "frame:\n{text}");
}
