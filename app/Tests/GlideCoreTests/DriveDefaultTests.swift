import Testing
@testable import GlideCore

/// Dry-run is the default until the user picks a mode; a picked mode is kept.

@Test func aPickedModeIsKept() {
    for m in InputMode.allCases {
        #expect(DriveDefault.startMode(stored: m.rawValue, chosen: true) == m)
    }
    // A Background user from before the flag: the saved mode counts as picked.
    let chosen = DriveDefault.chosen(flag: nil, storedMode: "background")
    #expect(chosen)
    #expect(DriveDefault.startMode(stored: "background", chosen: chosen) == .background)
}

@Test func neverPickedStartsInDryRun() {
    #expect(!DriveDefault.chosen(flag: nil, storedMode: nil))
    #expect(!DriveDefault.chosen(flag: nil, storedMode: "nonsense"))
    #expect(DriveDefault.startMode(stored: nil, chosen: false) == .dryRun)
    #expect(DriveDefault.startMode(stored: "nonsense", chosen: true) == .dryRun)
    // The saved flag wins over a mode saved by code: only the user's pick starts Drive or Background.
    #expect(!DriveDefault.chosen(flag: false, storedMode: "background"))
    #expect(DriveDefault.startMode(stored: "background", chosen: false) == .dryRun)
    #expect(DriveDefault.startMode(stored: "drive", chosen: false) == .dryRun)
}

@Test func theDriveStepIsOfferedOnceAndNeverToSomeoneWhoAllowedOrPicked() {
    #expect(DriveDefault.offersStep(chosen: false, driveConsent: false, shown: false))
    #expect(!DriveDefault.offersStep(chosen: false, driveConsent: false, shown: true))
    #expect(!DriveDefault.offersStep(chosen: false, driveConsent: true, shown: false))
    #expect(!DriveDefault.offersStep(chosen: true, driveConsent: false, shown: false))
}

@Test func theStepReadsInOneLook() {
    #expect(DriveDefault.lines.count <= 4)
    for line in DriveDefault.lines + [DriveDefault.title, DriveDefault.switchHint] {
        #expect(line.count <= 70, "\(line)")
    }
    let all = DriveDefault.lines.joined(separator: " ")
    for words in ["real mouse and keyboard", "Stop", "Esc twice to stop", "touch the mouse or keyboard to pause"] {
        #expect(all.contains(words), "\(words)")
    }
}
