import Foundation

/// Dry-run is the default mode: until the user picks one, Glide shows what it
/// would do and touches nothing. A mode the user picked is kept. Drive uses the
/// real mouse and keyboard, so neither its consent nor the switch to it is ever
/// assumed: allowing Drive in Safety makes it available, picking it starts it.
///
/// The pick can come from a one-time step shown before tasks start
/// (after setup for a new install, at the next start for an install that
/// never picked a mode). "Use Drive" allows and picks Drive and asks for Input
/// Monitoring. "Use Background instead" picks Background. Closing it keeps
/// Dry-run and does not ask again.
public enum DriveDefault {
    /// Saved settings keys.
    public static let chosenKey = "modeChosen"
    public static let stepShownKey = "driveStepShown"

    /// Did the user pick a mode? `flag` is the saved chosen flag (nil on an
    /// install from before it). Before the flag, the mode was saved only when
    /// it changed, so a saved mode counts as picked: a Background user keeps it.
    public static func chosen(flag: Bool?, storedMode: String?) -> Bool {
        flag ?? (storedMode.flatMap(InputMode.init(rawValue:)) != nil)
    }

    /// The mode the app starts in. A picked mode stays; without a pick the app
    /// starts in Dry-run, whatever Drive consent says.
    public static func startMode(stored: String?, chosen: Bool) -> InputMode {
        if chosen, let m = stored.flatMap(InputMode.init(rawValue:)) { return m }
        return .dryRun
    }

    /// Show the one-time Drive step: no mode picked, Drive not allowed, and
    /// the step not shown before. Anyone who already allowed Drive knows where
    /// to pick it and gets no step.
    public static func offersStep(chosen: Bool, driveConsent: Bool, shown: Bool) -> Bool {
        !chosen && !driveConsent && !shown
    }

    /// The step's words: short enough to read in one look.
    public static let title = "Choose how Glide acts"
    public static let lines = [
        "Drive uses your real mouse and keyboard. A pill with Stop stays up.",
        "Press Esc twice to stop it; touch the mouse or keyboard to pause it.",
        "Background works behind your windows and never moves your pointer.",
        "Close this to stay in Dry-run: Glide shows steps and touches nothing.",
    ]
    public static let useDrive = "Use Drive"
    public static let useBackground = "Use Background instead"
    public static let switchHint = "Switch any time in Settings; Drive needs Safety > Allow Drive mode."
}
