import CoreGraphics
import Testing
@testable import GlideClient

@Suite struct CompanionLayoutTests {
    @MainActor @Test func restingPointerIsOptionalAndHiddenPointerStaysHiddenDuringWork() {
        let m = BuddyModel()
        m.followPointer = false
        #expect(!m.drawsPointer)
        m.set(state: .paused)
        #expect(!m.drawsPointer)
        m.set(state: .working)
        #expect(m.drawsPointer)
        m.pointerEnabled = false
        #expect(!m.drawsPointer && m.visible)
        m.followPointer = true
        #expect(!m.drawsPointer)
        m.pointerEnabled = true
        m.set(state: .idle)
        #expect(m.drawsPointer)
    }

    @Test func measuredPillStaysReachableAtEveryEdge() {
        let area = CGRect(x: 26, y: 39, width: 1240, height: 680)
        for x in [-70, 0, 610, 1240, 1310] {
            for y in [-40, 0, 80, 678, 768] {
                let anchor = CGPoint(x: x, y: y)
                for width in [150, 340, 465] {
                    let size = CGSize(width: width, height: 36)
                    let c = PillPlacement.center(body: anchor, size: size,
                                                 visible: area.insetBy(dx: -PillPlacement.margin, dy: -PillPlacement.margin))
                    let frame = CGRect(x: c.x - size.width / 2, y: c.y - size.height / 2, width: size.width, height: size.height)
                    #expect(area.contains(frame))
                    #expect(!frame.contains(anchor))
                    if y >= 678 { #expect(frame.maxY < anchor.y) }
                }
            }
        }
    }

    @Test func onlyOneDisplayOwnsAControlAcrossSeamsAndGaps() {
        let left = CGRect(x: -1440, y: -128, width: 1440, height: 900)
        let right = CGRect(x: 0, y: 0, width: 1024, height: 768)
        let displays = [left, right].map { PillPlacement.Screen(bounds: $0, visible: $0) }
        func owner(_ x: CGFloat, _ y: CGFloat) -> CGRect? {
            PillPlacement.owner(tip: CGPoint(x: x, y: y), screens: displays).map { displays[$0].bounds }
        }
        #expect(owner(-1, 412) == left)
        #expect(owner(0, 0) == right)
        #expect(owner(8, -82) == left)
        #expect(owner(1040, 770) == right)
    }

    @MainActor @Test func pointerCanReachButtonsAndStoppedFeedbackClears() {
        let m = BuddyModel()
        m.onSteer = {}
        let start = m.pose.tip
        for state in [BuddyState.listening, .thinking, .waiting, .working] {
            m.set(state: state)
            m.advance(pointer: CGPoint(x: start.x + 120, y: start.y + 40))
            #expect(m.pose.tip == start)
        }
        m.set(state: .paused, text: "Stopped")
        m.advance(pointer: .zero, now: BuddyModel.now + 5)
        #expect(m.state == .idle && m.followsAtRest)
        m.set(state: .paused)
        m.advance(pointer: .zero, now: BuddyModel.now + 10)
        #expect(m.state == .paused)
    }
}
