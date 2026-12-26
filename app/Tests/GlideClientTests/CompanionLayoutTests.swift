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
                let layout = CompanionLayout(anchor: anchor, area: area)
                for width in [150, 340, 465] {
                    let size = CGSize(width: width, height: 36)
                    let frame = CGRect(origin: layout.origin(for: size), size: size)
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
        let displays = [left, right]
        #expect(CompanionLayout.owner(of: CGPoint(x: -1, y: 412), screens: displays) == left)
        #expect(CompanionLayout.owner(of: .zero, screens: displays) == right)
        #expect(CompanionLayout.owner(of: CGPoint(x: 8, y: -82), screens: displays) == left)
        #expect(CompanionLayout.owner(of: CGPoint(x: 1040, y: 770), screens: displays) == right)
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
