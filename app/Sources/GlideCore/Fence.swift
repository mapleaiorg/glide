import Foundation

/// The fence: apps Glide never captures, reads or acts on. The list is the
/// user's (Settings > Privacy) and starts with the usual password managers.
/// An entry is an app's name or its bundle id. This side keeps fenced windows
/// black, sends none of their text and posts no input to them; the brain gets
/// the same list and refuses the same lines before they are sent here.
///
/// Glide and Glider can never be taken off: an agent that can work its own
/// settings can switch its own approvals off.
public struct Fence: Equatable, Sendable {
    public static let maxApps = 64
    public static let maxName = 128
    /// Kept the same as `DEFAULT_FENCED` in src/glide/fence.py.
    public static let defaults = [
        "1Password", "com.1password.1password", "com.agilebits.onepassword7", "Bitwarden", "com.bitwarden.desktop",
        "Dashlane", "Enpass", "KeePassXC", "org.keepassxc.keepassxc", "Keeper Password Manager", "Keychain Access",
        "com.apple.keychainaccess", "LastPass", "NordPass", "Passwords", "com.apple.Passwords", "Proton Pass",
        "RoboForm", "Strongbox",
    ]
    static let own: Set<String> = ["glide", "glider", "org.mapleai.glide", "ai.maple.glider"]
    /// The error of a command the fence refused.
    public static let refusal = "fenced_app"

    public let apps: [String]
    private let keys: Set<String>

    public init(_ apps: [String] = Fence.defaults) {
        self.apps = Self.clean(apps)
        keys = Set(self.apps.map(Self.key))
    }

    /// The entries that can be used, in order: trimmed, printable, not over
    /// long, no repeats and at most `maxApps`.
    public static func clean(_ apps: [String]) -> [String] {
        var out: [String] = []
        for app in apps {
            let name = app.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !name.isEmpty, name.unicodeScalars.count <= maxName, name.unicodeScalars.allSatisfy(isPrintable),
                  !out.contains(name) else { continue }
            out.append(name)
            if out.count == maxApps { break }
        }
        return out
    }

    static func isPrintable(_ c: Unicode.Scalar) -> Bool {
        switch c.properties.generalCategory {
        case .control, .format, .surrogate, .privateUse, .unassigned, .lineSeparator, .paragraphSeparator: return false
        case .spaceSeparator: return c == " "
        default: return true
        }
    }

    /// An app's name the way the fence compares it: "/Applications/1Password
    /// 7.app" and "1password" are the same app.
    static func key(_ app: String) -> String {
        var name = String(String.UnicodeScalarView(app.unicodeScalars.filter(isPrintable)))
            .split(separator: " ").joined(separator: " ").lowercased()
        while name.hasSuffix("/") { name.removeLast() }
        if let slash = name.lastIndex(of: "/") { name = String(name[name.index(after: slash)...]) }
        if name.hasSuffix(".app") { name.removeLast(4) }
        var words = name.split(separator: " ")
        while words.count > 1, isVersion(words[words.count - 1]) { words.removeLast() }
        return words.joined(separator: " ")
    }

    /// "7", "v8" or "1.2.3".
    static func isVersion(_ word: Substring) -> Bool {
        let digits = word.first == "v" ? word.dropFirst() : word
        return digits.split(separator: ".", omittingEmptySubsequences: false)
            .allSatisfy { !$0.isEmpty && $0.allSatisfy(\.isNumber) }
    }

    /// Whether an app with this bundle id or name is behind the fence.
    public func blocks(bundleID: String?, name: String?) -> Bool {
        [bundleID, name].contains { app in
            guard let app, !app.isEmpty else { return false }
            let k = Self.key(app)
            return Self.own.contains(k) || keys.contains(k)
        }
    }
}
