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
        if state.canSummonQuickRequest {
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
        let view = QuickRequest(state: state, width: min(476, screen.width - 24), dismiss: { [weak self, weak panel] in
            panel?.orderOut(nil)
            self?.requestPanel = nil
        }, expand: { [weak self] in self?.openCommandBox() })
        let host = NSHostingView(rootView: view)
        panel.contentView = host
        let size = host.fittingSize
        panel.setFrame(CGRect(origin: CommandBox.floatingOrigin(size: size, visibleFrame: screen, gap: 38),
                              size: size), display: false)
        panel.level = .floating
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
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
    /// Summoning while busy opens the usual controls. Only the explicit
    /// replace action may interrupt work to start a new request.
    var canSummonQuickRequest: Bool {
        onboarded && !poweredOff && disclosureAccepted && !menuBarActivity.isActive
            && !wantsLive && pendingText.isEmpty && overlay.model.confirm == nil && !firstLook
            && demo != .running
    }
}

struct QuickRequest: View {
    @ObservedObject var state: AppState
    let width: CGFloat
    let dismiss: () -> Void
    let expand: () -> Void
    @FocusState private var focused: Bool

    var body: some View {
        VStack(spacing: 11) {
            HStack(spacing: 8) {
                GlideMark(size: 19)
                Text("Glide").font(.system(size: 14, weight: .semibold))
                Text(state.mode.title).font(.system(size: 12, weight: .medium))
                    .foregroundStyle(P.ink2)
                Spacer()
                Button("More") { cancel(); expand() }
                    .disabled(state.listening)
                Button(action: cancel) { Image(systemName: "xmark").frame(width: 24, height: 24) }
                    .keyboardShortcut(.cancelAction)
                    .accessibilityLabel("Cancel request")
            }
            .buttonStyle(.plain)
            HStack(spacing: 10) {
                Button(action: voice) {
                    Image(systemName: state.listening ? "waveform" : "mic.fill")
                        .font(.system(size: 16, weight: .medium))
                        .foregroundStyle(P.canopy)
                        .frame(width: 34, height: 34)
                        .background(P.canopySoft, in: Circle())
                }
                .accessibilityLabel(state.listening ? "Discard recording and type" : "Start talking")
                .help(state.listening ? "Discard recording and type (⌘D)" : "Talk (⌘D)")
                .keyboardShortcut("d", modifiers: .command)
                if state.listening {
                    Text("Listening…").font(.system(size: 17, weight: .medium))
                    Spacer()
                    Button("Send voice", action: send)
                        .font(.system(size: 14, weight: .semibold))
                        .keyboardShortcut(.defaultAction)
                } else {
                    TextField("What would you like to do?", text: $state.draft)
                        .font(.system(size: 17)).textFieldStyle(.plain)
                        .focused($focused).onSubmit(send)
                    Button(action: send) {
                        Image(systemName: "arrow.up").font(.system(size: 16, weight: .bold))
                            .foregroundStyle(.white).frame(width: 34, height: 34)
                            .background(Color.black, in: Circle())
                    }
                    .accessibilityLabel("Send request")
                    .disabled(state.draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
            .buttonStyle(.plain)
            .padding(8).background(P.surface, in: Capsule())
            HStack {
                Text(state.listening ? "Return to send  ·  Esc to discard" : "⌘D to talk  ·  Return to send")
                Spacer()
                Text(state.captureMode == .app ? "Selected app" : "Screen")
            }
            .lineLimit(1).font(.system(size: 12)).foregroundStyle(P.ink2)
        }
        .foregroundStyle(P.ink)
        .padding(16).frame(width: width)
        .background(RadialGradient(colors: [P.canopyHi.opacity(0.18), .clear],
                                   center: .topLeading, startRadius: 1, endRadius: 280),
                    in: RoundedRectangle(cornerRadius: 26))
        .background(P.surfaceSunken, in: RoundedRectangle(cornerRadius: 26))
        .overlay(RoundedRectangle(cornerRadius: 26).strokeBorder(P.hairlineStrong))
        .onAppear { focused = true }
        .onChange(of: state.poweredOff) { _, off in if off { dismiss() } }
    }

    private func cancel() {
        if state.listening { state.stop() }
        dismiss()
    }
    private func voice() {
        if state.listening {
            state.stop()
            focused = true
        } else {
            state.startListening()
            if !state.listening && state.answerIsProblem { expand() }
        }
    }
    private func send() {
        if state.listening {
            state.stopListening()
        } else {
            guard !state.draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
            state.ask(state.draft)
            guard state.draft.isEmpty else {
                if state.answerIsProblem { expand() }
                return
            }
        }
        dismiss()
    }
}
