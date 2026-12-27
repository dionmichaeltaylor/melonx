#!/usr/bin/env python3
"""Portable patch-contract tests; these are not Swift runtime/device tests."""
import tempfile
import unittest
from pathlib import Path
import patch_melonx_console_home as patch

class PatchContractTests(unittest.TestCase):
    def test_exact_replace(self):
        self.assertEqual(patch.replace_once("abc", "b", "B", "test"), "aBc")
        for s in ("abcabc", "ac"):
            with self.assertRaises(ValueError):
                patch.replace_once(s, "b", "B", "test")

    def test_section_guard(self):
        self.assertEqual(patch.replace_section("aSTARTmidENDz", "START", "END", "x", "test"), "axENDz")
        for text in ("ENDSTART", "STARTSTARTEND", "none"):
            with self.assertRaises(ValueError):
                patch.replace_section(text, "START", "END", "x", "test")

    def test_wrong_generated_source_rejected_before_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            console = root / patch.CONSOLE
            console.mkdir(parents=True)
            file = console / "ConsoleHomeView.swift"
            file.write_text("not Build 156")
            with self.assertRaisesRegex(ValueError, "differs from Build 156"):
                patch.apply(root)
            self.assertEqual(file.read_text(), "not Build 156")

    def test_shared_launcher_contract(self):
        home = (patch.HERE / "console_home" / "ConsoleHomeView.swift").read_text()
        self.assertEqual(home.count("@Published private(set) var launchRequest"), 1)
        self.assertIn("guard self?.launchRequest?.id == request.id", home)
        self.assertIn("pending?.cancel()", home)
        self.assertIn("UIApplication.shared.applicationState == .active", home)
        self.assertIn("controller.games.first(where:", home)
        self.assertIn("if event == .cancel { cancelLaunch() }", home)
        self.assertIn("if event == .confirm { finishLaunch() }", home)
        self.assertIn("request.reducedMotion", home)

    def test_no_bundled_game_audio_or_external_asset_fetch(self):
        audio = (patch.HERE / "console_home" / "ConsoleHomeAudio.swift").read_text()
        self.assertIn("Deterministic filtered noise", audio)
        self.assertIn("suspendForGameplay()", audio)
        self.assertNotIn("URLSession", audio)
        self.assertIn("maximumBytes = 8 * 1024 * 1024", audio)
        self.assertIn("player.duration <= 30", audio)
        self.assertIn("bytes.write(to: destination, options: .atomic)", audio)
        self.assertIn("launchGeneration == generation", audio)
        self.assertIn("session.setCategory(.ambient", audio)

    def test_confirmation_cache_path_and_ambience_fade_guards(self):
        home = (patch.HERE / "console_home" / "ConsoleHomeView.swift").read_text()
        audio = (patch.HERE / "console_home" / "ConsoleHomeAudio.swift").read_text()
        transformer = Path(patch.__file__).read_text()
        self.assertIn("presenting: pendingDelete", home)
        self.assertIn("playLaunch(for: game, duration: duration)", home)
        self.assertIn("!audio.launchFading", audio)
        self.assertIn("fadeDuration: fadeLength", audio)
        self.assertIn("guard root.resolvingSymlinksInPath().path == root.path", transformer)

    def test_ios15_button_font_compatibility(self):
        home = (patch.HERE / "console_home" / "ConsoleHomeView.swift").read_text()
        # View.fontWeight is iOS 16+, unlike View.font and Font.weight.
        self.assertNotIn(".fontWeight(.semibold)", home)
        self.assertIn('Button("Skip", action: skip)\n                                .font(.body.weight(.semibold))', home)
        self.assertIn('Button("Done") { dismiss() }.font(.body.weight(.semibold))', home)

    def test_library_managers_present(self):
        home = (patch.HERE / "console_home" / "ConsoleHomeView.swift").read_text()
        for action in ("GameInfoSheet", "PerGameSettingsView", "ControllerView", "UpdateManagerSheet",
                       "DLCManagerSheet", "ModsManagerSheet", "SaveDataType.allCases", "openSaveDirectory",
                       "handleAddingGame", "handleRunningGame", "handleFirmwareImport", "AccountManagerView",
                       "SettingsView()", "clearShaderCacheWithConfirmation", "Search titles"):
            with self.subTest(action=action):
                self.assertIn(action, home)
        self.assertNotIn("GamesListView()", home)
        self.assertNotIn("TVLibraryView()", home)

if __name__ == "__main__":
    unittest.main()
