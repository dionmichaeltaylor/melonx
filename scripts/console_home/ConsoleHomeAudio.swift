//
//  ConsoleHomeAudio.swift
//  MeloNX
//
//  Original synthesised sounds for the console home screen (experimental "Console Home Sounds").
//

import Foundation
import AVFoundation
import UIKit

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
    private var suspendedForGameplay = false
    private var launchGeneration = 0
    private var launchFading = false
    private var localAmbiencePlayer: AVAudioPlayer?
    private var previousSession: (category: AVAudioSession.Category, mode: AVAudioSession.Mode, options: AVAudioSession.CategoryOptions)?

    private var volume: Float {
        let value: Double = NativeSettingsManager.shared.setting(forKey: "consoleHomeAudioVolume", default: 0.7).value
        return Float(max(0, min(1, value.isFinite ? value : 0.7)))
    }

    func stopLaunchEffect() {
        launchGeneration += 1
        launchFading = false
        effects.stop()
        localAmbiencePlayer?.stop()
        localAmbiencePlayer = nil
    }

    func playLaunch(for game: GameInfo, duration: TimeInterval) {
        stopLaunchEffect()
        guard enabled, !suspendedForGameplay, ensureRunning() else { return }
        play(.launch)
        guard let url = ConsoleLaunchAmbience.clipURL(for: game) else { return }
        let generation = launchGeneration
        let fadeLength = min(0.15, duration * 0.5)
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0, duration - fadeLength)) { [weak self] in
            guard let self, self.launchGeneration == generation else { return }
            self.launchFading = true
            self.localAmbiencePlayer?.setVolume(0, fadeDuration: fadeLength)
        }
        // Keep disk I/O outside the UI launch animation. A cancelled/skipped launch never
        // starts a delayed audio player, even if the file was being read.
        DispatchQueue.global(qos: .userInitiated).async {
            guard let bytes = try? ConsoleLaunchAmbience.readBounded(url) else { return }
            DispatchQueue.main.async {
                let audio = ConsoleHomeAudio.shared
                guard audio.launchGeneration == generation, audio.enabled,
                      !audio.suspendedForGameplay, !audio.launchFading,
                      let player = try? AVAudioPlayer(data: bytes) else { return }
                player.volume = audio.volume * 0.55
                audio.localAmbiencePlayer = player
                player.play()
            }
        }
    }

    /// Both iPad and TV hold ambience; pause the whole engine synchronously before emulation.
    func suspendForGameplay() {
        suspendedForGameplay = true
        fadeGeneration += 1
        stopLaunchEffect()
        pad.stop()
        engine.stop()
        restoreSession()
    }

    func resumeFromGameplay() {
        suspendedForGameplay = false
        updateAmbience()
    }

    private func restoreSession() {
        guard let old = previousSession else { return }
        previousSession = nil
        try? AVAudioSession.sharedInstance().setCategory(old.category, mode: old.mode, options: old.options)
    }

    private init() {}

    var enabled: Bool {
        let value: Bool = NativeSettingsManager.shared.setting(forKey: "experimentalConsoleHomeSounds", default: true).value
        return value
    }

    func play(_ cue: ConsoleCue) {
        guard !suspendedForGameplay, enabled, ensureRunning() else { return }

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
        guard !suspendedForGameplay else { return }
        let now = enabled
        engine.mainMixerNode.outputVolume = volume
        if !launchFading { localAmbiencePlayer?.volume = volume * 0.55 }
        if !now { stopLaunchEffect() }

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

    func setAmbience(_ on: Bool) {
        ambienceHolders = on ? ambienceHolders + 1 : max(0, ambienceHolders - 1)
        updateAmbience()
    }

    private func updateAmbience() {
        lastEnabled = enabled

        guard !suspendedForGameplay else { return }
        guard ambienceHolders > 0 && enabled else {
            fade(to: 0) { [weak self] in
                guard let self, self.ambienceHolders == 0 || !self.enabled else { return }

                self.pad.stop()
                self.effects.stop()

                if self.engine.isRunning {
                    self.engine.stop()
                }
                self.restoreSession()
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
        guard !suspendedForGameplay, UIApplication.shared.applicationState == .active, let format else { return false }

        if !configured {
            engine.attach(effects)
            engine.attach(pad)
            engine.connect(effects, to: engine.mainMixerNode, format: format)
            engine.connect(pad, to: engine.mainMixerNode, format: format)
            configured = true
        }

        engine.mainMixerNode.outputVolume = volume
        if !engine.isRunning {
            // Players stopped with the engine; clear their state so they are scheduled again.
            effects.stop()
            pad.stop()

            do {
                let session = AVAudioSession.sharedInstance()
                if previousSession == nil {
                    previousSession = (session.category, session.mode, session.categoryOptions)
                    try session.setCategory(.ambient, mode: .default, options: [])
                }
                engine.prepare()
                try engine.start()
            } catch {
                restoreSession()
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
            // Original non-musical plastic slide / latch, followed by a soft air-like tail.
            // Deterministic filtered noise, no sampled game audio and no copied console jingle.
            let length = 1.08
            var samples = [Float](repeating: 0, count: Int(length * rate))
            var state: UInt32 = 0x6D656C6F
            var low: Double = 0
            for n in samples.indices {
                state = state &* 1664525 &+ 1013904223
                let white = Double(state & 0x00ffffff) / Double(0x00ffffff) * 2 - 1
                low = low * 0.96 + white * 0.04
                let t = Double(n) / rate
                let slide = exp(-pow((t - 0.24) / 0.17, 2)) * 0.07
                let click = exp(-pow((t - 0.70) / 0.011, 2)) * 0.23
                let tail = min(1, t / 0.08) * max(0, (length - t) / length) * 0.035
                samples[n] = Float((white - low) * (slide + click) + low * tail)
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


/// Optional, explicitly selected local audio. The application stores its own private
/// bounded copy; no network service, game extraction, or bundled copyrighted audio.
enum ConsoleLaunchAmbience {
    static let maximumBytes = 8 * 1024 * 1024

    static func clipURL(for game: GameInfo) -> URL? {
        let hex = Set("0123456789abcdefABCDEF".utf8)
        guard game.titleId.utf8.count == 16,
              game.titleId.utf8.allSatisfy({ hex.contains($0) }),
              let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else { return nil }
        return base.appendingPathComponent("ConsoleLaunchAmbience", isDirectory: true)
            .appendingPathComponent(game.titleId.lowercased() + ".clip")
    }

    static func exists(for game: GameInfo) -> Bool {
        guard let url = clipURL(for: game) else { return false }
        return FileManager.default.fileExists(atPath: url.path)
    }

    static func readBounded(_ url: URL) throws -> Data {
        let handle = try FileHandle(forReadingFrom: url)
        defer { try? handle.close() }
        var bytes = Data()
        while bytes.count <= maximumBytes {
            let size = min(256 * 1024, maximumBytes + 1 - bytes.count)
            guard let chunk = try handle.read(upToCount: size), !chunk.isEmpty else { break }
            bytes.append(chunk)
        }
        guard !bytes.isEmpty, bytes.count <= maximumBytes else {
            throw CocoaError(.fileReadTooLarge)
        }
        return bytes
    }

    static func importClip(_ source: URL, for game: GameInfo) throws {
        guard let destination = clipURL(for: game) else {
            throw CocoaError(.fileWriteInvalidFileName)
        }
        let bytes = try readBounded(source)
        let player = try AVAudioPlayer(data: bytes)
        guard player.duration.isFinite, player.duration > 0, player.duration <= 30 else {
            throw NSError(domain: "ConsoleLaunchAmbience", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: "Choose an audio clip of 30 seconds or less (maximum 8 MB)."])
        }
        try FileManager.default.createDirectory(at: destination.deletingLastPathComponent(),
                                                withIntermediateDirectories: true)
        try bytes.write(to: destination, options: .atomic)
    }

    static func remove(for game: GameInfo) throws {
        guard let url = clipURL(for: game), FileManager.default.fileExists(atPath: url.path) else { return }
        try FileManager.default.removeItem(at: url)
    }
}
