//
//  ConsoleHomeView.swift
//  MeloNX
//
//  Console-style home screen (experimental "Console Home" setting). Original layout and
//  artwork, drawn in code.
//

import SwiftUI
import UIKit
import Combine
import UniformTypeIdentifiers
import Melo_Controller

enum ConsoleCue {
    case move, select, back, launch, denied
}

/// A single request and one controller route are shared by the iPad and external display.
enum ConsolePanel: Identifiable {
    case library, settings, game(GameInfo)

    var id: String {
        switch self {
        case .library: return "libraryTools"
        case .settings: return "settings"
        case .game(let game): return "game-\(game.id)"
        }
    }
}

struct ConsoleLaunchRequest: Identifiable {
    let id = UUID()
    let game: GameInfo
    let reducedMotion: Bool
}

final class ConsoleHomeBridge: ObservableObject {
    static let shared = ConsoleHomeBridge()

    // The legacy library is never a navigation destination. Retained only so its dormant
    // controller listener remains inactive when compiled into older project configurations.
    var iPadConsoleHidden: Bool { false }
    @Published var panel: ConsolePanel?
    @Published private(set) var launchRequest: ConsoleLaunchRequest?
    @Published private(set) var committing = false
    var inputBlocked: Bool { panel != nil || launchRequest != nil || committing }
    var hostActive = false
    var gameShownSinceHost = false
    var managerHasNestedSheet = false
    private var pending: DispatchWorkItem?
    private weak var launchController: RyujinxController?
    private var tvNavigation: (token: UUID, handler: (MenuNavigation) -> Void)?
    private var iPadNavigation: (token: UUID, handler: (MenuNavigation) -> Void)?
    private var lastRouteTarget = ""

    func registerNavigation(_ token: UUID, external: Bool, handler: @escaping (MenuNavigation) -> Void) {
        if external { tvNavigation = (token, handler) }
        else { iPadNavigation = (token, handler) }
    }

    func unregisterNavigation(_ token: UUID) {
        if tvNavigation?.token == token { tvNavigation = nil }
        if iPadNavigation?.token == token { iPadNavigation = nil }
    }

    func route(_ event: MenuNavigation) {
        if launchRequest != nil {
            if event == .cancel { cancelLaunch() }
            if event == .confirm { finishLaunch() }
            return
        }
        guard panel == nil, !committing else { return }
        let target = tvNavigation != nil ? "TV" : (iPadNavigation != nil ? "iPad" : "no")
        if target != lastRouteTarget {
            lastRouteTarget = target
            NSLog("%@", "DIAGNOSTICS: console home controller input goes to the \(target) screen.")
        }
        (tvNavigation?.handler ?? iPadNavigation?.handler)?(event)
    }

    func open(_ destination: ConsolePanel) {
        guard !inputBlocked, hostActive else { return }
        panel = destination
    }

    func handleGuideButton() -> Bool {
        guard hostActive else { return false }
        if launchRequest != nil {
            cancelLaunch()
            return true
        }
        guard panel != nil, !managerHasNestedSheet else { return false }
        panel = nil
        ConsoleHomeAudio.shared.play(.back)
        return true
    }

    func beginLaunch(_ game: GameInfo, controller: RyujinxController, reducedMotion: Bool) {
        guard !committing, launchRequest == nil, hostActive,
              case .stopped = controller.isRunning else { return }
        panel = nil
        let request = ConsoleLaunchRequest(game: game, reducedMotion: reducedMotion)
        launchController = controller
        launchRequest = request
        let duration = reducedMotion ? 0.25 : 1.10
        ConsoleHomeAudio.shared.playLaunch(for: game, duration: duration)
        let work = DispatchWorkItem { [weak self] in
            guard self?.launchRequest?.id == request.id else { return }
            self?.finishLaunch()
        }
        pending = work
        DispatchQueue.main.asyncAfter(deadline: .now() + duration, execute: work)
    }

    func cancelLaunch() {
        pending?.cancel()
        pending = nil
        launchRequest = nil
        launchController = nil
        ConsoleHomeAudio.shared.stopLaunchEffect()
    }

    func finishLaunch() {
        guard let request = launchRequest, let controller = launchController,
              hostActive, case .stopped = controller.isRunning,
              UIApplication.shared.applicationState == .active else {
            cancelLaunch()
            return
        }
        // Resolve against the current collection; a removed/replaced title cannot start.
        guard let game = controller.games.first(where: {
            $0.id == request.game.id && $0.fileURL == request.game.fileURL
        }) else {
            cancelLaunch()
            return
        }
        pending?.cancel()
        pending = nil
        launchController = nil
        committing = true
        launchRequest = nil
        ConsoleHomeAudio.shared.suspendForGameplay()
        controller.startGame(game)
        // Native startGame may refuse if another launch is in progress. Never strand the home.
        if case .stopped = controller.isRunning {
            committing = false
            ConsoleHomeAudio.shared.resumeFromGameplay()
        }
    }

    func hostDisappeared() {
        hostActive = false
        gameShownSinceHost = true
        cancelLaunch()
        panel = nil
        committing = false
        ConsoleHomeAudio.shared.suspendForGameplay()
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

/// The stopped/crashed screen always contains Console Home. Utility sheets reuse native
/// managers, so the old library carousel/grid/list never has to be mounted.
struct ConsoleHomeHost: View {
    @EnvironmentObject var ryujinxController: RyujinxController
    @ObservedObject private var bridge = ConsoleHomeBridge.shared
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        ConsoleHomeView(isExternal: false)
            .sheet(item: $bridge.panel, onDismiss: { bridge.managerHasNestedSheet = false }) { panel in
                ConsoleUtilitySheet(panel: panel)
                    .environmentObject(ryujinxController)
            }
            .menuNavigation(isActive: bridge.panel == nil && hostEmulationStopped, priority: 1) { event in
                bridge.route(event)
            }
            .onChange(of: scenePhase) { phase in
                if phase != .active {
                    bridge.cancelLaunch()
                    ConsoleHomeAudio.shared.suspendForGameplay()
                } else if hostEmulationStopped {
                    ConsoleHomeAudio.shared.resumeFromGameplay()
                }
            }
            .onAppear {
                bridge.hostActive = true
                ConsoleHomeAudio.shared.resumeFromGameplay()
                if bridge.gameShownSinceHost {
                    bridge.gameShownSinceHost = false
                    Air.play(AnyView(AirplayView().environmentObject(ryujinxController)))
                    NSLog("%@", "DIAGNOSTICS: console home restored on the TV after a game (display connected: \(Air.shared.connected)).")
                }
            }
            .onDisappear { bridge.hostDisappeared() }
    }

    private var hostEmulationStopped: Bool {
        if case .stopped = ryujinxController.isRunning { return true }
        return false
    }
}

private enum ConsoleFocus {
    case games, buttons
}

private enum ConsoleAction {
    case allGames, library, gameOptions, settings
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
    @State private var gridOptionsFocused = false
    @ObservedObject private var bridge = ConsoleHomeBridge.shared
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    private var launching: Bool { bridge.launchRequest != nil || bridge.committing }
    @State private var navigationReady = false
    @State private var navigationToken = UUID()
    @State private var displayConnected = false
    @State private var toast: String?
    @State private var now = Date()
    @State private var batteryLevel: Float = -1
    @State private var charging = false
    @State private var holdingAmbience = false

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
        .overlay {
            if let request = bridge.launchRequest {
                ConsoleCartridgeLaunchView(request: request,
                                           skip: { bridge.finishLaunch() },
                                           cancel: { bridge.cancelLaunch() },
                                           interactive: !isExternal)
                    .id(request.id)
                    .transition(.opacity)
            }
        }
        .onAppear {
            ConsoleHomeBridge.shared.registerNavigation(navigationToken, external: isExternal) { event in
                guard navigationReady, emulationStopped, bridge.panel == nil else { return }

                navigate(event)
            }
        }
        .onDisappear {
            ConsoleHomeBridge.shared.unregisterNavigation(navigationToken)
        }
        .onChange(of: navigationActive) { active in
            NSLog("%@", "DIAGNOSTICS: console home controller input \(active ? "on" : "off") (\(isExternal ? "TV" : "iPad")).")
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
        navigationReady && !bridge.inputBlocked && emulationStopped && (isExternal || !displayConnected)
    }

    // The TV home screen can stay up while a game starts; it must not take the in-game menu's input.
    private var emulationStopped: Bool {
        if case .stopped = ryujinxController.isRunning {
            return true
        }

        return false
    }

    private var clampedGameIndex: Int {
        max(0, min(gameIndex, ryujinxController.games.count - 1))
    }

    private var clampedGridIndex: Int {
        max(0, min(gridIndex, ryujinxController.games.count - 1))
    }

    private var systemButtonList: [ConsoleSystemButton] {
        [
            ConsoleSystemButton(title: "All Games", symbol: "square.grid.3x3.fill", tint: ConsolePalette.highlight, action: .allGames),
            ConsoleSystemButton(title: "Library Tools", symbol: "folder.fill", tint: ConsolePalette.green, action: .library),
            ConsoleSystemButton(title: "Game Options", symbol: "slider.horizontal.3", tint: ConsolePalette.warm, action: .gameOptions),
            ConsoleSystemButton(title: "Settings", symbol: "gearshape.fill", tint: Color.white, action: .settings)
        ]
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

            if ryujinxController.isJITEnabled {
                Circle().fill(ryujinxController.hasIncreasedMemoryLimitEntitlement ? Color.green : Color.orange)
                    .frame(width: 9 * scale, height: 9 * scale)
                    .accessibilityLabel(ryujinxController.hasIncreasedMemoryLimitEntitlement ? "JIT and memory entitlement ready" : "JIT ready, memory entitlement missing")
            }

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
        let title = games.isEmpty ? (isExternal ? "No games yet" : "No games yet. Add some from Library Tools.") : games[selected].titleName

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
                            .contextMenu {
                                Button { bridge.open(.game(game)) } label: { Label("Game Options", systemImage: "slider.horizontal.3") }
                            }
                            .accessibilityLabel(game.titleName)
                            .accessibilityAddTraits(.isButton)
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

                Button {
                    guard games.indices.contains(selected) else { return }
                    bridge.open(.game(games[selected]))
                } label: {
                    Image(systemName: "slider.horizontal.3")
                        .font(.system(size: 19 * scale, weight: .semibold))
                        .foregroundColor(.white)
                }
                .buttonStyle(.plain)
                .disabled(games.isEmpty)
                .accessibilityLabel("Selected game options")
                .padding(6)
                .background(Capsule().fill(gridOptionsFocused ? ConsolePalette.highlight.opacity(0.45) : Color.clear))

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
                            .contextMenu {
                                Button { bridge.open(.game(game)) } label: { Label("Game Options", systemImage: "slider.horizontal.3") }
                            }
                            .accessibilityLabel(game.titleName)
                            .accessibilityAddTraits(.isButton)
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
        guard !bridge.inputBlocked else { return }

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
        if gridOptionsFocused {
            switch event {
            case .confirm:
                if count > 0 { bridge.open(.game(ryujinxController.games[current])) }
            case .down, .left, .right:
                gridOptionsFocused = false
            case .cancel:
                closeGrid()
            case .up: break
            }
            return
        }

        switch event {
        case .left:
            moveGrid(to: current - 1, count: count)
        case .right:
            moveGrid(to: current + 1, count: count)
        case .up:
            if current < columns && count > 0 { gridOptionsFocused = true; sound(.move) }
            else { moveGrid(to: current - columns, count: count) }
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
        guard !bridge.inputBlocked else { return }
        focus = .games
        gameIndex = offset
        launch(at: offset)
    }

    private func tapGrid(_ offset: Int) {
        guard !bridge.inputBlocked else { return }
        gridIndex = offset
        gridOptionsFocused = false
        launch(at: offset)
    }

    private func activate(_ action: ConsoleAction) {
        sound(.select)

        switch action {
        case .allGames:
            gridIndex = clampedGameIndex
            gridOptionsFocused = false
            withAnimation(.easeOut(duration: 0.2)) {
                showingGrid = true
            }
        case .library:
            bridge.open(.library)
            if isExternal { showToast("Library Tools opened on the iPad screen") }
        case .gameOptions:
            guard !ryujinxController.games.isEmpty else { sound(.denied); return }
            bridge.open(.game(ryujinxController.games[clampedGameIndex]))
            if isExternal { showToast("Game Options opened on the iPad screen") }
        case .settings:
            bridge.open(.settings)

            if isExternal {
                showToast("Settings opened on the iPad screen")
            }
        }
    }

    private func closeGrid() {
        gameIndex = clampedGridIndex
        gridOptionsFocused = false
        focus = .games
        sound(.back)
        withAnimation(.easeOut(duration: 0.2)) {
            showingGrid = false
        }
    }

    private func launch(at index: Int) {
        let games = ryujinxController.games
        guard !bridge.inputBlocked, index >= 0, index < games.count else { return }
        bridge.beginLaunch(games[index], controller: ryujinxController, reducedMotion: reduceMotion)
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
        ConsoleHomeAudio.shared.refresh()
    }

    // MARK: Sound hooks (patch 94)

    private func sound(_ cue: ConsoleCue) {
        ConsoleHomeAudio.shared.play(cue)
    }

    private func ambience(_ on: Bool) {
        guard on != holdingAmbience else { return }

        holdingAmbience = on
        ConsoleHomeAudio.shared.setAmbience(on)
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

/// A lightweight, original handheld-console silhouette; the inserted cartridge displays
/// only the selected title's local icon. No console/game artwork or recordings are bundled.
private struct ConsoleCartridgeLaunchView: View {
    let request: ConsoleLaunchRequest
    let skip: () -> Void
    let cancel: () -> Void
    let interactive: Bool
    @State private var seated = false

    var body: some View {
        GeometryReader { geometry in
            let width = min(geometry.size.width * 0.85, 620)
            let height = width * 0.46
            ZStack {
                Color(red: 0.035, green: 0.045, blue: 0.075).opacity(0.99)
                VStack(spacing: 16) {
                    Spacer()
                    ZStack {
                        Capsule().fill(ConsolePalette.highlight.opacity(0.13))
                            .frame(width: width * 1.05, height: height * 0.88)
                            .blur(radius: 44)
                        cartridge(width: width * 0.20)
                            .offset(y: seated ? -height * 0.32 : -height * 1.03)
                            .opacity(seated ? 0.40 : 1)
                        handheld(width: width, height: height)
                    }
                    .frame(width: width, height: height * 1.58)
                    Text(request.game.titleName)
                        .font(.system(size: 24, weight: .semibold, design: .rounded))
                        .foregroundColor(.white)
                        .multilineTextAlignment(.center)
                        .lineLimit(2)
                    HStack(spacing: 8) {
                        Circle().fill(ConsolePalette.highlight).frame(width: 7, height: 7)
                        Text(seated ? "Starting game" : "Inserting cartridge")
                            .foregroundColor(.white.opacity(0.75))
                    }
                    .font(.system(size: 13, weight: .medium, design: .rounded))
                    Spacer()
                    if interactive {
                        HStack(spacing: 22) {
                            Button("Cancel", action: cancel)
                            Button("Skip", action: skip)
                                .font(.body.weight(.semibold))
                        }
                        .buttonStyle(.bordered)
                        .tint(ConsolePalette.highlight)
                        .padding(.bottom, 20)
                    } else {
                        Text("A  Skip    •    B  Cancel")
                            .font(.footnote)
                            .foregroundColor(.white.opacity(0.65))
                            .padding(.bottom, 22)
                    }
                }
                .padding(18)
            }
        }
        .ignoresSafeArea()
        .accessibilityElement(children: .contain)
        .onAppear {
            if request.reducedMotion { seated = true }
            else {
                withAnimation(.timingCurve(0.22, 0.76, 0.28, 1, duration: 0.72).delay(0.12)) {
                    seated = true
                }
            }
        }
    }

    private func cartridge(width: CGFloat) -> some View {
        VStack(spacing: 4) {
            RoundedRectangle(cornerRadius: 3)
                .fill(Color.white.opacity(0.12))
                .frame(width: width * 0.65, height: 3)
            Group {
                if let icon = request.game.icon {
                    Image(uiImage: icon).resizable().scaledToFill()
                } else {
                    Image(systemName: "gamecontroller.fill")
                        .resizable().scaledToFit().padding(15)
                        .foregroundColor(ConsolePalette.highlight)
                }
            }
            .frame(width: width * 0.77, height: width * 0.77)
            .clipShape(RoundedRectangle(cornerRadius: 5))
            HStack(spacing: 3) {
                ForEach(0..<8, id: \.self) { _ in
                    RoundedRectangle(cornerRadius: 1)
                        .fill(Color.yellow.opacity(0.75))
                        .frame(width: width * 0.052, height: width * 0.10)
                }
            }
        }
        .padding(width * 0.1)
        .frame(width: width, height: width * 1.12)
        .background(RoundedRectangle(cornerRadius: 9).fill(Color(white: 0.16)))
        .overlay(RoundedRectangle(cornerRadius: 9).stroke(Color.white.opacity(0.18)))
        .shadow(radius: 12, y: 8)
    }

    private func handheld(width: CGFloat, height: CGFloat) -> some View {
        ZStack {
            RoundedRectangle(cornerRadius: height * 0.17)
                .fill(LinearGradient(colors: [Color(white: 0.22), Color(white: 0.08)],
                                     startPoint: .top, endPoint: .bottom))
                .overlay(RoundedRectangle(cornerRadius: height * 0.17)
                    .stroke(Color.white.opacity(0.17), lineWidth: 1.5))
            HStack(spacing: 0) {
                grip(width: width * 0.16, height: height, color: ConsolePalette.violet, left: true)
                ZStack {
                    RoundedRectangle(cornerRadius: height * 0.045).fill(Color.black)
                    RoundedRectangle(cornerRadius: height * 0.035)
                        .fill(LinearGradient(colors: seated ? [ConsolePalette.highlight.opacity(0.28), .black] : [.black, Color(white: 0.05)],
                                             startPoint: .topLeading, endPoint: .bottomTrailing))
                        .padding(height * 0.035)
                    if seated {
                        VStack(spacing: 5) {
                            Image(systemName: "checkmark.seal.fill").foregroundColor(ConsolePalette.highlight)
                            Text("MeloNX").font(.system(size: height * 0.08, weight: .bold, design: .rounded))
                                .foregroundColor(.white)
                        }
                    }
                }
                .padding(.vertical, height * 0.12)
                grip(width: width * 0.16, height: height, color: ConsolePalette.highlight, left: false)
            }
            .padding(width * 0.018)
            Capsule().fill(Color.black)
                .overlay(Capsule().stroke(Color.white.opacity(0.16)))
                .frame(width: width * 0.24, height: max(4, height * 0.018))
                .offset(y: -height / 2 + 3)
        }
        .frame(width: width, height: height)
        .shadow(color: .black.opacity(0.55), radius: 28, y: 20)
    }

    private func grip(width: CGFloat, height: CGFloat, color: Color, left: Bool) -> some View {
        VStack(spacing: height * 0.10) {
            if left {
                Circle().fill(Color(white: 0.09)).overlay(Circle().stroke(.white.opacity(0.14)))
                    .frame(width: width * 0.45, height: width * 0.45)
                Image(systemName: "plus").font(.system(size: width * 0.40, weight: .bold))
                    .foregroundColor(Color(white: 0.09))
            } else {
                Image(systemName: "circle.grid.3x3.fill").font(.system(size: width * 0.50))
                    .foregroundColor(Color(white: 0.09))
                Circle().fill(Color(white: 0.09)).frame(width: width * 0.45, height: width * 0.45)
            }
        }
        .frame(width: width, height: height * 0.88)
        .background(RoundedRectangle(cornerRadius: width * 0.32).fill(color.opacity(0.80)))
    }
}

/// All previously exposed library operations remain available inside focused native
/// utility sheets. The library list here manages titles; it is not a second launcher.
private struct ConsoleUtilitySheet: View {
    let panel: ConsolePanel
    @EnvironmentObject var ryujinxController: RyujinxController
    @ObservedObject private var bridge = ConsoleHomeBridge.shared
    @Environment(\.dismiss) var dismiss
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var activeSheet: ActiveSheet?
    @State private var controllerEditor: GameInfo?
    @State private var selectedGame: GameInfo?
    @State private var search = ""
    @State private var selection = 0
    @State private var pendingDelete: GameInfo?
    @State private var failure: String?
    @State private var importerActive = false
    @State private var ambienceRevision = 0

    private struct Row {
        let title: String
        let symbol: String
        var destructive = false
        var disabled = false
        let action: () -> Void
    }

    private var game: GameInfo? {
        if case .game(let game) = panel { return game }
        return selectedGame
    }

    private var isSettings: Bool {
        if case .settings = panel { return true }
        return false
    }

    private var rows: [Row] {
        if let game {
            _ = ambienceRevision
            var result = [
                Row(title: "Play Now", symbol: "play.fill", action: {
                    bridge.beginLaunch(game, controller: ryujinxController, reducedMotion: reduceMotion)
                }),
                Row(title: "Game Info", symbol: "info.circle", action: { activeSheet = .gameInfo(game: game) }),
                Row(title: "Per-Game Settings", symbol: "gear", action: { activeSheet = .perGameSettings(game: game) }),
                Row(title: "Controller Layout", symbol: "formfitting.gamecontroller", action: { controllerEditor = game }),
                Row(title: "Update Manager", symbol: "arrow.up.circle", action: { activeSheet = .update(game: game) }),
                Row(title: "DLC Manager", symbol: "plus.circle", action: { activeSheet = .dlc(game: game) }),
                Row(title: "Mod Manager", symbol: "folder.circle", action: { activeSheet = .mods(game: game) }),
                Row(title: "Import Local Launch Ambience", symbol: "waveform.badge.plus", action: { pickAmbience(game) }),
                Row(title: "Remove Local Launch Ambience", symbol: "waveform.badge.minus",
                    disabled: !ConsoleLaunchAmbience.exists(for: game), action: {
                        do { try ConsoleLaunchAmbience.remove(for: game); ambienceRevision += 1 }
                        catch { failure = error.localizedDescription }
                    })
            ]
            result += SaveDataType.allCases.map { type in
                Row(title: "Open \(type.name) Save Directory", symbol: type.symbol,
                    action: { ryujinxController.openSaveDirectory(for: game, type: type) })
            }
            result += [
                Row(title: "Clear Shader Cache", symbol: "trash", destructive: true,
                    action: { ryujinxController.clearShaderCacheWithConfirmation(game) }),
                Row(title: "Delete Game", symbol: "trash", destructive: true,
                    action: { pendingDelete = game })
            ]
            return result
        }
        var result = [
            Row(title: "Add Game", symbol: "plus", action: { pickGame(add: true) }),
            Row(title: "Open Game Without Adding", symbol: "square.and.arrow.down", action: { pickGame(add: false) }),
            Row(title: "Reload Games", symbol: "arrow.clockwise", action: { ryujinxController.loadGames() }),
            Row(title: "Show MeloNX Folder", symbol: "folder", action: { URL.documentsDirectory.openInFiles() }),
            Row(title: "Profile Manager", symbol: "person.2", action: { activeSheet = .account }),
            Row(title: ryujinxController.firmwareInstallState.isInstalling ? "Installing Firmware…" :
                (ryujinxController.firmwareInstalled ? "Update Firmware (\(ryujinxController.firmwareVersion))" : "Install Firmware"),
                symbol: "arrow.down.circle", disabled: ryujinxController.firmwareInstallState.isInstalling,
                action: { pickFirmware() })
        ]
        if ryujinxController.firmwareInstalled {
            result.append(Row(title: "Launch Mii Maker", symbol: "person.crop.circle", action: {
                let applet = GameInfo(containerFolder: URL(string: "none")!, fileType: .item,
                                      fileURL: URL(string: "0x0100000000001009")!,
                                      titleName: "Mii Maker", titleId: "0", developer: "Nintendo",
                                      version: ryujinxController.firmwareVersion)
                bridge.panel = nil
                ConsoleHomeAudio.shared.suspendForGameplay()
                ryujinxController.startGame(applet)
            }))
        }
        result += ryujinxController.games.filter { search.isEmpty || $0.titleName.localizedCaseInsensitiveContains(search) }.map { title in
            Row(title: title.titleName, symbol: "slider.horizontal.3", action: {
                selectedGame = title
                selection = 0
            })
        }
        return result
    }

    var body: some View {
        Group {
            if isSettings {
                VStack(spacing: 0) {
                    HStack {
                        Text("Console Settings").font(.headline)
                        Spacer()
                        Button("Done") { dismiss() }.font(.body.weight(.semibold))
                    }
                    .padding()
                    SettingsView()
                }
            } else {
                NavigationStack {
                    ScrollViewReader { scroll in
                        List {
                            if game == nil {
                                TextField("Search titles", text: $search)
                                    .textInputAutocapitalization(.never)
                                    .onChange(of: search) { _ in selection = 0 }
                            }
                            ForEach(Array(rows.enumerated()), id: \.offset) { offset, row in
                                Button {
                                    selection = offset
                                    row.action()
                                } label: {
                                    HStack {
                                        Label(row.title, systemImage: row.symbol)
                                        Spacer()
                                        if selection == offset {
                                            Image(systemName: "chevron.right")
                                                .foregroundColor(ConsolePalette.highlight)
                                        }
                                    }
                                    .foregroundColor(row.destructive ? .red : .primary)
                                }
                                .disabled(row.disabled)
                                .id(offset)
                                .listRowBackground(selection == offset ? ConsolePalette.highlight.opacity(0.12) : Color.clear)
                            }
                        }
                        .onChange(of: selection) { value in
                            withAnimation(.easeOut(duration: 0.15)) { scroll.scrollTo(value, anchor: .center) }
                        }
                    }
                    .navigationTitle(game?.titleName ?? "Library Tools")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(selectedGame == nil ? "Done" : "Back") { back() }
                        }
                    }
                }
                .menuNavigation(isActive: activeSheet == nil && controllerEditor == nil &&
                                pendingDelete == nil && !importerActive, priority: 1) { event in
                    let list = rows
                    guard !list.isEmpty else { return }
                    switch event {
                    case .up, .left: selection = max(0, selection - 1)
                    case .down, .right: selection = min(list.count - 1, selection + 1)
                    case .confirm:
                        let index = min(max(0, selection), list.count - 1)
                        if !list[index].disabled { list[index].action() }
                    case .cancel: back()
                    }
                }
            }
        }
        .tint(ConsolePalette.highlight)
        .sheet(item: $activeSheet) { sheet in
            switch sheet {
            case .gameInfo(let game): GameInfoSheet(game: game)
            case .perGameSettings(let game): PerGameSettingsView(game.titleId)
            case .dlc(let game): DLCManagerSheet(game: game)
            case .update(let game): UpdateManagerSheet(game: game)
            case .mods(let game): ModsManagerSheet(game: game)
            case .account: AccountManagerView()
            }
        }
        .fullScreenCover(isPresented: bindingGame($controllerEditor)) {
            ControllerView(controller: VirtualControllerManager.shared, isEditing: true,
                           gameId: controllerEditor?.titleId ?? "", gameName: controllerEditor?.titleName)
                .interactiveDismissDisabled(true)
        }
        .confirmationDialog("Delete \(pendingDelete?.titleName ?? "game")?",
                            isPresented: Binding(get: { pendingDelete != nil }, set: { if !$0 { pendingDelete = nil } }),
                            titleVisibility: .visible, presenting: pendingDelete) { game in
            Button("Delete game file", role: .destructive) {
                pendingDelete = nil
                do {
                    let values = try game.fileURL.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey])
                    guard values.isRegularFile == true, values.isSymbolicLink != true else {
                        throw CocoaError(.fileWriteInvalidFileName)
                    }
                    try FileManager.default.removeItem(at: game.fileURL)
                    ryujinxController.loadGames()
                    back()
                } catch { failure = error.localizedDescription }
            }
            Button("Cancel", role: .cancel) { pendingDelete = nil }
        } message: { _ in
            Text("Only the selected game file is removed. Save data is not deleted.")
        }
        .alert("Operation failed", isPresented: Binding(get: { failure != nil }, set: { if !$0 { failure = nil } })) {
            Button("OK") { failure = nil }
        } message: { Text(failure ?? "") }
        .onChange(of: activeSheet) { _ in updateNested() }
        .onChange(of: controllerEditor) { _ in updateNested() }
        .onChange(of: pendingDelete) { _ in updateNested() }
        .onDisappear { bridge.managerHasNestedSheet = false }
    }

    private func updateNested() {
        bridge.managerHasNestedSheet = activeSheet != nil || controllerEditor != nil || pendingDelete != nil || importerActive
    }

    private func back() {
        if selectedGame != nil {
            selectedGame = nil
            selection = 0
        } else {
            dismiss()
        }
    }

    private func pickGame(add: Bool) {
        guard !importerActive else { return }
        importerActive = true
        updateNested()
        FileImporterManager.shared.importFiles(types: [.nsp, .xci, .item]) { result in
            importerActive = false
            updateNested()
            if add {
                ryujinxController.handleAddingGame(result: result)
            } else {
                bridge.panel = nil
                ConsoleHomeAudio.shared.suspendForGameplay()
                ryujinxController.handleRunningGame(result: result)
                if case .stopped = ryujinxController.isRunning {
                    ConsoleHomeAudio.shared.resumeFromGameplay()
                }
            }
        }
    }

    private func pickAmbience(_ game: GameInfo) {
        guard !importerActive else { return }
        importerActive = true
        updateNested()
        FileImporterManager.shared.importFiles(types: [.audio]) { result in
            importerActive = false
            updateNested()
            guard case .success(let urls) = result, let url = urls.first else { return }
            do {
                try ConsoleLaunchAmbience.importClip(url, for: game)
                ambienceRevision += 1
            } catch {
                failure = error.localizedDescription
            }
        }
    }

    private func pickFirmware() {
        guard !importerActive else { return }
        importerActive = true
        updateNested()
        FileImporterManager.shared.importFiles(types: [.folder, .zip, .xci], securityScoped: false) { result in
            importerActive = false
            updateNested()
            ryujinxController.handleFirmwareImport(result: result)
        }
    }
}
