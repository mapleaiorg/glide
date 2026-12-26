import SwiftUI

/// A continuous scalloped maple seed. All coordinates are in the 60 pt
/// design space, including the negative space under the curved dart.
struct MapleSignal: View {
    var active = false
    @Environment(\.accessibilityReduceMotion) private var reduced

    private static let petal = Path { p in
        func curve(_ a: CGFloat, _ b: CGFloat, _ c: CGFloat, _ d: CGFloat, _ x: CGFloat, _ y: CGFloat) {
            p.addCurve(to: CGPoint(x: x, y: y), control1: CGPoint(x: a, y: b), control2: CGPoint(x: c, y: d))
        }
        p.move(to: CGPoint(x: 18, y: 11))
        curve(22, -1, 38, -1, 42, 11)
        curve(53, 9, 61, 20, 54, 30)
        curve(63, 41, 53, 53, 41, 50)
        curve(36, 49, 34, 56, 29, 57)
        curve(25, 58, 24, 54, 25, 51)
        curve(10, 56, -1, 43, 6, 32)
        curve(-1, 24, 4, 10, 18, 11)
        p.closeSubpath()
    }

    private static let dart = Path { p in
        p.move(to: CGPoint(x: 20, y: 24))
        p.addCurve(to: CGPoint(x: 24, y: 20), control1: CGPoint(x: 19, y: 21), control2: CGPoint(x: 21, y: 19))
        p.addLine(to: CGPoint(x: 40, y: 25.6))
        p.addCurve(to: CGPoint(x: 40, y: 32), control1: CGPoint(x: 43.6, y: 26.9), control2: CGPoint(x: 43.4, y: 31))
        p.addCurve(to: CGPoint(x: 32, y: 39), control1: CGPoint(x: 34.5, y: 33.8), control2: CGPoint(x: 33.8, y: 34))
        p.addCurve(to: CGPoint(x: 25.5, y: 39), control1: CGPoint(x: 30.9, y: 42.4), control2: CGPoint(x: 26.8, y: 42.5))
        p.closeSubpath()
    }

    private static let fold = Path { p in
        p.move(to: CGPoint(x: 22.3, y: 22.5))
        p.addLine(to: CGPoint(x: 33.3, y: 33.9))
        p.addQuadCurve(to: CGPoint(x: 32.1, y: 36), control: CGPoint(x: 32.6, y: 34.9))
        p.closeSubpath()
    }

    static func glass(_ phase: Double) -> some View {
        let shell = Self.petal
        let dart = Self.dart
        return ZStack {
            shell.fill(LinearGradient(colors: [.init(nsColor: NSColor(hex: 0xffcc84)),
                                               .init(nsColor: NSColor(hex: 0xff6961)),
                                               .init(nsColor: NSColor(hex: 0xc01159))],
                                      startPoint: .topLeading, endPoint: .bottomTrailing))
            shell.fill(RadialGradient(colors: [Color(nsColor: NSColor(hex: 0xff3751)), .clear],
                                      center: .init(x: 0.48, y: 0.64), startRadius: 4, endRadius: 24))
            shell.fill(RadialGradient(colors: [.white.opacity(0.65), .clear],
                                      center: .init(x: 0.32 + 0.13 * phase, y: 0.21),
                                      startRadius: 0, endRadius: 19))
            shell.stroke(.white.opacity(0.75), lineWidth: 5).blur(radius: 3).mask(shell)
            shell.stroke(LinearGradient(colors: [.white.opacity(0.96), .white.opacity(0.42), .white.opacity(0.9)],
                                        startPoint: .top, endPoint: .bottom), lineWidth: 1.1)
            dart.fill(LinearGradient(colors: [.init(nsColor: NSColor(hex: 0x43204b)),
                                              .init(nsColor: NSColor(hex: 0x961840))],
                                     startPoint: .topLeading, endPoint: .bottom))
                .shadow(color: .white.opacity(0.55), radius: 0.9, y: 1)
            Self.fold.fill(.white.opacity(0.31))
        }
        .frame(width: 60, height: 60)
        .shadow(color: Color(nsColor: NSColor(hex: 0xc21b51)).opacity(0.23 + phase * 0.1), radius: 3, y: 2)
    }

    /// The running Dock tile and the floating control share one vector drawing.
    @MainActor static func dockIcon() -> NSImage? {
        let renderer = ImageRenderer(content: ZStack {
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(LinearGradient(colors: [.white, Color(nsColor: NSColor(hex: 0xffe6da))],
                                     startPoint: .topLeading, endPoint: .bottomTrailing))
                .frame(width: 67, height: 67)
                .shadow(color: .black.opacity(0.2), radius: 2, y: 2)
            glass(0).scaleEffect(0.93)
        }.frame(width: 80, height: 80))
        renderer.scale = 12.8
        return renderer.nsImage
    }

    var body: some View {
        TimelineView(.animation(minimumInterval: 1/24, paused: reduced || !active)) { time in
            let phase = active && !reduced ? sin(time.date.timeIntervalSinceReferenceDate * 3.4) : 0
            Self.glass(phase)
        }
        .frame(width: 60, height: 60)
        .accessibilityHidden(true)
    }
}
