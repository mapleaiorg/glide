import AppKit
import GlideClient
import GlideCore
import SwiftUI

/// A focused field over the current app. Never take over the main window,
/// accept our own generated input, or capture a draft in a shared window.
final class RequestPanel: NSPanel {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { false }
    override func sendEvent(_ event: NSEvent) {
        guard !InjectedInput.isOurs(event.cgEvent) else { return }
        super.sendEvent(event)
    }
}

extension AppDelegate {
    @objc func replaceRequest() {
        guard state.onboarded, !state.poweredOff else { return }
        state.stop()
        showQuickRequest()
    }

    func summon() {
        state.refreshPermissionWarning()
        if state.onboarded && (state.disclosureAccepted || state.poweredOff) && !state.firstLook && state.demo != .running {
            showQuickRequest()
        } else {
            openCommandBox()
        }
    }

    func showQuickRequest() {
        if let panel = requestPanel, panel.isVisible {
            panel.makeKeyAndOrderFront(nil)
            return
        }
        guard let screen = CommandBox.visibleFrame(at: NSEvent.mouseLocation,
                screens: NSScreen.screens.map { ($0.frame, $0.visibleFrame) }) else {
            openCommandBox()
            return
        }
        commandPanel?.close()
        popover.performClose(nil)
        let panel = RequestPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                                backing: .buffered, defer: false)
        let view = QuickRequest(state: state, width: min(438, screen.width - 24), dismiss: { [weak self, weak panel] in
            panel?.orderOut(nil)
            self?.requestPanel = nil
        }, expand: { [weak self] in self?.openCommandBox() }, submitted: { [weak panel] in
            panel?.resignKey()
            if NSApp.isActive { NSApp.deactivate() }
        })
        let host = NSHostingView(rootView: view)
        panel.contentView = host
        let size = host.fittingSize
        panel.setFrame(CGRect(origin: CommandBox.floatingOrigin(size: size, visibleFrame: screen, gap: 38),
                              size: size), display: false)
        panel.level = .floating
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = false
        panel.sharingType = .none
        panel.hidesOnDeactivate = false
        panel.isReleasedWhenClosed = false
        panel.isMovableByWindowBackground = true
        panel.collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
        panel.setAccessibilityLabel("Glide quick request")
        requestPanel = panel
        panel.makeKeyAndOrderFront(nil)
    }
}

extension AppState {
    /// Only an explicit stop may interrupt work to start another request.
    var canSummonQuickRequest: Bool {
        onboarded && !poweredOff && disclosureAccepted && !menuBarActivity.isActive
            && !wantsLive && pendingText.isEmpty && overlay.model.confirm == nil && !firstLook
            && demo != .running
    }
}

/// A leaf with a rounded silhouette and a single, stationary cutout.
/// Only the highlight moves. It never tracks or replaces the Mac cursor.
private struct MapleSignal: View {
    let active: Bool
    @Environment(\.accessibilityReduceMotion) private var reduced

    private var leaf: Path {
        let points: [(CGFloat, CGFloat)] = [
            (30, 1), (37, 14), (43, 10), (41, 25), (50, 17), (51, 22),
            (59, 21), (55, 32), (59, 35), (44, 46), (46, 52), (32, 49),
            (31, 59), (27, 59), (28, 49), (14, 52), (16, 46), (1, 35),
            (5, 32), (1, 21), (9, 22), (10, 17), (19, 25), (17, 10), (23, 14)
        ]
        let corners = points.map { CGPoint(x: $0.0, y: $0.1) }
        func inset(_ a: CGPoint, toward b: CGPoint) -> CGPoint {
            CGPoint(x: a.x + (b.x-a.x)*0.21, y: a.y + (b.y-a.y)*0.21)
        }
        var path = Path()
        for (i, point) in corners.enumerated() {
            let a = inset(point, toward: corners[(i + corners.count - 1) % corners.count])
            let b = inset(point, toward: corners[(i + 1) % corners.count])
            if i == 0 { path.move(to: a) } else { path.addLine(to: a) }
            path.addQuadCurve(to: b, control: point)
        }
        path.closeSubpath()
        return path
    }

    var body: some View {
        TimelineView(.animation(minimumInterval: 1/24, paused: reduced || !active)) { time in
            let phase = active && !reduced ? sin(time.date.timeIntervalSinceReferenceDate * 3.4) : 0
            ZStack {
                leaf.fill(LinearGradient(colors: [Color(nsColor: NSColor(hex: 0xffcb8f)), .orange,
                                                 Color(nsColor: NSColor(hex: 0xfa4040)), P.canopy],
                                         startPoint: .topLeading, endPoint: .bottomTrailing))
                leaf.fill(RadialGradient(colors: [.white.opacity(0.48), .clear],
                                         center: UnitPoint(x: 0.41 + phase * 0.18, y: 0.29),
                                         startRadius: 0, endRadius: 21))
                leaf.stroke(.white.opacity(0.78), lineWidth: 1.1)
                DropShape().fill(Color(nsColor: NSColor(hex: 0x701128)))
                    .frame(width: 21, height: 21).offset(y: 4)
            }
            .frame(width: 60, height: 60)
            .shadow(color: P.canopy.opacity(0.23 + phase * 0.1), radius: 5, y: 3)
        }
        .frame(width: 60, height: 60)
        .accessibilityHidden(true)
    }
}

struct QuickRequest: View {
    @ObservedObject var state: AppState
    let width: CGFloat
    let dismiss: () -> Void
    let expand: () -> Void
    var submitted: () -> Void = {}
    @FocusState private var focused: Bool

    private var busy: Bool {
        !state.poweredOff && (state.menuBarActivity.isActive || !state.pendingText.isEmpty
            || state.current != nil || state.overlay.model.confirm != nil)
    }

    private var feedback: String {
        if state.poweredOff { return "Glide is off" }
        if state.listening { return "Return to send  ·  Esc to discard" }
        if state.answerIsProblem, let answer = state.answer { return answer }
        if busy { return state.label == .waiting ? "Review the request to continue" : "Esc to stop" }
        if let answer = state.answer { return answer }
        if state.status != .connected { return state.brainNote ?? "Connecting to Glide…" }
        return state.mode.title + "  ·  Hold " + state.companion.talk.display + " to talk"
    }

    var body: some View {
        VStack(spacing: 0) {
            MapleSignal(active: busy).zIndex(1)
            HStack(spacing: 9) {
                if state.poweredOff {
                    Text("Glide").fontWeight(.semibold)
                    Button("Turn On") { state.turnOn() }.foregroundStyle(P.canopy)
                } else if state.listening {
                    Image(systemName: "waveform").foregroundStyle(P.canopy)
                    Text("Listening…")
                    Button("Send voice", action: send).foregroundStyle(P.canopy)
                        .keyboardShortcut(.defaultAction)
                    stopButton
                } else if busy {
                    Text(state.current?.title ?? state.label.word)
                        .lineLimit(1).truncationMode(.tail).fontWeight(.semibold)
                    stopButton
                } else {
                    Button(action: voice) {
                        Image(systemName: "mic.fill").foregroundStyle(P.canopy)
                            .frame(width: 31, height: 31).background(P.canopySoft, in: Circle())
                    }
                    .accessibilityLabel("Start talking").help("Talk (⌘D)")
                    .keyboardShortcut("d", modifiers: .command)
                    TextField("What can I do?", text: $state.draft)
                        .textFieldStyle(.plain).focused($focused).onSubmit(send)
                    Button(action: send) {
                        Image(systemName: "arrow.up").foregroundStyle(.white)
                            .frame(width: 30, height: 30).background(.black, in: Circle())
                    }
                    .accessibilityLabel("Send request")
                    .disabled(state.draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
                Button(action: expand) { Image(systemName: "ellipsis").frame(width: 22, height: 30) }
                    .disabled(state.listening).help("More controls").accessibilityLabel("More")
                if !busy {
                    Button(action: dismiss) { Image(systemName: "xmark").font(.system(size: 12)).frame(width: 20, height: 30) }
                        .keyboardShortcut(.cancelAction).accessibilityLabel("Hide Glide")
                }
            }
            .lineLimit(1).font(.system(size: 15, weight: .medium))
            .padding(.horizontal, 12).frame(height: 48)
            .frame(maxWidth: (busy || state.poweredOff) ? width - 56 : width - 28)
            .fixedSize(horizontal: false, vertical: true)
            .background(.regularMaterial, in: Capsule())
            .overlay(Capsule().strokeBorder(.white.opacity(0.6)))
            .shadow(color: .black.opacity(0.18), radius: 5, y: 3)
            .padding(.top, -6)
            Button(action: expand) {
                Text(feedback).font(.system(size: 12, weight: .medium))
                    .lineLimit(2).multilineTextAlignment(.center)
                    .padding(.horizontal, 14).padding(.vertical, 6)
                    .foregroundStyle(.white).background(.black.opacity(0.9), in: RoundedRectangle(cornerRadius: 15))
            }
            .disabled(state.listening)
            .help(feedback)
            .frame(maxWidth: width - 34)
            .padding(.top, 7)
        }
        .frame(width: width, height: 158, alignment: .top)
        .buttonStyle(.plain).foregroundStyle(P.ink)
        .onAppear { focused = !busy && !state.poweredOff }
        .onChange(of: state.poweredOff) { _, off in if !off { focused = true } }
    }

    private var stopButton: some View {
        Button {
            state.stop()
        } label: {
            Image(systemName: "stop.fill").font(.system(size: 12)).foregroundStyle(.white)
                .frame(width: 30, height: 30).background(.black, in: Circle())
        }
        .keyboardShortcut(.cancelAction).accessibilityLabel("Stop now")
        .help("Stop now (Esc)")
    }

    private func voice() {
        guard state.canSummonQuickRequest else { expand(); return }
        state.startListening()
        if !state.listening && state.answerIsProblem { expand() }
    }

    private func send() {
        if state.listening {
            state.stopListening()
        } else {
            guard state.canSummonQuickRequest else { expand(); return }
            guard !state.draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
            state.ask(state.draft)
            guard state.draft.isEmpty else {
                if state.answerIsProblem { expand() }
                return
            }
        }
        focused = false
        submitted()
    }
}
