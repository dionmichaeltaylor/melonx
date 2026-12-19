from pathlib import Path

ROOT = Path("source")

def replace_once(path, old, new):
    file = ROOT / path
    text = file.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected one patch point in {path}, found {count}: {old[:100]!r}")
    file.write_text(text.replace(old, new, 1), encoding="utf-8")

# Give the experimental build its own identity so it installs beside the user's
# original MeloNX app. The RamDonor extension follows the experimental app ID.
old_id = "com.flyingsquirrel0419.MeloNX"
new_id = "com.stossy11.MeloNX.Experimental"
for file in (ROOT / "src/MeloNX").rglob("*"):
    if not file.is_file() or file.stat().st_size > 2_000_000:
        continue
    try:
        text = file.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if old_id in text:
        file.write_text(text.replace(old_id, new_id), encoding="utf-8")

# Enable the persistent shader cache by default in fresh experimental configurations.
# Keep async compilation off for this first controlled change; it remains opt-in.
replace_once(
    "src/MeloNX/MeloNX/Core/Models/Options/Options.swift",
    "    var disableShaderCache: Bool = true",
    "    var disableShaderCache: Bool = false",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Models/Options/Options+Codable.swift",
    "disableShaderCache         = try c.decodeIfPresent(Bool.self,   forKey: .disableShaderCache)       ?? true",
    "disableShaderCache         = try c.decodeIfPresent(Bool.self,   forKey: .disableShaderCache)       ?? false",
)

# Async shader compilation remains controlled by the user's existing setting.

# Instrument skipped Vulkan draws while background pipelines compile.
# Log one summary per 64 skipped draws; do not change scheduling or wait thresholds.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private long _firstSkippedDrawTimestamp;\n",
    "        private long _firstSkippedDrawTimestamp;\n"
    "        private int _diagnosticSkippedDrawCount;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        public void NoteSkippedDraw()\n"
    "        {\n"
    "            if (_firstSkippedDrawTimestamp == 0)\n"
    "            {\n"
    "                _firstSkippedDrawTimestamp = Stopwatch.GetTimestamp();\n"
    "            }\n"
    "        }",
    "        public void NoteSkippedDraw()\n"
    "        {\n"
    "            if (_firstSkippedDrawTimestamp == 0)\n"
    "            {\n"
    "                _firstSkippedDrawTimestamp = Stopwatch.GetTimestamp();\n"
    "            }\n"
    "            int skipped = Interlocked.Increment(ref _diagnosticSkippedDrawCount);\n"
    "            if ((skipped & 63) == 0)\n"
    "            {\n"
    "                double elapsedMs = Stopwatch.GetElapsedTime(_firstSkippedDrawTimestamp).TotalMilliseconds;\n"
    "                Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: Vulkan pipeline still compiling; skipped {skipped} draws over {elapsedMs:F0} ms (shader key {_pipelineCacheKey:X8}).\");\n"
    "            }\n"
    "        }"
)

# Capture diagnostics even if the user's normal logging preferences are quiet.
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            Logger.SetEnable(LogLevel.Debug, option.LoggingEnableDebug);",
    "            Logger.SetEnable(LogLevel.Debug, option.LoggingEnableDebug); // Avoid forcing verbose logs in performance tests\n"
    "            Logger.SetEnable(LogLevel.Error, true);\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: MeloNX 2.7 diagnostic build starting.\");"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            Logger.RestartTime();",
    "            Logger.RestartTime();\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: LoadApplication entered.\");"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            _emulationContext = InitializeEmulationContext(window, renderer, options);",
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: initializing emulation context.\");\n"
    "            _emulationContext = InitializeEmulationContext(window, renderer, options);\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: emulation context initialized.\");"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            if (Directory.Exists(path))",
    "            Logger.Notice.Print(LogClass.Application, $\"DIAGNOSTICS: loading game content from '{path}'.\");\n\n"
    "            if (Directory.Exists(path))"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "                        if (!_emulationContext.LoadNsp(path)) { _emulationContext.Dispose(); return false; }",
    "                        Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: entering LoadNsp.\");\n"
    "                        if (!_emulationContext.LoadNsp(path)) { _emulationContext.Dispose(); return false; }\n"
    "                        Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: LoadNsp returned successfully.\");"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            SetupProgressHandler();\n            ExecutionEntrypoint();\n            return true;",
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: game content loaded; attaching PTC/shader progress handlers.\");\n"
    "            SetupProgressHandler();\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: entering execution entrypoint.\");\n"
    "            ExecutionEntrypoint();\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: execution entrypoint returned.\");\n"
    "            return true;"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            _window.Initialize(_emulationContext, _inputConfiguration, _enableKeyboard, _enableMouse);\n"
    "            _window.Execute();",
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: initializing emulation window.\");\n"
    "            _window.Initialize(_emulationContext, _inputConfiguration, _enableKeyboard, _enableMouse);\n"
    "            Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: emulation window initialized; entering Execute.\");\n"
    "            _window.Execute();"
)
replace_once(
    "src/Ryujinx.Library/Library.cs",
    "            return GameInfoLoader.GetGameInfoNative(_virtualFileSystem, stream, extension);",
    "            Logger.Info?.Print(LogClass.Application, $\"DIAGNOSTICS: GetGameInfo started for {extension}.\");\n"
    "            var result = GameInfoLoader.GetGameInfoNative(_virtualFileSystem, stream, extension);\n"
    "            Logger.Info?.Print(LogClass.Application, \"DIAGNOSTICS: GetGameInfo completed.\");\n"
    "            return result;"
)

# A UI-thread heartbeat proves whether the host loop remains responsive.
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "        public void MainLoop()\n        {\n            while (_isActive)",
    "        public void MainLoop()\n        {\n"
    "            long diagnosticLastHeartbeat = Stopwatch.GetTimestamp();\n"
    "            while (_isActive)"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                _inputUpdatedEvent.WaitOne(1);\n            }\n\n            _exitEvent.Set();",
    "                _inputUpdatedEvent.WaitOne(1);\n"
    "                if (Stopwatch.GetElapsedTime(diagnosticLastHeartbeat).TotalSeconds >= 5)\n"
    "                {\n"
    "                    Logger.Notice.Print(LogClass.Application, \"DIAGNOSTICS: UI/main-loop heartbeat; host event loop is alive.\");\n"
    "                    diagnosticLastHeartbeat = Stopwatch.GetTimestamp();\n"
    "                }\n"
    "            }\n\n            _exitEvent.Set();"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "        public void Render()\n        {\n            InitializeWindowRenderer();\n\n            Device.Gpu.Renderer.Initialize(_glLogLevel);\n\n            InitializeRenderer();",
    "        public void Render()\n        {\n"
    "            Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: render thread entered; initializing window renderer.\");\n"
    "            InitializeWindowRenderer();\n"
    "            Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: window renderer initialized; initializing GPU renderer.\");\n"
    "            Device.Gpu.Renderer.Initialize(_glLogLevel);\n"
    "            Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: GPU renderer initialized; initializing window surface.\");\n"
    "            InitializeRenderer();\n"
    "            Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: window surface initialized.\");"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "            Device.Gpu.Renderer.RunLoop(() =>\n            {\n                Device.Gpu.SetGpuThread();\n                Device.Gpu.InitializeShaderCache(_gpuCancellationTokenSource.Token);\n\n                while (_isActive)",
    "            Device.Gpu.Renderer.RunLoop(() =>\n            {\n"
    "                Device.Gpu.SetGpuThread();\n"
    "                Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: shader cache initialization started.\");\n"
    "                Device.Gpu.InitializeShaderCache(_gpuCancellationTokenSource.Token);\n"
    "                Logger.Notice.Print(LogClass.Gpu, \"DIAGNOSTICS: shader cache initialization completed; GPU loop started.\");\n"
    "                long diagnosticLastHeartbeat = Stopwatch.GetTimestamp();\n"
    "                long diagnosticFifoReady = 0;\n"
    "                long diagnosticFrames = 0;\n"
    "                long diagnosticPresents = 0;\n\n"
    "                while (_isActive)"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                    if (Device.WaitFifo())\n                    {\n                        Device.Statistics.RecordFifoStart();\n                        Device.ProcessFrame();\n                        Device.Statistics.RecordFifoEnd();\n                    }\n\n                    if (Device.PresentLoop(SwapBuffers))\n                    {",
    "                    bool fifoReady = Device.WaitFifo();\n"
    "                    if (fifoReady)\n"
    "                    {\n"
    "                        diagnosticFifoReady++;\n"
    "                        Device.Statistics.RecordFifoStart();\n"
    "                        Device.ProcessFrame();\n"
    "                        diagnosticFrames++;\n"
    "                        Device.Statistics.RecordFifoEnd();\n"
    "                    }\n\n"
    "                    if (Device.PresentLoop(SwapBuffers))\n"
    "                    {\n"
    "                        diagnosticPresents++;"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                    if (_ticks >= _ticksPerFrame)\n                    {",
    "                    if (Stopwatch.GetElapsedTime(diagnosticLastHeartbeat).TotalSeconds >= 5)\n"
    "                    {\n"
    "                        Logger.Notice.Print(LogClass.Gpu, $\"DIAGNOSTICS: GPU heartbeat; FIFO-ready={diagnosticFifoReady}, processed-frames={diagnosticFrames}, presents={diagnosticPresents}.\");\n"
    "                        diagnosticFifoReady = 0;\n"
    "                        diagnosticFrames = 0;\n"
    "                        diagnosticPresents = 0;\n"
    "                        diagnosticLastHeartbeat = Stopwatch.GetTimestamp();\n"
    "                    }\n\n"
    "                    if (_ticks >= _ticksPerFrame)\n                    {"
)

# Record whether the guest CPU ever enters its JIT dispatcher.
replace_once(
    "src/ARMeilleure/Translation/Translator.cs",
    "        private volatile int _threadCount;",
    "        private volatile int _threadCount;\n"
    "        private static int _diagnosticFirstGuestExecutionLogged;"
)
replace_once(
    "src/ARMeilleure/Translation/Translator.cs",
    "        public void Execute(State.ExecutionContext context, ulong address)\n        {\n            if (Interlocked.Increment(ref _threadCount) == 1)",
    "        public void Execute(State.ExecutionContext context, ulong address)\n        {\n"
    "            if (Interlocked.Exchange(ref _diagnosticFirstGuestExecutionLogged, 1) == 0)\n"
    "            {\n"
    "                Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Cpu, $\"DIAGNOSTICS: first guest CPU execution entered at 0x{address:X}.\");\n"
    "            }\n\n"
    "            if (Interlocked.Increment(ref _threadCount) == 1)"
)


# Patch 3.1: report slow shader-module and background pipeline compilations at Notice level.
# This avoids dependence on Debug logging and limits log volume; rendering behaviour is unchanged.

# Patch 4: give each Vulkan worker pipeline cache a larger persistence/recycle budget.
# 96 MiB (up from 64 MiB) raises the recycle threshold to 192 MiB because the
# existing RecycleBudgetMultiplier is 2. This is a bounded increase; scheduling is unchanged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private const long MinimumWorkerCacheBudget = 64L * 1024 * 1024;",
    "        private const long MinimumWorkerCacheBudget = 96L * 1024 * 1024;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            // Keep each worker at 64 MiB however many there are: a smaller cache is recycled, and its
            // contents lost, that much sooner.""",
    """            // Keep each worker at a bounded 96 MiB minimum so useful pipelines survive longer
            // before cache recycling, without making the worker caches unbounded."""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Shader.cs",
    "using System;\nusing System.Runtime.InteropServices;",
    "using System;\nusing System.Diagnostics;\nusing System.Runtime.InteropServices;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Shader.cs",
    "        private unsafe void Compile(ShaderSource shaderSource)\n        {\n            try",
    "        private unsafe void Compile(ShaderSource shaderSource)\n        {\n"
    "            long diagnosticCompileStart = Stopwatch.GetTimestamp();\n"
    "            try"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Shader.cs",
    "                CompileStatus = ProgramLinkStatus.Failure;\n            }\n        }\n\n        private unsafe static byte[] GlslToSpirv",
    "                CompileStatus = ProgramLinkStatus.Failure;\n"
    "            }\n"
    "            finally\n"
    "            {\n"
    "                double diagnosticCompileMs = Stopwatch.GetElapsedTime(diagnosticCompileStart).TotalMilliseconds;\n"
    "                if (diagnosticCompileMs >= 50)\n"
    "                {\n"
    "                    Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: slow shader module compile {diagnosticCompileMs:F1} ms ({_stage}).\");\n"
    "                }\n"
    "            }\n"
    "        }\n\n"
    "        private unsafe static byte[] GlslToSpirv"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "                Task pipelineCompileTask = RunBackgroundPipelineCompile(pipelineCache =>",
    "                long diagnosticPipelineStart = Stopwatch.GetTimestamp();\n"
    "                Task pipelineCompileTask = RunBackgroundPipelineCompile(pipelineCache =>"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "                await pipelineCompileTask;\n            }\n            catch (VulkanException e)",
    "                await pipelineCompileTask;\n"
    "                double diagnosticPipelineMs = Stopwatch.GetElapsedTime(diagnosticPipelineStart).TotalMilliseconds;\n"
    "                if (diagnosticPipelineMs >= 50)\n"
    "                {\n"
    "                    Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: slow background pipeline compile {diagnosticPipelineMs:F1} ms ({(IsCompute ? \"compute\" : \"graphics\")}, priority={highPriority}, demanded={demanded}).\");\n"
    "                }\n"
    "            }\n            catch (VulkanException e)"
)


# Patch 6: restore the source scheduler's full pipeline worker count.
# Patch 5 reduced worker-cache shards from five to four on this device. Since
# cache-key collisions force uncached compilation, restore the third worker
# while keeping the dedicated demand worker and the 96 MiB worker-cache budget.


# Patch 7/17: correct the aggregate worker-cache allocation.
# The former 112 MiB minimum applied to every worker, overriding the 256 MiB
# total budget. With five workers plus the 128 MiB main cache, that allowed a
# 688 MiB base allocation and a >1.3 GiB persistence window. Use 64 MiB per
# worker and a 1.5x checkpoint/recycle window instead.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private const long MinimumWorkerCacheBudget = 96L * 1024 * 1024;",
    "        private const long MinimumWorkerCacheBudget = 64L * 1024 * 1024;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            // Keep each worker at a bounded 96 MiB minimum so useful pipelines survive longer
            // before cache recycling, without making the worker caches unbounded.""",
    """            // Keep each worker at a bounded 64 MiB minimum. Snapshots may use the full
            // 1.5x recycle window; the former minimum multiplied across all workers."""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            if (size > state.Budget * RecycleBudgetMultiplier && allowRecycle)
            {
                Recycle(state, size);

                return;
            }

            if (size > state.Budget)
            {
                if (!state.WarnedOverBudget)
                {
                    state.WarnedOverBudget = true;

                    Logger.Info?.PrintMsg(
                        LogClass.Gpu,
                        $"Not persisting the Vulkan {state.Description} pipeline cache at {FormatSize(size)}, " +
                        $"over its {FormatSize(state.Budget)} budget; the previous snapshot stands.");
                }

                return;
            }""",
    """            if (size > state.Budget * RecycleBudgetMultiplier)
            {
                if (allowRecycle)
                {
                    Recycle(state, size);
                }

                return;
            }"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """                if (info.Length == 0 || info.Length > budget)
                {
                    Logger.Warning?.PrintMsg(
                        LogClass.Gpu,
                        $"Ignoring Vulkan pipeline cache of {FormatSize(info.Length)}, outside its " +
                        $"{FormatSize(budget)} budget: {path}");""",
    """                long maxSnapshotBytes = budget * RecycleBudgetMultiplier;

                if (info.Length == 0 || info.Length > maxSnapshotBytes)
                {
                    Logger.Warning?.PrintMsg(
                        LogClass.Gpu,
                        $"Ignoring Vulkan pipeline cache of {FormatSize(info.Length)}, outside its " +
                        $"{FormatSize(maxSnapshotBytes)} persistence window: {path}");"""
)


# Patch 8: dedicate a second pipeline worker to demanded compiles. Reassign the
# shader queue's otherwise-idle demand-only thread, keeping total worker threads flat.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        // One more cache than compile threads (including the demand thread), so two threads rarely want the same one.
        public static int PipelineCacheCount => PipelineWorkerCount + 2;""",
    """        // Keep cache shard count stable across launches so existing shader-key assignments remain valid.
        public static int PipelineCacheCount => PipelineWorkerCount + 2;
        private const int PipelineDemandWorkerCount = 2;"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            _shaderQueue = new("Shader", GetBackgroundCompileThreadCount());
            _pipelineQueue = new("Pipeline", PipelineWorkerCount);""",
    """            // The shader queue has no demanded pipeline work. Reassign its otherwise-idle demand-only
            // thread to the pipeline queue, where a second urgent lane reduces demand backlog.
            // Keep compilation concurrency deliberately small on unified-memory mobile devices.
            // One shader worker and one speculative pipeline worker leave CPU headroom for the
            // emulated guest and render thread; the two dedicated demand lanes remain available.
            _shaderQueue = new("Shader", 1, demandWorkerCount: 0);
            _pipelineQueue = new("Pipeline", 1, demandWorkerCount: PipelineDemandWorkerCount);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            public WorkerQueue(string name, int workerCount)",
    "            public WorkerQueue(string name, int workerCount, int demandWorkerCount = 1)"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                _threads = new Thread[workerCount + 1];",
    "                _threads = new Thread[workerCount + demandWorkerCount];"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                _threads[workerCount] = new Thread(() => WorkerLoop(workerCount, demandOnly: true))
                {
                    IsBackground = true,
                    Name = $"Vulkan {name} Demand Compile",
                    Priority = ThreadPriority.Normal,
                };""",
    """                for (int index = 0; index < demandWorkerCount; index++)
                {
                    int workerIndex = workerCount + index;

                    _threads[workerIndex] = new Thread(() => WorkerLoop(workerIndex, demandOnly: true))
                    {
                        IsBackground = true,
                        Name = $"Vulkan {name} Demand Compile {index}",
                        Priority = ThreadPriority.Normal,
                    };
                }"""
)
# Record actual GPU-thread waits, not just the one-second skip threshold.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """            if (task != null && !task.IsCompleted)
            {
                try
                {
                    task.Wait(timeoutMs);
                }
                catch (AggregateException)
                {
                    // The normal pipeline failure path handles a failed background task.
                }
            }

            return TryGetGraphicsPipeline(ref key, out pipeline) && pipeline != null;""",
    """            bool waited = task != null && !task.IsCompleted;
            long waitStart = waited ? Stopwatch.GetTimestamp() : 0;

            if (waited)
            {
                try
                {
                    task.Wait(timeoutMs);
                }
                catch (AggregateException)
                {
                    // The normal pipeline failure path handles a failed background task.
                }

                double waitMs = Stopwatch.GetElapsedTime(waitStart).TotalMilliseconds;

                if (waitMs >= 10)
                {
                    Logger.Notice.PrintMsg(
                        LogClass.Gpu,
                        $"DIAGNOSTICS: graphics pipeline demand wait {waitMs:F1} ms " +
                        $"({(task.IsCompleted ? "completed" : "timed out")}, shader key {_pipelineCacheKey:X8}).");
                }
            }

            return TryGetGraphicsPipeline(ref key, out pipeline) && pipeline != null;"""
)


# Patch 9/17/28: use a 2.5x persistence window (160 MiB per 64 MiB worker).
# Build 112/114 logs showed BOTW's ~1,100-pipeline startup set needs ~105-115 MiB
# per shard, so a 96 MiB (1.5x) cap left every snapshot short and the overflow was
# recompiled on every launch. Snapshots remain device/driver-specific.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private const long RecycleBudgetMultiplier = 2;",
    "        private const int RecycleBudgetMultiplierNumerator = 5;\n"
    "        private const int RecycleBudgetMultiplierDenominator = 2;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "size > state.Budget * RecycleBudgetMultiplier",
    "size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "long maxSnapshotBytes = budget * RecycleBudgetMultiplier;",
    "long maxSnapshotBytes = budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator;"
)

# Give the first dedicated demand lane a higher scheduling priority while keeping
# the second at Normal, so urgent pipelines get a boost without raising every worker.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    'Name = $"Vulkan {name} Demand Compile {index}",\n                        Priority = ThreadPriority.Normal,',
    'Name = $"Vulkan {name} Demand Compile {index}",\n                        Priority = index == 0 ? ThreadPriority.AboveNormal : ThreadPriority.Normal,'
)

# Patch 16: keep speculative pipeline compilation below gameplay-demand work.
# Demand queues are already checked first between jobs; lowering the background
# worker's OS priority further reduces CPU contention while a long native Vulkan
# pipeline creation is in flight. Demand workers retain AboveNormal/Normal priority.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                        Priority = ThreadPriority.BelowNormal,",
    "                        Priority = ThreadPriority.Lowest,"
)

# Emit the effective policy from the compiled runtime, so device logs prove which
# cache and wait limits were actually built into the IPA.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            long workerBudget = Math.Max(MinimumWorkerCacheBudget, (TotalCacheBudget - MainCacheBudget) / Math.Max(1, workerCount));",
    "            long workerBudget = Math.Max(MinimumWorkerCacheBudget, (TotalCacheBudget - MainCacheBudget) / Math.Max(1, workerCount));\n"
    "            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: Vulkan cache policy minimum-worker={FormatSize(MinimumWorkerCacheBudget)}, effective-worker={FormatSize(workerBudget)}, persistence-window={FormatSize(workerBudget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)}, recycle-threshold={FormatSize(workerBudget * RecycleThresholdMultiplier)}, max-skipped-draw-ms={ShaderCollection.MaxSkippedDrawMs}, skipped-too-long-wait-ms={ShaderCollection.SkippedTooLongWaitMs}.\");"
)

# Keep the source's 1000 ms skipped-draw window, then cap each synchronous GPU-thread
# wait for the in-flight background compile at 300 ms. MaxSkippedDrawMs is made public
# (value unchanged) so the cache-policy DIAGNOSTICS line can report it.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private const long MaxSkippedDrawMs = 1000;\n        public const int SkippedTooLongWaitMs = 2000;",
    "        public const long MaxSkippedDrawMs = 1000;\n        public const int SkippedTooLongWaitMs = 300;"
)

# Patch 10: measure the GPU loop's CPU-side work versus FIFO and present waits.
# This distinguishes expensive emulation/render command processing from time spent
# waiting for guest work or the host presentation path, without changing scheduling.
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                long diagnosticPresents = 0;\n\n                while (_isActive)",
    "                long diagnosticPresents = 0;\n"
    "                long diagnosticWaitTicks = 0;\n"
    "                long diagnosticProcessTicks = 0;\n"
    "                long diagnosticMaxProcessTicks = 0;\n"
    "                long diagnosticPresentTicks = 0;\n"
    "                long diagnosticLoopCount = 0;\n\n"
    "                while (_isActive)"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                    bool fifoReady = Device.WaitFifo();",
    "                    long diagnosticWaitStart = Stopwatch.GetTimestamp();\n"
    "                    bool fifoReady = Device.WaitFifo();\n"
    "                    diagnosticWaitTicks += Stopwatch.GetTimestamp() - diagnosticWaitStart;"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                        Device.Statistics.RecordFifoStart();\n"
    "                        Device.ProcessFrame();\n"
    "                        diagnosticFrames++;",
    "                        Device.Statistics.RecordFifoStart();\n"
    "                        long diagnosticProcessStart = Stopwatch.GetTimestamp();\n"
    "                        Device.ProcessFrame();\n"
    "                        long diagnosticProcessElapsed = Stopwatch.GetTimestamp() - diagnosticProcessStart;\n"
    "                        diagnosticProcessTicks += diagnosticProcessElapsed;\n"
    "                        diagnosticMaxProcessTicks = Math.Max(diagnosticMaxProcessTicks, diagnosticProcessElapsed);\n"
    "                        diagnosticFrames++;"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    "                    if (Device.PresentLoop(SwapBuffers))\n"
    "                    {\n"
    "                        diagnosticPresents++;",
    "                    long diagnosticPresentStart = Stopwatch.GetTimestamp();\n"
    "                    bool diagnosticPresented = Device.PresentLoop(SwapBuffers);\n"
    "                    diagnosticPresentTicks += Stopwatch.GetTimestamp() - diagnosticPresentStart;\n"
    "                    diagnosticLoopCount++;\n"
    "                    if (diagnosticPresented)\n"
    "                    {\n"
    "                        diagnosticPresents++;"
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    '                        Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU heartbeat; FIFO-ready={diagnosticFifoReady}, processed-frames={diagnosticFrames}, presents={diagnosticPresents}.");\n'
    "                        diagnosticFifoReady = 0;\n"
    "                        diagnosticFrames = 0;\n"
    "                        diagnosticPresents = 0;",
    '                        double processAvgMs = diagnosticFrames > 0 ? diagnosticProcessTicks * 1000.0 / Stopwatch.Frequency / diagnosticFrames : 0;\n'
    '                        double processMaxMs = diagnosticMaxProcessTicks * 1000.0 / Stopwatch.Frequency;\n'
    '                        double waitAvgMs = diagnosticLoopCount > 0 ? diagnosticWaitTicks * 1000.0 / Stopwatch.Frequency / diagnosticLoopCount : 0;\n'
    '                        double presentAvgMs = diagnosticLoopCount > 0 ? diagnosticPresentTicks * 1000.0 / Stopwatch.Frequency / diagnosticLoopCount : 0;\n'
    '                        Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU heartbeat; FIFO-ready={diagnosticFifoReady}, processed-frames={diagnosticFrames}, presents={diagnosticPresents}, process-avg-ms={processAvgMs:F2}, process-max-ms={processMaxMs:F2}, fifo-wait-avg-ms={waitAvgMs:F2}, present-avg-ms={presentAvgMs:F2}.");\n'
    "                        diagnosticFifoReady = 0;\n"
    "                        diagnosticFrames = 0;\n"
    "                        diagnosticPresents = 0;\n"
    "                        diagnosticWaitTicks = 0;\n"
    "                        diagnosticProcessTicks = 0;\n"
    "                        diagnosticMaxProcessTicks = 0;\n"
    "                        diagnosticPresentTicks = 0;\n"
    "                        diagnosticLoopCount = 0;"
)

# Pipeline warm-up manifest and replay.
# Record successful graphics pipeline UIDs per shader program. On a later launch,
# replay a bounded number of compatible variants through the existing low-priority
# Vulkan worker scheduler. The manifest stores renderer state only; compiled Vulkan
# cache blobs remain device/driver-specific and are handled by PipelineCacheManager.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "using System.IO.MemoryMappedFiles;\n",
    "using System.IO.MemoryMappedFiles;\n"
    "using System.Collections.Generic;\n"
    "using System.Linq;\n"
    "using System.Runtime.InteropServices;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private readonly string _cacheDirectory;\n",
    "        private readonly string _cacheDirectory;\n"
    "        private readonly object _pipelineManifestLock = new();\n"
    "        private readonly Dictionary<int, List<PipelineUid>> _pipelineManifests = new();\n"
    "        private readonly HashSet<int> _loadedPipelineManifests = new();\n"
    "        private readonly HashSet<int> _dirtyPipelineManifests = new();\n"
    "        private readonly Dictionary<int, int> _pipelineManifestTouches = new();\n"
    "        private const int PipelineManifestMagic = 0x4D325057;\n"
    "        private const int PipelineManifestVersion = 1;\n"
    "        private const int MaxPipelineManifestEntries = 128;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private unsafe bool MergeInto(PipelineCache destination, ReadOnlySpan<PipelineCache> sources)\n",
    "        public PipelineUid[] LoadPipelineUids(int shaderKey)\n"
    "        {\n"
    "            lock (_pipelineManifestLock)\n"
    "            {\n"
    "                return GetPipelineManifestLocked(shaderKey).ToArray();\n"
    "            }\n"
    "        }\n\n"
    "        public void RecordPipelineUid(int shaderKey, PipelineUid uid)\n"
    "        {\n"
    "            if (_disposed || string.IsNullOrEmpty(_cacheDirectory))\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            lock (_pipelineManifestLock)\n"
    "            {\n"
    "                List<PipelineUid> entries = GetPipelineManifestLocked(shaderKey);\n\n"
    "                for (int index = 0; index < entries.Count; index++)\n"
    "                {\n"
    "                    PipelineUid existing = entries[index];\n"
    "                    if (existing.Equals(ref uid))\n"
    "                    {\n"
    "                        // Keep the manifest ordered by actual recent use, not first discovery.\n"
    "                        if (index != entries.Count - 1)\n"
    "                        {\n"
    "                            entries.RemoveAt(index);\n"
    "                            entries.Add(uid);\n"
    "                            _dirtyPipelineManifests.Add(shaderKey);\n"
    "                        }\n\n"
    "                        int touches = _pipelineManifestTouches.TryGetValue(shaderKey, out int count) ? count + 1 : 1;\n"
    "                        _pipelineManifestTouches[shaderKey] = touches;\n\n"
    "                        if ((touches & 7) == 0)\n"
    "                        {\n"
    "                            SavePipelineManifestLocked(shaderKey);\n"
    "                        }\n\n"
    "                        return;\n"
    "                    }\n"
    "                }\n\n"    "                if (entries.Count >= MaxPipelineManifestEntries)\n"
    "                {\n"
    "                    return;\n"
    "                }\n\n"
    "                entries.Add(uid);\n"
    "                _dirtyPipelineManifests.Add(shaderKey);\n\n"
    "                // Persist the first observation immediately, then checkpoint in small batches.\n"
    "                if (entries.Count == 1 || (entries.Count & 7) == 0)\n"
    "                {\n"
    "                    SavePipelineManifestLocked(shaderKey);\n"
    "                }\n"
    "            }\n"
    "        }\n\n"
    "        private List<PipelineUid> GetPipelineManifestLocked(int shaderKey)\n"
    "        {\n"
    "            if (_loadedPipelineManifests.Contains(shaderKey))\n"
    "            {\n"
    "                return _pipelineManifests[shaderKey];\n"
    "            }\n\n"
    "            List<PipelineUid> entries = new();\n"
    "            _loadedPipelineManifests.Add(shaderKey);\n\n"
    "            if (!string.IsNullOrEmpty(_cacheDirectory))\n"
    "            {\n"
    "                string path = Path.Combine(_cacheDirectory, $\"pipelines-{shaderKey:X8}.m2pw\");\n\n"
    "                if (File.Exists(path))\n"
    "                {\n"
    "                    try\n"
    "                    {\n"
    "                        using FileStream stream = new(path, FileMode.Open, FileAccess.Read, FileShare.Read);\n"
    "                        using BinaryReader reader = new(stream);\n"
    "                        int magic = reader.ReadInt32();\n"
    "                        int version = reader.ReadInt32();\n"
    "                        int recordSize = reader.ReadInt32();\n"
    "                        int count = reader.ReadInt32();\n"
    "                        PipelineUid sample = default;\n"
    "                        int expectedRecordSize = MemoryMarshal.AsBytes(MemoryMarshal.CreateReadOnlySpan(ref sample, 1)).Length;\n\n"
    "                        if (magic == PipelineManifestMagic && version == PipelineManifestVersion &&\n"
    "                            recordSize == expectedRecordSize && count >= 0 && count <= MaxPipelineManifestEntries &&\n"
    "                            stream.Length == 16L + (long)count * recordSize)\n"
    "                        {\n"
    "                            for (int index = 0; index < count; index++)\n"
    "                            {\n"
    "                                byte[] data = reader.ReadBytes(recordSize);\n"
    "                                if (data.Length != recordSize)\n"
    "                                {\n"
    "                                    throw new InvalidDataException(\"Truncated pipeline manifest\");\n"
    "                                }\n\n"
    "                                entries.Add(MemoryMarshal.Read<PipelineUid>(data));\n"
    "                            }\n"
    "                        }\n"
    "                        else\n"
    "                        {\n"
    "                            Logger.Warning?.PrintMsg(LogClass.Gpu, $\"Ignoring incompatible Vulkan pipeline manifest: {path}\");\n"
    "                        }\n"
    "                    }\n"
    "                    catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or ArgumentException)\n"
    "                    {\n"
    "                        Logger.Warning?.PrintMsg(LogClass.Gpu, $\"Failed to read Vulkan pipeline manifest: {exception.Message}\");\n"
    "                    }\n"
    "                }\n"
    "            }\n\n"
    "            _pipelineManifests.Add(shaderKey, entries);\n"
    "            return entries;\n"
    "        }\n\n"
    "        private void SavePipelineManifestLocked(int shaderKey)\n"
    "        {\n"
    "            if (string.IsNullOrEmpty(_cacheDirectory) || !_pipelineManifests.TryGetValue(shaderKey, out List<PipelineUid> entries))\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            string path = Path.Combine(_cacheDirectory, $\"pipelines-{shaderKey:X8}.m2pw\");\n"
    "            string temporaryPath = path + \".tmp\";\n\n"
    "            try\n"
    "            {\n"
    "                Directory.CreateDirectory(_cacheDirectory);\n"
    "                using (FileStream stream = new(temporaryPath, FileMode.Create, FileAccess.Write, FileShare.None))\n"
    "                using (BinaryWriter writer = new(stream))\n"
    "                {\n"
    "                    PipelineUid sample = default;\n"
    "                    int recordSize = MemoryMarshal.AsBytes(MemoryMarshal.CreateReadOnlySpan(ref sample, 1)).Length;\n"
    "                    writer.Write(PipelineManifestMagic);\n"
    "                    writer.Write(PipelineManifestVersion);\n"
    "                    writer.Write(recordSize);\n"
    "                    writer.Write(entries.Count);\n\n"
    "                    foreach (PipelineUid value in entries)\n"
    "                    {\n"
    "                        PipelineUid uid = value;\n"
    "                        writer.Write(MemoryMarshal.AsBytes(MemoryMarshal.CreateReadOnlySpan(ref uid, 1)).ToArray());\n"
    "                    }\n"
    "                }\n\n"
    "                File.Move(temporaryPath, path, true);\n"
    "                _dirtyPipelineManifests.Remove(shaderKey);\n"
    "            }\n"
    "            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)\n"
    "            {\n"
    "                Logger.Warning?.PrintMsg(LogClass.Gpu, $\"Failed to save Vulkan pipeline manifest: {exception.Message}\");\n"
    "                try { File.Delete(temporaryPath); } catch { }\n"
    "            }\n"
    "        }\n\n"
    "        private void SaveDirtyPipelineManifests()\n"
    "        {\n"
    "            lock (_pipelineManifestLock)\n"
    "            {\n"
    "                foreach (int shaderKey in new List<int>(_dirtyPipelineManifests))\n"
    "                {\n"
    "                    SavePipelineManifestLocked(shaderKey);\n"
    "                }\n"
    "            }\n"
    "        }\n\n"
    "        private unsafe bool MergeInto(PipelineCache destination, ReadOnlySpan<PipelineCache> sources)\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            _disposed = true;\n\n            foreach (CacheState state in _workerStates)",
    "            SaveDirtyPipelineManifests();\n"
    "            _disposed = true;\n\n"
    "            foreach (CacheState state in _workerStates)"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private readonly int _pipelineCacheKey;\n",
    "        private readonly int _pipelineCacheKey;\n"
    "        private static int _remainingRecordedPipelineWarmups = 96;\n"
    "        public int PipelineCacheKey => _pipelineCacheKey;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "                await pipelineCompileTask;\n",
    "                await pipelineCompileTask;\n"
    "                if (!IsCompute)\n"
    "                {\n"
    "                    QueueRecordedPipelineWarmup();\n"
    "                }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private Task RunBackgroundPipelineCompile(Action<PipelineCache> compileAction, bool highPriority, bool demanded = false)\n",
    "        private static bool IsPipelineRenderPassCompatible(PipelineUid candidate, PipelineUid reference)\n"
    "        {\n"
    "            int candidateColorCount = (int)((candidate.Id6 >> 8) & 0xFF);\n"
    "            int referenceColorCount = (int)((reference.Id6 >> 8) & 0xFF);\n"
    "            bool candidateHasDepth = (candidate.Id6 >> 63) != 0;\n"
    "            bool referenceHasDepth = (reference.Id6 >> 63) != 0;\n\n"
    "            if (candidateColorCount != referenceColorCount || candidateHasDepth != referenceHasDepth ||\n"
    "                (candidate.Id7 & 0xFFFFFFFF00000000UL) != (reference.Id7 & 0xFFFFFFFF00000000UL))\n"
    "            {\n"
    "                return false;\n"
    "            }\n\n"
    "            int attachmentCount = candidateColorCount + (candidateHasDepth ? 1 : 0);\n"
    "            return candidate.AttachmentFormats.AsSpan()[..attachmentCount].SequenceEqual(reference.AttachmentFormats.AsSpan()[..attachmentCount]);\n"
    "        }\n\n"
    "        private void QueueRecordedPipelineWarmup()\n"
    "        {\n"
    "            if (_disposed || _dummyRenderPass.Value.Handle == 0)\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            PipelineUid[] recorded = _gd.PipelineCacheManager.LoadPipelineUids(_pipelineCacheKey);\n"
    "            if (recorded.Length == 0)\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            PipelineState baselineState = _state.ToVulkanPipelineState(_gd);\n"
    "            PipelineUid baseline = baselineState.Internal;\n"
    "            baselineState.Dispose();\n"
    "            RenderPass renderPass = _dummyRenderPass.Value;\n"
    "            int queued = 0;\n"
    "            int examined = 0;\n"
    "            int skippedBaseline = 0;\n"
    "            int skippedIncompatible = 0;\n"
    "            int rejectedOrAlreadyQueued = 0;\n\n"
    "            // Replay most recently observed states first; the per-shader manifest is bounded.\n"
    "            for (int index = recorded.Length - 1; index >= 0 && queued < 8; index--)\n"
    "            {\n"
    "                PipelineUid key = recorded[index];\n"
    "                examined++;\n"
    "                if (key.Equals(ref baseline))\n"
    "                {\n"
    "                    skippedBaseline++;\n"
    "                    continue;\n"
    "                }\n"
    "                if (!IsPipelineRenderPassCompatible(key, baseline))\n"
    "                {\n"
    "                    skippedIncompatible++;\n"
    "                    continue;\n"
    "                }\n\n"
    "                PipelineState state = new();\n"
    "                state.Initialize();\n"
    "                state.Internal = key;\n"
    "                state.StagesCount = (uint)_shaders.Length;\n"
    "                state.PipelineLayout = PipelineLayout;\n"
    "                state.HasTessellationControlShader = HasTessellationControlShader;\n\n"
    "                for (int stage = 0; stage < _shaders.Length; stage++)\n"
    "                {\n"
    "                    state.Stages[stage] = _shaders[stage].GetInfo();\n"
    "                }\n\n"
    "                if (Interlocked.Decrement(ref _remainingRecordedPipelineWarmups) < 0)\n"
    "                {\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);\n"
    "                    state.Dispose();\n"
    "                    break;\n"
    "                }\n\n"
    "                if (QueueCapturedPipeline(state.Clone(), renderPass, key))\n"
    "                {\n"
    "                    queued++;\n"
    "                }\n"
    "                else\n"
    "                {\n"
    "                    rejectedOrAlreadyQueued++;\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);\n"
    "                }\n\n"
    "                state.Dispose();\n"
    "            }\n\n"
    "            if (examined != 0)\n"
    "            {\n"
    "                Logger.Notice.PrintMsg(LogClass.Gpu,\n"
    "                    $\"DIAGNOSTICS: pipeline warm-up scan shader={_pipelineCacheKey:X8}, manifest={recorded.Length}, examined={examined}, queued={queued}, baseline-skip={skippedBaseline}, incompatible-skip={skippedIncompatible}, already-present-or-rejected={rejectedOrAlreadyQueued}, global-budget-remaining={Math.Max(0, Interlocked.CompareExchange(ref _remainingRecordedPipelineWarmups, 0, 0))}.\");\n"
    "            }\n"
    "        }\n\n"
    "        private bool QueueCapturedPipeline(PipelineState state, RenderPass renderPass, PipelineUid key)\n"
    "        {\n"
    "            lock (_pipelineCacheLock)\n"
    "            {\n"
    "                if (_disposed ||\n"
    "                    (_graphicsPipelineCache != null && _graphicsPipelineCache.TryGetValue(ref key, out _)) ||\n"
    "                    (_graphicsPipelineBackgroundQueue != null && _graphicsPipelineBackgroundQueue.TryGetValue(ref key, out _)))\n"
    "                {\n"
    "                    state.Dispose();\n"
    "                    return false;\n"
    "                }\n\n"
    "                Task task = CompileCapturedPipeline(state, renderPass, key);\n"
    "                (_graphicsPipelineBackgroundQueue ??= new()).Add(ref key, task);\n"
    "            }\n\n"
    "            return true;\n"
    "        }\n\n"
    "        private async Task CompileCapturedPipeline(PipelineState state, RenderPass renderPass, PipelineUid key)\n"
    "        {\n"
    "            try\n"
    "            {\n"
    "                await RunBackgroundPipelineCompile(pipelineCache =>\n"
    "                {\n"
    "                    state.CreateGraphicsPipeline(\n"
    "                        _gd,\n"
    "                        _device,\n"
    "                        this,\n"
    "                        pipelineCache,\n"
    "                        renderPass,\n"
    "                        throwOnError: false,\n"
    "                        cachePipelineFailure: false);\n"
    "                }, highPriority: false);\n"
    "            }\n"
    "            catch (Exception exception)\n"
    "            {\n"
    "                Logger.Debug?.PrintMsg(LogClass.Gpu, $\"Captured graphics pipeline warm-up failed: {exception.Message}\");\n"
    "            }\n"
    "            finally\n"
    "            {\n"
    "                state.Dispose();\n"
    "                lock (_pipelineCacheLock)\n"
    "                {\n"
    "                    _graphicsPipelineBackgroundQueue?.Remove(ref key);\n"
    "                }\n"
    "            }\n"
    "        }\n\n"
    "        private Task RunBackgroundPipelineCompile(Action<PipelineCache> compileAction, bool highPriority, bool demanded = false)\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    "            pipeline = new Auto<DisposablePipeline>(new DisposablePipeline(gd.Api, device, pipelineHandle));\n\n"
    "            return program.AddGraphicsPipeline(ref Internal, pipeline);",
    "            pipeline = new Auto<DisposablePipeline>(new DisposablePipeline(gd.Api, device, pipelineHandle));\n"
    "            gd.PipelineCacheManager.RecordPipelineUid(program.PipelineCacheKey, Internal);\n\n"
    "            return program.AddGraphicsPipeline(ref Internal, pipeline);"
)

# Patch 12 removed: per-command Stopwatch instrumentation was too intrusive for performance testing.

# Patch 13: low-overhead sampled profiling of guest GPFIFO command-buffer processing.
# Sample one command buffer in 64, aggregate over five-second windows, and leave
# command execution order and synchronization unchanged.
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs",
    "using Ryujinx.Graphics.Gpu.Memory;\nusing System;",
    "using Ryujinx.Common.Logging;\nusing Ryujinx.Graphics.Gpu.Memory;\nusing System;\nusing System.Diagnostics;"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs",
    "        private bool _interrupt;\n        private int _flushSkips;",
    "        private bool _interrupt;\n        private int _flushSkips;\n        private int _diagnosticSampleIndex;\n        private long _diagnosticWindowStart;\n        private long _diagnosticSampleTicks;\n        private long _diagnosticMaxSampleTicks;\n        private long _diagnosticSampleWords;\n        private int _diagnosticSamples;\n        private int _diagnosticCommandBuffers;"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs",
    """                entry.Processor.Process(entry.EntryAddress, words);
            }

            _interrupt = false;""",
    """                bool sample = (++_diagnosticSampleIndex & 63) == 0;
                long sampleStart = sample ? Stopwatch.GetTimestamp() : 0;

                entry.Processor.Process(entry.EntryAddress, words);

                if (sample)
                {
                    long elapsed = Stopwatch.GetTimestamp() - sampleStart;
                    _diagnosticSampleTicks += elapsed;
                    _diagnosticSampleWords += words.Length;
                    _diagnosticSamples++;
                    _diagnosticCommandBuffers++;

                    if (elapsed > _diagnosticMaxSampleTicks)
                    {
                        _diagnosticMaxSampleTicks = elapsed;
                    }
                }

                long now = Stopwatch.GetTimestamp();

                if (_diagnosticWindowStart == 0)
                {
                    _diagnosticWindowStart = now;
                }
                else if (now - _diagnosticWindowStart >= Stopwatch.Frequency * 5)
                {
                    if (_diagnosticSamples > 0)
                    {
                        double averageMs = _diagnosticSampleTicks * 1000.0 / Stopwatch.Frequency / _diagnosticSamples;
                        double maxMs = _diagnosticMaxSampleTicks * 1000.0 / Stopwatch.Frequency;

                        Logger.Notice.PrintMsg(LogClass.Gpu,
                            $"DIAGNOSTICS: GPFIFO sampled Process avg={averageMs:F3} ms, max={maxMs:F3} ms, sampled-buffers={_diagnosticCommandBuffers}, sampled-words={_diagnosticSampleWords} per {Stopwatch.GetElapsedTime(_diagnosticWindowStart).TotalSeconds:F1} s.");
                    }

                    _diagnosticWindowStart = now;
                    _diagnosticSampleTicks = 0;
                    _diagnosticMaxSampleTicks = 0;
                    _diagnosticSampleWords = 0;
                    _diagnosticSamples = 0;
                    _diagnosticCommandBuffers = 0;
                }
            }

            _interrupt = false;"""
)
# Warm-up budget is set by the ShaderCollection insertion above.


# Patch 14: synchronize Vulkan texture-to-buffer readback copies.
# Missing transfer-write visibility on the destination buffer can leave readback
# consumers observing stale/undefined data. This is the upstream class of fix
# associated with BOTW white-water regressions; keep the barriers scoped to the
# exact mip range and only on image-to-buffer copies.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    "                if (to)\n                {\n                    _gd.Api.CmdCopyImageToBuffer(commandBuffer, image, ImageLayout.General, buffer, 1, in region);\n                }\n                else\n                {\n                    _gd.Api.CmdCopyBufferToImage(commandBuffer, buffer, image, ImageLayout.General, 1, in region);\n                }\n\n                offset += mipSize;",
    "                if (to)\n                {\n                    // The texture readback writes into a buffer that may also be consumed by\n                    // other GPU commands. Explicitly order prior buffer accesses before the copy\n                    // and make the copied bytes visible to subsequent GPU consumers.\n                    BufferHolder.InsertBufferBarrier(\n                        _gd,\n                        commandBuffer,\n                        buffer,\n                        BufferHolder.DefaultAccessFlags,\n                        AccessFlags.TransferWriteBit,\n                        PipelineStageFlags.AllCommandsBit,\n                        PipelineStageFlags.TransferBit,\n                        offset,\n                        mipSize);\n\n                    _gd.Api.CmdCopyImageToBuffer(commandBuffer, image, ImageLayout.General, buffer, 1, in region);\n\n                    BufferHolder.InsertBufferBarrier(\n                        _gd,\n                        commandBuffer,\n                        buffer,\n                        AccessFlags.TransferWriteBit,\n                        BufferHolder.DefaultAccessFlags,\n                        PipelineStageFlags.TransferBit,\n                        PipelineStageFlags.AllCommandsBit,\n                        offset,\n                        mipSize);\n                }\n                else\n                {\n                    _gd.Api.CmdCopyBufferToImage(commandBuffer, buffer, image, ImageLayout.General, 1, in region);\n                }\n\n                offset += mipSize;"
)

# Fail the CI build if any requested performance patch did not land in source.
def assert_contains(path, expected):
    content = (ROOT / path).read_text(encoding="utf-8")
    if expected not in content:
        raise SystemExit(f"PATCH VERIFICATION FAILED in {path}: missing {expected!r}")

def assert_absent(path, unexpected):
    content = (ROOT / path).read_text(encoding="utf-8")
    if unexpected in content:
        raise SystemExit(f"PATCH VERIFICATION FAILED in {path}: unexpected old value {unexpected!r}")

# Patch 15: demand-first, CPU-efficient compilation policy for Apple unified-memory devices.
# Keep two dedicated high-priority demand workers, but serialize speculative pipeline
# warm-up and shader-module compilation. This reduces CPU contention with the guest CPU
# and render loop while retaining parallel capacity for urgent pipeline requests.
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", '_shaderQueue = new("Shader", 1, demandWorkerCount: 0);')
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", '_pipelineQueue = new("Pipeline", 1, demandWorkerCount: PipelineDemandWorkerCount);')
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "Priority = index == 0 ? ThreadPriority.AboveNormal : ThreadPriority.Normal,")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "_remainingRecordedPipelineWarmups = 96;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "queued < 8")

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "MinimumWorkerCacheBudget = 64L * 1024 * 1024;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "RecycleBudgetMultiplierNumerator = 5;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "RecycleBudgetMultiplierDenominator = 2;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "long maxSnapshotBytes = budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "DIAGNOSTICS: Vulkan cache policy minimum-worker=")
assert_absent("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "MinimumWorkerCacheBudget = 96L * 1024 * 1024;")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "private const int PipelineDemandWorkerCount = 2;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "public const long MaxSkippedDrawMs = 1000;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "public const int SkippedTooLongWaitMs = 300;")
assert_absent("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "MaxSkippedDrawMs = 250;")

assert_contains("src/Ryujinx.Library/Window/WindowBase.cs", "process-avg-ms=")
assert_contains("src/Ryujinx.Library/Window/WindowBase.cs", "fifo-wait-avg-ms=")
assert_contains("src/Ryujinx.Library/Window/WindowBase.cs", "present-avg-ms=")

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public PipelineUid[] LoadPipelineUids(int shaderKey)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public void RecordPipelineUid(int shaderKey, PipelineUid uid)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "PipelineManifestMagic = 0x4D325057;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "public int PipelineCacheKey => _pipelineCacheKey;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "QueueRecordedPipelineWarmup();")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "_remainingRecordedPipelineWarmups = 96;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "queued < 8")
assert_absent("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "_remainingRecordedPipelineWarmups = 512;")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "Interlocked.Decrement(ref _remainingRecordedPipelineWarmups)")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "highPriority: false")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineState.cs", "RecordPipelineUid(program.PipelineCacheKey, Internal);")
assert_contains("src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs", "DIAGNOSTICS: GPFIFO sampled Process")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "IsPipelineRenderPassCompatible")
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureStorage.cs", "BufferHolder.DefaultAccessFlags")
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureStorage.cs", "AccessFlags.TransferWriteBit")


print("Applied MeloNX 2.7 experimental identity and startup/CPU/GPU diagnostics patches.")


# Patch 18: widen recorded-pipeline warm-up coverage across shader programs.
# Runtime telemetry showed that two entries per shader let the first 48 eligible
# programs consume the 96-entry budget. One recent compatible entry per program
# doubles shader-program coverage without increasing background compile pressure.
# Each collection still scans only once, and the global budget remains bounded.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private static int _remainingRecordedPipelineWarmups = 96;\n"
    "        public int PipelineCacheKey => _pipelineCacheKey;\n",
    "        private static int _remainingRecordedPipelineWarmups = 96;\n"
    "        private const int MaxRecordedPipelineWarmupsPerShader = 1;\n"
    "        private static readonly object _recordedPipelineWarmupLock = new();\n"
    "        private static readonly Dictionary<int, int> _recordedPipelineWarmupsByShader = new();\n"
    "        private int _recordedPipelineWarmupAttempted;\n"
    "        public int PipelineCacheKey => _pipelineCacheKey;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private void QueueRecordedPipelineWarmup()\n",
    "        private bool TryReserveRecordedPipelineWarmupForShader()\n"
    "        {\n"
    "            lock (_recordedPipelineWarmupLock)\n"
    "            {\n"
    "                int count = _recordedPipelineWarmupsByShader.TryGetValue(_pipelineCacheKey, out int current) ? current : 0;\n"
    "                if (count >= MaxRecordedPipelineWarmupsPerShader)\n"
    "                {\n"
    "                    return false;\n"
    "                }\n\n"
    "                _recordedPipelineWarmupsByShader[_pipelineCacheKey] = count + 1;\n"
    "                return true;\n"
    "            }\n"
    "        }\n\n"
    "        private void ReleaseRecordedPipelineWarmupForShader()\n"
    "        {\n"
    "            lock (_recordedPipelineWarmupLock)\n"
    "            {\n"
    "                if (_recordedPipelineWarmupsByShader.TryGetValue(_pipelineCacheKey, out int count))\n"
    "                {\n"
    "                    if (count <= 1)\n"
    "                    {\n"
    "                        _recordedPipelineWarmupsByShader.Remove(_pipelineCacheKey);\n"
    "                    }\n"
    "                    else\n"
    "                    {\n"
    "                        _recordedPipelineWarmupsByShader[_pipelineCacheKey] = count - 1;\n"
    "                    }\n"
    "                }\n"
    "            }\n"
    "        }\n\n"
    "        private void QueueRecordedPipelineWarmup()\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "            if (_disposed || _dummyRenderPass.Value.Handle == 0)\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            PipelineUid[] recorded = _gd.PipelineCacheManager.LoadPipelineUids(_pipelineCacheKey);",
    "            if (_disposed || _dummyRenderPass.Value.Handle == 0 ||\n"
    "                Interlocked.CompareExchange(ref _remainingRecordedPipelineWarmups, 0, 0) <= 0 ||\n"
    "                Interlocked.Exchange(ref _recordedPipelineWarmupAttempted, 1) != 0)\n"
    "            {\n"
    "                return;\n"
    "            }\n\n"
    "            PipelineUid[] recorded = _gd.PipelineCacheManager.LoadPipelineUids(_pipelineCacheKey);"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "            for (int index = recorded.Length - 1; index >= 0 && queued < 8; index--)",
    "            for (int index = recorded.Length - 1; index >= 0 && queued < MaxRecordedPipelineWarmupsPerShader; index--)"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "                if (Interlocked.Decrement(ref _remainingRecordedPipelineWarmups) < 0)\n"
    "                {\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);\n"
    "                    state.Dispose();\n"
    "                    break;\n"
    "                }",
    "                if (!TryReserveRecordedPipelineWarmupForShader())\n"
    "                {\n"
    "                    state.Dispose();\n"
    "                    break;\n"
    "                }\n\n"
    "                if (Interlocked.Decrement(ref _remainingRecordedPipelineWarmups) < 0)\n"
    "                {\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);\n"
    "                    ReleaseRecordedPipelineWarmupForShader();\n"
    "                    state.Dispose();\n"
    "                    break;\n"
    "                }"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "                    rejectedOrAlreadyQueued++;\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);",
    "                    rejectedOrAlreadyQueued++;\n"
    "                    Interlocked.Increment(ref _remainingRecordedPipelineWarmups);\n"
    "                    ReleaseRecordedPipelineWarmupForShader();"
)


# Patch 19: reduce cache-shard contention without blocking compilation workers.
# Keep the stable shader-to-cache mapping as the first choice. If that shard is
# busy, try the remaining shards non-blockingly before falling back to an uncached
# Vulkan compile. This preserves reusable pipeline data under transient contention.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private bool _disposed;\n        private int _warnedMainCacheOverBudget;",
    "        private bool _disposed;\n"
    "        private int _warnedMainCacheOverBudget;\n"
    "        private long _workerCacheFallbackCount;\n"
    "        private long _uncachedWorkerCacheFallbackCount;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            int index = (int)((uint)cacheKey % (uint)_workerStates.Length);
            object cacheLock = _workerLocks[index];

            if (!Monitor.TryEnter(cacheLock))
            {
                action(default);

                return;
            }

            try
            {
                action(_workerStates[index].Cache);
                NotifyWorkerPipelineCreated(index);
            }
            finally
            {
                Monitor.Exit(cacheLock);
            }""",
    """            int preferredIndex = (int)((uint)cacheKey % (uint)_workerStates.Length);

            // Never wait for a cache shard on a compilation worker. Try the preferred
            // shard first, then another idle shard, and only compile uncached if all
            // shards are currently in use.
            for (int offset = 0; offset < _workerStates.Length; offset++)
            {
                int index = (preferredIndex + offset) % _workerStates.Length;
                object cacheLock = _workerLocks[index];

                if (!Monitor.TryEnter(cacheLock))
                {
                    continue;
                }

                try
                {
                    action(_workerStates[index].Cache);
                    NotifyWorkerPipelineCreated(index);

                    if (offset != 0)
                    {
                        Interlocked.Increment(ref _workerCacheFallbackCount);
                    }

                    return;
                }
                finally
                {
                    Monitor.Exit(cacheLock);
                }
            }

            Interlocked.Increment(ref _uncachedWorkerCacheFallbackCount);
            action(default);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        public void MergeAndSave()\n        {\n            ObjectDisposedException.ThrowIf(_disposed, this);",
    "        public void MergeAndSave()\n"
    "        {\n"
    "            ObjectDisposedException.ThrowIf(_disposed, this);\n"
    "            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: worker cache routing preferred-shard-busy-fallbacks={Interlocked.Read(ref _workerCacheFallbackCount)}, all-shards-busy-uncached={Interlocked.Read(ref _uncachedWorkerCacheFallbackCount)}.\");"
)

# Patch 20: keep one urgent lane at AboveNormal and the second at Normal.
# Both lanes remain demand-only; the lower-priority lane adds throughput without
# allowing two permanently elevated-priority workers to compete with gameplay.
# Verify the additional cache-routing and demand-priority optimizations landed.
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "preferredIndex + offset")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "_workerCacheFallbackCount")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "_uncachedWorkerCacheFallbackCount")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "all-shards-busy-uncached=")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "index == 0 ? ThreadPriority.AboveNormal : ThreadPriority.Normal")

# Patch 21: the 2.25x experiment (save and recycle at the same 144 MiB) recycled often.
# Patch 28/30 instead saves up to 2.5x (160 MiB) and only recycles past 5x (320 MiB).
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "RecycleBudgetMultiplierNumerator = 5;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "RecycleBudgetMultiplierDenominator = 2;")

# Emit cache-shard fallback telemetry when it happens, not only during final save.
# A running gameplay log can now prove whether preferred-shard contention is real.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "                    if (offset != 0)\n"
    "                    {\n"
    "                        Interlocked.Increment(ref _workerCacheFallbackCount);\n"
    "                    }",
    "                    if (offset != 0)\n"
    "                    {\n"
    "                        long fallbackCount = Interlocked.Increment(ref _workerCacheFallbackCount);\n"
    "                        if ((fallbackCount & 15) == 1)\n"
    "                        {\n"
    "                            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: worker cache fallback count={fallbackCount}, preferred-shard-busy; used shard {index} instead.\");\n"
    "                        }\n"
    "                    }"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            Interlocked.Increment(ref _uncachedWorkerCacheFallbackCount);\n"
    "            action(default);",
    "            long uncachedFallbackCount = Interlocked.Increment(ref _uncachedWorkerCacheFallbackCount);\n"
    "            if ((uncachedFallbackCount & 15) == 1)\n"
    "            {\n"
    "                Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: worker cache uncached fallback count={uncachedFallbackCount}; all shards busy.\");\n"
    "            }\n"
    "            action(default);"
)

# Patch 22 rollback: retain the two-worker demand scheduler. Build 109's third
# demand worker increased contention without reducing queue latency in BOTW 1.9.0.
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "PipelineDemandWorkerCount = 2;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "worker cache fallback count=")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "worker cache uncached fallback count=")


# Patch 23: expose the existing backend-threading control in both global and
# per-game graphics settings. This is an opt-in experiment, not an FPS guarantee:
# Auto delegates to the renderer, Off disables backend threading, and On forces it.
# It does not alter the validated M2 pipeline/cache scheduler.
for settings_path in (
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    "src/MeloNX/MeloNX/UI/Main/Settings/PerGameSettings.swift",
):
    replace_once(
        settings_path,
        "            // Display Toggles\n            Section(\"Display\") {",
        "            // Experimental Performance\n"
        "            Section {\n"
        "                Picker(\"Backend Threading\", selection: config.backendThreading) {\n"
        "                    ForEach(BackendThreading.allCases) { mode in\n"
        "                        Text(mode.displayName).tag(mode)\n"
        "                    }\n"
        "                }\n"
        "                .pickerStyle(.menu)\n"
        "            } header: {\n"
        "                Text(\"Experimental Performance\")\n"
        "            } footer: {\n"
        "                Text(\"Experimental renderer scheduling option. Auto uses the renderer default; Off disables backend threading; On forces it. Results vary by game and device. Change one option at a time.\")\n"
        "            }\n\n"
        "            // Display Toggles\n            Section(\"Display\") {"
    )

assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", 'Text("Experimental Performance")')
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", 'Picker("Backend Threading", selection: config.backendThreading)')
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/PerGameSettings.swift", 'Text("Experimental Performance")')
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/PerGameSettings.swift", 'Picker("Backend Threading", selection: config.backendThreading)')


# Patch 24: distribute cache-shard fallback probes while preserving stable affinity.
# Always try the shader's stable preferred shard first. If it is busy, rotate the
# first fallback probe across the other shards so concurrent workers do not all
# stampede the same next shard. Never block a compilation worker on a cache lock.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private long _workerCacheFallbackCount;\n"
    "        private long _uncachedWorkerCacheFallbackCount;",
    "        private long _workerCacheFallbackCount;\n"
    "        private long _uncachedWorkerCacheFallbackCount;\n"
    "        private long _workerCacheProbeCursor;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            int preferredIndex = (int)((uint)cacheKey % (uint)_workerStates.Length);

            // Never wait for a cache shard on a compilation worker. Try the preferred
            // shard first, then another idle shard, and only compile uncached if all
            // shards are currently in use.
            for (int offset = 0; offset < _workerStates.Length; offset++)
            {
                int index = (preferredIndex + offset) % _workerStates.Length;
                object cacheLock = _workerLocks[index];

                if (!Monitor.TryEnter(cacheLock))
                {
                    continue;
                }

                try
                {
                    action(_workerStates[index].Cache);
                    NotifyWorkerPipelineCreated(index);

                    if (offset != 0)
                    {
                        long fallbackCount = Interlocked.Increment(ref _workerCacheFallbackCount);
                        if ((fallbackCount & 15) == 1)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: worker cache fallback count={fallbackCount}, preferred-shard-busy; used shard {index} instead.");
                        }
                    }

                    return;
                }
                finally
                {
                    Monitor.Exit(cacheLock);
                }
            }

            long uncachedFallbackCount = Interlocked.Increment(ref _uncachedWorkerCacheFallbackCount);
            if ((uncachedFallbackCount & 15) == 1)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: worker cache uncached fallback count={uncachedFallbackCount}; all shards busy.");
            }
            action(default);""",
    """            int preferredIndex = (int)((uint)cacheKey % (uint)_workerStates.Length);
            object preferredLock = _workerLocks[preferredIndex];

            // Preserve stable shader-to-cache affinity whenever its preferred shard is free.
            if (Monitor.TryEnter(preferredLock))
            {
                try
                {
                    action(_workerStates[preferredIndex].Cache);
                    NotifyWorkerPipelineCreated(preferredIndex);
                    return;
                }
                finally
                {
                    Monitor.Exit(preferredLock);
                }
            }

            // A busy preferred shard is not a reason to block a compiler. Rotate the
            // first alternate probe across launches/work items to spread fallback traffic.
            int workerCount = _workerStates.Length;
            if (workerCount > 1)
            {
                int startOffset = 1 + (int)((uint)Interlocked.Increment(ref _workerCacheProbeCursor) % (uint)(workerCount - 1));

                for (int offset = 0; offset < workerCount - 1; offset++)
                {
                    int index = (preferredIndex + startOffset + offset) % workerCount;
                    object cacheLock = _workerLocks[index];

                    if (!Monitor.TryEnter(cacheLock))
                    {
                        continue;
                    }

                    try
                    {
                        action(_workerStates[index].Cache);
                        NotifyWorkerPipelineCreated(index);

                        long fallbackCount = Interlocked.Increment(ref _workerCacheFallbackCount);
                        if ((fallbackCount & 15) == 1)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: worker cache fallback count={fallbackCount}, preferred-shard-busy; used shard {index} instead.");
                        }

                        return;
                    }
                    finally
                    {
                        Monitor.Exit(cacheLock);
                    }
                }
            }

            long uncachedFallbackCount = Interlocked.Increment(ref _uncachedWorkerCacheFallbackCount);
            if ((uncachedFallbackCount & 15) == 1)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: worker cache uncached fallback count={uncachedFallbackCount}; all shards busy.");
            }
            action(default);"""
)

# Patch 25: give a second dedicated demand lane elevated priority and measure queue delay.
# Keep one demand lane at Normal as a safety valve. Queue-wait telemetry separates
# scheduler backlog from time spent inside the native Vulkan pipeline compiler.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "using System;\nusing System.Collections.Generic;",
    "using System;\nusing System.Diagnostics;\nusing Ryujinx.Common.Logging;\nusing System.Collections.Generic;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                public bool Demanded { get; set; }\n",
    "                public bool Demanded { get; set; }\n"
    "                public long EnqueuedTimestamp { get; set; }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                public void Execute(int workerIndex)
                {
                    try
                    {
                        _action(workerIndex);""",
    """                public void Execute(int workerIndex)
                {
                    if (Demanded)
                    {
                        double queueWaitMs = Stopwatch.GetElapsedTime(EnqueuedTimestamp).TotalMilliseconds;
                        if (queueWaitMs >= 10)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: demanded pipeline queue wait {queueWaitMs:F1} ms (worker {workerIndex}).");
                        }
                    }

                    try
                    {
                        _action(workerIndex);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                item.Demanded = demanded;\n                item.Node = queue.AddLast(item);",
    "                item.Demanded = demanded;\n"
    "                item.EnqueuedTimestamp = Stopwatch.GetTimestamp();\n"
    "                item.Node = queue.AddLast(item);"
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "private long _workerCacheProbeCursor;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "startOffset = 1 +")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "demanded pipeline queue wait")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "EnqueuedTimestamp = Stopwatch.GetTimestamp();")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "Priority = index == 0 ? ThreadPriority.AboveNormal : ThreadPriority.Normal,")


# Patch 26/28: decouple worker-cache recycling from the persistence window.
# Snapshots are capped at budget * 5/2 (160 MiB per worker), but an in-memory cache is
# only recycled past budget * 5 (320 MiB; Patch 30). Between the two, the cache keeps its compiled
# pipelines live and is not persisted; the previous snapshot stands.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private const int RecycleBudgetMultiplierDenominator = 2;",
    "        private const int RecycleBudgetMultiplierDenominator = 2;\n"
    "        private const int RecycleThresholdMultiplier = 5;"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                if (allowRecycle)
                {
                    Recycle(state, size);
                }

                return;
            }""",
    """            if (size > state.Budget * RecycleThresholdMultiplier)
            {
                if (allowRecycle)
                {
                    Recycle(state, size);
                }

                return;
            }

            // Past the persistence window but under the recycle threshold: keep the cache
            // live, but do not persist it; the previous snapshot stands.
            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                return;
            }"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "private const int RecycleThresholdMultiplier = 5;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (size > state.Budget * RecycleThresholdMultiplier)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "long maxSnapshotBytes = budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "recycle-threshold=")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "max-skipped-draw-ms={ShaderCollection.MaxSkippedDrawMs}")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "skipped-too-long-wait-ms={ShaderCollection.SkippedTooLongWaitMs}")


# Patch 29: do not rewrite an unchanged worker cache snapshot.
# Build 115 logged 29 checkpoints in the first 23 s, many byte-identical to the
# previous save (worker 1: 96.32 MiB five times), ~3.5 GB of writes on compile
# threads during the startup burst. Maintain() saved whenever size >= the persisted
# size, and over-budget caches bypass the minimum save interval. Only save when the
# cache has grown past what is on disk. Report save duration on the checkpoint line.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            if (size < state.PersistedBytes)
            {
                return;
            }

            SaveCache(state, size, force);""",
    """            // A snapshot of the same size holds the same pipelines; rewriting it costs a
            // full-file write on a compile thread for no gain.
            if (size <= state.PersistedBytes)
            {
                return;
            }

            SaveCache(state, size, force);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            string temporaryPath = state.Path + ".tmp";
            long written;""",
    """            string temporaryPath = state.Path + ".tmp";
            long written;
            long diagnosticSaveStart = System.Diagnostics.Stopwatch.GetTimestamp();"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """pipeline cache {(final ? "saved" : "checkpointed")}: {FormatSize(written)}.";""",
    """pipeline cache {(final ? "saved" : "checkpointed")}: {FormatSize(written)} in {System.Diagnostics.Stopwatch.GetElapsedTime(diagnosticSaveStart).TotalMilliseconds:F0} ms.";"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (size <= state.PersistedBytes)")
assert_absent("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (size < state.PersistedBytes)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "long diagnosticSaveStart = System.Diagnostics.Stopwatch.GetTimestamp();")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "GetElapsedTime(diagnosticSaveStart).TotalMilliseconds:F0} ms.")


# Patch 30: stop recycling worker caches during the startup burst, and measure them.
# Build 116 (second launch) loaded ~156-160 MiB snapshots, then recycled shards to
# empty at 6-28 s once they passed 192 MiB, discarding the loaded snapshot mid-burst:
# startup slow compiles rose to 1,598. The recycle threshold is now 5x (320 MiB, set in
# Patch 26 above). Log each shard's live size every 16 MiB past the persistence window,
# so the true size of BOTW's startup working set is visible in device logs.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            public bool WarnedOverBudget;\n",
    "            public bool WarnedOverBudget;\n"
    "            public long DiagnosticReportedBytes;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            // Past the persistence window but under the recycle threshold: keep the cache
            // live, but do not persist it; the previous snapshot stands.
            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                return;
            }""",
    """            // Past the persistence window but under the recycle threshold: keep the cache
            // live, but do not persist it; the previous snapshot stands.
            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                if (size >= state.DiagnosticReportedBytes + 16L * 1024 * 1024)
                {
                    state.DiagnosticReportedBytes = size;
                    Logger.Notice.PrintMsg(
                        LogClass.Gpu,
                        $"DIAGNOSTICS: Vulkan {state.Description} pipeline cache live at {FormatSize(size)} " +
                        $"({state.PipelineCount} pipelines since load), past the " +
                        $"{FormatSize(state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)} persistence window; " +
                        $"recycle at {FormatSize(state.Budget * RecycleThresholdMultiplier)}.");
                }

                return;
            }"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            state.WarnedOverBudget = false;\n",
    "            state.WarnedOverBudget = false;\n"
    "            state.DiagnosticReportedBytes = 0;\n"
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "private const int RecycleThresholdMultiplier = 5;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public long DiagnosticReportedBytes;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "pipeline cache live at")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "state.DiagnosticReportedBytes = 0;")


# Patch 31: freeze a full worker cache instead of recycling it.
# Build 117 (41 min) recycled four shards at 4:53-7:24 once they passed 320 MiB, with
# 100-240 ms frame spikes next to each recycle. By then the startup pipelines are live
# objects, so a shard's later hits are rare; emptying it only adds a 320 MiB destroy and
# rebuild on a compile thread. At the threshold, mark the shard full and leave it in
# place: new pipelines for that shard compile uncached (fallback never writes into a full
# shard), so it stops growing and memory stays capped at 5x (320 MiB) per worker.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            public long DiagnosticReportedBytes;\n",
    "            public long DiagnosticReportedBytes;\n"
    "            public volatile bool Full;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            if (size > state.Budget * RecycleThresholdMultiplier)
            {
                if (allowRecycle)
                {
                    Recycle(state, size);
                }

                return;
            }""",
    """            if (size > state.Budget * RecycleThresholdMultiplier)
            {
                if (allowRecycle && !state.Full)
                {
                    state.Full = true;
                    Logger.Notice.PrintMsg(
                        LogClass.Gpu,
                        $"DIAGNOSTICS: Vulkan {state.Description} pipeline cache full at {FormatSize(size)} " +
                        $"({state.PipelineCount} pipelines since load); keeping it, further pipelines for this shard compile uncached.");
                }

                return;
            }"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "            object preferredLock = _workerLocks[preferredIndex];\n",
    "            object preferredLock = _workerLocks[preferredIndex];\n\n"
    "            // A full shard is not destroyed (Build 117 recycles sat next to frame spikes);\n"
    "            // work for it compiles uncached so the shard stops growing.\n"
    "            if (_workerStates[preferredIndex].Full)\n"
    "            {\n"
    "                long fullCount = Interlocked.Increment(ref _fullShardUncachedCount);\n"
    "                if ((fullCount & 63) == 1)\n"
    "                {\n"
    "                    Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: worker cache full-shard uncached count={fullCount} (shard {preferredIndex}).\");\n"
    "                }\n\n"
    "                action(default);\n"
    "                return;\n"
    "            }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "                    object cacheLock = _workerLocks[index];\n",
    "                    object cacheLock = _workerLocks[index];\n\n"
    "                    if (_workerStates[index].Full)\n"
    "                    {\n"
    "                        continue;\n"
    "                    }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private long _workerCacheProbeCursor;",
    "        private long _workerCacheProbeCursor;\n"
    "        private long _fullShardUncachedCount;"
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public volatile bool Full;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "pipeline cache full at")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (_workerStates[preferredIndex].Full)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (_workerStates[index].Full)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "full-shard uncached count=")
assert_absent("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "                    Recycle(state, size);")


# Patch 32: give demanded shader-module compiles their own lane.
# Patch 8 removed the shader queue's demand thread, assuming it had no demanded work,
# but PromoteBackgroundCompilation() promotes shader modules into the shader demand
# queue. Those then waited behind speculative work on the single Lowest-priority shader
# worker, while the GPU thread skipped draws (Build 118: all 10 skipped-too-long reports
# at 1:16-1:26). Add one demand-only shader thread at Normal priority; the pipeline
# queue's lead demand lane stays AboveNormal.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            // The shader queue has no demanded pipeline work. Reassign its otherwise-idle demand-only
            // thread to the pipeline queue, where a second urgent lane reduces demand backlog.
            // Keep compilation concurrency deliberately small on unified-memory mobile devices.
            // One shader worker and one speculative pipeline worker leave CPU headroom for the
            // emulated guest and render thread; the two dedicated demand lanes remain available.
            _shaderQueue = new("Shader", 1, demandWorkerCount: 0);""",
    """            // Keep compilation concurrency deliberately small on unified-memory mobile devices.
            // One speculative worker per queue leaves CPU headroom for the emulated guest and
            // render thread. Demanded shader modules (promoted when the GPU thread needs a
            // program) get one Normal-priority lane; pipelines keep two demand lanes.
            _shaderQueue = new("Shader", 1, demandWorkerCount: 1, elevateLeadDemandWorker: false);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            public WorkerQueue(string name, int workerCount, int demandWorkerCount = 1)",
    "            public WorkerQueue(string name, int workerCount, int demandWorkerCount = 1, bool elevateLeadDemandWorker = true)"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                        Priority = index == 0 ? ThreadPriority.AboveNormal : ThreadPriority.Normal,",
    "                        Priority = index == 0 && elevateLeadDemandWorker ? ThreadPriority.AboveNormal : ThreadPriority.Normal,"
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", '_shaderQueue = new("Shader", 1, demandWorkerCount: 1, elevateLeadDemandWorker: false);')
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", '_pipelineQueue = new("Pipeline", 1, demandWorkerCount: PipelineDemandWorkerCount);')
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "Priority = index == 0 && elevateLeadDemandWorker ? ThreadPriority.AboveNormal : ThreadPriority.Normal,")
assert_absent("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "demandWorkerCount: 0")


# Patch 33: keep each game's Vulkan pipeline caches in its own directory.
# Cache file names only encode GPU vendor/device/driver, so every game loaded and
# extended the same five worker shards (Build 119's Age of Calamity run started from
# BOTW's snapshots). One game's pipelines filled and could overwrite another's
# snapshots. Use cache/vulkan/<TITLEID>/ when a title is known; the shared directory
# remains the fallback. Pipeline warm-up manifests follow the same directory.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """                _cacheDirectory = Path.Combine(AppDataManager.BaseDirPath, "cache", "vulkan");""",
    """                string cacheTitleId = Ryujinx.Common.TitleIDs.CurrentApplication.Value.OrDefault();
                bool perTitleCache = !string.IsNullOrEmpty(cacheTitleId) &&
                    cacheTitleId.IndexOfAny(Path.GetInvalidFileNameChars()) < 0;

                // Per-game caches: one game's pipelines must not fill or overwrite another's snapshots.
                _cacheDirectory = perTitleCache
                    ? Path.Combine(AppDataManager.BaseDirPath, "cache", "vulkan", cacheTitleId.ToUpperInvariant())
                    : Path.Combine(AppDataManager.BaseDirPath, "cache", "vulkan");

                Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: Vulkan pipeline cache directory is {(perTitleCache ? $"per-title {cacheTitleId.ToUpperInvariant()}" : "shared (no title id)")}.");"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "TitleIDs.CurrentApplication.Value.OrDefault()")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "DIAGNOSTICS: Vulkan pipeline cache directory is")


# Patch 34: demanded compile work never runs at Lowest priority.
# The speculative worker (ThreadPriority.Lowest) also takes demand-queue items, and a
# job promoted while already running stays on it: Build 118/119 logs show about a third
# of demanded pipelines executed on "Vulkan Pipeline Compile 0" while the GPU thread
# waited or skipped draws. Run demanded items at least at Normal priority, raise a
# running job's thread when it is promoted, and restore the worker's own priority after.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                public long EnqueuedTimestamp { get; set; }\n",
    "                public long EnqueuedTimestamp { get; set; }\n"
    "                public Thread Runner { get; set; }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                    if (_stopping ||
                        !_scheduled.TryGetValue(task, out WorkItem item) ||
                        item.Demanded ||
                        item.Node == null)
                    {
                        return;
                    }""",
    """                    if (_stopping ||
                        !_scheduled.TryGetValue(task, out WorkItem item) ||
                        item.Demanded)
                    {
                        return;
                    }

                    if (item.Node == null)
                    {
                        // Already running: the GPU thread now needs it, so do not leave it at Lowest.
                        item.Demanded = true;
                        RaiseToNormal(item.Runner);

                        return;
                    }"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private void WorkerLoop(int workerIndex, bool demandOnly)
            {
                while (true)
                {
                    WorkItem item;

                    lock (_queueLock)
                    {
                        while ((item = TryTake(demandOnly)) == null)
                        {
                            if (_stopping)
                            {
                                return;
                            }

                            Monitor.Wait(_queueLock);
                        }
                    }

                    item.Execute(workerIndex);

                    lock (_queueLock)
                    {
                        _scheduled.Remove(item.Completion.Task);
                    }
                }
            }""",
    """            private static void RaiseToNormal(Thread thread)
            {
                if (thread == null || thread.Priority >= ThreadPriority.Normal)
                {
                    return;
                }

                try
                {
                    thread.Priority = ThreadPriority.Normal;
                }
                catch (Exception exception) when (exception is ThreadStateException or PlatformNotSupportedException)
                {
                    // Best effort; the job still completes at the worker's own priority.
                }
            }

            private void WorkerLoop(int workerIndex, bool demandOnly)
            {
                ThreadPriority basePriority = Thread.CurrentThread.Priority;

                while (true)
                {
                    WorkItem item;

                    lock (_queueLock)
                    {
                        while ((item = TryTake(demandOnly)) == null)
                        {
                            if (_stopping)
                            {
                                return;
                            }

                            Monitor.Wait(_queueLock);
                        }

                        item.Runner = Thread.CurrentThread;

                        if (item.Demanded)
                        {
                            RaiseToNormal(item.Runner);
                        }
                    }

                    item.Execute(workerIndex);

                    lock (_queueLock)
                    {
                        _scheduled.Remove(item.Completion.Task);
                        item.Runner = null;
                    }

                    if (Thread.CurrentThread.Priority != basePriority)
                    {
                        try
                        {
                            Thread.CurrentThread.Priority = basePriority;
                        }
                        catch (Exception exception) when (exception is ThreadStateException or PlatformNotSupportedException)
                        {
                        }
                    }
                }
            }"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "public Thread Runner { get; set; }")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "private static void RaiseToNormal(Thread thread)")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "ThreadPriority basePriority = Thread.CurrentThread.Priority;")


# Patch 35: keep cache checkpoints off the demand lanes.
# A checkpoint serializes and writes up to 160 MiB (300-700 ms in Build 116-119 logs)
# on whichever thread created the pipeline, while holding that shard's lock. On a demand
# lane that delays the pipeline the GPU thread is waiting for. Demand threads now only
# run Maintain() once a shard is estimated past its persistence window, where it can
# mark the shard full but never saves; the speculative worker does the checkpoints.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            private void WorkerLoop(int workerIndex, bool demandOnly)\n            {\n",
    "            private void WorkerLoop(int workerIndex, bool demandOnly)\n            {\n"
    "                IsDemandCompileThread = demandOnly;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "        private const int PipelineDemandWorkerCount = 2;\n",
    "        private const int PipelineDemandWorkerCount = 2;\n\n"
    "        [ThreadStatic]\n"
    "        internal static bool IsDemandCompileThread;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            state.PipelineCount++;

            Maintain(state, force: false);""",
    """            state.PipelineCount++;

            // Checkpoints belong on the speculative worker. A demand lane only runs Maintain()
            // past the persistence window, where it can mark the shard full but never saves.
            if (BackgroundCompilationScheduler.IsDemandCompileThread &&
                state.EstimatedBytes <= state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                return;
            }

            Maintain(state, force: false);"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "internal static bool IsDemandCompileThread;")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "IsDemandCompileThread = demandOnly;")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "if (BackgroundCompilationScheduler.IsDemandCompileThread &&")


# Patch 36: no pipeline-manifest file writes on the GPU thread.
# RecordPipelineUid() runs on every pipeline creation, including synchronous ones on the
# GPU thread, and rewrote a manifest file on the first new entry, every 8th new entry and
# every 8th repeat creation even when nothing changed, all under a lock the GPU thread
# also takes. Now it only marks manifests dirty. Speculative compile workers flush dirty
# manifests at most every 10 s, 64 files at a time, writing outside the lock. Dispose
# still saves everything that remains dirty.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """                        int touches = _pipelineManifestTouches.TryGetValue(shaderKey, out int count) ? count + 1 : 1;
                        _pipelineManifestTouches[shaderKey] = touches;

                        if ((touches & 7) == 0)
                        {
                            SavePipelineManifestLocked(shaderKey);
                        }

                        return;""",
    """                        return;"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """                entries.Add(uid);
                _dirtyPipelineManifests.Add(shaderKey);

                // Persist the first observation immediately, then checkpoint in small batches.
                if (entries.Count == 1 || (entries.Count & 7) == 0)
                {
                    SavePipelineManifestLocked(shaderKey);
                }""",
    """                entries.Add(uid);
                _dirtyPipelineManifests.Add(shaderKey);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        private void SaveDirtyPipelineManifests()\n",
    """        private const long PipelineManifestFlushIntervalMs = 10_000;
        private const int MaxPipelineManifestFlushBatch = 64;
        private long _lastPipelineManifestFlushMs = Environment.TickCount64;

        /// <summary>
        /// Writes a bounded batch of dirty warm-up manifests. Called from compile workers, never
        /// the GPU thread; files are written outside the manifest lock so recording never waits on I/O.
        /// </summary>
        public void FlushPipelineManifestsIfDue()
        {
            if (_disposed || string.IsNullOrEmpty(_cacheDirectory))
            {
                return;
            }

            long now = Environment.TickCount64;
            long last = Interlocked.Read(ref _lastPipelineManifestFlushMs);

            if (now - last < PipelineManifestFlushIntervalMs ||
                Interlocked.CompareExchange(ref _lastPipelineManifestFlushMs, now, last) != last)
            {
                return;
            }

            List<(int Key, PipelineUid[] Entries)> batch = new();

            lock (_pipelineManifestLock)
            {
                foreach (int shaderKey in _dirtyPipelineManifests)
                {
                    if (batch.Count == MaxPipelineManifestFlushBatch)
                    {
                        break;
                    }

                    batch.Add((shaderKey, _pipelineManifests[shaderKey].ToArray()));
                }

                foreach ((int shaderKey, _) in batch)
                {
                    _dirtyPipelineManifests.Remove(shaderKey);
                }
            }

            foreach ((int shaderKey, PipelineUid[] entries) in batch)
            {
                if (!WritePipelineManifest(shaderKey, entries))
                {
                    lock (_pipelineManifestLock)
                    {
                        _dirtyPipelineManifests.Add(shaderKey);
                    }
                }
            }
        }

        private bool WritePipelineManifest(int shaderKey, PipelineUid[] entries)
        {
            string path = Path.Combine(_cacheDirectory, $"pipelines-{shaderKey:X8}.m2pw");
            string temporaryPath = $"{path}.{Environment.CurrentManagedThreadId}.tmp";

            try
            {
                Directory.CreateDirectory(_cacheDirectory);

                using (FileStream stream = new(temporaryPath, FileMode.Create, FileAccess.Write, FileShare.None))
                using (BinaryWriter writer = new(stream))
                {
                    writer.Write(PipelineManifestMagic);
                    writer.Write(PipelineManifestVersion);
                    PipelineUid sample = default;
                    writer.Write(MemoryMarshal.AsBytes(MemoryMarshal.CreateReadOnlySpan(ref sample, 1)).Length);
                    writer.Write(entries.Length);
                    writer.Write(MemoryMarshal.AsBytes(entries.AsSpan()));
                }

                File.Move(temporaryPath, path, true);

                return true;
            }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
            {
                Logger.Warning?.PrintMsg(LogClass.Gpu, $"Failed to save Vulkan pipeline manifest: {exception.Message}");
                try { File.Delete(temporaryPath); } catch { }

                return false;
            }
        }

        private void SaveDirtyPipelineManifests()
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            return _pipelineQueue.Schedule(_ => _pipelineCacheManager.UseWorkerCache(cacheKey, action), highPriority, demanded);",
    """            return _pipelineQueue.Schedule(_ =>
            {
                _pipelineCacheManager.UseWorkerCache(cacheKey, action);

                if (!IsDemandCompileThread)
                {
                    _pipelineCacheManager.FlushPipelineManifestsIfDue();
                }
            }, highPriority, demanded);"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public void FlushPipelineManifestsIfDue()")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "_pipelineCacheManager.FlushPipelineManifestsIfDue();")
assert_absent("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "Persist the first observation immediately")


# Patch 37: checkpoint the main pipeline cache during play.
# The main cache holds pipelines the GPU thread creates itself (synchronous compiles and
# the non-blocking fast path), but it is only saved by MergeAndSave() on a clean renderer
# shutdown, which iOS rarely gives the app: every Build 112-119 log started with
# "0.00 KiB main data". Speculative compile workers now checkpoint it after 8 new main
# pipelines, at most every 30 s, only when its lock is free (TryEnter), and only when it
# has grown and fits its persistence window. The GPU thread's non-blocking path already
# uses TryEnter, so a checkpoint makes it queue instead of stalling.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    "        public void MergeAndSave()\n",
    """        private const int MainCheckpointPipelineInterval = 8;
        private const long MainCheckpointMinIntervalMs = 30_000;
        private long _lastMainCheckpointMs = Environment.TickCount64;

        /// <summary>
        /// Persists the main cache during play. Called from compile workers only; never blocks
        /// on the main cache lock, which the GPU thread uses for its own pipeline creation.
        /// </summary>
        public void CheckpointMainCacheIfDue()
        {
            CacheState state = _mainState;

            if (_disposed || state.Frozen || string.IsNullOrEmpty(state.Path) ||
                Volatile.Read(ref state.PipelineCount) - state.SavedPipelineCount < MainCheckpointPipelineInterval)
            {
                return;
            }

            long now = Environment.TickCount64;

            if (now - Interlocked.Read(ref _lastMainCheckpointMs) < MainCheckpointMinIntervalMs ||
                !_mainCacheLock.TryEnter())
            {
                return;
            }

            try
            {
                if (_disposed)
                {
                    return;
                }

                Interlocked.Exchange(ref _lastMainCheckpointMs, now);
                state.SavedPipelineCount = Volatile.Read(ref state.PipelineCount);
                state.LastSaveTimestamp = now;

                long size = GetCacheDataSize(state);

                if (size <= 0)
                {
                    return;
                }

                state.OnMeasured(size);

                if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator ||
                    size <= state.PersistedBytes)
                {
                    return;
                }

                SaveCache(state, size, final: false);
            }
            finally
            {
                _mainCacheLock.Exit();
            }
        }

        public void MergeAndSave()
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                if (!IsDemandCompileThread)
                {
                    _pipelineCacheManager.FlushPipelineManifestsIfDue();
                }""",
    """                if (!IsDemandCompileThread)
                {
                    _pipelineCacheManager.FlushPipelineManifestsIfDue();
                    _pipelineCacheManager.CheckpointMainCacheIfDue();
                }"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "public void CheckpointMainCacheIfDue()")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "!_mainCacheLock.TryEnter()")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "_pipelineCacheManager.CheckpointMainCacheIfDue();")


# Patch 38: read the clock only on sampled GPFIFO command buffers.
# Patch 13 samples one command buffer in 64 but still called Stopwatch.GetTimestamp() on
# every buffer for its five-second window check (~50,000 calls/s on the GPU thread in
# Build 112 logs). Check the window only when a buffer is sampled; reports still cover
# about five seconds.
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs",
    """                long now = Stopwatch.GetTimestamp();

                if (_diagnosticWindowStart == 0)
                {""",
    """                long now = sample ? Stopwatch.GetTimestamp() : 0;

                if (!sample)
                {
                    // Unsampled buffer: no clock read and no window check on the GPU thread.
                }
                else if (_diagnosticWindowStart == 0)
                {"""
)

assert_contains("src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs", "long now = sample ? Stopwatch.GetTimestamp() : 0;")


# Patch 39: compress MoltenVK pipeline-cache shader source (LZFSE).
# MoltenVK pipeline caches hold translated MSL source for every pipeline; Build 117/118
# logs show ~300 KB per pipeline, so BOTW's startup set (~200 MiB per shard, ~1 GB total)
# never fits the 160 MiB snapshot window and shards fill at 320 MiB within minutes.
# The bundled MoltenVK supports MVK_CONFIG_SHADER_COMPRESSION_ALGORITHM (1 = LZFSE), which
# MeloNX ships commented out. Compressed MSL is several times smaller in memory and on
# disk, so far more pipelines fit the same windows. Applies to every game.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """   //  EnvironmentVariable(string: "MVK_CONFIG_SHADER_COMPRESSION_ALGORITHM", value: "1"),""",
    """    // LZFSE-compress translated MSL held in MoltenVK pipeline caches (memory and snapshots).
    EnvironmentVariable(string: "MVK_CONFIG_SHADER_COMPRESSION_ALGORITHM", value: "1"),"""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", 'EnvironmentVariable(string: "MVK_CONFIG_SHADER_COMPRESSION_ALGORITHM", value: "1"),')
assert_absent("src/MeloNX/MeloNX/UI/MeloNXApp.swift", '//  EnvironmentVariable(string: "MVK_CONFIG_SHADER_COMPRESSION_ALGORITHM"')


# Patch 40: use every compile thread while the game is loading.
# The shader-cache loader blocks on each cached program's base pipeline
# (CheckProgramLink(blocking: true)) and expects up to 8 compiles in parallel, but
# speculative work runs on a single Lowest-priority pipeline worker while both demand
# lanes sit idle (nothing is demanded before the first frame). With Apple's Metal shader
# cache cold (after a reboot or reinstall), Build 121 spent 5:55 loading 4,412 shaders.
# Until the first frame is presented, demand-only workers also take speculative work;
# from the first Present() they return to demanded work only.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        [ThreadStatic]
        internal static bool IsDemandCompileThread;
""",
    """        [ThreadStatic]
        internal static bool IsDemandCompileThread;

        private static volatile bool _loadingPhase;
        private static long _loadingPhaseStart;

        public static bool LoadingPhase => _loadingPhase;

        /// <summary>
        /// Called on every present; the first one ends the loading phase, after which
        /// demand lanes only take demanded work again.
        /// </summary>
        public static void EndLoadingPhase()
        {
            if (!_loadingPhase)
            {
                return;
            }

            _loadingPhase = false;

            Logger.Notice.PrintMsg(
                LogClass.Gpu,
                $"DIAGNOSTICS: loading phase ended after {Stopwatch.GetElapsedTime(Interlocked.Read(ref _loadingPhaseStart)).TotalSeconds:F1} s; demand lanes return to demanded work only.");
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            _pipelineCacheManager = pipelineCacheManager;\n",
    "            _pipelineCacheManager = pipelineCacheManager;\n"
    "            Interlocked.Exchange(ref _loadingPhaseStart, Stopwatch.GetTimestamp());\n"
    "            _loadingPhase = true;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                if (node == null && !demandOnly)
                {
                    node = _highPriorityQueue.First ?? _lowPriorityQueue.First;
                }""",
    """                // While the game loads nothing is demanded yet, so demand lanes help with
                // the shader-cache load instead of idling.
                if (node == null && (!demandOnly || _loadingPhase))
                {
                    node = _highPriorityQueue.First ?? _lowPriorityQueue.First;
                }"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """        public unsafe override void Present(ITexture texture, ImageCrop crop, Action swapBuffersCallback)
        {
""",
    """        public unsafe override void Present(ITexture texture, ImageCrop crop, Action swapBuffersCallback)
        {
            if (BackgroundCompilationScheduler.LoadingPhase)
            {
                BackgroundCompilationScheduler.EndLoadingPhase();
            }

"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "if (node == null && (!demandOnly || _loadingPhase))")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "DIAGNOSTICS: loading phase ended after")
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "BackgroundCompilationScheduler.EndLoadingPhase();")


# Patch 41: in-app experimental toggles.
# Settings > Graphics > Experimental Performance gets switches that set MELONX_* environment
# variables before each game launch (the same mechanism as Metal Fast Math). The Vulkan
# backend reads them when the renderer starts and logs the effective values, so one build
# can compare a feature on and off. First toggle: all compile threads while loading
# (Patch 40), default on.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        public static bool LoadingPhase => _loadingPhase;
""",
    """        public static bool LoadingPhase => _loadingPhase;

        public static bool LoadingParallelCompileEnabled { get; private set; } = true;

        internal static bool ExperimentalFlag(string name, bool defaultValue)
        {
            string value = Environment.GetEnvironmentVariable(name);

            return string.IsNullOrEmpty(value) ? defaultValue : value != "0";
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            _loadingPhase = true;\n",
    "            _loadingPhase = true;\n"
    "            LoadingParallelCompileEnabled = ExperimentalFlag(\"MELONX_LOADING_PARALLEL_COMPILE\", true);\n"
    "            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: experimental flags loading-parallel-compile={LoadingParallelCompileEnabled}.\");\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "                if (node == null && (!demandOnly || _loadingPhase))",
    "                if (node == null && (!demandOnly || (_loadingPhase && LoadingParallelCompileEnabled)))"
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_METAL_FAST_MATH", (nativeSettingsManager.metalFastMath(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_METAL_FAST_MATH", (nativeSettingsManager.metalFastMath(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_LOADING_PARALLEL_COMPILE", (nativeSettingsManager.experimentalLoadingParallelCompile(true).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                .pickerStyle(.menu)
            } header: {
                Text("Experimental Performance")""",
    """                .pickerStyle(.menu)

                NativeToggleRow("All Compile Threads While Loading", icon: "bolt.horizontal",
                                isOn: nativeSettingsManager.experimentalLoadingParallelCompile(true).projectedValue,
                                info: "Until the first frame appears, the threads reserved for urgent compiles also help load the shader cache, so games start sooner. Applies to the next game launch.")
            } header: {
                Text("Experimental Performance")"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "internal static bool ExperimentalFlag(string name, bool defaultValue)")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "(_loadingPhase && LoadingParallelCompileEnabled)")
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "MELONX_LOADING_PARALLEL_COMPILE")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalLoadingParallelCompile(true).projectedValue")


# Patch 42: pre-build recorded pipeline variants while the game is loading.
# Each program's warm-up normally replays 1 recorded variant (96 per session). While the
# game loads, and when the "Pre-build Pipelines While Loading" toggle is on (default),
# replay up to 4 per program from a separate 1,024-entry loading budget, and hold the
# first frame for up to 30 s until the compile queues drain, so the variants a game used
# last time are ready before gameplay instead of being compiled during its first minute.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "        public static bool LoadingParallelCompileEnabled { get; private set; } = true;\n",
    """        public static bool LoadingParallelCompileEnabled { get; private set; } = true;
        public static bool PrebuildPipelinesEnabled { get; private set; } = true;
        private static BackgroundCompilationScheduler _current;

        /// <summary>
        /// Holds the first frame (bounded) until loading-time compiles, including pre-built
        /// pipeline variants, have drained. No-op outside the loading phase or when disabled.
        /// </summary>
        internal static void WaitForLoadingCompiles(int timeoutMs)
        {
            BackgroundCompilationScheduler scheduler = _current;

            if (scheduler == null || !_loadingPhase || !PrebuildPipelinesEnabled)
            {
                return;
            }

            long start = Stopwatch.GetTimestamp();
            bool drained = false;

            while (Stopwatch.GetElapsedTime(start).TotalMilliseconds < timeoutMs)
            {
                int remaining = Math.Max(1, timeoutMs - (int)Stopwatch.GetElapsedTime(start).TotalMilliseconds);

                if (scheduler._shaderQueue.WaitForIdle(remaining) && scheduler._pipelineQueue.WaitForIdle(remaining))
                {
                    // Completed compiles queue their warm-up variants from continuations; only
                    // stop once the queues stay empty for a moment.
                    Thread.Sleep(250);

                    if (scheduler._shaderQueue.PendingCount == 0 && scheduler._pipelineQueue.PendingCount == 0)
                    {
                        drained = true;
                        break;
                    }
                }
            }

            Logger.Notice.PrintMsg(
                LogClass.Gpu,
                $"DIAGNOSTICS: pre-build wait {Stopwatch.GetElapsedTime(start).TotalSeconds:F1} s before first frame; " +
                (drained ? "compile queues drained." : $"timed out with {scheduler._pipelineQueue.PendingCount} pipeline jobs pending."));
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            LoadingParallelCompileEnabled = ExperimentalFlag(\"MELONX_LOADING_PARALLEL_COMPILE\", true);\n"
    "            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: experimental flags loading-parallel-compile={LoadingParallelCompileEnabled}.\");\n",
    "            LoadingParallelCompileEnabled = ExperimentalFlag(\"MELONX_LOADING_PARALLEL_COMPILE\", true);\n"
    "            PrebuildPipelinesEnabled = ExperimentalFlag(\"MELONX_PREBUILD_PIPELINES\", true);\n"
    "            ShaderCollection.ResetLoadingWarmupBudget();\n"
    "            _current = this;\n"
    "            Logger.Notice.PrintMsg(LogClass.Gpu, $\"DIAGNOSTICS: experimental flags loading-parallel-compile={LoadingParallelCompileEnabled}, prebuild-pipelines={PrebuildPipelinesEnabled}.\");\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            private WorkItem TryTake(bool demandOnly)\n",
    """            public int PendingCount
            {
                get
                {
                    lock (_queueLock)
                    {
                        return _scheduled.Count;
                    }
                }
            }

            public bool WaitForIdle(int timeoutMs)
            {
                long deadline = Environment.TickCount64 + timeoutMs;

                lock (_queueLock)
                {
                    while (_scheduled.Count != 0)
                    {
                        long remaining = deadline - Environment.TickCount64;

                        if (remaining <= 0)
                        {
                            return false;
                        }

                        Monitor.Wait(_queueLock, (int)Math.Min(remaining, 100));
                    }

                    return true;
                }
            }

            private WorkItem TryTake(bool demandOnly)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "    sealed class BackgroundCompilationScheduler : IDisposable\n",
    """    public static class LoadingCompileGate
    {
        /// <summary>
        /// Called on the GPU thread after the shader cache loads and before the first frame.
        /// </summary>
        public static void WaitBeforeFirstFrame(int timeoutMs) => BackgroundCompilationScheduler.WaitForLoadingCompiles(timeoutMs);
    }

    sealed class BackgroundCompilationScheduler : IDisposable
"""
)

replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private const int MaxRecordedPipelineWarmupsPerShader = 1;\n",
    """        private const int LoadingRecordedPipelineWarmupsPerShader = 4;
        private const int LoadingRecordedPipelineWarmupBudget = 1024;
        private static int _remainingLoadingPipelineWarmups = LoadingRecordedPipelineWarmupBudget;
        private static bool PrebuildWarmupActive => BackgroundCompilationScheduler.LoadingPhase && BackgroundCompilationScheduler.PrebuildPipelinesEnabled;
        private static int MaxRecordedPipelineWarmupsPerShader => PrebuildWarmupActive ? LoadingRecordedPipelineWarmupsPerShader : 1;

        internal static void ResetLoadingWarmupBudget()
        {
            Interlocked.Exchange(ref _remainingLoadingPipelineWarmups, LoadingRecordedPipelineWarmupBudget);
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    "        private void QueueRecordedPipelineWarmup()\n        {\n",
    "        private void QueueRecordedPipelineWarmup()\n        {\n"
    "            bool loadingWarmup = PrebuildWarmupActive;\n"
    "            ref int warmupBudget = ref loadingWarmup ? ref _remainingLoadingPipelineWarmups : ref _remainingRecordedPipelineWarmups;\n\n"
)
_sc = ROOT / "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs"
_text = _sc.read_text(encoding="utf-8")
if _text.count("ref _remainingRecordedPipelineWarmups") != 6:
    raise SystemExit(f"Expected 6 warm-up budget references, found {_text.count('ref _remainingRecordedPipelineWarmups')}")
_text = _text.replace("ref loadingWarmup ? ref _remainingLoadingPipelineWarmups : ref _remainingRecordedPipelineWarmups", "@@BUDGET_SELECT@@")
_text = _text.replace("ref _remainingRecordedPipelineWarmups", "ref warmupBudget")
_text = _text.replace("@@BUDGET_SELECT@@", "ref loadingWarmup ? ref _remainingLoadingPipelineWarmups : ref _remainingRecordedPipelineWarmups")
_text = _text.replace("global-budget-remaining=", "loading={loadingWarmup}, global-budget-remaining=", 1)
_sc.write_text(_text, encoding="utf-8")

replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    """                Device.Gpu.InitializeShaderCache(_gpuCancellationTokenSource.Token);
""",
    """                Device.Gpu.InitializeShaderCache(_gpuCancellationTokenSource.Token);
                Ryujinx.Graphics.Vulkan.LoadingCompileGate.WaitBeforeFirstFrame(30_000);
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_LOADING_PARALLEL_COMPILE", (nativeSettingsManager.experimentalLoadingParallelCompile(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_LOADING_PARALLEL_COMPILE", (nativeSettingsManager.experimentalLoadingParallelCompile(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_PREBUILD_PIPELINES", (nativeSettingsManager.experimentalPrebuildPipelines(true).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                info: "Until the first frame appears, the threads reserved for urgent compiles also help load the shader cache, so games start sooner. Applies to the next game launch.")
""",
    """                                info: "Until the first frame appears, the threads reserved for urgent compiles also help load the shader cache, so games start sooner. Applies to the next game launch.")

                NativeToggleRow("Pre-build Pipelines While Loading", icon: "square.stack.3d.up",
                                isOn: nativeSettingsManager.experimentalPrebuildPipelines(true).projectedValue,
                                info: "Before gameplay starts, rebuilds more of the graphics pipelines this game used last time (up to 1,024), holding the loading screen up to 30 seconds longer. Fewer stutters in the first minutes, longer loading. Applies to the next game launch.")
"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "public static class LoadingCompileGate")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "DIAGNOSTICS: pre-build wait")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "ref int warmupBudget = ref loadingWarmup ? ref _remainingLoadingPipelineWarmups : ref _remainingRecordedPipelineWarmups;")
assert_contains("src/Ryujinx.Library/Window/WindowBase.cs", "LoadingCompileGate.WaitBeforeFirstFrame(30_000);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalPrebuildPipelines(true).projectedValue")


# Patch 43: make Patch 14's texture-readback barriers switchable.
# BOTW water renders white on this build. Patch 14 is the only change on the rendering
# path, so the "Texture Readback Barriers" toggle (default on, the current behaviour)
# lets one build compare the water with the barriers on and off.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "        public static bool PrebuildPipelinesEnabled { get; private set; } = true;\n",
    "        public static bool PrebuildPipelinesEnabled { get; private set; } = true;\n"
    "        public static bool ReadbackBarriersEnabled { get; private set; } = true;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "            PrebuildPipelinesEnabled = ExperimentalFlag(\"MELONX_PREBUILD_PIPELINES\", true);\n",
    "            PrebuildPipelinesEnabled = ExperimentalFlag(\"MELONX_PREBUILD_PIPELINES\", true);\n"
    "            ReadbackBarriersEnabled = ExperimentalFlag(\"MELONX_READBACK_BARRIERS\", true);\n"
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    "prebuild-pipelines={PrebuildPipelinesEnabled}.",
    "prebuild-pipelines={PrebuildPipelinesEnabled}, readback-barriers={ReadbackBarriersEnabled}."
)
for _src in ("BufferHolder.DefaultAccessFlags,\n                        AccessFlags.TransferWriteBit,",
             "AccessFlags.TransferWriteBit,\n                        BufferHolder.DefaultAccessFlags,"):
    replace_once(
        "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
        "                    BufferHolder.InsertBufferBarrier(\n"
        "                        _gd,\n"
        "                        commandBuffer,\n"
        "                        buffer,\n"
        "                        " + _src,
        "                    if (BackgroundCompilationScheduler.ReadbackBarriersEnabled)\n"
        "                    BufferHolder.InsertBufferBarrier(\n"
        "                        _gd,\n"
        "                        commandBuffer,\n"
        "                        buffer,\n"
        "                        " + _src,
    )
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_PREBUILD_PIPELINES", (nativeSettingsManager.experimentalPrebuildPipelines(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_PREBUILD_PIPELINES", (nativeSettingsManager.experimentalPrebuildPipelines(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_READBACK_BARRIERS", (nativeSettingsManager.experimentalReadbackBarriers(true).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                info: "Before gameplay starts, rebuilds more of the graphics pipelines this game used last time (up to 1,024), holding the loading screen up to 30 seconds longer. Fewer stutters in the first minutes, longer loading. Applies to the next game launch.")
""",
    """                                info: "Before gameplay starts, rebuilds more of the graphics pipelines this game used last time (up to 1,024), holding the loading screen up to 30 seconds longer. Fewer stutters in the first minutes, longer loading. Applies to the next game launch.")

                NativeToggleRow("Texture Readback Barriers", icon: "drop",
                                isOn: nativeSettingsManager.experimentalReadbackBarriers(true).projectedValue,
                                info: "Extra GPU synchronisation when textures are copied back for the game to read. Turn OFF to test whether it causes white water in Breath of the Wild. Applies to the next game launch.")
"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/TextureStorage.cs", "if (BackgroundCompilationScheduler.ReadbackBarriersEnabled)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalReadbackBarriers(true).projectedValue")


# Patch 44: show and log the device's thermal state.
# Heat skewed several comparisons (Builds 119 and 120). The performance overlay gets a
# "Show Thermal State" option (default on; orange at Serious or Critical), and the log
# records the thermal state at game start and every time iOS reports a change.
replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/PerformanceDisplay/PerformanceOverlay.swift",
    "struct PerformanceOverlayView: View {\n",
    """func thermalStateName(_ state: ProcessInfo.ThermalState) -> String {
    switch state {
    case .nominal: return "Nominal"
    case .fair: return "Fair"
    case .serious: return "Serious"
    case .critical: return "Critical"
    @unknown default: return "Unknown"
    }
}

struct PerformanceOverlayView: View {
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/PerformanceDisplay/PerformanceOverlay.swift",
    """        if nativeSettings.performanceFIFO(false).bool {""",
    """        if nativeSettings.performanceThermal(true).bool {
            let thermalState = ProcessInfo.processInfo.thermalState
            Text("Thermal: " + thermalStateName(thermalState))
                .foregroundStyle(thermalState == .serious || thermalState == .critical ? Color.orange : Color.white)
        }

        if nativeSettings.performanceFIFO(false).bool {"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                    NativeToggleRow("Show FIFO", icon: "arrow.left.arrow.right",
                                    isOn: nativeSettingsManager.performanceFIFO.projectedValue)
""",
    """                    NativeToggleRow("Show FIFO", icon: "arrow.left.arrow.right",
                                    isOn: nativeSettingsManager.performanceFIFO.projectedValue)

                    NativeToggleRow("Show Thermal State", icon: "thermometer",
                                    isOn: nativeSettingsManager.performanceThermal(true).projectedValue,
                                    info: "Shows how warm iOS reports the device to be. At Serious or Critical the system slows the chip down, so frame rates drop.")
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    "        initEnvironmentVariables()\n        Ryujinx.initialize()\n",
    """        initEnvironmentVariables()
        Ryujinx.initialize()
        NotificationCenter.default.addObserver(forName: ProcessInfo.thermalStateDidChangeNotification, object: nil, queue: nil) { _ in
            NSLog("%@", "DIAGNOSTICS: thermal state changed to \\(thermalStateName(ProcessInfo.processInfo.thermalState)).")
        }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_READBACK_BARRIERS", (nativeSettingsManager.experimentalReadbackBarriers(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_READBACK_BARRIERS", (nativeSettingsManager.experimentalReadbackBarriers(true).value as Bool) ? "1" : "0", 1)
        NSLog("%@", "DIAGNOSTICS: thermal state at game start: \\(thermalStateName(ProcessInfo.processInfo.thermalState)).")
"""
)

assert_contains("src/MeloNX/MeloNX/UI/Emulation/PerformanceDisplay/PerformanceOverlay.swift", "func thermalStateName(_ state: ProcessInfo.ThermalState) -> String {")
assert_contains("src/MeloNX/MeloNX/UI/Emulation/PerformanceDisplay/PerformanceOverlay.swift", "nativeSettings.performanceThermal(true).bool")
assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "ProcessInfo.thermalStateDidChangeNotification")
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "DIAGNOSTICS: thermal state at game start")


# Patch 45: fix device-sensor motion axes in landscape.
# When motion comes from the iPhone/iPad itself, remapToSwitchCoords() handles portrait
# upside-down by first rotating the device axes into screen axes and then applying the
# portrait mapping (x, z, -y). The two landscape cases only rotated within the screen
# plane and skipped that second step, so tilt landed on the wrong Switch axis (and left
# and right landscape were swapped relative to UIDeviceOrientation). Derive landscape the
# same way as upside-down:
#   landscapeLeft  (device top to the left):  screen = (-y, x, z) -> (-y, z, -x)
#   landscapeRight (device top to the right): screen = (y, -x, z) -> (y, z, x)
# "Fixed Landscape Motion" (default on) can switch back to the old mapping.
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Motion/BaseController+Motion.swift",
    """            self.motionManager.deviceMotionUpdateInterval = 1.0 / 60.0 // 60Hz
""",
    """            self.motionManager.deviceMotionUpdateInterval = 1.0 / 60.0 // 60Hz
            let landscapeFix: Bool = NativeSettingsManager.shared.setting(forKey: "motionLandscapeFix", default: true).value
            NSLog("%@", "DIAGNOSTICS: device motion landscape fix \\(landscapeFix ? "on" : "off").")
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Motion/BaseController+Motion.swift",
    "                let (mappedAccel, mappedGyro) = self.remapToSwitchCoords(accel: rawAccel, gyro: rawGyro)\n",
    "                let (mappedAccel, mappedGyro) = self.remapToSwitchCoords(accel: rawAccel, gyro: rawGyro, landscapeFix: landscapeFix)\n"
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Motion/BaseController+Motion.swift",
    """    private func remapToSwitchCoords(accel: SIMD3<Float>, gyro: SIMD3<Float>) -> (SIMD3<Float>, SIMD3<Float>) {
        let orientation = currentMotionOrientation()
        
        var finalAccel: SIMD3<Float>
        var finalGyro: SIMD3<Float>
        
        switch orientation {
        case .landscapeLeft:""",
    """    private func remapToSwitchCoords(accel: SIMD3<Float>, gyro: SIMD3<Float>, landscapeFix: Bool) -> (SIMD3<Float>, SIMD3<Float>) {
        let orientation = currentMotionOrientation()
        
        var finalAccel: SIMD3<Float>
        var finalGyro: SIMD3<Float>
        
        switch orientation {
        case .landscapeLeft where landscapeFix:
            // Device top to the left: screen axes are (-y, x, z); then the portrait mapping (x, z, -y).
            finalAccel = SIMD3<Float>(-accel.y, accel.z, -accel.x)
            finalGyro = SIMD3<Float>(-gyro.y, gyro.z, -gyro.x)
        case .landscapeRight where landscapeFix:
            // Device top to the right: screen axes are (y, -x, z); then the portrait mapping (x, z, -y).
            finalAccel = SIMD3<Float>(accel.y, accel.z, accel.x)
            finalGyro = SIMD3<Float>(gyro.y, gyro.z, gyro.x)
        case .landscapeLeft:"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                info: "Extra GPU synchronisation when textures are copied back for the game to read. Turn OFF to test whether it causes white water in Breath of the Wild. Applies to the next game launch.")
""",
    """                                info: "Extra GPU synchronisation when textures are copied back for the game to read. Turn OFF to test whether it causes white water in Breath of the Wild. Applies to the next game launch.")

                NativeToggleRow("Fixed Landscape Motion", icon: "gyroscope",
                                isOn: nativeSettingsManager.motionLandscapeFix(true).projectedValue,
                                info: "Corrects motion-control directions when the iPhone or iPad's own sensors are used in landscape. Turn OFF to go back to the old mapping. Applies to the next game launch.")
"""
)

assert_contains("src/MeloNX/MeloNX/Core/Controllers/Motion/BaseController+Motion.swift", "case .landscapeLeft where landscapeFix:")
assert_contains("src/MeloNX/MeloNX/Core/Controllers/Motion/BaseController+Motion.swift", "landscapeFix: landscapeFix)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "motionLandscapeFix(true).projectedValue")

# Patch 46: the controller's Home/Xbox button opens a controller-driven pause menu.
# MeloNX's in-game menu is a touch-only pop-up. With "Home Button Opens Menu" on (default),
# the Home/Xbox button no longer goes to the Switch HOME button; iOS is asked not to keep
# it for its own gesture, and a press pauses the game and shows Resume / Exit to Library,
# navigated with the D-pad and A, closed with B or Home. It uses MeloNX's existing
# .menuNavigation modifier, so the game receives no input while the menu is open, and it
# is drawn on the TV as well when an external display is connected.
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/NativeController.swift",
    "    private func installButtonHandlers(_ mapping: ControllerMapping) {\n"
    "        for input in PhysicalInput.allCases where input != .unbound {\n"
    "            let targets = mapping.emulatedButtons(for: input)\n"
    "            \n"
    "            guard !targets.isEmpty, let element = buttonElement(for: input) else { continue }\n",
    "    private func installButtonHandlers(_ mapping: ControllerMapping) {\n"
    "        let guideOpensMenu: Bool = NativeSettingsManager.shared.setting(forKey: \"guideOpensMenu\", default: true).value\n"
    "        \n"
    "        for input in PhysicalInput.allCases where input != .unbound {\n"
    "            let targets = mapping.emulatedButtons(for: input)\n"
    "            \n"
    "            guard !targets.isEmpty, let element = buttonElement(for: input) else { continue }\n"
    "            \n"
    "            if input == .home, guideOpensMenu {\n"
    "                // Home/Xbox opens MeloNX's pause menu instead of pressing the Switch HOME button.\n"
    "                element.preferredSystemGestureState = .disabled\n"
    "                element.valueChangedHandler = { _, _, pressed in\n"
    "                    guard pressed else { return }\n"
    "                    \n"
    "                    Task { @MainActor in GuideMenuState.shared.isPresented.toggle() }\n"
    "                }\n"
    "                \n"
    "                continue\n"
    "            }\n"
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Menu/MenuNavigator.swift",
    "        .B: .cancel,\n",
    "        .B: .cancel,\n"
    "        .guide: .cancel,\n"
)

_igc = ROOT / "src/MeloNX/MeloNX/UI/Emulation/Config/InGameConfigView.swift"
_igc_text = _igc.read_text(encoding="utf-8")
if "final class GuideMenuState" in _igc_text:
    raise SystemExit("GuideMenuState already present")
_igc.write_text(_igc_text.rstrip("\n") + """


/// Pause menu opened by the controller's Home/Xbox button.
final class GuideMenuState: ObservableObject {
    static let shared = GuideMenuState()

    @Published var isPresented = false
    @Published var selection = 0

    let items = ["Resume", "Exit to Library"]
}

struct GuideMenuOverlay: View {
    @ObservedObject private var state: GuideMenuState = .shared
    let onSelect: ((Int) -> Void)?

    var body: some View {
        if state.isPresented {
            ZStack {
                Color.black.opacity(0.55)
                    .ignoresSafeArea()

                VStack(spacing: 12) {
                    Text("Paused")
                        .font(.title2.bold())
                        .foregroundColor(.white)

                    ForEach(Array(state.items.enumerated()), id: \\.offset) { index, title in
                        Text(title)
                            .font(.title3)
                            .foregroundColor(index == state.selection ? .black : .white)
                            .frame(minWidth: 260)
                            .padding(.vertical, 12)
                            .background(index == state.selection ? Color.white : Color.white.opacity(0.12))
                            .clipShape(RoundedRectangle(cornerRadius: 12))
                            .onTapGesture {
                                state.selection = index
                                onSelect?(index)
                            }
                    }

                    Text("A: select    B or Home: resume")
                        .font(.footnote)
                        .foregroundColor(.white.opacity(0.7))
                }
                .padding(28)
                .background(Color.black.opacity(0.8))
                .clipShape(RoundedRectangle(cornerRadius: 20))
            }
        }
    }
}
""", encoding="utf-8")

replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/EmulationView.swift",
    "    @State var isConnected = false\n",
    """    @State var isConnected = false

    @ObservedObject private var guideMenu: GuideMenuState = .shared
    @State private var guideMenuWasPaused = false
    @State private var guideMenuExiting = false

    private func guideMenuPresentationChanged(_ presented: Bool) {
        if presented {
            guideMenuWasPaused = ryujinxController.isPaused
            guideMenu.selection = 0
            ryujinxController.isPaused = true
        } else if !guideMenuExiting {
            ryujinxController.isPaused = guideMenuWasPaused
        }
    }

    private func handleGuideMenu(_ event: MenuNavigation) {
        switch event {
        case .up:
            guideMenu.selection = max(0, guideMenu.selection - 1)
        case .down:
            guideMenu.selection = min(guideMenu.items.count - 1, guideMenu.selection + 1)
        case .confirm:
            activateGuideMenuItem(guideMenu.selection)
        case .cancel:
            guideMenu.isPresented = false
        default:
            break
        }
    }

    private func activateGuideMenuItem(_ index: Int) {
        guard index != 0 else {
            guideMenu.isPresented = false
            return
        }

        // Same path as the in-game menu's "Exit (Unstable)".
        guideMenuExiting = true
        guideMenu.isPresented = false
        Ryujinx.stopEmulation()
        Ryujinx.emulationView = nil
        ryujinxController.isRunning = .stopped
    }
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/EmulationView.swift",
    "        if airplay { MetalViewRepresentable(showView: true).ignoresSafeArea().frame(maxWidth: .infinity, maxHeight: .infinity) } else {\n",
    "        if airplay { MetalViewRepresentable(showView: true).ignoresSafeArea().frame(maxWidth: .infinity, maxHeight: .infinity).overlay { GuideMenuOverlay(onSelect: nil) } } else {\n"
)
replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/EmulationView.swift",
    """        Group {
            emulationView()
                .onAppear() {
                    statisticsHandler.registerPush()
""",
    """        Group {
            emulationView()
                .overlay { GuideMenuOverlay(onSelect: { activateGuideMenuItem($0) }) }
                .menuNavigation(isActive: guideMenu.isPresented) { event in
                    handleGuideMenu(event)
                }
                .onChange(of: guideMenu.isPresented) { presented in
                    guideMenuPresentationChanged(presented)
                }
                .onAppear() {
                    guideMenu.isPresented = false
                    guideMenuExiting = false
                    statisticsHandler.registerPush()
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                info: "Corrects motion-control directions when the iPhone or iPad's own sensors are used in landscape. Turn OFF to go back to the old mapping. Applies to the next game launch.")
""",
    """                                info: "Corrects motion-control directions when the iPhone or iPad's own sensors are used in landscape. Turn OFF to go back to the old mapping. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house",
                                isOn: nativeSettingsManager.guideOpensMenu(true).projectedValue,
                                info: "The controller's Home or Xbox button pauses the game and opens a menu you can drive with the controller (Resume, Exit to Library). Turn OFF to send it to the game as the Switch HOME button. Reconnect the controller or relaunch the game after changing it.")
"""
)

assert_contains("src/MeloNX/MeloNX/Core/Controllers/NativeController.swift", "if input == .home, guideOpensMenu {")
assert_contains("src/MeloNX/MeloNX/Core/Controllers/Menu/MenuNavigator.swift", ".guide: .cancel,")
assert_contains("src/MeloNX/MeloNX/UI/Emulation/Config/InGameConfigView.swift", "final class GuideMenuState: ObservableObject")
assert_contains("src/MeloNX/MeloNX/UI/Emulation/EmulationView.swift", ".menuNavigation(isActive: guideMenu.isPresented)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "guideOpensMenu(true).projectedValue")


# Patch 47: prioritise the game's threads (Apple quality of service).
# No emulator thread set an Apple QoS class, so the emulated CPU threads, the GPU thread
# and the backend render thread ran at the default level, competing with background work
# and liable to land on efficiency cores. BOTW is mostly limited by CPU emulation. With
# "Prioritise Game Threads" on (default), each of those threads asks for user-interactive
# QoS once, at its start; the log records the result per thread kind.
(ROOT / "src/Ryujinx.Common/Utilities/GameThreadQos.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Runtime.InteropServices;
using System.Threading;

namespace Ryujinx.Common.Utilities
{
    /// <summary>
    /// Experimental: asks Apple platforms to schedule the emulator's game-critical threads at
    /// user-interactive quality of service. Controlled by MELONX_GAME_THREAD_QOS (default on).
    /// </summary>
    public static partial class GameThreadQos
    {
        private const int QosClassUserInteractive = 0x21;

        [ThreadStatic]
        private static bool _applied;

        private static int _loggedKinds;

        [LibraryImport("libc")]
        private static partial int pthread_set_qos_class_self_np(int qosClass, int relativePriority);

        public static void Apply(string kind)
        {
            if (_applied || !(OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()))
            {
                return;
            }

            _applied = true;

            if (Environment.GetEnvironmentVariable("MELONX_GAME_THREAD_QOS") == "0")
            {
                return;
            }

            int result = pthread_set_qos_class_self_np(QosClassUserInteractive, 0);

            int bit = kind switch
            {
                "guest-cpu" => 1,
                "gpu" => 2,
                "render" => 4,
                _ => 8,
            };

            if ((Interlocked.Or(ref _loggedKinds, bit) & bit) == 0)
            {
                Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: game thread QoS user-interactive for {kind} thread ({(result == 0 ? "applied" : $"failed, error {result}")}).");
            }
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Cpu/LightningJit/LightningJitCpuContext.cs",
    """        public void Execute(IExecutionContext context, ulong address)
        {
            _translator.Execute((ExecutionContext)context, address);""",
    """        public void Execute(IExecutionContext context, ulong address)
        {
            Ryujinx.Common.Utilities.GameThreadQos.Apply("guest-cpu");
            _translator.Execute((ExecutionContext)context, address);"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """        public void RenderLoop()
        {
""",
    """        public void RenderLoop()
        {
            Ryujinx.Common.Utilities.GameThreadQos.Apply("render");
"""
)
replace_once(
    "src/Ryujinx.Library/Window/WindowBase.cs",
    """                Device.Gpu.SetGpuThread();
""",
    """                Device.Gpu.SetGpuThread();
                Ryujinx.Common.Utilities.GameThreadQos.Apply("gpu");
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_READBACK_BARRIERS", (nativeSettingsManager.experimentalReadbackBarriers(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_READBACK_BARRIERS", (nativeSettingsManager.experimentalReadbackBarriers(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_GAME_THREAD_QOS", (nativeSettingsManager.experimentalGameThreadQos(true).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Prioritise Game Threads", icon: "cpu",
                                isOn: nativeSettingsManager.experimentalGameThreadQos(true).projectedValue,
                                info: "Asks iOS to schedule the emulated CPU, GPU and render threads as user-interactive work, favouring the fast cores. Can raise frame rates where the game is CPU-limited; the device may run warmer. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Common/Utilities/GameThreadQos.cs", "pthread_set_qos_class_self_np")
assert_contains("src/Ryujinx.Cpu/LightningJit/LightningJitCpuContext.cs", "GameThreadQos.Apply(\"guest-cpu\");")
assert_contains("src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs", "GameThreadQos.Apply(\"render\");")
assert_contains("src/Ryujinx.Library/Window/WindowBase.cs", "GameThreadQos.Apply(\"gpu\");")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalGameThreadQos(true).projectedValue")


# Patch 48: GPU-thread profiling (diagnostics, off by default).
# Heavy scenes (Age of Calamity battles) spend 15-45 ms per frame on the GPU thread, and the
# GPFIFO samples show command parsing itself is cheap. With "GPU-Thread Profiling" on, the
# state update run before each draw is timed, split into shader lookup/translation, texture
# binding commits, buffer binding commits and the rest, and logged every ~5 s as ms per
# second next to the GPFIFO line. Off: one static bool check per measured call.
(ROOT / "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs").write_text("""using System;
using System.Diagnostics;

namespace Ryujinx.Graphics.Gpu
{
    /// <summary>
    /// Experimental GPU-thread profiler. Accumulates time per category on the GPU thread and
    /// reports it with the GPFIFO diagnostics. Controlled by MELONX_GPU_PROFILE (default off).
    /// </summary>
    static class GpuThreadProfiler
    {
        public const int StateUpdate = 0;
        public const int ShaderLookup = 1;
        public const int TextureCommit = 2;
        public const int BufferCommit = 3;
        private const int CategoryCount = 4;

        private static readonly long[] _ticks = new long[CategoryCount];
        private static readonly long[] _counts = new long[CategoryCount];

        public static bool Enabled { get; private set; }

        public static void Configure()
        {
            Enabled = Environment.GetEnvironmentVariable("MELONX_GPU_PROFILE") == "1";
            Array.Clear(_ticks);
            Array.Clear(_counts);
        }

        public static long Begin()
        {
            return Enabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void End(int category, long start)
        {
            if (start != 0)
            {
                _ticks[category] += Stopwatch.GetTimestamp() - start;
                _counts[category]++;
            }
        }

        public static string Report(double windowSeconds)
        {
            double Ms(int category) => _ticks[category] * 1000.0 / Stopwatch.Frequency / Math.Max(windowSeconds, 0.001);

            double state = Ms(StateUpdate);
            double shader = Ms(ShaderLookup);
            double texture = Ms(TextureCommit);
            double buffer = Ms(BufferCommit);

            string report =
                $"DIAGNOSTICS: GPU-thread profile (ms per second) state-update={state:F1} [shader-lookup={shader:F1}, texture-commit={texture:F1}, buffer-commit={buffer:F1}, other={Math.Max(0, state - shader - texture - buffer):F1}], " +
                $"updates/s={_counts[StateUpdate] / Math.Max(windowSeconds, 0.001):F0}.";

            Array.Clear(_ticks);
            Array.Clear(_counts);

            return report;
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuContext.cs",
    """        public GpuContext(IRenderer renderer, DirtyHacks hacks)
        {
            Renderer = renderer;
""",
    """        public GpuContext(IRenderer renderer, DirtyHacks hacks)
        {
            Renderer = renderer;
            GpuThreadProfiler.Configure();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/Threed/StateUpdater.cs",
    "        public void Update()\n        {\n",
    """        public void Update()
        {
            long profileStart = GpuThreadProfiler.Begin();

            try
            {
                UpdateUnprofiled();
            }
            finally
            {
                GpuThreadProfiler.End(GpuThreadProfiler.StateUpdate, profileStart);
            }
        }

        private void UpdateUnprofiled()
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Shader/ShaderCache.cs",
    """        public CachedShaderProgram GetGraphicsShader(
            ref ThreedClassState state,
            ref ProgramPipelineState pipeline,
            GpuChannel channel,
            int samplerPoolMaximumId,
            ref GpuChannelPoolState poolState,
            ref GpuChannelGraphicsState graphicsState,
            ShaderAddresses addresses)
        {
""",
    """        public CachedShaderProgram GetGraphicsShader(
            ref ThreedClassState state,
            ref ProgramPipelineState pipeline,
            GpuChannel channel,
            int samplerPoolMaximumId,
            ref GpuChannelPoolState poolState,
            ref GpuChannelGraphicsState graphicsState,
            ShaderAddresses addresses)
        {
            long profileStart = GpuThreadProfiler.Begin();

            try
            {
                return GetGraphicsShaderUnprofiled(ref state, ref pipeline, channel, samplerPoolMaximumId, ref poolState, ref graphicsState, addresses);
            }
            finally
            {
                GpuThreadProfiler.End(GpuThreadProfiler.ShaderLookup, profileStart);
            }
        }

        private CachedShaderProgram GetGraphicsShaderUnprofiled(
            ref ThreedClassState state,
            ref ProgramPipelineState pipeline,
            GpuChannel channel,
            int samplerPoolMaximumId,
            ref GpuChannelPoolState poolState,
            ref GpuChannelGraphicsState graphicsState,
            ShaderAddresses addresses)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureManager.cs",
    """        public bool CommitGraphicsBindings(ShaderSpecializationState specState, out bool scaleMismatch)
        {
""",
    """        public bool CommitGraphicsBindings(ShaderSpecializationState specState, out bool scaleMismatch)
        {
            long profileStart = GpuThreadProfiler.Begin();

            try
            {
                return CommitGraphicsBindingsUnprofiled(specState, out scaleMismatch);
            }
            finally
            {
                GpuThreadProfiler.End(GpuThreadProfiler.TextureCommit, profileStart);
            }
        }

        private bool CommitGraphicsBindingsUnprofiled(ShaderSpecializationState specState, out bool scaleMismatch)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        public void CommitGraphicsBindings(bool indexed)
        {
""",
    """        public void CommitGraphicsBindings(bool indexed)
        {
            long profileStart = GpuThreadProfiler.Begin();

            try
            {
                CommitGraphicsBindingsUnprofiled(indexed);
            }
            finally
            {
                GpuThreadProfiler.End(GpuThreadProfiler.BufferCommit, profileStart);
            }
        }

        private void CommitGraphicsBindingsUnprofiled(bool indexed)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs",
    """                            $"DIAGNOSTICS: GPFIFO sampled Process avg={averageMs:F3} ms, max={maxMs:F3} ms, sampled-buffers={_diagnosticCommandBuffers}, sampled-words={_diagnosticSampleWords} per {Stopwatch.GetElapsedTime(_diagnosticWindowStart).TotalSeconds:F1} s.");
                    }
""",
    """                            $"DIAGNOSTICS: GPFIFO sampled Process avg={averageMs:F3} ms, max={maxMs:F3} ms, sampled-buffers={_diagnosticCommandBuffers}, sampled-words={_diagnosticSampleWords} per {Stopwatch.GetElapsedTime(_diagnosticWindowStart).TotalSeconds:F1} s.");
                    }

                    if (GpuThreadProfiler.Enabled)
                    {
                        Logger.Notice.PrintMsg(LogClass.Gpu, GpuThreadProfiler.Report(Stopwatch.GetElapsedTime(_diagnosticWindowStart).TotalSeconds));
                    }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_GAME_THREAD_QOS", (nativeSettingsManager.experimentalGameThreadQos(true).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_GAME_THREAD_QOS", (nativeSettingsManager.experimentalGameThreadQos(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_GPU_PROFILE", (nativeSettingsManager.experimentalGpuProfile(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("GPU-Thread Profiling", icon: "chart.bar.xaxis",
                                isOn: nativeSettingsManager.experimentalGpuProfile(false).projectedValue,
                                info: "Diagnostics only: logs where the GPU thread spends its time (shader lookup, texture and buffer bindings) every few seconds. Small overhead; leave OFF for normal play. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "MELONX_GPU_PROFILE")
assert_contains("src/Ryujinx.Graphics.Gpu/Engine/Threed/StateUpdater.cs", "GpuThreadProfiler.End(GpuThreadProfiler.StateUpdate, profileStart);")
assert_contains("src/Ryujinx.Graphics.Gpu/Engine/GPFifo/GPFifoDevice.cs", "GpuThreadProfiler.Report(")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalGpuProfile(false).projectedValue")

# Patch 49: View + Menu together open the pause menu.
# iOS 26 opens its Game Overlay on a controller Home press regardless of
# preferredSystemGestureState, so the Home/Xbox trigger also brings up the system overlay.
# With "View + Menu Opens Menu" on (default), pressing the two small buttons together opens
# MeloNX's pause menu. A lone View or Menu press is held back 0.12 s: if the other follows,
# the game never sees either; otherwise it is forwarded (a quick tap as a 50 ms press).
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/NativeController.swift",
    "    private var menuHandler: ((MenuInput) -> Void)?\n",
    "    private var menuHandler: ((MenuInput) -> Void)?\n"
    "    \n"
    "    private var comboMenuHeld = false\n"
    "    private var comboViewHeld = false\n"
    "    private var comboActive = false\n"
    "    private var comboDeferred: [PhysicalInput: DispatchWorkItem] = [:]\n"
    "    private var comboForwarded: [PhysicalInput: [VirtualControllerButton]] = [:]\n"
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/NativeController.swift",
    "        let guideOpensMenu: Bool = NativeSettingsManager.shared.setting(forKey: \"guideOpensMenu\", default: true).value\n",
    "        let guideOpensMenu: Bool = NativeSettingsManager.shared.setting(forKey: \"guideOpensMenu\", default: true).value\n"
    "        let comboOpensMenu: Bool = NativeSettingsManager.shared.setting(forKey: \"comboOpensMenu\", default: true).value\n"
    "        \n"
    "        inputQueue.async { [weak self] in self?.resetMenuCombo() }\n"
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/NativeController.swift",
    "                continue\n"
    "            }\n"
    "            \n"
    "            let threshold = mapping.triggerThreshold\n",
    "                continue\n"
    "            }\n"
    "            \n"
    "            if comboOpensMenu, input == .menu || input == .options {\n"
    "                element.valueChangedHandler = { [weak self] _, _, pressed in\n"
    "                    self?.handleMenuCombo(input, isDown: pressed, targets: targets)\n"
    "                }\n"
    "                \n"
    "                continue\n"
    "            }\n"
    "            \n"
    "            let threshold = mapping.triggerThreshold\n"
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/NativeController.swift",
    "    private func installStickHandlers(_ mapping: ControllerMapping) {\n",
    """    private func resetMenuCombo() {
        comboDeferred.values.forEach { $0.cancel() }
        comboDeferred.removeAll()
        comboForwarded.removeAll()
        comboMenuHeld = false
        comboViewHeld = false
        comboActive = false
    }
    
    /// View + Menu together open MeloNX's pause menu. A lone press is held back briefly so a
    /// combo never reaches the game; if the other button does not follow, it is forwarded.
    private func handleMenuCombo(_ input: PhysicalInput, isDown: Bool, targets: [VirtualControllerButton]) {
        let wasHeld = input == .menu ? comboMenuHeld : comboViewHeld
        
        guard wasHeld != isDown else { return }
        
        let otherHeld = input == .menu ? comboViewHeld : comboMenuHeld
        
        if input == .menu {
            comboMenuHeld = isDown
        } else {
            comboViewHeld = isDown
        }
        
        if isDown {
            if otherHeld {
                comboActive = true
                comboDeferred.values.forEach { $0.cancel() }
                comboDeferred.removeAll()
                
                for forwardedTargets in comboForwarded.values {
                    for target in forwardedTargets {
                        setButtonState(0, for: target)
                    }
                }
                
                comboForwarded.removeAll()
                
                Task { @MainActor in GuideMenuState.shared.isPresented.toggle() }
                
                return
            }
            
            let item = DispatchWorkItem { [weak self] in
                guard let self, !self.comboActive else { return }
                
                self.comboDeferred[input] = nil
                self.comboForwarded[input] = targets
                
                for target in targets {
                    self.setButtonState(1, for: target)
                }
            }
            
            comboDeferred[input] = item
            inputQueue.asyncAfter(deadline: .now() + 0.12, execute: item)
        } else {
            if let item = comboDeferred.removeValue(forKey: input) {
                item.cancel()
                
                if !comboActive {
                    // A quick tap: deliver it to the game as a short press.
                    for target in targets {
                        setButtonState(1, for: target)
                    }
                    
                    inputQueue.asyncAfter(deadline: .now() + 0.05) { [weak self] in
                        for target in targets {
                            self?.setButtonState(0, for: target)
                        }
                    }
                }
            } else if comboForwarded.removeValue(forKey: input) != nil {
                for target in targets {
                    setButtonState(0, for: target)
                }
            }
            
            if !comboMenuHeld && !comboViewHeld {
                comboActive = false
            }
        }
    }
    
    private func installStickHandlers(_ mapping: ControllerMapping) {
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                info: "The controller's Home or Xbox button pauses the game and opens a menu you can drive with the controller (Resume, Exit to Library). Turn OFF to send it to the game as the Switch HOME button. Reconnect the controller or relaunch the game after changing it.")
""",
    """                                info: "The controller's Home or Xbox button pauses the game and opens a menu you can drive with the controller (Resume, Exit to Library). Turn OFF to send it to the game as the Switch HOME button. Reconnect the controller or relaunch the game after changing it.")

                NativeToggleRow("View + Menu Opens Menu", icon: "rectangle.on.rectangle",
                                isOn: nativeSettingsManager.comboOpensMenu(true).projectedValue,
                                info: "Pressing the two small buttons (View and Menu, or - and +) together opens the same pause menu, without the iOS Game Overlay that the Home button also triggers. A lone press reaches the game about 0.1 s later. Relaunch the game after changing it.")
"""
)

assert_contains("src/MeloNX/MeloNX/Core/Controllers/NativeController.swift", "private func handleMenuCombo(_ input: PhysicalInput, isDown: Bool, targets: [VirtualControllerButton])")
assert_contains("src/MeloNX/MeloNX/Core/Controllers/NativeController.swift", "if comboOpensMenu, input == .menu || input == .options {")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "comboOpensMenu(true).projectedValue")

# Patch 50: break the texture-commit profile into its parts (diagnostics, off by default).
# Build 127 showed texture binding commits are ~60% of state-update time in Age of Calamity
# battles (120-150 ms/s at 30-40k draws/s). Under the same "GPU-Thread Profiling" toggle,
# graphics texture commits are now split into pool checks, the per-stage binding loop,
# render-scale updates and render-target updates, and the loop counts fast-path hits,
# slow lookups, texture-array bindings and draws where a pool change forced full lookups.
(ROOT / "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs").write_text("""using System;
using System.Diagnostics;

namespace Ryujinx.Graphics.Gpu
{
    /// <summary>
    /// Experimental GPU-thread profiler. Accumulates time per category on the GPU thread and
    /// reports it with the GPFIFO diagnostics. Controlled by MELONX_GPU_PROFILE (default off).
    /// </summary>
    static class GpuThreadProfiler
    {
        public const int StateUpdate = 0;
        public const int ShaderLookup = 1;
        public const int TextureCommit = 2;
        public const int BufferCommit = 3;
        public const int TexturePools = 4;
        public const int TextureBindings = 5;
        public const int TextureRenderScale = 6;
        public const int TextureRenderTargets = 7;
        private const int CategoryCount = 8;

        public const int FastHits = 0;
        public const int SlowLookups = 1;
        public const int PoolModifiedDraws = 2;
        public const int ArrayBindings = 3;
        private const int CounterCount = 4;

        private static readonly long[] _ticks = new long[CategoryCount];
        private static readonly long[] _counts = new long[CategoryCount];
        private static readonly long[] _counters = new long[CounterCount];

        public static bool Enabled { get; private set; }

        public static void Configure()
        {
            Enabled = Environment.GetEnvironmentVariable("MELONX_GPU_PROFILE") == "1";
            Array.Clear(_ticks);
            Array.Clear(_counts);
            Array.Clear(_counters);
        }

        public static long Begin()
        {
            return Enabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void End(int category, long start)
        {
            if (start != 0)
            {
                _ticks[category] += Stopwatch.GetTimestamp() - start;
                _counts[category]++;
            }
        }

        public static void Count(int counter)
        {
            if (Enabled)
            {
                _counters[counter]++;
            }
        }

        public static string Report(double windowSeconds)
        {
            double seconds = Math.Max(windowSeconds, 0.001);
            double Ms(int category) => _ticks[category] * 1000.0 / Stopwatch.Frequency / seconds;
            double PerSecond(int counter) => _counters[counter] / seconds;

            double state = Ms(StateUpdate);
            double shader = Ms(ShaderLookup);
            double texture = Ms(TextureCommit);
            double buffer = Ms(BufferCommit);

            string report =
                $"DIAGNOSTICS: GPU-thread profile (ms per second) state-update={state:F1} [shader-lookup={shader:F1}, texture-commit={texture:F1}, buffer-commit={buffer:F1}, other={Math.Max(0, state - shader - texture - buffer):F1}], " +
                $"updates/s={_counts[StateUpdate] / seconds:F0}; " +
                $"texture-commit detail: pools={Ms(TexturePools):F1}, bindings={Ms(TextureBindings):F1}, render-scale={Ms(TextureRenderScale):F1}, render-targets={Ms(TextureRenderTargets):F1}; " +
                $"per second: fast-hits={PerSecond(FastHits):F0}, slow-lookups={PerSecond(SlowLookups):F0}, pool-modified-draws={PerSecond(PoolModifiedDraws):F0}, array-bindings={PerSecond(ArrayBindings):F0}.";

            Array.Clear(_ticks);
            Array.Clear(_counts);
            Array.Clear(_counters);

            return report;
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """        public bool CommitBindings(ShaderSpecializationState specState)
        {
            (TexturePool texturePool, SamplerPool samplerPool) = GetPools();
""",
    """        public bool CommitBindings(ShaderSpecializationState specState)
        {
            long profilePools = _isCompute ? 0 : GpuThreadProfiler.Begin();

            (TexturePool texturePool, SamplerPool samplerPool) = GetPools();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            bool specStateMatches = true;

            if (_isCompute)""",
    """            GpuThreadProfiler.End(GpuThreadProfiler.TexturePools, profilePools);

            if (poolModified && !_isCompute)
            {
                GpuThreadProfiler.Count(GpuThreadProfiler.PoolModifiedDraws);
            }

            long profileBindings = _isCompute ? 0 : GpuThreadProfiler.Begin();

            bool specStateMatches = true;

            if (_isCompute)"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            CommitRenderScale();

            return specStateMatches;""",
    """            GpuThreadProfiler.End(GpuThreadProfiler.TextureBindings, profileBindings);

            long profileRenderScale = _isCompute ? 0 : GpuThreadProfiler.Begin();

            CommitRenderScale();

            GpuThreadProfiler.End(GpuThreadProfiler.TextureRenderScale, profileRenderScale);

            return specStateMatches;"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                    // The texture is already bound.
                    state.CachedTexture.SynchronizeMemory();

                    if ((usageFlags & TextureUsageFlags.NeedsScaleValue) != 0 &&
                        UpdateScale(state.CachedTexture, usageFlags, index, stage))""",
    """                    // The texture is already bound.
                    if (!_isCompute)
                    {
                        GpuThreadProfiler.Count(GpuThreadProfiler.FastHits);
                    }

                    state.CachedTexture.SynchronizeMemory();

                    if ((usageFlags & TextureUsageFlags.NeedsScaleValue) != 0 &&
                        UpdateScale(state.CachedTexture, usageFlags, index, stage))"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                state.TextureHandle = textureId;
                state.SamplerHandle = samplerId;
""",
    """                if (!_isCompute)
                {
                    GpuThreadProfiler.Count(GpuThreadProfiler.SlowLookups);
                }

                state.TextureHandle = textureId;
                state.SamplerHandle = samplerId;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                    _bindingsArrayCache.UpdateTextureArray(""",
    """                    if (!_isCompute)
                    {
                        GpuThreadProfiler.Count(GpuThreadProfiler.ArrayBindings);
                    }

                    _bindingsArrayCache.UpdateTextureArray("""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureManager.cs",
    "            scaleMismatch = UpdateRenderTargets();\n",
    """            long profileRenderTargets = GpuThreadProfiler.Begin();

            scaleMismatch = UpdateRenderTargets();

            GpuThreadProfiler.End(GpuThreadProfiler.TextureRenderTargets, profileRenderTargets);
"""
)

assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "texture-commit detail:")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs", "GpuThreadProfiler.Count(GpuThreadProfiler.SlowLookups);")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureManager.cs", "GpuThreadProfiler.End(GpuThreadProfiler.TextureRenderTargets, profileRenderTargets);")

# Patch 51: controller-first TV library (toggle "TV Library", default off).
# The external display shows AirplayView, a cover carousel with no game titles or button
# hints. With "TV Library" on it shows TVLibraryView instead: large covers in a row, the
# selected game's title, developer and version, and an on-screen control hint; D-pad, sticks
# or bumpers choose and A starts the game (MeloNX's existing .menuNavigation input). With the
# toggle off AirplayView renders exactly as before. The log records the setting at game start.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    """    var body: some View {
        Group {
            switch nativeSettingsManager.airplayCard(CardType.carousel).value {""",
    """    var body: some View {
        Group {
            if (nativeSettingsManager.tvLibraryMode(false).value as Bool) {
                TVLibraryView()
            } else {
            switch nativeSettingsManager.airplayCard(CardType.carousel).value {"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    """                .modifier(HiddenScrollBackground())
                .themedBackground()
            }
        }
    }
    
    private var carousel: some View {""",
    """                .modifier(HiddenScrollBackground())
                .themedBackground()
            }
            }
        }
    }
    
    private var carousel: some View {"""
)
_air = ROOT / "src/MeloNX/MeloNX/UI/Main/AirplayView.swift"
_air_text = _air.read_text(encoding="utf-8")
if "struct TVLibraryView" in _air_text:
    raise SystemExit("TVLibraryView already present")
_air.write_text(_air_text.rstrip("\n") + """


/// Controller-first library for the TV (external display). Shown instead of the AirPlay
/// carousel when the "TV Library" setting is on.
struct TVLibraryView: View {
    @EnvironmentObject var ryujinxController: RyujinxController
    @State private var selectedIndex: Int = 0

    var body: some View {
        let games = ryujinxController.games

        ZStack {
            Color.black
                .ignoresSafeArea()

            if games.isEmpty {
                Text("No games found")
                    .font(.title)
                    .foregroundColor(.white.opacity(0.7))
            } else {
                let index = min(selectedIndex, games.count - 1)
                let game = games[index]

                VStack(spacing: 28) {
                    Spacer()

                    ScrollViewReader { proxy in
                        ScrollView(.horizontal, showsIndicators: false) {
                            HStack(spacing: 36) {
                                ForEach(Array(games.enumerated()), id: \\.offset) { offset, item in
                                    TVLibraryTile(game: item, isSelected: offset == index)
                                        .id(offset)
                                        .onTapGesture {
                                            selectedIndex = offset
                                        }
                                }
                            }
                            .padding(.horizontal, 120)
                            .padding(.vertical, 40)
                        }
                        .onChange(of: selectedIndex) { newValue in
                            withAnimation(.easeOut(duration: 0.2)) {
                                proxy.scrollTo(newValue, anchor: .center)
                            }
                        }
                    }

                    VStack(spacing: 8) {
                        Text(game.titleName)
                            .font(.system(size: 44, weight: .bold))
                            .foregroundColor(.white)
                            .lineLimit(1)

                        Text(game.developer + "  ·  v" + game.version)
                            .font(.title3)
                            .foregroundColor(.white.opacity(0.65))
                            .lineLimit(1)
                    }
                    .padding(.horizontal, 60)

                    Spacer()

                    Text("◀ ▶  Choose      A  Play")
                        .font(.title3.weight(.semibold))
                        .foregroundColor(.white.opacity(0.75))
                        .padding(.bottom, 36)
                }
            }
        }
        .menuNavigation { event in
            navigate(event)
        }
    }

    private func navigate(_ event: MenuNavigation) {
        let count = ryujinxController.games.count

        guard count > 0 else { return }

        switch event {
        case .left:
            selectedIndex = max(0, min(selectedIndex, count - 1) - 1)
        case .right:
            selectedIndex = min(count - 1, selectedIndex + 1)
        case .confirm:
            let game = ryujinxController.games[min(selectedIndex, count - 1)]

            DispatchQueue.main.async {
                ryujinxController.startGame(game)
            }
        case .up, .down, .cancel:
            break
        }
    }
}

private struct TVLibraryTile: View {
    let game: GameInfo
    let isSelected: Bool

    var body: some View {
        Group {
            if let icon = game.icon {
                Image(uiImage: icon)
                    .resizable()
                    .aspectRatio(contentMode: .fit)
            } else {
                Image(systemName: "gamecontroller")
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .padding(60)
                    .foregroundColor(.white.opacity(0.6))
            }
        }
        .frame(width: 260, height: 260)
        .background(Color.white.opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: 24))
        .overlay(
            RoundedRectangle(cornerRadius: 24)
                .stroke(isSelected ? Color.white : Color.clear, lineWidth: 6)
        )
        .scaleEffect(isSelected ? 1.12 : 0.9)
        .opacity(isSelected ? 1 : 0.6)
        .animation(.easeOut(duration: 0.15), value: isSelected)
    }
}
""", encoding="utf-8")
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: thermal state at game start: \\(thermalStateName(ProcessInfo.processInfo.thermalState)).")
""",
    """        NSLog("%@", "DIAGNOSTICS: thermal state at game start: \\(thermalStateName(ProcessInfo.processInfo.thermalState)).")
        NSLog("%@", "DIAGNOSTICS: TV library \\((nativeSettingsManager.tvLibraryMode(false).value as Bool) ? "on" : "off").")
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("TV Library", icon: "tv",
                                isOn: nativeSettingsManager.tvLibraryMode(false).projectedValue,
                                info: "On the TV or external display, shows a controller-first library with large covers, game titles and button hints instead of the AirPlay carousel. Choose with the D-pad and start with A. Takes effect immediately.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/MeloNX/MeloNX/UI/Main/AirplayView.swift", "struct TVLibraryView: View")
assert_contains("src/MeloNX/MeloNX/UI/Main/AirplayView.swift", "if (nativeSettingsManager.tvLibraryMode(false).value as Bool) {")
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "DIAGNOSTICS: TV library")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "tvLibraryMode(false).projectedValue")

# Patch 52: time the texture-binding paths (toggle "Texture Path Timing", default off).
# Patch 50 splits texture commits into pools / bindings / render scale / render targets and
# counts fast hits and slow lookups, but does not time the two binding paths. Without a
# device log isolating the hotspot, gather that evidence instead of guessing at a fix: with
# this toggle on, slow-path lookups (changed handles) and the fast path's per-texture memory
# synchronisation are timed separately; the remainder of the binding loop is reported as
# handle reads and checks. The toggle also enables the profile report on its own. A startup
# line logs both profiling flags. With it off, nothing is timed beyond the base profiler.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "using System;\nusing System.Diagnostics;\n",
    "using Ryujinx.Common.Logging;\nusing System;\nusing System.Diagnostics;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "        public const int TextureRenderTargets = 7;\n        private const int CategoryCount = 8;\n",
    "        public const int TextureRenderTargets = 7;\n"
    "        public const int TextureSlowLookup = 8;\n"
    "        public const int TextureFastSync = 9;\n"
    "        private const int CategoryCount = 10;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public static bool Enabled { get; private set; }

        public static void Configure()
        {
            Enabled = Environment.GetEnvironmentVariable("MELONX_GPU_PROFILE") == "1";
""",
    """        public static bool Enabled { get; private set; }

        public static bool DetailEnabled { get; private set; }

        public static void Configure()
        {
            bool profile = Environment.GetEnvironmentVariable("MELONX_GPU_PROFILE") == "1";
            DetailEnabled = Environment.GetEnvironmentVariable("MELONX_TEXTURE_PATH_PROFILE") == "1";
            Enabled = profile || DetailEnabled;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public static void End(int category, long start)""",
    """        public static long BeginDetail()
        {
            return DetailEnabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void End(int category, long start)"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """                $"per second: fast-hits={PerSecond(FastHits):F0}, slow-lookups={PerSecond(SlowLookups):F0}, pool-modified-draws={PerSecond(PoolModifiedDraws):F0}, array-bindings={PerSecond(ArrayBindings):F0}.";
""",
    """                $"per second: fast-hits={PerSecond(FastHits):F0}, slow-lookups={PerSecond(SlowLookups):F0}, pool-modified-draws={PerSecond(PoolModifiedDraws):F0}, array-bindings={PerSecond(ArrayBindings):F0}.";

            if (DetailEnabled)
            {
                double bindings = Ms(TextureBindings);
                double slowLookup = Ms(TextureSlowLookup);
                double fastSync = Ms(TextureFastSync);

                report += $" Texture path timing (ms per second): slow-lookups={slowLookup:F1}, fast-path-sync={fastSync:F1}, handle-reads-and-checks={Math.Max(0, bindings - slowLookup - fastSync):F1}.";
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                    if (!_isCompute)
                    {
                        GpuThreadProfiler.Count(GpuThreadProfiler.FastHits);
                    }

                    state.CachedTexture.SynchronizeMemory();
""",
    """                    if (!_isCompute)
                    {
                        GpuThreadProfiler.Count(GpuThreadProfiler.FastHits);
                    }

                    long profileFastSync = _isCompute ? 0 : GpuThreadProfiler.BeginDetail();

                    state.CachedTexture.SynchronizeMemory();

                    GpuThreadProfiler.End(GpuThreadProfiler.TextureFastSync, profileFastSync);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                if (!_isCompute)
                {
                    GpuThreadProfiler.Count(GpuThreadProfiler.SlowLookups);
                }
""",
    """                if (!_isCompute)
                {
                    GpuThreadProfiler.Count(GpuThreadProfiler.SlowLookups);
                }

                long profileSlowLookup = _isCompute ? 0 : GpuThreadProfiler.BeginDetail();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                    state.CachedSampler = sampler;
                    state.InvalidatedSequence = texture?.InvalidatedSequence ?? 0;
                }
""",
    """                    state.CachedSampler = sampler;
                    state.InvalidatedSequence = texture?.InvalidatedSequence ?? 0;
                }

                GpuThreadProfiler.End(GpuThreadProfiler.TextureSlowLookup, profileSlowLookup);
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_GPU_PROFILE", (nativeSettingsManager.experimentalGpuProfile(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_GPU_PROFILE", (nativeSettingsManager.experimentalGpuProfile(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_TEXTURE_PATH_PROFILE", (nativeSettingsManager.experimentalTexturePathProfile(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Texture Path Timing", icon: "stopwatch",
                                isOn: nativeSettingsManager.experimentalTexturePathProfile(false).projectedValue,
                                info: "Diagnostics only: also times texture-binding lookups and per-texture memory syncs, and turns on the GPU-thread profile report. Adds overhead; leave OFF for normal play. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "DIAGNOSTICS: GPU profiling flags")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs", "GpuThreadProfiler.End(GpuThreadProfiler.TextureSlowLookup, profileSlowLookup);")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs", "GpuThreadProfiler.End(GpuThreadProfiler.TextureFastSync, profileFastSync);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalTexturePathProfile(false).projectedValue")

# Patch 53: original navigation sounds for the TV library (toggle "TV Library Sounds", default off).
# Short tones are synthesised in code (no bundled or third-party audio): a soft click when the
# selection moves and a brighter two-note chime when a game starts. They play through the
# current audio route, so over HDMI they come from the TV. Only TVLibraryView plays them, and
# only when the toggle is on; the game-start log records the setting.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    "import SwiftUI\n\nstruct AirplayView: View {\n",
    "import SwiftUI\nimport AVFoundation\n\nstruct AirplayView: View {\n"
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    """        switch event {
        case .left:
            selectedIndex = max(0, min(selectedIndex, count - 1) - 1)
        case .right:
            selectedIndex = min(count - 1, selectedIndex + 1)
        case .confirm:
            let game = ryujinxController.games[min(selectedIndex, count - 1)]

            DispatchQueue.main.async {""",
    """        let soundsEnabled: Bool = NativeSettingsManager.shared.setting(forKey: "tvLibrarySounds", default: false).value
        let previousIndex = min(selectedIndex, count - 1)

        switch event {
        case .left:
            selectedIndex = max(0, previousIndex - 1)

            if soundsEnabled && selectedIndex != previousIndex {
                TVLibrarySounds.shared.playMove()
            }
        case .right:
            selectedIndex = min(count - 1, previousIndex + 1)

            if soundsEnabled && selectedIndex != previousIndex {
                TVLibrarySounds.shared.playMove()
            }
        case .confirm:
            let game = ryujinxController.games[previousIndex]

            if soundsEnabled {
                TVLibrarySounds.shared.playSelect()
            }

            DispatchQueue.main.async {"""
)
_air = ROOT / "src/MeloNX/MeloNX/UI/Main/AirplayView.swift"
_air_text = _air.read_text(encoding="utf-8")
if "final class TVLibrarySounds" in _air_text:
    raise SystemExit("TVLibrarySounds already present")
_air.write_text(_air_text.rstrip("\n") + """


/// Original UI tones for the TV library, synthesised in code.
final class TVLibrarySounds {
    static let shared = TVLibrarySounds()

    private let move: AVAudioPlayer?
    private let select: AVAudioPlayer?

    private init() {
        move = TVLibrarySounds.makePlayer(tones: [(1046.5, 0.035)], volume: 0.25)
        select = TVLibrarySounds.makePlayer(tones: [(1318.5, 0.045), (1760.0, 0.07)], volume: 0.3)
    }

    func playMove() {
        play(move)
    }

    func playSelect() {
        play(select)
    }

    private func play(_ player: AVAudioPlayer?) {
        guard let player else { return }

        player.currentTime = 0
        player.play()
    }

    private static func makePlayer(tones: [(Double, Double)], volume: Float) -> AVAudioPlayer? {
        let sampleRate = 44_100.0
        var samples: [Int16] = []

        for (frequency, duration) in tones {
            let count = Int(sampleRate * duration)

            for n in 0..<count {
                let time = Double(n) / sampleRate
                let attack = min(1.0, Double(n) / (sampleRate * 0.004))
                let release = max(0.0, 1.0 - Double(n) / Double(count))
                let value = sin(2.0 * Double.pi * frequency * time) * attack * release * release * 0.6

                samples.append(Int16(value * Double(Int16.max)))
            }
        }

        var data = Data()

        func append<T: FixedWidthInteger>(_ value: T) {
            withUnsafeBytes(of: value.littleEndian) { data.append(contentsOf: $0) }
        }

        let byteCount = UInt32(samples.count * 2)

        data.append(contentsOf: Array("RIFF".utf8))
        append(UInt32(36) + byteCount)
        data.append(contentsOf: Array("WAVE".utf8))
        data.append(contentsOf: Array("fmt ".utf8))
        append(UInt32(16))
        append(UInt16(1))
        append(UInt16(1))
        append(UInt32(44_100))
        append(UInt32(44_100 * 2))
        append(UInt16(2))
        append(UInt16(16))
        data.append(contentsOf: Array("data".utf8))
        append(byteCount)

        for sample in samples {
            append(sample)
        }

        let player = try? AVAudioPlayer(data: data)
        player?.volume = volume
        player?.prepareToPlay()

        return player
    }
}
""", encoding="utf-8")
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: TV library \\((nativeSettingsManager.tvLibraryMode(false).value as Bool) ? "on" : "off").")
""",
    """        NSLog("%@", "DIAGNOSTICS: TV library \\((nativeSettingsManager.tvLibraryMode(false).value as Bool) ? "on" : "off").")
        NSLog("%@", "DIAGNOSTICS: TV library sounds \\((nativeSettingsManager.tvLibrarySounds(false).value as Bool) ? "on" : "off").")
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("TV Library Sounds", icon: "speaker.wave.2",
                                isOn: nativeSettingsManager.tvLibrarySounds(false).projectedValue,
                                info: "Plays short original tones in the TV Library: a soft click when the selection moves and a chime when a game starts. Takes effect immediately.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/MeloNX/MeloNX/UI/Main/AirplayView.swift", "final class TVLibrarySounds")
assert_contains("src/MeloNX/MeloNX/UI/Main/AirplayView.swift", "TVLibrarySounds.shared.playMove()")
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "DIAGNOSTICS: TV library sounds")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "tvLibrarySounds(false).projectedValue")

# Patch 54: texture pool counters (toggle "Texture Pool Counters", default off).
# Build 130 (Age of Calamity, Texture Path Timing on) isolated texture commits at ~158 ms/s in
# busy windows: slow lookups ~77 ms/s (64% of bindings miss the fast path although only ~46
# draws/s had a pool modification) and pool checks ~61 ms/s (~2 us per draw). To tell whether
# the game alternates pools (each switch calls Rebind() and discards every cached binding)
# or pays for sequence-change pool syncs, this counts pool switches and pool reloads per
# second, and counts and times texture-pool sequence syncs. It enables the profile report on
# its own; the startup profiling-flags line includes it. Off: no counting or timing.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "        public const int TextureFastSync = 9;\n        private const int CategoryCount = 10;\n",
    "        public const int TextureFastSync = 9;\n"
    "        public const int TexturePoolSync = 10;\n"
    "        private const int CategoryCount = 11;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "        public const int ArrayBindings = 3;\n        private const int CounterCount = 4;\n",
    "        public const int ArrayBindings = 3;\n"
    "        public const int PoolSwitches = 4;\n"
    "        public const int PoolReloads = 5;\n"
    "        public const int PoolSyncs = 6;\n"
    "        private const int CounterCount = 7;\n"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "        public static bool DetailEnabled { get; private set; }\n",
    "        public static bool DetailEnabled { get; private set; }\n\n"
    "        public static bool PoolCountersEnabled { get; private set; }\n"
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Enabled = profile || DetailEnabled;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}.");
""",
    """            PoolCountersEnabled = Environment.GetEnvironmentVariable("MELONX_TEXTURE_POOL_COUNTERS") == "1";
            Enabled = profile || DetailEnabled || PoolCountersEnabled;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}, texture-pool-counters={PoolCountersEnabled}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "        public static long BeginDetail()\n",
    """        public static long BeginPool()
        {
            return PoolCountersEnabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void CountPool(int counter)
        {
            if (PoolCountersEnabled)
            {
                _counters[counter]++;
            }
        }

        public static long BeginDetail()
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            if (DetailEnabled)
            {
                double bindings = Ms(TextureBindings);""",
    """            if (PoolCountersEnabled)
            {
                report += $" Texture pool detail: switches/s={PerSecond(PoolSwitches):F0}, reloads/s={PerSecond(PoolReloads):F0}, sequence-syncs/s={PerSecond(PoolSyncs):F0}, sync-ms/s={Ms(TexturePoolSync):F1}.";
            }

            if (DetailEnabled)
            {
                double bindings = Ms(TextureBindings);"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            if (_cachedTexturePool != texturePool || _cachedSamplerPool != samplerPool)
            {
                Rebind();
""",
    """            if (_cachedTexturePool != texturePool || _cachedSamplerPool != samplerPool)
            {
                if (!_isCompute)
                {
                    GpuThreadProfiler.CountPool(GpuThreadProfiler.PoolSwitches);
                }

                Rebind();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            if (texturePool == null)
            {
                ulong poolAddress = memoryManager.Translate(_texturePoolGpuVa);
""",
    """            if (texturePool == null)
            {
                if (!_isCompute)
                {
                    GpuThreadProfiler.CountPool(GpuThreadProfiler.PoolReloads);
                }

                ulong poolAddress = memoryManager.Translate(_texturePoolGpuVa);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TexturePool.cs",
    """        public int CheckModified()
        {
            if (SequenceNumber != Context.SequenceNumber)
            {
                SequenceNumber = Context.SequenceNumber;

                SynchronizeMemory();
            }""",
    """        public int CheckModified()
        {
            if (SequenceNumber != Context.SequenceNumber)
            {
                SequenceNumber = Context.SequenceNumber;

                GpuThreadProfiler.CountPool(GpuThreadProfiler.PoolSyncs);
                long profilePoolSync = GpuThreadProfiler.BeginPool();

                SynchronizeMemory();

                GpuThreadProfiler.End(GpuThreadProfiler.TexturePoolSync, profilePoolSync);
            }"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_TEXTURE_PATH_PROFILE", (nativeSettingsManager.experimentalTexturePathProfile(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_TEXTURE_PATH_PROFILE", (nativeSettingsManager.experimentalTexturePathProfile(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_TEXTURE_POOL_COUNTERS", (nativeSettingsManager.experimentalPoolCounters(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Texture Pool Counters", icon: "number",
                                isOn: nativeSettingsManager.experimentalPoolCounters(false).projectedValue,
                                info: "Diagnostics only: counts texture pool switches, reloads and syncs and turns on the GPU-thread profile report. Small overhead; leave OFF for normal play. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "texture-pool-counters={PoolCountersEnabled}")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs", "GpuThreadProfiler.CountPool(GpuThreadProfiler.PoolSwitches);")
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TexturePool.cs", "GpuThreadProfiler.End(GpuThreadProfiler.TexturePoolSync, profilePoolSync);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalPoolCounters(false).projectedValue")

# Patch 55: guest CPU profiling (toggle "Guest CPU Profiling", default off).
# BOTW sits at its 30 fps cap most of the time but has sustained dips (43-minute session:
# 48 of 516 five-second windows under 27 fps, e.g. 23-24 fps for a minute at 9:00) and
# 150-300 ms spikes in new areas, while the GPU thread waits on the FIFO (~4 ms per buffer),
# which points at the emulated CPU side, where the logs have no visibility. On ARM64,
# LightningJit has no translation cache, so guest code is compiled on the game's own threads
# the first time it runs in each session. Every 5 s this reports JIT compiles (count, time,
# longest, guest code size), time inside each supervisor call (waits, locks, IPC) and the
# CPU use of the busiest threads in the process (Mach thread_info), so a dip can be tied to
# a saturated guest thread, JIT bursts, blocking waits or host service threads.
(ROOT / "src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

namespace Ryujinx.Cpu.LightningJit
{
    /// <summary>
    /// Experimental diagnostics: JIT compile cost, supervisor-call time and per-thread CPU use,
    /// reported every 5 seconds. Controlled by MELONX_GUEST_CPU_PROFILE (default off).
    /// </summary>
    static partial class GuestCpuProfiler
    {
        private const int ReportIntervalMs = 5000;
        private const int SvcSlots = 0x80;
        private const int TopSvcs = 6;
        private const int TopThreads = 8;
        private const int ThreadBasicInfo = 3;
        private const int ThreadBasicInfoCount = 10;

        public static bool Enabled { get; private set; }

        private static int _configured;
        private static Timer _timer;
        private static long _lastReport;
        private static bool _threadSampling;
        private static uint _task;
        private static Dictionary<uint, long> _lastThreadMicros = new();

        private static long _compileCount;
        private static long _compileTicks;
        private static long _compileMaxTicks;
        private static long _compileGuestBytes;
        private static readonly long[] _svcTicks = new long[SvcSlots];
        private static readonly long[] _svcCalls = new long[SvcSlots];

        [LibraryImport("libc")]
        private static partial uint task_self_trap();

        [LibraryImport("libc")]
        private static partial int task_threads(uint task, out nint threads, out uint count);

        [LibraryImport("libc")]
        private static unsafe partial int thread_info(uint thread, int flavor, int* info, ref uint count);

        [LibraryImport("libc")]
        private static partial int mach_port_deallocate(uint task, uint name);

        [LibraryImport("libc")]
        private static partial int vm_deallocate(uint task, nuint address, nuint size);

        [LibraryImport("libc")]
        private static partial nint pthread_from_mach_thread_np(uint thread);

        [LibraryImport("libc")]
        private static unsafe partial int pthread_getname_np(nint thread, byte* name, nuint length);

        public static void Configure()
        {
            if (Interlocked.Exchange(ref _configured, 1) != 0)
            {
                return;
            }

            Enabled = Environment.GetEnvironmentVariable("MELONX_GUEST_CPU_PROFILE") == "1";

            if (Enabled && (OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()))
            {
                try
                {
                    _task = task_self_trap();
                    _threadSampling = _task != 0;
                }
                catch (Exception e)
                {
                    Logger.Warning?.Print(LogClass.Cpu, $"DIAGNOSTICS: guest CPU profile thread sampling unavailable: {e.Message}");
                }
            }

            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: guest CPU profiling flags guest-cpu-profile={Enabled}, thread-sampling={_threadSampling}.");

            if (!Enabled)
            {
                return;
            }

            _lastReport = Stopwatch.GetTimestamp();

            if (_threadSampling)
            {
                SampleThreads(0, null);
            }

            _timer = new Timer(_ => Report(), null, ReportIntervalMs, ReportIntervalMs);
        }

        public static long Begin()
        {
            return Enabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void EndCompile(long start, int guestBytes)
        {
            if (start == 0)
            {
                return;
            }

            long ticks = Stopwatch.GetTimestamp() - start;

            Interlocked.Increment(ref _compileCount);
            Interlocked.Add(ref _compileTicks, ticks);
            Interlocked.Add(ref _compileGuestBytes, guestBytes);

            long max;

            while (ticks > (max = Volatile.Read(ref _compileMaxTicks)) &&
                   Interlocked.CompareExchange(ref _compileMaxTicks, ticks, max) != max)
            {
            }
        }

        public static void EndSvc(long start, int id)
        {
            if (start == 0)
            {
                return;
            }

            int slot = id & (SvcSlots - 1);

            Interlocked.Add(ref _svcTicks[slot], Stopwatch.GetTimestamp() - start);
            Interlocked.Increment(ref _svcCalls[slot]);
        }

        private static double Ms(long ticks)
        {
            return ticks * 1000.0 / Stopwatch.Frequency;
        }

        private static string SvcName(int id)
        {
            return id switch
            {
                0x01 => "SetHeapSize",
                0x06 => "QueryMemory",
                0x0B => "SleepThread",
                0x11 => "SignalEvent",
                0x12 => "ClearEvent",
                0x16 => "CloseHandle",
                0x17 => "ResetSignal",
                0x18 => "WaitSynchronization",
                0x19 => "CancelSynchronization",
                0x1A => "ArbitrateLock",
                0x1B => "ArbitrateUnlock",
                0x1C => "WaitProcessWideKey",
                0x1D => "SignalProcessWideKey",
                0x1E => "GetSystemTick",
                0x21 => "SendSyncRequest",
                0x25 => "GetThreadId",
                0x29 => "GetInfo",
                0x34 => "WaitForAddress",
                0x35 => "SignalToAddress",
                _ => $"svc0x{id:X2}",
            };
        }

        private static void Report()
        {
            try
            {
                long now = Stopwatch.GetTimestamp();
                double seconds = (now - _lastReport) / (double)Stopwatch.Frequency;
                _lastReport = now;

                if (seconds <= 0)
                {
                    return;
                }

                long compiles = Interlocked.Exchange(ref _compileCount, 0);
                long compileTicks = Interlocked.Exchange(ref _compileTicks, 0);
                long maxTicks = Interlocked.Exchange(ref _compileMaxTicks, 0);
                long guestBytes = Interlocked.Exchange(ref _compileGuestBytes, 0);

                List<(int Id, long Ticks, long Calls)> svcs = new();

                for (int id = 0; id < SvcSlots; id++)
                {
                    long ticks = Interlocked.Exchange(ref _svcTicks[id], 0);
                    long calls = Interlocked.Exchange(ref _svcCalls[id], 0);

                    if (calls != 0)
                    {
                        svcs.Add((id, ticks, calls));
                    }
                }

                svcs.Sort((a, b) => b.Ticks.CompareTo(a.Ticks));

                StringBuilder sb = new();
                sb.Append($"DIAGNOSTICS: guest CPU profile ({seconds:F1} s): JIT compiles/s={compiles / seconds:F0}, compile-ms/s={Ms(compileTicks) / seconds:F1}, longest-compile-ms={Ms(maxTicks):F1}, guest-KiB/s={guestBytes / 1024.0 / seconds:F0}; SVC wall-ms/s (calls/s):");

                for (int i = 0; i < Math.Min(TopSvcs, svcs.Count); i++)
                {
                    (int id, long ticks, long calls) = svcs[i];
                    sb.Append($"{(i == 0 ? " " : ", ")}{SvcName(id)}={Ms(ticks) / seconds:F1} ({calls / seconds:F0})");
                }

                if (_threadSampling)
                {
                    SampleThreads(seconds, sb);
                }

                sb.Append('.');

                Logger.Notice.Print(LogClass.Cpu, sb.ToString());
            }
            catch (Exception e)
            {
                _threadSampling = false;
                Logger.Warning?.Print(LogClass.Cpu, $"DIAGNOSTICS: guest CPU profile report failed: {e.Message}");
            }
        }

        private static unsafe string ThreadName(uint port, byte* buffer, int length)
        {
            nint pthread = pthread_from_mach_thread_np(port);

            if (pthread != 0 && pthread_getname_np(pthread, buffer, (nuint)length) == 0)
            {
                int end = 0;

                while (end < length && buffer[end] != 0)
                {
                    end++;
                }

                if (end != 0)
                {
                    return Encoding.UTF8.GetString(buffer, end);
                }
            }

            return $"thread-{port:x}";
        }

        private static unsafe void SampleThreads(double seconds, StringBuilder sb)
        {
            if (task_threads(_task, out nint list, out uint count) != 0)
            {
                return;
            }

            Dictionary<uint, long> current = new((int)count);
            List<(uint Port, double Percent)> rows = new();
            double total = 0;
            int* info = stackalloc int[ThreadBasicInfoCount];

            for (int i = 0; i < count; i++)
            {
                uint port = (uint)Marshal.ReadInt32(list, i * sizeof(uint));
                uint infoCount = ThreadBasicInfoCount;

                if (thread_info(port, ThreadBasicInfo, info, ref infoCount) == 0)
                {
                    long micros = ((long)info[0] + info[2]) * 1_000_000L + info[1] + info[3];

                    current[port] = micros;

                    if (sb != null && _lastThreadMicros.TryGetValue(port, out long previous))
                    {
                        double percent = (micros - previous) / 10_000.0 / seconds;

                        total += percent;

                        if (percent >= 1.0)
                        {
                            rows.Add((port, percent));
                        }
                    }
                }
            }

            if (sb != null)
            {
                rows.Sort((a, b) => b.Percent.CompareTo(a.Percent));

                byte* name = stackalloc byte[64];

                sb.Append("; thread CPU %:");

                for (int i = 0; i < Math.Min(TopThreads, rows.Count); i++)
                {
                    sb.Append($"{(i == 0 ? " " : ", ")}{ThreadName(rows[i].Port, name, 64)}={rows[i].Percent:F0}");
                }

                sb.Append($"; process-total={total:F0}% across {count} threads");
            }

            for (int i = 0; i < count; i++)
            {
                mach_port_deallocate(_task, (uint)Marshal.ReadInt32(list, i * sizeof(uint)));
            }

            vm_deallocate(_task, (nuint)list, (nuint)(count * sizeof(uint)));

            _lastThreadMicros = current;
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """        public Translator(IMemoryManager memory, AddressTable<ulong> functionTable)
        {
            Memory = memory;
""",
    """        public Translator(IMemoryManager memory, AddressTable<ulong> functionTable)
        {
            Memory = memory;

            GuestCpuProfiler.Configure();
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """        private CompiledFunction Compile(ulong address, ExecutionMode mode)
        {
            return AarchCompiler.Compile(CpuPresets.CortexA57, Memory, address, FunctionTable, Stubs.DispatchStub, mode, RuntimeInformation.ProcessArchitecture);
        }""",
    """        private CompiledFunction Compile(ulong address, ExecutionMode mode)
        {
            long profileCompile = GuestCpuProfiler.Begin();

            CompiledFunction func = AarchCompiler.Compile(CpuPresets.CortexA57, Memory, address, FunctionTable, Stubs.DispatchStub, mode, RuntimeInformation.ProcessArchitecture);

            GuestCpuProfiler.EndCompile(profileCompile, func.GuestCodeLength);

            return func;
        }"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/NativeInterface.cs",
    """        public static void SupervisorCall(ulong address, int imm)
        {
            GetContext().OnSupervisorCall(address, imm);
        }""",
    """        public static void SupervisorCall(ulong address, int imm)
        {
            long profileSvc = GuestCpuProfiler.Begin();

            GetContext().OnSupervisorCall(address, imm);

            GuestCpuProfiler.EndSvc(profileSvc, imm);
        }"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_TEXTURE_POOL_COUNTERS", (nativeSettingsManager.experimentalPoolCounters(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_TEXTURE_POOL_COUNTERS", (nativeSettingsManager.experimentalPoolCounters(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_GUEST_CPU_PROFILE", (nativeSettingsManager.experimentalGuestCpuProfile(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Guest CPU Profiling", icon: "cpu",
                                isOn: nativeSettingsManager.experimentalGuestCpuProfile(false).projectedValue,
                                info: "Diagnostics only: every 5 seconds logs JIT compile time, time in system calls and the busiest threads' CPU use. Small overhead; leave OFF for normal play. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs", "MELONX_GUEST_CPU_PROFILE")
assert_contains("src/Ryujinx.Cpu/LightningJit/Translator.cs", "GuestCpuProfiler.EndCompile(profileCompile, func.GuestCodeLength);")
assert_contains("src/Ryujinx.Cpu/LightningJit/NativeInterface.cs", "GuestCpuProfiler.EndSvc(profileSvc, imm);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalGuestCpuProfile(false).projectedValue")

# Patch 57: buffer binding cache (toggle "Buffer Binding Cache", default off).
# BOTW's GPU-thread profile at Vah Ruta (builds 131-132) puts buffer commits at 120-177 ms/s
# (~5 ms of every frame, far above textures at 30-40 ms/s) with 45,000-75,000 draws/s. On draws
# where a binding has not changed, the emulator still re-syncs every bound uniform, storage,
# vertex and index buffer, and each re-sync starts with a binary search of the buffer list to
# find the buffer that holds the range. This caches that lookup per binding slot and reuses
# it while the binding's range and the buffer list are unchanged; any buffer added, removed,
# joined or evicted bumps a generation number that invalidates every cached lookup. The
# memory sync itself (LRU touch, virtual-buffer copy, dirty tracking) still runs on every draw,
# so data stays exactly as fresh as before. All buffer list changes happen on the GPU thread.
(ROOT / "src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Threading;

namespace Ryujinx.Graphics.Gpu.Memory
{
    /// <summary>
    /// Experimental: reuse the buffer found for an unchanged binding instead of searching the
    /// buffer list again on every draw. Controlled by MELONX_BUFFER_BINDING_CACHE (default off).
    /// </summary>
    static class BufferBindingCache
    {
        private static int _configured;

        public static bool Enabled { get; private set; }

        public static void Configure()
        {
            if (Interlocked.Exchange(ref _configured, 1) != 0)
            {
                return;
            }

            Enabled = Environment.GetEnvironmentVariable("MELONX_BUFFER_BINDING_CACHE") == "1";

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: buffer binding cache={Enabled}.");
        }
    }

    /// <summary>
    /// The buffer that held a binding's range when it was last looked up.
    /// </summary>
    struct BufferBindingCacheEntry
    {
        public BufferCache Cache;
        public Buffer Buffer;
        public ulong Address;
        public ulong Size;
        public int Generation;
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private void AddBuffer(Buffer buffer)
        {
            _buffers.Add(buffer);""",
    """        // Bumped whenever the buffer list changes; invalidates cached binding lookups.
        private int _bindingGeneration;

        private void AddBuffer(Buffer buffer)
        {
            _bindingGeneration++;
            _buffers.Add(buffer);"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private void RemoveBuffers(Buffer[] buffers)
        {
            _buffers.RemoveRange(buffers[0], buffers[^1]);""",
    """        private void RemoveBuffers(Buffer[] buffers)
        {
            _bindingGeneration++;
            _buffers.RemoveRange(buffers[0], buffers[^1]);"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """                if (buffer != protectedBuffer && buffer.CanEvict())
                {
                    _buffers.Remove(buffer);""",
    """                if (buffer != protectedBuffer && buffer.CanEvict())
                {
                    _bindingGeneration++;
                    _buffers.Remove(buffer);"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private void SynchronizeBufferRange(ulong address, ulong size, bool copyBackVirtual)
        {""",
    """        /// <summary>
        /// Same as <see cref="SynchronizeBufferRange(MultiRange)"/>, but reuses the buffer found for the
        /// binding last time while its range and the buffer list are unchanged.
        /// </summary>
        public void SynchronizeBufferRangeCached(MultiRange range, ref BufferBindingCacheEntry entry)
        {
            if (range.Count != 1)
            {
                SynchronizeBufferRange(range);
                return;
            }

            MemoryRange subRange = range.GetSubRange(0);
            ulong address = subRange.Address;
            ulong size = subRange.Size;

            if (size == 0 || address == MemoryManager.PteUnmapped)
            {
                return;
            }

            Buffer buffer = entry.Buffer;

            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                entry.Address != address ||
                entry.Size != size)
            {
                buffer = GetOrCreateBuffer(address, size, BufferStage.None);

                if (buffer == null)
                {
                    entry = default;
                    SynchronizeBufferRange(range);
                    return;
                }

                entry.Cache = this;
                entry.Buffer = buffer;
                entry.Address = address;
                entry.Size = size;
                entry.Generation = _bindingGeneration;
            }

            Touch(buffer);
            buffer.CopyFromDependantVirtualBuffers();
            buffer.SynchronizeMemory(address, size);
        }

        private void SynchronizeBufferRange(ulong address, ulong size, bool copyBackVirtual)
        {"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        private readonly BufferAssignment[] _ranges;
""",
    """        private readonly BufferAssignment[] _ranges;

        private BufferBindingCacheEntry _indexSyncCache;
        private readonly BufferBindingCacheEntry[] _vertexSyncCache = new BufferBindingCacheEntry[Constants.TotalVertexBuffers];
        private BufferBindingCacheEntry[] _gpUniformSyncCache;
        private BufferBindingCacheEntry[] _gpStorageSyncCache;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            _context = context;
            _channel = channel;

            _indexBuffer.Range = new MultiRange(MemoryManager.PteUnmapped, 0UL);""",
    """            _context = context;
            _channel = channel;

            BufferBindingCache.Configure();

            _indexBuffer.Range = new MultiRange(MemoryManager.PteUnmapped, 0UL);"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                else if (!_indexBuffer.Range.IsUnmapped)
                {
                    bufferCache.SynchronizeBufferRange(_indexBuffer.Range);
                }""",
    """                else if (!_indexBuffer.Range.IsUnmapped)
                {
                    if (BufferBindingCache.Enabled)
                    {
                        bufferCache.SynchronizeBufferRangeCached(_indexBuffer.Range, ref _indexSyncCache);
                    }
                    else
                    {
                        bufferCache.SynchronizeBufferRange(_indexBuffer.Range);
                    }
                }"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                    bufferCache.SynchronizeBufferRange(vb.Range);
""",
    """                    if (BufferBindingCache.Enabled)
                    {
                        bufferCache.SynchronizeBufferRangeCached(vb.Range, ref _vertexSyncCache[index]);
                    }
                    else
                    {
                        bufferCache.SynchronizeBufferRange(vb.Range);
                    }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        private void UpdateBuffers(BuffersPerStage[] bindings)
        {
            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                ref BuffersPerStage buffers = ref bindings[(int)stage - 1];

                for (int index = 0; index < buffers.Count; index++)
                {
                    ref BufferDescriptor binding = ref buffers.Bindings[index];

                    BufferBounds bounds = buffers.Buffers[binding.Slot];

                    if (bounds.IsUnmapped)
                    {
                        continue;
                    }

                    _channel.MemoryManager.Physical.BufferCache.SynchronizeBufferRange(bounds.Range);
                }
            }
        }""",
    """        private void UpdateBuffers(BuffersPerStage[] bindings)
        {
            BufferBindingCacheEntry[] syncCache = null;

            if (BufferBindingCache.Enabled)
            {
                int slots = bindings[0].Buffers.Length;

                syncCache = ReferenceEquals(bindings, _gpUniformBuffers)
                    ? _gpUniformSyncCache ??= new BufferBindingCacheEntry[Constants.ShaderStages * slots]
                    : _gpStorageSyncCache ??= new BufferBindingCacheEntry[Constants.ShaderStages * slots];
            }

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                ref BuffersPerStage buffers = ref bindings[(int)stage - 1];

                for (int index = 0; index < buffers.Count; index++)
                {
                    ref BufferDescriptor binding = ref buffers.Bindings[index];

                    BufferBounds bounds = buffers.Buffers[binding.Slot];

                    if (bounds.IsUnmapped)
                    {
                        continue;
                    }

                    if (syncCache != null)
                    {
                        int cacheIndex = ((int)stage - 1) * buffers.Buffers.Length + binding.Slot;

                        _channel.MemoryManager.Physical.BufferCache.SynchronizeBufferRangeCached(bounds.Range, ref syncCache[cacheIndex]);
                    }
                    else
                    {
                        _channel.MemoryManager.Physical.BufferCache.SynchronizeBufferRange(bounds.Range);
                    }
                }
            }
        }"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_GUEST_CPU_PROFILE", (nativeSettingsManager.experimentalGuestCpuProfile(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_GUEST_CPU_PROFILE", (nativeSettingsManager.experimentalGuestCpuProfile(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_BUFFER_BINDING_CACHE", (nativeSettingsManager.experimentalBufferBindingCache(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Buffer Binding Cache", icon: "square.stack.3d.up",
                                isOn: nativeSettingsManager.experimentalBufferBindingCache(false).projectedValue,
                                info: "Experimental: skips repeating the buffer search for unchanged bindings on every draw, to cut GPU-thread time in draw-heavy scenes. Buffer data is still checked on every draw. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs", "MELONX_BUFFER_BINDING_CACHE")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs", "public void SynchronizeBufferRangeCached(MultiRange range, ref BufferBindingCacheEntry entry)")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "SynchronizeBufferRangeCached(bounds.Range, ref syncCache[cacheIndex]);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalBufferBindingCache(false).projectedValue")

# Patch 58: Parallel Pipeline Cache Load (MELONX_PARALLEL_CACHE_LOAD, default off).
# The first launch after an install spent up to four minutes at ~4% CPU in "Vulkan pipeline
# cache initialized": the main snapshot and five worker snapshots are handed to MoltenVK one
# after another. With the toggle on, all six are created at once on the thread pool (each
# cache is a separate Vulkan object, so creation is independent). Off keeps the sequential load.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            long mainSnapshotBytes;
            PipelineCache mainCache;

            using (MappedSnapshot mainSnapshot = OpenSnapshot(mainCachePath, MainCacheBudget))
            {
                mainSnapshotBytes = mainSnapshot?.Length ?? 0;
                mainCache = CreateCache(mainSnapshot, "main");
            }

            _mainState = new(
                mainCache,
                mainCachePath,
                "main",
                MainCacheBudget,
                mainSnapshotBytes);

            int loadedWorkerCaches = 0;
            
            for (int index = 0; index < workerCount; index++)
            {
                using MappedSnapshot workerSnapshot = OpenSnapshot(workerCachePaths[index], workerBudget);

                if (workerSnapshot != null)
                {
                    loadedWorkerCaches++;
                }

                string description = $"worker {index}";

                _workerStates[index] = new(
                    CreateCache(workerSnapshot, description),
                    workerCachePaths[index],
                    description,
                    workerBudget,
                    workerSnapshot?.Length ?? 0);
            }
""",
    """            bool parallelLoad = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_PARALLEL_CACHE_LOAD", false);
            long loadStart = System.Diagnostics.Stopwatch.GetTimestamp();

            // Slot workerCount is the main cache; the others are the worker shards.
            PipelineCache[] loadedCaches = new PipelineCache[workerCount + 1];
            long[] loadedBytes = new long[workerCount + 1];

            void LoadSlot(int slot)
            {
                bool isMain = slot == workerCount;

                using MappedSnapshot snapshot = OpenSnapshot(isMain ? mainCachePath : workerCachePaths[slot], isMain ? MainCacheBudget : workerBudget);

                loadedBytes[slot] = snapshot?.Length ?? 0;
                loadedCaches[slot] = CreateCache(snapshot, isMain ? "main" : $"worker {slot}");
            }

            if (parallelLoad)
            {
                try
                {
                    System.Threading.Tasks.Parallel.For(0, workerCount + 1, LoadSlot);
                }
                catch (AggregateException exception) when (exception.InnerExceptions.Count >= 1)
                {
                    System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(exception.InnerExceptions[0]).Throw();
                }
            }
            else
            {
                LoadSlot(workerCount);

                for (int index = 0; index < workerCount; index++)
                {
                    LoadSlot(index);
                }
            }

            long mainSnapshotBytes = loadedBytes[workerCount];

            _mainState = new(
                loadedCaches[workerCount],
                mainCachePath,
                "main",
                MainCacheBudget,
                mainSnapshotBytes);

            int loadedWorkerCaches = 0;

            for (int index = 0; index < workerCount; index++)
            {
                if (loadedBytes[index] != 0)
                {
                    loadedWorkerCaches++;
                }

                _workerStates[index] = new(
                    loadedCaches[index],
                    workerCachePaths[index],
                    $"worker {index}",
                    workerBudget,
                    loadedBytes[index]);
            }

            Logger.Notice.PrintMsg(
                LogClass.Gpu,
                $"DIAGNOSTICS: parallel pipeline cache load={parallelLoad}; {workerCount + 1} caches loaded in {System.Diagnostics.Stopwatch.GetElapsedTime(loadStart).TotalMilliseconds:F0} ms.");
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_BUFFER_BINDING_CACHE", (nativeSettingsManager.experimentalBufferBindingCache(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_BUFFER_BINDING_CACHE", (nativeSettingsManager.experimentalBufferBindingCache(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_PARALLEL_CACHE_LOAD", (nativeSettingsManager.experimentalParallelCacheLoad(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Parallel Pipeline Cache Load", icon: "square.stack.3d.down.right",
                                isOn: nativeSettingsManager.experimentalParallelCacheLoad(false).projectedValue,
                                info: "Experimental: loads the six saved Vulkan pipeline caches at the same time instead of one after another, to shorten the first launch after an install or update. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "MELONX_PARALLEL_CACHE_LOAD")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "System.Threading.Tasks.Parallel.For(0, workerCount + 1, LoadSlot);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalParallelCacheLoad(false).projectedValue")

# Patch 59: Async Metal Submission (MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS=0 at app start, default off).
# BOTW's render thread (GUI.RenderLoop) runs at 43-60% of a core; with synchronous submits MoltenVK
# encodes each submitted command buffer into Metal on that thread inside vkQueueSubmit. With the
# toggle on, MoltenVK encodes and commits on its own queue thread instead. MetalFX encodes onto the
# same Metal queue directly from the render thread, which async submission could reorder, so MetalFX
# reports itself unavailable (bilinear fallback) while the toggle is on. Read at app start.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    for env in environment { env.set() }
""",
    """    let asyncMetalSubmits: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalAsyncMetalSubmits", default: false).value
    if asyncMetalSubmits {
        environment.append(.init(string: "MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS", value: "0"))
    }

    for env in environment { env.set() }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            PhysicalDeviceProperties properties = physicalDevice.PhysicalDeviceProperties;
""",
    """            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: MoltenVK app-start flags synchronous-queue-submits={Environment.GetEnvironmentVariable("MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS") ?? "default"}.");

            PhysicalDeviceProperties properties = physicalDevice.PhysicalDeviceProperties;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Effects/MetalFxScalingFilter.cs",
    """                _available = _metalDevice != nint.Zero &&
                    _metalCommandQueue != nint.Zero &&
                    Invoke(ProbeCallback, ref request);
""",
    """                // MetalFX commits its own Metal command buffer on the render thread. With MoltenVK
                // submitting asynchronously, that could run before the frame it scales.
                bool asyncMetalSubmits = Environment.GetEnvironmentVariable("MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS") == "0";

                if (asyncMetalSubmits)
                {
                    Logger.Notice.Print(LogClass.Gpu, "DIAGNOSTICS: MetalFX disabled because Async Metal Submission is on.");
                }

                _available = !asyncMetalSubmits &&
                    _metalDevice != nint.Zero &&
                    _metalCommandQueue != nint.Zero &&
                    Invoke(ProbeCallback, ref request);
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Async Metal Submission", icon: "arrow.triangle.branch",
                                isOn: nativeSettingsManager.experimentalAsyncMetalSubmits(false).projectedValue,
                                info: "Experimental: MoltenVK turns submitted GPU work into Metal commands on its own thread instead of the render thread. MetalFX scaling is turned off while this is on (bilinear is used instead). Takes effect after fully closing and reopening MeloNX.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "experimentalAsyncMetalSubmits")
assert_contains("src/Ryujinx.Graphics.Vulkan/Effects/MetalFxScalingFilter.cs", "_available = !asyncMetalSubmits &&")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalAsyncMetalSubmits(false).projectedValue")

# Patch 60: Metal Heap Allocation (MVK_CONFIG_USE_MTLHEAP=1 at app start, default off).
# Without heaps MoltenVK allocates a separate Metal resource for every image and buffer the
# backend creates. With heaps it sub-allocates them from the VkDeviceMemory blocks the backend
# already allocates, which makes resource creation during streaming cheaper. Read at app start.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    for env in environment { env.set() }
""",
    """    let metalHeaps: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalMetalHeaps", default: false).value
    if metalHeaps {
        environment.append(.init(string: "MVK_CONFIG_USE_MTLHEAP", value: "1"))
    }

    for env in environment { env.set() }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """synchronous-queue-submits={Environment.GetEnvironmentVariable("MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS") ?? "default"}.");""",
    """synchronous-queue-submits={Environment.GetEnvironmentVariable("MVK_CONFIG_SYNCHRONOUS_QUEUE_SUBMITS") ?? "default"}, use-mtlheap={Environment.GetEnvironmentVariable("MVK_CONFIG_USE_MTLHEAP") ?? "default"}.");"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Metal Heap Allocation", icon: "memorychip",
                                isOn: nativeSettingsManager.experimentalMetalHeaps(false).projectedValue,
                                info: "Experimental: MoltenVK places textures and buffers inside larger Metal heaps instead of allocating each one separately, to make resource creation cheaper while the game streams. Takes effect after fully closing and reopening MeloNX.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "MVK_CONFIG_USE_MTLHEAP")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "use-mtlheap=")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalMetalHeaps(false).projectedValue")

# Patch 61: JIT Warm Start (MELONX_JIT_WARM_START, default off).
# Guest code is translated the first time the game reaches it, so arriving somewhere new costs
# translation on the guest thread (BOTW build 132: 126-144 ms/s of compiles on a warp arrival,
# one 87 ms compile). With the toggle on, each translated function's address, length and code
# hash are recorded per title. On the next launch a background thread translates them before
# the game gets there, skipping any whose guest code is not mapped or no longer hashes the same.
(ROOT / "src/Ryujinx.Cpu/LightningJit/JitWarmStart.cs").write_text("""using Ryujinx.Common;
using Ryujinx.Common.Configuration;
using Ryujinx.Common.Logging;
using Ryujinx.Cpu.LightningJit.State;
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;

namespace Ryujinx.Cpu.LightningJit
{
    /// <summary>
    /// Experimental: records which guest functions were translated and, on the next launch of
    /// the same title, translates them on a background thread before the game reaches them.
    /// Controlled by MELONX_JIT_WARM_START (default off).
    /// </summary>
    static class JitWarmStart
    {
        private const int Magic = 0x4D4A5753;
        private const int Version = 1;
        private const int MaxEntries = 150_000;
        private const int SaveIntervalMs = 60_000;
        private const int RetryDelayMs = 20_000;

        private readonly struct Entry(ulong address, uint length, Hash128 hash, byte mode)
        {
            public readonly ulong Address = address;
            public readonly uint Length = length;
            public readonly Hash128 Hash = hash;
            public readonly byte Mode = mode;
        }

        private static int _started;
        private static int _generation;
        private static bool _enabled;
        private static Translator _owner;
        private static string _path;
        private static Timer _saveTimer;

        private static readonly object _saveLock = new();
        private static readonly object _warmLock = new();
        private static readonly ConcurrentQueue<Entry> _recorded = new();
        private static List<Entry> _entries = new();
        private static HashSet<ulong> _known = new();

        public static void Configure()
        {
            _enabled = Environment.GetEnvironmentVariable("MELONX_JIT_WARM_START") == "1";

            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: JIT warm start={_enabled}.");
        }

        /// <summary>
        /// Called when a guest thread starts running. The first call for a title loads its
        /// profile and starts the background translation.
        /// </summary>
        public static void OnExecute(Translator translator)
        {
            if (!_enabled || Interlocked.Exchange(ref _started, 1) != 0)
            {
                return;
            }

            if (!translator.SupportsWarmStart)
            {
                Logger.Notice.Print(LogClass.Cpu, "DIAGNOSTICS: JIT warm start inactive; it needs the dual-mapped JIT.");
                return;
            }

            string titleId = Ryujinx.Common.TitleIDs.CurrentApplication.Value.OrDefault();

            if (string.IsNullOrEmpty(titleId) || titleId.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 || string.IsNullOrEmpty(AppDataManager.BaseDirPath))
            {
                Logger.Notice.Print(LogClass.Cpu, "DIAGNOSTICS: JIT warm start inactive; no title id.");
                return;
            }

            _owner = translator;
            _path = Path.Combine(AppDataManager.BaseDirPath, "cache", "jit", $"{titleId.ToUpperInvariant()}.warmstart");

            List<Entry> loaded = Load(_path);

            lock (_saveLock)
            {
                _entries = loaded;
                _known = new HashSet<ulong>(loaded.Count);

                foreach (Entry entry in loaded)
                {
                    _known.Add(entry.Address);
                }
            }

            _saveTimer = new Timer(_ => Save(), null, SaveIntervalMs, SaveIntervalMs);

            int generation = Volatile.Read(ref _generation);

            Thread thread = new(() => WarmLoop(translator, loaded, generation))
            {
                IsBackground = true,
                Name = "Cpu.JitWarmStart",
                Priority = ThreadPriority.BelowNormal,
            };

            thread.Start();
        }

        /// <summary>
        /// Records a function the game itself needed translated.
        /// </summary>
        public static void Record(Translator translator, ulong address, int guestLength, ExecutionMode mode)
        {
            if (!_enabled || !ReferenceEquals(translator, _owner) || guestLength <= 0)
            {
                return;
            }

            try
            {
                Hash128 hash = Hash128.ComputeHash(translator.Memory.GetSpan(address, guestLength));

                _recorded.Enqueue(new Entry(address, (uint)guestLength, hash, (byte)mode));
            }
            catch (Exception)
            {
                // The code was just translated from this range; if it cannot be read back, skip it.
            }
        }

        public static void OnDispose(Translator translator)
        {
            if (_enabled && ReferenceEquals(translator, _owner))
            {
                // Wait for an in-flight background translation before the translator frees its tables.
                lock (_warmLock)
                {
                    Interlocked.Increment(ref _generation);
                }

                _saveTimer?.Dispose();
                _saveTimer = null;
                Save();

                // Let the next game launched in this app session start its own warm start.
                lock (_saveLock)
                {
                    _entries = new();
                    _known = new();
                    _path = null;
                    _recorded.Clear();
                }

                _owner = null;
                Volatile.Write(ref _started, 0);
            }
        }

        private static void WarmLoop(Translator translator, List<Entry> entries, int generation)
        {
            long start = Stopwatch.GetTimestamp();
            int translated = 0, alreadyTranslated = 0, changed = 0, failed = 0;
            List<Entry> unmapped = new();

            foreach (Entry entry in entries)
            {
                WarmOne(translator, generation, entry, ref translated, ref alreadyTranslated, ref changed, ref failed, unmapped);
            }

            int firstPassUnmapped = unmapped.Count;

            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: JIT warm start translated {translated} of {entries.Count} recorded functions in {Stopwatch.GetElapsedTime(start).TotalMilliseconds:F0} ms (already translated {alreadyTranslated}, not mapped yet {firstPassUnmapped}, code changed {changed}, failed {failed}).");

            if (firstPassUnmapped == 0)
            {
                return;
            }

            // Code loaded after the main executable (for example plug-in modules) may not be mapped yet.
            Thread.Sleep(RetryDelayMs);

            if (generation != Volatile.Read(ref _generation))
            {
                return;
            }

            List<Entry> retry = unmapped;
            unmapped = new();
            translated = 0;

            foreach (Entry entry in retry)
            {
                WarmOne(translator, generation, entry, ref translated, ref alreadyTranslated, ref changed, ref failed, unmapped);
            }

            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: JIT warm start retry translated {translated} of {retry.Count} functions that were not mapped at launch (still not mapped {unmapped.Count}).");
        }

        private static void WarmOne(Translator translator, int generation, Entry entry, ref int translated, ref int alreadyTranslated, ref int changed, ref int failed, List<Entry> unmapped)
        {
            lock (_warmLock)
            {
                if (generation != Volatile.Read(ref _generation))
                {
                    return;
                }

                WarmOneLocked(translator, entry, ref translated, ref alreadyTranslated, ref changed, ref failed, unmapped);
            }
        }

        private static void WarmOneLocked(Translator translator, Entry entry, ref int translated, ref int alreadyTranslated, ref int changed, ref int failed, List<Entry> unmapped)
        {
            try
            {
                if (!translator.Memory.IsMapped(entry.Address) || !translator.Memory.IsMapped(entry.Address + entry.Length - 1))
                {
                    unmapped.Add(entry);
                    return;
                }

                if (Hash128.ComputeHash(translator.Memory.GetSpan(entry.Address, (int)entry.Length)) != entry.Hash)
                {
                    changed++;
                    return;
                }

                if (translator.WarmTranslate(entry.Address, (ExecutionMode)entry.Mode))
                {
                    translated++;
                }
                else
                {
                    alreadyTranslated++;
                }
            }
            catch (Exception)
            {
                failed++;
            }
        }

        private static List<Entry> Load(string path)
        {
            List<Entry> entries = new();

            try
            {
                if (!File.Exists(path))
                {
                    Logger.Notice.Print(LogClass.Cpu, "DIAGNOSTICS: JIT warm start has no profile for this title yet; recording this session.");
                    return entries;
                }

                using BinaryReader reader = new(File.OpenRead(path));

                if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                {
                    Logger.Notice.Print(LogClass.Cpu, "DIAGNOSTICS: JIT warm start ignored a profile from another version.");
                    return entries;
                }

                int count = Math.Min(reader.ReadInt32(), MaxEntries);

                for (int index = 0; index < count; index++)
                {
                    ulong address = reader.ReadUInt64();
                    uint length = reader.ReadUInt32();
                    ulong low = reader.ReadUInt64();
                    ulong high = reader.ReadUInt64();
                    byte mode = reader.ReadByte();

                    entries.Add(new Entry(address, length, new Hash128(low, high), mode));
                }
            }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
            {
                Logger.Warning?.Print(LogClass.Cpu, $"JIT warm start could not read its profile: {exception.Message}");
                entries.Clear();
            }

            return entries;
        }

        private static void Save()
        {
            lock (_saveLock)
            {
                bool added = false;

                while (_recorded.TryDequeue(out Entry entry))
                {
                    if (_entries.Count < MaxEntries && _known.Add(entry.Address))
                    {
                        _entries.Add(entry);
                        added = true;
                    }
                }

                if (!added || _path == null)
                {
                    return;
                }

                try
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(_path));

                    string temporaryPath = _path + ".tmp";

                    using (BinaryWriter writer = new(File.Create(temporaryPath)))
                    {
                        writer.Write(Magic);
                        writer.Write(Version);
                        writer.Write(_entries.Count);

                        foreach (Entry entry in _entries)
                        {
                            writer.Write(entry.Address);
                            writer.Write(entry.Length);
                            writer.Write(entry.Hash.Low);
                            writer.Write(entry.Hash.High);
                            writer.Write(entry.Mode);
                        }
                    }

                    File.Move(temporaryPath, _path, overwrite: true);

                    Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: JIT warm start profile saved with {_entries.Count} functions.");
                }
                catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
                {
                    Logger.Warning?.Print(LogClass.Cpu, $"JIT warm start could not save its profile: {exception.Message}");
                }
            }
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """            GuestCpuProfiler.Configure();
""",
    """            GuestCpuProfiler.Configure();
            JitWarmStart.Configure();
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """            NativeInterface.RegisterThread(context, Memory, this);

            Stubs.DispatchLoop(context.NativeContextPtr, address);
""",
    """            NativeInterface.RegisterThread(context, Memory, this);

            JitWarmStart.OnExecute(this);

            Stubs.DispatchLoop(context.NativeContextPtr, address);
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """                CompiledFunction func = Compile(address, mode);

#pragma warning disable CA1416
                return _dualMappedNoWxCache.Map(func.Code, address, (ulong)func.GuestCodeLength);
#pragma warning restore CA1416
            }
""",
    """                CompiledFunction func = Compile(address, mode);

                JitWarmStart.Record(this, address, func.GuestCodeLength, mode);

#pragma warning disable CA1416
                return _dualMappedNoWxCache.Map(func.Code, address, (ulong)func.GuestCodeLength);
#pragma warning restore CA1416
            }
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """        private TranslatedFunction GetOrTranslate(ulong address, ExecutionMode mode)
""",
    """        internal bool SupportsWarmStart => _dualMappedNoWxCache != null;

        /// <summary>
        /// Translates a function ahead of the game needing it (JIT warm start).
        /// </summary>
        /// <returns>False if it was already translated</returns>
        internal bool WarmTranslate(ulong address, ExecutionMode mode)
        {
#pragma warning disable CA1416
            if (_disposed || _dualMappedNoWxCache == null || _dualMappedNoWxCache.TryGetCachedFunction(address, out _))
            {
                return false;
            }

            CompiledFunction func = AarchCompiler.Compile(CpuPresets.CortexA57, Memory, address, FunctionTable, Stubs.DispatchStub, mode, RuntimeInformation.ProcessArchitecture);

            _dualMappedNoWxCache.Map(func.Code, address, (ulong)func.GuestCodeLength);
#pragma warning restore CA1416

            return true;
        }

        private TranslatedFunction GetOrTranslate(ulong address, ExecutionMode mode)
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """            if (!_disposed)
            {
                if (disposing)
                {
""",
    """            if (!_disposed)
            {
                if (disposing)
                {
                    JitWarmStart.OnDispose(this);

"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_PARALLEL_CACHE_LOAD", (nativeSettingsManager.experimentalParallelCacheLoad(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_PARALLEL_CACHE_LOAD", (nativeSettingsManager.experimentalParallelCacheLoad(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_JIT_WARM_START", (nativeSettingsManager.experimentalJitWarmStart(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("JIT Warm Start", icon: "flame",
                                isOn: nativeSettingsManager.experimentalJitWarmStart(false).projectedValue,
                                info: "Experimental: remembers which game code was translated and translates it in the background at the next launch, so reaching new areas stutters less. The first session with this on only records. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Cpu/LightningJit/JitWarmStart.cs", "MELONX_JIT_WARM_START")
assert_contains("src/Ryujinx.Cpu/LightningJit/Translator.cs", "JitWarmStart.Record(this, address, func.GuestCodeLength, mode);")
assert_contains("src/Ryujinx.Cpu/LightningJit/Translator.cs", "JitWarmStart.OnExecute(this);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalJitWarmStart(false).projectedValue")

# Patch 62: Compile Burst Lanes (MELONX_COMPILE_BURST, default off).
# Arrivals (BOTW warps) queue many demanded pipelines at once: build 133 logged demanded-pipeline
# queue waits, draws skipped while pipelines compiled, and a frame wait after a second of skipped
# draws. Only two pipeline lanes and one shader lane take demanded work. With the toggle on, two
# more pipeline lanes and one more shader lane are added that take demanded work only, so they
# sit idle (blocked) during normal play and never take speculative work.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            _pipelineQueue = new("Pipeline", 1, demandWorkerCount: PipelineDemandWorkerCount);
""",
    """            _pipelineQueue = new("Pipeline", 1, demandWorkerCount: PipelineDemandWorkerCount);

            bool compileBurst = ExperimentalFlag("MELONX_COMPILE_BURST", false);

            if (compileBurst)
            {
                _pipelineQueue.AddBurstWorkers(2);
                _shaderQueue.AddBurstWorkers(1);
            }

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compile burst lanes={compileBurst}{(compileBurst ? " (pipeline +2, shader +1, demanded work only)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private readonly Thread[] _threads;
            private readonly string _name;
""",
    """            private readonly Thread[] _threads;
            private readonly List<Thread> _burstThreads = new();
            private readonly string _name;
            private long _burstJobs;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            public Task Schedule(Action<int> action, bool highPriority, bool demanded = false)
""",
    """            /// <summary>
            /// Adds lanes that only take demanded work, for bursts such as arriving in a new area.
            /// </summary>
            public void AddBurstWorkers(int count)
            {
                for (int index = 0; index < count; index++)
                {
                    int workerIndex = _threads.Length + index;

                    Thread thread = new(() => WorkerLoop(workerIndex, demandOnly: true, burstOnly: true))
                    {
                        IsBackground = true,
                        Name = $"Vulkan {_name} Burst Compile {index}",
                        Priority = ThreadPriority.Normal,
                    };

                    _burstThreads.Add(thread);
                    thread.Start();
                }
            }

            public Task Schedule(Action<int> action, bool highPriority, bool demanded = false)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private void WorkerLoop(int workerIndex, bool demandOnly)
            {
""",
    """            private void WorkerLoop(int workerIndex, bool demandOnly, bool burstOnly = false)
            {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                        while ((item = TryTake(demandOnly)) == null)
""",
    """                        while ((item = TryTake(demandOnly, burstOnly)) == null)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                    item.Execute(workerIndex);
""",
    """                    if (burstOnly)
                    {
                        long burstJobs = Interlocked.Increment(ref _burstJobs);

                        if ((burstJobs & 63) == 1)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: {_name} burst lanes have taken {burstJobs} demanded jobs.");
                        }
                    }

                    item.Execute(workerIndex);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private WorkItem TryTake(bool demandOnly)
            {
                LinkedListNode<WorkItem> node = _demandQueue.First;

                // While the game loads nothing is demanded yet, so demand lanes help with
                // the shader-cache load instead of idling.
                if (node == null && (!demandOnly || (_loadingPhase && LoadingParallelCompileEnabled)))
""",
    """            private WorkItem TryTake(bool demandOnly, bool burstOnly = false)
            {
                LinkedListNode<WorkItem> node = _demandQueue.First;

                // Burst lanes only ever take demanded work.
                if (node == null && burstOnly)
                {
                    return null;
                }

                // While the game loads nothing is demanded yet, so demand lanes help with
                // the shader-cache load instead of idling.
                if (node == null && (!demandOnly || (_loadingPhase && LoadingParallelCompileEnabled)))
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                foreach (Thread thread in _threads)
                {
                    thread.Join();
                }
""",
    """                foreach (Thread thread in _threads)
                {
                    thread.Join();
                }

                foreach (Thread thread in _burstThreads)
                {
                    thread.Join();
                }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_JIT_WARM_START", (nativeSettingsManager.experimentalJitWarmStart(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_JIT_WARM_START", (nativeSettingsManager.experimentalJitWarmStart(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_COMPILE_BURST", (nativeSettingsManager.experimentalCompileBurst(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Compile Burst Lanes", icon: "bolt.horizontal",
                                isOn: nativeSettingsManager.experimentalCompileBurst(false).projectedValue,
                                info: "Experimental: adds three compile threads that only pick up shaders and pipelines the game is waiting for, such as when arriving in a new area. They stay idle otherwise. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "_pipelineQueue.AddBurstWorkers(2);")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "TryTake(demandOnly, burstOnly)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalCompileBurst(false).projectedValue")

# Patch 63: Compile Thread QoS (MELONX_COMPILE_QOS, default off).
# The iPad Air M2 has four performance and four efficiency cores. During play the render, GPU
# and guest threads already use most of the performance cores (build 133: 60%, 59%, 34%, 26%, 26%),
# while speculative pipeline compiles (50-97 ms each) compete with them for the same cores. With
# the toggle on, compile threads tag themselves per job: speculative work after loading runs at
# utility QoS, which the scheduler keeps on efficiency cores, and demanded or loading-phase work at
# user-initiated QoS. Thread priorities are unchanged.
(ROOT / "src/Ryujinx.Graphics.Vulkan/CompileThreadQos.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Runtime.InteropServices;
using System.Threading;

namespace Ryujinx.Graphics.Vulkan
{
    /// <summary>
    /// Experimental: sets the Apple quality-of-service class of compile threads per job.
    /// Controlled by MELONX_COMPILE_QOS (default off).
    /// </summary>
    static partial class CompileThreadQos
    {
        private const int QosClassUserInitiated = 0x19;
        private const int QosClassUtility = 0x11;

        [ThreadStatic]
        private static int _currentClass;

        private static int _loggedResult;

        public static bool Enabled { get; private set; }

        [LibraryImport("libc")]
        private static partial int pthread_set_qos_class_self_np(int qosClass, int relativePriority);

        public static void Configure()
        {
            Enabled = (OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()) &&
                BackgroundCompilationScheduler.ExperimentalFlag("MELONX_COMPILE_QOS", false);

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compile thread QoS={Enabled}{(Enabled ? " (speculative after loading: utility; demanded and loading: user-initiated)" : "")}.");
        }

        /// <summary>
        /// Called by a compile thread before it runs a job.
        /// </summary>
        public static void ApplyForJob(bool demanded, bool loadingPhase)
        {
            if (!Enabled)
            {
                return;
            }

            int qosClass = demanded || loadingPhase ? QosClassUserInitiated : QosClassUtility;

            if (_currentClass == qosClass)
            {
                return;
            }

            _currentClass = qosClass;

            int result = pthread_set_qos_class_self_np(qosClass, 0);

            if (Interlocked.Exchange(ref _loggedResult, 1) == 0)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compile thread QoS first change {(result == 0 ? "applied" : $"failed, error {result}")}.");
            }
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            bool compileBurst = ExperimentalFlag("MELONX_COMPILE_BURST", false);
""",
    """            CompileThreadQos.Configure();

            bool compileBurst = ExperimentalFlag("MELONX_COMPILE_BURST", false);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                    if (burstOnly)
                    {
                        long burstJobs = Interlocked.Increment(ref _burstJobs);
""",
    """                    CompileThreadQos.ApplyForJob(item.Demanded || demandOnly, _loadingPhase);

                    if (burstOnly)
                    {
                        long burstJobs = Interlocked.Increment(ref _burstJobs);
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_COMPILE_BURST", (nativeSettingsManager.experimentalCompileBurst(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_COMPILE_BURST", (nativeSettingsManager.experimentalCompileBurst(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_COMPILE_QOS", (nativeSettingsManager.experimentalCompileQos(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Efficiency-Core Background Compiles", icon: "leaf",
                                isOn: nativeSettingsManager.experimentalCompileQos(false).projectedValue,
                                info: "Experimental: once the game has loaded, shader compiles the game is not yet waiting for run at a lower system priority that keeps them on the efficiency cores, leaving the performance cores to the game. Compiles the game is waiting for keep their priority. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/CompileThreadQos.cs", "MELONX_COMPILE_QOS")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "CompileThreadQos.ApplyForJob(item.Demanded || demandOnly, _loadingPhase);")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalCompileQos(false).projectedValue")

# Patch 64: Larger GC Nursery (DOTNET_GCgen0size=64 MiB at app start, default off).
# The .NET GC sizes its youngest generation from the CPU's last-level cache size, which it may not
# read on Apple chips, giving a small gen0 budget and frequent short collections that pause every
# managed thread, including the GPU, render and guest threads. With the toggle on, gen0 gets a
# 64 MiB budget. Read at app start. Guest CPU Profiling now also reports GC counts and pause time,
# so the effect can be measured either way.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    for env in environment { env.set() }
""",
    """    let largeGcNursery: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalLargeGcNursery", default: false).value
    if largeGcNursery {
        // Hexadecimal, as the runtime reads it: 64 MiB.
        environment.append(.init(string: "DOTNET_GCgen0size", value: "4000000"))
    }

    for env in environment { env.set() }
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs",
    """            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: guest CPU profiling flags guest-cpu-profile={Enabled}, thread-sampling={_threadSampling}.");
""",
    """            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: guest CPU profiling flags guest-cpu-profile={Enabled}, thread-sampling={_threadSampling}.");
            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: .NET GC app-start gen0size={Environment.GetEnvironmentVariable("DOTNET_GCgen0size") ?? "default"}, server={System.Runtime.GCSettings.IsServerGC}, latency={System.Runtime.GCSettings.LatencyMode}.");
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs",
    """        private static Dictionary<uint, long> _lastThreadMicros = new();
""",
    """        private static Dictionary<uint, long> _lastThreadMicros = new();
        private static int _lastGen0;
        private static int _lastGen1;
        private static int _lastGen2;
        private static double _lastGcPauseMs;
"""
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs",
    """                if (_threadSampling)
                {
                    SampleThreads(seconds, sb);
                }

                sb.Append('.');
""",
    """                if (_threadSampling)
                {
                    SampleThreads(seconds, sb);
                }

                int gen0 = GC.CollectionCount(0);
                int gen1 = GC.CollectionCount(1);
                int gen2 = GC.CollectionCount(2);
                double gcPauseMs = GC.GetTotalPauseDuration().TotalMilliseconds;

                sb.Append($"; GC/s gen0={(gen0 - _lastGen0) / seconds:F1}, gen1={(gen1 - _lastGen1) / seconds:F1}, gen2={(gen2 - _lastGen2) / seconds:F1}, gc-pause-ms/s={(gcPauseMs - _lastGcPauseMs) / seconds:F1}, managed-heap-MiB={GC.GetTotalMemory(false) / 1048576.0:F0}");

                _lastGen0 = gen0;
                _lastGen1 = gen1;
                _lastGen2 = gen2;
                _lastGcPauseMs = gcPauseMs;

                sb.Append('.');
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Larger GC Nursery", icon: "arrow.up.bin",
                                isOn: nativeSettingsManager.experimentalLargeGcNursery(false).projectedValue,
                                info: "Experimental: gives the .NET garbage collector's youngest generation 64 MB, so it collects less often. Each collection briefly pauses every emulator thread. Uses a little more memory. Takes effect after fully closing and reopening MeloNX.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "DOTNET_GCgen0size")
assert_contains("src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs", "gc-pause-ms/s=")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalLargeGcNursery(false).projectedValue")

# Patch 65: Eager GPU Flush (MELONX_EAGER_FLUSH, default off).
# When the emulated GPU waits on host GPU results (query and buffer readbacks), the backend enters
# fast-flush mode, submitting work every 1.5 ms so the host GPU starts sooner. It only enters that
# mode once waits average 1.5 ms per frame and leaves it below 0.1 ms. With the toggle on, it enters
# at 0.5 ms and leaves below 0.05 ms, so frames with moderate readback waits get early submission.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """        public AutoFlushCounter(VulkanRenderer gd)
        {
            _gd = gd;
        }
""",
    """        private readonly long _enterThreshold;
        private readonly long _exitThreshold;

        public AutoFlushCounter(VulkanRenderer gd)
        {
            _gd = gd;

            bool eagerFlush = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_EAGER_FLUSH", false);

            _enterThreshold = eagerFlush ? Stopwatch.Frequency / 2000 : _fastFlushEnterThreshold; // 0.5ms
            _exitThreshold = eagerFlush ? Stopwatch.Frequency / 20000 : _fastFlushExitThreshold; // 0.05ms

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: eager GPU flush={eagerFlush}; fast-flush enter-ms={_enterThreshold * 1000.0 / Stopwatch.Frequency:F2}, exit-ms={_exitThreshold * 1000.0 / Stopwatch.Frequency:F2}.");
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """            if (_fastFlushMode ? averageWait < _fastFlushExitThreshold : averageWait > _fastFlushEnterThreshold)
            {
                _fastFlushMode = !_fastFlushMode;
                Logger.Debug?.PrintMsg(LogClass.Gpu, $"Switched fast flush mode: ({_fastFlushMode})");
            }
""",
    """            if (_fastFlushMode ? averageWait < _exitThreshold : averageWait > _enterThreshold)
            {
                _fastFlushMode = !_fastFlushMode;
                Logger.Debug?.PrintMsg(LogClass.Gpu, $"Switched fast flush mode: ({_fastFlushMode})");

                if (_enterThreshold != _fastFlushEnterThreshold && ++_modeSwitches <= 64)
                {
                    Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: eager GPU flush fast-flush mode {(_fastFlushMode ? "entered" : "left")} at average wait {averageWait * 1000.0 / Stopwatch.Frequency:F2} ms.");
                }
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """        private bool _fastFlushMode;
""",
    """        private bool _fastFlushMode;
        private int _modeSwitches;
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_COMPILE_QOS", (nativeSettingsManager.experimentalCompileQos(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_COMPILE_QOS", (nativeSettingsManager.experimentalCompileQos(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_EAGER_FLUSH", (nativeSettingsManager.experimentalEagerFlush(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Eager GPU Flush", icon: "arrow.up.forward.circle",
                                isOn: nativeSettingsManager.experimentalEagerFlush(false).projectedValue,
                                info: "Experimental: when the game waits on GPU results, starts sending GPU work in smaller pieces sooner (from 0.5 ms of waiting per frame instead of 1.5 ms), so results come back earlier. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs", "MELONX_EAGER_FLUSH")
assert_contains("src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs", "averageWait < _exitThreshold : averageWait > _enterThreshold")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalEagerFlush(false).projectedValue")

# Patch 66: Render Thread Spin Wait (MELONX_RENDER_SPIN_WAIT, default off).
# The GPU thread hands commands to the render thread through a queue. Each time the render thread
# empties it, it blocks in the kernel and must be woken for the next command, at ~146,000 draws/s in
# BOTW. With the toggle on, the render thread first spins for up to 50 microseconds watching the queue,
# so commands that follow closely are picked up without a sleep and wake-up. It still blocks after that.
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """        private int _consumerPtr;
        private int _commandCount;
""",
    """        private int _consumerPtr;
        private int _commandCount;

        private readonly bool _renderSpinWait = Environment.GetEnvironmentVariable("MELONX_RENDER_SPIN_WAIT") == "1";
        private readonly long _renderSpinTicks = Stopwatch.Frequency / 20000; // 50us
        private long _renderSpins;
        private long _renderSpinHits;
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """            Ryujinx.Common.Utilities.GameThreadQos.Apply("render");
            // Power through the render queue until the Gpu thread work is done.

            while (_running)
            {
                _galWorkAvailable.Wait();
""",
    """            Ryujinx.Common.Utilities.GameThreadQos.Apply("render");
            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: render thread spin wait={_renderSpinWait}.");
            // Power through the render queue until the Gpu thread work is done.

            while (_running)
            {
                if (_renderSpinWait)
                {
                    SpinForWork();
                }

                _galWorkAvailable.Wait();
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """        internal SpanRef<T> CopySpan<T>(ReadOnlySpan<T> data) where T : unmanaged
""",
    """        /// <summary>
        /// Watches the queue briefly before the render thread blocks, so closely spaced commands
        /// do not each need a kernel wake-up.
        /// </summary>
        private void SpinForWork()
        {
            long deadline = Stopwatch.GetTimestamp() + _renderSpinTicks;
            bool hit = false;

            while (_running)
            {
                if (Volatile.Read(ref _commandCount) > 0 || Volatile.Read(ref _interruptAction) != null)
                {
                    hit = true;
                    break;
                }

                if (Stopwatch.GetTimestamp() >= deadline)
                {
                    break;
                }

                Thread.SpinWait(16);
            }

            long spins = ++_renderSpins;

            if (hit)
            {
                _renderSpinHits++;
            }

            if ((spins & 0x3FFFF) == 0)
            {
                Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: render thread spin wait found work in {_renderSpinHits * 100.0 / spins:F0}% of {spins} idle waits.");
            }
        }

        internal SpanRef<T> CopySpan<T>(ReadOnlySpan<T> data) where T : unmanaged
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_EAGER_FLUSH", (nativeSettingsManager.experimentalEagerFlush(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_EAGER_FLUSH", (nativeSettingsManager.experimentalEagerFlush(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_RENDER_SPIN_WAIT", (nativeSettingsManager.experimentalRenderSpinWait(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Render Thread Spin Wait", icon: "arrow.clockwise",
                                isOn: nativeSettingsManager.experimentalRenderSpinWait(false).projectedValue,
                                info: "Experimental: the render thread watches for new GPU commands for up to 50 microseconds before going to sleep, cutting wake-up delays between the GPU and render threads. Uses slightly more power. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs", "MELONX_RENDER_SPIN_WAIT")
assert_contains("src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs", "private void SpinForWork()")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalRenderSpinWait(false).projectedValue")

# Patch 67: GPU Queue Back-pressure Spin (MELONX_QUEUE_FULL_SPIN, default off).
# When the render thread falls behind (a frame stall, a pipeline wait on the render thread), the
# GPU thread fills the 10,000-command queue and then sleeps in 1 ms steps, which on iOS often
# oversleep, until space frees. Every full-queue episode is now counted, with the time spent
# waiting. With the toggle on, the GPU thread spins and yields for up to 2 ms instead, then falls
# back to the 1 ms sleeps, so it resumes as soon as the render thread frees space.
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """            while (_producerPtr == (Volatile.Read(ref _consumerPtr) + QueueCount - 1) % QueueCount)
            {
                // If incrementing the producer pointer would overflow, we need to wait.
                // _consumerPtr can only move forward, so there's no race to worry about here.

                Thread.Sleep(1);
            }
""",
    """            if (_producerPtr == (Volatile.Read(ref _consumerPtr) + QueueCount - 1) % QueueCount)
            {
                // If incrementing the producer pointer would overflow, we need to wait.
                // _consumerPtr can only move forward, so there's no race to worry about here.

                WaitForQueueSpace();
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """        private long _renderSpins;
        private long _renderSpinHits;
""",
    """        private long _renderSpins;
        private long _renderSpinHits;

        private readonly bool _queueFullSpin = Environment.GetEnvironmentVariable("MELONX_QUEUE_FULL_SPIN") == "1";
        private readonly long _queueFullSpinTicks = Stopwatch.Frequency / 500; // 2ms
        private long _queueFullCount;
        private long _queueFullTicks;
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """        internal SpanRef<T> CopySpan<T>(ReadOnlySpan<T> data) where T : unmanaged
""",
    """        private void WaitForQueueSpace()
        {
            long start = Stopwatch.GetTimestamp();
            SpinWait spinWait = new();

            while (_producerPtr == (Volatile.Read(ref _consumerPtr) + QueueCount - 1) % QueueCount)
            {
                if (_queueFullSpin && Stopwatch.GetTimestamp() - start < _queueFullSpinTicks)
                {
                    spinWait.SpinOnce(sleep1Threshold: -1);
                }
                else
                {
                    Thread.Sleep(1);
                }
            }

            long count = ++_queueFullCount;
            _queueFullTicks += Stopwatch.GetTimestamp() - start;

            if ((count & 255) == 1)
            {
                Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: GPU command queue full {count} times, {_queueFullTicks * 1000.0 / Stopwatch.Frequency:F0} ms waiting in total (back-pressure spin={_queueFullSpin}).");
            }
        }

        internal SpanRef<T> CopySpan<T>(ReadOnlySpan<T> data) where T : unmanaged
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_RENDER_SPIN_WAIT", (nativeSettingsManager.experimentalRenderSpinWait(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_RENDER_SPIN_WAIT", (nativeSettingsManager.experimentalRenderSpinWait(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_QUEUE_FULL_SPIN", (nativeSettingsManager.experimentalQueueFullSpin(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("GPU Queue Back-pressure Spin", icon: "arrow.left.arrow.right",
                                isOn: nativeSettingsManager.experimentalQueueFullSpin(false).projectedValue,
                                info: "Experimental: when the render thread falls behind and the GPU command queue fills up, the GPU thread waits for space for up to 2 ms without sleeping, instead of in 1 ms sleeps, so it resumes as soon as there is room. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs", "MELONX_QUEUE_FULL_SPIN")
assert_contains("src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs", "private void WaitForQueueSpace()")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalQueueFullSpin(false).projectedValue")

# Patch 68: Full Pipeline Prebuild (MELONX_FULL_PIPELINE_PREBUILD, default off).
# Each shader keeps a manifest of the pipeline variants (render states) the game used with it,
# up to 128. While loading, only 4 per shader and 1,024 in total are pre-built, so Age of Calamity
# left 588 of its 1,968 recorded variants unbuilt and BOTW 1,449 of 7,947. In AoC the shaders that
# then skipped draws or stalled during play (756FC548, 53ED1EED, 2EA2CB04) had 18-33 recorded
# variants each. With the toggle on, every recorded variant (up to 128 per shader, 16,384 total)
# is built while loading, and the first frame waits up to 180 s instead of 30 s for them.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """        private const int LoadingRecordedPipelineWarmupsPerShader = 4;
        private const int LoadingRecordedPipelineWarmupBudget = 1024;
""",
    """        private static int LoadingRecordedPipelineWarmupsPerShader => BackgroundCompilationScheduler.FullPipelinePrebuildEnabled ? 128 : 4;
        private static int LoadingRecordedPipelineWarmupBudget => BackgroundCompilationScheduler.FullPipelinePrebuildEnabled ? 16384 : 1024;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        public static bool ReadbackBarriersEnabled { get; private set; } = true;
""",
    """        public static bool ReadbackBarriersEnabled { get; private set; } = true;
        public static bool FullPipelinePrebuildEnabled { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            ReadbackBarriersEnabled = ExperimentalFlag("MELONX_READBACK_BARRIERS", true);
""",
    """            ReadbackBarriersEnabled = ExperimentalFlag("MELONX_READBACK_BARRIERS", true);
            FullPipelinePrebuildEnabled = ExperimentalFlag("MELONX_FULL_PIPELINE_PREBUILD", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: full pipeline prebuild={FullPipelinePrebuildEnabled}{(FullPipelinePrebuildEnabled ? " (all recorded variants, up to 128 per shader and 16384 total; first frame waits up to 180 s)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            long start = Stopwatch.GetTimestamp();
            bool drained = false;

            while (Stopwatch.GetElapsedTime(start).TotalMilliseconds < timeoutMs)
            {
                int remaining = Math.Max(1, timeoutMs - (int)Stopwatch.GetElapsedTime(start).TotalMilliseconds);
""",
    """            long start = Stopwatch.GetTimestamp();
            bool drained = false;

            if (FullPipelinePrebuildEnabled)
            {
                timeoutMs = Math.Max(timeoutMs, 180_000);
            }

            long nextProgress = 5_000;

            while (Stopwatch.GetElapsedTime(start).TotalMilliseconds < timeoutMs)
            {
                int remaining = Math.Max(1, timeoutMs - (int)Stopwatch.GetElapsedTime(start).TotalMilliseconds);

                if (FullPipelinePrebuildEnabled)
                {
                    // Wake every few seconds to report progress while every recorded variant is built.
                    remaining = Math.Min(remaining, 5_000);

                    long elapsedMs = (long)Stopwatch.GetElapsedTime(start).TotalMilliseconds;

                    if (elapsedMs >= nextProgress)
                    {
                        nextProgress = elapsedMs + 5_000;
                        Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: full pipeline prebuild {elapsedMs / 1000.0:F0} s in; {scheduler._pipelineQueue.PendingCount} pipeline and {scheduler._shaderQueue.PendingCount} shader jobs pending.");
                    }
                }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_QUEUE_FULL_SPIN", (nativeSettingsManager.experimentalQueueFullSpin(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_QUEUE_FULL_SPIN", (nativeSettingsManager.experimentalQueueFullSpin(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_FULL_PIPELINE_PREBUILD", (nativeSettingsManager.experimentalFullPipelinePrebuild(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Full Pipeline Prebuild", icon: "hammer",
                                isOn: nativeSettingsManager.experimentalFullPipelinePrebuild(false).projectedValue,
                                info: "Experimental: while the game loads, builds every graphics pipeline variant recorded in earlier sessions (up to 128 per shader) instead of only 4 per shader, so fewer have to be built mid-game. Loading takes longer, up to 3 minutes the first time. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "MELONX_FULL_PIPELINE_PREBUILD")
assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "FullPipelinePrebuildEnabled ? 128 : 4;")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalFullPipelinePrebuild(false).projectedValue")

# Patch 69: Loading Compile Lanes (MELONX_LOADING_COMPILE_LANES, default off).
# While a game loads, the first frame is held until loading-time compiles drain, so nothing else
# needs the CPU, yet only three pipeline lanes and two shader lanes compile (the iPad Air M2 has
# eight cores). With the toggle on, two more pipeline lanes (one per worker cache shard, so none
# compiles uncached) and two more shader lanes take any
# compile work during the loading phase only, then exit once it ends.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            bool compileBurst = ExperimentalFlag("MELONX_COMPILE_BURST", false);
""",
    """            bool loadingLanes = ExperimentalFlag("MELONX_LOADING_COMPILE_LANES", false);

            if (loadingLanes)
            {
                _pipelineQueue.AddLoadingWorkers(2);
                _shaderQueue.AddLoadingWorkers(2);
            }

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: loading compile lanes={loadingLanes}{(loadingLanes ? " (pipeline +2, shader +2, loading phase only)" : "")}.");

            bool compileBurst = ExperimentalFlag("MELONX_COMPILE_BURST", false);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            public Task Schedule(Action<int> action, bool highPriority, bool demanded = false)
""",
    """            /// <summary>
            /// Adds lanes that take any work while the game is loading and exit once loading ends.
            /// </summary>
            public void AddLoadingWorkers(int count)
            {
                for (int index = 0; index < count; index++)
                {
                    int workerIndex = _threads.Length + 16 + index;

                    Thread thread = new(() => WorkerLoop(workerIndex, demandOnly: false, burstOnly: false, loadingOnly: true))
                    {
                        IsBackground = true,
                        Name = $"Vulkan {_name} Loading Compile {index}",
                        Priority = ThreadPriority.Normal,
                    };

                    _burstThreads.Add(thread);
                    thread.Start();
                }
            }

            public Task Schedule(Action<int> action, bool highPriority, bool demanded = false)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private void WorkerLoop(int workerIndex, bool demandOnly, bool burstOnly = false)
            {""",
    """            private void WorkerLoop(int workerIndex, bool demandOnly, bool burstOnly = false, bool loadingOnly = false)
            {"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                        while ((item = TryTake(demandOnly, burstOnly)) == null)
                        {
                            if (_stopping)
                            {
                                return;
                            }
""",
    """                        while ((item = TryTake(demandOnly, burstOnly, loadingOnly)) == null)
                        {
                            if (_stopping || (loadingOnly && !_loadingPhase))
                            {
                                return;
                            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            private WorkItem TryTake(bool demandOnly, bool burstOnly = false)
            {
""",
    """            private WorkItem TryTake(bool demandOnly, bool burstOnly = false, bool loadingOnly = false)
            {
                // Loading lanes stop taking work once the first frame has been presented.
                if (loadingOnly && !_loadingPhase)
                {
                    return null;
                }

"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_FULL_PIPELINE_PREBUILD", (nativeSettingsManager.experimentalFullPipelinePrebuild(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_FULL_PIPELINE_PREBUILD", (nativeSettingsManager.experimentalFullPipelinePrebuild(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_LOADING_COMPILE_LANES", (nativeSettingsManager.experimentalLoadingCompileLanes(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Loading Compile Lanes", icon: "square.grid.3x3.fill",
                                isOn: nativeSettingsManager.experimentalLoadingCompileLanes(false).projectedValue,
                                info: "Experimental: while a game loads, four extra threads help build shaders and pipelines, so loading (especially with Full Pipeline Prebuild) finishes sooner. They stop once the game starts. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "_pipelineQueue.AddLoadingWorkers(2);")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "TryTake(demandOnly, burstOnly, loadingOnly)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalLoadingCompileLanes(false).projectedValue")

# Patch 70: Prebuild All Render Targets (MELONX_PREBUILD_ALL_TARGETS, default off).
# Loading-time warm-up builds recorded variants against the shader's own baseline render pass, so
# variants recorded with other attachments are skipped: 326 in Age of Calamity (build 135), 2,189 in
# BOTW. The shaders still skipping draws in AoC had most of their variants in this group (756FC548:
# 10 of 18). A recorded variant stores its attachment formats (packed, colors then depth), its
# color slot count and its sample count. When the colors fill slots 0..n-1 with no gaps, that fully
# describes a compatible render pass, so with the toggle on one is built (once per layout per shader)
# and the variant is pre-built with it. Layouts with gaps between color slots stay skipped.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        public static bool FullPipelinePrebuildEnabled { get; private set; }
""",
    """        public static bool FullPipelinePrebuildEnabled { get; private set; }
        public static bool PrebuildAllTargetsEnabled { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            FullPipelinePrebuildEnabled = ExperimentalFlag("MELONX_FULL_PIPELINE_PREBUILD", false);
""",
    """            FullPipelinePrebuildEnabled = ExperimentalFlag("MELONX_FULL_PIPELINE_PREBUILD", false);
            PrebuildAllTargetsEnabled = ExperimentalFlag("MELONX_PREBUILD_ALL_TARGETS", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: prebuild all render targets={PrebuildAllTargetsEnabled}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """            int skippedIncompatible = 0;
""",
    """            int skippedIncompatible = 0;
            int rebuiltTargets = 0;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                if (!IsPipelineRenderPassCompatible(key, baseline))
                {
                    skippedIncompatible++;
                    continue;
                }
""",
    """                RenderPass variantRenderPass = renderPass;

                if (!IsPipelineRenderPassCompatible(key, baseline))
                {
                    if (!BackgroundCompilationScheduler.PrebuildAllTargetsEnabled || !TryGetVariantRenderPass(key, out variantRenderPass))
                    {
                        skippedIncompatible++;
                        continue;
                    }

                    rebuiltTargets++;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                if (QueueCapturedPipeline(state.Clone(), renderPass, key))
""",
    """                if (QueueCapturedPipeline(state.Clone(), variantRenderPass, key))
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """loading={loadingWarmup}, global-budget-remaining={Math.Max(0, Interlocked.CompareExchange(ref warmupBudget, 0, 0))}.");""",
    """loading={loadingWarmup}, global-budget-remaining={Math.Max(0, Interlocked.CompareExchange(ref warmupBudget, 0, 0))}{(rebuiltTargets != 0 ? $", other-render-target={rebuiltTargets}" : "")}.");"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """        private bool QueueCapturedPipeline(PipelineState state, RenderPass renderPass, PipelineUid key)
""",
    """        private readonly object _variantRenderPassLock = new();
        private Dictionary<string, DisposableRenderPass> _variantRenderPasses;

        /// <summary>
        /// Gets a render pass compatible with a recorded variant whose attachments differ from the
        /// baseline. Only layouts whose color attachments fill slots 0..n-1 are fully described by
        /// the recorded state; others return false.
        /// </summary>
        private unsafe bool TryGetVariantRenderPass(PipelineUid key, out RenderPass renderPass)
        {
            renderPass = default;

            int colorSlots = (int)((key.Id6 >> 8) & 0xFF);
            bool hasDepth = (key.Id6 >> 63) != 0;
            uint samples = Math.Max(1u, (uint)((key.Id7 >> 32) & 0xFFFFFFFF));

            ReadOnlySpan<Silk.NET.Vulkan.Format> formats = key.AttachmentFormats.AsSpan();
            int attachmentCount = 0;

            while (attachmentCount < formats.Length && formats[attachmentCount] != Silk.NET.Vulkan.Format.Undefined)
            {
                attachmentCount++;
            }

            for (int index = attachmentCount; index < formats.Length; index++)
            {
                if (formats[index] != Silk.NET.Vulkan.Format.Undefined)
                {
                    return false;
                }
            }

            int colorCount = attachmentCount - (hasDepth ? 1 : 0);

            if (colorCount < 0 || colorCount != colorSlots || colorCount > Constants.MaxRenderTargets)
            {
                return false;
            }

            string signature = $"{samples}:{hasDepth}:{string.Join(',', formats[..attachmentCount].ToArray())}";

            lock (_variantRenderPassLock)
            {
                if (_disposed)
                {
                    return false;
                }

                _variantRenderPasses ??= new();

                if (_variantRenderPasses.TryGetValue(signature, out DisposableRenderPass existing))
                {
                    renderPass = existing.Value;
                    return true;
                }

                const int MaxAttachments = Constants.MaxRenderTargets + 1;

                AttachmentDescription* attachments = stackalloc AttachmentDescription[MaxAttachments];
                AttachmentReference* references = stackalloc AttachmentReference[MaxAttachments];
                SampleCountFlags sampleCount = TextureStorage.ConvertToSampleCountFlags(_gd.Capabilities.SupportedSampleCounts, samples);

                for (int index = 0; index < attachmentCount; index++)
                {
                    attachments[index] = new AttachmentDescription(
                        0,
                        formats[index],
                        sampleCount,
                        AttachmentLoadOp.Load,
                        AttachmentStoreOp.Store,
                        AttachmentLoadOp.Load,
                        AttachmentStoreOp.Store,
                        ImageLayout.General,
                        ImageLayout.General);
                }

                SubpassDescription subpass = new()
                {
                    PipelineBindPoint = PipelineBindPoint.Graphics,
                };

                if (colorCount != 0)
                {
                    for (int index = 0; index < colorCount; index++)
                    {
                        references[index] = new AttachmentReference((uint)index, ImageLayout.General);
                    }

                    subpass.ColorAttachmentCount = (uint)colorCount;
                    subpass.PColorAttachments = references;
                }

                if (hasDepth)
                {
                    references[MaxAttachments - 1] = new AttachmentReference((uint)(attachmentCount - 1), ImageLayout.General);
                    subpass.PDepthStencilAttachment = &references[MaxAttachments - 1];
                }

                SubpassDependency dependency = PipelineConverter.CreateSubpassDependency(_gd);

                RenderPassCreateInfo createInfo = new()
                {
                    SType = StructureType.RenderPassCreateInfo,
                    PAttachments = attachmentCount != 0 ? attachments : null,
                    AttachmentCount = (uint)attachmentCount,
                    PSubpasses = &subpass,
                    SubpassCount = 1,
                    PDependencies = &dependency,
                    DependencyCount = 1,
                };

                if (_gd.Api.CreateRenderPass(_device, in createInfo, null, out RenderPass created) != Result.Success)
                {
                    return false;
                }

                _variantRenderPasses[signature] = new DisposableRenderPass(_gd.Api, _device, created);
                renderPass = created;

                return true;
            }
        }

        private bool QueueCapturedPipeline(PipelineState state, RenderPass renderPass, PipelineUid key)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                if (_dummyRenderPass.Value.Handle != 0)
                {
                    _dummyRenderPass.Dispose();
                }
""",
    """                if (_dummyRenderPass.Value.Handle != 0)
                {
                    _dummyRenderPass.Dispose();
                }

                lock (_variantRenderPassLock)
                {
                    if (_variantRenderPasses != null)
                    {
                        foreach (DisposableRenderPass variantRenderPass in _variantRenderPasses.Values)
                        {
                            variantRenderPass.Dispose();
                        }

                        _variantRenderPasses = null;
                    }
                }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_LOADING_COMPILE_LANES", (nativeSettingsManager.experimentalLoadingCompileLanes(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_LOADING_COMPILE_LANES", (nativeSettingsManager.experimentalLoadingCompileLanes(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_PREBUILD_ALL_TARGETS", (nativeSettingsManager.experimentalPrebuildAllTargets(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Prebuild All Render Targets", icon: "square.on.square",
                                isOn: nativeSettingsManager.experimentalPrebuildAllTargets(false).projectedValue,
                                info: "Experimental: also pre-builds recorded pipeline variants that draw to a different set of render targets than the shader's default, which are otherwise left to be built mid-game. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs", "private unsafe bool TryGetVariantRenderPass(PipelineUid key, out RenderPass renderPass)")
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "MELONX_PREBUILD_ALL_TARGETS")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalPrebuildAllTargets(false).projectedValue")

# Patch 71: Sticky Cache Shards (MELONX_STICKY_CACHE_SHARDS, default off).
# Each shader maps to one worker cache shard. When that shard is busy, the pipeline goes to
# another shard (or uncached), which a later launch never looks in for that shader: AoC build 135
# logged 1,409-1,649 fallbacks and 177 uncached builds per session. With the toggle on, loading
# compiles and speculative (non-demand) compiles wait up to 250 ms for their own shard before
# falling back. Demand compiles during play never wait.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """        private long _fullShardUncachedCount;
""",
    """        private long _fullShardUncachedCount;
        private const int StickyShardWaitMs = 250;
        private readonly bool _stickyShards;
        private long _stickyShardHits;
        private long _stickyShardTimeouts;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            _workerStates = new CacheState[workerCount];
            _workerLocks = new object[workerCount];
""",
    """            _workerStates = new CacheState[workerCount];
            _workerLocks = new object[workerCount];
            _stickyShards = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_STICKY_CACHE_SHARDS", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: sticky cache shards={_stickyShards}{(_stickyShards ? $" (loading and speculative compiles wait up to {StickyShardWaitMs} ms for their own shard)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            // A busy preferred shard is not a reason to block a compiler. Rotate the
""",
    """            // Sticky shards: work that nobody is waiting on during play, and all work while the game
            // loads, waits briefly for its own shard so the pipeline lands where the next launch looks.
            if (_stickyShards && (BackgroundCompilationScheduler.LoadingPhase || !BackgroundCompilationScheduler.IsDemandCompileThread))
            {
                if (Monitor.TryEnter(preferredLock, StickyShardWaitMs))
                {
                    try
                    {
                        action(_workerStates[preferredIndex].Cache);
                        NotifyWorkerPipelineCreated(preferredIndex);

                        long stickyHits = Interlocked.Increment(ref _stickyShardHits);
                        if ((stickyHits & 255) == 1)
                        {
                            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: sticky cache shard waits={stickyHits}, timeouts={Interlocked.Read(ref _stickyShardTimeouts)}.");
                        }

                        return;
                    }
                    finally
                    {
                        Monitor.Exit(preferredLock);
                    }
                }

                Interlocked.Increment(ref _stickyShardTimeouts);
            }

            // A busy preferred shard is not a reason to block a compiler. Rotate the
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """all-shards-busy-uncached={Interlocked.Read(ref _uncachedWorkerCacheFallbackCount)}.");""",
    """all-shards-busy-uncached={Interlocked.Read(ref _uncachedWorkerCacheFallbackCount)}, sticky-waits={Interlocked.Read(ref _stickyShardHits)}, sticky-timeouts={Interlocked.Read(ref _stickyShardTimeouts)}.");"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_PREBUILD_ALL_TARGETS", (nativeSettingsManager.experimentalPrebuildAllTargets(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_PREBUILD_ALL_TARGETS", (nativeSettingsManager.experimentalPrebuildAllTargets(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_STICKY_CACHE_SHARDS", (nativeSettingsManager.experimentalStickyCacheShards(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Sticky Cache Shards", icon: "pin",
                                isOn: nativeSettingsManager.experimentalStickyCacheShards(false).projectedValue,
                                info: "Experimental: while a game loads, and for background compiles during play, waits up to 250 ms for a shader's own pipeline cache file instead of using another one, so the pipeline is found there on the next launch. Compiles the game is waiting on never wait. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "Monitor.TryEnter(preferredLock, StickyShardWaitMs)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalStickyCacheShards(false).projectedValue")

# Patch 72: Large Cache Persistence (MELONX_LARGE_CACHE_PERSISTENCE, default off).
# A worker cache is only written while it is under its 160 MiB persistence window. In AoC (build 135)
# all five worker caches passed the window 3-8 s after loading, so nothing compiled after that was
# ever saved and the same pipelines were rebuilt every launch. With the toggle on, a worker cache
# between the window and its 320 MiB full threshold is still checkpointed, but only during play
# (never while loading), only from a background compile thread (never one the game is waiting on),
# at most once per 120 s per cache, only after it has grown 16 MiB past its last save, and at
# utility QoS. Snapshots up to 320 MiB are loaded at startup. Shutdown saving is unchanged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/CompileThreadQos.cs",
    """        public static bool Enabled { get; private set; }
""",
    """        public static bool Enabled { get; private set; }

        private const int QosClassDefault = 0x15;

        [LibraryImport("libc")]
        private static partial nint pthread_self();

        [LibraryImport("libc")]
        private static partial int pthread_get_qos_class_np(nint thread, out int qosClass, out int relativePriority);

        /// <summary>
        /// Runs <paramref name="action"/> at utility QoS on Apple platforms, then restores the
        /// thread's previous class.
        /// </summary>
        public static void RunAtUtilityQos(Action action)
        {
            bool changed = false;
            int previous = 0;

            if (OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst())
            {
                try
                {
                    changed = pthread_get_qos_class_np(pthread_self(), out previous, out _) == 0 &&
                        pthread_set_qos_class_self_np(QosClassUtility, 0) == 0;
                }
                catch (Exception exception) when (exception is DllNotFoundException or EntryPointNotFoundException)
                {
                    changed = false;
                }
            }

            try
            {
                action();
            }
            finally
            {
                if (changed)
                {
                    pthread_set_qos_class_self_np(previous != 0 ? previous : QosClassDefault, 0);
                    _currentClass = 0;
                }
            }
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            public long PersistedBytes;
""",
    """            public long PersistedBytes;

            /// <summary>
            /// Time of the last save above the persistence window (Large Cache Persistence).
            /// </summary>
            public long LastLargeSaveMs;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """        private long _fullShardUncachedCount;
""",
    """        private long _fullShardUncachedCount;
        private const long LargeSaveIntervalMs = 120_000;
        private const long LargeSaveMinimumGrowth = 16L * 1024 * 1024;
        private readonly bool _largePersistence;
        private long _largeSaveCount;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            _api = api;
            _device = device;
            _mainCacheLock = mainCacheLock;
""",
    """            _api = api;
            _device = device;
            _mainCacheLock = mainCacheLock;
            // Read before any snapshot is opened: it also raises the largest snapshot loaded.
            _largePersistence = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_LARGE_CACHE_PERSISTENCE", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: large cache persistence={_largePersistence}{(_largePersistence ? $" (worker caches checkpointed up to the full threshold during play, at most every {LargeSaveIntervalMs / 1000} s each; snapshots up to {RecycleThresholdMultiplier}x budget loaded)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """                long maxSnapshotBytes = budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator;
""",
    """                long maxSnapshotBytes = _largePersistence
                    ? budget * RecycleThresholdMultiplier
                    : budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            // Past the persistence window but under the recycle threshold: keep the cache
            // live, but do not persist it; the previous snapshot stands.
            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
""",
    """            // Past the persistence window but under the recycle threshold: keep the cache
            // live, but do not persist it; the previous snapshot stands.
            if (size > state.Budget * RecycleBudgetMultiplierNumerator / RecycleBudgetMultiplierDenominator)
            {
                if (_largePersistence && TrySaveLargeCache(state, size, force, allowRecycle))
                {
                    return;
                }

"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """        private unsafe void Recycle(CacheState state, long size)
""",
    """        /// <summary>
        /// Large Cache Persistence: checkpoints a worker cache that is past the persistence window,
        /// but only from a background compile thread during play and rarely. The caller holds the
        /// shard's lock, as for any other checkpoint.
        /// </summary>
        private bool TrySaveLargeCache(CacheState state, long size, bool force, bool allowRecycle)
        {
            if (force || !allowRecycle || state == _mainState || string.IsNullOrEmpty(state.Path) ||
                BackgroundCompilationScheduler.LoadingPhase || BackgroundCompilationScheduler.IsDemandCompileThread ||
                size < state.PersistedBytes + LargeSaveMinimumGrowth)
            {
                return false;
            }

            long now = Environment.TickCount64;

            if (state.LastLargeSaveMs != 0 && now - state.LastLargeSaveMs < LargeSaveIntervalMs)
            {
                return false;
            }

            state.LastLargeSaveMs = now;

            long count = Interlocked.Increment(ref _largeSaveCount);
            Logger.Notice.PrintMsg(
                LogClass.Gpu,
                $"DIAGNOSTICS: large cache checkpoint {count}: Vulkan {state.Description} pipeline cache at {FormatSize(size)} " +
                $"(previous snapshot {FormatSize(state.PersistedBytes)}).");

            CompileThreadQos.RunAtUtilityQos(() => SaveCache(state, size, final: false));

            return true;
        }

        private unsafe void Recycle(CacheState state, long size)
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_STICKY_CACHE_SHARDS", (nativeSettingsManager.experimentalStickyCacheShards(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_STICKY_CACHE_SHARDS", (nativeSettingsManager.experimentalStickyCacheShards(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_LARGE_CACHE_PERSISTENCE", (nativeSettingsManager.experimentalLargeCachePersistence(false).value as Bool) ? "1" : "0", 1)
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Large Cache Persistence", icon: "externaldrive",
                                isOn: nativeSettingsManager.experimentalLargeCachePersistence(false).projectedValue,
                                info: "Experimental: keeps saving each pipeline cache file past 160 MB, up to 320 MB, so pipelines built later in a session are kept for the next launch. Saves happen during play at most every 2 minutes per file, on a low-priority background thread, and never while loading. Uses up to about 1.6 GB of storage per game. If you turn this off later, cache files over 160 MB are ignored and rebuilt. Applies to the next game launch.")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "private bool TrySaveLargeCache(CacheState state, long size, bool force, bool allowRecycle)")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalLargeCachePersistence(false).projectedValue")

# Shared helper for the patches below: one Swift setting, its environment variable and its row.
def add_experimental_toggle(env, key, title, icon, info):
    anchor_line = """        setenv("MELONX_LARGE_CACHE_PERSISTENCE", (nativeSettingsManager.experimentalLargeCachePersistence(false).value as Bool) ? "1" : "0", 1)
"""
    replace_once(
        "src/MeloNX/MeloNX/Core/RyujinxController.swift",
        anchor_line,
        anchor_line + f"""        setenv("{env}", (nativeSettingsManager.{key}(false).value as Bool) ? "1" : "0", 1)
"""
    )
    replace_once(
        "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
        """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
        f"""                NativeToggleRow("{title}", icon: "{icon}",
                                isOn: nativeSettingsManager.{key}(false).projectedValue,
                                info: "{info}")

                NativeToggleRow("Home Button Opens Menu", icon: "house","""
    )
    assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", f"{key}(false).projectedValue")


# Patch 73: Thermal Guard (MELONX_THERMAL_GUARD, default off).
# The AoC sessions in builds 134-135 reached thermal state Serious at or soon after game start, and
# the frame-rate dips line up with it. Once the iPad throttles, work that only burns power costs
# frame rate. With the toggle on, the device thermal state is read every 2 s, and while it is Serious
# or Critical: the render-thread and full-queue spin waits (patches 66-67) sleep instead, and
# background pipeline compiles (warm-up nobody is waiting for) pause. Compiles the game is waiting
# on, and everything during loading, still run. Adaptive Resolution (patch 74) also reads this state.
(ROOT / "src/Ryujinx.Common/ThermalGuard.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Runtime.InteropServices;
using System.Threading;

namespace Ryujinx.Common
{
    /// <summary>
    /// Experimental: the device's thermal state (Apple platforms), read every 2 s.
    /// Controlled by MELONX_THERMAL_GUARD (default off).
    /// </summary>
    public static partial class ThermalGuard
    {
        public const int Unknown = -1;
        public const int Nominal = 0;
        public const int Fair = 1;
        public const int Serious = 2;
        public const int Critical = 3;

        private const string ObjCRuntime = "/usr/lib/libobjc.A.dylib";
        private const int PollIntervalMs = 2000;

        [LibraryImport(ObjCRuntime, EntryPoint = "objc_getClass", StringMarshalling = StringMarshalling.Utf8)]
        private static partial nint GetClass(string name);

        [LibraryImport(ObjCRuntime, EntryPoint = "sel_registerName", StringMarshalling = StringMarshalling.Utf8)]
        private static partial nint RegisterSelector(string name);

        [LibraryImport(ObjCRuntime, EntryPoint = "objc_msgSend")]
        private static partial nint Send(nint receiver, nint selector);

        private static readonly object _lock = new();
        private static Timer _timer;
        private static nint _processInfo;
        private static nint _thermalStateSelector;
        private static volatile int _state = Unknown;
        private static int _constrainedChanges;

        /// <summary>
        /// True when the guard's own actions (spin waits off, background compiles paused) are enabled.
        /// </summary>
        public static bool Enabled { get; private set; }

        /// <summary>
        /// Last thermal state read, or <see cref="Unknown"/> if it is not being read.
        /// </summary>
        public static int State => _state;

        /// <summary>
        /// True while the guard is enabled and the device is at Serious or Critical.
        /// </summary>
        public static bool Constrained => Enabled && _state >= Serious;

        public static void Configure()
        {
            Enabled = Environment.GetEnvironmentVariable("MELONX_THERMAL_GUARD") == "1";

            if (Enabled)
            {
                StartPolling();
            }

            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: thermal guard={Enabled}, thermal state={Describe(_state)}.");
        }

        /// <summary>
        /// Starts reading the thermal state, if it is not being read already.
        /// </summary>
        public static void StartPolling()
        {
            if (!(OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()))
            {
                return;
            }

            lock (_lock)
            {
                if (_timer != null)
                {
                    return;
                }

                Poll(null);
                _timer = new Timer(Poll, null, PollIntervalMs, PollIntervalMs);
            }
        }

        public static string Describe(int state)
        {
            return state switch
            {
                Nominal => "Nominal",
                Fair => "Fair",
                Serious => "Serious",
                Critical => "Critical",
                _ => "unknown",
            };
        }

        private static void Poll(object _)
        {
            int state;

            try
            {
                if (_processInfo == 0)
                {
                    nint processInfoClass = GetClass("NSProcessInfo");

                    if (processInfoClass == 0)
                    {
                        return;
                    }

                    _thermalStateSelector = RegisterSelector("thermalState");
                    _processInfo = Send(processInfoClass, RegisterSelector("processInfo"));
                }

                state = _processInfo == 0 ? Unknown : (int)Send(_processInfo, _thermalStateSelector);
            }
            catch (Exception exception) when (exception is DllNotFoundException or EntryPointNotFoundException)
            {
                state = Unknown;
            }

            if (state < Unknown || state > Critical)
            {
                state = Unknown;
            }

            int previous = _state;
            _state = state;

            if (previous != state)
            {
                bool constrained = Enabled && state >= Serious;
                bool wasConstrained = Enabled && previous >= Serious;
                string guard = constrained != wasConstrained
                    ? (constrained ? " (guard active: spin waits off, background compiles paused)" : " (guard released)")
                    : "";

                if (constrained != wasConstrained)
                {
                    Interlocked.Increment(ref _constrainedChanges);
                }

                Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: thermal state {Describe(previous)} -> {Describe(state)}{guard}.");
            }
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}, texture-pool-counters={PoolCountersEnabled}.");
""",
    """            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}, texture-pool-counters={PoolCountersEnabled}.");
            Ryujinx.Common.ThermalGuard.Configure();
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """                if (_renderSpinWait)
""",
    """                if (_renderSpinWait && !Ryujinx.Common.ThermalGuard.Constrained)
"""
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedRenderer.cs",
    """                if (_queueFullSpin && Stopwatch.GetTimestamp() - start < _queueFullSpinTicks)
""",
    """                if (_queueFullSpin && !Ryujinx.Common.ThermalGuard.Constrained && Stopwatch.GetTimestamp() - start < _queueFullSpinTicks)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                            Monitor.Wait(_queueLock);
""",
    """                            if (Ryujinx.Common.ThermalGuard.Constrained)
                            {
                                // Background work is paused while hot; look again when the device cools.
                                Monitor.Wait(_queueLock, 2000);
                            }
                            else
                            {
                                Monitor.Wait(_queueLock);
                            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                // Burst lanes only ever take demanded work.
                if (node == null && burstOnly)
                {
                    return null;
                }
""",
    """                // Burst lanes only ever take demanded work.
                if (node == null && burstOnly)
                {
                    return null;
                }

                // Thermal guard: while the device is hot, work nobody is waiting for waits too.
                if (node == null && !_loadingPhase && Ryujinx.Common.ThermalGuard.Constrained)
                {
                    return null;
                }
"""
)
add_experimental_toggle(
    "MELONX_THERMAL_GUARD",
    "experimentalThermalGuard",
    "Thermal Guard",
    "thermometer.medium",
    "Experimental: while the iPad is hot (thermal state Serious or Critical), turns off the spin waits and pauses background pipeline building so less power goes to work the game is not waiting on. Also lets Adaptive Resolution lower its ceiling while hot. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Common/ThermalGuard.cs", "public static bool Constrained => Enabled && _state >= Serious;")

# Patch 74: Adaptive Resolution (MELONX_ADAPTIVE_RESOLUTION, default off).
# Holds the game's frame rate (30, or 60 for a game measured running at 60) at the highest
# resolution scale that keeps it. The configured Resolution Scale is the ceiling and 1x the floor.
# Frame rate is measured over 2 s windows of presented frames; a gap in presents (loading) discards
# the window. After 4 s below target the scale drops 0.25; after 20 s at target it rises 0.25.
# A drop that brings no frame-rate gain within 6 s is undone (the limit was not the GPU) and drops
# are held off for 2 minutes; a rise that costs frame rate is undone and rises are held off for 3,
# 6, then 12 minutes. With Thermal Guard on, the ceiling is 0.25 lower at Serious and 1x at
# Critical. Changing Resolution Scale in-game resets the ceiling. Ryujinx rescales render targets
# when the scale changes, so each step can cost one short hitch; steps are at least 8 s apart.
(ROOT / "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs").write_text("""using Ryujinx.Common;
using Ryujinx.Common.Logging;
using System;
using System.Diagnostics;

namespace Ryujinx.Graphics.Gpu
{
    /// <summary>
    /// Experimental: steps the resolution scale to hold the game's frame rate.
    /// Controlled by MELONX_ADAPTIVE_RESOLUTION (default off). Runs on the GPU thread.
    /// </summary>
    static class AdaptiveResolution
    {
        private const float Step = 0.25f;
        private const float Floor = 1.0f;
        private const double WindowSeconds = 2.0;
        private const double GapSeconds = 1.0;
        private const int LowWindowsToStepDown = 2;
        private const int HighWindowsToStepUp = 10;
        private const int VerifyWindows = 3;
        private const double MinChangeIntervalSeconds = 8;
        private const double NoGainHoldSeconds = 120;
        private const double FailedRaiseHoldSeconds = 180;
        private const double LowFraction = 0.93;
        private const double HighFraction = 0.98;

        private enum Verify
        {
            None,
            AfterDown,
            AfterUp,
        }

        public static bool Enabled { get; private set; }

        private static bool BoostAllowed => false;
        private static float BoostRange => 0f;

        private static bool _started;
        private static float _configuredScale;
        private static float _appliedScale;
        private static long _windowStart;
        private static long _lastPresent;
        private static int _windowFrames;
        private static int _low;
        private static int _high;
        private static int _fastWindows;
        private static double _targetFps;
        private static long _lastChange;
        private static long _downHeldUntil;
        private static long _upHeldUntil;
        private static int _failedRaises;
        private static Verify _verify;
        private static int _verifyWindows;
        private static double _verifyFpsSum;
        private static double _baselineFps;
        private static float _previousScale;
        private static long _changes;

        public static void Configure()
        {
            Enabled = Environment.GetEnvironmentVariable("MELONX_ADAPTIVE_RESOLUTION") == "1";
            _started = false;
            _targetFps = 30;
            _fastWindows = 0;
            _failedRaises = 0;
            _changes = 0;
            _verify = Verify.None;
            _downHeldUntil = 0;
            _upHeldUntil = 0;

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: adaptive resolution={Enabled}{(Enabled ? $" (floor {Floor}x, steps of {Step}x, ceiling = Resolution Scale{(BoostAllowed ? $" + {BoostRange}x headroom boost" : "")})" : "")}.");
        }

        private static double Seconds(long from, long to) => (to - from) / (double)Stopwatch.Frequency;

        private static long After(long now, double seconds) => now + (long)(seconds * Stopwatch.Frequency);

        /// <summary>
        /// Called on the GPU thread for each presented guest frame, before it is presented.
        /// </summary>
        public static void OnPresent()
        {
            long now = Stopwatch.GetTimestamp();

            if (!_started)
            {
                _started = true;
                _configuredScale = GraphicsConfig.ResScale;
                _appliedScale = _configuredScale;
                _windowStart = now;
                _lastPresent = now;
                _windowFrames = 0;
                _low = 0;
                _high = 0;
                _lastChange = now;

                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: graphics config at first frame res-scale={GraphicsConfig.ResScale}x, max-anisotropy={GraphicsConfig.MaxAnisotropy}, fast-gpu-time={GraphicsConfig.FastGpuTime}, macro-hle={GraphicsConfig.EnableMacroHLE}, fast-2d-copy={GraphicsConfig.Fast2DCopy}, shader-cache={GraphicsConfig.EnableShaderCache}.");
                return;
            }

            if (!Enabled)
            {
                return;
            }

            if (GraphicsConfig.ResScale != _appliedScale)
            {
                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: adaptive resolution: Resolution Scale changed to {GraphicsConfig.ResScale}x; using it as the new ceiling.");
                _configuredScale = GraphicsConfig.ResScale;
                _appliedScale = _configuredScale;
                _verify = Verify.None;
                _low = 0;
                _high = 0;
                _lastChange = now;
            }

            double sinceLast = Seconds(_lastPresent, now);
            _lastPresent = now;

            if (sinceLast > GapSeconds)
            {
                // Loading or paused: not a measure of rendering speed.
                _windowStart = now;
                _windowFrames = 0;
                _low = 0;
                _high = 0;
                return;
            }

            _windowFrames++;

            double elapsed = Seconds(_windowStart, now);

            if (elapsed < WindowSeconds)
            {
                return;
            }

            double fps = _windowFrames / elapsed;
            _windowFrames = 0;
            _windowStart = now;

            Evaluate(fps, now);
        }

        private static float GetCeiling()
        {
            float ceiling = _configuredScale + (BoostAllowed ? BoostRange : 0f);

            if (ThermalGuard.Enabled)
            {
                int state = ThermalGuard.State;

                if (state >= ThermalGuard.Critical)
                {
                    ceiling = Floor;
                }
                else if (state == ThermalGuard.Serious)
                {
                    ceiling -= Step;
                }
            }

            return Math.Max(GetFloor(), ceiling);
        }

        private static float GetFloor() => Math.Min(Floor, _configuredScale);

        private static void Evaluate(double fps, long now)
        {
            if (fps > 45)
            {
                if (++_fastWindows >= 3 && _targetFps < 60)
                {
                    _targetFps = 60;
                    Logger.Notice.Print(LogClass.Gpu, "DIAGNOSTICS: adaptive resolution: game runs at 60 fps; holding 60.");
                }
            }
            else
            {
                _fastWindows = 0;
            }

            double low = _targetFps * LowFraction;
            double high = _targetFps * HighFraction;
            float ceiling = GetCeiling();
            float floor = GetFloor();

            if (_verify != Verify.None)
            {
                _verifyFpsSum += fps;
                _verifyWindows++;

                if (_verify == Verify.AfterUp && fps < low)
                {
                    _failedRaises++;
                    double hold = FailedRaiseHoldSeconds * (1 << Math.Min(_failedRaises - 1, 2));
                    _upHeldUntil = After(now, hold);
                    _verify = Verify.None;
                    Apply(_previousScale, now, $"the rise cost frame rate ({fps:F1} fps); no rises for {hold:F0} s");
                    return;
                }

                if (_verifyWindows < VerifyWindows)
                {
                    return;
                }

                double average = _verifyFpsSum / _verifyWindows;
                Verify finished = _verify;
                _verify = Verify.None;

                if (finished == Verify.AfterDown && average < low && average < _baselineFps + 1.0)
                {
                    _downHeldUntil = After(now, NoGainHoldSeconds);
                    Apply(_previousScale, now, $"no frame-rate gain ({_baselineFps:F1} -> {average:F1} fps), so the GPU was not the limit; no drops for {NoGainHoldSeconds:F0} s");
                }

                return;
            }

            if (_appliedScale > ceiling)
            {
                Apply(ceiling, now, $"thermal state {ThermalGuard.Describe(ThermalGuard.State)} lowers the ceiling");
                return;
            }

            if (fps < low)
            {
                _low++;
                _high = 0;
            }
            else if (fps >= high)
            {
                _high++;
                _low = 0;
            }
            else
            {
                _low = 0;
                _high = 0;
            }

            bool settled = Seconds(_lastChange, now) >= MinChangeIntervalSeconds;

            if (settled && _low >= LowWindowsToStepDown && _appliedScale > floor && now >= _downHeldUntil)
            {
                _previousScale = _appliedScale;
                _baselineFps = fps;
                Apply(Math.Max(floor, _appliedScale - Step), now, $"{fps:F1} fps, below {_targetFps:F0}");
                _verify = Verify.AfterDown;
            }
            else if (settled && _high >= HighWindowsToStepUp && _appliedScale < ceiling && now >= _upHeldUntil)
            {
                _previousScale = _appliedScale;
                _baselineFps = fps;
                Apply(Math.Min(ceiling, _appliedScale + Step), now, $"{HighWindowsToStepUp * WindowSeconds:F0} s at {_targetFps:F0} fps");
                _verify = Verify.AfterUp;
            }
        }

        private static void Apply(float scale, long now, string reason)
        {
            float previous = _appliedScale;

            if (scale == previous)
            {
                return;
            }

            GraphicsConfig.ResScale = scale;
            _appliedScale = scale;
            _lastChange = now;
            _low = 0;
            _high = 0;
            _verifyWindows = 0;
            _verifyFpsSum = 0;
            _changes++;

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: adaptive resolution {previous:0.00}x -> {scale:0.00}x ({reason}); change {_changes}.");
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Ryujinx.Common.ThermalGuard.Configure();
""",
    """            Ryujinx.Common.ThermalGuard.Configure();
            AdaptiveResolution.Configure();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Window.cs",
    """            if (_frameQueue.TryDequeue(out PresentationTexture pt))
            {
                pt.AcquireCallback(_context, pt.UserObj);
""",
    """            if (_frameQueue.TryDequeue(out PresentationTexture pt))
            {
                AdaptiveResolution.OnPresent();

                pt.AcquireCallback(_context, pt.UserObj);
"""
)
add_experimental_toggle(
    "MELONX_ADAPTIVE_RESOLUTION",
    "experimentalAdaptiveResolution",
    "Adaptive Resolution",
    "arrow.up.left.and.arrow.down.right",
    "Experimental: holds the game's frame rate (30 or 60) at the highest resolution that keeps it. Your Resolution Scale is the most it will use and 1x the least; it steps 0.25x at a time, at least 8 seconds apart, and undoes a step that does not help. Set Resolution Scale to the highest you want. Each step can cause one short hitch. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Window.cs", "AdaptiveResolution.OnPresent();")

# Patch 75: Resolution Headroom Boost (MELONX_RESOLUTION_BOOST, default off; needs Adaptive Resolution).
# Adaptive Resolution never goes above the configured scale. With this on, it may rise up to 1x above
# it (at most 3x in total), but only while the device thermal state is Nominal or Fair; at Serious or
# above, or when the state cannot be read, the ceiling is the configured scale again. Rises above the
# setting use the same 20 s-at-target rule and are undone if they cost frame rate.
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """        private static bool BoostAllowed => false;
        private static float BoostRange => 0f;
""",
    """        private const float MaxBoostedScale = 3.0f;
        private const float BoostLimit = 1.0f;
        private static bool _boost;

        // Headroom boost: only while the device is cool.
        private static bool BoostAllowed => _boost && ThermalGuard.State is ThermalGuard.Nominal or ThermalGuard.Fair;
        private static float BoostRange => Math.Max(0f, Math.Min(_configuredScale + BoostLimit, MaxBoostedScale) - _configuredScale);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: adaptive resolution={Enabled}{(Enabled ? $" (floor {Floor}x, steps of {Step}x, ceiling = Resolution Scale{(BoostAllowed ? $" + {BoostRange}x headroom boost" : "")})" : "")}.");
""",
    """            _boost = Environment.GetEnvironmentVariable("MELONX_RESOLUTION_BOOST") == "1";

            if (_boost && Enabled)
            {
                ThermalGuard.StartPolling();
            }

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: adaptive resolution={Enabled}{(Enabled ? $" (floor {Floor}x, steps of {Step}x, ceiling = Resolution Scale)" : "")}, headroom boost={_boost}{(_boost ? $" (up to +{BoostLimit}x, max {MaxBoostedScale}x, while thermal state is Nominal or Fair{(Enabled ? "" : "; has no effect without Adaptive Resolution")})" : "")}.");
"""
)
add_experimental_toggle(
    "MELONX_RESOLUTION_BOOST",
    "experimentalResolutionBoost",
    "Resolution Headroom Boost",
    "arrow.up.forward.app",
    "Experimental, needs Adaptive Resolution: lets it go up to 1x above your Resolution Scale (3x at most) while the iPad is cool and the game holds its frame rate, and back down when it warms up. Higher scales use much more memory. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs", "private static bool BoostAllowed => _boost && ThermalGuard.State is ThermalGuard.Nominal or ThermalGuard.Fair;")

# Patch 76: Frame Pacing (MELONX_FRAME_PACING, default off).
# A 30 fps game on a 60 Hz screen looks smooth only if every frame stays up for exactly two
# refreshes. Frames are presented as soon as they are ready, so one that is ready early shows after
# one refresh and the next after three (16/50 ms judder) even when the average is 30 fps. With the
# toggle on, MoltenVK's VK_GOOGLE_display_timing is enabled and each frame is given a present time:
# the last frame's real display time plus the game's interval (in whole refreshes, measured), a
# quarter refresh early so it lands on that refresh. A frame that is already late is shown at once,
# and a frame is never held more than one interval. Games at 60 fps are not paced. Present intervals
# are logged every 30 s with the toggle off as well (from the present calls) and on (from the
# display's own timestamps), so the two can be compared.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanInitialization.cs",
    """            string[] enabledExtensions = _requiredExtensions.Union(_desirableExtensions.Intersect(physicalDevice.DeviceExtensions)).ToArray();
""",
    """            string[] enabledExtensions = _requiredExtensions.Union(_desirableExtensions.Intersect(physicalDevice.DeviceExtensions)).ToArray();

            // Frame pacing (experimental) needs present times.
            DisplayTimingEnabled = false;

            if (BackgroundCompilationScheduler.ExperimentalFlag("MELONX_FRAME_PACING", false) &&
                physicalDevice.IsDeviceExtensionPresent("VK_GOOGLE_display_timing"))
            {
                enabledExtensions = [.. enabledExtensions, "VK_GOOGLE_display_timing"];
                DisplayTimingEnabled = true;
            }

            Ryujinx.Common.Logging.Logger.Notice.Print(
                Ryujinx.Common.Logging.LogClass.Gpu,
                $"DIAGNOSTICS: frame pacing={DisplayTimingEnabled}{(BackgroundCompilationScheduler.ExperimentalFlag("MELONX_FRAME_PACING", false) && !DisplayTimingEnabled ? " (requested, but VK_GOOGLE_display_timing is not available)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanInitialization.cs",
    """        private const int QueuesCount = 2;
""",
    """        private const int QueuesCount = 2;

        /// <summary>
        /// True when VK_GOOGLE_display_timing was enabled for frame pacing.
        /// </summary>
        internal static bool DisplayTimingEnabled { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """        private bool _colorSpacePassthroughEnabled;
""",
    """        private bool _colorSpacePassthroughEnabled;

        // Frame pacing (experimental) and present-interval statistics.
        private const int PastTimingCapacity = 16;
        private readonly long[] _intervalBuckets = new long[5];
        private long _lastPresentCallTicks;
        private long _intervalReportTicks;
        private double _averagePresentMs;
        private bool _pacingInitialized;
        private unsafe delegate* unmanaged<Device, SwapchainKHR, RefreshCycleDurationGOOGLE*, Result> _getRefreshCycleDuration;
        private unsafe delegate* unmanaged<Device, SwapchainKHR, uint*, PastPresentationTimingGOOGLE*, Result> _getPastPresentationTiming;
        private ulong _refreshNs = 16_666_667;
        private uint _pacingPresentId;
        private uint _anchorPresentId;
        private ulong _anchorNs;
        private ulong _lastActualNs;
        private uint _lastActualId;
        private long _pacedFrames;
        private long _latePacedFrames;
        private long _unpacedFrames;
        private static double _machNsPerTick;

        [System.Runtime.InteropServices.DllImport("libc")]
        private static extern ulong mach_absolute_time();

        [System.Runtime.InteropServices.DllImport("libc")]
        private static extern int mach_timebase_info(out MachTimebaseInfo info);

        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
        private struct MachTimebaseInfo
        {
            public uint Numer;
            public uint Denom;
        }

        /// <summary>
        /// Host time in nanoseconds, the clock Core Animation and MoltenVK present times use.
        /// </summary>
        private static ulong HostTimeNs()
        {
            if (_machNsPerTick == 0)
            {
                _machNsPerTick = mach_timebase_info(out MachTimebaseInfo info) == 0 && info.Denom != 0 ? (double)info.Numer / info.Denom : 1.0;
            }

            return (ulong)(mach_absolute_time() * _machNsPerTick);
        }

        private void RecordInterval(double intervalMs)
        {
            int bucket = intervalMs switch
            {
                < 12 => 0,
                < 25 => 1,
                < 42 => 2,
                < 58 => 3,
                _ => 4,
            };

            _intervalBuckets[bucket]++;
        }

        /// <summary>
        /// Records the present-call interval, and reports interval statistics every 30 s.
        /// </summary>
        private void RecordPresentCall()
        {
            long now = System.Diagnostics.Stopwatch.GetTimestamp();

            if (_lastPresentCallTicks != 0)
            {
                double intervalMs = (now - _lastPresentCallTicks) * 1000.0 / System.Diagnostics.Stopwatch.Frequency;

                if (intervalMs < 250)
                {
                    _averagePresentMs = _averagePresentMs == 0 ? intervalMs : _averagePresentMs * 0.9 + intervalMs * 0.1;

                    if (!VulkanInitialization.DisplayTimingEnabled)
                    {
                        RecordInterval(intervalMs);
                    }
                }
            }
            else
            {
                _intervalReportTicks = now;
            }

            _lastPresentCallTicks = now;

            if (now - _intervalReportTicks >= 30 * System.Diagnostics.Stopwatch.Frequency)
            {
                long total = 0;

                foreach (long count in _intervalBuckets)
                {
                    total += count;
                }

                if (total != 0)
                {
                    Ryujinx.Common.Logging.Logger.Notice.Print(
                        Ryujinx.Common.Logging.LogClass.Gpu,
                        $"DIAGNOSTICS: frame intervals over 30 s ({(VulkanInitialization.DisplayTimingEnabled ? "display timestamps" : "present calls")}): " +
                        $"<12ms={_intervalBuckets[0]}, ~16ms={_intervalBuckets[1]}, ~33ms={_intervalBuckets[2]}, ~50ms={_intervalBuckets[3]}, >58ms={_intervalBuckets[4]}" +
                        (VulkanInitialization.DisplayTimingEnabled ? $"; paced={_pacedFrames}, late={_latePacedFrames}, not-paced={_unpacedFrames}, refresh={_refreshNs / 1e6:F2}ms." : "."));
                }

                Array.Clear(_intervalBuckets);
                _pacedFrames = 0;
                _latePacedFrames = 0;
                _unpacedFrames = 0;
                _intervalReportTicks = now;
            }
        }

        private unsafe void InitializePacing()
        {
            _pacingInitialized = true;

            _getRefreshCycleDuration = (delegate* unmanaged<Device, SwapchainKHR, RefreshCycleDurationGOOGLE*, Result>)(nint)_gd.Api.GetDeviceProcAddr(_device, "vkGetRefreshCycleDurationGOOGLE");
            _getPastPresentationTiming = (delegate* unmanaged<Device, SwapchainKHR, uint*, PastPresentationTimingGOOGLE*, Result>)(nint)_gd.Api.GetDeviceProcAddr(_device, "vkGetPastPresentationTimingGOOGLE");

            if (_getRefreshCycleDuration != null)
            {
                RefreshCycleDurationGOOGLE refresh;

                if (_getRefreshCycleDuration(_device, _swapchain, &refresh) == Result.Success &&
                    refresh.RefreshDuration >= 4_000_000 && refresh.RefreshDuration <= 50_000_000)
                {
                    _refreshNs = refresh.RefreshDuration;
                }
            }

            Ryujinx.Common.Logging.Logger.Notice.Print(
                Ryujinx.Common.Logging.LogClass.Gpu,
                $"DIAGNOSTICS: frame pacing display refresh {_refreshNs / 1e6:F2} ms, past timing {(_getPastPresentationTiming != null ? "available" : "unavailable")}.");
        }

        /// <summary>
        /// Reads the display times of recent frames, anchors the schedule to the latest, and records
        /// the intervals between them.
        /// </summary>
        private unsafe void ReadPastTimings()
        {
            if (_getPastPresentationTiming == null)
            {
                return;
            }

            PastPresentationTimingGOOGLE* timings = stackalloc PastPresentationTimingGOOGLE[PastTimingCapacity];
            uint count = PastTimingCapacity;
            Result result = _getPastPresentationTiming(_device, _swapchain, &count, timings);

            if (result != Result.Success && result != Result.Incomplete)
            {
                return;
            }

            for (int index = 0; index < count; index++)
            {
                PastPresentationTimingGOOGLE timing = timings[index];

                if (timing.ActualPresentTime == 0)
                {
                    continue;
                }

                if (_lastActualNs != 0 && timing.PresentID == _lastActualId + 1 && timing.ActualPresentTime > _lastActualNs)
                {
                    RecordInterval((timing.ActualPresentTime - _lastActualNs) / 1e6);
                }

                if (timing.PresentID > _anchorPresentId || _anchorNs == 0)
                {
                    _anchorPresentId = timing.PresentID;
                    _anchorNs = timing.ActualPresentTime;
                }

                _lastActualId = timing.PresentID;
                _lastActualNs = timing.ActualPresentTime;
            }
        }

        /// <summary>
        /// Chooses the present time for a frame, or 0 to present as soon as it is ready.
        /// </summary>
        private ulong GetPacedPresentTime(uint presentId)
        {
            if (!_pacingInitialized)
            {
                InitializePacing();
            }

            ReadPastTimings();

            double refreshMs = _refreshNs / 1e6;
            int refreshes = _averagePresentMs > 0 ? (int)Math.Round(_averagePresentMs / refreshMs) : 0;

            if (refreshes < 2 || refreshes > 4 || _anchorNs == 0 || presentId - _anchorPresentId > 8)
            {
                _unpacedFrames++;
                return 0;
            }

            ulong interval = (ulong)refreshes * _refreshNs;
            ulong target = _anchorNs + (presentId - _anchorPresentId) * interval - _refreshNs / 4;
            ulong now = HostTimeNs();

            if (target <= now)
            {
                _latePacedFrames++;
                return 0;
            }

            if (target > now + interval)
            {
                target = now + interval;
            }

            _pacedFrames++;

            return target;
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            lock (_gd.QueueLock)
            {
                if (metalFxPrepared)
                {
                    _metalFxScalingFilter.Encode();
                }
""",
    """            RecordPresentCall();

            PresentTimesInfoGOOGLE presentTimes;
            PresentTimeGOOGLE presentTime;

            if (VulkanInitialization.DisplayTimingEnabled)
            {
                presentTime = new PresentTimeGOOGLE
                {
                    PresentID = ++_pacingPresentId,
                };

                presentTime.DesiredPresentTime = GetPacedPresentTime(presentTime.PresentID);

                presentTimes = new PresentTimesInfoGOOGLE
                {
                    SType = StructureType.PresentTimesInfoGoogle,
                    SwapchainCount = 1,
                    PTimes = &presentTime,
                };

                presentInfo.PNext = &presentTimes;
            }

            lock (_gd.QueueLock)
            {
                if (metalFxPrepared)
                {
                    _metalFxScalingFilter.Encode();
                }
"""
)
add_experimental_toggle(
    "MELONX_FRAME_PACING",
    "experimentalFramePacing",
    "Frame Pacing",
    "metronome",
    "Experimental: gives each frame of a 30 fps game an even two refreshes on screen, instead of showing it the moment it is ready, which on a 60 Hz TV causes uneven 16/50 ms frames. Uses the display's real timestamps; late frames are shown at once. Can add up to one frame of input delay. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "presentInfo.PNext = &presentTimes;")

# Patch 77: Supersampled Output (MELONX_SUPERSAMPLE_OUTPUT, default off).
# At a Resolution Scale above the screen (for example 2x docked, 3840x2160, on a 1080p TV) the frame
# is shrunk with one bilinear sample per screen pixel, which skips most of the rendered pixels: the
# extra resolution costs GPU time but the picture still aliases. With the toggle on, when the frame
# is at least 1.25x larger than the area it is drawn to and the scaling filter is Bilinear or
# Nearest, the existing Area filter averages every source pixel instead (supersampling). Smaller
# frames, FSR, Area and MetalFX are unchanged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """        private bool _colorSpacePassthroughEnabled;
""",
    """        private bool _colorSpacePassthroughEnabled;

        // Supersampled output (experimental).
        private readonly bool _supersampleOutput = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_SUPERSAMPLE_OUTPUT", false);
        private AreaScalingFilter _supersampleFilter;
        private long _supersampledFrames;
        private bool _loggedSupersample;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            _surface = surface;

            CreateSwapchain();
""",
    """            _surface = surface;

            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: supersampled output={_supersampleOutput}.");

            CreateSwapchain();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            if (metalFxPrepared)
            {
                ClearSwapchain(cbs.CommandBuffer, swapchainImage);
            }
            else if (_scalingFilter != null)
""",
    """            if (metalFxPrepared)
            {
                ClearSwapchain(cbs.CommandBuffer, swapchainImage);
            }
            else if (_supersampleOutput && _scalingFilter == null && !view.Info.Target.IsMultisample &&
                (Math.Abs(srcX1 - srcX0) * 4 >= dstWidth * 5 || Math.Abs(srcY1 - srcY0) * 4 >= dstHeight * 5))
            {
                // Supersampled output: average every rendered pixel when shrinking the frame.
                _supersampleFilter ??= new AreaScalingFilter(_gd, _device);
                _supersampleFilter.Run(
                    view,
                    cbs,
                    _swapchainImageViews[nextImage].GetImageViewForAttachment(),
                    _format,
                    _width,
                    _height,
                    sourceRegion,
                    new Extents2D(dstX0, dstY0, dstX1, dstY1));

                if (!_loggedSupersample || (++_supersampledFrames & 4095) == 0)
                {
                    _loggedSupersample = true;
                    Ryujinx.Common.Logging.Logger.Notice.Print(
                        Ryujinx.Common.Logging.LogClass.Gpu,
                        $"DIAGNOSTICS: supersampled output {Math.Abs(srcX1 - srcX0)}x{Math.Abs(srcY1 - srcY0)} -> {dstWidth}x{dstHeight} (Area filter).");
                }
            }
            else if (_scalingFilter != null)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """                _effect?.Dispose();
                _scalingFilter?.Dispose();
""",
    """                _effect?.Dispose();
                _scalingFilter?.Dispose();
                _supersampleFilter?.Dispose();
"""
)
add_experimental_toggle(
    "MELONX_SUPERSAMPLE_OUTPUT",
    "experimentalSupersampleOutput",
    "Supersampled Output",
    "square.grid.3x3",
    "Experimental: when the game renders above your screen's resolution (Resolution Scale above 1x on a 1080p TV), shrinks the frame with the Area filter, which uses every rendered pixel, instead of bilinear, which skips most of them. Gives smoother edges at the same GPU cost. Only applies with the Bilinear or Nearest scaling filter. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "_supersampleFilter ??= new AreaScalingFilter(_gd, _device);")

# Patch 78: Larger Texture Cache (MELONX_LARGE_TEXTURE_CACHE, default off).
# On this iPad the texture cache keeps at most 768 MiB and 2048 textures it is not currently using.
# Past that the least recently used are dropped: if the GPU wrote to one, its contents are first read
# back into guest memory (a wait for the GPU), and the next time the game uses it, it is created and
# uploaded again. Render targets at a raised Resolution Scale are 4-9x larger, so they fill the
# limit quickly. With the toggle on, the limit is 1.5 GiB and 4096 textures; Host Memory Budget
# Tracking, if on, still trims the cache under memory pressure. Evictions, and those that needed a
# read-back, are logged every 30 s with the toggle off as well.
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/AutoDeleteCache.cs",
    """        private const int MaxCapacity = 2048;
""",
    """        private const int MaxCapacity = 2048;
        private const int LargeMaxCapacity = 4096;
        private const ulong LargeUnifiedTextureSizeCapacity = 1536 * 1024 * 1024UL;
        private int _maxEntries = MaxCapacity;
        private long _evictions;
        private long _evictionFlushes;
        private long _lastEvictionReport = System.Diagnostics.Stopwatch.GetTimestamp();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/AutoDeleteCache.cs",
    """                Logger.Info?.Print(LogClass.Gpu, $"AutoDelete cache memory limit: {_maxCacheMemoryUsage / MiB} MiB (Apple unified memory, from {basis})");
""",
    """                Logger.Info?.Print(LogClass.Gpu, $"AutoDelete cache memory limit: {_maxCacheMemoryUsage / MiB} MiB (Apple unified memory, from {basis})");

                bool largeCache = Environment.GetEnvironmentVariable("MELONX_LARGE_TEXTURE_CACHE") == "1";

                if (largeCache)
                {
                    _maxCacheMemoryUsage = Math.Max(_maxCacheMemoryUsage, LargeUnifiedTextureSizeCapacity);
                    _maxEntries = LargeMaxCapacity;
                }

                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: larger texture cache={largeCache}; limit {_maxCacheMemoryUsage / MiB} MiB, {_maxEntries} textures.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/AutoDeleteCache.cs",
    """            while (_textures.Count > MaxCapacity ||
""",
    """            while (_textures.Count > _maxEntries ||
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/AutoDeleteCache.cs",
    """            Texture oldestTexture = _textures.First.Value;

            _totalSize -= oldestTexture.CacheSize;
            oldestTexture.CacheSize = 0;

            if (!oldestTexture.CheckModified(false))
            {
""",
    """            Texture oldestTexture = _textures.First.Value;

            _totalSize -= oldestTexture.CacheSize;
            oldestTexture.CacheSize = 0;
            _evictions++;

            long evictionNow = System.Diagnostics.Stopwatch.GetTimestamp();

            if (evictionNow - _lastEvictionReport >= 30 * System.Diagnostics.Stopwatch.Frequency)
            {
                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: texture cache evictions over {(evictionNow - _lastEvictionReport) / (double)System.Diagnostics.Stopwatch.Frequency:F0} s: {_evictions} ({_evictionFlushes} read back from the GPU first); cache {_totalSize / MiB}/{_maxCacheMemoryUsage / MiB} MiB, {_textures.Count}/{_maxEntries} textures.");
                _evictions = 0;
                _evictionFlushes = 0;
                _lastEvictionReport = evictionNow;
            }

            if (!oldestTexture.CheckModified(false))
            {
                _evictionFlushes++;
"""
)
add_experimental_toggle(
    "MELONX_LARGE_TEXTURE_CACHE",
    "experimentalLargeTextureCache",
    "Larger Texture Cache",
    "photo.stack",
    "Experimental: keeps up to 1.5 GB of textures the game is not using right now (instead of 768 MB), so returning to an area or turning the camera re-creates and re-uploads fewer of them, and fewer GPU results have to be read back first. Uses more memory; best with Host Memory Budget Tracking on. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Image/AutoDeleteCache.cs", "while (_textures.Count > _maxEntries ||")

# Patch 79: Staged Texture Uploads (MELONX_STAGED_TEXTURE_UPLOADS, default off).
# Every texture upload creates a new Vulkan buffer (a new Metal buffer allocation), copies the data
# into it and destroys it after the copy; streaming areas in AoC upload thousands of textures. Buffer
# uploads already go through a 16 MiB staging ring and wait for the GPU when it is full. With the
# toggle on, the ring is 64 MiB and texture uploads of up to 16 MiB are placed in it too, falling
# back to the old path when it has no room (or for packed depth-stencil and 3- or 12-byte formats).
# Staged and fallback uploads are logged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/StagingBuffer.cs",
    """        private const int BufferSize = 16 * 1024 * 1024;
""",
    """        // Staged texture uploads (experimental) use a larger ring. Must be a power of two.
        private readonly int BufferSize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_STAGED_TEXTURE_UPLOADS", false) ? 64 * 1024 * 1024 : 16 * 1024 * 1024;

        public const int TextureUploadAlignment = 256;
        public bool TextureUploads => BufferSize > 16 * 1024 * 1024;
        public int MaxTextureUpload => BufferSize / 4;
        private long _stagedTextureUploads;
        private long _fallbackTextureUploads;

        public void CountTextureUpload(bool staged)
        {
            long count = staged ? ++_stagedTextureUploads : ++_fallbackTextureUploads;

            if ((count & 4095) == 1)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: staged texture uploads={_stagedTextureUploads}, fallback (ring full or unsuitable)={_fallbackTextureUploads}.");
            }
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/StagingBuffer.cs",
    """            _resourceAlignment = (int)gd.Capabilities.MinResourceAlignment;
""",
    """            _resourceAlignment = (int)gd.Capabilities.MinResourceAlignment;
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: staged texture uploads={TextureUploads}; staging ring {BufferSize / (1024 * 1024)} MiB.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """        private void SetData(ReadOnlySpan<byte> data, int layer, int level, int layers, int levels, bool singleSlice, Rectangle<int>? region = null)
        {
            int bufferDataLength = GetBufferDataLength(data.Length);

""",
    """        private void SetData(ReadOnlySpan<byte> data, int layer, int level, int layers, int levels, bool singleSlice, Rectangle<int>? region = null)
        {
            int bufferDataLength = GetBufferDataLength(data.Length);

            if (!region.HasValue && TrySetDataStaged(data, bufferDataLength, layer, level, layers, levels, singleSlice))
            {
                return;
            }

"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """        private int GetBufferDataLength(int length)
""",
    """        /// <summary>
        /// Staged texture uploads (experimental): copies the data through the staging ring instead
        /// of a buffer created for this upload.
        /// </summary>
        private bool TrySetDataStaged(ReadOnlySpan<byte> data, int bufferDataLength, int layer, int level, int layers, int levels, bool singleSlice)
        {
            StagingBuffer staging = _gd.BufferManager.StagingBuffer;

            if (!staging.TextureUploads)
            {
                return false;
            }

            if (NeedsD24S8Conversion() || bufferDataLength > staging.MaxTextureUpload ||
                !System.Numerics.BitOperations.IsPow2(Info.BytesPerPixel))
            {
                staging.CountTextureUpload(false);
                return false;
            }

            Auto<DisposableImage> imageAuto = GetImage();

            bool loadInline = Storage.HasCommandBufferDependency(_gd.PipelineInternal.CurrentCommandBuffer);

            CommandBufferScoped cbs = loadInline ? _gd.PipelineInternal.CurrentCommandBuffer : _gd.PipelineInternal.GetPreloadCommandBuffer();

            StagingBufferReserved? reserved = staging.TryReserveData(cbs, bufferDataLength, StagingBuffer.TextureUploadAlignment);

            if (!reserved.HasValue)
            {
                staging.CountTextureUpload(false);
                return false;
            }

            if (loadInline)
            {
                _gd.PipelineInternal.EndRenderPass();
            }

            int offset = reserved.Value.Offset;

            CopyDataToBuffer(reserved.Value.Buffer.GetDataStorage(offset, bufferDataLength), data);

            VkBuffer buffer = reserved.Value.Buffer.GetBuffer(cbs.CommandBuffer).Get(cbs).Value;
            Image image = imageAuto.Get(cbs).Value;

            CopyFromOrToBuffer(cbs.CommandBuffer, buffer, image, offset + bufferDataLength, false, layer, level, layers, levels, singleSlice, offset);

            staging.CountTextureUpload(true);

            return true;
        }

        private int GetBufferDataLength(int length)
"""
)
add_experimental_toggle(
    "MELONX_STAGED_TEXTURE_UPLOADS",
    "experimentalStagedTextureUploads",
    "Staged Texture Uploads",
    "tray.and.arrow.up",
    "Experimental: sends texture uploads through a shared 64 MB upload area instead of creating and destroying a GPU buffer for each one, and gives buffer uploads more room before they wait for the GPU. Aimed at stutter when new areas and assets stream in. Uses 48 MB more memory. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureView.cs", "private bool TrySetDataStaged(")

# Patch 80: Parallel Texture Deswizzle (MELONX_PARALLEL_DESWIZZLE, default off).
# Switch textures are stored in the GPU's block-linear layout and are converted to a linear layout on
# the GPU thread, one row at a time on one core, before each upload; a big texture blocks the frame
# while this runs. With the toggle on, conversions producing 512 KiB or more are split into chunks of
# about 64 KiB of rows and run on several cores. Every row is written to the same place with the same
# bytes as the single-core loop. Counts are logged.
replace_once(
    "src/Ryujinx.Graphics.Texture/LayoutConverter.cs",
    """        public const int HostStrideAlignment = 4;
""",
    """        public const int HostStrideAlignment = 4;

        /// <summary>
        /// Experimental: split large block-linear to linear conversions across cores.
        /// </summary>
        public static bool ParallelDeswizzle { get; set; }

        private const long ParallelThresholdBytes = 512 * 1024;
        private const int ParallelChunkBytes = 64 * 1024;
        private static long _parallelConversions;
        private static long _parallelBytes;

        private static unsafe void ConvertParallel<T>(
            byte* outBase,
            byte* dataPtr,
            int layers,
            int sliceDepth,
            int h,
            int w,
            int xStart,
            int strideTrunc,
            int strideTrunc64,
            int outStrideGap,
            int bytesPerPixel,
            int layerSize,
            int mipOffset,
            int wAligned,
            int gobBlocksInY,
            int gobBlocksInZ) where T : unmanaged
        {
            // Bytes each row advances the output by, exactly as in the single-core loop.
            int rowAdvance = strideTrunc64 + (strideTrunc - strideTrunc64) + Math.Max(0, w - xStart) * bytesPerPixel + outStrideGap;
            int totalRows = layers * sliceDepth * h;
            int rowsPerChunk = Math.Max(8, ParallelChunkBytes / Math.Max(1, rowAdvance));
            int chunks = (totalRows + rowsPerChunk - 1) / rowsPerChunk;
            nint outAddress = (nint)outBase;
            nint inAddress = (nint)dataPtr;

            System.Threading.Tasks.Parallel.For(0, chunks, chunk =>
            {
                byte* outStart = (byte*)outAddress;
                byte* input = (byte*)inAddress;
                BlockLinearLayout layout = new(wAligned, h, gobBlocksInY, gobBlocksInZ, bytesPerPixel);
                int first = chunk * rowsPerChunk;
                int last = Math.Min(totalRows, first + rowsPerChunk);
                int currentZ = -1;

                for (int row = first; row < last; row++)
                {
                    int slice = row / h;
                    int y = row - slice * h;
                    int layer = slice / sliceDepth;
                    int z = slice - layer * sliceDepth;

                    if (z != currentZ)
                    {
                        layout.SetZ(z);
                        currentZ = z;
                    }

                    layout.SetY(y);

                    byte* inBaseOffset = input + (layer * layerSize + mipOffset);
                    byte* outPtr = outStart + (long)row * rowAdvance;

                    for (int x = 0; x < strideTrunc64; x += 64, outPtr += 64)
                    {
                        byte* offset = inBaseOffset + layout.GetOffsetWithLineOffset64(x);
                        byte* offset2 = offset + 0x20;
                        byte* offset3 = offset + 0x100;
                        byte* offset4 = offset + 0x120;

                        Vector128<byte> value = *(Vector128<byte>*)offset;
                        Vector128<byte> value2 = *(Vector128<byte>*)offset2;
                        Vector128<byte> value3 = *(Vector128<byte>*)offset3;
                        Vector128<byte> value4 = *(Vector128<byte>*)offset4;

                        *(Vector128<byte>*)outPtr = value;
                        *(Vector128<byte>*)(outPtr + 16) = value2;
                        *(Vector128<byte>*)(outPtr + 32) = value3;
                        *(Vector128<byte>*)(outPtr + 48) = value4;
                    }

                    for (int x = strideTrunc64; x < strideTrunc; x += 16, outPtr += 16)
                    {
                        byte* offset = inBaseOffset + layout.GetOffsetWithLineOffset16(x);

                        *(Vector128<byte>*)outPtr = *(Vector128<byte>*)offset;
                    }

                    for (int x = xStart; x < w; x++, outPtr += bytesPerPixel)
                    {
                        byte* offset = inBaseOffset + layout.GetOffset(x);

                        *(T*)outPtr = *(T*)offset;
                    }
                }
            });

            long conversions = System.Threading.Interlocked.Increment(ref _parallelConversions);
            long bytes = System.Threading.Interlocked.Add(ref _parallelBytes, (long)totalRows * rowAdvance);

            if ((conversions & 1023) == 1)
            {
                Ryujinx.Common.Logging.Logger.Notice.Print(
                    Ryujinx.Common.Logging.LogClass.Gpu,
                    $"DIAGNOSTICS: parallel texture deswizzle conversions={conversions}, {bytes / (1024 * 1024)} MiB.");
            }
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Texture/LayoutConverter.cs",
    """                        byte* outPtr = outputPtr + outOffs;
                        for (int layer = 0; layer < layers; layer++)
""",
    """                        if (ParallelDeswizzle && (long)stride * h * sd * layers >= ParallelThresholdBytes)
                        {
                            ConvertParallel<T>(
                                outputPtr + outOffs,
                                dataPtr,
                                layers,
                                sd,
                                h,
                                w,
                                xStart,
                                strideTrunc,
                                strideTrunc64,
                                outStrideGap,
                                bytesPerPixel,
                                sizeInfo.LayerSize,
                                sizeInfo.GetMipOffset(level),
                                wAligned,
                                mipGobBlocksInY,
                                mipGobBlocksInZ);

                            outOffs += stride * h * d * layers;

                            return true;
                        }

                        byte* outPtr = outputPtr + outOffs;
                        for (int layer = 0; layer < layers; layer++)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            AdaptiveResolution.Configure();
""",
    """            AdaptiveResolution.Configure();
            Ryujinx.Graphics.Texture.LayoutConverter.ParallelDeswizzle = Environment.GetEnvironmentVariable("MELONX_PARALLEL_DESWIZZLE") == "1";
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: parallel texture deswizzle={Ryujinx.Graphics.Texture.LayoutConverter.ParallelDeswizzle}.");
"""
)
add_experimental_toggle(
    "MELONX_PARALLEL_DESWIZZLE",
    "experimentalParallelDeswizzle",
    "Parallel Texture Deswizzle",
    "square.split.2x2",
    "Experimental: converts large textures from the Switch GPU's memory layout on several CPU cores at once instead of one, so the frame waits less when new textures load. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Texture/LayoutConverter.cs", "if (ParallelDeswizzle && (long)stride * h * sd * layers >= ParallelThresholdBytes)")

# Patch 81: Low-Latency GC (MELONX_GC_LOW_LATENCY, default off).
# The emulator's own managed code (GPU command processing, shader and pipeline bookkeeping, services)
# allocates continuously. In the default Interactive mode a full (gen2) collection can block every
# managed thread, the GPU and render threads included, for one frame or more. With the toggle on, the
# GC runs in SustainedLowLatency mode while a game runs: full collections happen in the background
# unless memory runs low. Collections and total GC pause time are logged every 60 s with the toggle
# off as well, so the two can be compared.
(ROOT / "src/Ryujinx.Cpu/LightningJit/GcLatency.cs").write_text("""using Ryujinx.Common.Logging;
using System;
using System.Runtime;
using System.Threading;

namespace Ryujinx.Cpu.LightningJit
{
    /// <summary>
    /// Experimental: SustainedLowLatency GC while a game runs, and GC statistics every 60 s.
    /// Controlled by MELONX_GC_LOW_LATENCY (default off).
    /// </summary>
    static class GcLatency
    {
        private const int ReportIntervalMs = 60_000;

        private static readonly object _lock = new();
        private static Timer _timer;
        private static bool _changedMode;
        private static int _lastGen0;
        private static int _lastGen1;
        private static int _lastGen2;
        private static double _lastPauseMs;

        public static void Configure()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_GC_LOW_LATENCY") == "1";

            lock (_lock)
            {
                try
                {
                    if (enabled)
                    {
                        GCSettings.LatencyMode = GCLatencyMode.SustainedLowLatency;
                        _changedMode = true;
                    }
                    else if (_changedMode)
                    {
                        // Turned off since an earlier game in this app session.
                        GCSettings.LatencyMode = GCLatencyMode.Interactive;
                        _changedMode = false;
                    }
                }
                catch (Exception exception) when (exception is ArgumentOutOfRangeException or InvalidOperationException or PlatformNotSupportedException)
                {
                    Logger.Warning?.Print(LogClass.Cpu, $"DIAGNOSTICS: could not set the GC latency mode: {exception.Message}");
                }

                if (_timer == null)
                {
                    _lastGen0 = GC.CollectionCount(0);
                    _lastGen1 = GC.CollectionCount(1);
                    _lastGen2 = GC.CollectionCount(2);
                    _lastPauseMs = GC.GetTotalPauseDuration().TotalMilliseconds;
                    _timer = new Timer(Report, null, ReportIntervalMs, ReportIntervalMs);
                }
            }

            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: low-latency GC={enabled}; latency mode now {GCSettings.LatencyMode}, gc={(GCSettings.IsServerGC ? "server" : "workstation")}, background={(AppContext.TryGetSwitch("System.GC.Concurrent", out bool concurrent) ? concurrent.ToString() : "default")}.");
        }

        private static void Report(object _)
        {
            int gen0 = GC.CollectionCount(0);
            int gen1 = GC.CollectionCount(1);
            int gen2 = GC.CollectionCount(2);
            double pauseMs = GC.GetTotalPauseDuration().TotalMilliseconds;

            Logger.Notice.Print(
                LogClass.Cpu,
                $"DIAGNOSTICS: GC over 60 s gen0={gen0 - _lastGen0}, gen1={gen1 - _lastGen1}, gen2={gen2 - _lastGen2}, pause={pauseMs - _lastPauseMs:F0} ms, heap={GC.GetTotalMemory(false) / 1048576.0:F0} MiB, mode={GCSettings.LatencyMode}.");

            _lastGen0 = gen0;
            _lastGen1 = gen1;
            _lastGen2 = gen2;
            _lastPauseMs = pauseMs;
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Cpu/LightningJit/Translator.cs",
    """            GuestCpuProfiler.Configure();
            JitWarmStart.Configure();
""",
    """            GuestCpuProfiler.Configure();
            JitWarmStart.Configure();
            GcLatency.Configure();
"""
)
add_experimental_toggle(
    "MELONX_GC_LOW_LATENCY",
    "experimentalGcLowLatency",
    "Low-Latency GC",
    "trash.slash",
    "Experimental: tells the .NET memory manager to do full clean-ups in the background while a game runs, instead of pausing the emulator's threads for them, unless memory runs low. Aimed at occasional one-frame hitches. Can use a little more memory. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Cpu/LightningJit/Translator.cs", "GcLatency.Configure();")

# Patch 82: Early Frame Submit (MELONX_EARLY_FRAME_SUBMIT, default off).
# At the end of each frame the render thread first waits for a free screen image (swapchain acquire)
# and only then submits the frame's last batch of GPU commands. While it waits, which happens when the
# GPU or the display is behind (and more with Frame Pacing holding images until their time), the GPU
# has none of that work. With the toggle on, the pending commands are submitted before the wait.
# Time spent waiting for a screen image is logged every 30 s with the toggle off as well.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """        private bool _colorSpacePassthroughEnabled;
""",
    """        private bool _colorSpacePassthroughEnabled;

        // Early frame submit (experimental) and acquire-wait statistics.
        private readonly bool _earlyFrameSubmit = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_EARLY_FRAME_SUBMIT", false);
        private long _acquireWaitTicks;
        private long _acquireWaitMaxTicks;
        private long _acquireCount;
        private long _acquireReportTicks;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: supersampled output={_supersampleOutput}.");
""",
    """            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: supersampled output={_supersampleOutput}.");
            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: early frame submit={_earlyFrameSubmit}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            uint nextImage = 0;
            int semaphoreIndex = _frameIndex++ % _imageAvailableSemaphores.Length;

            while (true)
            {
""",
    """            uint nextImage = 0;
            int semaphoreIndex = _frameIndex++ % _imageAvailableSemaphores.Length;

            if (_earlyFrameSubmit)
            {
                // Let the GPU start on the frame's remaining work while we wait for a screen image.
                _gd.FlushAllCommands();
            }

            long acquireStart = System.Diagnostics.Stopwatch.GetTimestamp();

            while (true)
            {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            Image swapchainImage = _swapchainImages[nextImage];

            _gd.FlushAllCommands();
""",
    """            long acquireEnd = System.Diagnostics.Stopwatch.GetTimestamp();
            long acquireTicks = acquireEnd - acquireStart;
            _acquireWaitTicks += acquireTicks;
            _acquireWaitMaxTicks = Math.Max(_acquireWaitMaxTicks, acquireTicks);
            _acquireCount++;

            if (_acquireReportTicks == 0)
            {
                _acquireReportTicks = acquireEnd;
            }
            else if (acquireEnd - _acquireReportTicks >= 30 * System.Diagnostics.Stopwatch.Frequency)
            {
                double frequencyMs = System.Diagnostics.Stopwatch.Frequency / 1000.0;
                Ryujinx.Common.Logging.Logger.Notice.Print(
                    Ryujinx.Common.Logging.LogClass.Gpu,
                    $"DIAGNOSTICS: screen image waits over 30 s: {_acquireCount} frames, avg {_acquireWaitTicks / frequencyMs / _acquireCount:F2} ms, max {_acquireWaitMaxTicks / frequencyMs:F1} ms, total {_acquireWaitTicks / frequencyMs:F0} ms (early submit={_earlyFrameSubmit}).");
                _acquireWaitTicks = 0;
                _acquireWaitMaxTicks = 0;
                _acquireCount = 0;
                _acquireReportTicks = acquireEnd;
            }

            Image swapchainImage = _swapchainImages[nextImage];

            _gd.FlushAllCommands();
"""
)
add_experimental_toggle(
    "MELONX_EARLY_FRAME_SUBMIT",
    "experimentalEarlyFrameSubmit",
    "Early Frame Submit",
    "paperplane",
    "Experimental: sends the end of each frame's GPU work before waiting for a free screen image, instead of after, so the GPU is not left idle while the emulator waits for the display. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "// Let the GPU start on the frame's remaining work while we wait for a screen image.")

# Patch 83: Dynamic Pipeline State (MELONX_DYNAMIC_PIPELINE_STATE).
# Cull mode, front face, depth test/write/compare and stencil test/ops become Vulkan
# extended dynamic state. They are removed from the pipeline key, so one compiled pipeline
# serves every combination of them. On MoltenVK these are Metal encoder state anyway, so each
# avoided variant is an avoided SPIR-V to MSL conversion and Metal pipeline compile.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            if (Api.TryGetDeviceExtension(_instance.Instance, _device, out ExtExtendedDynamicState extendedDynamicStateApi))
            {
                ExtendedDynamicStateApi = extendedDynamicStateApi;
            }
""",
    """            if (Api.TryGetDeviceExtension(_instance.Instance, _device, out ExtExtendedDynamicState extendedDynamicStateApi))
            {
                ExtendedDynamicStateApi = extendedDynamicStateApi;
            }

            bool dynamicFixedFunctionRequested = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_DYNAMIC_PIPELINE_STATE", false);
            DynamicFixedFunction = dynamicFixedFunctionRequested && ExtendedDynamicStateApi != null;
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: dynamic pipeline state={DynamicFixedFunction}{(dynamicFixedFunctionRequested && !DynamicFixedFunction ? " (requested, but VK_EXT_extended_dynamic_state is unavailable)" : "")}{(DynamicFixedFunction ? " (cull, front face, depth and stencil state set per draw; removed from pipeline keys)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal ExtExtendedDynamicState ExtendedDynamicStateApi { get; private set; }
""",
    """        internal ExtExtendedDynamicState ExtendedDynamicStateApi { get; private set; }
        internal bool DynamicFixedFunction { get; private set; }
"""
)

# Pipeline creation: declare the extra dynamic states and expose the key mask.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """        private const int MaxDynamicStatesCount = 9;
""",
    """        private const int MaxDynamicStatesCount = 16;

        // Id6 bits for depth compare op (24-26), stencil ops (27-50), cull mode (51-52),
        // front face (56), depth test (58), depth write (59) and stencil test (61).
        public const ulong DynamicFixedFunctionMask =
            (((1UL << 29) - 1) << 24) | (1UL << 56) | (1UL << 58) | (1UL << 59) | (1UL << 61);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """                if (supportsFeedbackLoopDynamicState)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.AttachmentFeedbackLoopEnableExt;
                }
""",
    """                if (supportsFeedbackLoopDynamicState)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.AttachmentFeedbackLoopEnableExt;
                }

                if (gd.DynamicFixedFunction)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.CullModeExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.FrontFaceExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.DepthTestEnableExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.DepthWriteEnableExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.DepthCompareOpExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.StencilTestEnableExt;
                    dynamicStates[dynamicStatesCount++] = DynamicState.StencilOpExt;
                }
"""
)

# Guest-state pipelines (disk cache and initial background compiles) use the same reduced key.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineConverter.cs",
    """            pipeline.Internal.LogicOpsAllowed = attachmentCount == 0 || !allFormatsFloatOrSrgb;

            return pipeline;
""",
    """            pipeline.Internal.LogicOpsAllowed = attachmentCount == 0 || !allFormatsFloatOrSrgb;

            if (gd.DynamicFixedFunction)
            {
                pipeline.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
            }

            return pipeline;
"""
)

# Recorded manifests from runs without the toggle collapse onto the reduced key.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                PipelineUid key = recorded[index];
                examined++;
""",
    """                PipelineUid key = recorded[index];
                examined++;

                if (_gd.DynamicFixedFunction)
                {
                    key.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }
"""
)

# Dynamic state tracking and replay.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        private FeedbackLoopAspects _feedbackLoopAspects;
""",
    """        private FeedbackLoopAspects _feedbackLoopAspects;

        private ulong _fixedFunctionBits;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            FeedbackLoop = 1 << 5,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop,
""",
    """            FeedbackLoop = 1 << 5,
            FixedFunction = 1 << 6,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop | FixedFunction,
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        public void SetFeedbackLoop(FeedbackLoopAspects aspects)
        {
""",
    """        /// <summary>
        /// Takes the cull, front face, depth and stencil fields of a pipeline key (Id6) for replay
        /// as extended dynamic state.
        /// </summary>
        public void SetFixedFunction(ulong id6)
        {
            ulong bits = id6 & PipelineState.DynamicFixedFunctionMask;

            if (_fixedFunctionBits == bits)
            {
                return;
            }

            _fixedFunctionBits = bits;
            _dirty |= DirtyFlags.FixedFunction;
        }

        public void SetFeedbackLoop(FeedbackLoopAspects aspects)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            if ((_dirty & DirtyFlags.FeedbackLoop) == DirtyFlags.FeedbackLoop && gd.Capabilities.SupportsDynamicAttachmentFeedbackLoop)
            {
                RecordFeedbackLoop(gd.DynamicFeedbackLoopApi, commandBuffer);
            }
""",
    """            if ((_dirty & DirtyFlags.FeedbackLoop) == DirtyFlags.FeedbackLoop && gd.Capabilities.SupportsDynamicAttachmentFeedbackLoop)
            {
                RecordFeedbackLoop(gd.DynamicFeedbackLoopApi, commandBuffer);
            }

            if ((_dirty & DirtyFlags.FixedFunction) == DirtyFlags.FixedFunction && gd.DynamicFixedFunction)
            {
                RecordFixedFunction(gd.ExtendedDynamicStateApi, commandBuffer);
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        private readonly void RecordFeedbackLoop(ExtAttachmentFeedbackLoopDynamicState api, CommandBuffer commandBuffer)
        {
""",
    """        private readonly void RecordFixedFunction(ExtExtendedDynamicState api, CommandBuffer commandBuffer)
        {
            PipelineState state = default;
            state.Internal.Id6 = _fixedFunctionBits;

            api.CmdSetCullMode(commandBuffer, state.CullMode);
            api.CmdSetFrontFace(commandBuffer, state.FrontFace);
            api.CmdSetDepthTestEnable(commandBuffer, state.DepthTestEnable);
            api.CmdSetDepthWriteEnable(commandBuffer, state.DepthWriteEnable);
            api.CmdSetDepthCompareOp(commandBuffer, state.DepthCompareOp);
            api.CmdSetStencilTestEnable(commandBuffer, state.StencilTestEnable);
            api.CmdSetStencilOp(
                commandBuffer,
                StencilFaceFlags.FaceFrontBit,
                state.StencilFrontFailOp,
                state.StencilFrontPassOp,
                state.StencilFrontDepthFailOp,
                state.StencilFrontCompareOp);
            api.CmdSetStencilOp(
                commandBuffer,
                StencilFaceFlags.FaceBackBit,
                state.StencilBackFailOp,
                state.StencilBackPassOp,
                state.StencilBackDepthFailOp,
                state.StencilBackCompareOp);
        }

        private readonly void RecordFeedbackLoop(ExtAttachmentFeedbackLoopDynamicState api, CommandBuffer commandBuffer)
        {
"""
)

# Draw path: hand the real values to dynamic state, and look up / create the pipeline with
# them cleared. The real values stay in _newState for everything else that reads them.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            DynamicState.ReplayIfDirty(Gd, CommandBuffer);

            if (_needsIndexBufferRebind && _indexBufferPattern == null)
""",
    """            if (Gd.DynamicFixedFunction)
            {
                DynamicState.SetFixedFunction(_newState.Internal.Id6);
            }

            DynamicState.ReplayIfDirty(Gd, CommandBuffer);

            if (_needsIndexBufferRebind && _indexBufferPattern == null)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            if (UpdateFeedbackLoop() || _graphicsStateDirty || Pbp != PipelineBindPoint.Graphics)
            {
                if (!CreatePipeline(
                    PipelineBindPoint.Graphics,
                    allowAsyncSkip: true,
                    waitForBackgroundGraphicsPipeline: requiresCompletePipeline))
                {
                    return false;
                }
""",
    """            if (UpdateFeedbackLoop() || _graphicsStateDirty || Pbp != PipelineBindPoint.Graphics)
            {
                ulong fullId6 = _newState.Internal.Id6;

                if (Gd.DynamicFixedFunction)
                {
                    _newState.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }

                bool created;

                try
                {
                    created = CreatePipeline(
                        PipelineBindPoint.Graphics,
                        allowAsyncSkip: true,
                        waitForBackgroundGraphicsPipeline: requiresCompletePipeline);
                }
                finally
                {
                    _newState.Internal.Id6 = fullId6;
                }

                if (!created)
                {
                    return false;
                }
"""
)
add_experimental_toggle(
    "MELONX_DYNAMIC_PIPELINE_STATE",
    "experimentalDynamicPipelineState",
    "Dynamic Pipeline State",
    "square.stack.3d.down.right",
    "Experimental: sets cull, depth and stencil state per draw instead of baking it into each pipeline, so one compiled pipeline covers many draw states. Fewer pipelines to build means fewer compile stutters and faster loading. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs", "RecordFixedFunction(gd.ExtendedDynamicStateApi, commandBuffer);")

# Patch 84: Pipeline Key Normalization (MELONX_PIPELINE_KEY_NORMALIZE).
# Fields that cannot change what the GPU does are cleared from the pipeline key before lookup,
# so states that differ only in them share one pipeline instead of compiling a new one.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool DynamicFixedFunction { get; private set; }
""",
    """        internal bool DynamicFixedFunction { get; private set; }
        internal bool PipelineKeyNormalize { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            DynamicFixedFunction = dynamicFixedFunctionRequested && ExtendedDynamicStateApi != null;
""",
    """            DynamicFixedFunction = dynamicFixedFunctionRequested && ExtendedDynamicStateApi != null;
            PipelineKeyNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_PIPELINE_KEY_NORMALIZE", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: pipeline key normalization={PipelineKeyNormalize}{(PipelineKeyNormalize ? $" (unused depth, stencil, blend and logic-op fields cleared{(IsMoltenVk ? "; primitive restart and line width fixed for Metal" : "")})" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """        public PipelineState Clone()
        {
""",
    """        /// <summary>
        /// Clears key fields that have no effect on the created pipeline.
        /// </summary>
        public void NormalizeRedundantState(VulkanRenderer gd)
        {
            bool rasterizerDiscard = RasterizerDiscardEnable;

            if (gd.IsMoltenVk)
            {
                // Metal always restarts strips at the all-ones index (pipeline creation still clears
                // it for list topologies) and has no wide lines.
                PrimitiveRestartEnable = true;
                LineWidth = 1f;
            }

            if (!DepthTestEnable || rasterizerDiscard)
            {
                // Depth writes only happen when the depth test is enabled.
                DepthTestEnable = false;
                DepthWriteEnable = false;
                DepthCompareOp = 0;
            }

            if (!StencilTestEnable || rasterizerDiscard)
            {
                StencilTestEnable = false;
                StencilFrontFailOp = 0;
                StencilFrontPassOp = 0;
                StencilFrontDepthFailOp = 0;
                StencilFrontCompareOp = 0;
                StencilBackFailOp = 0;
                StencilBackPassOp = 0;
                StencilBackDepthFailOp = 0;
                StencilBackCompareOp = 0;
            }

            // Matches the logic-op enable used at pipeline creation. Metal has no logic ops, so
            // MoltenVK ignores them (logicOp feature unsupported).
            if (!LogicOpEnable || rasterizerDiscard || gd.IsMoltenVk || (gd.Vendor != Vendor.Nvidia && !Internal.LogicOpsAllowed))
            {
                LogicOpEnable = false;
                LogicOp = 0;
            }

            uint integerMask = gd.IsMoltenVk ? Internal.AttachmentIntegerFormatMask : 0;
            Span<PipelineColorBlendAttachmentState> blends = Internal.ColorBlendAttachmentState.AsSpan();
            int blendCount = Math.Min(blends.Length, (int)ColorBlendAttachmentStateCount);

            for (int i = 0; i < blendCount; i++)
            {
                ref PipelineColorBlendAttachmentState blend = ref blends[i];

                if (!blend.BlendEnable || rasterizerDiscard || (integerMask & (1u << i)) != 0)
                {
                    blend = new PipelineColorBlendAttachmentState
                    {
                        ColorWriteMask = rasterizerDiscard ? 0 : blend.ColorWriteMask,
                    };
                }
            }
        }

        public PipelineState Clone()
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineConverter.cs",
    """            if (gd.DynamicFixedFunction)
            {
                pipeline.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
            }

            return pipeline;
""",
    """            if (gd.DynamicFixedFunction)
            {
                pipeline.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
            }

            if (gd.PipelineKeyNormalize)
            {
                pipeline.NormalizeRedundantState(gd);
            }

            return pipeline;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                if (_gd.DynamicFixedFunction)
                {
                    key.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }
""",
    """                if (_gd.DynamicFixedFunction)
                {
                    key.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }

                if (_gd.PipelineKeyNormalize)
                {
                    PipelineState normalized = default;
                    normalized.Internal = key;
                    normalized.NormalizeRedundantState(_gd);
                    key = normalized.Internal;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                ulong fullId6 = _newState.Internal.Id6;

                if (Gd.DynamicFixedFunction)
                {
                    _newState.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }
""",
    """                ulong fullId0 = _newState.Internal.Id0;
                ulong fullId6 = _newState.Internal.Id6;
                Array8<PipelineColorBlendAttachmentState> fullBlend = default;
                bool normalizeKey = Gd.PipelineKeyNormalize;

                if (normalizeKey)
                {
                    fullBlend = _newState.Internal.ColorBlendAttachmentState;
                    _newState.NormalizeRedundantState(Gd);
                }

                if (Gd.DynamicFixedFunction)
                {
                    _newState.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                finally
                {
                    _newState.Internal.Id6 = fullId6;
                }
""",
    """                finally
                {
                    _newState.Internal.Id6 = fullId6;

                    if (normalizeKey)
                    {
                        _newState.Internal.Id0 = fullId0;
                        _newState.Internal.ColorBlendAttachmentState = fullBlend;
                    }
                }
"""
)
add_experimental_toggle(
    "MELONX_PIPELINE_KEY_NORMALIZE",
    "experimentalPipelineKeyNormalize",
    "Pipeline Key Normalization",
    "equal.square",
    "Experimental: ignores pipeline settings that cannot change the picture, such as stencil operations while stencil is off, blend factors while blending is off, and line width on Metal. Draws that differ only in those reuse one pipeline instead of compiling a new one. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineState.cs", "public void NormalizeRedundantState(VulkanRenderer gd)")

# Patch 85: Tile Clear Load-Op (MELONX_TILE_CLEAR).
# A full-target clear at the start of a render pass begins the pass with LOAD_OP_CLEAR instead
# of LOAD_OP_LOAD plus vkCmdClearAttachments. On Apple tile GPUs that skips reading the old
# image into tile memory and skips MoltenVK's clear-quad draw. Render pass compatibility ignores
# load ops, so existing pipelines and framebuffers are reused unchanged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool PipelineKeyNormalize { get; private set; }
""",
    """        internal bool PipelineKeyNormalize { get; private set; }
        internal bool TileClearLoadOp { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            PipelineKeyNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_PIPELINE_KEY_NORMALIZE", false);
""",
    """            PipelineKeyNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_PIPELINE_KEY_NORMALIZE", false);
            TileClearLoadOp = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_TILE_CLEAR", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: tile clear load-op={TileClearLoadOp}{(TileClearLoadOp ? " (full-target clears at render pass start use LOAD_OP_CLEAR)" : "")}.");
"""
)

# RenderPassHolder: keep what is needed to build load-op variants of the same pass.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/RenderPassHolder.cs",
    """            const int MaxAttachments = Constants.MaxRenderTargets + 1;

            AttachmentDescription[] attachmentDescs = null;

            SubpassDescription subpass = new()
            {
                PipelineBindPoint = PipelineBindPoint.Graphics,
            };
""",
    """            const int MaxAttachments = Constants.MaxRenderTargets + 1;

            if (fb != null && fb.AttachmentsCount != 0)
            {
                _variantFormats = new Format[fb.AttachmentsCount];
                _variantSamples = new SampleCountFlags[fb.AttachmentsCount];

                for (int i = 0; i < fb.AttachmentsCount; i++)
                {
                    _variantFormats[i] = fb.AttachmentFormats[i];
                    _variantSamples[i] = TextureStorage.ConvertToSampleCountFlags(gd.Capabilities.SupportedSampleCounts, fb.AttachmentSamples[i]);
                }

                _variantColorBindIndices = new int[Math.Min(fb.ColorAttachmentsCount, MaxAttachments - 1)];

                for (int i = 0; i < _variantColorBindIndices.Length; i++)
                {
                    _variantColorBindIndices[i] = fb.AttachmentIndices[i];
                }

                _variantMaxColorIndex = fb.ColorAttachmentsCount != 0 ? fb.MaxColorAttachmentIndex : -1;
                _variantHasDepthStencil = fb.HasDepthStencil;
            }

            AttachmentDescription[] attachmentDescs = null;

            SubpassDescription subpass = new()
            {
                PipelineBindPoint = PipelineBindPoint.Graphics,
            };
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/RenderPassHolder.cs",
    """        private readonly List<ForcedFence> _forcedFences;
""",
    """        private readonly List<ForcedFence> _forcedFences;

        private readonly Format[] _variantFormats;
        private readonly SampleCountFlags[] _variantSamples;
        private readonly int[] _variantColorBindIndices;
        private readonly int _variantMaxColorIndex = -1;
        private readonly bool _variantHasDepthStencil;
        private Dictionary<uint, Auto<DisposableRenderPass>> _clearVariants;

        /// <summary>Stencil aspect bit in a clear mask; other bits are attachment indices.</summary>
        public const uint ClearMaskStencil = 1u << 31;

        /// <summary>
        /// Gets a render pass compatible with this one whose attachments in <paramref name="clearMask"/>
        /// use LOAD_OP_CLEAR instead of LOAD_OP_LOAD.
        /// </summary>
        public unsafe Auto<DisposableRenderPass> GetClearRenderPass(VulkanRenderer gd, Device device, uint clearMask)
        {
            if (_variantFormats == null || clearMask == 0)
            {
                return null;
            }

            _clearVariants ??= new Dictionary<uint, Auto<DisposableRenderPass>>();

            if (_clearVariants.TryGetValue(clearMask, out Auto<DisposableRenderPass> existing))
            {
                return existing;
            }

            const int MaxAttachments = Constants.MaxRenderTargets + 1;

            int count = _variantFormats.Length;
            AttachmentDescription* descs = stackalloc AttachmentDescription[MaxAttachments];
            AttachmentReference* references = stackalloc AttachmentReference[MaxAttachments];

            for (int i = 0; i < count; i++)
            {
                bool isDepthStencil = _variantHasDepthStencil && i == count - 1;
                AttachmentLoadOp loadOp = (clearMask & (1u << i)) != 0 ? AttachmentLoadOp.Clear : AttachmentLoadOp.Load;
                AttachmentLoadOp stencilLoadOp = isDepthStencil && (clearMask & ClearMaskStencil) != 0 ? AttachmentLoadOp.Clear : AttachmentLoadOp.Load;

                descs[i] = new AttachmentDescription(
                    0,
                    _variantFormats[i],
                    _variantSamples[i],
                    loadOp,
                    AttachmentStoreOp.Store,
                    stencilLoadOp,
                    AttachmentStoreOp.Store,
                    ImageLayout.General,
                    ImageLayout.General);
            }

            SubpassDescription subpass = new()
            {
                PipelineBindPoint = PipelineBindPoint.Graphics,
            };

            if (_variantColorBindIndices.Length != 0)
            {
                subpass.ColorAttachmentCount = (uint)_variantMaxColorIndex + 1;
                subpass.PColorAttachments = &references[0];

                for (int i = 0; i <= _variantMaxColorIndex; i++)
                {
                    references[i] = new AttachmentReference(Vk.AttachmentUnused, ImageLayout.Undefined);
                }

                for (int i = 0; i < _variantColorBindIndices.Length; i++)
                {
                    references[_variantColorBindIndices[i]] = new AttachmentReference((uint)i, ImageLayout.General);
                }
            }

            if (_variantHasDepthStencil)
            {
                subpass.PDepthStencilAttachment = &references[MaxAttachments - 1];
                *subpass.PDepthStencilAttachment = new AttachmentReference((uint)count - 1, ImageLayout.General);
            }

            SubpassDependency subpassDependency = PipelineConverter.CreateSubpassDependency(gd);

            RenderPassCreateInfo renderPassCreateInfo = new()
            {
                SType = StructureType.RenderPassCreateInfo,
                PAttachments = descs,
                AttachmentCount = (uint)count,
                PSubpasses = &subpass,
                SubpassCount = 1,
                PDependencies = &subpassDependency,
                DependencyCount = 1,
            };

            Auto<DisposableRenderPass> result = null;

            if (gd.Api.CreateRenderPass(device, in renderPassCreateInfo, null, out RenderPass renderPass) == Result.Success)
            {
                result = new Auto<DisposableRenderPass>(new DisposableRenderPass(gd.Api, device, renderPass));
            }

            _clearVariants[clearMask] = result;

            return result;
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/RenderPassHolder.cs",
    """            // Dispose render pass.

            _renderPass.Dispose();
""",
    """            // Dispose render pass.

            _renderPass.Dispose();

            if (_clearVariants != null)
            {
                foreach (Auto<DisposableRenderPass> variant in _clearVariants.Values)
                {
                    variant?.Dispose();
                }

                _clearVariants = null;
            }
"""
)

# PipelineBase: use the clear variant when a clear covers the whole target and no pass is open.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            Gd.Barriers.Flush(Cbs, RenderPassActive, _rpHolder, EndRenderPassDelegate);

            BeginRenderPass();

            ClearValue clearValue = new(new ClearColorValue(color.Red, color.Green, color.Blue, color.Alpha));
            ClearAttachment attachment = new(ImageAspectFlags.ColorBit, (uint)index, clearValue);
            ClearRect clearRect = FramebufferParams.GetClearRect(ClearScissor, layer, layerCount);

            Gd.Api.CmdClearAttachments(CommandBuffer, 1, &attachment, 1, &clearRect);
""",
    """            Gd.Barriers.Flush(Cbs, RenderPassActive, _rpHolder, EndRenderPassDelegate);

            ClearValue clearValue = new(new ClearColorValue(color.Red, color.Green, color.Blue, color.Alpha));
            ClearRect clearRect = FramebufferParams.GetClearRect(ClearScissor, layer, layerCount);

            if (Gd.TileClearLoadOp && TryBeginTileClearPass(GetColorAttachmentSlot(index), 0, clearValue, clearRect))
            {
                return;
            }

            BeginRenderPass();

            ClearAttachment attachment = new(ImageAspectFlags.ColorBit, (uint)index, clearValue);

            Gd.Api.CmdClearAttachments(CommandBuffer, 1, &attachment, 1, &clearRect);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            Gd.Barriers.Flush(Cbs, RenderPassActive, _rpHolder, EndRenderPassDelegate);

            BeginRenderPass();

            ClearAttachment attachment = new(flags, 0, clearValue);
            ClearRect clearRect = FramebufferParams.GetClearRect(ClearScissor, layer, layerCount);

            Gd.Api.CmdClearAttachments(CommandBuffer, 1, &attachment, 1, &clearRect);
        }
""",
    """            Gd.Barriers.Flush(Cbs, RenderPassActive, _rpHolder, EndRenderPassDelegate);

            ClearRect clearRect = FramebufferParams.GetClearRect(ClearScissor, layer, layerCount);

            if (Gd.TileClearLoadOp)
            {
                int dsSlot = FramebufferParams.AttachmentsCount - 1;
                uint extraMask = (flags & ImageAspectFlags.StencilBit) != 0 ? RenderPassHolder.ClearMaskStencil : 0;

                if (TryBeginTileClearPass((flags & ImageAspectFlags.DepthBit) != 0 ? dsSlot : -1, extraMask, clearValue, clearRect, dsSlot))
                {
                    return;
                }
            }

            BeginRenderPass();

            ClearAttachment attachment = new(flags, 0, clearValue);

            Gd.Api.CmdClearAttachments(CommandBuffer, 1, &attachment, 1, &clearRect);
        }

        private static long _tileClearPasses;
        private static long _tileClearFallbacks;
        private static long _tileClearReportTicks;

        private int GetColorAttachmentSlot(int bindIndex)
        {
            for (int i = 0; i < FramebufferParams.ColorAttachmentsCount; i++)
            {
                if (FramebufferParams.AttachmentIndices[i] == bindIndex)
                {
                    return i;
                }
            }

            return -1;
        }

        /// <summary>
        /// Begins the render pass with LOAD_OP_CLEAR for one attachment when no pass is open and the
        /// clear covers the whole framebuffer. Returns false to fall back to vkCmdClearAttachments.
        /// </summary>
        private unsafe bool TryBeginTileClearPass(int slot, uint extraMask, ClearValue clearValue, ClearRect clearRect, int valueSlot = -1)
        {
            if (valueSlot < 0)
            {
                valueSlot = slot;
            }

            bool fullTarget = clearRect.Rect.Offset.X == 0 &&
                clearRect.Rect.Offset.Y == 0 &&
                clearRect.Rect.Extent.Width == FramebufferParams.Width &&
                clearRect.Rect.Extent.Height == FramebufferParams.Height &&
                clearRect.BaseArrayLayer == 0 &&
                clearRect.LayerCount == FramebufferParams.Layers;

            uint mask = extraMask | (slot >= 0 ? 1u << slot : 0u);

            Auto<DisposableRenderPass> clearPass = null;

            if (!RenderPassActive &&
                fullTarget &&
                valueSlot >= 0 &&
                mask != 0 &&
                _rpHolder != null &&
                _rpHolder != _nullRenderPass &&
                _framebuffer != null)
            {
                clearPass = _rpHolder.GetClearRenderPass(Gd, Device, mask);
            }

            long now = System.Diagnostics.Stopwatch.GetTimestamp();

            if (_tileClearReportTicks == 0)
            {
                _tileClearReportTicks = now;
            }
            else if (now - _tileClearReportTicks >= 30 * System.Diagnostics.Stopwatch.Frequency)
            {
                Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: tile clears over 30 s: {_tileClearPasses} as LOAD_OP_CLEAR, {_tileClearFallbacks} as clear commands (partial, mid-pass or masked).");
                _tileClearPasses = 0;
                _tileClearFallbacks = 0;
                _tileClearReportTicks = now;
            }

            if (clearPass == null)
            {
                _tileClearFallbacks++;
                return false;
            }

            FramebufferParams.InsertLoadOpBarriers(Gd, Cbs);

            ClearValue* clearValues = stackalloc ClearValue[Constants.MaxRenderTargets + 1];

            for (int i = 0; i <= valueSlot; i++)
            {
                clearValues[i] = i == valueSlot ? clearValue : new ClearValue();
            }

            Rect2D renderArea = new(null, new Extent2D(FramebufferParams.Width, FramebufferParams.Height));

            RenderPassBeginInfo renderPassBeginInfo = new()
            {
                SType = StructureType.RenderPassBeginInfo,
                RenderPass = clearPass.Get(Cbs).Value,
                Framebuffer = _framebuffer.Get(Cbs).Value,
                RenderArea = renderArea,
                PClearValues = clearValues,
                ClearValueCount = (uint)valueSlot + 1,
            };

            Gd.Api.CmdBeginRenderPass(CommandBuffer, in renderPassBeginInfo, SubpassContents.Inline);
            RenderPassActive = true;
            _tileClearPasses++;

            return true;
        }
"""
)
add_experimental_toggle(
    "MELONX_TILE_CLEAR",
    "experimentalTileClear",
    "Tile Clear Load-Op",
    "square.dashed",
    "Experimental: when a game clears a whole screen buffer at the start of a pass, the iPad GPU clears it in tile memory instead of first loading the old image and then drawing over it. Saves memory bandwidth every frame. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/RenderPassHolder.cs", "public unsafe Auto<DisposableRenderPass> GetClearRenderPass(VulkanRenderer gd, Device device, uint clearMask)")

# Patch 86: Metal Shader Profiler (MELONX_METAL_SHADER_PROFILER).
# Turns on MoltenVK's performance tracking and reads it back with vkGetPerformanceStatisticsMVK.
# Logs where shader and pipeline build time goes (SPIR-V to MSL, Metal compile, cached library
# loads, pipeline compile) when loading ends and every 30 s, with render passes per frame.
(ROOT / "src/Ryujinx.Graphics.Vulkan/MoltenVK/MoltenVkProfiler.cs").write_text("""using Ryujinx.Common.Logging;
using Silk.NET.Vulkan;
using System;
using System.Buffers.Binary;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace Ryujinx.Graphics.Vulkan.MoltenVK
{
    /// <summary>
    /// Reads MoltenVK's performance statistics (MVK_PRIVATE_API_VERSION 43 layout) and logs deltas.
    /// </summary>
    static class MoltenVkProfiler
    {
        private const int TrackerSize = 48; // uint32 count + pad, then latest, previous, average, minimum, maximum.
        private const int TrackerCount = 24;
        private const int ExpectedSize = TrackerSize * TrackerCount;
        private const long ReportIntervalSeconds = 30;

        private static readonly string[] _names =
        [
            "hash", "spirv-to-msl", "msl-compile", "msl-load", "msl-compress", "msl-decompress",
            "library-from-cache", "function-retrieval", "function-specialization", "pipeline-compile", "glsl-to-spirv",
            "cache-size", "cache-write", "cache-read",
            "retrieve-cmdbuf", "cmdbuf-encoding", "wait-submit", "submit", "gpu-execution",
            "retrieve-drawable", "wait-present", "present", "frame-interval",
            "gpu-memory",
        ];

        private static readonly object _lock = new();
        private static nint _device;
        private static bool _enabled;
        private static readonly byte[] _current = new byte[ExpectedSize];
        private static readonly byte[] _previous = new byte[ExpectedSize];
        private static long _lastReportTicks;
        private static long _frames;

        public static long RenderPassBegins;

        public static bool Requested => Environment.GetEnvironmentVariable("MELONX_METAL_SHADER_PROFILER") is { Length: > 0 } value && value != "0";

        [DllImport("libMoltenVK.dylib")]
        private static extern unsafe Result vkGetPerformanceStatisticsMVK(nint device, void* pPerf, nuint* pPerfSize);

        public static unsafe void Initialize(Device device)
        {
            if (!Requested || !(OperatingSystem.IsIOS() || OperatingSystem.IsMacOS()))
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, "DIAGNOSTICS: Metal shader profiler=False.");
                return;
            }

            try
            {
                nuint size = 0;
                vkGetPerformanceStatisticsMVK(device.Handle, null, &size);

                if (size != ExpectedSize)
                {
                    Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: Metal shader profiler=False (MoltenVK statistics are {size} bytes, expected {ExpectedSize}).");
                    return;
                }

                _device = device.Handle;
                _enabled = true;
                _lastReportTicks = Stopwatch.GetTimestamp();
                Logger.Notice.PrintMsg(LogClass.Gpu, "DIAGNOSTICS: Metal shader profiler=True (MoltenVK timings logged when loading ends and every 30 s).");
            }
            catch (Exception exception)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: Metal shader profiler=False ({exception.GetType().Name}).");
            }
        }

        /// <summary>Called once per present.</summary>
        public static void Tick()
        {
            if (!_enabled)
            {
                return;
            }

            _frames++;

            long now = Stopwatch.GetTimestamp();

            if (now - _lastReportTicks >= ReportIntervalSeconds * Stopwatch.Frequency)
            {
                Report("last 30 s", delta: true);
            }
        }

        public static unsafe void Report(string label, bool delta)
        {
            if (!_enabled)
            {
                return;
            }

            lock (_lock)
            {
                nuint size = ExpectedSize;

                fixed (byte* pCurrent = _current)
                {
                    if (vkGetPerformanceStatisticsMVK(_device, pCurrent, &size) is not (Result.Success or Result.Incomplete))
                    {
                        return;
                    }
                }

                long frames = _frames;
                long passes = RenderPassBegins;

                string shader = Section(0, 11, delta);
                string cache = Section(11, 14, delta);
                string queue = Section(14, 23, delta);
                double gpuMemoryMiB = Read(_current, 23).Latest / 1024.0;

                Logger.Notice.PrintMsg(LogClass.Gpu,
                    $"DIAGNOSTICS: Metal profile ({label}) shaders: {shader}; pipeline cache: {cache}; queue: {queue}; " +
                    $"gpu-memory={gpuMemoryMiB:F0} MiB, frames={frames}, render-passes={passes}{(frames > 0 ? $" ({(double)passes / frames:F1}/frame)" : "")}.");

                if (delta)
                {
                    System.Buffer.BlockCopy(_current, 0, _previous, 0, ExpectedSize);
                    _frames = 0;
                    RenderPassBegins = 0;
                    _lastReportTicks = Stopwatch.GetTimestamp();
                }
            }
        }

        private static string Section(int start, int end, bool delta)
        {
            System.Text.StringBuilder builder = new();

            for (int i = start; i < end; i++)
            {
                (uint count, double _, double average, double maximum) = Read(_current, i);
                (uint previousCount, double _, double previousAverage, double _) = delta ? Read(_previous, i) : default;

                long countDelta = (long)count - previousCount;
                double totalMs = count * average - (delta ? previousCount * previousAverage : 0);

                if (countDelta <= 0)
                {
                    continue;
                }

                if (builder.Length != 0)
                {
                    builder.Append(", ");
                }

                builder.Append($"{_names[i]} {countDelta}x avg {totalMs / countDelta:F2} ms max {maximum:F1} ms total {totalMs:F0} ms");
            }

            return builder.Length == 0 ? "none" : builder.ToString();
        }

        private static (uint Count, double Latest, double Average, double Maximum) Read(byte[] data, int index)
        {
            ReadOnlySpan<byte> tracker = data.AsSpan(index * TrackerSize, TrackerSize);

            return (
                BinaryPrimitives.ReadUInt32LittleEndian(tracker),
                BitConverter.Int64BitsToDouble(BinaryPrimitives.ReadInt64LittleEndian(tracker[8..])),
                BitConverter.Int64BitsToDouble(BinaryPrimitives.ReadInt64LittleEndian(tracker[24..])),
                BitConverter.Int64BitsToDouble(BinaryPrimitives.ReadInt64LittleEndian(tracker[40..])));
        }
    }
}
""", encoding="utf-8")

replace_once(
    "src/Ryujinx.Graphics.Vulkan/MoltenVK/MVKInitialization.cs",
    """            config.ResumeLostDevice = true;
""",
    """            config.ResumeLostDevice = true;

            if (MoltenVkProfiler.Requested)
            {
                // Statistics are read back with vkGetPerformanceStatisticsMVK; no periodic MoltenVK logging.
                config.PerformanceTracking = true;
                config.PerformanceLoggingFrameCount = 0;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            TileClearLoadOp = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_TILE_CLEAR", false);
""",
    """            TileClearLoadOp = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_TILE_CLEAR", false);
            MoltenVK.MoltenVkProfiler.Initialize(_device);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            RecordPresentCall();
""",
    """            RecordPresentCall();
            MoltenVK.MoltenVkProfiler.Tick();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            _loadingPhase = false;

            Logger.Notice.PrintMsg(
""",
    """            _loadingPhase = false;

            MoltenVK.MoltenVkProfiler.Report("loading, since start", delta: true);

            Logger.Notice.PrintMsg(
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                Gd.Api.CmdBeginRenderPass(CommandBuffer, in renderPassBeginInfo, SubpassContents.Inline);
                RenderPassActive = true;
            }
        }
""",
    """                Gd.Api.CmdBeginRenderPass(CommandBuffer, in renderPassBeginInfo, SubpassContents.Inline);
                RenderPassActive = true;
                MoltenVK.MoltenVkProfiler.RenderPassBegins++;
            }
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            RenderPassActive = true;
            _tileClearPasses++;
""",
    """            RenderPassActive = true;
            _tileClearPasses++;
            MoltenVK.MoltenVkProfiler.RenderPassBegins++;
"""
)
add_experimental_toggle(
    "MELONX_METAL_SHADER_PROFILER",
    "experimentalMetalShaderProfiler",
    "Metal Shader Profiler",
    "stopwatch",
    "Diagnostic: asks MoltenVK to time its shader work and writes it to the log when loading ends and every 30 seconds, split into SPIR-V to Metal conversion, Metal compile, cache loads and pipeline compile, plus render passes per frame. Small overhead. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/MoltenVK/MoltenVkProfiler.cs", "vkGetPerformanceStatisticsMVK(nint device, void* pPerf, nuint* pPerfSize)")

# Patch 87: Game Dynamic Resolution (MELONX_GAME_DYNAMIC_RES).
# Ryujinx divides the guest GPU timer by 256 so games never see slow frames. Games with their
# own dynamic resolution (Age of Calamity, Breath of the Wild docked) then stay at their top
# internal resolution even when the iPad cannot keep up. With the real timer they lower their
# own render resolution under load, which costs far less image quality than dropped frames.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Ryujinx.Common.ThermalGuard.Configure();
            AdaptiveResolution.Configure();
""",
    """            Ryujinx.Common.ThermalGuard.Configure();
            bool gameDynamicResolution = Environment.GetEnvironmentVariable("MELONX_GAME_DYNAMIC_RES") == "1";
            GraphicsConfig.FastGpuTime = !gameDynamicResolution;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: game dynamic resolution={gameDynamicResolution} (guest GPU timer {(gameDynamicResolution ? "real-time, so games can lower their own resolution under load" : "divided by 256")}).");
            AdaptiveResolution.Configure();
"""
)
add_experimental_toggle(
    "MELONX_GAME_DYNAMIC_RES",
    "experimentalGameDynamicRes",
    "Game Dynamic Resolution",
    "arrow.up.and.down.square",
    "Experimental: reports real GPU timing to the game, so games with built-in dynamic resolution, such as Age of Calamity, lower their own render resolution in heavy scenes instead of dropping frames. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "GraphicsConfig.FastGpuTime = !gameDynamicResolution;")

# Patch 88: Vertex Stride Normalization (MELONX_VERTEX_STRIDE_NORMALIZE).
# Vertex buffer strides are already dynamic state (VK_EXT_extended_dynamic_state), and MoltenVK
# ignores the pipeline's static stride when it is dynamic (MVKPipeline.mm, v1.4.0). They were
# still part of the pipeline key, so the same shader with a different vertex layout stride built
# a new pipeline. Strides are cleared from the key unless the Metal attribute-format fix-up in
# UpdateVertexAttributeDescriptions depends on them.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool TileClearLoadOp { get; private set; }
""",
    """        internal bool TileClearLoadOp { get; private set; }
        internal bool VertexStrideNormalize { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            MoltenVK.MoltenVkProfiler.Initialize(_device);
""",
    """            MoltenVK.MoltenVkProfiler.Initialize(_device);
            VertexStrideNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_VERTEX_STRIDE_NORMALIZE", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: vertex stride normalization={VertexStrideNormalize}{(VertexStrideNormalize ? " (dynamic vertex strides removed from pipeline keys when extended dynamic state is available)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """        public PipelineState Clone()
        {
""",
    """        /// <summary>
        /// Clears vertex binding strides from the key when they are dynamic state, keeping only
        /// those that change an attribute format in UpdateVertexAttributeDescriptions.
        /// </summary>
        public void NormalizeVertexStrides(VulkanRenderer gd)
        {
            if (!gd.Capabilities.SupportsExtendedDynamicState)
            {
                return;
            }

            Span<VertexInputAttributeDescription> attributes = Internal.VertexAttributeDescriptions.AsSpan();
            Span<VertexInputBindingDescription> bindings = Internal.VertexBindingDescriptions.AsSpan();
            int bindingCount = Math.Min(bindings.Length, (int)VertexBindingDescriptionsCount);
            int attributeCount = Math.Min(attributes.Length, (int)VertexAttributeDescriptionsCount);
            ulong keepMask = 0;

            for (int index = 0; index < attributeCount; index++)
            {
                VertexInputAttributeDescription attribute = attributes[index];
                int vbIndex = GetVertexBufferIndex(attribute.Binding);

                if (vbIndex >= 0 && vbIndex < bindingCount)
                {
                    uint stride = bindings[vbIndex].Stride;

                    if (stride != 0 && attribute.Offset + FormatTable.GetAttributeFormatSize(attribute.Format) > stride)
                    {
                        keepMask |= 1UL << vbIndex;
                    }
                }
            }

            for (int index = 0; index < bindingCount; index++)
            {
                if ((keepMask & (1UL << index)) == 0)
                {
                    bindings[index].Stride = 0;
                }
            }
        }

        public PipelineState Clone()
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineConverter.cs",
    """            if (gd.PipelineKeyNormalize)
            {
                pipeline.NormalizeRedundantState(gd);
            }

            return pipeline;
""",
    """            if (gd.PipelineKeyNormalize)
            {
                pipeline.NormalizeRedundantState(gd);
            }

            if (gd.VertexStrideNormalize)
            {
                pipeline.NormalizeVertexStrides(gd);
            }

            return pipeline;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                    normalized.NormalizeRedundantState(_gd);
                    key = normalized.Internal;
                }
""",
    """                    normalized.NormalizeRedundantState(_gd);
                    key = normalized.Internal;
                }

                if (_gd.VertexStrideNormalize)
                {
                    PipelineState normalized = default;
                    normalized.Internal = key;
                    normalized.NormalizeVertexStrides(_gd);
                    key = normalized.Internal;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                bool normalizeKey = Gd.PipelineKeyNormalize;
""",
    """                bool normalizeKey = Gd.PipelineKeyNormalize;
                bool normalizeStrides = Gd.VertexStrideNormalize;
                Array33<VertexInputBindingDescription> fullBindings = default;

                if (normalizeStrides)
                {
                    fullBindings = _newState.Internal.VertexBindingDescriptions;
                    _newState.NormalizeVertexStrides(Gd);
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                    _newState.Internal.Id6 = fullId6;
""",
    """                    _newState.Internal.Id6 = fullId6;

                    if (normalizeStrides)
                    {
                        _newState.Internal.VertexBindingDescriptions = fullBindings;
                    }
"""
)
add_experimental_toggle(
    "MELONX_VERTEX_STRIDE_NORMALIZE",
    "experimentalVertexStrideNormalize",
    "Vertex Stride Normalization",
    "arrow.left.and.right.square",
    "Experimental: vertex buffer strides are already set per draw, so pipelines no longer need a separate copy for each stride. The same shader drawn with different vertex layouts reuses one pipeline, which means fewer compiles. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineState.cs", "public void NormalizeVertexStrides(VulkanRenderer gd)")

# Patch 89: Dynamic Primitive Topology (MELONX_DYNAMIC_TOPOLOGY).
# Topology becomes VK_DYNAMIC_STATE_PRIMITIVE_TOPOLOGY and the pipeline key keeps only the
# topology class (points, lines, triangles, patches), so strip, list and fan draws of the same
# shader share one pipeline. Metal takes the primitive type per draw anyway; MoltenVK only uses
# the class at pipeline creation (MVKPipeline.mm, v1.4.0).
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool VertexStrideNormalize { get; private set; }
""",
    """        internal bool VertexStrideNormalize { get; private set; }
        internal bool DynamicTopology { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            VertexStrideNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_VERTEX_STRIDE_NORMALIZE", false);
""",
    """            VertexStrideNormalize = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_VERTEX_STRIDE_NORMALIZE", false);
            bool dynamicTopologyRequested = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_DYNAMIC_TOPOLOGY", false);
            DynamicTopology = dynamicTopologyRequested && ExtendedDynamicStateApi != null;
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: dynamic primitive topology={DynamicTopology}{(dynamicTopologyRequested && !DynamicTopology ? " (requested, but VK_EXT_extended_dynamic_state is unavailable)" : "")}{(DynamicTopology ? " (pipeline keys keep only the topology class)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """        private const int MaxDynamicStatesCount = 16;
""",
    """        private const int MaxDynamicStatesCount = 20;

        // Id6 bits 16-19 hold the primitive topology.
        public const ulong TopologyMask = 0xFUL << 16;

        /// <summary>
        /// Gets the topology used in the pipeline key when topology is dynamic: one per class.
        /// </summary>
        public static PrimitiveTopology GetTopologyClass(PrimitiveTopology topology)
        {
            return topology switch
            {
                PrimitiveTopology.LineList or
                PrimitiveTopology.LineStrip or
                PrimitiveTopology.LineListWithAdjacency or
                PrimitiveTopology.LineStripWithAdjacency => PrimitiveTopology.LineList,
                PrimitiveTopology.TriangleList or
                PrimitiveTopology.TriangleStrip or
                PrimitiveTopology.TriangleFan or
                PrimitiveTopology.TriangleListWithAdjacency or
                PrimitiveTopology.TriangleStripWithAdjacency => PrimitiveTopology.TriangleList,
                _ => topology,
            };
        }

        public void NormalizeTopologyClass()
        {
            Topology = GetTopologyClass(Topology);
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """                    dynamicStates[dynamicStatesCount++] = DynamicState.StencilOpExt;
                }
""",
    """                    dynamicStates[dynamicStatesCount++] = DynamicState.StencilOpExt;
                }

                if (gd.DynamicTopology)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.PrimitiveTopologyExt;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineConverter.cs",
    """            if (gd.VertexStrideNormalize)
            {
                pipeline.NormalizeVertexStrides(gd);
            }

            return pipeline;
""",
    """            if (gd.VertexStrideNormalize)
            {
                pipeline.NormalizeVertexStrides(gd);
            }

            if (gd.DynamicTopology)
            {
                pipeline.NormalizeTopologyClass();
            }

            return pipeline;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                    normalized.NormalizeVertexStrides(_gd);
                    key = normalized.Internal;
                }
""",
    """                    normalized.NormalizeVertexStrides(_gd);
                    key = normalized.Internal;
                }

                if (_gd.DynamicTopology)
                {
                    PipelineState normalized = default;
                    normalized.Internal = key;
                    normalized.NormalizeTopologyClass();
                    key = normalized.Internal;
                }
"""
)

# Dynamic state tracking and replay.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        private ulong _fixedFunctionBits;
""",
    """        private ulong _fixedFunctionBits;
        private PrimitiveTopology _topology;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            FixedFunction = 1 << 6,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop | FixedFunction,
""",
    """            FixedFunction = 1 << 6,
            Topology = 1 << 7,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop | FixedFunction | Topology,
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        public void SetFeedbackLoop(FeedbackLoopAspects aspects)
        {
""",
    """        public void SetTopology(PrimitiveTopology topology)
        {
            if (_topology == topology)
            {
                return;
            }

            _topology = topology;
            _dirty |= DirtyFlags.Topology;
        }

        public void SetFeedbackLoop(FeedbackLoopAspects aspects)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            if ((_dirty & DirtyFlags.FixedFunction) == DirtyFlags.FixedFunction && gd.DynamicFixedFunction)
            {
                RecordFixedFunction(gd.ExtendedDynamicStateApi, commandBuffer);
            }
""",
    """            if ((_dirty & DirtyFlags.FixedFunction) == DirtyFlags.FixedFunction && gd.DynamicFixedFunction)
            {
                RecordFixedFunction(gd.ExtendedDynamicStateApi, commandBuffer);
            }

            if ((_dirty & DirtyFlags.Topology) == DirtyFlags.Topology && gd.DynamicTopology)
            {
                gd.ExtendedDynamicStateApi.CmdSetPrimitiveTopology(commandBuffer, _topology);
            }
"""
)

# Draw path: the real topology goes to dynamic state; the key uses its class.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            if (Gd.DynamicFixedFunction)
            {
                DynamicState.SetFixedFunction(_newState.Internal.Id6);
            }
""",
    """            if (Gd.DynamicFixedFunction)
            {
                DynamicState.SetFixedFunction(_newState.Internal.Id6);
            }

            if (Gd.DynamicTopology)
            {
                DynamicState.SetTopology(_newState.HasTessellationControlShader ? Silk.NET.Vulkan.PrimitiveTopology.PatchList : _newState.Topology);
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                if (Gd.DynamicFixedFunction)
                {
                    _newState.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }
""",
    """                if (Gd.DynamicFixedFunction)
                {
                    _newState.Internal.Id6 &= ~PipelineState.DynamicFixedFunctionMask;
                }

                if (Gd.DynamicTopology)
                {
                    // Restored with the rest of Id6 below.
                    _newState.NormalizeTopologyClass();
                }
"""
)
add_experimental_toggle(
    "MELONX_DYNAMIC_TOPOLOGY",
    "experimentalDynamicTopology",
    "Dynamic Primitive Topology",
    "triangle",
    "Experimental: sets the primitive type (strips, lists, fans) per draw, so the same shader drawn as triangle strips and triangle lists shares one pipeline instead of two. Fewer pipelines to compile. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs", "gd.ExtendedDynamicStateApi.CmdSetPrimitiveTopology(commandBuffer, _topology);")

# Patch 90: Extended Dynamic State 2/3 (MELONX_DYNAMIC_STATE_EXTRA).
# Depth bias enable (VK_EXT_extended_dynamic_state2) and depth clamp enable
# (VK_EXT_extended_dynamic_state3) become per-draw state and leave the pipeline key. MoltenVK
# 1.4 supports both (MVKDevice.mm) as Metal encoder state. The extensions are only enabled at
# device creation when the toggle is on.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanInitialization.cs",
    """        internal static bool DisplayTimingEnabled { get; private set; }
""",
    """        internal static bool DisplayTimingEnabled { get; private set; }

        /// <summary>
        /// True when VK_EXT_extended_dynamic_state2 was enabled for dynamic depth bias enable.
        /// </summary>
        internal static bool DynamicState2Enabled { get; private set; }

        /// <summary>
        /// True when VK_EXT_extended_dynamic_state3 was enabled for dynamic depth clamp enable.
        /// </summary>
        internal static bool DynamicState3DepthClampEnabled { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanInitialization.cs",
    """            pExtendedFeatures = &featuresExtendedDynamicState;

            PhysicalDeviceVulkan11Features featuresVk11 = new()
""",
    """            pExtendedFeatures = &featuresExtendedDynamicState;

            bool dynamicStateExtraRequested = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_DYNAMIC_STATE_EXTRA", false);
            DynamicState2Enabled = dynamicStateExtraRequested && physicalDevice.IsDeviceExtensionPresent("VK_EXT_extended_dynamic_state2");
            DynamicState3DepthClampEnabled = dynamicStateExtraRequested && physicalDevice.IsDeviceExtensionPresent("VK_EXT_extended_dynamic_state3");

            PhysicalDeviceExtendedDynamicState2FeaturesEXT featuresExtendedDynamicState2;

            if (DynamicState2Enabled)
            {
                featuresExtendedDynamicState2 = new PhysicalDeviceExtendedDynamicState2FeaturesEXT
                {
                    SType = StructureType.PhysicalDeviceExtendedDynamicState2FeaturesExt,
                    PNext = pExtendedFeatures,
                    ExtendedDynamicState2 = true,
                };

                pExtendedFeatures = &featuresExtendedDynamicState2;
            }

            PhysicalDeviceExtendedDynamicState3FeaturesEXT featuresExtendedDynamicState3;

            if (DynamicState3DepthClampEnabled)
            {
                featuresExtendedDynamicState3 = new PhysicalDeviceExtendedDynamicState3FeaturesEXT
                {
                    SType = StructureType.PhysicalDeviceExtendedDynamicState3FeaturesExt,
                    PNext = pExtendedFeatures,
                    ExtendedDynamicState3DepthClampEnable = true,
                };

                pExtendedFeatures = &featuresExtendedDynamicState3;
            }

            PhysicalDeviceVulkan11Features featuresVk11 = new()
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanInitialization.cs",
    """            // Frame pacing (experimental) needs present times.
            DisplayTimingEnabled = false;
""",
    """            if (DynamicState2Enabled)
            {
                enabledExtensions = [.. enabledExtensions, "VK_EXT_extended_dynamic_state2"];
            }

            if (DynamicState3DepthClampEnabled)
            {
                enabledExtensions = [.. enabledExtensions, "VK_EXT_extended_dynamic_state3"];
            }

            Ryujinx.Common.Logging.Logger.Notice.Print(
                Ryujinx.Common.Logging.LogClass.Gpu,
                $"DIAGNOSTICS: extended dynamic state 2/3 requested={dynamicStateExtraRequested}, depth-bias-enable={DynamicState2Enabled}, depth-clamp-enable={DynamicState3DepthClampEnabled}.");

            // Frame pacing (experimental) needs present times.
            DisplayTimingEnabled = false;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool DynamicTopology { get; private set; }
""",
    """        internal bool DynamicTopology { get; private set; }
        internal ExtExtendedDynamicState2 ExtendedDynamicState2Api { get; private set; }
        internal ExtExtendedDynamicState3 ExtendedDynamicState3Api { get; private set; }
        internal bool DynamicDepthBiasEnable { get; private set; }
        internal bool DynamicDepthClampEnable { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            bool dynamicTopologyRequested = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_DYNAMIC_TOPOLOGY", false);
""",
    """            if (VulkanInitialization.DynamicState2Enabled &&
                Api.TryGetDeviceExtension(_instance.Instance, _device, out ExtExtendedDynamicState2 extendedDynamicState2Api))
            {
                ExtendedDynamicState2Api = extendedDynamicState2Api;
                DynamicDepthBiasEnable = true;
            }

            if (VulkanInitialization.DynamicState3DepthClampEnabled &&
                Api.TryGetDeviceExtension(_instance.Instance, _device, out ExtExtendedDynamicState3 extendedDynamicState3Api))
            {
                ExtendedDynamicState3Api = extendedDynamicState3Api;
                DynamicDepthClampEnable = true;
            }

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: dynamic depth bias enable={DynamicDepthBiasEnable}, dynamic depth clamp={DynamicDepthClampEnable}.");

            bool dynamicTopologyRequested = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_DYNAMIC_TOPOLOGY", false);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """        public void NormalizeTopologyClass()
        {
""",
    """        public const ulong DepthClampEnableBit = 1UL << 54;
        public const ulong DepthBiasEnableBit = 1UL << 57;

        /// <summary>
        /// Gets the Id6 bits of the extended dynamic state 2/3 fields that are dynamic on this device.
        /// </summary>
        public static ulong GetDynamicExtraMask(VulkanRenderer gd)
        {
            return (gd.DynamicDepthBiasEnable ? DepthBiasEnableBit : 0) | (gd.DynamicDepthClampEnable ? DepthClampEnableBit : 0);
        }

        public void NormalizeTopologyClass()
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineState.cs",
    """                if (gd.DynamicTopology)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.PrimitiveTopologyExt;
                }
""",
    """                if (gd.DynamicTopology)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.PrimitiveTopologyExt;
                }

                if (gd.DynamicDepthBiasEnable)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.DepthBiasEnableExt;
                }

                if (gd.DynamicDepthClampEnable)
                {
                    dynamicStates[dynamicStatesCount++] = DynamicState.DepthClampEnableExt;
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineConverter.cs",
    """            if (gd.DynamicTopology)
            {
                pipeline.NormalizeTopologyClass();
            }

            return pipeline;
""",
    """            if (gd.DynamicTopology)
            {
                pipeline.NormalizeTopologyClass();
            }

            pipeline.Internal.Id6 &= ~PipelineState.GetDynamicExtraMask(gd);

            return pipeline;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ShaderCollection.cs",
    """                    normalized.NormalizeTopologyClass();
                    key = normalized.Internal;
                }
""",
    """                    normalized.NormalizeTopologyClass();
                    key = normalized.Internal;
                }

                key.Id6 &= ~PipelineState.GetDynamicExtraMask(_gd);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        private PrimitiveTopology _topology;
""",
    """        private PrimitiveTopology _topology;
        private ulong _extraBits;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            Topology = 1 << 7,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop | FixedFunction | Topology,
""",
    """            Topology = 1 << 7,
            Extra = 1 << 8,
            All = Blend | DepthBias | Scissor | Stencil | Viewport | FeedbackLoop | FixedFunction | Topology | Extra,
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """        public void SetTopology(PrimitiveTopology topology)
        {
""",
    """        /// <summary>
        /// Takes the depth bias enable and depth clamp enable bits of a pipeline key (Id6).
        /// </summary>
        public void SetExtra(ulong id6)
        {
            ulong bits = id6 & (PipelineState.DepthBiasEnableBit | PipelineState.DepthClampEnableBit);

            if (_extraBits == bits)
            {
                return;
            }

            _extraBits = bits;
            _dirty |= DirtyFlags.Extra;
        }

        public void SetTopology(PrimitiveTopology topology)
        {
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs",
    """            if ((_dirty & DirtyFlags.Topology) == DirtyFlags.Topology && gd.DynamicTopology)
            {
                gd.ExtendedDynamicStateApi.CmdSetPrimitiveTopology(commandBuffer, _topology);
            }
""",
    """            if ((_dirty & DirtyFlags.Topology) == DirtyFlags.Topology && gd.DynamicTopology)
            {
                gd.ExtendedDynamicStateApi.CmdSetPrimitiveTopology(commandBuffer, _topology);
            }

            if ((_dirty & DirtyFlags.Extra) == DirtyFlags.Extra)
            {
                if (gd.DynamicDepthBiasEnable)
                {
                    gd.ExtendedDynamicState2Api.CmdSetDepthBiasEnable(commandBuffer, (_extraBits & PipelineState.DepthBiasEnableBit) != 0);
                }

                if (gd.DynamicDepthClampEnable)
                {
                    gd.ExtendedDynamicState3Api.CmdSetDepthClampEnable(commandBuffer, (_extraBits & PipelineState.DepthClampEnableBit) != 0);
                }
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            if (Gd.DynamicTopology)
            {
                DynamicState.SetTopology(""",
    """            if (Gd.DynamicDepthBiasEnable || Gd.DynamicDepthClampEnable)
            {
                DynamicState.SetExtra(_newState.Internal.Id6);
            }

            if (Gd.DynamicTopology)
            {
                DynamicState.SetTopology("""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """                if (Gd.DynamicTopology)
                {
                    // Restored with the rest of Id6 below.
                    _newState.NormalizeTopologyClass();
                }
""",
    """                if (Gd.DynamicTopology)
                {
                    // Restored with the rest of Id6 below.
                    _newState.NormalizeTopologyClass();
                }

                _newState.Internal.Id6 &= ~PipelineState.GetDynamicExtraMask(Gd);
"""
)
add_experimental_toggle(
    "MELONX_DYNAMIC_STATE_EXTRA",
    "experimentalDynamicStateExtra",
    "Extended Dynamic State 2/3",
    "slider.horizontal.3",
    "Experimental: also sets depth bias on/off and depth clamp per draw, using two more Vulkan extensions that MoltenVK supports, so shadow and decal passes reuse pipelines instead of compiling extra copies. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineDynamicState.cs", "gd.ExtendedDynamicState3Api.CmdSetDepthClampEnable(commandBuffer, (_extraBits & PipelineState.DepthClampEnableBit) != 0);")

# Patch 91: Pass-Preserving Flush (MELONX_TBDR_FLUSH).
# In fast-flush mode, Ryujinx submits command buffers every 1.5 ms of draws, which ends the
# current render pass mid-way. On a tile GPU every split stores all attachments to memory and
# loads them back. Draw-triggered flushes are deferred while a render pass is open (up to 8 ms),
# so they happen at the next pass boundary instead.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        internal bool DynamicDepthClampEnable { get; private set; }
""",
    """        internal bool DynamicDepthClampEnable { get; private set; }
        internal bool PassPreservingFlush { get; private set; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: dynamic depth bias enable={DynamicDepthBiasEnable}, dynamic depth clamp={DynamicDepthClampEnable}.");
""",
    """            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: dynamic depth bias enable={DynamicDepthBiasEnable}, dynamic depth clamp={DynamicDepthClampEnable}.");
            PassPreservingFlush = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_TBDR_FLUSH", false);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: pass-preserving flush={PassPreservingFlush}{(PassPreservingFlush ? " (draw flushes wait for the render pass to end, up to 8 ms)" : "")}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """            if (AutoFlush.ShouldFlushDraw(DrawCount))
            {
                Gd.FlushAllCommands();
            }
""",
    """            if (AutoFlush.ShouldFlushDraw(DrawCount))
            {
                if (ShouldDeferDrawFlush())
                {
                    _deferredDrawFlushes++;
                }
                else
                {
                    Gd.FlushAllCommands();
                }
            }
            else if (!RenderPassActive)
            {
                _drawFlushDeferStart = 0;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineBase.cs",
    """        private int GetColorAttachmentSlot(int bindIndex)
        {
""",
    """        private static readonly long _maxDrawFlushDefer = System.Diagnostics.Stopwatch.Frequency / 125; // 8 ms
        private long _drawFlushDeferStart;
        private long _deferredDrawFlushes;
        private long _forcedDrawFlushes;
        private long _boundaryDrawFlushes;
        private long _drawFlushReportTicks;

        /// <summary>
        /// Returns true when a draw-triggered flush should wait for the open render pass to end.
        /// </summary>
        private bool ShouldDeferDrawFlush()
        {
            if (!Gd.PassPreservingFlush)
            {
                return false;
            }

            long now = System.Diagnostics.Stopwatch.GetTimestamp();

            if (_drawFlushReportTicks == 0)
            {
                _drawFlushReportTicks = now;
            }
            else if (now - _drawFlushReportTicks >= 30 * System.Diagnostics.Stopwatch.Frequency)
            {
                Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: draw flushes over 30 s: {_boundaryDrawFlushes} at a pass boundary, {_forcedDrawFlushes} mid-pass after 8 ms, {_deferredDrawFlushes} deferred draw checks.");
                _boundaryDrawFlushes = 0;
                _forcedDrawFlushes = 0;
                _deferredDrawFlushes = 0;
                _drawFlushReportTicks = now;
            }

            if (!RenderPassActive)
            {
                _drawFlushDeferStart = 0;
                _boundaryDrawFlushes++;
                return false;
            }

            if (_drawFlushDeferStart == 0)
            {
                _drawFlushDeferStart = now;
            }

            if (now - _drawFlushDeferStart < _maxDrawFlushDefer)
            {
                return true;
            }

            _drawFlushDeferStart = 0;
            _forcedDrawFlushes++;
            return false;
        }

        private int GetColorAttachmentSlot(int bindIndex)
        {
"""
)
add_experimental_toggle(
    "MELONX_TBDR_FLUSH",
    "experimentalTbdrFlush",
    "Pass-Preserving Flush",
    "rectangle.split.2x1",
    "Experimental: when the emulator sends GPU work early to cut waiting, it now waits for the current render pass to finish (at most 8 ms) instead of splitting it. On the iPad GPU each split writes every screen buffer out to memory and reads it back. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineBase.cs", "private bool ShouldDeferDrawFlush()")


# Patch 93: Console Home (toggle "Console Home", default off).
# A console-style home screen for the iPad and for the TV (external display): a top bar with
# the player badge, clock, battery and connected controller; a row of large game tiles with the
# selected title above it and an animated highlight; a row of round system buttons (All Games,
# Library, Settings); and button hints along the bottom. The layout, colours and moving light
# background are original (drawn in code, no bundled or third-party art). Controller input uses
# MeloNX's .menuNavigation (D-pad, left stick, bumpers, A, B); touch works on the iPad (tap a
# tile to select it, tap again to start). On the iPad the home screen covers the tab view; Library
# and Settings step it aside and switch to that tab, and a floating Home button brings it back
# (a sheet could not show the iPad's two-column Settings). On the TV the Settings button opens
# Settings on the iPad.
# While a TV is connected only the TV copy takes controller input. With the toggle off neither
# copy is created, so the library, tab bar and AirPlay views behave exactly as before. Sound
# hooks (sound/ambience) are empty here; patch 94 fills them in behind its own toggle.
(ROOT / "src/MeloNX/MeloNX/UI/Main/Console").mkdir(parents=True, exist_ok=True)
(ROOT / "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift").write_text(r"""//
//  ConsoleHomeView.swift
//  MeloNX
//
//  Console-style home screen (experimental "Console Home" setting). Original layout and
//  artwork, drawn in code.
//

import SwiftUI
import UIKit
import Combine

enum ConsoleCue {
    case move, select, back, launch, denied
}

/// Shared by the iPad and TV copies: Settings and Library step the iPad console aside and open
/// the regular tab, and a Home button brings it back.
final class ConsoleHomeBridge: ObservableObject {
    static let shared = ConsoleHomeBridge()

    /// While true the iPad shows the regular tab view with a floating Home button.
    @Published var iPadConsoleHidden = false

    /// The tab the iPad should switch to once the console steps aside.
    @Published var requestedTab: Tab?

    func open(_ tab: Tab) {
        requestedTab = tab
        iPadConsoleHidden = true
    }
}

enum ConsolePalette {
    static let backgroundTop = Color(red: 0.075, green: 0.085, blue: 0.13)
    static let backgroundBottom = Color(red: 0.02, green: 0.022, blue: 0.04)
    static let highlight = Color(red: 0.32, green: 0.86, blue: 0.96)
    static let warm = Color(red: 0.98, green: 0.47, blue: 0.36)
    static let violet = Color(red: 0.55, green: 0.42, blue: 0.98)
    static let green = Color(red: 0.52, green: 0.84, blue: 0.46)
}

private enum ConsoleClock {
    static let formatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .none
        formatter.timeStyle = .short
        return formatter
    }()
}

/// Shown over the tab view on the iPad when the "Console Home" setting is on. Settings and Library
/// switch the tab view underneath and hide the console; the floating Home button shows it again.
struct ConsoleHomeHost: View {
    @Binding var selectedTab: Tab
    @ObservedObject private var settings = NativeSettingsManager.shared
    @ObservedObject private var bridge = ConsoleHomeBridge.shared

    init(selectedTab: Binding<Tab>) {
        _selectedTab = selectedTab
    }

    var body: some View {
        Group {
            if (settings.experimentalConsoleHome(false).value as Bool) {
                if bridge.iPadConsoleHidden {
                    VStack {
                        Spacer()

                        HStack {
                            Spacer()

                            Button {
                                bridge.iPadConsoleHidden = false
                            } label: {
                                Label("Home", systemImage: "house.fill")
                                    .font(.headline)
                                    .foregroundColor(.white)
                                    .padding(.horizontal, 18)
                                    .padding(.vertical, 12)
                                    .background(Capsule().fill(ConsolePalette.highlight.opacity(0.92)))
                                    .shadow(color: Color.black.opacity(0.3), radius: 8, x: 0, y: 3)
                            }
                            .buttonStyle(.plain)
                            .padding(.trailing, 24)
                            .padding(.bottom, 90)
                        }
                    }
                } else {
                    ConsoleHomeView(isExternal: false)
                }
            }
        }
        .onReceive(bridge.$requestedTab) { tab in
            guard let tab else { return }

            selectedTab = tab
            bridge.requestedTab = nil
        }
    }
}

private enum ConsoleFocus {
    case games, buttons
}

private enum ConsoleAction {
    case allGames, library, settings
}

private struct ConsoleSystemButton {
    let title: String
    let symbol: String
    let tint: Color
    let action: ConsoleAction
}

struct ConsoleHomeView: View {
    let isExternal: Bool

    @EnvironmentObject var ryujinxController: RyujinxController
    @ObservedObject private var controllerManager = ControllerManager.shared

    @State private var focus: ConsoleFocus = .games
    @State private var gameIndex: Int = 0
    @State private var buttonIndex: Int = 0
    @State private var gridIndex: Int = 0
    @State private var showingGrid = false
    @State private var launching = false
    @State private var navigationReady = false
    @State private var displayConnected = false
    @State private var toast: String?
    @State private var now = Date()
    @State private var batteryLevel: Float = -1
    @State private var charging = false

    private let ticker = Timer.publish(every: 1, on: .main, in: .common).autoconnect()

    init(isExternal: Bool) {
        self.isExternal = isExternal
    }

    var body: some View {
        GeometryReader { proxy in
            let size = proxy.size
            let scale = uiScale(size)

            ZStack {
                VStack(spacing: 0) {
                    topBar(size: size, scale: scale)

                    if showingGrid {
                        gridView(size: size, scale: scale)
                    } else {
                        Spacer(minLength: 0)

                        carousel(size: size, scale: scale)

                        Spacer(minLength: 0)

                        systemButtons(scale: scale)
                    }

                    footer(size: size, scale: scale)
                }

                if let toast {
                    VStack {
                        Spacer()

                        Text(toast)
                            .font(.system(size: 16 * scale, weight: .semibold, design: .rounded))
                            .foregroundColor(.white)
                            .padding(.horizontal, 22 * scale)
                            .padding(.vertical, 12 * scale)
                            .background(Capsule().fill(Color.black.opacity(0.75)))
                            .padding(.bottom, 90 * scale)
                    }
                    .transition(.opacity)
                    .allowsHitTesting(false)
                }
            }
        }
        .background(ConsoleAmbientBackground())
        .overlay(
            Color.black
                .opacity(launching ? 1 : 0)
                .animation(.easeIn(duration: 0.4), value: launching)
                .ignoresSafeArea()
                .allowsHitTesting(false)
        )
        .menuNavigation(isActive: navigationActive) { event in
            navigate(event)
        }
        .onReceive(ticker) { _ in
            refreshStatus()
        }
        .onAppear {
            UIDevice.current.isBatteryMonitoringEnabled = true
            refreshStatus()
            ambience(true)
            NSLog("%@", "DIAGNOSTICS: console home shown on \(isExternal ? "TV" : "iPad"), \(ryujinxController.games.count) games.")

            // Register for controller input after the library underneath, so this view gets it.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) {
                navigationReady = true
            }
        }
        .onDisappear {
            navigationReady = false
            ambience(false)
        }
    }

    // MARK: Layout

    private func uiScale(_ size: CGSize) -> CGFloat {
        max(0.8, min(1.8, min(size.width, size.height) / 720))
    }

    private func sidePadding(_ size: CGSize) -> CGFloat {
        max(24, size.width * 0.06)
    }

    private var hasController: Bool {
        controllerManager.allControllers.contains { $0 is NativeController }
    }

    private var showHints: Bool {
        isExternal || hasController
    }

    private var navigationActive: Bool {
        navigationReady && !launching && (isExternal || !displayConnected)
    }

    private var clampedGameIndex: Int {
        max(0, min(gameIndex, ryujinxController.games.count - 1))
    }

    private var clampedGridIndex: Int {
        max(0, min(gridIndex, ryujinxController.games.count - 1))
    }

    private var systemButtonList: [ConsoleSystemButton] {
        var list = [ConsoleSystemButton(title: "All Games", symbol: "square.grid.3x3.fill", tint: ConsolePalette.highlight, action: .allGames)]

        if !isExternal {
            list.append(ConsoleSystemButton(title: "Library", symbol: "folder.fill", tint: ConsolePalette.green, action: .library))
        }

        list.append(ConsoleSystemButton(title: "Settings", symbol: "gearshape.fill", tint: Color.white, action: .settings))

        return list
    }

    private var clampedButtonIndex: Int {
        max(0, min(buttonIndex, systemButtonList.count - 1))
    }

    private func topBar(size: CGSize, scale: CGFloat) -> some View {
        HStack(spacing: 14 * scale) {
            ZStack {
                Circle()
                    .fill(LinearGradient(colors: [ConsolePalette.highlight, ConsolePalette.violet], startPoint: .topLeading, endPoint: .bottomTrailing))

                Image(systemName: "person.fill")
                    .font(.system(size: 20 * scale, weight: .bold))
                    .foregroundColor(.white)
            }
            .frame(width: 44 * scale, height: 44 * scale)

            Text("MeloNX")
                .font(.system(size: 18 * scale, weight: .semibold, design: .rounded))
                .foregroundColor(.white.opacity(0.85))

            Spacer(minLength: 0)

            if hasController {
                Image(systemName: "gamecontroller.fill")
                    .font(.system(size: 18 * scale, weight: .semibold))
                    .foregroundColor(.white.opacity(0.8))
            }

            if isExternal || displayConnected {
                Image(systemName: "tv")
                    .font(.system(size: 18 * scale, weight: .semibold))
                    .foregroundColor(.white.opacity(0.8))
            }

            Text(ConsoleClock.formatter.string(from: now))
                .font(.system(size: 18 * scale, weight: .semibold, design: .rounded))
                .monospacedDigit()
                .foregroundColor(.white)

            if batteryLevel >= 0 {
                HStack(spacing: 4 * scale) {
                    Text("\(Int((batteryLevel * 100).rounded()))%")
                        .font(.system(size: 15 * scale, weight: .medium, design: .rounded))
                        .foregroundColor(.white.opacity(0.85))

                    Image(systemName: batterySymbol)
                        .font(.system(size: 18 * scale, weight: .regular))
                        .foregroundColor(batteryLevel < 0.2 && !charging ? ConsolePalette.warm : .white.opacity(0.85))
                }
            }
        }
        .padding(.horizontal, sidePadding(size))
        .padding(.top, 18 * scale)
        .padding(.bottom, 8 * scale)
    }

    private var batterySymbol: String {
        if charging {
            return "battery.100.bolt"
        }

        switch batteryLevel {
        case 0.88...:
            return "battery.100"
        case 0.62..<0.88:
            return "battery.75"
        case 0.37..<0.62:
            return "battery.50"
        case 0.12..<0.37:
            return "battery.25"
        default:
            return "battery.0"
        }
    }

    private func carousel(size: CGSize, scale: CGFloat) -> some View {
        let games = ryujinxController.games
        let portrait = size.width < size.height
        let tile = min(size.height * (portrait ? 0.24 : 0.34), size.width * (portrait ? 0.42 : 0.24))
        let selected = clampedGameIndex
        let title = games.isEmpty ? (isExternal ? "No games yet" : "No games yet. Add some from Library.") : games[selected].titleName

        return VStack(alignment: .leading, spacing: tile * 0.06) {
            Text(title)
                .font(.system(size: max(20, tile * 0.12), weight: .semibold, design: .rounded))
                .foregroundColor(.white.opacity(focus == .games ? 1 : 0.55))
                .lineLimit(1)
                .padding(.leading, sidePadding(size))
                .padding(.trailing, sidePadding(size))
                .animation(.easeOut(duration: 0.15), value: selected)

            ScrollViewReader { scroll in
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: tile * 0.1) {
                        ForEach(Array(games.enumerated()), id: \.offset) { offset, game in
                            ConsoleGameTile(
                                game: game,
                                size: tile,
                                isSelected: offset == selected,
                                isFocused: focus == .games,
                                isLaunching: launching && offset == selected
                            )
                            .id(offset)
                            .onTapGesture {
                                tapGame(offset)
                            }
                        }
                    }
                    .padding(.horizontal, sidePadding(size))
                    .padding(.vertical, tile * 0.12)
                }
                .onChange(of: gameIndex) { value in
                    withAnimation(.easeOut(duration: 0.22)) {
                        scroll.scrollTo(value, anchor: .center)
                    }
                }
            }
            .frame(height: tile * 1.3)
        }
    }

    private func systemButtons(scale: CGFloat) -> some View {
        let buttons = systemButtonList
        let selectedButton = clampedButtonIndex

        return HStack(spacing: 30 * scale) {
            ForEach(Array(buttons.enumerated()), id: \.offset) { offset, button in
                let selected = focus == .buttons && offset == selectedButton

                VStack(spacing: 8 * scale) {
                    ZStack {
                        Circle()
                            .fill(Color.white.opacity(selected ? 0.22 : 0.1))

                        Circle()
                            .stroke(ConsolePalette.highlight, lineWidth: 3 * scale)
                            .padding(-5 * scale)
                            .opacity(selected ? 1 : 0)

                        Image(systemName: button.symbol)
                            .font(.system(size: 24 * scale, weight: .semibold))
                            .foregroundColor(button.tint)
                    }
                    .frame(width: 64 * scale, height: 64 * scale)
                    .scaleEffect(selected ? 1.1 : 1)

                    Text(button.title)
                        .font(.system(size: 13 * scale, weight: .medium, design: .rounded))
                        .foregroundColor(.white.opacity(selected ? 1 : 0.6))
                }
                .contentShape(Rectangle())
                .onTapGesture {
                    focus = .buttons
                    buttonIndex = offset
                    activate(button.action)
                }
                .animation(.spring(response: 0.25, dampingFraction: 0.75), value: selected)
            }
        }
        .padding(.bottom, 20 * scale)
    }

    private func gridColumns(_ size: CGSize) -> Int {
        if isExternal {
            return 6
        }

        return size.width < size.height ? 3 : 5
    }

    private func gridView(size: CGSize, scale: CGFloat) -> some View {
        let games = ryujinxController.games
        let columns = gridColumns(size)
        let side = sidePadding(size)
        let spacing = 22 * scale
        let tile = max(60, (size.width - side * 2 - spacing * CGFloat(columns - 1)) / CGFloat(columns))
        let selected = clampedGridIndex

        return VStack(alignment: .leading, spacing: 10 * scale) {
            HStack(spacing: 12 * scale) {
                Button {
                    closeGrid()
                } label: {
                    Image(systemName: "chevron.left")
                        .font(.system(size: 20 * scale, weight: .bold))
                        .foregroundColor(.white)
                        .frame(width: 40 * scale, height: 40 * scale)
                        .background(Circle().fill(Color.white.opacity(0.12)))
                }
                .buttonStyle(.plain)

                Text("All Games")
                    .font(.system(size: 24 * scale, weight: .bold, design: .rounded))
                    .foregroundColor(.white)

                Spacer(minLength: 0)

                Text("\(games.count) titles")
                    .font(.system(size: 15 * scale, weight: .medium, design: .rounded))
                    .foregroundColor(.white.opacity(0.6))
            }
            .padding(.horizontal, side)

            ScrollViewReader { scroll in
                ScrollView(.vertical, showsIndicators: false) {
                    LazyVGrid(columns: Array(repeating: GridItem(.fixed(tile), spacing: spacing), count: columns), spacing: spacing * 1.2) {
                        ForEach(Array(games.enumerated()), id: \.offset) { offset, game in
                            VStack(spacing: 8 * scale) {
                                ConsoleGameTile(
                                    game: game,
                                    size: tile,
                                    isSelected: offset == selected,
                                    isFocused: true,
                                    isLaunching: launching && offset == selected
                                )

                                Text(game.titleName)
                                    .font(.system(size: 13 * scale, weight: .medium, design: .rounded))
                                    .foregroundColor(.white.opacity(offset == selected ? 1 : 0.6))
                                    .lineLimit(1)
                                    .frame(width: tile)
                            }
                            .id(offset)
                            .onTapGesture {
                                tapGrid(offset)
                            }
                        }
                    }
                    .padding(.horizontal, side)
                    .padding(.vertical, 16 * scale)
                }
                .onChange(of: gridIndex) { value in
                    withAnimation(.easeOut(duration: 0.2)) {
                        scroll.scrollTo(value, anchor: .center)
                    }
                }
            }
        }
        .transition(.opacity)
    }

    private func footer(size: CGSize, scale: CGFloat) -> some View {
        VStack(spacing: 0) {
            Rectangle()
                .fill(Color.white.opacity(0.12))
                .frame(height: 1)

            HStack(spacing: 22 * scale) {
                Image(systemName: isExternal ? "tv" : "ipad.landscape")
                    .font(.system(size: 15 * scale, weight: .medium))
                    .foregroundColor(.white.opacity(0.45))

                Spacer(minLength: 0)

                if showHints {
                    hint("✚", "Choose", scale: scale)

                    if showingGrid {
                        hint("B", "Home", scale: scale)
                    }

                    hint("A", focus == .buttons && !showingGrid ? "Open" : "Start", scale: scale)
                }
            }
            .padding(.horizontal, sidePadding(size))
            .padding(.vertical, 14 * scale)
        }
    }

    private func hint(_ glyph: String, _ label: String, scale: CGFloat) -> some View {
        HStack(spacing: 7 * scale) {
            Text(glyph)
                .font(.system(size: 12 * scale, weight: .heavy, design: .rounded))
                .foregroundColor(.black)
                .frame(width: 24 * scale, height: 24 * scale)
                .background(Circle().fill(Color.white.opacity(0.92)))

            Text(label)
                .font(.system(size: 14 * scale, weight: .medium, design: .rounded))
                .foregroundColor(.white.opacity(0.8))
        }
    }

    // MARK: Input

    private func navigate(_ event: MenuNavigation) {
        guard !launching else { return }

        let count = ryujinxController.games.count

        if showingGrid {
            navigateGrid(event, count: count)
            return
        }

        switch focus {
        case .games:
            switch event {
            case .left:
                moveGame(by: -1, count: count)
            case .right:
                moveGame(by: 1, count: count)
            case .down:
                focus = .buttons
                sound(.move)
            case .up, .cancel:
                break
            case .confirm:
                if count > 0 {
                    launch(at: clampedGameIndex)
                } else {
                    sound(.denied)
                }
            }
        case .buttons:
            let buttons = systemButtonList

            switch event {
            case .left:
                if clampedButtonIndex > 0 {
                    buttonIndex = clampedButtonIndex - 1
                    sound(.move)
                }
            case .right:
                if clampedButtonIndex < buttons.count - 1 {
                    buttonIndex = clampedButtonIndex + 1
                    sound(.move)
                }
            case .up, .cancel:
                focus = .games
                sound(event == .cancel ? .back : .move)
            case .down:
                break
            case .confirm:
                activate(buttons[clampedButtonIndex].action)
            }
        }
    }

    private func navigateGrid(_ event: MenuNavigation, count: Int) {
        let columns = max(1, gridColumns(UIScreen.main.bounds.size))
        let current = clampedGridIndex

        switch event {
        case .left:
            moveGrid(to: current - 1, count: count)
        case .right:
            moveGrid(to: current + 1, count: count)
        case .up:
            moveGrid(to: current - columns, count: count)
        case .down:
            moveGrid(to: current + columns, count: count)
        case .cancel:
            closeGrid()
        case .confirm:
            if count > 0 {
                launch(at: current)
            } else {
                sound(.denied)
            }
        }
    }

    private func moveGame(by delta: Int, count: Int) {
        guard count > 0 else { return }

        let target = max(0, min(count - 1, clampedGameIndex + delta))

        if target != clampedGameIndex {
            gameIndex = target
            sound(.move)
        }
    }

    private func moveGrid(to target: Int, count: Int) {
        guard count > 0, target >= 0, target < count, target != clampedGridIndex else { return }

        gridIndex = target
        sound(.move)
    }

    private func tapGame(_ offset: Int) {
        guard !launching else { return }

        if focus == .games && offset == clampedGameIndex {
            launch(at: offset)
        } else {
            focus = .games
            gameIndex = offset
            sound(.move)
        }
    }

    private func tapGrid(_ offset: Int) {
        guard !launching else { return }

        if offset == clampedGridIndex {
            launch(at: offset)
        } else {
            gridIndex = offset
            sound(.move)
        }
    }

    private func activate(_ action: ConsoleAction) {
        sound(.select)

        switch action {
        case .allGames:
            gridIndex = clampedGameIndex
            withAnimation(.easeOut(duration: 0.2)) {
                showingGrid = true
            }
        case .library:
            ConsoleHomeBridge.shared.open(.games)
        case .settings:
            ConsoleHomeBridge.shared.open(.settings)

            if isExternal {
                showToast("Settings opened on the iPad screen")
            }
        }
    }

    private func closeGrid() {
        gameIndex = clampedGridIndex
        focus = .games
        sound(.back)
        withAnimation(.easeOut(duration: 0.2)) {
            showingGrid = false
        }
    }

    private func launch(at index: Int) {
        let games = ryujinxController.games

        guard !launching, index >= 0, index < games.count else { return }

        let game = games[index]

        launching = true
        sound(.launch)

        DispatchQueue.main.asyncAfter(deadline: .now() + 0.45) {
            ambience(false)
            ryujinxController.startGame(game)

            // If the game did not start (one is already running), give the screen back.
            DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                launching = false
            }
        }
    }

    private func showToast(_ message: String) {
        withAnimation(.easeOut(duration: 0.2)) {
            toast = message
        }

        DispatchQueue.main.asyncAfter(deadline: .now() + 2.2) {
            if toast == message {
                withAnimation(.easeOut(duration: 0.3)) {
                    toast = nil
                }
            }
        }
    }

    private func refreshStatus() {
        now = Date()
        displayConnected = Air.shared.connected
        batteryLevel = UIDevice.current.batteryLevel

        let state = UIDevice.current.batteryState
        charging = state == .charging || state == .full
    }

    // MARK: Sound hooks (patch 94)

    private func sound(_ cue: ConsoleCue) {
    }

    private func ambience(_ on: Bool) {
    }
}

private struct ConsoleGameTile: View {
    let game: GameInfo
    let size: CGFloat
    let isSelected: Bool
    let isFocused: Bool
    let isLaunching: Bool

    @State private var pulse = false

    var body: some View {
        let corner = size * 0.07
        let ring = max(3, size * 0.022)

        ZStack {
            RoundedRectangle(cornerRadius: corner, style: .continuous)
                .fill(Color.white.opacity(0.07))

            if let icon = game.icon {
                Image(uiImage: icon)
                    .resizable()
                    .aspectRatio(contentMode: .fill)
            } else {
                Image(systemName: "gamecontroller.fill")
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .padding(size * 0.28)
                    .foregroundColor(.white.opacity(0.5))
            }
        }
        .frame(width: size, height: size)
        .clipShape(RoundedRectangle(cornerRadius: corner, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: corner + ring * 2, style: .continuous)
                .stroke(ConsolePalette.highlight.opacity(pulse ? 1 : 0.5), lineWidth: ring)
                .padding(-ring * 2)
                .opacity(isSelected && isFocused ? 1 : 0)
        )
        .shadow(color: Color.black.opacity(isSelected ? 0.55 : 0.25), radius: isSelected ? size * 0.08 : size * 0.03, x: 0, y: size * 0.03)
        .scaleEffect(isLaunching ? 1.16 : (isSelected ? 1.07 : 0.93))
        .opacity(isSelected ? 1 : 0.8)
        .animation(.spring(response: 0.28, dampingFraction: 0.78), value: isSelected)
        .animation(.easeIn(duration: 0.4), value: isLaunching)
        .onAppear {
            withAnimation(.easeInOut(duration: 0.9).repeatForever(autoreverses: true)) {
                pulse = true
            }
        }
    }
}

/// Slowly drifting coloured light over a dark gradient, drawn at up to 30 fps while visible.
private struct ConsoleAmbientBackground: View {
    private struct Glow {
        let speed: Double
        let radius: CGFloat
        let strength: Double
        let color: Color
    }

    private let glows: [Glow] = [
        Glow(speed: 0.045, radius: 0.55, strength: 0.22, color: ConsolePalette.highlight),
        Glow(speed: 0.032, radius: 0.48, strength: 0.18, color: ConsolePalette.violet),
        Glow(speed: 0.027, radius: 0.40, strength: 0.10, color: ConsolePalette.warm),
    ]

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0, paused: false)) { timeline in
            Canvas { context, size in
                let time = timeline.date.timeIntervalSinceReferenceDate
                let bounds = CGRect(origin: .zero, size: size)
                let background = Gradient(colors: [ConsolePalette.backgroundTop, ConsolePalette.backgroundBottom])

                context.fill(Path(bounds), with: .linearGradient(background, startPoint: .zero, endPoint: CGPoint(x: 0, y: size.height)))

                for (index, glow) in glows.enumerated() {
                    let phase = time * glow.speed * 2 * Double.pi + Double(index) * 1.9
                    let x = size.width * CGFloat(0.5 + 0.38 * sin(phase))
                    let y = size.height * CGFloat(0.5 + 0.3 * cos(phase * 0.8))
                    let radius = max(size.width, size.height) * glow.radius
                    let rect = CGRect(x: x - radius, y: y - radius, width: radius * 2, height: radius * 2)
                    let shade = Gradient(colors: [glow.color.opacity(glow.strength), glow.color.opacity(0)])

                    context.fill(Path(ellipseIn: rect), with: .radialGradient(shade, center: CGPoint(x: x, y: y), startRadius: 0, endRadius: radius))
                }
            }
        }
        .ignoresSafeArea()
    }
}
""", encoding="utf-8")
replace_once(
    "src/MeloNX/MeloNX/UI/Main/ContentView.swift",
    """            case .stopped:
                tabView
            case .started(game: let game, state: let state):""",
    """            case .stopped:
                tabView
                    .overlay { ConsoleHomeHost(selectedTab: $selectedTab) }
            case .started(game: let game, state: let state):"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    """            if (nativeSettingsManager.tvLibraryMode(false).value as Bool) {
                TVLibraryView()""",
    """            if (nativeSettingsManager.experimentalConsoleHome(false).value as Bool) {
                ConsoleHomeView(isExternal: true)
            } else if (nativeSettingsManager.tvLibraryMode(false).value as Bool) {
                TVLibraryView()"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: TV library sounds \\((nativeSettingsManager.tvLibrarySounds(false).value as Bool) ? "on" : "off").")
""",
    """        NSLog("%@", "DIAGNOSTICS: TV library sounds \\((nativeSettingsManager.tvLibrarySounds(false).value as Bool) ? "on" : "off").")
        NSLog("%@", "DIAGNOSTICS: console home \\((nativeSettingsManager.experimentalConsoleHome(false).value as Bool) ? "on" : "off").")
"""
)
add_experimental_toggle(
    "MELONX_CONSOLE_HOME",
    "experimentalConsoleHome",
    "Console Home",
    "square.grid.2x2",
    "Replaces the library with a console-style home screen on the iPad and on the TV: a row of large game tiles, round system buttons, a clock, battery and controller status, and button hints. Use the D-pad or left stick, bumpers, A and B, or touch on the iPad. Settings and Library open from the home screen. Original design. Takes effect immediately.",
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", "struct ConsoleHomeView: View")
assert_contains("src/MeloNX/MeloNX/UI/Main/ContentView.swift", ".overlay { ConsoleHomeHost(selectedTab: $selectedTab) }")
assert_contains("src/MeloNX/MeloNX/UI/Main/AirplayView.swift", "ConsoleHomeView(isExternal: true)")
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "DIAGNOSTICS: console home")


# Patch 94: Console Home Sounds (toggle "Console Home Sounds", default off).
# Fills in patch 93's sound hooks. Every sound is synthesised in code (no bundled or third-party
# audio): a soft tick when the selection moves, a rising two-note chime to open, a falling one to
# go back, a four-note arpeggio when a game starts, a low bump when there is nothing to do, and a
# quiet ambient pad (a slow, airy chord) while the home screen is showing. The pad is rendered
# once in the background as a 16 s loop whose partials all complete whole cycles, so it repeats
# without a seam; it fades in and out and the audio engine stops when no home screen is showing
# and before a game starts. One shared engine serves the iPad and TV copies. Sounds play through
# the current audio route, so over HDMI they come from the TV.
(ROOT / "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeAudio.swift").write_text(r"""//
//  ConsoleHomeAudio.swift
//  MeloNX
//
//  Original synthesised sounds for the console home screen (experimental "Console Home Sounds").
//

import Foundation
import AVFoundation

final class ConsoleHomeAudio {
    static let shared = ConsoleHomeAudio()

    private let engine = AVAudioEngine()
    private let effects = AVAudioPlayerNode()
    private let pad = AVAudioPlayerNode()
    private let format = AVAudioFormat(standardFormatWithSampleRate: 48_000, channels: 1)
    private var configured = false
    private var cueBuffers: [ConsoleCue: AVAudioPCMBuffer] = [:]
    private var padBuffer: AVAudioPCMBuffer?
    private var padRendering = false
    private var ambienceHolders = 0
    private var fadeGeneration = 0
    private var lastEnabled = false

    private init() {}

    var enabled: Bool {
        let value: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalConsoleHomeSounds", default: false).value
        return value
    }

    func play(_ cue: ConsoleCue) {
        guard enabled, ensureRunning() else { return }

        let buffer: AVAudioPCMBuffer?

        if let cached = cueBuffers[cue] {
            buffer = cached
        } else {
            buffer = makeBuffer(ConsoleHomeAudio.renderCue(cue))
            cueBuffers[cue] = buffer
        }

        guard let buffer else { return }

        effects.scheduleBuffer(buffer, at: nil, options: .interrupts, completionHandler: nil)

        if !effects.isPlaying {
            effects.play()
        }
    }

    /// Called every second by the home screen so turning the setting off stops the pad at once.
    func refresh() {
        let now = enabled

        guard now != lastEnabled else { return }

        lastEnabled = now
        updateAmbience()
    }

    func setAmbience(_ on: Bool) {
        ambienceHolders = on ? ambienceHolders + 1 : max(0, ambienceHolders - 1)
        updateAmbience()
    }

    private func updateAmbience() {
        lastEnabled = enabled

        guard ambienceHolders > 0 && enabled else {
            fade(to: 0) { [weak self] in
                guard let self, self.ambienceHolders == 0 || !self.enabled else { return }

                self.pad.stop()
                self.effects.stop()

                if self.engine.isRunning {
                    self.engine.stop()
                }
            }
            return
        }

        guard let padBuffer else {
            renderPad()
            return
        }

        guard ensureRunning() else { return }

        if !pad.isPlaying {
            pad.volume = 0
            pad.scheduleBuffer(padBuffer, at: nil, options: .loops, completionHandler: nil)
            pad.play()
        }

        fade(to: 0.6, completion: nil)
    }

    private func renderPad() {
        guard !padRendering else { return }

        padRendering = true

        DispatchQueue.global(qos: .utility).async {
            let samples = ConsoleHomeAudio.renderPadSamples()

            DispatchQueue.main.async {
                let audio = ConsoleHomeAudio.shared

                audio.padBuffer = audio.makeBuffer(samples)
                audio.padRendering = false
                audio.updateAmbience()
            }
        }
    }

    private func ensureRunning() -> Bool {
        guard let format else { return false }

        if !configured {
            engine.attach(effects)
            engine.attach(pad)
            engine.connect(effects, to: engine.mainMixerNode, format: format)
            engine.connect(pad, to: engine.mainMixerNode, format: format)
            configured = true
        }

        if !engine.isRunning {
            do {
                engine.prepare()
                try engine.start()
            } catch {
                NSLog("%@", "DIAGNOSTICS: console home sounds could not start: \(error.localizedDescription)")
                return false
            }
        }

        return true
    }

    private func fade(to target: Float, completion: (() -> Void)?) {
        fadeGeneration += 1

        let generation = fadeGeneration
        let start = pad.volume
        let steps = 20

        for step in 1...steps {
            DispatchQueue.main.asyncAfter(deadline: .now() + Double(step) * 0.05) {
                let audio = ConsoleHomeAudio.shared

                guard audio.fadeGeneration == generation else { return }

                audio.pad.volume = start + (target - start) * Float(step) / Float(steps)

                if step == steps {
                    completion?()
                }
            }
        }
    }

    private func makeBuffer(_ samples: [Float]) -> AVAudioPCMBuffer? {
        guard let format, !samples.isEmpty,
              let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(samples.count)),
              let channel = buffer.floatChannelData?[0] else { return nil }

        buffer.frameLength = AVAudioFrameCount(samples.count)

        samples.withUnsafeBufferPointer { source in
            if let base = source.baseAddress {
                channel.update(from: base, count: samples.count)
            }
        }

        return buffer
    }

    // MARK: Synthesis (pure functions, safe on any thread)

    /// One note: a sine with a little third harmonic, a 3 ms attack and an exponential decay.
    private nonisolated static func addNote(_ samples: inout [Float], frequency: Double, start: Double, length: Double, decay: Double, gain: Double) {
        let rate = 48_000.0
        let first = Int(start * rate)
        let count = Int(length * rate)

        for n in 0..<count {
            let index = first + n

            guard index < samples.count else { break }

            let time = Double(n) / rate
            let attack = min(1.0, time / 0.003)
            let envelope = attack * exp(-time / decay)
            let phase = 2.0 * Double.pi * frequency * time
            let value = (sin(phase) + 0.18 * sin(3.0 * phase)) * envelope * gain

            samples[index] += Float(value)
        }
    }

    private nonisolated static func renderCue(_ cue: ConsoleCue) -> [Float] {
        let rate = 48_000.0

        switch cue {
        case .move:
            var samples = [Float](repeating: 0, count: Int(0.06 * rate))
            addNote(&samples, frequency: 1567.98, start: 0, length: 0.06, decay: 0.012, gain: 0.22)
            return samples
        case .select:
            var samples = [Float](repeating: 0, count: Int(0.22 * rate))
            addNote(&samples, frequency: 1318.51, start: 0, length: 0.12, decay: 0.035, gain: 0.2)
            addNote(&samples, frequency: 1975.53, start: 0.055, length: 0.165, decay: 0.05, gain: 0.18)
            return samples
        case .back:
            var samples = [Float](repeating: 0, count: Int(0.22 * rate))
            addNote(&samples, frequency: 987.77, start: 0, length: 0.12, decay: 0.035, gain: 0.2)
            addNote(&samples, frequency: 659.25, start: 0.055, length: 0.165, decay: 0.05, gain: 0.2)
            return samples
        case .launch:
            var samples = [Float](repeating: 0, count: Int(1.0 * rate))
            let notes = [523.25, 659.25, 783.99, 1046.5]

            for (index, frequency) in notes.enumerated() {
                let start = Double(index) * 0.075
                addNote(&samples, frequency: frequency, start: start, length: 1.0 - start, decay: 0.22, gain: 0.14)
            }

            return samples
        case .denied:
            var samples = [Float](repeating: 0, count: Int(0.2 * rate))
            addNote(&samples, frequency: 220, start: 0, length: 0.08, decay: 0.025, gain: 0.28)
            addNote(&samples, frequency: 196, start: 0.09, length: 0.11, decay: 0.03, gain: 0.28)
            return samples
        }
    }

    /// A 16 s pad loop. Every frequency and swell rate is a multiple of 1/16 Hz, so each partial
    /// completes whole cycles and the loop has no seam.
    private nonisolated static func renderPadSamples() -> [Float] {
        let rate = 48_000.0
        let length = 16.0
        let count = Int(rate * length)
        // Open voicing of an airy major-ninth chord, each frequency rounded to 1/16 Hz.
        let voices: [(frequency: Double, gain: Double, swell: Double, offset: Double)] = [
            (130.8125, 0.30, 1, 0.0),
            (196.0, 0.24, 2, 1.3),
            (246.9375, 0.18, 3, 2.1),
            (293.6875, 0.16, 1, 3.7),
            (329.625, 0.14, 2, 4.4),
            (392.0, 0.10, 3, 5.2),
        ]
        var samples = [Float](repeating: 0, count: count)

        for voice in voices {
            let step = 2.0 * Double.pi * voice.frequency / rate
            // A partner detuned by 1/8 Hz gives a slow chorus beat that also fits the loop.
            let detunedStep = 2.0 * Double.pi * (voice.frequency + 0.125) / rate
            let swellStep = 2.0 * Double.pi * (voice.swell / length) / rate

            for n in 0..<count {
                let position = Double(n)
                let swell = 0.55 + 0.45 * sin(swellStep * position + voice.offset)
                let tone = sin(step * position) + 0.6 * sin(detunedStep * position)

                samples[n] += Float(tone * swell * voice.gain * 0.09)
            }
        }

        return samples
    }
}
""", encoding="utf-8")
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    @State private var charging = false
""",
    """    @State private var charging = false
    @State private var holdingAmbience = false
"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    private func sound(_ cue: ConsoleCue) {
    }

    private func ambience(_ on: Bool) {
    }""",
    """    private func sound(_ cue: ConsoleCue) {
        ConsoleHomeAudio.shared.play(cue)
    }

    private func ambience(_ on: Bool) {
        guard on != holdingAmbience else { return }

        holdingAmbience = on
        ConsoleHomeAudio.shared.setAmbience(on)
    }"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        charging = state == .charging || state == .full
    }
""",
    """        charging = state == .charging || state == .full
        ConsoleHomeAudio.shared.refresh()
    }
"""
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: console home \\((nativeSettingsManager.experimentalConsoleHome(false).value as Bool) ? "on" : "off").")
""",
    """        NSLog("%@", "DIAGNOSTICS: console home \\((nativeSettingsManager.experimentalConsoleHome(false).value as Bool) ? "on" : "off").")
        NSLog("%@", "DIAGNOSTICS: console home sounds \\((nativeSettingsManager.experimentalConsoleHomeSounds(false).value as Bool) ? "on" : "off").")
"""
)
add_experimental_toggle(
    "MELONX_CONSOLE_HOME_SOUNDS",
    "experimentalConsoleHomeSounds",
    "Console Home Sounds",
    "speaker.wave.2.circle",
    "Adds original sounds to Console Home: a soft tick when the selection moves, chimes to open and go back, a short arpeggio when a game starts, and a quiet ambient pad while the home screen is showing. All sounds are made in code. They stop before a game starts and play through the TV over HDMI. Needs Console Home on. Takes effect immediately.",
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeAudio.swift", "final class ConsoleHomeAudio")
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", "ConsoleHomeAudio.shared.setAmbience(on)")
assert_absent("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", "    private func sound(_ cue: ConsoleCue) {\n    }")


# Patch 95: Texture View Census (MELONX_TEXTURE_CENSUS, default off).
# Apple GPUs compress textures losslessly in memory, which cuts the bandwidth every render pass
# spends loading and storing its targets; that cost grows with the resolution scale. Metal skips
# compression for any texture with the shaderWrite or pixelFormatView usage (Apple: "Optimizing
# texture data"). MeloNX gives every texture both: Ryujinx sets VK_IMAGE_USAGE_STORAGE_BIT on all
# images (shaderWrite) and VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT with no format list, which MoltenVK
# 1.4 turns into pixelFormatView (MVKImage.mm: needsReinterpretation = mutable && no view formats).
# Most colour formats are never actually viewed as a different format or written by shaders.
# This patch measures that: with the toggle on, it records per game which colour formats are
# created, which are ever viewed as a format other than themselves or their sRGB/linear twin
# (including aliased storages), and which are ever bound as storage images. Findings are logged
# once each and appended to cache/vulkan/<title>/texture-formats.txt. Rendering is unchanged.
# Patch 96 reads the file to compress the formats that were never reinterpreted or written.
(ROOT / "src/Ryujinx.Graphics.Vulkan/TextureCompression.cs").write_text("""using Ryujinx.Common.Configuration;
using Ryujinx.Common.Logging;
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using VkFormat = Silk.NET.Vulkan.Format;

namespace Ryujinx.Graphics.Vulkan
{
    /// <summary>
    /// Experimental: learns, per game, which colour texture formats are ever viewed as another format
    /// or written by shaders. Formats that are neither can be created without the Vulkan usage that
    /// stops Metal from compressing them losslessly.
    /// </summary>
    static class TextureCompression
    {
        public static readonly bool CensusEnabled = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_TEXTURE_CENSUS", false);
        public static readonly bool Tracking = CensusEnabled;

        private static readonly object _lock = new();
        private static readonly object _fileLock = new();
        private static readonly ConcurrentDictionary<VkFormat, bool> _candidates = new();
        private static readonly ConcurrentDictionary<VkFormat, VkFormat> _srgbPairs = new();

        // Copy-on-write sets: read without the lock, replaced under it.
        private static HashSet<VkFormat> _seen = new();
        private static HashSet<VkFormat> _reinterpreted = new();
        private static HashSet<VkFormat> _storage = new();

        // What earlier sessions learned (patch 96 relies only on these).
        private static HashSet<VkFormat> _priorSeen = new();
        private static HashSet<VkFormat> _priorUnsafe = new();

        private static string _path;
        private static int _loaded;

        /// <summary>
        /// Uncompressed colour formats: the only ones Metal can compress losslessly.
        /// </summary>
        public static bool IsCandidate(VkFormat format)
        {
            return _candidates.GetOrAdd(format, static f =>
            {
                if (f == VkFormat.Undefined)
                {
                    return false;
                }

                switch (f)
                {
                    case VkFormat.D16Unorm:
                    case VkFormat.X8D24UnormPack32:
                    case VkFormat.D32Sfloat:
                    case VkFormat.S8Uint:
                    case VkFormat.D16UnormS8Uint:
                    case VkFormat.D24UnormS8Uint:
                    case VkFormat.D32SfloatS8Uint:
                        return false;
                }

                string name = f.ToString();

                return !name.Contains("Block", StringComparison.Ordinal) && !name.Contains("Pvrtc", StringComparison.Ordinal);
            });
        }

        /// <summary>
        /// The sRGB twin of a linear format or the linear twin of an sRGB one, or the format itself.
        /// </summary>
        public static VkFormat GetSrgbPair(VkFormat format)
        {
            return _srgbPairs.GetOrAdd(format, static f =>
            {
                string name = f.ToString();
                string twin = null;

                if (name.Contains("Srgb", StringComparison.Ordinal))
                {
                    twin = name.Replace("Srgb", "Unorm", StringComparison.Ordinal);
                }
                else if (name.Contains("Unorm", StringComparison.Ordinal))
                {
                    int index = name.IndexOf("Unorm", StringComparison.Ordinal);
                    twin = name.Substring(0, index) + "Srgb" + name.Substring(index + 5);
                }

                return twin != null && Enum.TryParse(twin, out VkFormat pair) && Enum.IsDefined(pair) ? pair : f;
            });
        }

        public static bool IsLinearOrSrgbPair(VkFormat a, VkFormat b)
        {
            return a == b || GetSrgbPair(a) == b;
        }

        public static void RecordCreated(VkFormat format)
        {
            if (!IsCandidate(format))
            {
                return;
            }

            EnsureLoaded();

            if (!_seen.Contains(format))
            {
                Add(ref _seen, format, $"seen {format}", null);
            }
        }

        public static void RecordView(VkFormat storageFormat, VkFormat viewFormat)
        {
            if (IsLinearOrSrgbPair(storageFormat, viewFormat) || !IsCandidate(storageFormat))
            {
                return;
            }

            EnsureLoaded();

            if (!_reinterpreted.Contains(storageFormat))
            {
                Add(ref _reinterpreted, storageFormat, $"reinterpret {storageFormat} {viewFormat}",
                    $"DIAGNOSTICS: texture census: {storageFormat} textures are viewed as {viewFormat}; this format stays uncompressed.");
            }
        }

        public static void RecordStorage(VkFormat format)
        {
            if (!IsCandidate(format))
            {
                return;
            }

            EnsureLoaded();

            if (!_storage.Contains(format))
            {
                Add(ref _storage, format, $"storage {format}",
                    $"DIAGNOSTICS: texture census: {format} textures are written by shaders; this format stays uncompressed.");
            }
        }

        /// <summary>
        /// Seen in an earlier session, and never reinterpreted or written by shaders in any session.
        /// </summary>
        public static bool LearnedSafe(VkFormat format)
        {
            if (!IsCandidate(format))
            {
                return false;
            }

            EnsureLoaded();

            return _priorSeen.Contains(format) && !_priorUnsafe.Contains(format) &&
                !_reinterpreted.Contains(format) && !_storage.Contains(format);
        }

        private static void Add(ref HashSet<VkFormat> set, VkFormat format, string line, string message)
        {
            lock (_lock)
            {
                if (set.Contains(format))
                {
                    return;
                }

                set = new HashSet<VkFormat>(set) { format };
                Append(line);
            }

            if (message != null)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, message);
            }
        }

        private static void Append(string line)
        {
            string path = _path;

            if (path == null)
            {
                return;
            }

            ThreadPool.QueueUserWorkItem(_ =>
            {
                try
                {
                    lock (_fileLock)
                    {
                        File.AppendAllText(path, line + Environment.NewLine);
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warning?.PrintMsg(LogClass.Gpu, $"Texture census could not write {path}: {ex.Message}");
                }
            });
        }

        private static void EnsureLoaded()
        {
            if (Volatile.Read(ref _loaded) != 0)
            {
                return;
            }

            lock (_lock)
            {
                if (_loaded != 0)
                {
                    return;
                }

                try
                {
                    string titleId = Ryujinx.Common.TitleIDs.CurrentApplication.Value.OrDefault();

                    if (!string.IsNullOrEmpty(AppDataManager.BaseDirPath) &&
                        !string.IsNullOrEmpty(titleId) &&
                        titleId.IndexOfAny(Path.GetInvalidFileNameChars()) < 0)
                    {
                        string directory = Path.Combine(AppDataManager.BaseDirPath, "cache", "vulkan", titleId.ToUpperInvariant());

                        Directory.CreateDirectory(directory);
                        _path = Path.Combine(directory, "texture-formats.txt");

                        if (File.Exists(_path))
                        {
                            foreach (string line in File.ReadAllLines(_path))
                            {
                                string[] parts = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);

                                if (parts.Length < 2 || !Enum.TryParse(parts[1], out VkFormat format))
                                {
                                    continue;
                                }

                                switch (parts[0])
                                {
                                    case "seen":
                                        _seen.Add(format);
                                        break;
                                    case "reinterpret":
                                        _reinterpreted.Add(format);
                                        break;
                                    case "storage":
                                        _storage.Add(format);
                                        break;
                                }
                            }
                        }
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warning?.PrintMsg(LogClass.Gpu, $"Texture census could not read its file: {ex.Message}");
                }

                _priorSeen = new HashSet<VkFormat>(_seen);
                _priorUnsafe = new HashSet<VkFormat>(_reinterpreted);
                _priorUnsafe.UnionWith(_storage);

                List<VkFormat> safe = new();

                foreach (VkFormat format in _priorSeen)
                {
                    if (!_priorUnsafe.Contains(format))
                    {
                        safe.Add(format);
                    }
                }

                Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: texture census={CensusEnabled}; {(_path != null ? "per-title file" : "no title id, not saved")}; " +
                    $"learned {_priorSeen.Count} colour formats, {_reinterpreted.Count} reinterpreted, {_storage.Count} written by shaders; " +
                    $"never reinterpreted or written: {(safe.Count == 0 ? "none yet" : string.Join(", ", safe))}.");

                Volatile.Write(ref _loaded, 1);
            }
        }
    }
}
""", encoding="utf-8")
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    """            gd.Api.CreateImage(device, in imageCreateInfo, null, out _image).ThrowOnError();
""",
    """            gd.Api.CreateImage(device, in imageCreateInfo, null, out _image).ThrowOnError();

            if (TextureCompression.Tracking)
            {
                TextureCompression.RecordCreated(format);
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    """                storage = new TextureStorage(_gd, _device, info, _allocationAuto);

                _aliasedStorages.Add(format, storage);""",
    """                storage = new TextureStorage(_gd, _device, info, _allocationAuto);

                if (TextureCompression.Tracking)
                {
                    TextureCompression.RecordView(VkFormat, storage.VkFormat);
                }

                _aliasedStorages.Add(format, storage);"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """            VkFormat format = _gd.FormatCapabilities.ConvertToVkFormat(info.Format, isMsImageStorageSupported);
""",
    """            VkFormat format = _gd.FormatCapabilities.ConvertToVkFormat(info.Format, isMsImageStorageSupported);

            if (TextureCompression.Tracking)
            {
                TextureCompression.RecordView(storage.VkFormat, format);
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/DescriptorSetUpdater.cs",
    """                iRef = new(stage, view, view.GetIdentityImageView());
""",
    """                iRef = new(stage, view, view.GetIdentityImageView());

                if (TextureCompression.Tracking)
                {
                    TextureCompression.RecordStorage(view.Storage.VkFormat);
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ImageArray.cs",
    """                    _textureRefs[index + i].View = view;
""",
    """                    _textureRefs[index + i].View = view;

                    if (TextureCompression.Tracking)
                    {
                        TextureCompression.RecordStorage(view.Storage.VkFormat);
                    }
"""
)
add_experimental_toggle(
    "MELONX_TEXTURE_CENSUS",
    "experimentalTextureCensus",
    "Texture View Census",
    "list.bullet.rectangle",
    "Diagnostics: records which texture formats each game views as a different format or writes from shaders, and saves it per game. Rendering is unchanged. Compressible Textures uses this to pick the formats it can safely compress. Play a session with this on before turning that on. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureCompression.cs", "public static bool LearnedSafe(VkFormat format)")


# Patch 96: Compressible Textures (MELONX_COMPRESSIBLE_TEXTURES, default off).
# Uses patch 95's per-game findings to let Metal compress textures losslessly. A colour format
# qualifies only after it was seen in an earlier session and was never, in any recorded session,
# viewed as another format or written by shaders. Its textures are then created without
# VK_IMAGE_USAGE_STORAGE_BIT (so MoltenVK leaves out shaderWrite) and with a
# VkImageFormatListCreateInfo naming only the format and its sRGB/linear twin (so MoltenVK leaves
# out pixelFormatView). Metal then compresses them, which cuts render-pass load/store bandwidth,
# most at high resolution scales. Copies stay correct: MoltenVK copies between textures it cannot
# reinterpret through a temporary buffer (MVKCmdTransfer.mm). If a game later needs a qualifying
# format as another format, the view keeps the texture's own format for that session (the effect
# that used it may look wrong once) and the finding is saved, so the format is not compressed from
# the next launch on; a storage-image bind is recorded the same way. Tracking is on while this
# toggle is on, so learning continues without Texture View Census. Aliased storages, depth and
# block-compressed formats are never changed.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureCompression.cs",
    """        public static readonly bool Tracking = CensusEnabled;
""",
    """        public static readonly bool CompressEnabled = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_COMPRESSIBLE_TEXTURES", false);
        public static readonly bool Tracking = CensusEnabled || CompressEnabled;

        private static readonly ConcurrentDictionary<(VkFormat, VkFormat), byte> _fallbacks = new();
        private static readonly ConcurrentDictionary<VkFormat, byte> _compressedFormats = new();
        private static readonly ConcurrentDictionary<VkFormat, byte> _storageWarnings = new();
        private static long _compressedTextures;

        /// <summary>
        /// Whether a new texture of this format may be created compressible.
        /// </summary>
        public static bool ShouldCompress(VulkanRenderer gd, VkFormat format, bool ownAllocation)
        {
            if (!CompressEnabled || !gd.IsMoltenVk || !ownAllocation || !LearnedSafe(format))
            {
                return false;
            }

            long count = Interlocked.Increment(ref _compressedTextures);

            if (_compressedFormats.TryAdd(format, 0))
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compressible textures: {format} textures are now created compressible ({count} so far).");
            }

            return true;
        }

        /// <summary>
        /// A compressible texture was needed as another format: it keeps its own format this session.
        /// </summary>
        public static void NoteFallback(VkFormat storageFormat, VkFormat viewFormat)
        {
            if (_fallbacks.TryAdd((storageFormat, viewFormat), 0))
            {
                Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: compressible textures: a {storageFormat} texture was needed as {viewFormat}; kept as {storageFormat} this session, uncompressed from the next launch.");
            }
        }

        /// <summary>
        /// A compressible texture was bound for shader writes.
        /// </summary>
        public static void NoteStorageBind(VkFormat format)
        {
            if (_storageWarnings.TryAdd(format, 0))
            {
                Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: compressible textures: a {format} texture is written by a shader; uncompressed from the next launch.");
            }
        }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureCompression.cs",
    """                    $"DIAGNOSTICS: texture census={CensusEnabled}; {(_path""",
    """                    $"DIAGNOSTICS: texture census={CensusEnabled}; compressible textures={CompressEnabled}; {(_path"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    """        public VkFormat VkFormat { get; }
""",
    """        public VkFormat VkFormat { get; }

        /// <summary>
        /// Created without storage usage and with a linear/sRGB-only format list, so Metal can compress it.
        /// </summary>
        public bool Compressible { get; }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    """                flags |= ImageCreateFlags.Create2DArrayCompatibleBit;
            }

            ImageCreateInfo imageCreateInfo = new()
""",
    """                flags |= ImageCreateFlags.Create2DArrayCompatibleBit;
            }

            VkFormat* compressibleFormats = stackalloc VkFormat[2];
            ImageFormatListCreateInfo compressibleFormatList = default;

            Compressible = TextureCompression.ShouldCompress(gd, format, foreignAllocation == null);

            if (Compressible)
            {
                usage &= ~ImageUsageFlags.StorageBit;

                compressibleFormats[0] = format;
                compressibleFormats[1] = TextureCompression.GetSrgbPair(format);

                compressibleFormatList = new ImageFormatListCreateInfo
                {
                    SType = StructureType.ImageFormatListCreateInfo,
                    ViewFormatCount = compressibleFormats[1] == format ? 1u : 2u,
                    PViewFormats = compressibleFormats,
                };
            }

            ImageCreateInfo imageCreateInfo = new()
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureStorage.cs",
    """                Flags = flags,
            };

            gd.Api.CreateImage(device, in imageCreateInfo, null, out _image).ThrowOnError();
""",
    """                Flags = flags,
            };

            if (Compressible)
            {
                imageCreateInfo.PNext = &compressibleFormatList;
            }

            gd.Api.CreateImage(device, in imageCreateInfo, null, out _image).ThrowOnError();
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """            if (TextureCompression.Tracking)
            {
                TextureCompression.RecordView(storage.VkFormat, format);
            }
""",
    """            if (TextureCompression.Tracking)
            {
                TextureCompression.RecordView(storage.VkFormat, format);
            }

            if (storage.Compressible && !TextureCompression.IsLinearOrSrgbPair(storage.VkFormat, format))
            {
                // MoltenVK cannot reinterpret a compressible texture; keep its own format this session.
                TextureCompression.NoteFallback(storage.VkFormat, format);
                format = storage.VkFormat;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """            ImageUsageFlags usage = TextureStorage.GetImageUsage(info.Format, gd.Capabilities, isMsImageStorageSupported, false);
""",
    """            ImageUsageFlags usage = TextureStorage.GetImageUsage(info.Format, gd.Capabilities, isMsImageStorageSupported, false);

            if (storage.Compressible)
            {
                usage &= ~ImageUsageFlags.StorageBit;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureView.cs",
    """                shaderUsage |= ImageUsageFlags.StorageBit;
            }
""",
    """                shaderUsage |= ImageUsageFlags.StorageBit;
            }

            if (storage.Compressible)
            {
                shaderUsage &= ~ImageUsageFlags.StorageBit;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/DescriptorSetUpdater.cs",
    """                if (TextureCompression.Tracking)
                {
                    TextureCompression.RecordStorage(view.Storage.VkFormat);
                }
""",
    """                if (TextureCompression.Tracking)
                {
                    TextureCompression.RecordStorage(view.Storage.VkFormat);
                }

                if (view.Storage.Compressible)
                {
                    TextureCompression.NoteStorageBind(view.Storage.VkFormat);
                }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/ImageArray.cs",
    """                    if (TextureCompression.Tracking)
                    {
                        TextureCompression.RecordStorage(view.Storage.VkFormat);
                    }
""",
    """                    if (TextureCompression.Tracking)
                    {
                        TextureCompression.RecordStorage(view.Storage.VkFormat);
                    }

                    if (view.Storage.Compressible)
                    {
                        TextureCompression.NoteStorageBind(view.Storage.VkFormat);
                    }
"""
)
add_experimental_toggle(
    "MELONX_COMPRESSIBLE_TEXTURES",
    "experimentalCompressibleTextures",
    "Compressible Textures",
    "rectangle.compress.vertical",
    "Experimental: lets the GPU compress render targets and textures losslessly in memory, which cuts memory bandwidth, most at high resolution scales, so higher settings cost less. It only applies to texture formats this game used in an earlier session without needing them in another format or for shader writes, so play one session first (Texture View Census or this toggle on). If a game later needs such a format differently, one effect may look wrong for that session and the format is left alone from then on. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureStorage.cs", "imageCreateInfo.PNext = &compressibleFormatList;")
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureView.cs", "TextureCompression.NoteFallback(storage.VkFormat, format);")


# Patch 97: Demand-First Compiles (MELONX_DEMAND_FIRST_COMPILES, default off).
# Build 138 logs (AoC and BOTW) showed 1-2 s freezes where a pipeline the game was waiting on sat
# behind speculative work: speculative baseline compiles took 363 -> 500 -> 660 -> 857 -> 985 ->
# 1198 ms while the game waited 1737 ms for one shader ("all shards busy"), and in BOTW 343 -> 518
# -> 1475 ms while it waited 956 ms. Every compile also goes through the same Metal compiler service
# and pipeline-cache shards, so speculative jobs slow demanded ones even on separate lanes. With the
# toggle on, after loading, the general (speculative) compile workers take no new work while any
# compile the game is waiting on is queued or running, in either the shader or the pipeline queue.
# They resume as soon as the last demanded job finishes. Loading-time work and demanded work are
# unchanged, and a speculative job already running is never stopped.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """        public static bool PrebuildAllTargetsEnabled { get; private set; }
""",
    """        public static bool PrebuildAllTargetsEnabled { get; private set; }
        public static bool DemandFirstEnabled { get; private set; }

        // Demanded compiles queued or running, across the shader and pipeline queues.
        private static int _demandedInFlight;
        private static int _demandFirstHolding;
        private static long _demandFirstHolds;

        private static void NoteDemandFirstHold()
        {
            if (Interlocked.Exchange(ref _demandFirstHolding, 1) != 0)
            {
                return;
            }

            long holds = Interlocked.Increment(ref _demandFirstHolds);

            if (holds == 1 || (holds & 63) == 0)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: demand-first compiles held speculative work back {holds} times so far while the game waited on a shader or pipeline.");
            }
        }

        private static void AddDemandedInFlight()
        {
            Interlocked.Increment(ref _demandedInFlight);
        }

        /// <summary>
        /// Returns true when no demanded compile is left anywhere.
        /// </summary>
        private static bool RemoveDemandedInFlight()
        {
            if (Interlocked.Decrement(ref _demandedInFlight) > 0)
            {
                return false;
            }

            Interlocked.Exchange(ref _demandFirstHolding, 0);

            return true;
        }

        private static bool DemandFirstHoldsSpeculativeWork =>
            DemandFirstEnabled && !_loadingPhase && Volatile.Read(ref _demandedInFlight) > 0;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """            PrebuildAllTargetsEnabled = ExperimentalFlag("MELONX_PREBUILD_ALL_TARGETS", false);
""",
    """            PrebuildAllTargetsEnabled = ExperimentalFlag("MELONX_PREBUILD_ALL_TARGETS", false);
            DemandFirstEnabled = ExperimentalFlag("MELONX_DEMAND_FIRST_COMPILES", false);
            Interlocked.Exchange(ref _demandedInFlight, 0);
            Interlocked.Exchange(ref _demandFirstHolding, 0);
            Interlocked.Exchange(ref _demandFirstHolds, 0);
            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: demand-first compiles={DemandFirstEnabled}{(DemandFirstEnabled ? " (after loading, speculative compiles wait while the game waits on a compile)" : "")}.");
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                public Thread Runner { get; set; }
""",
    """                public Thread Runner { get; set; }
                public bool CountedDemand { get; set; }
""",
)
# A queued job promoted to demanded goes through Enqueue; a running one is counted here.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                        item.Demanded = true;
                        RaiseToNormal(item.Runner);
""",
    """                        item.Demanded = true;
                        RaiseToNormal(item.Runner);

                        if (DemandFirstEnabled && !item.CountedDemand)
                        {
                            item.CountedDemand = true;
                            AddDemandedInFlight();
                        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                item.Demanded = demanded;
                item.EnqueuedTimestamp = Stopwatch.GetTimestamp();
""",
    """                item.Demanded = demanded;
                item.EnqueuedTimestamp = Stopwatch.GetTimestamp();

                if (demanded && DemandFirstEnabled && !item.CountedDemand)
                {
                    item.CountedDemand = true;
                    AddDemandedInFlight();
                }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                            else
                            {
                                Monitor.Wait(_queueLock);
                            }
""",
    """                            else if (DemandFirstHoldsSpeculativeWork)
                            {
                                // The other queue's demanded jobs do not pulse this lock; look again soon.
                                Monitor.Wait(_queueLock, 20);
                            }
                            else
                            {
                                Monitor.Wait(_queueLock);
                            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                        _scheduled.Remove(item.Completion.Task);
                        item.Runner = null;
""",
    """                        _scheduled.Remove(item.Completion.Task);
                        item.Runner = null;

                        if (item.CountedDemand)
                        {
                            item.CountedDemand = false;

                            if (RemoveDemandedInFlight())
                            {
                                Monitor.PulseAll(_queueLock);
                            }
                        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs",
    """                // While the game loads nothing is demanded yet, so demand lanes help with
""",
    """                // Demand-first: speculative work waits while the game waits on any compile.
                if (node == null && DemandFirstHoldsSpeculativeWork)
                {
                    NoteDemandFirstHold();

                    return null;
                }

                // While the game loads nothing is demanded yet, so demand lanes help with
""",
)
add_experimental_toggle(
    "MELONX_DEMAND_FIRST_COMPILES",
    "experimentalDemandFirstCompiles",
    "Demand-First Compiles",
    "arrow.up.to.line",
    "Experimental: after loading, background shader warm-up pauses whenever the game is waiting on a shader or pipeline, so the one it needs gets the CPU and the Metal compiler first. Aims to remove the 1-2 second freezes when new effects or areas appear. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/BackgroundCompilationScheduler.cs", "if (node == null && DemandFirstHoldsSpeculativeWork)")


# Patch 98: Compression Safe List (MELONX_COMPRESSION_SAFE_LIST, default off).
# Compressible Textures (patch 96) learns per game, so a format is only excluded after a session in
# which the game reinterpreted it or wrote it from a shader, and that session can show one effect
# wrong. Build 137-138 logs from AoC and BOTW found these reinterpretations: R8G8B8A8Unorm as
# A2B10G10R10UnormPack32, R8G8B8A8Srgb as R32Sfloat, R16Sfloat as R8G8Unorm, B10G11R11UfloatPack32
# as R8G8B8A8Unorm, R32Sfloat as R32Uint, and shader writes to R16G16Sfloat, R16Sfloat,
# B10G11R11UfloatPack32 and R32Sfloat. With the toggle on, both sides of each of these are never
# created compressible in any game, even before that game's own census has seen them.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/TextureCompression.cs",
    """        public static bool LearnedSafe(VkFormat format)
        {
            if (!IsCandidate(format))
            {
                return false;
            }
""",
    """        public static readonly bool SafeListEnabled = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_COMPRESSION_SAFE_LIST", false);

        // Formats AoC and BOTW were seen reinterpreting or writing from shaders, and the formats they were viewed as.
        private static readonly HashSet<VkFormat> _knownUnsafe = new()
        {
            VkFormat.R8G8B8A8Unorm,
            VkFormat.R8G8B8A8Srgb,
            VkFormat.A2B10G10R10UnormPack32,
            VkFormat.R16Sfloat,
            VkFormat.R8G8Unorm,
            VkFormat.R16G16Sfloat,
            VkFormat.B10G11R11UfloatPack32,
            VkFormat.R32Sfloat,
            VkFormat.R32Uint,
        };

        private static readonly ConcurrentDictionary<VkFormat, byte> _safeListSkips = new();
        private static int _safeListLogged;

        private static bool OnSafeList(VkFormat format)
        {
            if (!SafeListEnabled)
            {
                return false;
            }

            if (Interlocked.Exchange(ref _safeListLogged, 1) == 0)
            {
                Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compression safe list on; never compressed: {string.Join(", ", _knownUnsafe)}.");
            }

            return _knownUnsafe.Contains(format);
        }

        public static bool LearnedSafe(VkFormat format)
        {
            if (!IsCandidate(format))
            {
                return false;
            }

            if (OnSafeList(format))
            {
                if (CompressEnabled && _safeListSkips.TryAdd(format, 0))
                {
                    Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: compressible textures: {format} stays uncompressed (built-in safe list).");
                }

                return false;
            }
""",
)
add_experimental_toggle(
    "MELONX_COMPRESSION_SAFE_LIST",
    "experimentalCompressionSafeList",
    "Compression Safe List",
    "checklist",
    "Experimental: for Compressible Textures. Texture formats that Age of Calamity and Breath of the Wild were seen using in another format or writing from shaders are never compressed in any game, even on a first session, so no effect looks wrong while the game is still learning. Less is compressed. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/TextureCompression.cs", "if (OnSafeList(format))")


# Patch 99: GC Pause Log (MELONX_GC_PAUSE_LOG, default off).
# Build 138 logs show 0.4-1.5 s of total GC pause per minute and a 3.2 s AoC freeze with no slow
# compile logged at that moment; the 60 s GC summary cannot say whether one long pause caused it.
# With the toggle on, a background thread checks the last ephemeral, full blocking and background GC
# every 100 ms (GC.GetGCMemoryInfo) and logs each one that paused the game for 25 ms or more, with its
# generation, whether it compacted, and the heap size. The 60 s summary also gains the longest pause.
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GcLatency.cs",
    """        private static double _lastPauseMs;
""",
    """        private static double _lastPauseMs;

        private const double PauseLogThresholdMs = 25;
        private static Thread _pauseThread;
        private static double _longestPauseMs;
        private static int _longestPauseGeneration;
        private static int _loggedPauses;

        private static void StartPauseLog()
        {
            if (_pauseThread != null)
            {
                return;
            }

            _pauseThread = new Thread(PauseLogLoop)
            {
                IsBackground = true,
                Name = "GC Pause Log",
                Priority = ThreadPriority.BelowNormal,
            };
            _pauseThread.Start();
        }

        private static void PauseLogLoop()
        {
            GCKind[] kinds = [GCKind.Ephemeral, GCKind.FullBlocking, GCKind.Background];
            long[] lastIndex = new long[kinds.Length];

            for (int index = 0; index < kinds.Length; index++)
            {
                lastIndex[index] = GC.GetGCMemoryInfo(kinds[index]).Index;
            }

            while (true)
            {
                Thread.Sleep(100);

                for (int index = 0; index < kinds.Length; index++)
                {
                    GCMemoryInfo info = GC.GetGCMemoryInfo(kinds[index]);

                    if (info.Index == lastIndex[index])
                    {
                        continue;
                    }

                    lastIndex[index] = info.Index;

                    double pauseMs = 0;

                    foreach (TimeSpan pause in info.PauseDurations)
                    {
                        pauseMs += pause.TotalMilliseconds;
                    }

                    lock (_lock)
                    {
                        if (pauseMs > _longestPauseMs)
                        {
                            _longestPauseMs = pauseMs;
                            _longestPauseGeneration = info.Generation;
                        }
                    }

                    if (pauseMs >= PauseLogThresholdMs)
                    {
                        Interlocked.Increment(ref _loggedPauses);
                        Logger.Notice.Print(
                            LogClass.Cpu,
                            $"DIAGNOSTICS: GC pause {pauseMs:F0} ms (gen{info.Generation} {kinds[index]}, compacted={info.Compacted}, concurrent={info.Concurrent}, heap {info.HeapSizeBytes / 1048576.0:F0} MiB, promoted {info.PromotedBytes / 1048576.0:F0} MiB).");
                    }
                }
            }
        }
""",
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GcLatency.cs",
    """                if (_timer == null)
                {
""",
    """                if (Environment.GetEnvironmentVariable("MELONX_GC_PAUSE_LOG") == "1")
                {
                    StartPauseLog();
                }

                if (_timer == null)
                {
""",
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GcLatency.cs",
    """            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: low-latency GC={enabled}; latency mode now""",
    """            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: GC pause log={_pauseThread != null}{(_pauseThread != null ? $" (each pause of {PauseLogThresholdMs:F0} ms or more)" : "")}.");
            Logger.Notice.Print(LogClass.Cpu, $"DIAGNOSTICS: low-latency GC={enabled}; latency mode now""",
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GcLatency.cs",
    """            double pauseMs = GC.GetTotalPauseDuration().TotalMilliseconds;

            Logger.Notice.Print(
                LogClass.Cpu,
                $"DIAGNOSTICS: GC over 60 s gen0={gen0 - _lastGen0}, gen1={gen1 - _lastGen1}, gen2={gen2 - _lastGen2}, pause={pauseMs - _lastPauseMs:F0} ms, heap={GC.GetTotalMemory(false) / 1048576.0:F0} MiB, mode={GCSettings.LatencyMode}.");
""",
    """            double pauseMs = GC.GetTotalPauseDuration().TotalMilliseconds;
            string longest = "";

            if (_pauseThread != null)
            {
                lock (_lock)
                {
                    longest = $", longest pause {_longestPauseMs:F0} ms (gen{_longestPauseGeneration}), {Interlocked.Exchange(ref _loggedPauses, 0)} pauses of {PauseLogThresholdMs:F0} ms or more";
                    _longestPauseMs = 0;
                    _longestPauseGeneration = 0;
                }
            }

            Logger.Notice.Print(
                LogClass.Cpu,
                $"DIAGNOSTICS: GC over 60 s gen0={gen0 - _lastGen0}, gen1={gen1 - _lastGen1}, gen2={gen2 - _lastGen2}, pause={pauseMs - _lastPauseMs:F0} ms, heap={GC.GetTotalMemory(false) / 1048576.0:F0} MiB, mode={GCSettings.LatencyMode}{longest}.");
""",
)
add_experimental_toggle(
    "MELONX_GC_PAUSE_LOG",
    "experimentalGcPauseLog",
    "GC Pause Log",
    "trash.circle",
    "Diagnostics: logs every .NET garbage-collection pause of 25 ms or more, and the longest pause each minute, to find out whether memory clean-up causes the remaining freezes. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Cpu/LightningJit/GcLatency.cs", "DIAGNOSTICS: GC pause {pauseMs:F0} ms")


# Patch 100: Lifecycle & Load Diagnostics (MELONX_LIFECYCLE_DIAGNOSTICS, default off).
# Two build 138 logs had long silent stretches: an AoC load with nothing logged for 2 min 10 s (the
# app had been left, so iOS suspended it) and a BOTW pipeline cache load of 91 s (Metal recompiled
# all 4,267 shaders at about 110 ms each because iPadOS's own compiled-shader cache was empty). Both
# looked like hangs. With the toggle on: the app logs when it stops being active, goes to the
# background, comes back (with how long it was away) and when iOS sends a memory warning; and the
# Vulkan pipeline cache load logs progress every 5 s, and explains a load that took over 15 s.
(ROOT / "src/MeloNX/MeloNX/Core/LifecycleDiagnostics.swift").write_text("""//
//  LifecycleDiagnostics.swift
//  MeloNX
//
//  Experimental: logs app lifecycle changes, so a gap in a log can be told apart from a hang.
//  Controlled by the Lifecycle & Load Diagnostics toggle (MELONX_LIFECYCLE_DIAGNOSTICS).
//

import Foundation
import UIKit

nonisolated final class LifecycleDiagnostics: @unchecked Sendable {
    static let shared = LifecycleDiagnostics()

    private let lock = NSLock()
    private var observers: [NSObjectProtocol] = []
    private var enabled = false
    private var inactiveSince: Date?
    private var backgroundSince: Date?

    private init() {}

    func setEnabled(_ value: Bool) {
        lock.lock()
        enabled = value
        let needsObservers = value && observers.isEmpty
        lock.unlock()

        guard needsObservers else { return }

        let center = NotificationCenter.default
        var added: [NSObjectProtocol] = []

        added.append(center.addObserver(forName: UIApplication.willResignActiveNotification, object: nil, queue: .main) { [weak self] _ in
            self?.record { state in
                state.inactiveSince = Date()
                return "app is no longer active (app switcher, Control Center, a notification or the screen locking)."
            }
        })
        added.append(center.addObserver(forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main) { [weak self] _ in
            self?.record { state in
                state.backgroundSince = Date()
                return "app moved to the background; iOS suspends emulation until it comes back."
            }
        })
        added.append(center.addObserver(forName: UIApplication.willEnterForegroundNotification, object: nil, queue: .main) { [weak self] _ in
            self?.record { state in
                let away = state.backgroundSince.map { Date().timeIntervalSince($0) } ?? 0
                state.backgroundSince = nil
                return String(format: "app returned to the foreground after %.1f s in the background.", away)
            }
        })
        added.append(center.addObserver(forName: UIApplication.didBecomeActiveNotification, object: nil, queue: .main) { [weak self] _ in
            self?.record { state in
                guard let since = state.inactiveSince else { return nil }
                state.inactiveSince = nil
                return String(format: "app is active again after %.1f s.", Date().timeIntervalSince(since))
            }
        })
        added.append(center.addObserver(forName: UIApplication.didReceiveMemoryWarningNotification, object: nil, queue: .main) { [weak self] _ in
            self?.record { _ in "iOS sent a memory warning." }
        })

        lock.lock()
        observers.append(contentsOf: added)
        lock.unlock()
    }

    private func record(_ update: (LifecycleDiagnostics) -> String?) {
        lock.lock()
        guard enabled else {
            lock.unlock()
            return
        }
        let message = update(self)
        lock.unlock()

        if let message {
            NSLog("%@", "DIAGNOSTICS: lifecycle: \\(message)")
        }
    }
}
""")
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: console home sounds \\((nativeSettingsManager.experimentalConsoleHomeSounds(false).value as Bool) ? "on" : "off").")
""",
    """        NSLog("%@", "DIAGNOSTICS: console home sounds \\((nativeSettingsManager.experimentalConsoleHomeSounds(false).value as Bool) ? "on" : "off").")
        let lifecycleDiagnostics = nativeSettingsManager.experimentalLifecycleDiagnostics(false).value as Bool
        LifecycleDiagnostics.shared.setEnabled(lifecycleDiagnostics)
        NSLog("%@", "DIAGNOSTICS: lifecycle diagnostics \\(lifecycleDiagnostics ? "on" : "off").")
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            void LoadSlot(int slot)
            {
                bool isMain = slot == workerCount;

                using MappedSnapshot snapshot = OpenSnapshot(isMain ? mainCachePath : workerCachePaths[slot], isMain ? MainCacheBudget : workerBudget);

                loadedBytes[slot] = snapshot?.Length ?? 0;
                loadedCaches[slot] = CreateCache(snapshot, isMain ? "main" : $"worker {slot}");
            }
""",
    """            bool loadDiagnostics = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_LIFECYCLE_DIAGNOSTICS", false);
            int loadedSlots = 0;

            using System.Threading.Timer loadProgress = loadDiagnostics
                ? new System.Threading.Timer(_ => Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: pipeline cache load {System.Diagnostics.Stopwatch.GetElapsedTime(loadStart).TotalSeconds:F0} s in; {System.Threading.Volatile.Read(ref loadedSlots)} of {workerCount + 1} caches done."), null, 5000, 5000)
                : null;

            void LoadSlot(int slot)
            {
                bool isMain = slot == workerCount;

                using MappedSnapshot snapshot = OpenSnapshot(isMain ? mainCachePath : workerCachePaths[slot], isMain ? MainCacheBudget : workerBudget);

                loadedBytes[slot] = snapshot?.Length ?? 0;
                loadedCaches[slot] = CreateCache(snapshot, isMain ? "main" : $"worker {slot}");
                System.Threading.Interlocked.Increment(ref loadedSlots);
            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """            long mainSnapshotBytes = loadedBytes[workerCount];
""",
    """            loadProgress?.Dispose();

            double loadSeconds = System.Diagnostics.Stopwatch.GetElapsedTime(loadStart).TotalSeconds;

            if (loadDiagnostics && loadSeconds > 15)
            {
                Logger.Notice.PrintMsg(
                    LogClass.Gpu,
                    $"DIAGNOSTICS: pipeline cache load took {loadSeconds:F0} s. That usually means iPadOS's own compiled Metal shader cache was empty (after an app install or update, an iPadOS update, or low storage), so Metal recompiled every shader; the next launch should load in a few seconds.");
            }

            long mainSnapshotBytes = loadedBytes[workerCount];
""",
)
add_experimental_toggle(
    "MELONX_LIFECYCLE_DIAGNOSTICS",
    "experimentalLifecycleDiagnostics",
    "Lifecycle & Load Diagnostics",
    "clock.arrow.circlepath",
    "Diagnostics: logs when the app leaves or returns to the foreground (and for how long), iOS memory warnings, and progress during a slow pipeline cache load, so gaps in a log are not mistaken for hangs. Applies to the next game launch.",
)
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", "LifecycleDiagnostics.shared.setEnabled(lifecycleDiagnostics)")
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "DIAGNOSTICS: pipeline cache load took")


# Console Home controller fix (part of the Console Home toggle).
# Controller menu input goes to the most recently registered screen. Console Home registered 0.35 s
# after appearing, but the library underneath registers again whenever its views appear or become
# navigable (for example once the game list finishes loading), and then took the controller, so the
# console's carousel could not be moved. Menu listeners now carry a priority: input goes to the most
# recent listener of the highest priority. Console Home uses priority 1 while it is shown and no game
# is running; every other screen keeps priority 0 and behaves as before. With Console Home off
# nothing registers at priority 1, so behaviour is unchanged.
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/ControllerManager.swift",
    """    private var menuListeners: [(id: UUID, handler: (MenuNavigation) -> Void)] = []
""",
    """    private var menuListeners: [(id: UUID, priority: Int, handler: (MenuNavigation) -> Void)] = []
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/ControllerManager.swift",
    """    func beginMenuNavigation(_ id: UUID, handler: @escaping (MenuNavigation) -> Void) {
        if let index = menuListeners.firstIndex(where: { $0.id == id }) {
            menuListeners[index].handler = handler
        } else {
            menuListeners.append((id, handler))
        }
""",
    """    func beginMenuNavigation(_ id: UUID, priority: Int = 0, handler: @escaping (MenuNavigation) -> Void) {
        if let index = menuListeners.firstIndex(where: { $0.id == id }) {
            menuListeners[index].handler = handler
            menuListeners[index].priority = priority
        } else {
            menuListeners.append((id, priority, handler))
        }
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/ControllerManager.swift",
    """        navigator.start { [weak self] event in
            self?.menuListeners.last?.handler(event)
        }
""",
    """        navigator.start { [weak self] event in
            guard let self else { return }

            // The most recent listener of the highest priority gets the input.
            let highest = self.menuListeners.map { $0.priority }.max() ?? 0

            self.menuListeners.last(where: { $0.priority == highest })?.handler(event)
        }
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Menu/MenuFocusView.swift",
    """    let isActive: Bool
    let handler: (MenuNavigation) -> Void
""",
    """    let isActive: Bool
    var priority: Int = 0
    let handler: (MenuNavigation) -> Void
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Menu/MenuFocusView.swift",
    """        ControllerManager.shared.beginMenuNavigation(id) { [box] event in
            box.handler(event)
        }
""",
    """        ControllerManager.shared.beginMenuNavigation(id, priority: priority) { [box] event in
            box.handler(event)
        }
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Menu/MenuFocusView.swift",
    """    func menuNavigation(isActive: Bool = true, _ handler: @escaping (MenuNavigation) -> Void) -> some View {
        modifier(MenuNavigationModifier(isActive: isActive, handler: handler))
    }
""",
    """    func menuNavigation(isActive: Bool = true, _ handler: @escaping (MenuNavigation) -> Void) -> some View {
        modifier(MenuNavigationModifier(isActive: isActive, handler: handler))
    }

    /// Like menuNavigation, but wins over listeners of a lower priority however recently they registered.
    func menuNavigation(isActive: Bool = true, priority: Int, _ handler: @escaping (MenuNavigation) -> Void) -> some View {
        modifier(MenuNavigationModifier(isActive: isActive, priority: priority, handler: handler))
    }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        .menuNavigation(isActive: navigationActive) { event in
            navigate(event)
        }
""",
    """        .menuNavigation(isActive: navigationActive, priority: 1) { event in
            navigate(event)
        }
        .onChange(of: navigationActive) { active in
            NSLog("%@", "DIAGNOSTICS: console home controller input \\(active ? "on" : "off") (\\(isExternal ? "TV" : "iPad")).")
        }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    private var navigationActive: Bool {
        navigationReady && !launching && (isExternal || !displayConnected)
    }
""",
    """    private var navigationActive: Bool {
        navigationReady && !launching && emulationStopped && (isExternal || !displayConnected)
    }

    // The TV home screen can stay up while a game starts; it must not take the in-game menu's input.
    private var emulationStopped: Bool {
        if case .stopped = ryujinxController.isRunning {
            return true
        }

        return false
    }
""",
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", ".menuNavigation(isActive: navigationActive, priority: 1)")
assert_contains("src/MeloNX/MeloNX/Core/Controllers/ControllerManager.swift", "self.menuListeners.last(where: { $0.priority == highest })?.handler(event)")


# Patch 102: Relaxed GC Memory (DOTNET_GCConserveMemory=0 at app start, default off).
# Ryujinx.Library.csproj sets System.GC.ConserveMemory=9, the strongest setting: the GC compacts
# gen2 whenever even a little of the heap is fragmented. The build 139 GC Pause Log for BOTW showed
# 5-17 full blocking gen2 collections a minute, 36 of 37 of them compacting, each pausing every
# thread for 40-93 ms (1-3 dropped frames at 30 fps), with a managed heap of only 450-500 MiB. With
# the toggle on, DOTNET_GCConserveMemory=0 is set before the runtime starts, which the runtime reads
# ahead of the value built into the app, so gen2 is compacted only when the GC itself decides it is
# worth it. The heap may grow somewhat. Read at app start, so MeloNX must be closed fully and
# reopened. The app-start GC diagnostic now also shows the value the GC is using.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    for env in environment { env.set() }
""",
    """    let relaxedGcMemory: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalRelaxedGcMemory", default: false).value
    if relaxedGcMemory {
        // Overrides System.GC.ConserveMemory=9 from Ryujinx.Library.csproj.
        environment.append(.init(string: "DOTNET_GCConserveMemory", value: "0"))
    }

    for env in environment { env.set() }
""",
)
replace_once(
    "src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs",
    """$"DIAGNOSTICS: .NET GC app-start gen0size={Environment.GetEnvironmentVariable("DOTNET_GCgen0size") ?? "default"}, """,
    """$"DIAGNOSTICS: .NET GC app-start gen0size={Environment.GetEnvironmentVariable("DOTNET_GCgen0size") ?? "default"}, conserve-memory={(GC.GetConfigurationVariables().TryGetValue("GCConserveMem", out object conserveMemory) ? conserveMemory : "unknown")}, """,
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
    """                NativeToggleRow("Relaxed GC Memory", icon: "memorychip",
                                isOn: nativeSettingsManager.experimentalRelaxedGcMemory(false).projectedValue,
                                info: "Experimental: stops the .NET garbage collector from compacting memory as aggressively as possible. Those full clean-ups pause every emulator thread for 40-90 ms several times a minute, a small stutter each time. Uses somewhat more memory. Takes effect after fully closing and reopening MeloNX.")

                NativeToggleRow("Home Button Opens Menu", icon: "house",""",
)
assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "DOTNET_GCConserveMemory")
assert_contains("src/Ryujinx.Cpu/LightningJit/GuestCpuProfiler.cs", "conserve-memory=")


# 3.0: Console Home is the main view (requested; replaces the "Console Home" toggle).
# The console-style home screen now always shows on the iPad when no game runs, and on the TV over
# HDMI. Settings and Library still open the regular tabs, and the floating Home button or the
# controller's Home/guide button brings the console back; it also comes back on its own after a game.
# Console Home Sounds stays a toggle but is on by default. The sounds now recover on their own: iOS
# stops the audio engine on an HDMI route change, a call or leaving the app, and the ambient pad used
# to stay silent until the setting changed; the console now restarts the engine within a second.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    func open(_ tab: Tab) {
        requestedTab = tab
        iPadConsoleHidden = true
    }
}
""",
    """    /// True while the iPad host is on screen, i.e. no game is running.
    var hostActive = false

    func open(_ tab: Tab) {
        requestedTab = tab
        iPadConsoleHidden = true
    }

    /// The controller's Home/guide button: brings the console back over Settings or Library.
    /// Returns true when it did, so the press is not also handled as "back".
    func handleGuideButton() -> Bool {
        guard hostActive, iPadConsoleHidden else { return false }

        iPadConsoleHidden = false
        ConsoleHomeAudio.shared.play(.back)
        NSLog("%@", "DIAGNOSTICS: console home brought back with the controller's Home button.")

        return true
    }
}
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    var body: some View {
        Group {
            if (settings.experimentalConsoleHome(false).value as Bool) {
                if bridge.iPadConsoleHidden {""",
    """    var body: some View {
        Group {
            if true {
                if bridge.iPadConsoleHidden {""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        .onReceive(bridge.$requestedTab) { tab in
            guard let tab else { return }

            selectedTab = tab
            bridge.requestedTab = nil
        }
""",
    """        .onReceive(bridge.$requestedTab) { tab in
            guard let tab else { return }

            selectedTab = tab
            bridge.requestedTab = nil
        }
        .onAppear {
            // Back from a game (or app start): show the console again.
            bridge.hostActive = true
            bridge.iPadConsoleHidden = false
        }
        .onDisappear {
            bridge.hostActive = false
        }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/AirplayView.swift",
    """            if (nativeSettingsManager.experimentalConsoleHome(false).value as Bool) {
                ConsoleHomeView(isExternal: true)""",
    """            if true {
                ConsoleHomeView(isExternal: true)""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/Controllers/Menu/MenuNavigator.swift",
    """        case .button(let button):
""",
    """        case .button(let button):
            if button == .guide && ConsoleHomeBridge.shared.handleGuideButton() {
                return
            }

""",
)
# Settings: the Console Home switch goes; Console Home Sounds defaults to on.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Console Home", icon: "square.grid.2x2",
                                isOn: nativeSettingsManager.experimentalConsoleHome(false).projectedValue,
                                info: "Replaces the library with a console-style home screen on the iPad and on the TV: a row of large game tiles, round system buttons, a clock, battery and controller status, and button hints. Use the D-pad or left stick, bumpers, A and B, or touch on the iPad. Settings and Library open from the home screen. Original design. Takes effect immediately.")

""",
    "",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                                isOn: nativeSettingsManager.experimentalConsoleHomeSounds(false).projectedValue,
                                info: "Adds original sounds to Console Home: a soft tick when the selection moves, chimes to open and go back, a short arpeggio when a game starts, and a quiet ambient pad while the home screen is showing. All sounds are made in code. They stop before a game starts and play through the TV over HDMI. Needs Console Home on. Takes effect immediately.")""",
    """                                isOn: nativeSettingsManager.experimentalConsoleHomeSounds(true).projectedValue,
                                info: "Original sounds for the home screen: a soft tick when the selection moves, chimes to open and go back, a short arpeggio when a game starts, and a quiet ambient pad while the home screen is showing. All sounds are made in code. They stop before a game starts and play through the TV over HDMI. On by default. Takes effect immediately.")""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_CONSOLE_HOME_SOUNDS", (nativeSettingsManager.experimentalConsoleHomeSounds(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_CONSOLE_HOME", (nativeSettingsManager.experimentalConsoleHome(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_CONSOLE_HOME_SOUNDS", (nativeSettingsManager.experimentalConsoleHomeSounds(true).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_CONSOLE_HOME", "1", 1)
""",
)
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        NSLog("%@", "DIAGNOSTICS: console home \\((nativeSettingsManager.experimentalConsoleHome(false).value as Bool) ? "on" : "off").")
        NSLog("%@", "DIAGNOSTICS: console home sounds \\((nativeSettingsManager.experimentalConsoleHomeSounds(false).value as Bool) ? "on" : "off").")
""",
    """        NSLog("%@", "DIAGNOSTICS: console home on (main view).")
        NSLog("%@", "DIAGNOSTICS: console home sounds \\((nativeSettingsManager.experimentalConsoleHomeSounds(true).value as Bool) ? "on" : "off").")
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeAudio.swift",
    """        let value: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalConsoleHomeSounds", default: false).value""",
    """        let value: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalConsoleHomeSounds", default: true).value""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeAudio.swift",
    """    func refresh() {
        let now = enabled

        guard now != lastEnabled else { return }

        lastEnabled = now
        updateAmbience()
    }
""",
    """    func refresh() {
        let now = enabled

        if now != lastEnabled {
            lastEnabled = now
            updateAmbience()
            return
        }

        // iOS stops the engine on route changes (HDMI), interruptions and backgrounding.
        if now && ambienceHolders > 0 && padBuffer != nil && configured && !engine.isRunning {
            NSLog("%@", "DIAGNOSTICS: console home sounds restarted after iOS stopped the audio engine.")
            updateAmbience()
        }
    }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeAudio.swift",
    """        if !engine.isRunning {
            do {
                engine.prepare()""",
    """        if !engine.isRunning {
            // Players stopped with the engine; clear their state so they are scheduled again.
            effects.stop()
            pad.stop()

            do {
                engine.prepare()""",
)
assert_contains("src/MeloNX/MeloNX/Core/Controllers/Menu/MenuNavigator.swift", "ConsoleHomeBridge.shared.handleGuideButton()")
assert_absent("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalConsoleHome(false)")


# Patch 104: Fine Resolution Steps (MELONX_ADAPTIVE_FINE_STEPS, default off). 3.0 docked 1080p work.
# BOTW and AoC render at most 900p docked, so a 1080p TV wants exactly 1.2x. Adaptive Resolution
# stepped 1.0x -> 1.25x (1125p, 56% more pixels), which the build 138-140 logs show costs the frame
# rate (27.5 and 24.8 fps) and then blocks rises for 180 s. With the toggle on it steps 0.1x at a time:
# 1.1x (1.21x the pixels) and then 1.2x (1080p from 900p, 1.44x), each checked for 30 fps before the
# next, and drops back 0.1x at a time. Scales are rounded to 0.1x so repeated steps cannot drift.
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """        private const float Step = 0.25f;
""",
    """        private static float Step = 0.25f;
        private static bool _fineSteps;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            _boost = Environment.GetEnvironmentVariable("MELONX_RESOLUTION_BOOST") == "1";
""",
    """            _boost = Environment.GetEnvironmentVariable("MELONX_RESOLUTION_BOOST") == "1";
            _fineSteps = Environment.GetEnvironmentVariable("MELONX_ADAPTIVE_FINE_STEPS") == "1";
            Step = _fineSteps ? 0.1f : 0.25f;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: fine resolution steps={_fineSteps}{(_fineSteps ? " (0.1x steps; 1.2x is 1080p for 900p docked games)" : "")}.");
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """        private static void Apply(float scale, long now, string reason)
        {
            float previous = _appliedScale;
""",
    """        private static void Apply(float scale, long now, string reason)
        {
            if (_fineSteps)
            {
                scale = MathF.Round(scale * 10f) / 10f;
            }

            float previous = _appliedScale;
""",
)
add_experimental_toggle(
    "MELONX_ADAPTIVE_FINE_STEPS",
    "experimentalAdaptiveFineSteps",
    "Fine Resolution Steps",
    "dial.low",
    "Experimental: for Adaptive Resolution. Changes the resolution 0.1x at a time instead of 0.25x, so it can settle at 1.1x or 1.2x instead of jumping to 1.25x and losing frame rate. 1.2x is 1080p for games that render 900p docked, like Breath of the Wild. Set Resolution Scale to the highest you want to allow. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs", "Step = _fineSteps ? 0.1f : 0.25f;")


# Patch 105: Buffer Path Profile (MELONX_BUFFER_PATH_PROFILE, default off). 3.0 GPU-thread work.
# In build 139's BOTW log the GPU thread spent up to 120 ms of every second binding buffers, more
# than texture binding, but the profile only had one number for it. With the toggle on, the GPU-thread
# profile line splits buffer-commit for draws into index, vertex, transform feedback, storage, uniform,
# buffer textures and support buffer, and counts per second how many draws bound buffers and how
# often vertex, storage and uniform bindings had to be rebuilt rather than only synchronised. This is
# the data for the GPU-thread binding rewrite. Turns the GPU-thread profile on with it.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int TexturePoolSync = 10;
        private const int CategoryCount = 11;
""",
    """        public const int TexturePoolSync = 10;
        public const int BufferIndex = 11;
        public const int BufferVertex = 12;
        public const int BufferTransformFeedback = 13;
        public const int BufferStorage = 14;
        public const int BufferUniform = 15;
        public const int BufferTextures = 16;
        public const int BufferSupport = 17;
        private const int CategoryCount = 18;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int PoolSyncs = 6;
        private const int CounterCount = 7;
""",
    """        public const int PoolSyncs = 6;
        public const int BufferDraws = 7;
        public const int VertexRebinds = 8;
        public const int StorageRebinds = 9;
        public const int UniformRebinds = 10;
        private const int CounterCount = 11;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public static bool PoolCountersEnabled { get; private set; }
""",
    """        public static bool PoolCountersEnabled { get; private set; }

        public static bool BufferDetailEnabled { get; private set; }

        public static long BeginBuffer()
        {
            return BufferDetailEnabled ? Stopwatch.GetTimestamp() : 0;
        }

        /// <summary>
        /// Ends one buffer-commit step and starts the next.
        /// </summary>
        public static long StepBuffer(int category, long start)
        {
            if (start == 0)
            {
                return 0;
            }

            long now = Stopwatch.GetTimestamp();

            _ticks[category] += now - start;
            _counts[category]++;

            return now;
        }

        public static void CountBuffer(int counter, bool condition = true)
        {
            if (BufferDetailEnabled && condition)
            {
                _counters[counter]++;
            }
        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Enabled = profile || DetailEnabled || PoolCountersEnabled;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}, texture-pool-counters={PoolCountersEnabled}.");
""",
    """            BufferDetailEnabled = Environment.GetEnvironmentVariable("MELONX_BUFFER_PATH_PROFILE") == "1";
            Enabled = profile || DetailEnabled || PoolCountersEnabled || BufferDetailEnabled;
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: GPU profiling flags gpu-thread-profile={profile}, texture-path-timing={DetailEnabled}, texture-pool-counters={PoolCountersEnabled}, buffer-path-profile={BufferDetailEnabled}.");
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            if (DetailEnabled)
            {
                double bindings = Ms(TextureBindings);
""",
    """            if (BufferDetailEnabled)
            {
                report += $" Buffer path (ms per second): index={Ms(BufferIndex):F1}, vertex={Ms(BufferVertex):F1}, transform-feedback={Ms(BufferTransformFeedback):F1}, storage={Ms(BufferStorage):F1}, uniform={Ms(BufferUniform):F1}, buffer-textures={Ms(BufferTextures):F1}, support-buffer={Ms(BufferSupport):F1}; per second: draws={PerSecond(BufferDraws):F0}, vertex-rebinds={PerSecond(VertexRebinds):F0}, storage-rebinds={PerSecond(StorageRebinds):F0}, uniform-rebinds={PerSecond(UniformRebinds):F0}.";
            }

            if (DetailEnabled)
            {
                double bindings = Ms(TextureBindings);
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        private void CommitGraphicsBindingsUnprofiled(bool indexed)
        {
            BufferCache bufferCache = _channel.MemoryManager.Physical.BufferCache;
""",
    """        private void CommitGraphicsBindingsUnprofiled(bool indexed)
        {
            BufferCache bufferCache = _channel.MemoryManager.Physical.BufferCache;
            long bufferStep = GpuThreadProfiler.BeginBuffer();

            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.BufferDraws);
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            uint vbEnableMask = _vertexBuffersEnableMask;
""",
    """            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferIndex, bufferStep);
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VertexRebinds, _vertexBuffersDirty || _rebind);

            uint vbEnableMask = _vertexBuffersEnableMask;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            if (_transformFeedbackBuffersDirty || _rebind)
""",
    """            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferVertex, bufferStep);

            if (_transformFeedbackBuffersDirty || _rebind)
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            if (_gpStorageBuffersDirty || _rebind)
""",
    """            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferTransformFeedback, bufferStep);
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.StorageRebinds, _gpStorageBuffersDirty || _rebind);

            if (_gpStorageBuffersDirty || _rebind)
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            if (_gpUniformBuffersDirty || _rebind)
""",
    """            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferStorage, bufferStep);
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformRebinds, _gpUniformBuffersDirty || _rebind);

            if (_gpUniformBuffersDirty || _rebind)
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            CommitBufferTextureBindings(bufferCache);

            _rebind = false;

            _context.SupportBufferUpdater.Commit();
""",
    """            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferUniform, bufferStep);

            CommitBufferTextureBindings(bufferCache);

            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferTextures, bufferStep);

            _rebind = false;

            _context.SupportBufferUpdater.Commit();

            GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferSupport, bufferStep);
""",
)
add_experimental_toggle(
    "MELONX_BUFFER_PATH_PROFILE",
    "experimentalBufferPathProfile",
    "Buffer Path Profile",
    "chart.bar.doc.horizontal",
    "Diagnostics: splits the GPU thread's buffer-binding time into its parts (index, vertex, storage, uniform, buffer textures, support buffer) and counts how often each is rebuilt, every 5 seconds in the log. Used to target the next GPU-thread speed-ups. Costs a little CPU while on. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferSupport, bufferStep);")


# 3.0: Exit to Library with a TV connected.
# A game puts its own view on the external display (EmulationView), and the in-game Home menu's
# "Exit to Library" stopped the game without putting the home screen back there, so the TV kept the
# frozen game frame. The iPad's Console Home leaves the controller to the TV copy while a display is
# connected, so after exiting nothing took controller input. The iPad host now puts the TV home screen
# back whenever it reappears after a game, however the game ended.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    /// True while the iPad host is on screen, i.e. no game is running.
    var hostActive = false
""",
    """    /// True while the iPad host is on screen, i.e. no game is running.
    var hostActive = false

    /// Set when the host goes away for a game, so its return can restore the TV home screen.
    var gameShownSinceHost = false
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """struct ConsoleHomeHost: View {
    @Binding var selectedTab: Tab
""",
    """struct ConsoleHomeHost: View {
    @Binding var selectedTab: Tab
    @EnvironmentObject var ryujinxController: RyujinxController
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        .onAppear {
            // Back from a game (or app start): show the console again.
            bridge.hostActive = true
            bridge.iPadConsoleHidden = false
        }
        .onDisappear {
            bridge.hostActive = false
        }
""",
    """        .onAppear {
            // Back from a game (or app start): show the console again.
            bridge.hostActive = true
            bridge.iPadConsoleHidden = false

            if bridge.gameShownSinceHost {
                // The game left its own view on the TV; put the home screen back there.
                bridge.gameShownSinceHost = false
                Air.play(AnyView(AirplayView().environmentObject(ryujinxController)))
                NSLog("%@", "DIAGNOSTICS: console home restored on the TV after a game (display connected: \\(Air.shared.connected)).")
            }
        }
        .onDisappear {
            bridge.hostActive = false
            bridge.gameShownSinceHost = true
        }
""",
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", "console home restored on the TV after a game")

# Patch 107: finer texture path timing (part of the "Texture Path Timing" diagnostic, default off).
# 3.0 texture lookup rewrite, step 1. The build 141 Age of Calamity log shows texture-commit at
# 100-130 ms per second on the GPU thread, of which "pools" is 47-74 ms and slow lookups 34-44 ms,
# but neither is broken down further. With Texture Path Timing on, the pools step is split into
# finding the pools, the texture pool check and the sampler pool check, and the slow lookup into
# the sampler lookup, the texture lookup, the shader specialization check and the host bind, so the
# rewrite targets the part that costs the time. Diagnostic only: no behaviour change.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int BufferSupport = 17;
        private const int CategoryCount = 18;
""",
    """        public const int BufferSupport = 17;
        public const int PoolsGet = 18;
        public const int PoolsTextureCheck = 19;
        public const int PoolsSamplerCheck = 20;
        public const int SlowSampler = 21;
        public const int SlowTexture = 22;
        public const int SlowSpecCheck = 23;
        public const int SlowHostBind = 24;
        private const int CategoryCount = 25;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public static long BeginDetail()
        {
            return DetailEnabled ? Stopwatch.GetTimestamp() : 0;
        }
""",
    """        public static long BeginDetail()
        {
            return DetailEnabled ? Stopwatch.GetTimestamp() : 0;
        }

        /// <summary>
        /// Ends one texture-path step and starts the next (Texture Path Timing only).
        /// </summary>
        public static long StepDetail(int category, long start)
        {
            if (start == 0)
            {
                return 0;
            }

            long now = Stopwatch.GetTimestamp();

            _ticks[category] += now - start;
            _counts[category]++;

            return now;
        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """                report += $" Texture path timing (ms per second): slow-lookups={slowLookup:F1}, fast-path-sync={fastSync:F1}, handle-reads-and-checks={Math.Max(0, bindings - slowLookup - fastSync):F1}.";
""",
    """                report += $" Texture path timing (ms per second): slow-lookups={slowLookup:F1}, fast-path-sync={fastSync:F1}, handle-reads-and-checks={Math.Max(0, bindings - slowLookup - fastSync):F1}.";
                report += $" Texture pools split (ms per second): get-pools={Ms(PoolsGet):F1}, texture-pool-check={Ms(PoolsTextureCheck):F1}, sampler-pool-check={Ms(PoolsSamplerCheck):F1}; slow-lookup split: sampler={Ms(SlowSampler):F1}, texture={Ms(SlowTexture):F1}, spec-check={Ms(SlowSpecCheck):F1}, host-bind={Ms(SlowHostBind):F1}.";
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            long profilePools = _isCompute ? 0 : GpuThreadProfiler.Begin();

            (TexturePool texturePool, SamplerPool samplerPool) = GetPools();
""",
    """            long profilePools = _isCompute ? 0 : GpuThreadProfiler.Begin();
            long detailPools = _isCompute ? 0 : GpuThreadProfiler.BeginDetail();

            (TexturePool texturePool, SamplerPool samplerPool) = GetPools();
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            bool poolModified = false;

            if (texturePool != null)
            {
                int texturePoolSequence = texturePool.CheckModified();
""",
    """            bool poolModified = false;

            detailPools = GpuThreadProfiler.StepDetail(GpuThreadProfiler.PoolsGet, detailPools);

            if (texturePool != null)
            {
                int texturePoolSequence = texturePool.CheckModified();
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            if (samplerPool != null)
            {
                int samplerPoolSequence = samplerPool.CheckModified();
""",
    """            detailPools = GpuThreadProfiler.StepDetail(GpuThreadProfiler.PoolsTextureCheck, detailPools);

            if (samplerPool != null)
            {
                int samplerPoolSequence = samplerPool.CheckModified();
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """            GpuThreadProfiler.End(GpuThreadProfiler.TexturePools, profilePools);
""",
    """            GpuThreadProfiler.StepDetail(GpuThreadProfiler.PoolsSamplerCheck, detailPools);
            GpuThreadProfiler.End(GpuThreadProfiler.TexturePools, profilePools);
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                Sampler sampler = samplerPool?.Get(samplerId);

                ref readonly TextureDescriptor descriptor = ref texturePool.GetForBinding(textureId, sampler?.IsSrgb ?? true, out Texture texture);

                specStateMatches &= specState.MatchesTexture(stage, index, descriptor);
""",
    """                Sampler sampler = samplerPool?.Get(samplerId);

                long slowStep = GpuThreadProfiler.StepDetail(GpuThreadProfiler.SlowSampler, profileSlowLookup);

                ref readonly TextureDescriptor descriptor = ref texturePool.GetForBinding(textureId, sampler?.IsSrgb ?? true, out Texture texture);

                slowStep = GpuThreadProfiler.StepDetail(GpuThreadProfiler.SlowTexture, slowStep);

                specStateMatches &= specState.MatchesTexture(stage, index, descriptor);

                slowStep = GpuThreadProfiler.StepDetail(GpuThreadProfiler.SlowSpecCheck, slowStep);
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs",
    """                GpuThreadProfiler.End(GpuThreadProfiler.TextureSlowLookup, profileSlowLookup);
            }

            return specStateMatches;
        }
""",
    """                GpuThreadProfiler.StepDetail(GpuThreadProfiler.SlowHostBind, slowStep);
                GpuThreadProfiler.End(GpuThreadProfiler.TextureSlowLookup, profileSlowLookup);
            }

            return specStateMatches;
        }
""",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Image/TextureBindingsManager.cs", "GpuThreadProfiler.StepDetail(GpuThreadProfiler.SlowHostBind, slowStep);")

# Patch 108: Console Home always owns the controller (fix). Build 141 report: the controller still
# drives the old library behind Console Home. Each console screen decided for itself whether to
# take input (iPad only while no display is connected, TV only while its screen is up), so when
# both said no, the library underneath (always listening) won. Now the iPad host, which is on
# screen whenever no game runs, takes the controller at the highest priority and passes each
# press to the TV console while it is up, else to the iPad console. The old library only listens
# while it has been opened from Console Home (Library tab), and the Home button brings the
# console back as before. Logs which screen gets the controller.
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    /// Set when the host goes away for a game, so its return can restore the TV home screen.
    var gameShownSinceHost = false
""",
    """    /// Set when the host goes away for a game, so its return can restore the TV home screen.
    var gameShownSinceHost = false

    /// Controller handlers of the console screens on show. The TV one wins while it is up.
    private var tvNavigation: (token: UUID, handler: (MenuNavigation) -> Void)?
    private var iPadNavigation: (token: UUID, handler: (MenuNavigation) -> Void)?
    private var lastRouteTarget = ""

    func registerNavigation(_ token: UUID, external: Bool, handler: @escaping (MenuNavigation) -> Void) {
        if external {
            tvNavigation = (token, handler)
        } else {
            iPadNavigation = (token, handler)
        }
    }

    func unregisterNavigation(_ token: UUID) {
        if tvNavigation?.token == token {
            tvNavigation = nil
        }

        if iPadNavigation?.token == token {
            iPadNavigation = nil
        }
    }

    /// Sends a controller press to the console screen in use: the TV while it shows the home screen, else the iPad.
    func route(_ event: MenuNavigation) {
        let target = tvNavigation != nil ? "TV" : (iPadNavigation != nil ? "iPad" : "no")

        if target != lastRouteTarget {
            lastRouteTarget = target
            NSLog("%@", "DIAGNOSTICS: console home controller input goes to the \\(target) screen.")
        }

        (tvNavigation?.handler ?? iPadNavigation?.handler)?(event)
    }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        .onReceive(bridge.$requestedTab) { tab in
            guard let tab else { return }
""",
    """        .menuNavigation(isActive: !bridge.iPadConsoleHidden && hostEmulationStopped, priority: 1) { event in
            bridge.route(event)
        }
        .onReceive(bridge.$requestedTab) { tab in
            guard let tab else { return }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """            bridge.hostActive = false
            bridge.gameShownSinceHost = true
        }
    }
}
""",
    """            bridge.hostActive = false
            bridge.gameShownSinceHost = true
        }
    }

    private var hostEmulationStopped: Bool {
        if case .stopped = ryujinxController.isRunning {
            return true
        }

        return false
    }
}
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """        .menuNavigation(isActive: navigationActive, priority: 1) { event in
            navigate(event)
        }
        .onChange(of: navigationActive) { active in
""",
    """        .onAppear {
            ConsoleHomeBridge.shared.registerNavigation(navigationToken, external: isExternal) { event in
                guard navigationReady, emulationStopped else { return }

                navigate(event)
            }
        }
        .onDisappear {
            ConsoleHomeBridge.shared.unregisterNavigation(navigationToken)
        }
        .onChange(of: navigationActive) { active in
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift",
    """    @State private var navigationReady = false
""",
    """    @State private var navigationReady = false
    @State private var navigationToken = UUID()
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/GamesList/GamesListView.swift",
    """    private var isNavigable: Bool {
        activeSheet == nil && controllerEditor == nil
    }
""",
    """    private var isNavigable: Bool {
        // Console Home is the main view: the library only takes the controller once opened from it.
        activeSheet == nil && controllerEditor == nil && consoleBridge.iPadConsoleHidden
    }
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/GamesList/GamesListView.swift",
    """    @State var controllerEditor: GameInfo?
""",
    """    @State var controllerEditor: GameInfo?
    @ObservedObject var consoleBridge = ConsoleHomeBridge.shared
""",
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", "bridge.route(event)")
assert_absent("src/MeloNX/MeloNX/UI/Main/Console/ConsoleHomeView.swift", ".menuNavigation(isActive: navigationActive, priority: 1)")

# Patch 109: switch the profiling diagnostics off once (build 142). They already default to off,
# but once turned on they stay on, and at Breath of the Wild's draw rate (110-140k per second) the
# GPU-thread, texture-path and buffer-path timers cost an estimated 30-50 ms of GPU-thread time per
# second. On the first launch of this build every profiling diagnostic is set back to off; any can
# be turned on again in Settings for a test run. The frame-rate, frame-interval, GPU heartbeat and
# GC summary lines are not toggles and stay in the log.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    for env in environment { env.set() }
""",
    """    let diagnosticsResetKey = "melonxDiagnosticsOffOnce142"

    if !UserDefaults.standard.bool(forKey: diagnosticsResetKey) {
        let diagnosticKeys = [
            "experimentalGpuProfile",
            "experimentalTexturePathProfile",
            "experimentalPoolCounters",
            "experimentalBufferPathProfile",
            "experimentalGuestCpuProfile",
            "experimentalMetalShaderProfiler",
            "experimentalGcPauseLog",
            "experimentalLifecycleDiagnostics",
        ]
        let wereOn = diagnosticKeys.filter { UserDefaults.standard.bool(forKey: $0) }

        for key in diagnosticKeys {
            UserDefaults.standard.set(false, forKey: key)
        }

        UserDefaults.standard.set(true, forKey: diagnosticsResetKey)
        NSLog("%@", "DIAGNOSTICS: profiling diagnostics switched off once for this build (were on: \\(wereOn.isEmpty ? "none" : wereOn.joined(separator: ", "))).")
    }

    for env in environment { env.set() }
""",
)
assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", "melonxDiagnosticsOffOnce142")

# Patch 110: TV Output 1080p (MELONX_TV_OUTPUT_1080P, default off). On a 4K TV the game's view sits
# in a 3840x2160 window, so the Vulkan swapchain (sized by MoltenVK from the layer's bounds times
# its contents scale) is 4K: each frame is scaled from the game's ~900p-1080p image and written at
# 8.3 million pixels, 2.1x the iPad screen and 4x 1080p, with 4K swapchain images (33 MB each).
# The games render 1080p at most (1.2x of 900p), so that is upscaling work the TV can do for free.
# With the toggle on, the game view on an external display caps its contents scale so the
# swapchain is at most 1920x1080; the TV scales it to its panel. The iPad screen is unchanged.
# Logs the TV and output sizes.
replace_once(
    "src/MeloNX/MeloNX/UI/Emulation/Metal/MetalView.swift",
    """    override func didMoveToWindow() {
        super.didMoveToWindow()
        isMultipleTouchEnabled = true
        if window == nil { resetTouchTracking() }
        updateUnboundedPresentTargetFps()
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        updateUnboundedPresentTargetFps()
    }
""",
    """    override func didMoveToWindow() {
        super.didMoveToWindow()
        isMultipleTouchEnabled = true
        if window == nil { resetTouchTracking() }
        updateUnboundedPresentTargetFps()
        applyTvOutputCap()
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        updateUnboundedPresentTargetFps()
        applyTvOutputCap()
    }

    private var tvOutputCapped = false

    /// TV Output 1080p: on an external display larger than 1080p, render the output at 1080p and let the TV scale it.
    /// With the toggle off the view's scale is never touched.
    private func applyTvOutputCap() {
        guard let screen = window?.windowScene?.screen, bounds.width > 0, bounds.height > 0 else { return }

        let enabled = getenv("MELONX_TV_OUTPUT_1080P").map { String(cString: $0) == "1" } ?? false
        let external = Air.shared.airScreen.map { $0 === screen } ?? false
        let screenPixels = "\\(Int(bounds.width * screen.scale))x\\(Int(bounds.height * screen.scale))"

        if enabled && external {
            let scale = min(screen.scale, 1920 / bounds.width, 1080 / bounds.height)

            tvOutputCapped = true

            guard abs(contentScaleFactor - scale) > 0.001 else { return }

            contentScaleFactor = scale
            NSLog("%@", "DIAGNOSTICS: TV output \\(Int(bounds.width * scale))x\\(Int(bounds.height * scale)) for a \\(screenPixels) display (TV Output 1080p).")
        } else if tvOutputCapped {
            // Moved off the TV mid-game: back to the screen's own scale.
            tvOutputCapped = false
            contentScaleFactor = screen.scale
            NSLog("%@", "DIAGNOSTICS: TV output cap released; output back to \\(screenPixels).")
        }
    }
""",
)
add_experimental_toggle(
    "MELONX_TV_OUTPUT_1080P",
    "experimentalTvOutput1080p",
    "TV Output 1080p",
    "tv",
    "Experimental: on a 4K TV, sends the picture at 1080p and lets the TV upscale it, instead of upscaling every frame to 4K on the iPad. Games render 1080p at most, so this saves GPU time and memory with little or no visible difference. The iPad screen is unchanged. Applies to the next game launch.",
)
assert_contains("src/MeloNX/MeloNX/UI/Emulation/Metal/MetalView.swift", "let scale = min(screen.scale, 1920 / bounds.width, 1080 / bounds.height)")

# Patch 111: Fast Yield (MELONX_FAST_YIELD, default off). BOTW's guest CPU profile shows
# 100-130k SleepThread calls per second (guest spin-wait yields). Every yield takes the
# kernel-wide critical section (one Monitor shared by all four guest cores) and, on leaving it,
# runs a full thread selection over every core, even when the yielding thread is the only one
# at its priority on its core and the yield cannot change anything. With the toggle on, a plain
# yield (timeout 0) by a thread that is alone in its core's queue at its priority returns at
# once, as Horizon's own yield does. The check reads the queue without the lock: if another
# thread becomes ready at that moment, the spinning thread's next yield takes the full path.
# Load-balancing yields (-1, -2) and real sleeps are unchanged. When on, logs a yield breakdown
# every 5 seconds.
(ROOT / "src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs").write_text(
    """using Ryujinx.Common.Logging;
using System;
using System.Threading;

namespace Ryujinx.HLE.HOS.Kernel.Threading
{
    /// <summary>
    /// Experimental: skips no-op guest yields (MELONX_FAST_YIELD, default off) and reports yield counts.
    /// </summary>
    static class KernelYieldTuning
    {
        public static readonly bool Enabled = Environment.GetEnvironmentVariable("MELONX_FAST_YIELD") == "1";

        private static long _yields;
        private static long _skipped;
        private static long _loadBalancing;
        private static long _toAnyThread;
        private static long _sleeps;
        private static long _nextReportMs;
        private static int _announced;

        public static void CountSleep(long timeout)
        {
            if (Interlocked.Exchange(ref _announced, 1) == 0)
            {
                Logger.Notice.Print(LogClass.KernelScheduler, $"DIAGNOSTICS: kernel flags fast-yield={Enabled}.");
                _nextReportMs = Environment.TickCount64 + 5000;
            }

            if (!Enabled)
            {
                return;
            }

            switch (timeout)
            {
                case 0:
                    Interlocked.Increment(ref _yields);
                    break;
                case -1:
                    Interlocked.Increment(ref _loadBalancing);
                    break;
                case -2:
                    Interlocked.Increment(ref _toAnyThread);
                    break;
                default:
                    Interlocked.Increment(ref _sleeps);
                    break;
            }

            long now = Environment.TickCount64;
            long next = Volatile.Read(ref _nextReportMs);

            if (now >= next && Interlocked.CompareExchange(ref _nextReportMs, now + 5000, next) == next)
            {
                double seconds = Math.Max(1.0, now - next + 5000) / 1000.0;

                long yields = Interlocked.Exchange(ref _yields, 0);
                long skipped = Interlocked.Exchange(ref _skipped, 0);
                long loadBalancing = Interlocked.Exchange(ref _loadBalancing, 0);
                long toAnyThread = Interlocked.Exchange(ref _toAnyThread, 0);
                long sleeps = Interlocked.Exchange(ref _sleeps, 0);

                Logger.Notice.Print(LogClass.KernelScheduler,
                    $"DIAGNOSTICS: guest yields ({seconds:F1} s): yield/s={yields / seconds:F0} (skipped as no-op/s={skipped / seconds:F0}), " +
                    $"load-balancing-yield/s={loadBalancing / seconds:F0}, yield-to-any/s={toAnyThread / seconds:F0}, timed-sleep/s={sleeps / seconds:F0}.");
            }
        }

        /// <summary>
        /// True when a plain yield by this thread cannot switch threads: it is running and is the only
        /// thread scheduled at its priority on its core. Read without the critical section.
        /// </summary>
        public static bool TrySkipYield(KernelContext context, KThread thread)
        {
            if (thread.SchedFlags != ThreadSchedState.Running)
            {
                return false;
            }

            int core = thread.ActiveCore;
            int prio = thread.DynamicPriority;

            if ((uint)core >= (uint)KScheduler.CpuCoresCount || (uint)prio >= KScheduler.PrioritiesCount)
            {
                return false;
            }

            if (!context.PriorityQueue.IsOnlyScheduledThread(prio, core, thread))
            {
                return false;
            }

            Interlocked.Increment(ref _skipped);

            return true;
        }
    }
}
""",
    encoding="utf-8",
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KPriorityQueue.cs",
    """        private LinkedList<KThread> ScheduledQueue(int prio, int core)
        {""",
    """        /// <summary>
        /// Fast Yield: true when the thread is the only one scheduled at this priority on this core.
        /// Lock-free read; the answer can be stale by the time the caller acts on it.
        /// </summary>
        public bool IsOnlyScheduledThread(int prio, int core, KThread thread)
        {
            LinkedList<KThread> queue = ScheduledQueue(prio, core);

            return queue.Count == 1 && ReferenceEquals(queue.First?.Value, thread);
        }

        private LinkedList<KThread> ScheduledQueue(int prio, int core)
        {""",
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KScheduler.cs",
    """        public static void Yield(KernelContext context)
        {
            KThread currentThread = KernelStatic.GetCurrentThread();

            if (!currentThread.IsSchedulable)
            {
                return;
            }

            context.CriticalSection.Enter();""",
    """        public static void Yield(KernelContext context)
        {
            KThread currentThread = KernelStatic.GetCurrentThread();

            if (!currentThread.IsSchedulable)
            {
                return;
            }

            if (KernelYieldTuning.Enabled && KernelYieldTuning.TrySkipYield(context, currentThread))
            {
                return;
            }

            context.CriticalSection.Enter();""",
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/SupervisorCall/Syscall.cs",
    """        public void SleepThread(long timeout)
        {
            if (timeout < 1)""",
    """        public void SleepThread(long timeout)
        {
            KernelYieldTuning.CountSleep(timeout);

            if (timeout < 1)""",
)
add_experimental_toggle(
    "MELONX_FAST_YIELD",
    "experimentalFastYield",
    "Fast Yield",
    "arrow.uturn.forward",
    "Experimental: games call yield over 100,000 times a second while they wait. Each call locks the whole emulated kernel and reschedules all four CPU cores, even when there is no other thread to switch to. This returns at once in that case, as the Switch itself does, which saves CPU time and heat. Logs a yield breakdown every 5 seconds. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.HLE/HOS/Kernel/Threading/KScheduler.cs", "KernelYieldTuning.TrySkipYield(context, currentThread)")
assert_contains("src/Ryujinx.HLE/HOS/Kernel/SupervisorCall/Syscall.cs", "KernelYieldTuning.CountSleep(timeout);")

# Patch 112: MoltenVK library diagnostic. When Vulkan starts, log which MoltenVK file the process
# is using and its size, so a log shows whether a run used the stock library (about 4.97 MB once
# signed in the app) or the Own MoltenVK test IPA's build (about 5.2 MB or more). Log line only;
# no behavior change.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/MoltenVK/MVKInitialization.cs",
    """using Silk.NET.Core.Loader;
using Silk.NET.Vulkan;
using System;
""",
    """using Ryujinx.Common.Logging;
using Silk.NET.Core.Loader;
using Silk.NET.Vulkan;
using System;
using System.IO;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/MoltenVK/MVKInitialization.cs",
    """            vkSetMoltenVKConfigurationMVK(nint.Zero, config, configSize);
        }
""",
    """            vkSetMoltenVKConfigurationMVK(nint.Zero, config, configSize);

            LogLoadedLibrary();
        }

        // The stock library is 4,929,088 bytes in the source and 4,967,888 once signed in the app; the
        // Own MoltenVK build is about 5.2 MB or more (newer SDK and compiler).
        private const long OwnBuildMinimumSize = 5_100_000;

        [LibraryImport("libSystem.dylib", EntryPoint = "dlsym", StringMarshalling = StringMarshalling.Utf8)]
        private static partial nint MvkDlsym(nint handle, string symbol);

        [LibraryImport("libSystem.dylib", EntryPoint = "dladdr")]
        private static partial int MvkDladdr(nint address, out MvkDlInfo info);

        private struct MvkDlInfo
        {
            public nint FileName;
            public nint FileBase;
            public nint SymbolName;
            public nint SymbolAddress;
        }

        /// <summary>
        /// Logs which MoltenVK library file is loaded and its size (stock or the Own MoltenVK test build).
        /// </summary>
        private static void LogLoadedLibrary()
        {
            try
            {
                const nint RtldDefault = -2;

                nint symbol = MvkDlsym(RtldDefault, "vkGetMoltenVKConfigurationMVK");

                if (symbol == nint.Zero || MvkDladdr(symbol, out MvkDlInfo info) == 0 || info.FileName == nint.Zero)
                {
                    Logger.Notice.Print(LogClass.Gpu, "DIAGNOSTICS: MoltenVK library could not be located.");
                    return;
                }

                string path = Marshal.PtrToStringUTF8(info.FileName) ?? string.Empty;
                long size = File.Exists(path) ? new FileInfo(path).Length : -1;
                string build = size < 0 ? "size unknown" : size < OwnBuildMinimumSize ? "stock build" : "own build";

                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: MoltenVK library {Path.GetFileName(path)}, {size} bytes: {build}.");
            }
            catch (Exception ex)
            {
                Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: MoltenVK library check failed: {ex.Message}");
            }
        }
""",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/MoltenVK/MVKInitialization.cs", "DIAGNOSTICS: MoltenVK library {Path.GetFileName(path)}")

# Patch 113: Metal Shader Archive toggle (MELONX_METAL_ARCHIVE, default off). Read by the Own MoltenVK
# build (patch 0002 in scripts/moltenvk-patches): pipelines are looked up in a Metal binary archive in
# Library/Caches before compiling and added to it after. The stock MoltenVK ignores the variable.
# MoltenVK reads it once per app launch.
add_experimental_toggle(
    "MELONX_METAL_ARCHIVE",
    "experimentalMetalArchive",
    "Metal Shader Archive",
    "archivebox",
    "Experimental, Own MoltenVK test IPA only: saves compiled Metal pipelines to a cache and loads them from it next time, instead of compiling them again. The first run fills the cache; later runs should stutter less. The stock MoltenVK ignores this. Applies after restarting the app.",
)

# Patch 114: Skip Unchanged Buffer Binds (MELONX_SKIP_UNCHANGED_BINDS, default off). Binding any
# uniform or vertex buffer marks the whole set dirty, and the next draw looks up and rebinds every
# uniform buffer in every shader stage (or every vertex buffer). BOTW logs show about 100k uniform
# rebinds per second, the largest GPU-thread cost in that game. Games often bind the same memory again;
# with the toggle on, a bind of exactly the same range (and stride and divisor for vertex buffers) as
# the slot already holds leaves the set clean. Buffer data written in place is still synchronized on
# every draw, and buffer-cache changes still force a full rebind. With Buffer Path Profiling on, the
# report counts skipped binds per second.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int UniformRebinds = 10;
        private const int CounterCount = 11;
""",
    """        public const int UniformRebinds = 10;
        public const int UniformBindsSkipped = 11;
        public const int VertexBindsSkipped = 12;
        private const int CounterCount = 13;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "uniform-rebinds={PerSecond(UniformRebinds):F0}.\";",
    "uniform-rebinds={PerSecond(UniformRebinds):F0}, unchanged binds skipped: uniform={PerSecond(UniformBindsSkipped):F0}, vertex={PerSecond(VertexBindsSkipped):F0}.\";",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        public void SetVertexBuffer(int index, ulong gpuVa, ulong size, int stride, int divisor)
        {
            MultiRange range = _channel.MemoryManager.Physical.BufferCache.TranslateAndCreateBuffer(_channel.MemoryManager, gpuVa, size, BufferStage.VertexBuffer);
""",
    """        public void SetVertexBuffer(int index, ulong gpuVa, ulong size, int stride, int divisor)
        {
            MultiRange range = _channel.MemoryManager.Physical.BufferCache.TranslateAndCreateBuffer(_channel.MemoryManager, gpuVa, size, BufferStage.VertexBuffer);

            if (SkipUnchangedBinds &&
                !range.IsUnmapped &&
                (_vertexBuffersEnableMask & (1u << index)) != 0 &&
                _vertexBuffers[index].Stride == stride &&
                _vertexBuffers[index].Divisor == divisor &&
                _vertexBuffers[index].Range.Equals(range))
            {
                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VertexBindsSkipped);
                return;
            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            MultiRange range = _channel.MemoryManager.Physical.BufferCache.TranslateAndCreateBuffer(_channel.MemoryManager, gpuVa, size, BufferStageUtils.FromShaderStage(stage));

            _gpUniformBuffers[stage].SetBounds(index, range);
            _gpUniformBuffersDirty = true;
        }
""",
    """            MultiRange range = _channel.MemoryManager.Physical.BufferCache.TranslateAndCreateBuffer(_channel.MemoryManager, gpuVa, size, BufferStageUtils.FromShaderStage(stage));

            if (SkipUnchangedBinds)
            {
                ref BufferBounds current = ref _gpUniformBuffers[stage].Buffers[index];

                if (!range.IsUnmapped && current.Flags == BufferUsageFlags.None && current.Range.Equals(range))
                {
                    GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformBindsSkipped);
                    return;
                }
            }

            _gpUniformBuffers[stage].SetBounds(index, range);
            _gpUniformBuffersDirty = true;
        }

        /// <summary>
        /// Skip Unchanged Buffer Binds (MELONX_SKIP_UNCHANGED_BINDS, default off): a uniform or vertex buffer bind of exactly
        /// what the slot already holds does not mark the bindings dirty.
        /// </summary>
        private static readonly bool SkipUnchangedBinds = ReadSkipUnchangedBinds();

        private static bool ReadSkipUnchangedBinds()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_SKIP_UNCHANGED_BINDS") == "1";

            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: buffer flags skip-unchanged-binds={enabled}.");

            return enabled;
        }
""",
)
add_experimental_toggle(
    "MELONX_SKIP_UNCHANGED_BINDS",
    "experimentalSkipUnchangedBinds",
    "Skip Unchanged Buffer Binds",
    "arrow.triangle.2.circlepath",
    "Experimental: when a game binds the same uniform or vertex buffer memory that is already bound, don't rebind every buffer on the next draw. Uniform rebinds are the largest GPU-thread cost in BOTW. Buffer contents still update every draw. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "DIAGNOSTICS: buffer flags skip-unchanged-binds=")

# Patch 115: Per-Slot Uniform Rebinds (MELONX_PER_SLOT_UNIFORMS, default off). Binding one uniform
# buffer marks the whole graphics uniform set dirty, and the next draw looks up and rebinds every uniform
# buffer in every shader stage. Build 147 logs show about 120k such full rebinds per second in BOTW even
# with Skip Unchanged Buffer Binds on, because a draw usually changes one slot and keeps the rest. With the
# toggle on, the buffer manager remembers which slots changed since the last draw and binds only those;
# the other slots keep their host bindings and only have their data synchronized, exactly as on a draw
# where nothing changed. A shader change, a compute dispatch, a buffer-cache change or a channel switch
# still forces the full rebind, so every case upstream rebinds in full is unchanged.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int VertexBindsSkipped = 12;
        private const int CounterCount = 13;
""",
    """        public const int VertexBindsSkipped = 12;
        public const int UniformSlotRebinds = 13;
        public const int UniformSlotsBound = 14;
        private const int CounterCount = 15;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    "unchanged binds skipped: uniform={PerSecond(UniformBindsSkipped):F0}, vertex={PerSecond(VertexBindsSkipped):F0}.\";",
    "unchanged binds skipped: uniform={PerSecond(UniformBindsSkipped):F0}, vertex={PerSecond(VertexBindsSkipped):F0}, per-slot uniform rebinds={PerSecond(UniformSlotRebinds):F0} ({PerSecond(UniformSlotsBound):F0} slots bound).\";",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        private bool _gpStorageBuffersDirty;
        private bool _gpUniformBuffersDirty;
""",
    """        private bool _gpStorageBuffersDirty;
        private bool _gpUniformBuffersDirty;

        // Per-Slot Uniform Rebinds: slots changed per graphics stage since the last commit, and whether the
        // shader's uniform bindings changed (which always needs the full rebind).
        private readonly uint[] _gpUniformDirtySlots = new uint[Constants.ShaderStages];
        private bool _gpUniformBindingsChanged = true;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            _gpUniformBuffers[stage].SetBounds(index, range);
            _gpUniformBuffersDirty = true;
        }
""",
    """            _gpUniformBuffers[stage].SetBounds(index, range);
            _gpUniformBuffersDirty = true;
            _gpUniformDirtySlots[stage] |= 1u << index;
        }

        /// <summary>
        /// Per-Slot Uniform Rebinds (MELONX_PER_SLOT_UNIFORMS, default off): when only some graphics uniform buffer slots
        /// changed since the last draw, bind only those slots.
        /// </summary>
        private static readonly bool PerSlotUniforms = ReadPerSlotUniforms();

        private static bool ReadPerSlotUniforms()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_PER_SLOT_UNIFORMS") == "1";

            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: buffer flags per-slot-uniforms={enabled}.");

            return enabled;
        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                _gpUniformBuffers[i].SetBindings(bindings.ConstantBufferBindings[i]);
            }

            _gpStorageBuffersDirty = true;
            _gpUniformBuffersDirty = true;
""",
    """                _gpUniformBuffers[i].SetBindings(bindings.ConstantBufferBindings[i]);
            }

            _gpStorageBuffersDirty = true;
            _gpUniformBuffersDirty = true;
            _gpUniformBindingsChanged = true;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformRebinds, _gpUniformBuffersDirty || _rebind);

            if (_gpUniformBuffersDirty || _rebind)
            {
                _gpUniformBuffersDirty = false;

                BindBuffers(bufferCache, _gpUniformBuffers, isStorage: false);
            }
            else
            {
                UpdateBuffers(_gpUniformBuffers);
            }
""",
    """            bool uniformFullRebind = _rebind || (_gpUniformBuffersDirty && (!PerSlotUniforms || _gpUniformBindingsChanged));

            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformRebinds, uniformFullRebind);

            if (uniformFullRebind)
            {
                _gpUniformBuffersDirty = false;

                BindBuffers(bufferCache, _gpUniformBuffers, isStorage: false);
            }
            else if (_gpUniformBuffersDirty)
            {
                _gpUniformBuffersDirty = false;

                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformSlotRebinds);

                BindChangedUniformSlots(bufferCache);
            }
            else
            {
                UpdateBuffers(_gpUniformBuffers);
            }

            _gpUniformBindingsChanged = false;
            Array.Clear(_gpUniformDirtySlots);
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """        /// <summary>
        /// Bind respective buffer bindings on the host API.
        /// </summary>
        /// <param name="ranges">Host buffers to bind, with their offsets and sizes</param>
""",
    """        /// <summary>
        /// Per-Slot Uniform Rebinds: binds only the graphics uniform buffer slots that changed since the last commit.
        /// Unchanged slots keep their host bindings and only have their data synchronized, as on a clean draw.
        /// </summary>
        /// <param name="bufferCache">Buffer cache holding the buffers for the specified ranges</param>
        private void BindChangedUniformSlots(BufferCache bufferCache)
        {
            int rangesCount = 0;

            Span<BufferAssignment> ranges = _ranges;

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                int stageIndex = (int)stage - 1;
                ref BuffersPerStage buffers = ref _gpUniformBuffers[stageIndex];
                uint dirtySlots = _gpUniformDirtySlots[stageIndex];
                BufferStage bufferStage = BufferStageUtils.FromShaderStage(stage);

                for (int index = 0; index < buffers.Count; index++)
                {
                    ref BufferDescriptor bindingInfo = ref buffers.Bindings[index];

                    BufferBounds bounds = buffers.Buffers[bindingInfo.Slot];

                    if (bounds.IsUnmapped)
                    {
                        continue;
                    }

                    if ((dirtySlots & (1u << bindingInfo.Slot)) != 0)
                    {
                        GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformSlotsBound);
                        ranges[rangesCount++] = new BufferAssignment(bindingInfo.Binding, bufferCache.GetBufferRange(bounds.Range, bufferStage));
                    }
                    else
                    {
                        bufferCache.SynchronizeBufferRange(bounds.Range);
                    }
                }
            }

            if (rangesCount != 0)
            {
                SetHostBuffers(ranges, rangesCount, isStorage: false);
            }
        }

        /// <summary>
        /// Bind respective buffer bindings on the host API.
        /// </summary>
        /// <param name="ranges">Host buffers to bind, with their offsets and sizes</param>
""",
)
add_experimental_toggle(
    "MELONX_PER_SLOT_UNIFORMS",
    "experimentalPerSlotUniforms",
    "Per-Slot Uniform Rebinds",
    "square.grid.3x3.middle.filled",
    "Experimental: when a game changes one uniform buffer between draws, rebind only that buffer instead of every uniform buffer in every shader stage. Shader changes and compute work still rebind everything. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "DIAGNOSTICS: buffer flags per-slot-uniforms=")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "BindChangedUniformSlots(bufferCache);")

# Patch 116: Sustained Resolution (MELONX_SUSTAINED_RESOLUTION, default off). In build 145 BOTW climbed
# to 2.0x with Headroom Boost while the iPad was cool, reached thermal state Serious after about 8 minutes
# and then dropped straight to 1.0x for the rest of the session. With the toggle on (and Adaptive
# Resolution on), adaptive resolution aims for the highest level the device can hold:
# - at Fair it stops rising (heat is building), so it doesn't climb into a level it can't sustain;
# - on reaching Serious it remembers the level that overheated and caps the rest of the session two steps
#   below it, then steps down one step at a time (every 8 s) instead of jumping to the floor;
# - at Critical it still goes straight to the floor, as before.
# - after 5 minutes back at Nominal, the cap rises one step.
# Frame-rate-driven steps (down when below 30 fps, up after 20 s at 30 fps) work as before, within the cap.
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """        private static bool _started;
        private static float _configuredScale;
""",
    """        // Sustained Resolution: cap learned from the level that reached thermal state Serious (session only).
        private static bool _sustained;
        private static float _sustainedCap = float.MaxValue;
        private static int _lastThermalState = ThermalGuard.Unknown;
        private static long _nominalSince;

        private static bool _started;
        private static float _configuredScale;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            _boost = Environment.GetEnvironmentVariable("MELONX_RESOLUTION_BOOST") == "1";
""",
    """            _boost = Environment.GetEnvironmentVariable("MELONX_RESOLUTION_BOOST") == "1";
            _sustained = Environment.GetEnvironmentVariable("MELONX_SUSTAINED_RESOLUTION") == "1";
            _sustainedCap = float.MaxValue;
            _lastThermalState = ThermalGuard.Unknown;
            _nominalSince = 0;

            if (_sustained && Enabled)
            {
                ThermalGuard.StartPolling();
            }

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: sustained resolution={_sustained}{(_sustained ? (Enabled ? " (no rises at Fair; at Serious, cap 2 steps below the level that overheated and step down gradually)" : " (has no effect without Adaptive Resolution)") : "")}.");
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """        private static float GetCeiling()
        {
            float ceiling = _configuredScale + (BoostAllowed ? BoostRange : 0f);

            if (ThermalGuard.Enabled)
""",
    """        private static float GetCeiling()
        {
            float ceiling = _configuredScale + (BoostAllowed ? BoostRange : 0f);

            if (_sustained)
            {
                int state = ThermalGuard.State;

                if (state >= ThermalGuard.Critical)
                {
                    return GetFloor();
                }

                return Math.Max(GetFloor(), Math.Min(ceiling, _sustainedCap));
            }

            if (ThermalGuard.Enabled)
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            double low = _targetFps * LowFraction;
            double high = _targetFps * HighFraction;
            float ceiling = GetCeiling();
            float floor = GetFloor();
""",
    """            double low = _targetFps * LowFraction;
            double high = _targetFps * HighFraction;

            int thermalState = ThermalGuard.State;

            if (_sustained)
            {
                if (thermalState >= ThermalGuard.Serious && _lastThermalState < ThermalGuard.Serious)
                {
                    float cap = Math.Max(GetFloor(), _appliedScale - 2 * Step);

                    if (cap < _sustainedCap)
                    {
                        _sustainedCap = cap;
                        Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: sustained resolution: {_appliedScale:0.00}x reached thermal state {ThermalGuard.Describe(thermalState)}; capping this session at {cap:0.00}x.");
                    }
                }

                _lastThermalState = thermalState;

                // After 5 minutes back at Nominal, relax the cap by one step.
                if (thermalState == ThermalGuard.Nominal && _sustainedCap != float.MaxValue)
                {
                    if (_nominalSince == 0)
                    {
                        _nominalSince = now;
                    }
                    else if (Seconds(_nominalSince, now) >= 300)
                    {
                        _sustainedCap += Step;
                        _nominalSince = now;
                        Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: sustained resolution: 5 minutes at Nominal; cap raised to {_sustainedCap:0.00}x.");
                    }
                }
                else
                {
                    _nominalSince = 0;
                }
            }

            float ceiling = GetCeiling();
            float floor = GetFloor();
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            if (_appliedScale > ceiling)
            {
                Apply(ceiling, now, $"thermal state {ThermalGuard.Describe(ThermalGuard.State)} lowers the ceiling");
                return;
            }
""",
    """            if (_appliedScale > ceiling)
            {
                if (_sustained && thermalState < ThermalGuard.Critical)
                {
                    // Step down gradually towards the sustained cap instead of jumping.
                    if (Seconds(_lastChange, now) >= MinChangeIntervalSeconds)
                    {
                        Apply(Math.Max(ceiling, _appliedScale - Step), now, $"stepping down to the sustained cap {ceiling:0.00}x");
                    }

                    return;
                }

                Apply(ceiling, now, $"thermal state {ThermalGuard.Describe(ThermalGuard.State)} lowers the ceiling");
                return;
            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs",
    """            else if (settled && _high >= HighWindowsToStepUp && _appliedScale < ceiling && now >= _upHeldUntil)
""",
    """            else if (settled && _high >= HighWindowsToStepUp && _appliedScale < ceiling && now >= _upHeldUntil && !(_sustained && thermalState >= ThermalGuard.Fair))
""",
)
add_experimental_toggle(
    "MELONX_SUSTAINED_RESOLUTION",
    "experimentalSustainedResolution",
    "Sustained Resolution",
    "thermometer.medium",
    "Experimental, needs Adaptive Resolution: aim for the highest resolution the iPad can hold without overheating. Stops raising resolution once the iPad is warm, and if it gets hot, caps the session a little below the level that overheated and steps down gradually instead of dropping to 1x. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Gpu/AdaptiveResolution.cs", "DIAGNOSTICS: sustained resolution=")

# Patch 117: Headroom Diagnostics (MELONX_HEADROOM_DIAG, default off). One log line every 5 seconds with
# the costs the 3.0 headroom work needs measured before anything else is changed:
# - busy-wait time per site (ms per second): the vsync loop's final spin, GPU query result waits, and the
#   GPU thread waiting on the render thread for a resource or a compiled program;
# - memory-tracking events per second: guest faults on protected pages (signal handler) and host-side checks;
# - audio mixing (DSP) time per second;
# - GPU command buffer submits and batched pipeline barriers per second;
# - frame-interval spread: how many presented frames took about 16, 33, 50, 67-100 or over 100 ms, which shows
#   uneven pacing at 30 fps even when the average is 30.
# With the toggle off, each hook is one static bool check.
(ROOT / "src/Ryujinx.Common/HeadroomDiagnostics.cs").write_text(
    """using Ryujinx.Common.Logging;
using System;
using System.Diagnostics;
using System.Threading;

namespace Ryujinx.Common
{
    /// <summary>
    /// Headroom Diagnostics (MELONX_HEADROOM_DIAG, default off): busy-wait time, memory-tracking events, audio DSP time,
    /// GPU submits and barriers, and frame-interval spread, logged every 5 seconds.
    /// </summary>
    public static class HeadroomDiagnostics
    {
        public const int SpinVsync = 0;
        public const int SpinGpuQuery = 1;
        public const int SpinResource = 2;
        public const int SpinProgram = 3;
        private const int SpinSites = 4;

        private static readonly string[] _spinNames = ["vsync", "gpu-query", "resource", "program"];

        private const int ReportIntervalMs = 5000;

        public static readonly bool Enabled = ReadEnabled();

        private static readonly long[] _spinTicks = new long[SpinSites];
        private static readonly long[] _spinWaits = new long[SpinSites];
        private static readonly long[] _frameBuckets = new long[5];

        private static long _guestFaults;
        private static long _hostTrackingEvents;
        private static long _audioNs;
        private static long _audioRenders;
        private static long _submits;
        private static long _barriers;
        private static long _lastPresent;
        private static long _lastReport;
        private static Timer _timer;

        private static bool ReadEnabled()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_HEADROOM_DIAG") == "1";

            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: headroom diagnostics={enabled}{(enabled ? " (busy-wait, memory tracking, audio, GPU submit and frame-interval report every 5 s)" : "")}.");

            if (enabled)
            {
                _lastReport = Stopwatch.GetTimestamp();
                _timer = new Timer(Report, null, ReportIntervalMs, ReportIntervalMs);
            }

            return enabled;
        }

        public static long BeginSpin()
        {
            return Enabled ? Stopwatch.GetTimestamp() : 0;
        }

        public static void EndSpin(int site, long start)
        {
            if (start != 0)
            {
                Interlocked.Add(ref _spinTicks[site], Stopwatch.GetTimestamp() - start);
                Interlocked.Increment(ref _spinWaits[site]);
            }
        }

        public static void CountTrackingEvent(bool guest)
        {
            if (Enabled)
            {
                if (guest)
                {
                    Interlocked.Increment(ref _guestFaults);
                }
                else
                {
                    Interlocked.Increment(ref _hostTrackingEvents);
                }
            }
        }

        public static void AddAudio(long nanoseconds)
        {
            if (Enabled)
            {
                Interlocked.Add(ref _audioNs, nanoseconds);
                Interlocked.Increment(ref _audioRenders);
            }
        }

        public static void CountSubmit()
        {
            if (Enabled)
            {
                Interlocked.Increment(ref _submits);
            }
        }

        public static void CountBarrier()
        {
            if (Enabled)
            {
                Interlocked.Increment(ref _barriers);
            }
        }

        public static void OnPresent()
        {
            if (!Enabled)
            {
                return;
            }

            long now = Stopwatch.GetTimestamp();
            long last = Interlocked.Exchange(ref _lastPresent, now);

            if (last == 0)
            {
                return;
            }

            double ms = (now - last) * 1000.0 / Stopwatch.Frequency;

            int bucket = ms switch
            {
                < 25 => 0,
                < 42 => 1,
                < 58 => 2,
                < 100 => 3,
                _ => 4,
            };

            Interlocked.Increment(ref _frameBuckets[bucket]);
        }

        private static void Report(object _)
        {
            long now = Stopwatch.GetTimestamp();
            double seconds = Math.Max(0.001, (now - Interlocked.Exchange(ref _lastReport, now)) / (double)Stopwatch.Frequency);

            System.Text.StringBuilder spins = new();

            for (int i = 0; i < SpinSites; i++)
            {
                long ticks = Interlocked.Exchange(ref _spinTicks[i], 0);
                long waits = Interlocked.Exchange(ref _spinWaits[i], 0);

                if (spins.Length != 0)
                {
                    spins.Append(", ");
                }

                spins.Append($"{_spinNames[i]}={ticks * 1000.0 / Stopwatch.Frequency / seconds:F1} ({waits / seconds:F0} waits)");
            }

            long guestFaults = Interlocked.Exchange(ref _guestFaults, 0);
            long hostEvents = Interlocked.Exchange(ref _hostTrackingEvents, 0);
            long audioNs = Interlocked.Exchange(ref _audioNs, 0);
            long audioRenders = Interlocked.Exchange(ref _audioRenders, 0);
            long submits = Interlocked.Exchange(ref _submits, 0);
            long barriers = Interlocked.Exchange(ref _barriers, 0);

            long[] frames = new long[_frameBuckets.Length];

            for (int i = 0; i < frames.Length; i++)
            {
                frames[i] = Interlocked.Exchange(ref _frameBuckets[i], 0);
            }

            long totalFrames = Math.Max(1, frames[0] + frames[1] + frames[2] + frames[3] + frames[4]);

            Logger.Notice.Print(LogClass.Application,
                $"DIAGNOSTICS: headroom (per second over {seconds:F1} s): busy-wait ms {spins}; " +
                $"memory tracking guest-faults={guestFaults / seconds:F0}, host-checks={hostEvents / seconds:F0}; " +
                $"audio DSP={audioNs / 1_000_000.0 / seconds:F1} ms ({audioRenders / seconds:F0} renders); " +
                $"GPU submits={submits / seconds:F0}, batched barriers={barriers / seconds:F0}; " +
                $"frame intervals: ~16 ms={frames[0]}, ~33 ms={frames[1]}, ~50 ms={frames[2]}, 58-100 ms={frames[3]}, over 100 ms={frames[4]} " +
                $"({frames[1] * 100.0 / totalFrames:F0}% on time at 30 fps).");
        }
    }
}
""",
    encoding="utf-8",
)
# Busy-wait sites.
replace_once(
    "src/Ryujinx.HLE/HOS/Services/SurfaceFlinger/SurfaceFlinger.cs",
    """                        if (diff < _spinTicks)
                        {
                            PreciseSleepHelper.SpinWaitUntilTimePoint(PerformanceCounter.ElapsedTicks + diff);
                        }
""",
    """                        if (diff < _spinTicks)
                        {
                            long spinStart = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();
                            PreciseSleepHelper.SpinWaitUntilTimePoint(PerformanceCounter.ElapsedTicks + diff);
                            Ryujinx.Common.HeadroomDiagnostics.EndSpin(Ryujinx.Common.HeadroomDiagnostics.SpinVsync, spinStart);
                        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Queries/BufferedQuery.cs",
    """                long startTicks = Stopwatch.GetTimestamp();
                SpinWait spinWait = new();

                while (WaitingForValue(data = Marshal.ReadInt64(_bufferMap)))
                {
                    if (Stopwatch.GetElapsedTime(startTicks).TotalMilliseconds >= MaxQueryRetries)
                    {
                        Logger.Error?.Print(LogClass.Gpu, $"Error: Query result {_type} timed out. Took more than {MaxQueryRetries}ms.");
                        return 0;
                    }

                    spinWait.SpinOnce(-1);
                }
""",
    """                long startTicks = Stopwatch.GetTimestamp();
                SpinWait spinWait = new();
                bool waited = false;

                while (WaitingForValue(data = Marshal.ReadInt64(_bufferMap)))
                {
                    waited = true;

                    if (Stopwatch.GetElapsedTime(startTicks).TotalMilliseconds >= MaxQueryRetries)
                    {
                        Logger.Error?.Print(LogClass.Gpu, $"Error: Query result {_type} timed out. Took more than {MaxQueryRetries}ms.");
                        return 0;
                    }

                    spinWait.SpinOnce(-1);
                }

                if (waited && Ryujinx.Common.HeadroomDiagnostics.Enabled)
                {
                    Ryujinx.Common.HeadroomDiagnostics.EndSpin(Ryujinx.Common.HeadroomDiagnostics.SpinGpuQuery, startTicks);
                }
""",
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedHelpers.cs",
    """        public static void SpinUntilNonNull<T>(ref T obj) where T : class
        {
            Span<SpinWait> spinWait = stackalloc SpinWait[1];

            while (obj == null)
            {
                spinWait[0].SpinOnce(-1);
            }
        }

        public static void SpinUntilExchange(ref int target, int value, int comparand)
        {
            Span<SpinWait> spinWait = stackalloc SpinWait[1];

            while (Interlocked.CompareExchange(ref target, value, comparand) != comparand)
            {
                spinWait[0].SpinOnce(-1);
            }
        }
""",
    """        public static void SpinUntilNonNull<T>(ref T obj) where T : class
        {
            if (obj != null)
            {
                return;
            }

            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (obj == null)
            {
                spinWait[0].SpinOnce(-1);
            }

            Ryujinx.Common.HeadroomDiagnostics.EndSpin(Ryujinx.Common.HeadroomDiagnostics.SpinResource, start);
        }

        public static void SpinUntilExchange(ref int target, int value, int comparand)
        {
            if (Interlocked.CompareExchange(ref target, value, comparand) == comparand)
            {
                return;
            }

            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (Interlocked.CompareExchange(ref target, value, comparand) != comparand)
            {
                spinWait[0].SpinOnce(-1);
            }

            Ryujinx.Common.HeadroomDiagnostics.EndSpin(Ryujinx.Common.HeadroomDiagnostics.SpinResource, start);
        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/Resources/ProgramQueue.cs",
    """        public void WaitForProgram(ThreadedProgram program)
        {
            Span<SpinWait> spinWait = stackalloc SpinWait[1];

            while (!program.Compiled)
            {
                ProcessQueue();

                if (!program.Compiled)
                {
                    spinWait[0].SpinOnce(-1);
                }
            }
        }
""",
    """        public void WaitForProgram(ThreadedProgram program)
        {
            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = program.Compiled ? 0 : Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (!program.Compiled)
            {
                ProcessQueue();

                if (!program.Compiled)
                {
                    spinWait[0].SpinOnce(-1);
                }
            }

            Ryujinx.Common.HeadroomDiagnostics.EndSpin(Ryujinx.Common.HeadroomDiagnostics.SpinProgram, start);
        }
""",
)
# Memory tracking events.
replace_once(
    "src/Ryujinx.Memory/Tracking/MemoryTracking.cs",
    """            // Look up the virtual region using the region list.
            // Signal up the chain to relevant handles.

            bool shouldThrow = false;
""",
    """            // Look up the virtual region using the region list.
            // Signal up the chain to relevant handles.

            Ryujinx.Common.HeadroomDiagnostics.CountTrackingEvent(guest);

            bool shouldThrow = false;
""",
)
# Audio DSP time.
replace_once(
    "src/Ryujinx.Audio/Renderer/Dsp/AudioProcessor.cs",
    """                    long elapsedTime = endTicks - startTicks;
""",
    """                    long elapsedTime = endTicks - startTicks;

                    Ryujinx.Common.HeadroomDiagnostics.AddAudio(elapsedTime);
""",
)
# GPU submits and barriers.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/CommandBufferPool.cs",
    """                            _api.QueueSubmit(_queue, 1, in sInfo, entry.Fence.GetUnsafe()).ThrowOnError();
""",
    """                            _api.QueueSubmit(_queue, 1, in sInfo, entry.Fence.GetUnsafe()).ThrowOnError();
                            Ryujinx.Common.HeadroomDiagnostics.CountSubmit();
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/BarrierBatch.cs",
    """                    _gd.Api.CmdPipelineBarrier(
                        cbs.CommandBuffer,
                        srcStageFlags,
""",
    """                    Ryujinx.Common.HeadroomDiagnostics.CountBarrier();

                    _gd.Api.CmdPipelineBarrier(
                        cbs.CommandBuffer,
                        srcStageFlags,
""",
)
# Frame intervals.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            _gd.RegisterPresentationTexture(view);
            _gd.PipelineInternal.AutoFlush.Present();
""",
    """            _gd.RegisterPresentationTexture(view);
            _gd.PipelineInternal.AutoFlush.Present();
            Ryujinx.Common.HeadroomDiagnostics.OnPresent();
""",
)
add_experimental_toggle(
    "MELONX_HEADROOM_DIAG",
    "experimentalHeadroomDiagnostics",
    "Headroom Diagnostics",
    "gauge.with.dots.needle.33percent",
    "Diagnostics: every 5 seconds, log busy-wait time, memory-tracking faults, audio mixing time, GPU submits and how evenly frames are paced. Small overhead; turn off for normal play. Relaunch the app after changing it.",
)
assert_contains("src/Ryujinx.Common/HeadroomDiagnostics.cs", "DIAGNOSTICS: headroom diagnostics=")
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "HeadroomDiagnostics.OnPresent();")

# Patch 118: Sleep While Waiting (MELONX_SLEEP_WAITS, default off). Several emulator waits busy-loop on a
# CPU core until something happens: the GPU thread waiting for a GPU query result (occlusion queries) or for
# the render thread to create a resource or compile a program, and the vsync loop's final stretch before each
# 60 Hz tick. A busy loop keeps a fast core at full power doing nothing, which is heat the iPad then can't
# spend on resolution. With the toggle on, each of these waits still spins for its first 0.1 ms (most waits
# end sooner, so their latency is unchanged), then sleeps in short (about 0.05 ms) steps; the vsync loop
# sleeps until about 0.06 ms before the tick instead of spinning for up to 2 ms. Headroom Diagnostics shows
# the busy-wait time per site with the toggle off and on.
(ROOT / "src/Ryujinx.Common/SleepWaits.cs").write_text(
    """using Ryujinx.Common.Logging;
using Ryujinx.Common.PreciseSleep;
using System;
using System.Diagnostics;
using System.Threading;

namespace Ryujinx.Common
{
    /// <summary>
    /// Sleep While Waiting (MELONX_SLEEP_WAITS, default off): busy-waits spin for 0.1 ms, then sleep in short steps.
    /// </summary>
    public static class SleepWaits
    {
        private const long SleepStepNanoseconds = 50_000;
        private const long VsyncSpinNanoseconds = 60_000;

        private static readonly long _spinLimitTicks = Stopwatch.Frequency / 10_000; // 0.1 ms

        public static readonly bool Enabled = ReadEnabled();

        private static bool ReadEnabled()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_SLEEP_WAITS") == "1";

            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: sleep while waiting={enabled}{(enabled ? " (busy-waits spin 0.1 ms, then sleep in 0.05 ms steps)" : "")}.");

            return enabled;
        }

        /// <summary>
        /// Start time for a wait, or 0 when the toggle is off.
        /// </summary>
        public static long Begin()
        {
            return Enabled ? Stopwatch.GetTimestamp() : 0;
        }

        /// <summary>
        /// Sleeps for a short step if the wait that started at <paramref name="start"/> has spun for longer than 0.1 ms.
        /// </summary>
        /// <returns>True if it slept, false if the caller should spin as usual</returns>
        public static bool TrySleep(long start)
        {
            if (start == 0 || Stopwatch.GetTimestamp() - start < _spinLimitTicks)
            {
                return false;
            }

            Nanosleep.Sleep(SleepStepNanoseconds);

            return true;
        }

        /// <summary>
        /// Waits until <paramref name="timePoint"/> (in <see cref="PerformanceCounter"/> ticks), sleeping until shortly before it.
        /// </summary>
        public static void SleepUntilTimePoint(long timePoint)
        {
            long now;

            while ((now = PerformanceCounter.ElapsedTicks) < timePoint)
            {
                long remainingNs = (timePoint - now) * 1_000_000 / PerformanceCounter.TicksPerMillisecond;

                if (remainingNs > VsyncSpinNanoseconds)
                {
                    Nanosleep.Sleep(remainingNs - VsyncSpinNanoseconds / 2);
                }
                else
                {
                    Thread.SpinWait(5);
                }
            }
        }
    }
}
""",
    encoding="utf-8",
)
replace_once(
    "src/Ryujinx.HLE/HOS/Services/SurfaceFlinger/SurfaceFlinger.cs",
    """                            PreciseSleepHelper.SpinWaitUntilTimePoint(PerformanceCounter.ElapsedTicks + diff);
                            Ryujinx.Common.HeadroomDiagnostics.EndSpin(""",
    """                            if (Ryujinx.Common.SleepWaits.Enabled)
                            {
                                Ryujinx.Common.SleepWaits.SleepUntilTimePoint(PerformanceCounter.ElapsedTicks + diff);
                            }
                            else
                            {
                                PreciseSleepHelper.SpinWaitUntilTimePoint(PerformanceCounter.ElapsedTicks + diff);
                            }

                            Ryujinx.Common.HeadroomDiagnostics.EndSpin(""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Queries/BufferedQuery.cs",
    """                        Logger.Error?.Print(LogClass.Gpu, $"Error: Query result {_type} timed out. Took more than {MaxQueryRetries}ms.");
                        return 0;
                    }

                    spinWait.SpinOnce(-1);
                }

                if (waited &&""",
    """                        Logger.Error?.Print(LogClass.Gpu, $"Error: Query result {_type} timed out. Took more than {MaxQueryRetries}ms.");
                        return 0;
                    }

                    if (!Ryujinx.Common.SleepWaits.Enabled || !Ryujinx.Common.SleepWaits.TrySleep(startTicks))
                    {
                        spinWait.SpinOnce(-1);
                    }
                }

                if (waited &&""",
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedHelpers.cs",
    """            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (obj == null)
            {
                spinWait[0].SpinOnce(-1);
            }
""",
    """            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();
            long sleepStart = Ryujinx.Common.SleepWaits.Begin();

            while (obj == null)
            {
                if (!Ryujinx.Common.SleepWaits.TrySleep(sleepStart))
                {
                    spinWait[0].SpinOnce(-1);
                }
            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/ThreadedHelpers.cs",
    """            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (Interlocked.CompareExchange(ref target, value, comparand) != comparand)
            {
                spinWait[0].SpinOnce(-1);
            }
""",
    """            Span<SpinWait> spinWait = stackalloc SpinWait[1];
            long start = Ryujinx.Common.HeadroomDiagnostics.BeginSpin();
            long sleepStart = Ryujinx.Common.SleepWaits.Begin();

            while (Interlocked.CompareExchange(ref target, value, comparand) != comparand)
            {
                if (!Ryujinx.Common.SleepWaits.TrySleep(sleepStart))
                {
                    spinWait[0].SpinOnce(-1);
                }
            }
""",
)
replace_once(
    "src/Ryujinx.Graphics.GAL/Multithreading/Resources/ProgramQueue.cs",
    """            long start = program.Compiled ? 0 : Ryujinx.Common.HeadroomDiagnostics.BeginSpin();

            while (!program.Compiled)
            {
                ProcessQueue();

                if (!program.Compiled)
                {
                    spinWait[0].SpinOnce(-1);
                }
            }
""",
    """            long start = program.Compiled ? 0 : Ryujinx.Common.HeadroomDiagnostics.BeginSpin();
            long sleepStart = program.Compiled ? 0 : Ryujinx.Common.SleepWaits.Begin();

            while (!program.Compiled)
            {
                ProcessQueue();

                if (!program.Compiled && !Ryujinx.Common.SleepWaits.TrySleep(sleepStart))
                {
                    spinWait[0].SpinOnce(-1);
                }
            }
""",
)
add_experimental_toggle(
    "MELONX_SLEEP_WAITS",
    "experimentalSleepWaits",
    "Sleep While Waiting",
    "moon.zzz",
    "Experimental: when the emulator waits on the GPU or on another thread for more than 0.1 ms, sleep in short steps instead of keeping a CPU core busy. Less heat for the same work. Relaunch the app after changing it.",
)
assert_contains("src/Ryujinx.Common/SleepWaits.cs", "DIAGNOSTICS: sleep while waiting=")

# Patch 119: Background Threads on Efficiency Cores (MELONX_BACKGROUND_QOS, default off). The game-critical
# threads (guest CPU, GPU, render) already run at user-interactive QoS. Threads whose work nothing waits on
# still run at default QoS and can take a performance core from them and add heat: the log writer, the shader
# cache disk writer and the PPTC disk writer. With the toggle on, these threads ask for utility QoS, which iOS
# schedules mostly on the efficiency cores. Shader and pipeline compile threads are left alone, since a game can
# be waiting on them (a slower compile is a longer stutter). The log writer starts before a game does, so it
# switches on its next message after the game starts with the toggle on.
replace_once(
    "src/Ryujinx.Common/Utilities/GameThreadQos.cs",
    """        public static void Apply(string kind)
        {""",
    """        private const int QosClassUtility = 0x11;

        /// <summary>
        /// Set at game start from MELONX_BACKGROUND_QOS, for threads that start before the toggle's variable is set (the log writer).
        /// </summary>
        public static volatile bool BackgroundRequested;

        public static void ConfigureBackground()
        {
            BackgroundRequested = Environment.GetEnvironmentVariable("MELONX_BACKGROUND_QOS") == "1";
            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: background threads on efficiency cores={BackgroundRequested}.");
        }

        /// <summary>
        /// Background Threads on Efficiency Cores (MELONX_BACKGROUND_QOS, default off): threads whose work nothing waits on
        /// ask for utility QoS.
        /// </summary>
        public static void ApplyBackground(string kind)
        {
            if (!(OperatingSystem.IsIOS() || OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()) ||
                Environment.GetEnvironmentVariable("MELONX_BACKGROUND_QOS") != "1")
            {
                return;
            }

            int result = pthread_set_qos_class_self_np(QosClassUtility, 0);

            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: background thread QoS utility for {kind} thread ({(result == 0 ? "applied" : $"failed, error {result}")}).");
        }

        public static void Apply(string kind)
        {""",
)
replace_once(
    "src/Ryujinx.Common/Logging/Targets/AsyncLogTargetWrapper.cs",
    """            _messageThread = new Thread(() =>
            {
                while (!_messageQueue.IsCompleted)""",
    """            _messageThread = new Thread(() =>
            {
                bool backgroundQosApplied = false;

                while (!_messageQueue.IsCompleted)""",
)
replace_once(
    "src/Ryujinx.Common/Logging/Targets/AsyncLogTargetWrapper.cs",
    """                        LogEventArgs item = _messageQueue.Take();
""",
    """                        LogEventArgs item = _messageQueue.Take();

                        if (!backgroundQosApplied && Ryujinx.Common.Utilities.GameThreadQos.BackgroundRequested)
                        {
                            backgroundQosApplied = true;
                            Ryujinx.Common.Utilities.GameThreadQos.ApplyBackground("log writer");
                        }
""",
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            AdaptiveResolution.Configure();
""",
    """            AdaptiveResolution.Configure();
            Ryujinx.Common.Utilities.GameThreadQos.ConfigureBackground();
""",
)
replace_once(
    "src/Ryujinx.Common/AsyncWorkQueue.cs",
    """        private void DoWork()
        {
            try
            {""",
    """        private void DoWork()
        {
            if (Thread.CurrentThread.Name == "GPU.BackgroundDiskCacheWriter")
            {
                Ryujinx.Common.Utilities.GameThreadQos.ApplyBackground("shader cache writer");
            }

            try
            {""",
)
replace_once(
    "src/ARMeilleure/Translation/PTC/PtcProfiler.cs",
    """            => new Thread(PreSave) { Name = "Ptc.DiskWriter" }.Start();""",
    """            => new Thread(() =>
            {
                Ryujinx.Common.Utilities.GameThreadQos.ApplyBackground("PPTC profile writer");
                PreSave();
            }) { Name = "Ptc.DiskWriter" }.Start();""",
)
add_experimental_toggle(
    "MELONX_BACKGROUND_QOS",
    "experimentalBackgroundQos",
    "Background Threads on Efficiency Cores",
    "leaf",
    "Experimental: run the log writer and the shader-cache and PPTC disk writers on the iPad's efficiency cores, so they don't take a fast core from the game. Shader compiling is not moved. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Common/Utilities/GameThreadQos.cs", "DIAGNOSTICS: background threads on efficiency cores=")

# Patch 120: Fewer GPU Submits (MELONX_FEWER_SUBMITS, default off). Build 140-era Metal profiles show BOTW
# submitting about 20 command buffers per frame (17,600 in 30 s at 29 fps). Most come from the auto-flush rule
# that submits on every render-target change once 1 ms has passed since the last submit, to get the GPU started
# early. Each submit has a fixed cost in MoltenVK (encoding setup, a Metal command buffer, a fence and a
# completion callback) on the render thread. With the toggle on, that rule waits 4 ms instead of 1 ms, so a frame
# goes out in roughly a quarter as many submits while the GPU still gets work every few milliseconds. Every other
# flush (queries, syncs the guest waits on, memory pressure, present) is unchanged. Headroom Diagnostics reports
# submits per second.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """        private readonly long _enterThreshold;
        private readonly long _exitThreshold;
""",
    """        private readonly long _enterThreshold;
        private readonly long _exitThreshold;
        private readonly long _attachmentFlushTimer;
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: eager GPU flush={eagerFlush}; fast-flush enter-ms={_enterThreshold * 1000.0 / Stopwatch.Frequency:F2}, exit-ms={_exitThreshold * 1000.0 / Stopwatch.Frequency:F2}.");
""",
    """            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: eager GPU flush={eagerFlush}; fast-flush enter-ms={_enterThreshold * 1000.0 / Stopwatch.Frequency:F2}, exit-ms={_exitThreshold * 1000.0 / Stopwatch.Frequency:F2}.");

            bool fewerSubmits = Environment.GetEnvironmentVariable("MELONX_FEWER_SUBMITS") == "1";

            _attachmentFlushTimer = fewerSubmits ? Stopwatch.Frequency / 250 : _framebufferFlushTimer; // 4 ms or 1 ms

            Logger.Notice.PrintMsg(LogClass.Gpu, $"DIAGNOSTICS: fewer GPU submits={fewerSubmits} (submit on render-target change after {_attachmentFlushTimer * 1000.0 / Stopwatch.Frequency:F0} ms).");
""",
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs",
    """            long flushTimeout = _framebufferFlushTimer;
""",
    """            long flushTimeout = _attachmentFlushTimer;
""",
)
add_experimental_toggle(
    "MELONX_FEWER_SUBMITS",
    "experimentalFewerSubmits",
    "Fewer GPU Submits",
    "square.stack.3d.down.right",
    "Experimental: send rendering work to the GPU in fewer, larger batches (about every 4 ms instead of 1 ms when the game switches render targets). Less per-batch overhead on the render thread. Applies to the next game launch.",
)
assert_contains("src/Ryujinx.Graphics.Vulkan/AutoFlushCounter.cs", "DIAGNOSTICS: fewer GPU submits=")

# Patch 121: Metal Shader Archive per game. The Own MoltenVK build (patch 0002 in
# scripts/moltenvk-patches) keeps one archive per MELONX_METAL_ARCHIVE_ID; MeloNX sets it to the
# running game's title ID. Only read when Metal Shader Archive is on.
replace_once(
    "src/MeloNX/MeloNX/Core/RyujinxController.swift",
    """        setenv("MELONX_METAL_ARCHIVE", (nativeSettingsManager.experimentalMetalArchive(false).value as Bool) ? "1" : "0", 1)
""",
    """        setenv("MELONX_METAL_ARCHIVE", (nativeSettingsManager.experimentalMetalArchive(false).value as Bool) ? "1" : "0", 1)
        setenv("MELONX_METAL_ARCHIVE_ID", game.titleId, 1)
""",
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    "Experimental, Own MoltenVK test IPA only: saves compiled Metal pipelines to a cache and loads them from it next time, instead of compiling them again. The first run fills the cache; later runs should stutter less. The stock MoltenVK ignores this. Applies after restarting the app.",
    "Experimental, Own MoltenVK test IPA only: saves compiled Metal pipelines to a per-game cache and loads them from it next time, instead of compiling them again. Pipelines are saved only while the game is not compiling, and the cache turns itself off for the session if the Metal compiler struggles. The first run fills the cache; later runs should stutter less. The stock MoltenVK ignores this. Applies after restarting the app.",
)
assert_contains("src/MeloNX/MeloNX/Core/RyujinxController.swift", 'setenv("MELONX_METAL_ARCHIVE_ID", game.titleId, 1)')

# Patch 122: Live Resource Checks (MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES=1 at app start, default off).
# The Own MoltenVK test IPA is built from MoltenVK 1.4.2. Its descriptor tracking (new in 1.4.1)
# assumes resources bound in descriptor sets stay alive while command buffers that use them run.
# If a game shows missing textures, corruption or a GPU crash only with the Own MoltenVK IPA, this
# switches 1.4.2 back to checking every bound resource before use, as MoltenVK's own fallback for
# apps that free resources early. It costs some CPU on the render thread. MoltenVK reads its
# configuration once per launch. The stock MoltenVK (1.4.0) in the main IPA ignores the variable.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    let largeGcNursery: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalLargeGcNursery", default: false).value
""",
    """    let liveResourceChecks: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalLiveResourceChecks", default: false).value
    if liveResourceChecks {
        environment.append(.init(string: "MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES", value: "1"))
    }

    let largeGcNursery: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalLargeGcNursery", default: false).value
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """use-mtlheap={Environment.GetEnvironmentVariable("MVK_CONFIG_USE_MTLHEAP") ?? "default"}.");""",
    """use-mtlheap={Environment.GetEnvironmentVariable("MVK_CONFIG_USE_MTLHEAP") ?? "default"}, live-check-all-resources={Environment.GetEnvironmentVariable("MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES") ?? "default"}.");"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Metal Heap Allocation", icon: "memorychip",""",
    """                NativeToggleRow("Live Resource Checks", icon: "checkmark.shield",
                                isOn: nativeSettingsManager.experimentalLiveResourceChecks(false).projectedValue,
                                info: "Experimental, Own MoltenVK test IPA only (MoltenVK 1.4.2): checks every bound texture and buffer before the GPU uses it, as older MoltenVK did. Turn on only if a game shows missing textures, corruption or a crash with the Own MoltenVK IPA but not the main one. Costs some CPU. Takes effect after fully closing and reopening MeloNX. The main IPA ignores it.")

                NativeToggleRow("Metal Heap Allocation", icon: "memorychip","""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", 'environment.append(.init(string: "MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES", value: "1"))')
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "live-check-all-resources=")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalLiveResourceChecks(false).projectedValue")

# Patch 123: Repair Save Data (MELONX_REPAIR_SAVE_DATA, default off).
# Each save keeps "extra data" beside its 0/1 folders: the owning program ID and user, which the
# file system checks when a game mounts its save. If that data is missing or blank (an imported save
# copied over the save root, or the files deleted), MountSaveData fails with ResultFsPermissionDenied
# (2002-6400) and the game aborts right after shaders load (BOTW with an imported save, build 150).
# Desktop Ryujinx repairs blank extra data from the save index on every start
# (VirtualFileSystem.FixExtraData in MainWindow); MeloNX never calls it. With the toggle on, it runs
# when a game starts, before the game's save data is ensured. Saves with valid extra data are left alone.
replace_once(
    "src/Ryujinx.Library/Library.cs",
    """        static void Load(Options option)
        {
            _libHacHorizonManager = new LibHacHorizonManager();
            _libHacHorizonManager.InitializeFsServer(_virtualFileSystem);
            _libHacHorizonManager.InitializeArpServer();
            _libHacHorizonManager.InitializeBcatServer();
            _libHacHorizonManager.InitializeSystemClients();
""",
    """        static void Load(Options option)
        {
            _libHacHorizonManager = new LibHacHorizonManager();
            _libHacHorizonManager.InitializeFsServer(_virtualFileSystem);
            _libHacHorizonManager.InitializeArpServer();
            _libHacHorizonManager.InitializeBcatServer();
            _libHacHorizonManager.InitializeSystemClients();

            bool repairSaveData = Environment.GetEnvironmentVariable("MELONX_REPAIR_SAVE_DATA") == "1";
            Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: save data repair={(repairSaveData ? "on" : "off")}.");

            if (repairSaveData)
            {
                try
                {
                    // Logs "Fixed extra data for save data 0x..." for each save it repairs.
                    LibHac.Result repairResult = VirtualFileSystem.FixExtraData(_libHacHorizonManager.RyujinxClient);
                    Logger.Notice.Print(LogClass.Application, $"DIAGNOSTICS: save data repair finished: {(repairResult.IsSuccess() ? "ok" : $"failed ({repairResult})")}.");
                }
                catch (Exception ex)
                {
                    Logger.Warning?.Print(LogClass.Application, $"DIAGNOSTICS: save data repair failed: {ex.Message}");
                }
            }
"""
)
assert_contains("src/Ryujinx.Library/Library.cs", "VirtualFileSystem.FixExtraData(_libHacHorizonManager.RyujinxClient)")

add_experimental_toggle(
    "MELONX_REPAIR_SAVE_DATA",
    "experimentalRepairSaveData",
    "Repair Save Data",
    "wrench.and.screwdriver",
    "When a game starts, repairs saves whose ownership record is missing or blank, as desktop Ryujinx does on every start. Fixes games that close right after loading shaders with error 2002-6400 (permission denied), for example after importing a save. Saves that are fine are not changed.",
)

# Patch 124: Shader Cache Self-Repair (MELONX_SHADER_CACHE_SELF_REPAIR, default off).
# The shader cache is Brotli-compressed. A damaged Brotli stream (a cache file cut short when the
# device ran out of space, or copied between installs) makes BrotliStream throw
# InvalidOperationException ("Decoder ran into invalid data"). The loader only treats
# DiskCacheLoadException, InvalidDataException (Deflate) and IOException as a damaged cache, so the
# exception escaped and closed MeloNX while the cache loaded (BOTW, build 151 Own MoltenVK IPA).
# With the toggle on, it is handled like the other damaged-cache errors: the shared and host cache
# files are rebuilt from the shaders loaded so far. With it off, the exception propagates as before.
replace_once(
    "src/Ryujinx.Graphics.Gpu/Shader/DiskCache/ParallelDiskCacheLoader.cs",
    """            catch (InvalidDataException invalidDataException)
            {
                Logger.Warning?.Print(LogClass.Gpu, $"Error decompressing the shader cache file. {invalidDataException.Message}");
                _needsHostRegen = true;
            }
""",
    """            catch (InvalidDataException invalidDataException)
            {
                Logger.Warning?.Print(LogClass.Gpu, $"Error decompressing the shader cache file. {invalidDataException.Message}");
                _needsHostRegen = true;
            }
            catch (InvalidOperationException invalidOperationException) when (Environment.GetEnvironmentVariable("MELONX_SHADER_CACHE_SELF_REPAIR") == "1")
            {
                // BrotliStream reports damaged data as InvalidOperationException ("Decoder ran into invalid data").
                Logger.Warning?.Print(LogClass.Gpu, $"DIAGNOSTICS: shader cache damaged ({invalidOperationException.Message}); rebuilding it from the shaders loaded so far.");
                _needsHostRegen = true;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Shader/DiskCache/ParallelDiskCacheLoader.cs",
    """            Logger.Info?.Print(LogClass.Gpu, $"Loading {programCount} shaders from the cache...");
""",
    """            Logger.Info?.Print(LogClass.Gpu, $"Loading {programCount} shaders from the cache...");
            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: shader cache self-repair={(Environment.GetEnvironmentVariable("MELONX_SHADER_CACHE_SELF_REPAIR") == "1" ? "on" : "off")}.");
"""
)
assert_contains("src/Ryujinx.Graphics.Gpu/Shader/DiskCache/ParallelDiskCacheLoader.cs", 'when (Environment.GetEnvironmentVariable("MELONX_SHADER_CACHE_SELF_REPAIR") == "1")')

add_experimental_toggle(
    "MELONX_SHADER_CACHE_SELF_REPAIR",
    "experimentalShaderCacheSelfRepair",
    "Shader Cache Self-Repair",
    "bandage",
    "If a game's shader cache is damaged (for example cut short when the iPad ran out of space, or copied from another install), rebuilds it instead of closing MeloNX while it loads. The first launch after a repair compiles shaders again, so expect longer loading and some stutter.",
)


# Patch 125: Argument Buffers Off (MVK_CONFIG_USE_METAL_ARGUMENT_BUFFERS=0 at app start, default off).
# With MoltenVK 1.4.2 (Own MoltenVK test IPA) BOTW keeps running at 30 fps while the screen stays
# black, flashes black, or freezes on an old frame. MeloNX copies each finished frame to the screen
# with a compute shader, and MoltenVK 1.4.1 rewrote how descriptors (including Metal argument
# buffers) are encoded. This forces MoltenVK's discrete binding path so the two can be told apart.
# It is a test switch: discrete bindings cost CPU on the render thread. MoltenVK reads its
# configuration once per launch, so it takes effect after fully closing and reopening MeloNX.
replace_once(
    "src/MeloNX/MeloNX/UI/MeloNXApp.swift",
    """    if let device = MTLCreateSystemDefaultDevice() {
        environment.append(contentsOf: [
            .init(string: "MVK_CONFIG_USE_METAL_ARGUMENT_BUFFERS", value: device.argumentBuffersSupport.rawValue >= MTLArgumentBuffersTier.tier2.rawValue ? "1" : "0")
""",
    """    let argumentBuffersOff: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalArgumentBuffersOff", default: false).value
    if let device = MTLCreateSystemDefaultDevice() {
        let useArgumentBuffers = device.argumentBuffersSupport.rawValue >= MTLArgumentBuffersTier.tier2.rawValue && !argumentBuffersOff
        environment.append(contentsOf: [
            .init(string: "MVK_CONFIG_USE_METAL_ARGUMENT_BUFFERS", value: useArgumentBuffers ? "1" : "0")
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs",
    """live-check-all-resources={Environment.GetEnvironmentVariable("MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES") ?? "default"}.");""",
    """live-check-all-resources={Environment.GetEnvironmentVariable("MVK_CONFIG_LIVE_CHECK_ALL_RESOURCES") ?? "default"}, argument-buffers={Environment.GetEnvironmentVariable("MVK_CONFIG_USE_METAL_ARGUMENT_BUFFERS") ?? "default"}.");"""
)
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """                NativeToggleRow("Live Resource Checks", icon: "checkmark.shield",""",
    """                NativeToggleRow("Argument Buffers Off", icon: "square.stack.3d.down.right",
                                isOn: nativeSettingsManager.experimentalArgumentBuffersOff(false).projectedValue,
                                info: "Test switch for the Own MoltenVK IPA (MoltenVK 1.4.2): binds textures and buffers one by one instead of through Metal argument buffers. Turn on only to test a black, flashing or frozen picture. Costs CPU. Takes effect after fully closing and reopening MeloNX.")

                NativeToggleRow("Live Resource Checks", icon: "checkmark.shield","""
)

assert_contains("src/MeloNX/MeloNX/UI/MeloNXApp.swift", 'value: useArgumentBuffers ? "1" : "0"')
assert_contains("src/Ryujinx.Graphics.Vulkan/PipelineCacheManager.cs", "argument-buffers=")
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "experimentalArgumentBuffersOff(false).projectedValue")


# Patch 126: Render-Pass Present (MELONX_RENDER_PASS_PRESENT, default off).
# MeloNX copies each finished frame to the swapchain image with a compute shader (PresentCopy),
# which writes the swapchain image through a storage-image descriptor. With MoltenVK 1.4.2 BOTW
# runs at 30 fps while the screen stays black, flashes black or freezes on an old frame, so the
# frames may not reach the drawable iOS displays. With the toggle on, the plain present (no
# scaling filter, no supersampling) uses the render-pass blit instead, as multisampled frames
# already do; MoltenVK then picks the drawable when the render pass starts. Off keeps PresentCopy.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """        private readonly bool _supersampleOutput = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_SUPERSAMPLE_OUTPUT", false);
""",
    """        private readonly bool _supersampleOutput = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_SUPERSAMPLE_OUTPUT", false);
        private readonly bool _renderPassPresent = BackgroundCompilationScheduler.ExperimentalFlag("MELONX_RENDER_PASS_PRESENT", false);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: supersampled output={_supersampleOutput}.");
""",
    """            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: supersampled output={_supersampleOutput}.");
            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: render-pass present={_renderPassPresent}.");
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            else if (!view.Info.Target.IsMultisample)
            {
                _gd.HelperShader.PresentCopy(""",
    """            else if (!view.Info.Target.IsMultisample && !_renderPassPresent)
            {
                _gd.HelperShader.PresentCopy("""
)
add_experimental_toggle(
    "MELONX_RENDER_PASS_PRESENT",
    "experimentalRenderPassPresent",
    "Render-Pass Present",
    "rectangle.on.rectangle",
    "Test switch for the Own MoltenVK IPA (MoltenVK 1.4.2): copies each finished frame to the screen with a draw instead of a compute shader. Turn on only to test a black, flashing or frozen picture. Has no effect with a scaling filter (FSR, Area) or supersampled output. Applies the next time a game starts.",
)

assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "!view.Info.Target.IsMultisample && !_renderPassPresent")
assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "DIAGNOSTICS: render-pass present=")


# Patch 127: Render-Pass Present turns on by itself with MoltenVK 1.4.1 or newer.
# Build 153 showed that with MoltenVK 1.4.2 the PresentCopy compute shader's writes to the swapchain
# image do not reliably reach the drawable iOS shows (black, flashing or a frozen frame while the game
# runs), and that the render-pass blit (patch 126) fixes it. MoltenVK reports its version as the
# Vulkan driver version (10400 for 1.4.0). On MoltenVK 1.4.1 or newer the render-pass blit is now
# used automatically; the toggle still forces it on for older versions. The stock MoltenVK 1.4.0 in
# the main IPA reports 10400, so the main IPA is unchanged.
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """            GpuVersion = $"Vulkan v{ParseStandardVulkanVersion(properties.ApiVersion)}, Driver v{ParseDriverVersion(ref properties)}";
""",
    """            GpuVersion = $"Vulkan v{ParseStandardVulkanVersion(properties.ApiVersion)}, Driver v{ParseDriverVersion(ref properties)}";
            DriverVersionRaw = properties.DriverVersion;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs",
    """        private static string ParseDriverVersion(ref PhysicalDeviceProperties properties)
""",
    """        // Raw VkPhysicalDeviceProperties.driverVersion. MoltenVK reports MVK_VERSION here (10402 for 1.4.2).
        internal uint DriverVersionRaw { get; private set; }

        private static string ParseDriverVersion(ref PhysicalDeviceProperties properties)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Vulkan/Window.cs",
    """            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: render-pass present={_renderPassPresent}.");
""",
    """            // MoltenVK 1.4.1 rewrote descriptor handling, and PresentCopy's storage-image writes to the
            // drawable no longer reliably reach the screen there. Use the render-pass blit instead.
            bool renderPassPresentAuto = !_renderPassPresent && gd.IsMoltenVk && gd.DriverVersionRaw >= 10401;
            _renderPassPresent |= renderPassPresentAuto;

            Ryujinx.Common.Logging.Logger.Notice.Print(Ryujinx.Common.Logging.LogClass.Gpu, $"DIAGNOSTICS: render-pass present={_renderPassPresent}{(renderPassPresentAuto ? $" (automatic: MoltenVK driver version {gd.DriverVersionRaw} is 1.4.1 or newer)" : "")}.");
"""
)

assert_contains("src/Ryujinx.Graphics.Vulkan/Window.cs", "gd.DriverVersionRaw >= 10401")
assert_contains("src/Ryujinx.Graphics.Vulkan/VulkanRenderer.cs", "DriverVersionRaw = properties.DriverVersion;")
replace_once(
    "src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift",
    """info: "Test switch for the Own MoltenVK IPA (MoltenVK 1.4.2): copies each finished frame to the screen with a draw instead of a compute shader. Turn on only to test a black, flashing or frozen picture. Has no effect with a scaling filter (FSR, Area) or supersampled output. Applies the next time a game starts.")""",
    """info: "Copies each finished frame to the screen with a draw instead of a compute shader. Always on with MoltenVK 1.4.1 or newer (Own MoltenVK IPA), which otherwise shows a black, flashing or frozen picture; this switch forces it on with older MoltenVK too. Has no effect with a scaling filter (FSR, Area) or supersampled output. Applies the next time a game starts.")"""
)
assert_contains("src/MeloNX/MeloNX/UI/Main/Settings/SettingsView.swift", "Always on with MoltenVK 1.4.1 or newer")


# Patch 128: Fast Load-Balancing Yield (MELONX_FAST_LOAD_BALANCING_YIELD, default off).
# BOTW calls SleepThread(-1) (yield with load balancing) about 108,000 times per second (build 153
# logs, Fast Yield on). Patch 111 only shortcuts plain yields (timeout 0), which BOTW does not use.
# Each load-balancing yield takes the kernel-wide critical section (one Monitor for all four guest
# cores), requeues the thread, scans other cores' suggested threads, and on leaving runs a full
# thread selection over every core. When the yielding thread is the only one scheduled at its
# priority on its core and no thread at that priority or higher is suggested for this core, none of
# that can change anything: the thread stays where it is and no thread migrates. With the toggle on,
# that case returns at once. Both checks read the queue without the lock (the per-core suggested
# priorities bitmask is one 64-bit read); if a thread becomes ready at that moment, the spinning
# thread's next yield takes the full path. Diagnostics (on when Fast Yield or this toggle is on): the
# 5-second yield report adds skipped load-balancing yields and the time spent in the full path, so
# the cost can be measured with this toggle off and compared with it on.
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KPriorityQueue.cs",
    """        private LinkedList<KThread> ScheduledQueue(int prio, int core)
""",
    """        /// <summary>
        /// Fast load-balancing yield: true when a thread with priority prio or higher (a lower or equal
        /// number) is suggested for this core. Lock-free read of the per-core priority bitmask.
        /// </summary>
        public bool HasSuggestedThreadsAtOrAbove(int prio, int core)
        {
            long mask = System.Threading.Volatile.Read(ref _suggestedPrioritiesPerCore[core]);
            long atOrAbove = prio >= 63 ? -1L : (2L << prio) - 1;

            return (mask & atOrAbove) != 0;
        }

        private LinkedList<KThread> ScheduledQueue(int prio, int core)
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs",
    """        public static readonly bool Enabled = Environment.GetEnvironmentVariable("MELONX_FAST_YIELD") == "1";
""",
    """        public static readonly bool Enabled = Environment.GetEnvironmentVariable("MELONX_FAST_YIELD") == "1";
        public static readonly bool FastLoadBalancing = Environment.GetEnvironmentVariable("MELONX_FAST_LOAD_BALANCING_YIELD") == "1";
        public static readonly bool Counting = Enabled || FastLoadBalancing;

        private static long _loadBalancingSkipped;
        private static long _loadBalancingTicks;
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs",
    """                Logger.Notice.Print(LogClass.KernelScheduler, $"DIAGNOSTICS: kernel flags fast-yield={Enabled}.");
                _nextReportMs = Environment.TickCount64 + 5000;
            }

            if (!Enabled)
            {
                return;
            }
""",
    """                Logger.Notice.Print(LogClass.KernelScheduler, $"DIAGNOSTICS: kernel flags fast-yield={Enabled}, fast-load-balancing-yield={FastLoadBalancing}.");
                _nextReportMs = Environment.TickCount64 + 5000;
            }

            if (!Counting)
            {
                return;
            }
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs",
    """                long sleeps = Interlocked.Exchange(ref _sleeps, 0);

                Logger.Notice.Print(LogClass.KernelScheduler,
                    $"DIAGNOSTICS: guest yields ({seconds:F1} s): yield/s={yields / seconds:F0} (skipped as no-op/s={skipped / seconds:F0}), " +
                    $"load-balancing-yield/s={loadBalancing / seconds:F0}, yield-to-any/s={toAnyThread / seconds:F0}, timed-sleep/s={sleeps / seconds:F0}.");
""",
    """                long sleeps = Interlocked.Exchange(ref _sleeps, 0);
                long loadBalancingSkipped = Interlocked.Exchange(ref _loadBalancingSkipped, 0);
                long loadBalancingTicks = Interlocked.Exchange(ref _loadBalancingTicks, 0);
                double loadBalancingMs = loadBalancingTicks * 1000.0 / System.Diagnostics.Stopwatch.Frequency;

                Logger.Notice.Print(LogClass.KernelScheduler,
                    $"DIAGNOSTICS: guest yields ({seconds:F1} s): yield/s={yields / seconds:F0} (skipped as no-op/s={skipped / seconds:F0}), " +
                    $"load-balancing-yield/s={loadBalancing / seconds:F0} (skipped as no-op/s={loadBalancingSkipped / seconds:F0}, full path ms/s={loadBalancingMs / seconds:F1} summed over guest cores), " +
                    $"yield-to-any/s={toAnyThread / seconds:F0}, timed-sleep/s={sleeps / seconds:F0}.");
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs",
    """        public static bool TrySkipYield(KernelContext context, KThread thread)
""",
    """        public static bool TrySkipLoadBalancingYield(KernelContext context, KThread thread)
        {
            if (thread.SchedFlags != ThreadSchedState.Running)
            {
                return false;
            }

            int core = thread.ActiveCore;
            int prio = thread.DynamicPriority;

            if ((uint)core >= (uint)KScheduler.CpuCoresCount || (uint)prio >= KScheduler.PrioritiesCount)
            {
                return false;
            }

            if (!context.PriorityQueue.IsOnlyScheduledThread(prio, core, thread) ||
                context.PriorityQueue.HasSuggestedThreadsAtOrAbove(prio, core))
            {
                return false;
            }

            Interlocked.Increment(ref _loadBalancingSkipped);

            return true;
        }

        public static void AddLoadBalancingTicks(long ticks)
        {
            Interlocked.Add(ref _loadBalancingTicks, ticks);
        }

        public static bool TrySkipYield(KernelContext context, KThread thread)
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KScheduler.cs",
    """        public static void YieldWithLoadBalancing(KernelContext context)
        {
            KThread currentThread = KernelStatic.GetCurrentThread();

            if (!currentThread.IsSchedulable)
            {
                return;
            }

            context.CriticalSection.Enter();

            if (currentThread.SchedFlags != ThreadSchedState.Running)
            {
                context.CriticalSection.Leave();
                return;
            }
""",
    """        public static void YieldWithLoadBalancing(KernelContext context)
        {
            KThread currentThread = KernelStatic.GetCurrentThread();

            if (!currentThread.IsSchedulable)
            {
                return;
            }

            if (KernelYieldTuning.FastLoadBalancing && KernelYieldTuning.TrySkipLoadBalancingYield(context, currentThread))
            {
                return;
            }

            long yieldStart = KernelYieldTuning.Counting ? System.Diagnostics.Stopwatch.GetTimestamp() : 0;

            context.CriticalSection.Enter();

            if (currentThread.SchedFlags != ThreadSchedState.Running)
            {
                context.CriticalSection.Leave();

                if (yieldStart != 0)
                {
                    KernelYieldTuning.AddLoadBalancingTicks(System.Diagnostics.Stopwatch.GetTimestamp() - yieldStart);
                }

                return;
            }
"""
)
replace_once(
    "src/Ryujinx.HLE/HOS/Kernel/Threading/KScheduler.cs",
    """                context.ThreadReselectionRequested = true;
            }

            context.CriticalSection.Leave();
        }

        public static void YieldToAnyThread(KernelContext context)
""",
    """                context.ThreadReselectionRequested = true;
            }

            context.CriticalSection.Leave();

            if (yieldStart != 0)
            {
                KernelYieldTuning.AddLoadBalancingTicks(System.Diagnostics.Stopwatch.GetTimestamp() - yieldStart);
            }
        }

        public static void YieldToAnyThread(KernelContext context)
"""
)
add_experimental_toggle(
    "MELONX_FAST_LOAD_BALANCING_YIELD",
    "experimentalFastLoadBalancingYield",
    "Fast Load-Balancing Yield",
    "arrow.triangle.branch",
    "Experimental: lets a game thread that asks the emulated Switch to run another thread carry on at once when nothing else is waiting on its core, instead of taking the kernel-wide lock and re-picking threads on every core. BOTW does this about 100,000 times a second. Also logs how much time these yields cost. Applies the next time a game starts.",
)

assert_contains("src/Ryujinx.HLE/HOS/Kernel/Threading/KScheduler.cs", "KernelYieldTuning.TrySkipLoadBalancingYield(context, currentThread)")
assert_contains("src/Ryujinx.HLE/HOS/Kernel/Threading/KPriorityQueue.cs", "HasSuggestedThreadsAtOrAbove")
assert_contains("src/Ryujinx.HLE/HOS/Kernel/Threading/KernelYieldTuning.cs", "full path ms/s=")


# Patch 129: Uniform Binding Cache (MELONX_UNIFORM_BINDING_CACHE, default off). 3.0 GPU-thread work.
# Build 153's BOTW profile: buffer-commit about 210 ms of every second on the GPU thread, of which
# uniform buffers about 108 ms, at about 107,000 draws per second. Per-Slot Uniform Rebinds and the
# Buffer Binding Cache are on, but:
# - slots that did not change are synchronised with the uncached lookup (a search of the buffer list
#   per slot per draw), not the binding cache;
# - slots that changed, and full uniform rebinds, always search the buffer list;
# - the binding cache only reuses a buffer when the binding's address and size are exactly the same,
#   while games stream uniform data through a ring, so the address moves every draw but stays inside
#   the same buffer.
# With the toggle on, graphics uniform bindings (changed or not) reuse the buffer found last time for
# that stage and slot while it still fully contains the new range and the buffer list is unchanged
# (the cache's generation counter is bumped on every buffer add, removal and eviction, and buffers
# never overlap, so the containing buffer is the one a search would return). The binding cache also
# accepts a containing buffer. Synchronisation, virtual-buffer copies and LRU touches still run on
# every bind, as before. With Buffer Path Profile on, the profile line adds cache hits and misses.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int UniformSlotsBound = 14;
        private const int CounterCount = 15;
""",
    """        public const int UniformSlotsBound = 14;
        public const int UniformCacheHits = 15;
        public const int UniformCacheMisses = 16;
        private const int CounterCount = 17;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """per-slot uniform rebinds={PerSecond(UniformSlotRebinds):F0} ({PerSecond(UniformSlotsBound):F0} slots bound).";""",
    """per-slot uniform rebinds={PerSecond(UniformSlotRebinds):F0} ({PerSecond(UniformSlotsBound):F0} slots bound), uniform binding cache hits={PerSecond(UniformCacheHits):F0}, misses={PerSecond(UniformCacheMisses):F0}.";"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs",
    """    static class BufferBindingCache
    {""",
    """    /// <summary>
    /// Experimental: reuse the containing buffer for graphics uniform bindings whose address moved inside it.
    /// Controlled by MELONX_UNIFORM_BINDING_CACHE (default off).
    /// </summary>
    static class UniformBindingCache
    {
        public static readonly bool Enabled = ReadEnabled();

        private static bool ReadEnabled()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_UNIFORM_BINDING_CACHE") == "1";

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: uniform binding cache={enabled}.");

            return enabled;
        }
    }

    static class BufferBindingCache
    {"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                entry.Address != address ||
                entry.Size != size)
            {
                buffer = GetOrCreateBuffer(address, size, BufferStage.None);
""",
    """            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                ((entry.Address != address || entry.Size != size) && !(UniformBindingCache.Enabled && buffer.FullyContains(address, size))))
            {
                buffer = GetOrCreateBuffer(address, size, BufferStage.None);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        public void SynchronizeBufferRangeCached(MultiRange range, ref BufferBindingCacheEntry entry)
""",
    """        public BufferRange GetBufferRangeCached(MultiRange range, BufferStage stage, ref BufferBindingCacheEntry entry)
        {
            if (range.Count != 1)
            {
                return GetBufferRange(range, stage);
            }

            MemoryRange subRange = range.GetSubRange(0);
            ulong address = subRange.Address;
            ulong size = subRange.Size;

            if (size == 0 || address == MemoryManager.PteUnmapped)
            {
                return GetBufferRange(range, stage);
            }

            Buffer buffer = entry.Buffer;

            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                !buffer.FullyContains(address, size))
            {
                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformCacheMisses);

                buffer = GetOrCreateBuffer(address, size, stage);

                if (buffer == null)
                {
                    entry = default;
                    return GetBufferRange(range, stage);
                }

                entry.Cache = this;
                entry.Buffer = buffer;
                entry.Address = address;
                entry.Size = size;
                entry.Generation = _bindingGeneration;
            }
            else
            {
                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformCacheHits);
            }

            // Same work as GetBuffer, without the search.
            buffer.CopyFromDependantVirtualBuffers();
            buffer.SynchronizeMemory(address, size);
            Touch(buffer);

            return buffer.GetRange(address, size, false);
        }

        public void SynchronizeBufferRangeCached(MultiRange range, ref BufferBindingCacheEntry entry)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            int rangesCount = 0;

            Span<BufferAssignment> ranges = _ranges;

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                ref BuffersPerStage buffers = ref bindings[(int)stage - 1];
                BufferStage bufferStage = BufferStageUtils.FromShaderStage(stage);

                for (int index = 0; index < buffers.Count; index++)
                {
                    ref BufferDescriptor bindingInfo = ref buffers.Bindings[index];

                    BufferBounds bounds = buffers.Buffers[bindingInfo.Slot];

                    if (!bounds.IsUnmapped)
                    {
                        bool isWrite = (bounds.Flags & BufferUsageFlags.Write) == BufferUsageFlags.Write;
                        BufferRange range = isStorage
                            ? bufferCache.GetBufferRangeAligned(bounds.Range, bufferStage | BufferStageUtils.FromUsage(bounds.Flags), isWrite)
                            : bufferCache.GetBufferRange(bounds.Range, bufferStage);
""",
    """            int rangesCount = 0;

            Span<BufferAssignment> ranges = _ranges;

            BufferBindingCacheEntry[] uniformCache = !isStorage && UniformBindingCache.Enabled && ReferenceEquals(bindings, _gpUniformBuffers)
                ? _gpUniformSyncCache ??= new BufferBindingCacheEntry[Constants.ShaderStages * bindings[0].Buffers.Length]
                : null;

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                ref BuffersPerStage buffers = ref bindings[(int)stage - 1];
                BufferStage bufferStage = BufferStageUtils.FromShaderStage(stage);

                for (int index = 0; index < buffers.Count; index++)
                {
                    ref BufferDescriptor bindingInfo = ref buffers.Bindings[index];

                    BufferBounds bounds = buffers.Buffers[bindingInfo.Slot];

                    if (!bounds.IsUnmapped)
                    {
                        bool isWrite = (bounds.Flags & BufferUsageFlags.Write) == BufferUsageFlags.Write;
                        BufferRange range = isStorage
                            ? bufferCache.GetBufferRangeAligned(bounds.Range, bufferStage | BufferStageUtils.FromUsage(bounds.Flags), isWrite)
                            : uniformCache != null
                                ? bufferCache.GetBufferRangeCached(bounds.Range, bufferStage, ref uniformCache[((int)stage - 1) * buffers.Buffers.Length + bindingInfo.Slot])
                                : bufferCache.GetBufferRange(bounds.Range, bufferStage);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            int rangesCount = 0;

            Span<BufferAssignment> ranges = _ranges;

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                int stageIndex = (int)stage - 1;
                ref BuffersPerStage buffers = ref _gpUniformBuffers[stageIndex];
""",
    """            int rangesCount = 0;

            Span<BufferAssignment> ranges = _ranges;

            BufferBindingCacheEntry[] uniformCache = UniformBindingCache.Enabled
                ? _gpUniformSyncCache ??= new BufferBindingCacheEntry[Constants.ShaderStages * _gpUniformBuffers[0].Buffers.Length]
                : null;

            for (ShaderStage stage = ShaderStage.Vertex; stage <= ShaderStage.Fragment; stage++)
            {
                int stageIndex = (int)stage - 1;
                ref BuffersPerStage buffers = ref _gpUniformBuffers[stageIndex];
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                    if ((dirtySlots & (1u << bindingInfo.Slot)) != 0)
                    {
                        GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformSlotsBound);
                        ranges[rangesCount++] = new BufferAssignment(bindingInfo.Binding, bufferCache.GetBufferRange(bounds.Range, bufferStage));
                    }
                    else
                    {
                        bufferCache.SynchronizeBufferRange(bounds.Range);
                    }
""",
    """                    if (uniformCache != null)
                    {
                        ref BufferBindingCacheEntry cacheEntry = ref uniformCache[stageIndex * buffers.Buffers.Length + bindingInfo.Slot];

                        if ((dirtySlots & (1u << bindingInfo.Slot)) != 0)
                        {
                            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformSlotsBound);
                            ranges[rangesCount++] = new BufferAssignment(bindingInfo.Binding, bufferCache.GetBufferRangeCached(bounds.Range, bufferStage, ref cacheEntry));
                        }
                        else
                        {
                            bufferCache.SynchronizeBufferRangeCached(bounds.Range, ref cacheEntry);
                        }
                    }
                    else if ((dirtySlots & (1u << bindingInfo.Slot)) != 0)
                    {
                        GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformSlotsBound);
                        ranges[rangesCount++] = new BufferAssignment(bindingInfo.Binding, bufferCache.GetBufferRange(bounds.Range, bufferStage));
                    }
                    else
                    {
                        bufferCache.SynchronizeBufferRange(bounds.Range);
                    }
"""
)
add_experimental_toggle(
    "MELONX_UNIFORM_BINDING_CACHE",
    "experimentalUniformBindingCache",
    "Uniform Binding Cache",
    "square.stack.3d.up",
    "Experimental, 3.0 GPU-thread work: when a game moves its per-draw shader constants within the same buffer, reuses that buffer instead of searching the buffer list on every draw. BOTW spends about half its buffer-binding time here. Works with Per-Slot Uniform Rebinds and Buffer Binding Cache. Applies the next time a game starts.",
)

assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs", "public BufferRange GetBufferRangeCached(MultiRange range, BufferStage stage, ref BufferBindingCacheEntry entry)")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "bufferCache.GetBufferRangeCached(bounds.Range, bufferStage, ref cacheEntry)")
assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "uniform binding cache hits=")


# Patch 130: Vertex Path Profile (part of Buffer Path Profile, MELONX_BUFFER_PATH_PROFILE). 3.0 GPU-thread work.
# Build 154's BOTW profile: mid-session, the vertex-buffer step costs up to about 190 ms of every second
# on the GPU thread, eight times its cost at the start of the session, with the same number of vertex
# rebinds per draw. The step covers finding buffers for changed bindings, handing them to the renderer,
# and, on every draw, syncing each bound vertex buffer with guest memory. Before changing it, this splits
# the step and counts what it does: buffers bound and synced, the size of the ranges checked, bytes
# uploaded from guest memory (all buffers, and inside the vertex step), and virtual-buffer copy checks
# (each one sorts and searches every virtual buffer that maps the physical buffer). Only active with
# Buffer Path Profile on; nothing changes with it off.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int SlowHostBind = 24;
        private const int CategoryCount = 25;
""",
    """        public const int SlowHostBind = 24;
        public const int VertexBind = 25;
        public const int VertexBackend = 26;
        public const int VertexSync = 27;
        private const int CategoryCount = 28;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int UniformCacheMisses = 16;
        private const int CounterCount = 17;
""",
    """        public const int UniformCacheMisses = 16;
        public const int VertexBuffersBound = 17;
        public const int VertexBuffersSynced = 18;
        public const int VertexRangeKiB = 19;
        public const int VertexUploadBytes = 20;
        public const int UploadBytes = 21;
        public const int Uploads = 22;
        public const int VirtualCopyChecks = 23;
        public const int VirtualDependentsVisited = 24;
        public const int VirtualCopySkipped = 25;
        private const int CounterCount = 26;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public static void CountBuffer(int counter, bool condition = true)
        {""",
    """        public static void AddBuffer(int counter, long amount)
        {
            if (BufferDetailEnabled)
            {
                _counters[counter] += amount;
            }
        }

        /// <summary>
        /// Bytes uploaded from guest memory into host buffers since the last report (Buffer Path Profile only).
        /// </summary>
        public static long UploadedBytes => _counters[UploadBytes];

        public static void CountUpload(ulong bytes)
        {
            if (BufferDetailEnabled)
            {
                _counters[UploadBytes] += (long)bytes;
                _counters[Uploads]++;
            }
        }

        public static void CountBuffer(int counter, bool condition = true)
        {"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """uniform binding cache hits={PerSecond(UniformCacheHits):F0}, misses={PerSecond(UniformCacheMisses):F0}.";
""",
    """uniform binding cache hits={PerSecond(UniformCacheHits):F0}, misses={PerSecond(UniformCacheMisses):F0}.";
                report += $" Vertex path (ms per second): bind-lookups={Ms(VertexBind):F1}, backend={Ms(VertexBackend):F1}, unchanged-draw syncs={Ms(VertexSync):F1}; per second: buffers bound={PerSecond(VertexBuffersBound):F0}, buffers synced={PerSecond(VertexBuffersSynced):F0}, range MiB checked={PerSecond(VertexRangeKiB) / 1024:F0}, vertex upload MiB={PerSecond(VertexUploadBytes) / 1048576:F1}; all buffers: uploads={PerSecond(Uploads):F0} ({PerSecond(UploadBytes) / 1048576:F1} MiB), virtual-buffer copy checks={PerSecond(VirtualCopyChecks):F0} (virtual buffers visited={PerSecond(VirtualDependentsVisited):F0}, skipped={PerSecond(VirtualCopySkipped):F0}).";
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """            uint vbEnableMask = _vertexBuffersEnableMask;

            if (_vertexBuffersDirty || _rebind)
            {
                _vertexBuffersDirty = false;

                Span<VertexBufferDescriptor> vertexBuffers = stackalloc VertexBufferDescriptor[Constants.TotalVertexBuffers];

                for (int index = 0; (vbEnableMask >> index) != 0; index++)
                {
                    VertexBuffer vb = _vertexBuffers[index];

                    if (vb.Range.IsUnmapped)
                    {
                        continue;
                    }

                    BufferRange buffer = bufferCache.GetBufferRange(vb.Range, BufferStage.VertexBuffer);

                    vertexBuffers[index] = new VertexBufferDescriptor(buffer, vb.Stride, vb.Divisor);
                }

                _context.Renderer.Pipeline.SetVertexBuffers(vertexBuffers);
            }
            else
            {
                for (int index = 0; (vbEnableMask >> index) != 0; index++)
                {
                    VertexBuffer vb = _vertexBuffers[index];

                    if (vb.Range.IsUnmapped)
                    {
                        continue;
                    }

                    if (BufferBindingCache.Enabled)
""",
    """            uint vbEnableMask = _vertexBuffersEnableMask;
            bool vertexProfile = GpuThreadProfiler.BufferDetailEnabled;
            long vertexStep = bufferStep;
            long vertexUploadStart = GpuThreadProfiler.UploadedBytes;

            if (_vertexBuffersDirty || _rebind)
            {
                _vertexBuffersDirty = false;

                Span<VertexBufferDescriptor> vertexBuffers = stackalloc VertexBufferDescriptor[Constants.TotalVertexBuffers];

                for (int index = 0; (vbEnableMask >> index) != 0; index++)
                {
                    VertexBuffer vb = _vertexBuffers[index];

                    if (vb.Range.IsUnmapped)
                    {
                        continue;
                    }

                    if (vertexProfile)
                    {
                        GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VertexBuffersBound);
                        GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VertexRangeKiB, (long)(vb.Range.GetSize() >> 10));
                    }

                    BufferRange buffer = bufferCache.GetBufferRange(vb.Range, BufferStage.VertexBuffer);

                    vertexBuffers[index] = new VertexBufferDescriptor(buffer, vb.Stride, vb.Divisor);
                }

                vertexStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.VertexBind, vertexStep);

                _context.Renderer.Pipeline.SetVertexBuffers(vertexBuffers);

                vertexStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.VertexBackend, vertexStep);
            }
            else
            {
                for (int index = 0; (vbEnableMask >> index) != 0; index++)
                {
                    VertexBuffer vb = _vertexBuffers[index];

                    if (vb.Range.IsUnmapped)
                    {
                        continue;
                    }

                    if (vertexProfile)
                    {
                        GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VertexBuffersSynced);
                        GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VertexRangeKiB, (long)(vb.Range.GetSize() >> 10));
                    }

                    if (BufferBindingCache.Enabled)
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                        bufferCache.SynchronizeBufferRange(vb.Range);
                    }
                }
            }

            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferVertex, bufferStep);
""",
    """                        bufferCache.SynchronizeBufferRange(vb.Range);
                    }
                }

                GpuThreadProfiler.StepBuffer(GpuThreadProfiler.VertexSync, vertexStep);
            }

            if (vertexProfile)
            {
                GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VertexUploadBytes, GpuThreadProfiler.UploadedBytes - vertexUploadStart);
            }

            bufferStep = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.BufferVertex, bufferStep);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """                        BackingState.RecordSet();
                        _context.Renderer.SetBufferData(Handle, 0, _physicalMemory.GetSpan(Address, (int)Size));
""",
    """                        BackingState.RecordSet();
                        GpuThreadProfiler.CountUpload(Size);
                        _context.Renderer.SetBufferData(Handle, 0, _physicalMemory.GetSpan(Address, (int)Size));
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """            int offset = (int)(mAddress - Address);

            _context.Renderer.SetBufferData(Handle, offset, _physicalMemory.GetSpan(mAddress, (int)mSize));
""",
    """            int offset = (int)(mAddress - Address);

            GpuThreadProfiler.CountUpload(mSize);
            _context.Renderer.SetBufferData(Handle, offset, _physicalMemory.GetSpan(mAddress, (int)mSize));
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """        private void CopyFromDependantVirtualBuffersImpl()
        {
""",
    """        private void CopyFromDependantVirtualBuffersImpl()
        {
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VirtualCopyChecks);
            GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VirtualDependentsVisited, _virtualDependencies.Count);

"""
)
assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "Vertex path (ms per second): bind-lookups=")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "GpuThreadProfiler.StepBuffer(GpuThreadProfiler.VertexSync, vertexStep);")


# Patch 131: Virtual Buffer Sync Fast Path (MELONX_VIRTUAL_BUFFER_SYNC_FAST, default off). 3.0 GPU-thread work.
# When a guest buffer range maps to several pieces of physical memory, MoltenVK has no sparse buffers, so
# the range gets its own "virtual" host buffer, and every physical buffer it covers keeps a list of these.
# On every draw, each bound buffer with such a list sorts the list (allocating), and for every virtual
# buffer in it searches and clears its modified-range list over the whole physical buffer, even when no
# virtual buffer has been written since the last check. Writes into virtual buffers all go through
# MultiRangeBuffer.AddModifiedRegion (on the GPU thread), so this counts them globally; a physical buffer
# that has already pulled in every change and sees the same count again has nothing to copy and skips the
# whole check. A new dependency resets the buffer's count, so it always checks once after one is added.
# Vertex Path Profile (with Buffer Path Profile) shows how many checks ran and how many were skipped.
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs",
    """    /// <summary>
    /// Experimental: reuse the buffer found for an unchanged binding instead of searching the
    /// buffer list again on every draw. Controlled by MELONX_BUFFER_BINDING_CACHE (default off).
    /// </summary>
    /// <summary>
    /// Experimental: reuse the containing buffer""",
    """    /// <summary>
    /// Experimental: skip virtual-buffer copy checks when no virtual buffer was written since the last one.
    /// Controlled by MELONX_VIRTUAL_BUFFER_SYNC_FAST (default off).
    /// </summary>
    static class VirtualBufferSyncFastPath
    {
        public static readonly bool Enabled = ReadEnabled();

        private static bool ReadEnabled()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_VIRTUAL_BUFFER_SYNC_FAST") == "1";

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: virtual buffer sync fast path={enabled}.");

            return enabled;
        }
    }

    /// <summary>
    /// Experimental: reuse the containing buffer"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs",
    """    static class BufferBindingCache
    {""",
    """    /// <summary>
    /// Experimental: reuse the buffer found for an unchanged binding instead of searching the
    /// buffer list again on every draw. Controlled by MELONX_BUFFER_BINDING_CACHE (default off).
    /// </summary>
    static class BufferBindingCache
    {"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: parallel texture deswizzle={Ryujinx.Graphics.Texture.LayoutConverter.ParallelDeswizzle}.");
""",
    """            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: parallel texture deswizzle={Ryujinx.Graphics.Texture.LayoutConverter.ParallelDeswizzle}.");
            _ = Memory.VirtualBufferSyncFastPath.Enabled;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/MultiRangeBuffer.cs",
    """        public void AddModifiedRegion(MultiRange range, int modifiedSequenceNumber)
        {
            _modifiedRanges ??= new(_context, null, null);
""",
    """        public void AddModifiedRegion(MultiRange range, int modifiedSequenceNumber)
        {
            System.Threading.Interlocked.Increment(ref GlobalModificationCount);

            _modifiedRanges ??= new(_context, null, null);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/MultiRangeBuffer.cs",
    """        public int ModificationSequenceNumber { get; private set; }
""",
    """        public int ModificationSequenceNumber { get; private set; }

        /// <summary>
        /// Number of writes recorded into any virtual buffer (Virtual Buffer Sync Fast Path).
        /// </summary>
        public static long GlobalModificationCount;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """        private HashSet<MultiRangeBuffer> _virtualDependencies;
""",
    """        private HashSet<MultiRangeBuffer> _virtualDependencies;
        private long _virtualConsumedModificationCount = -1;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """                (_virtualDependencies ??= []).Add(virtualBuffer);
""",
    """                (_virtualDependencies ??= []).Add(virtualBuffer);
                _virtualConsumedModificationCount = -1;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs",
    """            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VirtualCopyChecks);
            GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VirtualDependentsVisited, _virtualDependencies.Count);

            foreach (MultiRangeBuffer virtualBuffer in _virtualDependencies.OrderBy(x => x.ModificationSequenceNumber))
""",
    """            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VirtualCopyChecks);

            long modifications = 0;
            bool fastPath = VirtualBufferSyncFastPath.Enabled;

            if (fastPath)
            {
                modifications = Volatile.Read(ref MultiRangeBuffer.GlobalModificationCount);

                if (modifications == _virtualConsumedModificationCount)
                {
                    GpuThreadProfiler.CountBuffer(GpuThreadProfiler.VirtualCopySkipped);
                    return;
                }
            }

            GpuThreadProfiler.AddBuffer(GpuThreadProfiler.VirtualDependentsVisited, _virtualDependencies.Count);

            VirtualBufferCopyAll();

            if (fastPath)
            {
                _virtualConsumedModificationCount = modifications;
            }
        }

        private void VirtualBufferCopyAll()
        {
            foreach (MultiRangeBuffer virtualBuffer in _virtualDependencies.OrderBy(x => x.ModificationSequenceNumber))
"""
)
add_experimental_toggle(
    "MELONX_VIRTUAL_BUFFER_SYNC_FAST",
    "experimentalVirtualBufferSyncFast",
    "Virtual Buffer Sync Fast Path",
    "square.on.square.dashed",
    "Experimental, 3.0 GPU-thread work: buffers that the game maps in pieces normally get re-checked for changes on every draw. This skips the check when nothing was written to them since the last one. Turn on Buffer Path Profile to see how many checks it skips. Applies the next time a game starts.",
)

assert_contains("src/Ryujinx.Graphics.Gpu/Memory/Buffer.cs", "if (modifications == _virtualConsumedModificationCount)")
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/MultiRangeBuffer.cs", "System.Threading.Interlocked.Increment(ref GlobalModificationCount);")


# Patch 132: Vertex Binding Cache (MELONX_VERTEX_BINDING_CACHE, default off). 3.0 GPU-thread work.
# When a draw changes its vertex buffers, every bound vertex buffer is looked up again in the buffer list,
# even though games usually move the binding inside the same buffer. With the toggle on, changed vertex
# bindings reuse the buffer found last time for that slot while it still fully contains the new range and
# the buffer list is unchanged, the same way Uniform Binding Cache does for uniforms (patch 129).
# Synchronisation, virtual-buffer copies and LRU touches still run on every bind. With Vertex Path Profile
# on, the profile line adds cache hits and misses, and bind-lookups shows the time saved.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int VirtualCopySkipped = 25;
        private const int CounterCount = 26;
""",
    """        public const int VirtualCopySkipped = 25;
        public const int VertexCacheHits = 26;
        public const int VertexCacheMisses = 27;
        private const int CounterCount = 28;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """vertex upload MiB={PerSecond(VertexUploadBytes) / 1048576:F1}; """,
    """vertex upload MiB={PerSecond(VertexUploadBytes) / 1048576:F1}, vertex binding cache hits={PerSecond(VertexCacheHits):F0}, misses={PerSecond(VertexCacheMisses):F0}; """
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferBindingCache.cs",
    """    /// <summary>
    /// Experimental: reuse the containing buffer""",
    """    /// <summary>
    /// Experimental: reuse the containing buffer for changed vertex buffer bindings.
    /// Controlled by MELONX_VERTEX_BINDING_CACHE (default off).
    /// </summary>
    static class VertexBindingCache
    {
        public static readonly bool Enabled = ReadEnabled();

        private static bool ReadEnabled()
        {
            bool enabled = Environment.GetEnvironmentVariable("MELONX_VERTEX_BINDING_CACHE") == "1";

            Logger.Notice.Print(LogClass.Gpu, $"DIAGNOSTICS: vertex binding cache={enabled}.");

            return enabled;
        }
    }

    /// <summary>
    /// Experimental: reuse the containing buffer"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        public BufferRange GetBufferRangeCached(MultiRange range, BufferStage stage, ref BufferBindingCacheEntry entry)
        {""",
    """        public BufferRange GetBufferRangeCached(MultiRange range, BufferStage stage, ref BufferBindingCacheEntry entry, bool vertex = false)
        {"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformCacheMisses);
""",
    """                GpuThreadProfiler.CountBuffer(vertex ? GpuThreadProfiler.VertexCacheMisses : GpuThreadProfiler.UniformCacheMisses);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.UniformCacheHits);
""",
    """                GpuThreadProfiler.CountBuffer(vertex ? GpuThreadProfiler.VertexCacheHits : GpuThreadProfiler.UniformCacheHits);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs",
    """                    BufferRange buffer = bufferCache.GetBufferRange(vb.Range, BufferStage.VertexBuffer);

                    vertexBuffers[index] = new VertexBufferDescriptor(buffer, vb.Stride, vb.Divisor);
""",
    """                    BufferRange buffer = VertexBindingCache.Enabled
                        ? bufferCache.GetBufferRangeCached(vb.Range, BufferStage.VertexBuffer, ref _vertexSyncCache[index], vertex: true)
                        : bufferCache.GetBufferRange(vb.Range, BufferStage.VertexBuffer);

                    vertexBuffers[index] = new VertexBufferDescriptor(buffer, vb.Stride, vb.Divisor);
"""
)
add_experimental_toggle(
    "MELONX_VERTEX_BINDING_CACHE",
    "experimentalVertexBindingCache",
    "Vertex Binding Cache",
    "cube.transparent",
    "Experimental, 3.0 GPU-thread work: when a draw changes its vertex buffers, reuses the buffer found last time instead of searching the buffer list again, like Uniform Binding Cache does for uniforms. Turn on Buffer Path Profile to see cache hits. Applies the next time a game starts.",
)

assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferManager.cs", "ref _vertexSyncCache[index], vertex: true)")


# Patch 133: Buffer Lookup Profile (part of Buffer Path Profile, MELONX_BUFFER_PATH_PROFILE). 3.0 GPU-thread work.
# Build 155's Vertex Path Profile in BOTW: almost all of the vertex-buffer time is in finding buffers for
# changed bindings (up to about 150 ms of every second), not in syncs, uploads or the renderer, and there
# are no virtual buffers. Lookups miss at a steady rate all session, but each miss costs about 0.6 us at
# the start and end of a session and 3 to 4.6 us in the middle. This splits buffer lookup time for all
# bindings into the search (including any buffer creation), buffer creation, the buffer cache capacity
# walk (which runs on every buffer added and walks the LRU list until the cache is under its limit,
# skipping buffers that cannot be evicted), and the memory sync, and counts buffers created, merged and
# evicted, nodes walked, and the cache size against its limit. Only active with Buffer Path Profile on.
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int VertexSync = 27;
        private const int CategoryCount = 28;
""",
    """        public const int VertexSync = 27;
        public const int LookupSearch = 28;
        public const int LookupCreate = 29;
        public const int LookupSync = 30;
        public const int CapacityWalk = 31;
        private const int CategoryCount = 32;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """        public const int VertexCacheMisses = 27;
        private const int CounterCount = 28;
""",
    """        public const int VertexCacheMisses = 27;
        public const int BuffersCreated = 28;
        public const int BuffersMerged = 29;
        public const int BuffersEvicted = 30;
        public const int CapacityNodesVisited = 31;
        public const int BindCreates = 32;
        private const int CounterCount = 33;

        /// <summary>
        /// Buffer cache size, limit and buffer count at the last change (Buffer Path Profile only).
        /// </summary>
        public static ulong BufferCacheBytes;
        public static ulong BufferCacheLimit;
        public static int BufferCacheCount;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs",
    """virtual-buffer copy checks={PerSecond(VirtualCopyChecks):F0} (virtual buffers visited={PerSecond(VirtualDependentsVisited):F0}, skipped={PerSecond(VirtualCopySkipped):F0}).";
""",
    """virtual-buffer copy checks={PerSecond(VirtualCopyChecks):F0} (virtual buffers visited={PerSecond(VirtualDependentsVisited):F0}, skipped={PerSecond(VirtualCopySkipped):F0}).";
                report += $" Buffer lookups, all bindings (ms per second): search={Ms(LookupSearch):F1} (creating buffers={Ms(LookupCreate):F1}), capacity walk={Ms(CapacityWalk):F1}, memory sync={Ms(LookupSync):F1}; per second: buffers created={PerSecond(BuffersCreated):F0} (at bind={PerSecond(BindCreates):F0}), merges={PerSecond(BuffersMerged):F0}, evicted={PerSecond(BuffersEvicted):F0}, capacity-walk nodes={PerSecond(CapacityNodesVisited):F0}; buffer cache {BufferCacheBytes / 1048576} of {BufferCacheLimit / 1048576} MiB in {BufferCacheCount} buffers.";
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private void AddBuffer(Buffer buffer)
        {
            _bindingGeneration++;
""",
    """        private void AddBuffer(Buffer buffer)
        {
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.BuffersCreated);
            _bindingGeneration++;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private void RemoveBuffers(Buffer[] buffers)
        {
            _bindingGeneration++;
""",
    """        private void RemoveBuffers(Buffer[] buffers)
        {
            GpuThreadProfiler.CountBuffer(GpuThreadProfiler.BuffersMerged);
            _bindingGeneration++;
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """            LinkedListNode<Buffer> node = _lruBuffers.First;
            bool buffersEvicted = false;

            while (_cachedBufferBytes > target && node != null)
            {
                LinkedListNode<Buffer> next = node.Next;
                Buffer buffer = node.Value;

                if (buffer != protectedBuffer && buffer.CanEvict())
                {
                    _bindingGeneration++;
                    _buffers.Remove(buffer);
                    RemoveBufferTracking(buffer);
                    buffer.Dispose();
                    buffersEvicted = true;
                }

                node = next;
            }
""",
    """            LinkedListNode<Buffer> node = _lruBuffers.First;
            bool buffersEvicted = false;
            long walkStart = GpuThreadProfiler.BeginBuffer();
            long nodesVisited = 0;

            while (_cachedBufferBytes > target && node != null)
            {
                LinkedListNode<Buffer> next = node.Next;
                Buffer buffer = node.Value;
                nodesVisited++;

                if (buffer != protectedBuffer && buffer.CanEvict())
                {
                    GpuThreadProfiler.CountBuffer(GpuThreadProfiler.BuffersEvicted);
                    _bindingGeneration++;
                    _buffers.Remove(buffer);
                    RemoveBufferTracking(buffer);
                    buffer.Dispose();
                    buffersEvicted = true;
                }

                node = next;
            }

            if (walkStart != 0)
            {
                GpuThreadProfiler.StepBuffer(GpuThreadProfiler.CapacityWalk, walkStart);
                GpuThreadProfiler.AddBuffer(GpuThreadProfiler.CapacityNodesVisited, nodesVisited);
                GpuThreadProfiler.BufferCacheBytes = _cachedBufferBytes;
                GpuThreadProfiler.BufferCacheLimit = target;
                GpuThreadProfiler.BufferCacheCount = _lruBuffers.Count;
            }
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """            if (buffer == null || (size != 0 && !buffer.FullyContains(address, size)))
            {
                CreateBuffer(address, size, stage);
""",
    """            if (buffer == null || (size != 0 && !buffer.FullyContains(address, size)))
            {
                long createStart = GpuThreadProfiler.BeginBuffer();
                GpuThreadProfiler.CountBuffer(GpuThreadProfiler.BindCreates);

                CreateBuffer(address, size, stage);

                GpuThreadProfiler.StepBuffer(GpuThreadProfiler.LookupCreate, createStart);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """        private Buffer GetBuffer(ulong address, ulong size, BufferStage stage, bool write = false)
        {
            Buffer buffer = GetOrCreateBuffer(address, size, stage);

            if (size != 0)
            {
                buffer.CopyFromDependantVirtualBuffers();
                buffer.SynchronizeMemory(address, size);

                if (write)
                {
                    buffer.SignalModified(address, size, stage);
                }
            }
            Touch(buffer);
""",
    """        private Buffer GetBuffer(ulong address, ulong size, BufferStage stage, bool write = false)
        {
            long lookupStart = GpuThreadProfiler.BeginBuffer();

            Buffer buffer = GetOrCreateBuffer(address, size, stage);

            lookupStart = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.LookupSearch, lookupStart);

            if (size != 0)
            {
                buffer.CopyFromDependantVirtualBuffers();
                buffer.SynchronizeMemory(address, size);

                if (write)
                {
                    buffer.SignalModified(address, size, stage);
                }
            }
            Touch(buffer);

            GpuThreadProfiler.StepBuffer(GpuThreadProfiler.LookupSync, lookupStart);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """            Buffer buffer = entry.Buffer;

            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                !buffer.FullyContains(address, size))
            {
                GpuThreadProfiler.CountBuffer(vertex ? GpuThreadProfiler.VertexCacheMisses : GpuThreadProfiler.UniformCacheMisses);

                buffer = GetOrCreateBuffer(address, size, stage);
""",
    """            Buffer buffer = entry.Buffer;
            long lookupStart = GpuThreadProfiler.BeginBuffer();

            if (buffer == null ||
                entry.Cache != this ||
                entry.Generation != _bindingGeneration ||
                !buffer.FullyContains(address, size))
            {
                GpuThreadProfiler.CountBuffer(vertex ? GpuThreadProfiler.VertexCacheMisses : GpuThreadProfiler.UniformCacheMisses);

                buffer = GetOrCreateBuffer(address, size, stage);
"""
)
replace_once(
    "src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs",
    """            // Same work as GetBuffer, without the search.
            buffer.CopyFromDependantVirtualBuffers();
            buffer.SynchronizeMemory(address, size);
            Touch(buffer);
""",
    """            lookupStart = GpuThreadProfiler.StepBuffer(GpuThreadProfiler.LookupSearch, lookupStart);

            // Same work as GetBuffer, without the search.
            buffer.CopyFromDependantVirtualBuffers();
            buffer.SynchronizeMemory(address, size);
            Touch(buffer);

            GpuThreadProfiler.StepBuffer(GpuThreadProfiler.LookupSync, lookupStart);
"""
)
assert_contains("src/Ryujinx.Graphics.Gpu/Memory/BufferCache.cs", "GpuThreadProfiler.AddBuffer(GpuThreadProfiler.CapacityNodesVisited, nodesVisited);")
assert_contains("src/Ryujinx.Graphics.Gpu/GpuThreadProfiler.cs", "Buffer lookups, all bindings (ms per second): search=")
