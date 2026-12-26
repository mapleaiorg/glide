import SwiftUI
import Foundation
import GlideClient
import GlideCore
import Testing
@testable import GlideApp

/// A request made while Glide.app lacks a grant is not queued or sent: the
/// answer card names the missing grant, and the status for `glide-client doctor` is
/// recorded either way.
private final class CountingMic: MicrophoneStreaming {
    var onChunk: ((Data) -> Void)?
    var onLevel: ((Double) -> Void)?
    var deviceID: UInt32?
    private(set) var starts = 0
    func start() throws { starts += 1 }
    func stop() {}
}

@MainActor
private func readinessState(_ p: InputReadiness.Permissions, mic: CountingMic = CountingMic())
    -> (AppState, () -> [InputReadiness.Status]) {
    KeychainStore.service = "org.mapleai.glide.input-readiness-tests"
    let suite = "org.mapleai.glide.app.input-readiness-tests"
    let store = UserDefaults(suiteName: suite)!
    store.removePersistentDomain(forName: suite)
    let s = AppState(store: store, mic: mic)
    s.keyIsSaved = { _ in false }
    s.provider = "OpenAI"
    s.model = "gpt-6-luna"
    s.captureMode = .screen
    s.consent = Disclosure.Consent(accepted: Set(s.recipients(includeLive: true)))
    s.startAudioWatch = { _ in { } }
    s.readPermissions = { p }
    var recorded: [InputReadiness.Status] = []
    s.recordReadiness = { recorded.append($0) }
    s.session = ClientSession(config: SessionConfig())
    s.status = .connected
    return (s, { recorded })
}

@MainActor @Test func typedRequestWithoutScreenRecordingIsNotSentAndSaysWhatToTurnOn() {
    let (s, recorded) = readinessState(.init(screenRecording: false, accessibility: true, microphone: .allowed))
    s.draft = "open the Downloads folder"
    s.ask("open the Downloads folder")
    #expect(s.pendingText.isEmpty)
    #expect(s.answerIsProblem)
    #expect(s.answer?.contains("Screen Recording is off for Glide") == true)
    #expect(s.draft == "open the Downloads folder", "the request can be sent again once it is fixed")
    let status = recorded().last
    #expect(status?.problems == ["screen-recording", "model-key"])
    #expect(status?.provider == "OpenAI")
}

/// The preflight said no, but this session's capture delivered a frame a
/// moment ago: Screen Recording works, so the request goes out.
@MainActor @Test func aPreflightFalseNegativeDoesNotStopARequestWhileFramesArrive() {
    let (s, recorded) = readinessState(.init(screenRecording: false, accessibility: true, microphone: .allowed))
    s.session?.noteScreenFrame()
    s.draft = "scroll down"
    s.ask("scroll down")
    #expect(!s.answerIsProblem)
    #expect(s.answer == nil)
    #expect(s.draft.isEmpty, "sent at once")
    let status = recorded().last
    #expect(status?.screenRecording == false)
    #expect(status?.screenFramesSeen == true)
    #expect(status?.problems == ["model-key"])
}

@MainActor @Test func anOldFrameIsNoProofOfScreenRecording() {
    let (s, _) = readinessState(.init(screenRecording: false, accessibility: true, microphone: .allowed))
    s.session?.noteScreenFrame(at: Date().addingTimeInterval(-60))
    s.ask("scroll down")
    #expect(s.pendingText.isEmpty)
    #expect(s.answer?.contains("Screen Recording is off for Glide") == true)
}

@MainActor @Test func typedRequestWithoutAccessibilityIsNotSent() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: false, microphone: .denied))
    s.ask("scroll down")
    #expect(s.pendingText.isEmpty)
    #expect(s.answer?.contains("is off for Glide, so no screen is sent") == true)
}

@MainActor @Test func restoredAccessUpdatesTheProblemWithoutReplayingTheRequest() {
    let (s, _) = readinessState(.init(screenRecording: false, accessibility: false, microphone: .allowed))
    s.draft = "Open Chrome Browser"
    s.ask(s.draft)
    #expect(s.answerIsProblem)
    s.readPermissions = { .init(screenRecording: true, accessibility: false, microphone: .allowed) }
    s.refreshPermissionWarning()
    #expect(s.answer == InputReadiness.accessibility().full)
    #expect(s.permissionWarning?.id == "accessibility")
    s.readPermissions = { .init(screenRecording: true, accessibility: true, microphone: .allowed) }
    s.refreshPermissionWarning()
    #expect(s.answer == nil && !s.answerIsProblem)
    #expect(s.permissionWarning == nil)
    #expect(s.overlay.model.state == .idle && s.overlay.model.bubble == nil)
    #expect(s.draft == "Open Chrome Browser" && s.pendingText.isEmpty)
}

@MainActor @Test func refreshingAccessLeavesUnrelatedProblemsAlone() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: false, microphone: .allowed))
    s.ask("scroll down")
    s.showProblem("Agent disconnected")
    s.readPermissions = { .init(screenRecording: true, accessibility: true, microphone: .allowed) }
    s.refreshPermissionWarning()
    #expect(s.answer == "Agent disconnected" && s.answerIsProblem)
    #expect(s.permissionWarning == nil)
}

@MainActor @Test func hidingPointerKeepsApprovalAndStopAvailable() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: true, microphone: .allowed))
    #expect(!s.followCursor && !s.overlay.model.followPointer)
    s.showBuddy = false
    var decisions: [Bool] = []
    s.overlay.model.onConfirm = { _, decision in decisions.append(decision) }
    s.overlay.model.requestConfirm(id: "test", summary: "Send this?", countdown: 30)
    #expect(s.overlay.model.visible && !s.overlay.model.pointerEnabled)
    #expect(s.overlay.model.confirm != nil && decisions.isEmpty)
    s.stop()
    #expect(decisions == [false])
}

@MainActor @Test func openingAnAppGivesVisibleFeedbackEvenWithThePointerOff() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: true, microphone: .allowed))
    s.session = nil
    s.mode = .background
    s.showBuddy = false
    let command = WireCommand(cmdID: "open", line: "open \"Chrome Browser\"")
    s.commandDone(command, ExecOutcome(ok: true, via: "dry-run", observed: ["open": "app"]))
    #expect(s.answerIsLaunchNotice && s.answer?.contains("Dry-run only") == true)
    s.commandDone(command, ExecOutcome(ok: true, via: "workspace", observed: ["open": "app"]))
    #expect(s.answerIsLaunchNotice && !s.answerIsProblem)
    #expect(s.answer?.contains("in the background") == true && s.answer?.contains("⌘Tab") == true)
    s.insertAnswer()
    #expect(s.answerNote == nil)
    s.driveConsent = true
    s.mode = .drive
    s.commandDone(command, ExecOutcome(ok: true, via: "workspace", observed: ["open": "app", "opened_app": "Google Chrome"]))
    #expect(s.answer == "Opened Google Chrome" && s.answerIsLaunchNotice)
    s.commandDone(command, ExecOutcome(ok: false, error: "open_not_found", via: "workspace"))
    #expect(s.answerIsProblem && !s.answerIsLaunchNotice)
    s.showAnswer("A normal answer")
    #expect(!s.answerIsLaunchNotice && !s.answerIsProblem)
}

@MainActor @Test func practiceWindowHasRoomForTheStageAndControls() throws {
    _ = NSApplication.shared
    let window = PracticeDemo.window()
    let view = try #require(window.contentView)
    view.layoutSubtreeIfNeeded()
    #expect(view.fittingSize.width == 720)
    #expect(view.fittingSize.height > 260)
    #expect(window.styleMask.contains(.closable))
}

@MainActor @Test func talkShortcutWithTheMicrophoneOffDoesNotShowListening() {
    let mic = CountingMic()
    let (s, recorded) = readinessState(.init(screenRecording: true, accessibility: true, microphone: .denied), mic: mic)
    s.startListening()
    #expect(mic.starts == 0)
    #expect(!s.listening)
    #expect(s.answer?.contains("the microphone is off for Glide") == true)
    #expect(recorded().last?.microphone == .denied)
}

@MainActor @Test func typingStillWorksWithTheMicrophoneOff() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: true, microphone: .denied))
    s.draft = "scroll down"
    s.ask("scroll down")  // the session is up: sent at once
    #expect(s.draft.isEmpty)
    #expect(!s.answerIsProblem)
    #expect(s.answer == nil)
}

@MainActor @Test func selfTestSessionsAreNeverStopped() {
    let (s, recorded) = readinessState(.init(screenRecording: false, accessibility: false, microphone: .denied))
    s.quietSessions = true
    #expect(s.checkReadiness(for: .typed) == nil)
    #expect(recorded().count == 1)
}

@MainActor @Test func quickRequestNeverReplacesWorkOnSummonOrInheritsApproval() {
    let (s, _) = readinessState(.init(screenRecording: true, accessibility: true, microphone: .allowed))
    s.onboarded = true
    #expect(s.canSummonQuickRequest)
    s.label = .thinking
    #expect(!s.canSummonQuickRequest)
    s.label = .idle
    s.pendingText = ["Old task"]
    #expect(!s.canSummonQuickRequest)
    s.pendingText.removeAll()
    var decisions: [Bool] = []
    s.overlay.model.onConfirm = { _, decision in decisions.append(decision) }
    s.overlay.model.requestConfirm(id: "old", summary: "Send this?", countdown: 60)
    #expect(!s.canSummonQuickRequest)
    s.draft = "Unsaved draft"
    s.stop()
    #expect(decisions == [false])
    #expect(s.overlay.model.confirm == nil)
    #expect(s.draft == "Unsaved draft" && s.pendingText.isEmpty)
    #expect(s.canSummonQuickRequest)
}

@MainActor @Test func mapleSignalRendersAsADockTile() throws {
    _ = NSApplication.shared
    let icon = try #require(MapleSignal.dockIcon())
    #expect(icon.isValid && icon.size.width == icon.size.height)
    if let path = ProcessInfo.processInfo.environment["GLIDE_REQUEST_PREVIEW"] {
        let image = try #require(icon.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let png = try #require(NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]))
        try png.write(to: URL(fileURLWithPath: path).appendingPathComponent("dock.png"))
    }
}

@MainActor @Test func quickRequestRendersWithoutInputOrAConnection() throws {
    _ = NSApplication.shared
    let (s, _) = readinessState(.init(screenRecording: false, accessibility: false, microphone: .denied))
    s.session = nil
    s.status = .off
    for voice in [false, true] {
        s.listening = voice
        let view = QuickRequest(state: s, width: 476, dismiss: {}, expand: {})
        // The text field is an AppKit control. Exercise its real host
        // off screen, where SwiftUI's ImageRenderer draws a placeholder.
        let host = NSHostingView(rootView: view.environment(\.colorScheme, voice ? .dark : .light))
        let panel = RequestPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                                 backing: .buffered, defer: false)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.contentView = host
        panel.setContentSize(host.fittingSize)
        host.layoutSubtreeIfNeeded()
        #expect(host.bounds.width == 476)
        #expect((120...170).contains(host.bounds.height))
        #expect(panel.canBecomeKey && !panel.canBecomeMain)
        if let path = ProcessInfo.processInfo.environment["GLIDE_REQUEST_PREVIEW"] {
            let image = try #require(host.bitmapImageRepForCachingDisplay(in: host.bounds))
            host.cacheDisplay(in: host.bounds, to: image)
            let png = try #require(image.representation(using: .png, properties: [:]))
            try png.write(to: URL(fileURLWithPath: path).appendingPathComponent(voice ? "talk.png" : "type.png"))
        }
    }
    s.listening = false
}
