# MeloNX M2 diagnostic comparison

This read-only utility parses the existing Build 156 / Patch 133 diagnostic formats. It does not modify the emulator, change settings, download game content or clear any caches. Default units are milliseconds per second or counts per second from the source log. Output is an engineering aid, not a gameplay benchmark.

## Capture compatible logs

1. Keep a copy of the working settings. On the same device, title/version, exact save and route, enable GPU Thread/Buffer Path Profile and, when comparing scheduling, Headroom Diagnostics and GC Pause Log. Use matched initial temperature, brightness, display, power and duration. Relaunch for settings that require it.
2. Capture the baseline and one experimental candidate, one log each. Use the same diagnostics for both. Disable profiling again for normal play. Use copies of the logs, not game folders; do not use Clear Shader Cache as a blanket reset.
3. Keep private logs local. Remove credentials and private file paths before sharing. This script does not echo raw logs or paths.

```sh
python3 scripts/melonx_compare_logs.py baseline.log candidate.log
python3 scripts/melonx_compare_logs.py baseline.log candidate.log --json
python3 scripts/melonx_compare_logs.py baseline.log candidate.log --baseline-session 2 --candidate-session 1
```

Logs containing multiple game-start markers require explicit one-based session selection. Missing counters are unavailable, never imputed as zero. Profile statistics are window medians/means/p95 and not displayed-frame percentiles. First/last thirds show cost drift during a session, useful for Build 156's growing buffer lookup cost. Frame bins are present-call intervals, not timestamps of physically displayed images. GC totals are observed long-pause records, not every collection; MoltenVK size and stock/own label are heuristics, not a binary digest.

Run the tests from the repository root:

```sh
python3 -m unittest discover -s scripts -p test_melonx_compare_logs.py -v
```

No performance improvement is asserted without real controlled device logs, visual correctness, and sustained verification.
