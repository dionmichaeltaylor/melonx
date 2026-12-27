#!/usr/bin/env python3
"""Compare the existing MeloNX Build 156 diagnostic reports, not estimated FPS.

Read-only offline tool. Never deletes or modifies the supplied logs.
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

# Formats from the experimental patched GpuThreadProfiler.cs, HeadroomDiagnostics.cs,
# GcLatency.cs, WindowBase.cs and MoltenVkProfiler.cs. Numeric values must be finite.
NUMBER = r"[0-9]+(?:[.,][0-9]+)?"
BUFFER = re.compile(
    rf"Buffer lookups, all bindings \(ms per second\): search=({NUMBER}) "
    rf"\(creating buffers=({NUMBER})\), capacity walk=({NUMBER}), memory sync=({NUMBER}); "
    rf"per second: buffers created=({NUMBER}) \(at bind=({NUMBER})\), merges=({NUMBER}), "
    rf"evicted=({NUMBER}), capacity-walk nodes=({NUMBER}); buffer cache (\d+) of (\d+) MiB in (\d+) buffers")
BUFFER_KEYS = (
    "search_ms_s", "create_ms_s", "capacity_walk_ms_s", "sync_ms_s",
    "created_s", "bind_created_s", "merged_s", "evicted_s", "walk_nodes_s",
    "cache_mib", "limit_mib", "buffer_count",
)
VERTEX = re.compile(
    rf"Vertex path \(ms per second\): bind-lookups=({NUMBER}), backend=({NUMBER}), "
    rf"unchanged-draw syncs=({NUMBER}); per second: buffers bound=({NUMBER}), buffers synced=({NUMBER}), "
    rf"range MiB checked=({NUMBER}), vertex upload MiB=({NUMBER}), "
    rf"vertex binding cache hits=({NUMBER}), misses=({NUMBER})")
VERTEX_KEYS = ("bind_ms_s", "backend_ms_s", "sync_ms_s", "bound_s", "synced_s",
               "range_mib_s", "upload_mib_s", "cache_hits_s", "cache_misses_s")
PROFILE = re.compile(
    rf"GPU-thread profile \(ms per second\) state-update=({NUMBER}) "
    rf"\[shader-lookup=({NUMBER}), texture-commit=({NUMBER}), buffer-commit=({NUMBER}), other=({NUMBER})\], "
    rf"updates/s=({NUMBER})")
PROFILE_KEYS = ("state_update_ms_s", "shader_lookup_ms_s", "texture_commit_ms_s",
                "buffer_commit_ms_s", "other_ms_s", "updates_s")
HEADROOM = re.compile(
    rf"headroom \(per second over ({NUMBER}) s\):.*?GPU submits=({NUMBER}), batched barriers=({NUMBER}); "
    r"frame intervals: ~16 ms=(\d+), ~33 ms=(\d+), ~50 ms=(\d+), 58-100 ms=(\d+), over 100 ms=(\d+)")
GC = re.compile(
    rf"GC pause ({NUMBER}) ms \(gen(\d+) ([A-Za-z]+), compacted=(True|False), concurrent=(True|False), heap ({NUMBER}) MiB, promoted ({NUMBER}) MiB\)",
    re.I)
METAL = re.compile(rf"Metal profile \(([^)]+)\).*?gpu-memory=({NUMBER}) MiB, frames=(\d+), render-passes=(\d+)")
MOLTENVK = re.compile(r"MoltenVK library ([\w.\-]+), (-?\d+) bytes: (stock build|own build|size unknown)\.")
THERMAL_START = re.compile(r"thermal state at game start: (\w+)\.")
THERMAL = re.compile(r"thermal state (\w+) -> (\w+)|thermal state changed to (\w+)\.", re.I)
PROFILING = re.compile(r"GPU profiling flags gpu-thread-profile=(\w+), texture-path-timing=(\w+), texture-pool-counters=(\w+), buffer-path-profile=(\w+)\.", re.I)
PROFILE_FLAGS = ("gpu_thread", "texture_path", "pool_counters", "buffer_path")
SESSION_SPLIT = "thermal state at game start:"


def value(raw):
    v = float(raw.replace(",", "."))
    if not math.isfinite(v) or v < 0:
        raise ValueError(f"nonfinite or negative diagnostic value: {raw}")
    return v


def numeric_rows(lines, pattern, keys):
    rows = []
    for line in lines:
        match = pattern.search(line)
        if match:
            rows.append(dict(zip(keys, map(value, match.groups()))))
    return rows


def summarize(vals):
    if not vals:
        return None
    ordered = sorted(vals)
    # Nearest-rank percentile of *diagnostic windows*, not individual frames.
    return {"n": len(vals), "mean": statistics.fmean(vals), "median": statistics.median(vals),
            "p95_window": ordered[math.ceil(len(vals) * .95) - 1], "max": max(vals)}


def summarize_rows(rows, keys):
    # Equal weight per logged window. No assumption of identical durations or completeness.
    return {key: summarize([r[key] for r in rows]) for key in keys}


def split_sessions(lines):
    starts = [i for i, line in enumerate(lines) if SESSION_SPLIT in line]
    if not starts:
        return [lines], False
    # Retain preamble for first run (startup diagnostics may precede its marker).
    boundaries = [0, *starts[1:], len(lines)]
    return [lines[a:b] for a, b in zip(boundaries, boundaries[1:])], True


def select_session(lines, index=None):
    sessions, has_markers = split_sessions(lines)
    if len(sessions) > 1 and index is None:
        raise ValueError(f"log has {len(sessions)} game starts; select one with --baseline-session/--candidate-session")
    selected = 0 if index is None else index - 1
    if not 0 <= selected < len(sessions):
        raise ValueError(f"session must be in 1..{len(sessions)}")
    return sessions[selected], len(sessions), has_markers


def parse(lines, session=None):
    lines, session_count, markers = select_session(lines, session)
    buf = numeric_rows(lines, BUFFER, BUFFER_KEYS)
    vertex = numeric_rows(lines, VERTEX, VERTEX_KEYS)
    profile = numeric_rows(lines, PROFILE, PROFILE_KEYS)
    # First/last thirds make the suspected cost growth visible. Require >= 3 windows.
    section_count = len(buf) // 3
    growth = None
    if section_count > 0:
        growth = {}
        for key in BUFFER_KEYS:
            first = statistics.median(r[key] for r in buf[:section_count])
            last = statistics.median(r[key] for r in buf[-section_count:])
            growth[key] = {"early_median": first, "late_median": last, "delta": last - first}
    bucket_totals = [0] * 5
    seconds = submits = barriers = 0.0
    headroom_windows = 0
    gc = []
    metal_frames = metal_passes = 0
    metal_windows = 0
    gpu_memory_high = None
    thermal_changes = []
    thermal_at_start = []
    mvk = set()
    flags = set()
    for line in lines:
        if (m := HEADROOM.search(line)):
            elapsed, submit, barrier, *counts = map(value, m.groups())
            if elapsed <= 0:
                continue
            headroom_windows += 1
            seconds += elapsed
            submits += elapsed * submit  # reconstruct from rounded displayed rates
            barriers += elapsed * barrier
            bucket_totals = [a + int(b) for a, b in zip(bucket_totals, counts)]
        if (m := GC.search(line)):
            pause, generation, kind, compacted, concurrent, heap, promoted = m.groups()
            gc.append({"pause_ms": value(pause), "generation": int(generation), "kind": kind,
                       "compacted": compacted.lower() == "true", "concurrent": concurrent.lower() == "true",
                       "heap_mib": value(heap), "promoted_mib": value(promoted)})
        if (m := METAL.search(line)):
            label, memory, frames, passes = m.groups()
            gpu_memory_high = max(gpu_memory_high or 0.0, value(memory))
            # Only include periodic delta reports to avoid startup/final cumulative duplication.
            # The actual profiler labels periodic reports 'last 30 s'.
            if label.strip().lower() == "last 30 s":
                metal_windows += 1
                metal_frames += int(frames)
                metal_passes += int(passes)
        if (m := THERMAL_START.search(line)):
            thermal_at_start.append(m[1])
        if (m := THERMAL.search(line)):
            thermal_changes.append(m[2] or m[3])
        if (m := MOLTENVK.search(line)):
            mvk.add((m[1], int(m[2]), m[3]))
        if (m := PROFILING.search(line)):
            flags.add(tuple(v.lower() for v in m.groups()))
    total = sum(bucket_totals)
    warnings = [
        "Window statistics describe logged intervals; they are not frame-time percentiles.",
        "Present-call interval buckets are scheduler diagnostics, not proof of displayed frames or visual correctness.",
        "GC pause log observes sampled pauses (normally >=25 ms), not every collection.",
        "MoltenVK diagnostic identifies filename, bytes and stock/own heuristic, not an immutable binary hash.",
    ]
    if not markers:
        warnings.append("No game-start marker found; confirm this log contains a single comparable run.")
    if not buf:
        warnings.append("No Patch 133 buffer lookup windows found; enable Buffer Path Profile and capture a fresh route.")
    if not total:
        warnings.append("No headroom present intervals found; no frame-pacing comparison can be established from this log.")
    if len(flags) > 1:
        warnings.append("Profiling flags changed within selected log; compare uniform settings only.")
    return {
        "sessions_in_input": session_count,
        "selected_session": session or 1,
        "profiles": summarize_rows(profile, PROFILE_KEYS),
        "buffer_lookup": summarize_rows(buf, BUFFER_KEYS),
        "buffer_growth": growth,
        "vertex": summarize_rows(vertex, VERTEX_KEYS),
        "headroom": {"windows": headroom_windows, "seconds": seconds,
                     "gpu_submits_s_approx": submits / seconds if seconds else None,
                     "barriers_s_approx": barriers / seconds if seconds else None,
                     "present_interval_counts": dict(zip(("lt25", "25to42", "42to58", "58to100", "ge100"), bucket_totals)),
                     "total_intervals": total,
                     "approx_30fps_bucket_pct": 100 * bucket_totals[1] / total if total else None,
                     "ge58ms_pct": 100 * sum(bucket_totals[3:]) / total if total else None,
                     "ge100ms_pct": 100 * bucket_totals[4] / total if total else None},
        "observed_gc": {"count": len(gc), "pause_ms": summarize([r["pause_ms"] for r in gc]),
                        "blocking_gen2_count": sum(r["generation"] == 2 and not r["concurrent"] for r in gc),
                        "max_logged_heap_mib": max((r["heap_mib"] for r in gc), default=None)},
        "metal": {"periodic_windows": metal_windows, "frames": metal_frames, "render_passes": metal_passes,
                  "passes_per_frame": metal_passes / metal_frames if metal_frames else None,
                  "max_logged_gpu_memory_mib": gpu_memory_high},
        "thermal_at_start": thermal_at_start, "thermal_transitions": thermal_changes,
        "moltenvk_logged": [dict(filename=a, bytes=b, label=c) for a, b, c in sorted(mvk)],
        "profiling_flags": [dict(zip(PROFILE_FLAGS, x)) for x in sorted(flags)],
        "warnings": warnings,
    }


def comparison(baseline, candidate):
    metrics = {}
    for group in ("profiles", "buffer_lookup", "vertex"):
        for key in baseline[group]:
            before, after = baseline[group][key], candidate[group][key]
            if before is not None and after is not None:
                a, b = before["median"], after["median"]
                metrics[f"{group}.{key}"] = {"baseline_window_median": a, "candidate_window_median": b,
                                              "delta": b - a, "percent_change": (b - a) * 100 / a if a else None}
    flags_match = bool(baseline["profiling_flags"]) and baseline["profiling_flags"] == candidate["profiling_flags"]
    return {"profiling_flags_match": flags_match, "window_median_changes": metrics,
            "comparison_note": "Check exact build, title/update, route, settings and thermal conditions manually. "
                               "Matching log flags alone do not establish like-for-like performance."}


def read_log(path):
    p = Path(path)
    # Large logs are read deliberately; cap size to avoid accidental selection of a ROM or huge file.
    if p.stat().st_size > 100 * 1024 * 1024:
        raise ValueError(f"log file exceeds 100 MiB: {p.name}")
    return p.read_text(encoding="utf-8-sig", errors="replace").splitlines()


def fmt(value):
    return "unavailable" if value is None else f"{value:.2f}"


def report_text(baseline, candidate, compare):
    rows = ["MeloNX diagnostic comparison (logged window medians; not measured FPS)",
            f"Profiling flags match and are present: {compare['profiling_flags_match']}",
            compare["comparison_note"], "", "Metric | Baseline | Candidate | Change",
            "------ | -------- | --------- | ------"]
    for key, v in compare["window_median_changes"].items():
        rows.append(f"{key} | {fmt(v['baseline_window_median'])} | {fmt(v['candidate_window_median'])} | {fmt(v['delta'])}")
    for name, data in (("Baseline", baseline), ("Candidate", candidate)):
        rows.extend(["", name, f"Patch 133 windows: {data['buffer_lookup']['search_ms_s']['n'] if data['buffer_lookup']['search_ms_s'] else 0}",
                     f"Present intervals >=58 ms: {fmt(data['headroom']['ge58ms_pct'])}%",
                     f"Observed blocking gen2 pauses: {data['observed_gc']['blocking_gen2_count']}",
                     f"Periodic Metal passes/frame: {fmt(data['metal']['passes_per_frame'])}",
                     f"Thermal start/changes: {data['thermal_at_start']} / {data['thermal_transitions']}"])
        if data["buffer_growth"]:
            rows.append("Early to late medians (first/last third of buffer reports):")
            for k in ("search_ms_s", "create_ms_s", "capacity_walk_ms_s", "sync_ms_s", "walk_nodes_s", "cache_mib"):
                v = data["buffer_growth"][k]
                rows.append(f"  {k}: {fmt(v['early_median'])} -> {fmt(v['late_median'])}")
        rows.extend(f"  Note: {w}" for w in data["warnings"])
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--baseline-session", type=int)
    parser.add_argument("--candidate-session", type=int)
    parser.add_argument("--json", action="store_true", help="print structured metrics as JSON")
    args = parser.parse_args()
    try:
        a = parse(read_log(args.baseline), args.baseline_session)
        b = parse(read_log(args.candidate), args.candidate_session)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    c = comparison(a, b)
    if args.json:
        print(json.dumps({"baseline": a, "candidate": b, "comparison": c}, indent=2, allow_nan=False))
    else:
        print(report_text(a, b, c))


if __name__ == "__main__":
    main()
