import AppKit
import GlideClient
import SwiftUI

/// A local, repeatable tour. No AppState, agent, accessibility API or device
/// is needed to render the practice directory.
struct PracticeDemo: View {
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceMotion) private var reduced
    @ViewState private var phase = GuidePhase.idle
    @ViewState private var playing = true

    var body: some View {
        VStack(spacing: 0) {
            PracticeStage(phase: phase)
                .frame(width: 720, height: 168)
                .frame(width: 720, height: 206)
                .background(OB.sky(scheme))
                .clipped()
            VStack(alignment: .leading, spacing: 14) {
                HStack(spacing: 5) {
                    ForEach(GuidePhase.script, id: \.rawValue) { step in
                        Capsule().fill(step.rawValue <= phase.rawValue ? P.canopy : P.hairlineStrong)
                            .frame(height: 4)
                    }
                }
                .accessibilityHidden(true)
                HStack(spacing: 12) {
                    GlideMark(size: 28)
                    VStack(alignment: .leading, spacing: 4) {
                        Text(caption(phase)).font(.system(size: 17, weight: .semibold))
                        Text("Practice only. No screen access, microphone or real clicks.")
                            .font(.system(size: 13)).foregroundStyle(P.ink2)
                    }
                    Spacer()
                    Button {
                        playing.toggle()
                    } label: {
                        Label(playing ? "Stop" : "Play again", systemImage: playing ? "stop.fill" : "play.fill")
                            .frame(minWidth: 96)
                    }
                    .buttonStyle(.borderedProminent).tint(P.canopy).controlSize(.large)
                    .keyboardShortcut(.space, modifiers: [])
                }
            }
            .padding(22)
        }
        .frame(width: 720).background(P.surface)
        .task(id: playing) {
            guard playing else {
                if phase != .done { phase = .idle }
                return
            }
            for step in GuidePhase.script {
                guard !Task.isCancelled else { return }
                withAnimation(reduced ? nil : .easeInOut(duration: 0.35)) { phase = step }
                AccessibilityNotification.Announcement(caption(step)).post()
                if step != .done {
                    do { try await Task.sleep(for: .milliseconds(1650)) } catch { return }
                }
            }
            playing = false
        }
    }

    private func caption(_ step: GuidePhase) -> String {
        step == .asked ? "Search the directory for Jev" : step.caption
    }

    @MainActor static func window() -> NSWindow {
        let w = NSWindow(contentViewController: NSHostingController(rootView: PracticeDemo()))
        w.title = "MapleAI Glide — Practice"
        w.styleMask = [.titled, .closable, .miniaturizable]
        w.isReleasedWhenClosed = false
        return w
    }
}

final class PracticeDelegate: NSObject, NSApplicationDelegate {
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
