"""Apply after the pinned experimental patches, using their checked replacements."""
import runpy
from pathlib import Path

base = runpy.run_path(str(Path(__file__).with_name("patch_melonx_2_7_diagnostics.py")))
edit = base["replace_once"]
toggle = base["add_experimental_toggle"]
gpu = "src/Ryujinx.Graphics.Gpu/"
vk = "src/Ryujinx.Graphics.Vulkan/"
controller = "src/MeloNX/MeloNX/Core/RyujinxController.swift"

toggle("MELONX_M2_SUSTAIN", "experimentalM2Sustain", "M2 Sustained Gameplay", "thermometer.medium",
       "Overrides adaptive settings. Starts up to 1.2x, caps at 1.3x or your lower scale, reduces at Fair and Serious. Enables pacing, thermal guard and low latency GC. Restart after changing.")
toggle("MELONX_M2_QUEUE", "experimentalM2Queue", "M2 Pipeline Scheduling", "clock",
       "Prioritize demand bursts and try idle cache shards before uncached compilation. Restart after changing.")
toggle("MELONX_M2_BIND", "experimentalM2Bind", "M2 Buffer Reuse", "memorychip",
       "Enable unchanged binding skips and reuse two recent buffers per binding. Restart after changing.")
toggle("MELONX_M2_MEASURE", "experimentalM2Measure", "M2 Benchmark Logging", "chart.bar",
       "Enable frame, buffer, compilation and GC diagnostics. Profiling adds overhead. Restart after changing.")

# Apply overrides after individual switches without changing saved values.
swift = (Path("source")/controller).read_text(encoding="utf-8")
groups = {
    "SUSTAIN": "THERMAL_GUARD FRAME_PACING ADAPTIVE_RESOLUTION ADAPTIVE_FINE_STEPS SUSTAINED_RESOLUTION GC_LOW_LATENCY RESOLUTION_BOOST",
    "QUEUE": "DEMAND_FIRST_COMPILES COMPILE_BURST",
    "BIND": "BUFFER_BINDING_CACHE VERTEX_BINDING_CACHE UNIFORM_BINDING_CACHE SKIP_UNCHANGED_BINDS",
    "MEASURE": "HEADROOM_DIAG GPU_PROFILE BUFFER_PATH_PROFILE GC_PAUSE_LOG",
}
keys = ["MELONX_"+name for names in groups.values() for name in names.split()] + ["MELONX_M2_"+g for g in groups]
anchors = [line for line in swift.splitlines() if any('setenv("'+key+'",' in line for key in keys)]
assert len(anchors) == len(keys), anchors
override = ""
for group,names in groups.items():
    key = {"SUSTAIN":"Sustain","QUEUE":"Queue","BIND":"Bind","MEASURE":"Measure"}[group]
    override += '\n        if nativeSettingsManager.experimentalM2'+key+'(false).value as Bool {\n'
    for name in names.split():
        value = "0" if name == "RESOLUTION_BOOST" else "1"
        override += f'            setenv("MELONX_{name}", "{value}", 1)\n'
    override += '        }\n'
edit(controller, anchors[-1]+"\n", anchors[-1]+"\n"+override)

thermal = gpu+"AdaptiveResolution.cs"
edit(thermal,"private static bool _sustained;", """private static bool _sustained;
        private static bool _m2Sustain;""")
edit(thermal,'_sustainedCap = float.MaxValue;\n            _lastThermalState',
     '''_m2Sustain = Environment.GetEnvironmentVariable("MELONX_M2_SUSTAIN") == "1";
            _sustainedCap = float.MaxValue;
            _lastThermalState''')
edit(thermal,"_appliedScale = _configuredScale;\n                _windowStart = now;",
     """_appliedScale = _configuredScale;
                if (_m2Sustain && Enabled)
                {
                    Apply(Math.Min(1.2f, GetCeiling()), now, "M2 initial scale");
                }
                _windowStart = now;""")
edit(thermal,"return Math.Max(GetFloor(), Math.Min(ceiling, _sustainedCap));",
     """if (_m2Sustain)
                {
                    float limit = state >= ThermalGuard.Serious ? 1f :
                                  state == ThermalGuard.Fair ? 1.1f : 1.3f;
                    ceiling = Math.Min(ceiling, limit);
                }
                return Math.Max(GetFloor(), Math.Min(ceiling, _sustainedCap));""")
edit(thermal,"if (_sustained && thermalState < ThermalGuard.Critical)",
     "if (_sustained && thermalState < ThermalGuard.Critical && !(_m2Sustain && thermalState >= ThermalGuard.Serious))")
edit(thermal,"float previous = _appliedScale;", """if (_m2Sustain)
            {
                scale = Math.Min(scale, GetCeiling());
            }
            float previous = _appliedScale;""")

sched = vk+"BackgroundCompilationScheduler.cs"
edit(sched,"private static long _demandFirstHolds;", """private static long _demandFirstHolds;
        internal static bool M2Queue { get; private set; }
        private static bool _m2Measure;
        private static long _lastDemandCompletion;""")
edit(sched,'DemandFirstEnabled = ExperimentalFlag("MELONX_DEMAND_FIRST_COMPILES", false);',
     '''M2Queue = ExperimentalFlag("MELONX_M2_QUEUE", false);
            _m2Measure = ExperimentalFlag("MELONX_M2_MEASURE", false);
            Interlocked.Exchange(ref _lastDemandCompletion, 0);
            DemandFirstEnabled = ExperimentalFlag("MELONX_DEMAND_FIRST_COMPILES", false);''')
edit(sched,"DemandFirstEnabled && !_loadingPhase && Volatile.Read(ref _demandedInFlight) > 0;",
     """DemandFirstEnabled && !_loadingPhase && (Volatile.Read(ref _demandedInFlight) > 0 ||
            (M2Queue && Stopwatch.GetElapsedTime(Volatile.Read(ref _lastDemandCompletion)).TotalMilliseconds < 12));""")
edit(sched,"if (RemoveDemandedInFlight())", """if (M2Queue)
                            {
                                Volatile.Write(ref _lastDemandCompletion, Stopwatch.GetTimestamp());
                            }
                            if (RemoveDemandedInFlight())""")
# A timed hold may expire between TryTake and Wait. Recheck when speculative jobs exist.
edit(sched,"else if (DemandFirstHoldsSpeculativeWork)", """else if (DemandFirstHoldsSpeculativeWork ||
                                     (M2Queue && !demandOnly && _scheduled.Count > 0))""")
edit(sched,"                    item.Execute(workerIndex);",
     '''                    long started = _m2Measure ? Stopwatch.GetTimestamp() : 0;
                    item.Execute(workerIndex);
                    if (_m2Measure && item.Demanded)
                    {
                        double service = Stopwatch.GetElapsedTime(started).TotalMilliseconds;
                        double queued = Stopwatch.GetElapsedTime(item.EnqueuedTimestamp, started).TotalMilliseconds;
                        if (service >= 16 || queued >= 16)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: M2 {_name} worker={workerIndex} queued={queued:F1}ms service={service:F1}ms.");
                        }
                    }''')

cache = vk+"PipelineCacheManager.cs"
edit(cache,"long fullCount = Interlocked.Increment(ref _fullShardUncachedCount);",
     """// Keep the existing memory budget. Never block on a spill shard.
                if (BackgroundCompilationScheduler.M2Queue)
                {
                    for (int delta = 1; delta < _workerStates.Length; delta++)
                    {
                        int alternate = (preferredIndex + delta) % _workerStates.Length;
                        if (!Monitor.TryEnter(_workerLocks[alternate]))
                        {
                            continue;
                        }
                        try
                        {
                            if (!_workerStates[alternate].Full)
                            {
                                action(_workerStates[alternate].Cache);
                                NotifyWorkerPipelineCreated(alternate);
                                return;
                            }
                        }
                        finally
                        {
                            Monitor.Exit(_workerLocks[alternate]);
                        }
                    }
                }
                long fullCount = Interlocked.Increment(ref _fullShardUncachedCount);""")

binding = gpu+"Memory/BufferBindingCache.cs"
edit(binding,"public Buffer Buffer;", """public Buffer Buffer;
        public Buffer Alternate;
        internal static readonly bool M2Reuse =
            System.Environment.GetEnvironmentVariable("MELONX_M2_BIND") == "1";""")
memory = gpu+"Memory/BufferCache.cs"
edit(memory, """            Buffer buffer = entry.Buffer;
            long lookupStart = GpuThreadProfiler.BeginBuffer();

            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                !buffer.FullyContains(address, size))""",
     """            Buffer buffer = entry.Buffer;
            long lookupStart = GpuThreadProfiler.BeginBuffer();
            bool current = entry.Cache == this && entry.Generation == _bindingGeneration;
            bool hit = current && buffer != null && buffer.FullyContains(address, size);
            if (!hit && BufferBindingCacheEntry.M2Reuse)
            {
                Buffer alternate = current ? entry.Alternate : null;
                entry.Alternate = current ? buffer : null;
                if (alternate != null && alternate.FullyContains(address, size))
                {
                    buffer = alternate;
                    entry.Buffer = buffer;
                    entry.Address = address;
                    entry.Size = size;
                    hit = true;
                }
            }

            if (!hit)""")
# Synchronization-only lookups can change the generation independently.
edit(memory,"buffer = GetOrCreateBuffer(address, size, BufferStage.None);\n\n                if (buffer == null)",
     """entry.Alternate = null;
                buffer = GetOrCreateBuffer(address, size, BufferStage.None);

                if (buffer == null)""")
edit(memory,"buffer = GetOrCreateBuffer(address, size, stage);\n\n                if (buffer == null)",
     """int priorGeneration = _bindingGeneration;
                buffer = GetOrCreateBuffer(address, size, stage);
                if (priorGeneration != _bindingGeneration)
                {
                    entry.Alternate = null;
                }

                if (buffer == null)""")
for name in ("colorSpacePassthroughEnabled", "vSyncMode"):
    assignment = f"            _{name} = {name};"
    edit(vk+"Window.cs",assignment,
         f'''            if (System.Environment.GetEnvironmentVariable("MELONX_M2_SUSTAIN") == "1" && _{name} == {name})
            {{
                return;
            }}
'''+assignment)
print("M2 performance patches applied")
