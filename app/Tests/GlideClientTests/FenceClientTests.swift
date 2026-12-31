import CoreGraphics
import Foundation
import Testing
@testable import GlideClient
@testable import GlideCore

/// The Mac side of the fence: no command opens an app on the list, clicks
/// inside its window or types while it takes the keys, and nothing is posted.
/// The app at a point, the app in front and the poster are stubs.
@Suite struct FenceClientTests {
    let m = Mapping(shotW: 1000, shotH: 1000, display: DisplayGeometry(id: 1, x: 0, y: 0, widthPt: 1000, heightPt: 1000, scale: 1))
    static let bank: pid_t = 601
    static let notes: pid_t = 602

    /// The bank's window covers the left half of the screen, Notes the right.
    func executor(front: pid_t, mode: InputMode = .drive) -> (Executor, RecordingPoster) {
        let poster = RecordingPoster()
        let e = Executor(mode: mode, targetApp: nil, poster: poster)
        e.fence = Fence(["Bank"])
        e.appAt = { $0.x < 500 ? Self.bank : Self.notes }
        e.appOfPID = { (bundleID: $0 == Self.bank ? "example.bank" : "example.notes", name: $0 == Self.bank ? "Bank" : "Notes") }
        e.frontmostPID = { front }
        e.pointerLocation = { (5, 5) }
        e.menuTakesKeys = { _ in false }
        e.typesIntoSecureField = { false }
        return (e, poster)
    }

    @Test func aLineThatWouldActInAFencedAppIsRefusedAndPostsNothing() {
        let lines: [Command] = [
            .click(x: 100, y: 100, button: .left, count: 1), .double(x: 100, y: 100),
            .scroll(x: 100, y: 100, dx: 0, dy: 3), .drag(x1: 900, y1: 100, x2: 100, y2: 100), .holdMouse(button: .left),
        ]
        for line in lines {
            let (e, poster) = executor(front: Self.notes)
            #expect(e.execute(line, mapping: m, confirmed: true).error == Fence.refusal, "\(line)")
            #expect(poster.log.isEmpty, "\(line)")
        }
        for line in [Command.type(text: "hello"), .press(keys: ["return"]), .hold(key: "shift")] {
            let (e, poster) = executor(front: Self.bank)
            #expect(e.execute(line, mapping: m, confirmed: true).error == Fence.refusal, "\(line)")
            #expect(poster.log.isEmpty, "\(line)")
        }
    }

    @Test func theFenceOnlyCoversItsOwnApps() {
        let (e, _) = executor(front: Self.notes)
        #expect(!e.fenced(.click(x: 900, y: 100, button: .left, count: 1), mapping: m))
        #expect(!e.fenced(.type(text: "hello"), mapping: m) && !e.fenced(.wait(ms: 5), mapping: m))
        // Letting go of a key always goes through.
        let (f, _) = executor(front: Self.bank)
        #expect(!f.fenced(.release(key: "all"), mapping: m))
    }

    @Test func openingAFencedAppIsRefusedInEveryMode() {
        for mode in [InputMode.dryRun, .background, .drive] {
            let (e, _) = executor(front: Self.notes, mode: mode)
            var opened = 0
            e.performOpen = { _, _ in opened += 1; return nil }
            e.runningPID = { _ in nil }
            e.resolveOpen = { .app(path: "/Applications/\($0).app") }
            e.bundleAt = { $0.hasSuffix("/Bank.app") ? "example.bank" : "com.apple.Notes" }
            #expect(e.open("Bank").error == Fence.refusal)
            #expect(opened == 0)
            e.fence = Fence(["example.bank"])
            #expect(e.open("Bank").error == Fence.refusal && opened == 0)
            #expect(e.open("Notes").error == nil)
        }
    }
}
