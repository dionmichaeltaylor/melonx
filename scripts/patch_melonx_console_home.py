#!/usr/bin/env python3
"""Apply Console Home follow-up after the pinned Build 156 diagnostic patch.
Usage: python3 scripts/patch_melonx_console_home.py --source source
All source transformations are staged before any writes. No game data is touched.
"""

import argparse
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SWIFT = "src/MeloNX/MeloNX/"
CONSOLE = SWIFT + "UI/Main/Console/"
CONTROLLER = SWIFT + "Core/RyujinxController.swift"
SETTINGS = SWIFT + "UI/Main/Settings/"

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected one source anchor; got {count}")
    return text.replace(old, new, 1)

def replace_section(text, start, end, replacement, label):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"{label}: ambiguous section")
    first = text.index(start)
    last = text.index(end)
    if last <= first:
        raise ValueError(f"{label}: inverted section")
    return text[:first] + replacement + text[last:]

def apply(source):
    edits = {}
    def read(path):
        return edits.get(path, (source / path).read_text(encoding="utf-8"))
    def put(path, value):
        edits[path] = value
    def repl(path, old, new):
        put(path, replace_once(read(path), old, new, path))
    def section(path, start, end, replacement):
        put(path, replace_section(read(path), start, end, replacement, path))

    # Generated Build 156 Home files; exact digest guards avoid replacing a newer design.
    for name, digest in (
        ("ConsoleHomeView.swift", "8dfd59a6c8a982477c3ef384ae4d5fa43f3137617ed0a5c5f358e39d8eae7226"),
        ("ConsoleHomeAudio.swift", "a64dafc9450464510ee83bf24802a759826139a59ba4affde59f0b4cfb78675a"),
    ):
        path = CONSOLE + name
        if hashlib.sha256((source / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{path}: generated source differs from Build 156; refusing overwrite")
        put(path, (HERE / "console_home" / name).read_text(encoding="utf-8"))

    # Retain every lifecycle and emulation/crash branch, replacing only the stopped root.
    content = SWIFT + "UI/Main/ContentView.swift"
    section(content, "    var tabView: some View {", "        .accentColor(theme.accent.primary)",
            "    var homeView: some View {\n        ConsoleHomeHost()\n")
    repl(content, "                tabView\n                    .overlay { ConsoleHomeHost(selectedTab: $selectedTab) }",
         "                homeView")
    repl(content, "            case .crashed(result: let crashed):\n                tabView",
         "            case .crashed(result: let crashed):\n                homeView")
    repl(content, "    @State private var selectedTab: Tab = .games\n", "")
    # Remove the unreachable alternative TV launcher route; leave dormant helper definitions
    # compiled for compatibility with unrelated source.
    air = SWIFT + "UI/Main/AirplayView.swift"
    section(air, "struct AirplayView: View {", "struct TVLibraryView: View {",
            "struct AirplayView: View {\n    var body: some View { ConsoleHomeView(isExternal: true) }\n}\n\n")

    # Inherit effective Options on first per-game edit without touching old saved overrides.
    repl(SETTINGS + "PerGameSettings.swift",
         'get: { ryujinxController.perSettings[titleId] ?? .init(inputPath: "") }',
         "get: { ryujinxController.perSettings[titleId] ?? ryujinxController.settings }")

    # Previous releases hard-coded On, regardless of the old picker. Introduce a distinct
    # persisted choice; absent/default is On so previously ignored Off values do not silently
    # turn off the validated M2 path. NativeSettingsManager already supports global/per-game
    # fallback, and its existing reset removes the override.
    for path in (SETTINGS + "SettingsView.swift", SETTINGS + "PerGameSettings.swift"):
        repl(path, '''                Picker("Backend Threading", selection: config.backendThreading) {
                    ForEach(BackendThreading.allCases) { mode in
                        Text(mode.displayName).tag(mode)
                    }
                }''',
             '''                Picker("Backend Threading", selection: nativeSettingsManager.setting(forKey: "consoleBackendThreadingChoice", default: "on").projectedValue) {
                    Text("On (proven baseline)").tag("on")
                    Text("Auto (experimental)").tag("auto")
                    Text("Off (experimental)").tag("off")
                }''')
    repl(CONTROLLER, "        settings.backendThreading = .on",
         r'''        let backendChoice = NativeSettingsManager.shared.setting(forKey: "consoleBackendThreadingChoice", default: "on").value
        switch backendChoice {
        case "auto": settings.backendThreading = .auto
        case "off": settings.backendThreading = .off
        default: settings.backendThreading = .on
        }
        NSLog("%@", "DIAGNOSTICS: effective backend threading \(settings.backendThreading.displayName)")''')
    repl(CONTROLLER, "        guard !emulationThreadActive, !isRunning.hasStarted() else { return }\n",
         "        guard !emulationThreadActive, !isRunning.hasStarted() else { return }\n        ConsoleHomeAudio.shared.suspendForGameplay()\n")

    # Only remove the shader child. Vulkan pipeline snapshots are a distinct cache and CPU
    # translation / save data must survive. Fail closed on active emulation or path ambiguity.
    section(CONTROLLER, "    func clearShaderCache(_ game: GameInfo? = nil, withConfirmation: Bool = false) {",
            "    static func attemptToMapDualMapping() -> Bool {",
            r'''    func clearShaderCache(_ game: GameInfo? = nil, withConfirmation: Bool = false) {
        guard case .stopped = isRunning, !emulationThreadActive else {
            AppAlerts.showSyncAlert(title: "Shader Cache", message: "Exit the running game before clearing shader data.")
            return
        }

        let fileManager = FileManager.default
        // Resolve the container itself first (iOS may expose /var as /private/var),
        // but never follow a redirected games directory.
        let documents = URL.documentsDirectory.standardizedFileURL.resolvingSymlinksInPath()
        let root = documents.appendingPathComponent("games", isDirectory: true).standardizedFileURL
        guard root.resolvingSymlinksInPath().path == root.path else {
            AppAlerts.showSyncAlert(title: "Shader Cache", message: "The games directory is redirected. Cache cleanup was cancelled.")
            return
        }
        let targets = game.map { [$0] } ?? loadGamesArray()
        var seen = Set<String>()
        var removed = 0
        var failures: [String] = []
        let asciiHex = Set("0123456789abcdefABCDEF".utf8)

        for title in targets {
            guard seen.insert(title.titleId).inserted else { continue }
            guard title.titleId.utf8.count == 16, title.titleId.utf8.allSatisfy({ asciiHex.contains($0) }) else {
                failures.append("\(title.titleName): invalid title identifier")
                continue
            }
            let shader = root.appendingPathComponent(title.titleId, isDirectory: true)
                .appendingPathComponent("cache", isDirectory: true)
                .appendingPathComponent("shader", isDirectory: true).standardizedFileURL
            do {
                // Reject redirected/symlinked paths, rather than deleting outside this title.
                guard shader.resolvingSymlinksInPath().path == shader.path else {
                    throw CocoaError(.fileWriteInvalidFileName)
                }
                guard fileManager.fileExists(atPath: shader.path) else { continue }
                let values = try shader.resourceValues(forKeys: [.isDirectoryKey, .isSymbolicLinkKey])
                guard values.isDirectory == true, values.isSymbolicLink != true else {
                    throw CocoaError(.fileWriteInvalidFileName)
                }
                try fileManager.removeItem(at: shader)
                removed += 1
            } catch {
                failures.append("\(title.titleName): \(error.localizedDescription)")
            }
        }
        let message = "\(removed) title shader cache(s) removed. CPU translation caches, pipeline snapshots and saves were left intact."
        if !failures.isEmpty {
            AppAlerts.showSyncAlert(title: "Shader Cache Cleanup Incomplete", message: message + "\n" + failures.joined(separator: "\n"))
        } else if withConfirmation {
            AppAlerts.showSyncAlert(title: "Shader Cache", message: message)
        }
    }

''')

    # The legacy layout selectors are no longer meaningful. Keep all other native settings,
    # including library sort, profile, graphics, controller, ROM folders and system setup.
    path = SETTINGS + "SettingsView.swift"
    for name in ("TV Library", "TV Library Sounds"):
        pattern = re.compile(r'^[ \t]*NativeToggleRow\("' + re.escape(name) +
                             r'",[^\n]*\n[^\n]*\n[^\n]*\)\n\n', re.MULTILINE)
        updated, count = pattern.subn("", read(path))
        if count != 1:
            raise ValueError(f"{path}: expected obsolete selector {name} once, got {count}")
        put(path, updated)
    section(path, '                Picker("Library View",',
            '                Picker("Library Sort",', "")
    repl(path, "a short arpeggio when a game starts", "an original cartridge click and airy launch sound")
    # Add volume beside the existing sound control, not the in-game audio settings.
    anchor = r'''                NativeToggleRow("Console Home Sounds", icon: "speaker.wave.2.circle",
                                isOn: nativeSettingsManager.experimentalConsoleHomeSounds(true).projectedValue,
                                info: "Original sounds for the home screen: a soft tick when the selection moves, chimes to open and go back, an original cartridge click and airy launch sound, and a quiet ambient pad while the home screen is showing. All sounds are made in code. They stop before a game starts and play through the TV over HDMI. On by default. Takes effect immediately.")'''
    repl(path, anchor, anchor + r'''
                VStack(alignment: .leading, spacing: 4) {
                    Text("Console Home Volume")
                    Slider(value: nativeSettingsManager.setting(forKey: "consoleHomeAudioVolume", default: 0.7).projectedValue, in: 0...1)
                        .accessibilityLabel("Console Home Volume")
                    Text("Optional launch ambience can be imported from Game Options. Use a local clip you have permission to use (up to 30 seconds, 8 MB).")
                        .font(.footnote)
                        .foregroundColor(.secondary)
                }
''')
    repl(path, "Resume, Exit to Library", "Resume, Exit to Home")
    repl(SWIFT + "UI/Emulation/Config/InGameConfigView.swift", '"Exit to Library"', '"Exit to Home"')

    validate(edits)
    for path, value in edits.items():
        (source / path).write_text(value, encoding="utf-8")
    print(f"Console Home follow-up applied: {len(edits)} Swift files")

def validate(edits):
    home = edits[CONSOLE + "ConsoleHomeView.swift"]
    content = edits[SWIFT + "UI/Main/ContentView.swift"]
    controller = edits[CONTROLLER]
    audio = edits[CONSOLE + "ConsoleHomeAudio.swift"]
    air = edits[SWIFT + "UI/Main/AirplayView.swift"].split("struct TVLibraryView:", 1)[0]
    assert "TabView(" not in content and "GamesListView()" not in content
    assert content.count("loadConfig()") == 1 and content.count("controllerManager.initAll()") == 1
    assert "ConsoleHomeHost()" in content and "case .crashed" in content and "case .noJIT" in content
    assert "ConsoleHomeView(isExternal: true)" in air and "TVLibraryView()" not in air
    for item in ("GameInfoSheet", "PerGameSettingsView", "ControllerView", "UpdateManagerSheet",
                 "DLCManagerSheet", "ModsManagerSheet", "SaveDataType.allCases", "openSaveDirectory",
                 "handleAddingGame", "handleRunningGame", "handleFirmwareImport", "AccountManagerView",
                 "SettingsView()", "clearShaderCacheWithConfirmation", "ConsoleCartridgeLaunchView",
                 "Search titles", "pending?.cancel()", "finishLaunch()", "accessibilityReduceMotion",
                 "suspendForGameplay()", "Exit to"):
        if item == "Exit to":
            continue
        assert item in home, item
    assert ".appendingPathComponent(\"shader\", isDirectory: true)" in controller
    assert "removeItem(at: shader)" in controller
    assert "guard root.resolvingSymlinksInPath().path == root.path" in controller
    assert "removeItem(at: .cacheFolderURL" not in controller
    assert "guard case .stopped = isRunning, !emulationThreadActive" in controller
    assert 'default: "on"' in controller and 'case "auto":' in controller and 'case "off":' in controller
    assert "effects.stop()" in audio and "engine.stop()" in audio
    assert "category: AVAudioSession.Category" in audio and "suspendedForGameplay" in audio

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="source", type=Path)
    args = parser.parse_args()
    apply(args.source.resolve())
