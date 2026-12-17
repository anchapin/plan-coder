//! Accuracy tests: every figure the dashboard displays is recomputed here
//! independently, straight from the raw fixture files with serde_json, and
//! compared against the aggregation in the library. The recomputation in
//! this file deliberately does not call the library's aggregation helpers
//! (only its timestamp parser is shared, and it is unit-tested below).

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use plan_coder_dashboard::{load_snapshot, parse_ts};
use serde_json::Value;

fn fixture_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/state")
}

fn read(name: &str) -> String {
    std::fs::read_to_string(fixture_dir().join(name)).unwrap()
}

fn jsonl(name: &str) -> Vec<Value> {
    read(name)
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| serde_json::from_str(l).unwrap())
        .collect()
}

#[test]
fn ts_parser_handles_z_and_offsets() {
    assert_eq!(parse_ts("1970-01-01T00:00:00Z"), Some(0));
    assert_eq!(parse_ts("1970-01-01T01:00:00+01:00"), Some(0));
    assert_eq!(parse_ts("1970-01-01T00:00:00.500Z"), Some(0));
    assert_eq!(
            parse_ts("2026-12-16T11:30:00Z"),
            parse_ts("2026-12-16T06:30:00-05:00")
        );
    assert_eq!(parse_ts("not a date"), None);
}

#[test]
fn panel_values_match_independent_recomputation() {
    let snap = load_snapshot(&fixture_dir());

    // Panel 1: workers whose status is working or collecting, counted and
    // listed straight from workers.json.
    let workers: Value = serde_json::from_str(&read("workers.json")).unwrap();
    let mut expected_workers: Vec<(String, i64, String)> = Vec::new();
    for entry in workers.as_object().unwrap().values() {
        let status = entry["status"].as_str().unwrap();
        if status == "working" || status == "collecting" {
            expected_workers.push((
                entry["repo"].as_str().unwrap().to_string(),
                entry["issue"].as_i64().unwrap(),
                status.to_string(),
            ));
        }
    }
    expected_workers.sort();
    assert_eq!(snap.workers.len(), expected_workers.len());
    let mut actual_workers: Vec<(String, i64, String)> = snap
        .workers
        .iter()
        .map(|w| (w.repo.clone(), w.issue.unwrap(), w.status.clone()))
        .collect();
    actual_workers.sort();
    assert_eq!(actual_workers, expected_workers);

    // Panel 2: funnel figures from shepherd.json plus the shepherd ledger.
    let shepherd: Value = serde_json::from_str(&read("shepherd.json")).unwrap();
    assert_eq!(
        snap.funnel.open_tracked,
        shepherd["tracked_prs"].as_array().unwrap().len()
    );
    assert_eq!(
        snap.funnel.needs_alex,
        shepherd["needs_alex"].as_array().unwrap().len()
    );
    assert_eq!(
        snap.funnel.merged_total,
        shepherd["seen_merged"].as_array().unwrap().len()
    );
    let srows = jsonl("shepherd_ledger.jsonl");
    let mut latest: BTreeMap<String, String> = BTreeMap::new();
    for row in &srows {
        latest.insert(
            row["pr_url"].as_str().unwrap().to_string(),
            row["outcome"].as_str().unwrap().to_string(),
        );
    }
    let expected_held = shepherd["tracked_prs"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|u| {
            latest
                .get(u.as_str().unwrap())
                .map(|o| o.starts_with("held:"))
                .unwrap_or(false)
        })
        .count();
    assert_eq!(snap.funnel.held_coverage, expected_held);
    let s_anchor = srows
        .iter()
        .map(|r| parse_ts(r["ts"].as_str().unwrap()).unwrap())
        .max()
        .unwrap();
    let expected_merged_7d: BTreeSet<&str> = srows
        .iter()
        .filter(|r| {
            let a = r["action"].as_str().unwrap();
            (a == "merged" || a == "merged_by_shepherd")
                && parse_ts(r["ts"].as_str().unwrap()).unwrap() >= s_anchor - 7 * 86400
        })
        .map(|r| r["pr_url"].as_str().unwrap())
        .collect();
    assert_eq!(snap.funnel.merged_last_7d, expected_merged_7d.len());

    // Panel 3: token burn windows from the worker ledger, anchored on its
    // newest timestamp.
    let wrows = jsonl("worker_ledger.jsonl");
    let anchor = wrows
        .iter()
        .map(|r| parse_ts(r["ts"].as_str().unwrap()).unwrap())
        .max()
        .unwrap();
    let sum = |keep: &dyn Fn(i64) -> bool| -> i64 {
        wrows
            .iter()
            .filter(|r| keep(parse_ts(r["ts"].as_str().unwrap()).unwrap()))
            .map(|r| r["tokens_out"].as_i64().unwrap())
            .sum()
    };
    assert_eq!(snap.burn.out_last_2h, sum(&|ts| ts >= anchor - 7200));
    assert_eq!(
        snap.burn.out_today,
        sum(&|ts| ts.div_euclid(86400) == anchor.div_euclid(86400))
    );
    assert_eq!(snap.burn.out_last_7d, sum(&|ts| ts >= anchor - 7 * 86400));
    assert_eq!(
        snap.burn.runs_last_7d,
        wrows
            .iter()
            .filter(|r| parse_ts(r["ts"].as_str().unwrap()).unwrap() >= anchor - 7 * 86400)
            .count()
    );
}

#[test]
fn fixture_expectations_are_the_documented_ones() {
    // Guards the fixture itself: if someone edits the fixture, this test
    // forces the PR description numbers to be revisited.
    let snap = load_snapshot(&fixture_dir());
    assert_eq!(snap.workers.len(), 2);
    assert_eq!(snap.funnel.open_tracked, 4);
    assert_eq!(snap.funnel.needs_alex, 1);
    assert_eq!(snap.funnel.held_coverage, 1);
    assert_eq!(snap.funnel.merged_total, 3);
    assert_eq!(snap.funnel.merged_last_7d, 1);
    assert_eq!(snap.burn.out_last_2h, 3000);
    assert_eq!(snap.burn.out_today, 7000);
    assert_eq!(snap.burn.out_last_7d, 15000);
    assert_eq!(snap.burn.runs_last_7d, 4);
}
