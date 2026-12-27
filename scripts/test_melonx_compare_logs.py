import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import melonx_compare_logs as m


def report(search, create, walk, sync, nodes, cache=256):
    return (f"00:00:10.000 | Info | DIAGNOSTICS: GPU-thread profile (ms per second) state-update=350.0 "
            "[shader-lookup=24.0, texture-commit=100.0, buffer-commit=190.0, other=36.0], updates/s=50000; "
            "Buffer path (ms per second): index=3.0, vertex=120.0; "
            "Vertex path (ms per second): bind-lookups=100.0, backend=15.0, unchanged-draw syncs=5.0; "
            "per second: buffers bound=1000, buffers synced=200, range MiB checked=200, vertex upload MiB=2.0, "
            "vertex binding cache hits=900, misses=100; all buffers: uploads=200; "
            f"Buffer lookups, all bindings (ms per second): search={search} (creating buffers={create}), "
            f"capacity walk={walk}, memory sync={sync}; per second: buffers created=10 (at bind=4), merges=2, "
            f"evicted=3, capacity-walk nodes={nodes}; buffer cache {cache} of 512 MiB in 123 buffers.")


HEADROOM = ("DIAGNOSTICS: headroom (per second over 5.0 s): busy-wait ms vsync=3.1 (1 waits); "
            "memory tracking guest-faults=100, host-checks=200; audio DSP=3.1 ms (20 renders); "
            "GPU submits=245, batched barriers=104; frame intervals: ~16 ms=3, ~33 ms=140, "
            "~50 ms=2, 58-100 ms=4, over 100 ms=1 (93% on time at 30 fps).")
PROFILING = ("DIAGNOSTICS: GPU profiling flags gpu-thread-profile=True, texture-path-timing=False, "
             "texture-pool-counters=False, buffer-path-profile=True.")
GC = ("DIAGNOSTICS: GC pause 73 ms (gen2 FullBlocking, compacted=True, concurrent=False, "
      "heap 480 MiB, promoted 2 MiB).")


class DiagnosticsTests(unittest.TestCase):
    def test_complete_log(self):
        lines = [PROFILING, "DIAGNOSTICS: thermal state at game start: Nominal.",
                 report(12, 3, 2, 25, 20), report(15, 4, 12, 30, 100),
                 report(20, 4, 70, 33, 700), HEADROOM, HEADROOM, GC,
                 "DIAGNOSTICS: thermal state Nominal -> Fair.",
                 "DIAGNOSTICS: MoltenVK library libMoltenVK.dylib, 4967888 bytes: stock build.",
                 "DIAGNOSTICS: Metal profile (last 30 s) shaders: none; pipeline cache: none; queue: none; gpu-memory=900 MiB, frames=900, render-passes=27000 (30.0/frame).",
                 "DIAGNOSTICS: Metal profile (cumulative) shaders: none; pipeline cache: none; queue: none; gpu-memory=940 MiB, frames=1200, render-passes=36000 (30.0/frame)."]
        data = m.parse(lines)
        self.assertEqual(data["buffer_lookup"]["capacity_walk_ms_s"]["median"], 12)
        self.assertEqual(data["buffer_growth"]["capacity_walk_ms_s"]["delta"], 68)
        self.assertEqual(data["buffer_growth"]["walk_nodes_s"]["delta"], 680)
        self.assertEqual(data["vertex"]["cache_misses_s"]["n"], 3)
        self.assertEqual(data["headroom"]["total_intervals"], 300)
        self.assertAlmostEqual(data["headroom"]["ge58ms_pct"], 10/300*100)
        self.assertAlmostEqual(data["headroom"]["gpu_submits_s_approx"], 245)
        self.assertEqual(data["observed_gc"]["blocking_gen2_count"], 1)
        self.assertEqual(data["observed_gc"]["pause_ms"]["max"], 73)
        self.assertEqual(data["metal"]["passes_per_frame"], 30)
        self.assertEqual(data["metal"]["max_logged_gpu_memory_mib"], 940)
        self.assertEqual(data["thermal_at_start"], ["Nominal"])
        self.assertEqual(data["thermal_transitions"], ["Fair"])
        self.assertEqual(data["moltenvk_logged"][0]["bytes"], 4967888)
        self.assertTrue(m.comparison(data, data)["profiling_flags_match"])

    def test_missing_not_zero(self):
        data = m.parse(["unrelated text"])
        self.assertIsNone(data["buffer_lookup"]["search_ms_s"])
        self.assertIsNone(data["headroom"]["ge58ms_pct"])
        self.assertIsNone(data["metal"]["passes_per_frame"])
        self.assertFalse(m.comparison(data, data)["profiling_flags_match"])

    def test_multiple_session_selection(self):
        lines = ["DIAGNOSTICS: thermal state at game start: Nominal.", report(12, 2, 4, 5, 6),
                 "DIAGNOSTICS: thermal state at game start: Fair.", report(30, 2, 4, 5, 6)]
        with self.assertRaises(ValueError):
            m.parse(lines)
        self.assertEqual(m.parse(lines, 2)["buffer_lookup"]["search_ms_s"]["median"], 30)
        with self.assertRaises(ValueError):
            m.parse(lines, 3)

    def test_decimal_comma(self):
        d = m.parse([report("12,5", 2, 4, 5, 6)])
        self.assertEqual(d["buffer_lookup"]["search_ms_s"]["median"], 12.5)

    def test_changes_and_zero_denominator(self):
        a = m.parse([PROFILING, report(10, 0, 4, 5, 6)])
        b = m.parse([PROFILING, report(5, 3, 4, 5, 6)])
        c = m.comparison(a, b)
        self.assertEqual(c["window_median_changes"]["buffer_lookup.search_ms_s"]["percent_change"], -50)
        self.assertIsNone(c["window_median_changes"]["buffer_lookup.create_ms_s"]["percent_change"])

    def test_cli_json_does_not_modify_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/"a.log", Path(tmp)/"b.log"
            a.write_text(report(10, 2, 4, 5, 6))
            b.write_text(report(5, 2, 4, 5, 6))
            before = (a.read_bytes(), b.read_bytes())
            result = subprocess.run([sys.executable, str(Path(m.__file__)), str(a), str(b), "--json"],
                                    text=True, capture_output=True, check=True)
            data = json.loads(result.stdout)
            self.assertEqual(data["comparison"]["window_median_changes"]["buffer_lookup.search_ms_s"]["delta"], -5)
            self.assertEqual(before, (a.read_bytes(), b.read_bytes()))

if __name__ == "__main__":
    unittest.main()
