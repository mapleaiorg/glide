import CoreGraphics
import Foundation
import Testing
@testable import GlideCore

@Suite struct FenceTests {
    @Test func startsWithTheUsualPasswordManagersAndMatchesTheBrainsList() throws {
        let fence = Fence()
        #expect(fence.blocks(bundleID: "com.1password.1password", name: "1Password"))
        #expect(fence.blocks(bundleID: nil, name: "1Password 7"))
        #expect(fence.blocks(bundleID: "com.apple.Passwords", name: nil))
        #expect(!fence.blocks(bundleID: "com.apple.TextEdit", name: "TextEdit"))
        #expect(!fence.blocks(bundleID: nil, name: nil) && !fence.blocks(bundleID: "", name: ""))
        let source = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("../../../src/glide/fence.py").standardizedFileURL
        if let text = try? String(contentsOf: source, encoding: .utf8),
           let start = text.range(of: "DEFAULT_FENCED = ["), let end = text.range(of: "\n]", range: start.upperBound..<text.endIndex) {
            let brain = text[start.upperBound..<end.lowerBound].split(separator: "\"").enumerated()
                .filter { $0.offset % 2 == 1 }.map { String($0.element) }
            #expect(brain == Fence.defaults)
        }
    }

    @Test(arguments: ["Notes", "notes", " Notes ", "/Applications/Notes.app", "/Applications/Notes.app/", "Notes 4.2", "NOTES v3"])
    func oneAppHasManySpellings(_ name: String) {
        #expect(Fence(["Notes"]).blocks(bundleID: nil, name: name))
        #expect(Fence([name]).blocks(bundleID: nil, name: "Notes"))
    }

    @Test func aNameInsideAnotherNameIsAnotherApp() {
        let fence = Fence(["Notes", "7"])
        #expect(!fence.blocks(bundleID: nil, name: "Notes Helper") && !fence.blocks(bundleID: nil, name: "Sticky Notes"))
        #expect(fence.blocks(bundleID: nil, name: "7"))
    }

    @Test func glideAndGliderStayBehindItWithAnEmptyList() {
        let fence = Fence([])
        for app in ["Glide", "Glider", "org.mapleai.glide", "ai.maple.glider"] {
            #expect(fence.blocks(bundleID: app, name: nil) && fence.blocks(bundleID: nil, name: app))
        }
        #expect(!fence.blocks(bundleID: "com.1password.1password", name: "1Password"))
    }

    @Test func aBadEntryIsLeftOutAndTheListIsBounded() {
        #expect(Fence.clean(["", "  ", "A\nB", String(repeating: "x", count: 129), "Notes", " Notes "]) == ["Notes"])
        #expect(Fence.clean((0..<90).map { "App\($0)x" }).count == Fence.maxApps)
    }

    @Test func fencedWindowsAreBlackWhateverThePasswordManagerSettingSays() {
        func window(_ pid: Int32, _ owner: String, _ rect: CGRect) -> [String: Any] {
            [kCGWindowOwnerPID as String: NSNumber(value: pid), kCGWindowOwnerName as String: owner,
             kCGWindowBounds as String: rect.dictionaryRepresentation as NSDictionary,
             kCGWindowLayer as String: NSNumber(value: 0), kCGWindowAlpha as String: NSNumber(value: 1),
             kCGWindowSharingState as String: NSNumber(value: 1)]
        }
        let notes = CGRect(x: 0, y: 0, width: 100, height: 100), bank = CGRect(x: 200, y: 0, width: 50, height: 50)
        let vault = CGRect(x: 0, y: 200, width: 40, height: 40), glide = CGRect(x: 300, y: 300, width: 10, height: 10)
        let list = [window(9, "Glide", glide), window(2, "Bank", bank), window(1, "Notes", notes), window(3, "Bitwarden", vault)]
        let bundle: (pid_t) -> String? = { _ in nil }
        #expect(PasswordManagers.rects(list, me: 9, fence: Fence(["Bank"]), bundleOf: bundle) == [bank, vault])
        #expect(PasswordManagers.rects(list, me: 9, fence: Fence(["Bank"]), passwordManagers: false, bundleOf: bundle) == [bank])
        #expect(PasswordManagers.rects(list, me: 8, fence: Fence([]), passwordManagers: false, bundleOf: bundle) == [glide])
        #expect(PasswordManagers.rects(list, me: 9, bundleOf: bundle) == [vault])
    }
}
