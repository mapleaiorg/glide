import AppKit
import Carbon
import Combine
import GlideClient
import GlideCore
import SwiftUI

// Glide: menu-bar app. The Drop lives on screen; this shell is the quiet
// utility around it (popover, onboarding, settings, history).
//
//   Glide.app                      normal launch
//   GlideApp --practice            replay the local practice directory without starting a session
//   GlideApp --shot popover|onboarding|settings|history [--theme light|dark] [--frame-file PATH]
//                                     render one window with sample data for screenshots
//                                     (no brain connection, no microphone, no prompts)
//   Glide --self-test DIR          onboarding to the Demo model and a dry run with the
//                                     app's own brain, settings isolated (see SelfTest.swift)
//   GlideApp --render-onboarding DIR
//                                     every onboarding screen to PNG (ImageRenderer, light
//                                     and dark); needs no visible screen

final class AppDelegate: NSObject, NSApplicationDelegate, NSPopoverDelegate {
    let state = AppState.shared
    var statusItem: NSStatusItem?
    let popover = NSPopover()
    var windows: [String: NSWindow] = [:]
    var hotkey: Hotkey?
    var stopHotkey: Hotkey?
    var openHotkey: Hotkey?
    /// The command box as a floating window, when the menu-bar icon cannot hold the popover.
    var commandPanel: NSPanel?
    var requestPanel: RequestPanel? {
        didSet { state.overlay.model.compactPresented = requestPanel != nil }
    }
    /// Notes each app other than Glide that becomes active (AppState.appActivated).
    var activationWatch: NSObjectProtocol?
    private var indicatorObserver: AnyCancellable?
    /// Built-in updates (design: src/glide/update.py): nothing is asked until the user clicks
    /// "Check for Updates…" or turns on the daily check.
    var updates: UpdateController?
    let updateItem = NSMenuItem(title: "Check for Updates…", action: nil, keyEquivalent: "")

    /// Keep editing shortcuts available in the floating command field.
    func installMenu() {
        let main = NSMenu()
        let appItem = NSMenuItem()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Show Glide", action: #selector(showControls), keyEquivalent: "0").target = self
        appMenu.addItem(withTitle: "Settings…", action: #selector(openSettingsWindow), keyEquivalent: ",").target = self
        appMenu.addItem(.separator())
        updateItem.target = updates
        updateItem.action = #selector(UpdateController.menuAction)
        appMenu.addItem(updateItem)
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "Quit Glide", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appItem.submenu = appMenu
        main.addItem(appItem)
        let editItem = NSMenuItem()
        let edit = NSMenu(title: "Edit")
        edit.addItem(withTitle: "Undo", action: Selector(("undo:")), keyEquivalent: "z")
        edit.addItem(withTitle: "Redo", action: Selector(("redo:")), keyEquivalent: "Z")
        edit.addItem(.separator())
        edit.addItem(withTitle: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        edit.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        edit.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        edit.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        editItem.submenu = edit
        main.addItem(editItem)
        NSApp.mainMenu = main
    }

    func applicationDidFinishLaunching(_ n: Notification) {
        MainActor.assumeIsolated {
            if let icon = MapleSignal.dockIcon() { NSApp.applicationIconImage = icon }
        }
        // No Accessibility read before Glide asked on a fresh install (AccessibilityCheck):
        // on macOS 26 the read itself opens a hidden alert that blocks Screen Recording.
        let store = AppState.store
        AXPermission.mayCheck = {
            AccessibilityCheck.mayRead(asked: store.bool(forKey: AccessibilityCheck.askedKey), onboarded: store.bool(forKey: "onboarded"))
        }
        // Apps a crashed or killed run asked for their accessibility tree go back first.
        try? FileManager.default.createDirectory(at: UpdateController.profile, withIntermediateDirectories: true)
        SecureFieldMask.manualStateFile = UpdateController.profile.appendingPathComponent("manual-accessibility.json")
        SecureFieldMask.restoreAfterCrash()
        let u = UpdateController(state: state)
        u.changed = { [weak self] in self?.refreshUpdateItem() }
        state.openUpdate = { [weak self, weak u] in
            self?.popover.performClose(nil)
            u?.menuAction()
        }
        updates = u
        state.overlay.model.onSteer = { [weak self] in self?.replaceRequest() }
        installMenu()
        u.start()
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item.button?.image = StatusIcon.image(running: false)
        item.button?.target = self
        item.button?.action = #selector(togglePopover)
        item.button?.sendAction(on: [.leftMouseUp, .rightMouseUp])
        item.button?.setAccessibilityLabel("Glide")
        statusItem = item

        popover.behavior = .transient
        popover.delegate = self

        state.overlay.show()
        indicatorObserver = state.$status.combineLatest(state.$live, state.$captureMode, state.$privateApp)
            .combineLatest(state.$label, state.$listening)
            .sink { [weak self] _ in
                // Published emits before the properties are set.
                DispatchQueue.main.async { self?.refreshIndicator() }
            }
        state.showDisclosure = { [weak self] in
            guard let self, self.windows["onboarding"]?.isVisible != true else { return }
            self.show("disclosure")
        }

        state.runOnboarding = { [weak self] in self?.rerunOnboarding() }
        // Drive: an ask closes the box and gives the keyboard back (AppState.returnFocus)
        // to the last app other than Glide that became active.
        state.noteBoxOpening()
        activationWatch = NSWorkspace.shared.notificationCenter.addObserver(
            forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: .main) { [weak self] note in
            let pid = (note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication)?.processIdentifier
            MainActor.assumeIsolated {
                if let pid { self?.state.appActivated(pid) }
            }
        }
        state.closeCommandBox = { [weak self] in
            self?.popover.performClose(nil)
            self?.commandPanel?.close()
        }
        state.openCommandBox = { [weak self] in self?.openCommandBox() }
        state.shortcutsChanged = { [weak self] in self?.registerShortcuts() }
        registerShortcuts()
        state.recordStatus()  // what `glide-client doctor` reports for this app, not for a terminal
        // Look for a signed-in Codex CLI up front, so a user on the Demo model
        // or without a key is offered the ChatGPT plan without opening Settings.
        // A provider the user never chose is the first model that works here
        // (ModelChoice.firstWorking); the slow checks finish before connecting.
        if !state.onboarded {
            state.pickFirstModel {}
            show("onboarding")
        } else {
            state.pickFirstModel { [weak self] in
                guard let self else { return }
                if self.state.modelOffer != nil, self.state.chatgptSignIn == .unchecked { self.state.checkChatGPTPlan() }
                // An install that never picked a mode: the one-time mode step
                // first; its answer (or closing it) connects.
                if self.state.offersDriveStep {
                    self.show("drive")
                } else {
                    self.state.connect()
                    if self.state.disclosureAccepted && !self.state.needsDisclosure { self.showQuickRequest() }
                }
            }
        }
    }

    /// Settings > General > Run onboarding again: a fresh flow from the welcome.
    /// The consent already given stays; the disclosure page asks again only for a new company.
    func rerunOnboarding() {
        windows["settings"]?.close()
        windows["onboarding"]?.close()
        windows["onboarding"] = nil
        show("onboarding")
    }

    /// Opening Glide again (Dock, Finder, Spotlight) opens the command box,
    /// so it is reachable even when the menu-bar icon hides behind the notch.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        showControls()
        return false
    }

    @objc func showControls() {
        if !state.onboarded {
            show("onboarding")
        } else if let panel = requestPanel, panel.isVisible {
            // A Dock click must never discard an in-progress recording.
            panel.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
        } else {
            summon()
        }
    }

    func applicationDockMenu(_ sender: NSApplication) -> NSMenu? {
        let menu = statusMenu(forDock: true)
        menu.insertItem(withTitle: "Show Glide", action: #selector(showControls), keyEquivalent: "", at: 0).target = self
        return menu
    }

    /// The open shortcut (and a reopen from the Dock or Finder): the floating
    /// command box, a non-activating panel, so the app in front stays in
    /// front and the box still takes the keyboard. Activating Glide here
    /// lost the keyboard to VS Code, which took the front back within 0.4 s.
    /// A menu-bar click still opens the popover (`showCommandBox`).
    func openCommandBox() {
        state.noteBoxOpening()
        if requestPanel != nil && state.listening { state.stop() }
        requestPanel?.orderOut(nil)
        requestPanel = nil
        showCommandPanel()
    }

    /// The menu-bar click and the open shortcut both come here. The popover
    /// is sized for the screen of the icon before it is shown, and checked
    /// once shown: if any of it is outside that screen's visible frame
    /// (under the menu bar, behind the notch, past an edge), the floating
    /// window opens on that screen instead (public #1007, #854).
    func showCommandBox() {
        state.refreshPermissionWarning()
        if requestPanel != nil && state.listening { state.stop() }
        requestPanel?.orderOut(nil)
        requestPanel = nil
        guard !popover.isShown else { return }
        state.noteBoxOpening()  // a menu-bar click leaves the user's app in front until here
        if let p = commandPanel, p.isVisible {  // already open, maybe because the popover did not fit
            p.makeKeyAndOrderFront(nil)
            CommandBoxFocus.focusWhenReady(p, activates: false, missed: { [weak self] in self?.state.keyboardMissed() })
            return
        }
        guard commandBoxPresentation == .popover, let b = statusItem?.button, let screen = b.window?.screen else {
            showCommandPanel()
            return
        }
        commandPanel?.close()
        // A menu-bar click does not make Glide the active app; without it
        // the popover cannot take the keyboard and typing goes elsewhere.
        NSApp.activate()  // macOS 14 cooperative activation
        popover.contentViewController = commandView(on: screen).makeController()
        popover.show(relativeTo: b.bounds, of: b, preferredEdge: .minY)
        if let w = popover.contentViewController?.view.window {
            CommandBoxFocus.focusWhenReady(w, missed: { [weak self] in self?.state.keyboardMissed() })
        }
    }

    func commandView(on screen: NSScreen) -> PopoverView {
        commandView(maximumHeight: CommandBox.maxHeight(visibleFrame: screen.visibleFrame))
    }

    func commandView(maximumHeight: CGFloat) -> PopoverView {
        PopoverView(state: state, openSettings: { [weak self] in self?.show("settings") },
                    openHistory: { [weak self] in self?.show("history") }, maximumHeight: maximumHeight)
    }

    /// Watches the shown popover's window; AppKit can move or grow it after
    /// it opens (the opening animation, content that grows).
    private var popoverWatch: [NSObjectProtocol] = []

    func popoverDidShow(_ notification: Notification) {
        guard let w = popover.contentViewController?.view.window else { return }
        let check: @Sendable (Notification) -> Void = { [weak self] _ in
            MainActor.assumeIsolated { self?.keepPopoverOnScreen() }
        }
        popoverWatch = [NSWindow.didResizeNotification, NSWindow.didMoveNotification].map {
            NotificationCenter.default.addObserver(forName: $0, object: w, queue: .main, using: check)
        }
        keepPopoverOnScreen()
    }

    func popoverDidClose(_ notification: Notification) {
        popoverWatch.forEach(NotificationCenter.default.removeObserver)
        popoverWatch = []
    }

    /// The popover's content (the box under its arrow) must lie inside the
    /// visible frame of its screen; otherwise it gives way to the floating
    /// window there, which is always placed inside it.
    func keepPopoverOnScreen() {
        guard popover.isShown, let v = popover.contentViewController?.view, let w = v.window,
              let screen = w.screen ?? statusItem?.button?.window?.screen else { return }
        let content = w.convertToScreen(v.convert(v.bounds, to: nil))
        if CommandBox.fits(content, in: screen.visibleFrame) { return }
        popover.performClose(nil)
        showCommandPanel(on: screen)
    }

    /// macOS acts on this shortcut itself: an input-source shortcut
    /// (symbolic hotkeys 60 and 61) with more than one keyboard input source.
    func systemHolds(_ s: Shortcut) -> Bool {
        SystemShortcuts.holds(s, symbolicHotKeys: AppState.symbolicHotKeys, keyboardSources: AppState.keyboardSources)
    }

    var commandBoxPresentation: CommandBox.Presentation {
        guard let b = statusItem?.button, let w = b.window else { return .floating }
        let frame = w.convertToScreen(b.convert(b.bounds, to: nil))
        let screen = w.screen
        let notch = screen.flatMap { CommandBox.notch(leftArea: $0.auxiliaryTopLeftArea, rightArea: $0.auxiliaryTopRightArea) }
        return CommandBox.presentation(button: frame, visible: w.occlusionState.contains(.visible),
                                       screen: screen?.frame, notch: notch)
    }

    /// Keeps the floating window inside its screen's visible frame as its
    /// content grows (an NSWindow grows up from its bottom edge) or it moves
    /// to another display; dropped when the window closes.
    private var panelFit: CommandPanelFit?
    private var panelWatch: [NSObjectProtocol] = []

    /// The floating command box, on `screen` or else the screen the pointer
    /// is on, sized for it and placed inside its visible frame. It is a
    /// non-activating panel (`CommandBoxPanel`): it becomes the key window,
    /// so typing and Esc go to it, while the app in front stays in front.
    func showCommandPanel(on screen: NSScreen? = nil) {
        state.noteBoxOpening()
        popover.performClose(nil)
        if let p = commandPanel, p.isVisible, screen == nil || p.screen == screen {
            p.makeKeyAndOrderFront(nil)
            CommandBoxFocus.focusWhenReady(p, activates: false, missed: { [weak self] in self?.state.keyboardMissed() })
            return
        }
        commandPanel?.close()
        let screens = NSScreen.screens
        let pointer = CommandBox.visibleFrame(at: NSEvent.mouseLocation, screens: screens.map { ($0.frame, $0.visibleFrame) })
        guard let screen = screen ?? screens.first(where: { $0.visibleFrame == pointer }) ?? NSScreen.main else { return }
        stopPanelWatch()
        let fit = CommandPanelFit(initial: screen.visibleFrame,
                                  visibleFrame: { w in (w.screen ?? screen).visibleFrame },
                                  makeBox: { [weak self, state] limit in
                                      self?.commandView(maximumHeight: limit) ?? PopoverView(state: state, maximumHeight: limit)
                                  })
        let p = fit.panel
        panelFit = fit
        let center = NotificationCenter.default
        panelWatch = [
            center.addObserver(forName: NSWindow.willCloseNotification, object: p, queue: .main) { [weak self] note in
                MainActor.assumeIsolated {
                    // Only this window's close: a replaced window's close must not drop the new one's watch.
                    guard let self, (note.object as? NSWindow) === self.commandPanel else { return }
                    self.stopPanelWatch()
                }
            },
        ]
        // Drive keys must not type into the box while it has the keyboard
        // with another app in front (CommandBoxKeyboard).
        panelWatch += [NSWindow.didBecomeKeyNotification, NSWindow.didResignKeyNotification].map { name in
            center.addObserver(forName: name, object: p, queue: .main) { note in
                let key = note.name == NSWindow.didBecomeKeyNotification
                MainActor.assumeIsolated { CommandBoxKeyboard.shared.held = key }
            }
        }
        commandPanel = p
        p.makeKeyAndOrderFront(nil)
        CommandBoxKeyboard.shared.held = p.isKeyWindow
        CommandBoxFocus.focusWhenReady(p, activates: false, missed: { [weak self] in self?.state.keyboardMissed() })
    }

    func stopPanelWatch() {
        CommandBoxKeyboard.shared.held = false
        panelWatch.forEach(NotificationCenter.default.removeObserver)
        panelWatch = []
        panelFit?.stop()
        panelFit = nil
    }

    /// Talk (hold), open the command box, and the optional extra stop
    /// shortcut, from Settings. Esc twice is separate (the input tap) and always on.
    func registerShortcuts() {
        hotkey = nil
        stopHotkey = nil
        openHotkey = nil
        guard !state.poweredOff else { return }
        var taken: [String] = []
        let talk = state.companion.talk
        refreshIndicator()  // the tooltip names the chosen talk shortcut
        let h = Hotkey(id: 1, keyCode: UInt32(talk.keyCode), modifiers: talk.carbonModifiers,
                       down: { [weak self] in self?.state.startListening() },
                       up: { [weak self] in self?.state.stopListening() })
        if h.registered { hotkey = h } else { taken.append(talk.display) }
        if let stop = state.companion.stop {
            let s = Hotkey(id: 2, keyCode: UInt32(stop.keyCode), modifiers: stop.carbonModifiers,
                           down: { [weak self] in self?.state.stop() }, up: {})
            if s.registered { stopHotkey = s } else { taken.append(stop.display) }
        }
        // The open shortcut: refused when it is the talk or stop shortcut, or
        // one macOS holds itself; said so in Settings and onboarding.
        let c = state.companion
        var openProblem = CommandBox.openShortcutProblem(open: c.open, talk: c.talk, stop: c.stop,
                                                         systemHeld: c.open.map(systemHolds) ?? false)
        if let open = c.open, openProblem == nil {
            let o = Hotkey(id: 3, keyCode: UInt32(open.keyCode), modifiers: open.carbonModifiers,
                           down: { [weak self] in self?.summon() }, up: {})
            if o.registered {
                openHotkey = o
            } else {
                openProblem = CommandBox.openShortcutProblem(open: open, talk: c.talk, stop: c.stop,
                                                             systemHeld: false, registered: false)
            }
        }
        state.openShortcutNote = openProblem
        let held = systemHolds(talk)
        state.shortcutNote = !taken.isEmpty
            ? "\(taken.joined(separator: " and ")) is already used by another app. Pick another shortcut."
            : (held ? SystemShortcuts.note(talk) : nil)
    }

    func applicationWillTerminate(_ n: Notification) {
        state.stop()
        state.session?.close()
        state.cancelChatGPTSignIn?()  // a `codex login` still waiting stops with the app
        state.brain.stop()  // only stops a brain this app started
        SecureFieldMask.restoreManualAccessibility()  // Electron apps and browsers go back as they were
    }

    /// "Screen → OpenAI" next to the icon while frames stream, with the full
    /// sentence as tooltip and accessibility label; the bare icon otherwise.
    func refreshIndicator() {
        guard let item = statusItem, let b = item.button else { return }
        let activity = state.menuBarActivity
        b.image = StatusIcon.image(running: activity.isActive)
        let label = activity.displayLabel
        let word = label == .idle ? "" : ", \(label.word)"
        if state.status == .connected {
            item.length = NSStatusItem.variableLength
            b.imagePosition = .imageLeading
            b.title = " " + state.menuBarTitle
            b.toolTip = "\(state.sendingText). Hold \(state.companion.talk.display) to talk."
            b.setAccessibilityLabel("Glide\(word). \(state.sendingText)")
        } else {
            item.length = NSStatusItem.squareLength
            b.title = ""
            b.imagePosition = .imageOnly
            b.toolTip = "Glide: hold \(state.companion.talk.display) to talk. Not sending anything."
            b.setAccessibilityLabel("Glide\(word)")
        }
    }

    @objc func togglePopover() {
        guard let b = statusItem?.button else { return }
        if let e = NSApp.currentEvent, e.type == .rightMouseUp || e.modifierFlags.contains(.control) {
            popover.performClose(nil)
            statusMenu().popUp(positioning: nil, at: NSPoint(x: 0, y: b.bounds.height + 4), in: b)
            return
        }
        if let panel = requestPanel, panel.isVisible {
            if state.listening { panel.makeKeyAndOrderFront(nil) }
            else { panel.orderOut(nil); requestPanel = nil }
        } else if popover.isShown {
            popover.performClose(nil)
        } else if let p = commandPanel, p.isVisible {
            p.close()
        } else {
            showControls()
        }
    }

    /// Right-click (or Control-click) on the menu-bar icon.
    func statusMenu(forDock: Bool = false) -> NSMenu {
        let m = NSMenu()
        m.autoenablesItems = false
        let stop = m.addItem(withTitle: "Stop now", action: #selector(stopNow), keyEquivalent: "")
        stop.target = self
        stop.isEnabled = !state.poweredOff
        let request = m.addItem(withTitle: "Stop and start a new request…", action: #selector(replaceRequest), keyEquivalent: "")
        request.target = self
        request.isEnabled = state.onboarded && !state.poweredOff
        let power = m.addItem(withTitle: state.poweredOff ? "Turn On Glide" : "Turn Off Glide",
                              action: #selector(togglePower), keyEquivalent: "")
        power.target = self
        m.addItem(.separator())
        m.addItem(withTitle: "Play practice demo…", action: #selector(playPractice), keyEquivalent: "").target = self
        if let u = updates {
            let check = NSMenuItem(title: u.menuTitle, action: #selector(UpdateController.menuAction), keyEquivalent: "")
            check.target = u
            check.isEnabled = u.menuEnabled
            m.addItem(check)
            if let old = u.installer.rollbackVersion {
                let back = NSMenuItem(title: "Go back to Glide \(old)…", action: #selector(UpdateController.rollbackAction),
                                      keyEquivalent: "")
                back.target = u
                m.addItem(back)
            }
            m.addItem(.separator())
        }
        let settings = NSMenuItem(title: "Settings…", action: #selector(openSettingsWindow), keyEquivalent: ",")
        settings.target = self
        m.addItem(settings)
        // macOS supplies Quit on the Dock menu.
        if !forDock { m.addItem(withTitle: "Quit Glide", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q") }
        return m
    }

    @objc func stopNow() { state.stop() }
    @objc func playPractice() { show("practice") }
    func applicationDidBecomeActive(_ notification: Notification) {
        state.refreshPermissionWarning()
        state.recordStatus()
    }
    @objc func togglePower() { state.poweredOff ? state.turnOn() : state.turnOff() }

    @objc func openSettingsWindow() { show("settings") }

    /// The app menu's update item follows the update phase (title, progress, enabled).
    func refreshUpdateItem() {
        guard let u = updates else { return }
        updateItem.title = u.menuTitle
        updateItem.isEnabled = u.menuEnabled
    }

    func show(_ name: String) {
        popover.performClose(nil)
        if !state.listening {
            requestPanel?.orderOut(nil)
            requestPanel = nil
        }
        if let w = windows[name] {
            w.makeKeyAndOrderFront(nil)
            NSApp.activate()  // macOS 14 cooperative activation
            return
        }
        let w = AppWindows.make(name, state: state) { [weak self] in
            guard let self else { return }
            self.windows[name]?.close()
            // Setup done on an install that never picked a mode: the one-time
            // Drive step before tasks start.
            if name == "onboarding", self.state.offersDriveStep { self.show("drive"); return }
            // The Drive step connects from its close (below), answered or not.
            if name != "disclosure" && name != "drive" { self.state.connect() }  // accepting connects by itself
        }
        if name == "drive" {
            // Every close (a button, or the close button unanswered: Dry-run,
            // no Drive consent, not asked again) connects once, if nothing did.
            _ = NotificationCenter.default.addObserver(forName: NSWindow.willCloseNotification, object: w, queue: .main) {
                [weak self] _ in
                MainActor.assumeIsolated {
                    guard let self else { return }
                    self.state.driveStepClosed()
                    if self.state.connectsAfterDriveStep { self.state.connect() }
                }
            }
        }
        w.isReleasedWhenClosed = false
        w.center()
        windows[name] = w
        if name == "drive" {
            // The one-time Drive step must be seen: macOS 14 cooperative
            // activation leaves a new window behind the app in front (seen on
            // a test Mac with TextEdit and Finder in front), so it floats
            // above other windows until it is answered or closed.
            w.level = .floating
        }
        w.makeKeyAndOrderFront(nil)
        NSApp.activate()  // macOS 14 cooperative activation
        if name == "drive" { w.orderFrontRegardless() }
    }
}

enum AppWindows {
    /// The setup window, found by OnboardingView to come back over System Settings.
    static let onboardingID = NSUserInterfaceItemIdentifier("onboarding")

    static func make(_ name: String, state: AppState, onboardingDone: @escaping () -> Void = {}) -> NSWindow {
        let view: AnyView
        var style: NSWindow.StyleMask = [.titled, .closable, .miniaturizable]
        var title = "Glide"
        switch name {
        case "practice": return MainActor.assumeIsolated { PracticeDemo.window() }
        case "onboarding":
            // A first run picks up where it left off (a relaunch for Screen
            // Recording); Run onboarding again starts from the agent page.
            let flow = state.onboarded ? OnboardingFlow()
                : OnboardingFlow.resume(saved: state.onboardingResumeStep,
                                        .init(consentCovered: state.disclosureAccepted,
                                              permissionsGranted: PermissionsModel.allGranted))
            view = AnyView(OnboardingView(state: state, flow: flow, finish: onboardingDone))
            style.insert(.fullSizeContentView)
        case "settings":
            view = AnyView(SettingsView(state: state))
            title = "Settings"
            style.insert(.fullSizeContentView)
        case "history":
            view = AnyView(HistoryView(state: state))
            title = "History"
            style.insert(.fullSizeContentView)
        case "disclosure":
            view = AnyView(DisclosureView(state: state, done: onboardingDone, cancelled: onboardingDone))
            title = "What Glide sends"
        case "drive":
            view = AnyView(DriveStepView(state: state, done: onboardingDone))
            title = "Drive"
        default:
            view = AnyView(PopoverView(state: state).background(.regularMaterial))
        }
        let host = NSHostingController(rootView: view)
        let w = NSWindow(contentViewController: host)
        w.styleMask = style
        w.title = title
        if name == "onboarding" {
            w.identifier = onboardingID
            w.titlebarAppearsTransparent = true
            w.titleVisibility = .hidden
        }
        if name == "settings" || name == "history" {
            // Quiet chrome like the mock: no visible title, content runs under the bar.
            w.titleVisibility = .hidden
            w.titlebarAppearsTransparent = true
        }
        return w
    }
}

/// Menu-bar icon: template leaf, with a red dot during tasks or microphone capture.
enum StatusIcon {
    static func image(running: Bool) -> NSImage {
        let size = NSSize(width: 18, height: 18)
        let img = NSImage(size: size, flipped: true) { _ in
            let p = NSBezierPath()
            let leaf: [(CGFloat, CGFloat)] = [
                (50, 2), (60, 22), (70, 16), (66, 40), (81, 27), (84, 36), (98, 33), (92, 49),
                (98, 54), (70, 74), (73, 83), (53, 80), (53, 98), (47, 98), (47, 80), (27, 83),
                (30, 74), (2, 54), (8, 49), (2, 33), (16, 36), (19, 27), (34, 40), (30, 16), (40, 22),
            ]
            for (i, point) in leaf.enumerated() {
                let pt = NSPoint(x: 1 + point.0 * 0.16, y: 1 + point.1 * 0.16)
                if i == 0 { p.move(to: pt) } else { p.line(to: pt) }
            }
            p.close()
            // Let the menu bar show through the arrow at either appearance.
            p.windingRule = .evenOdd
            p.move(to: NSPoint(x: 5.3, y: 6.0))
            p.line(to: NSPoint(x: 11, y: 7.5))
            p.curve(to: NSPoint(x: 7, y: 11.1), controlPoint1: NSPoint(x: 13.1, y: 11),
                    controlPoint2: NSPoint(x: 9, y: 13))
            p.close()
            NSColor.labelColor.setFill()
            p.fill()
            if running {
                NSColor(srgbRed: 1, green: 0.27, blue: 0.27, alpha: 1).setFill()
                NSBezierPath(ovalIn: NSRect(x: 13, y: 13, width: 4, height: 4)).fill()
            }
            return true
        }
        img.isTemplate = !running
        return img
    }
}

/// Global hotkey with press and release (push to talk), via Carbon.
final class Hotkey {
    var ref: EventHotKeyRef?
    var handler: EventHandlerRef?
    let id: UInt32
    let down: () -> Void
    let up: () -> Void
    /// False when another app already registered the same shortcut.
    private(set) var registered = false

    init(id: UInt32, keyCode: UInt32, modifiers: UInt32, down: @escaping () -> Void, up: @escaping () -> Void) {
        self.id = id
        self.down = down
        self.up = up
        var types = [EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed)),
                     EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyReleased))]
        let me = Unmanaged.passUnretained(self).toOpaque()
        InstallEventHandler(GetApplicationEventTarget(), { _, event, data in
            guard let data, let event else { return OSStatus(eventNotHandledErr) }
            let hk = Unmanaged<Hotkey>.fromOpaque(data).takeUnretainedValue()
            var hid = EventHotKeyID()
            GetEventParameter(event, EventParamName(kEventParamDirectObject), EventParamType(typeEventHotKeyID), nil,
                              MemoryLayout<EventHotKeyID>.size, nil, &hid)
            // Each shortcut has its own handler: pass the others' events on.
            guard hid.id == hk.id else { return OSStatus(eventNotHandledErr) }
            if GetEventKind(event) == UInt32(kEventHotKeyPressed) { hk.down() } else { hk.up() }
            return noErr
        }, 2, &types, me, &handler)
        let status = RegisterEventHotKey(keyCode, modifiers, EventHotKeyID(signature: OSType(0x4646_4C4C), id: id),
                                         GetApplicationEventTarget(), 0, &ref)
        registered = status == noErr
    }

    deinit {
        if let ref { UnregisterEventHotKey(ref) }
        if let handler { RemoveEventHandler(handler) }
    }
}

// MARK: - Entry

let argv = CommandLine.arguments
let app = NSApplication.shared
if argv.contains("--practice") || Bundle.main.bundleIdentifier == "org.mapleai.glide.practice" {
    let delegate = PracticeDelegate()
    app.delegate = delegate
    app.setActivationPolicy(.regular)
    let practice = MainActor.assumeIsolated { PracticeDemo.window() }
    practice.center()
    practice.makeKeyAndOrderFront(nil)
    app.activate(ignoringOtherApps: true)
    withExtendedLifetime((delegate, practice)) { app.run() }
} else if let i = argv.firstIndex(of: "--render-onboarding"), i + 1 < argv.count {
    exit(MainActor.assumeIsolated { OnboardingRender.run(to: argv[i + 1]) } ? 0 : 1)
} else if let i = argv.firstIndex(of: "--shot"), i + 1 < argv.count {
    Shots.run(name: argv[i + 1], argv: argv)
} else if let i = argv.firstIndex(of: "--self-test"), i + 1 < argv.count {
    SelfTest.run(outDir: argv[i + 1])
} else {
    let delegate = AppDelegate()
    app.delegate = delegate
    app.setActivationPolicy(.regular)
    withExtendedLifetime(delegate) { app.run() }
}
