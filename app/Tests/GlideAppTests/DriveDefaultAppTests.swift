import Foundation
import Testing
@testable import GlideApp
@testable import GlideCore

/// Dry-run is the default: a picked mode is kept, a user who never picked one
/// gets the one-time step, and only "Use Drive" or a pick starts Drive. Input
/// Monitoring is a seam here: no system prompt.
@MainActor
@Suite(.serialized) struct DriveDefaultAppTests {
    func store(_ suite: String, _ values: [String: Any] = [:]) -> UserDefaults {
        let d = UserDefaults(suiteName: suite)!
        d.removePersistentDomain(forName: suite)
        for (k, v) in values { d.set(v, forKey: k) }
        return d
    }

    func state(_ d: UserDefaults) -> (AppState, () -> Int) {
        let s = AppState(store: d)
        var asked = 0
        s.requestInputMonitoring = { asked += 1 }
        return (s, { asked })
    }

    @Test func aNewInstallStartsInDryRunAndGetsTheStep() {
        let (s, asked) = state(store("org.mapleai.glide.drive-default.new"))
        #expect(s.mode == .dryRun)
        #expect(!s.driveConsent && !s.modeChosen)
        #expect(s.offersDriveStep)
        #expect(asked() == 0)
    }

    @Test func useDriveAllowsDriveAsksForInputMonitoringAndSticks() {
        let d = store("org.mapleai.glide.drive-default.use")
        let (s, asked) = state(d)
        s.answerDriveStep(useDrive: true)
        #expect(s.driveConsent && s.mode == .drive && s.modeChosen)
        #expect(asked() == 1)
        #expect(!s.offersDriveStep)
        let (again, _) = state(d)
        #expect(again.mode == .drive && again.driveConsent && !again.offersDriveStep)
    }

    @Test func useBackgroundGivesNoConsentAndSticks() {
        let d = store("org.mapleai.glide.drive-default.bg")
        let (s, asked) = state(d)
        s.answerDriveStep(useDrive: false)
        #expect(!s.driveConsent && s.mode == .background && s.modeChosen)
        #expect(asked() == 0)
        let (again, _) = state(d)
        #expect(again.mode == .background && !again.driveConsent && !again.offersDriveStep)
    }

    @Test func closingTheStepKeepsDryRunAndDoesNotAskAgain() {
        let d = store("org.mapleai.glide.drive-default.closed")
        let (s, asked) = state(d)
        #expect(s.driveStepClosed())
        #expect(!s.driveConsent && s.mode == .dryRun && !s.modeChosen)
        #expect(!s.driveStepClosed())  // a second close, or a close after an answer, does nothing
        #expect(asked() == 0)
        let (again, _) = state(d)
        #expect(!again.offersDriveStep && again.mode == .dryRun)
    }

    @Test func anExistingBackgroundPickIsKept() {
        // Before the chosen flag the mode was saved only when the user changed it.
        let d = store("org.mapleai.glide.drive-default.legacy-bg", ["mode": "background", "driveConsent": true, "onboarded": true])
        let (s, _) = state(d)
        #expect(s.modeChosen && s.mode == .background && !s.offersDriveStep)
    }

    @Test func consentAloneNeverStartsDrive() {
        let d = store("org.mapleai.glide.drive-default.legacy-consent", ["driveConsent": true, "onboarded": true])
        let (s, _) = state(d)
        #expect(!s.modeChosen && s.mode == .dryRun && !s.offersDriveStep)
    }

    @Test func anExistingNeverPickedUserWithoutConsentGetsTheStepOnce() {
        let d = store("org.mapleai.glide.drive-default.legacy-none", ["onboarded": true])
        let (s, _) = state(d)
        #expect(s.mode == .dryRun && s.offersDriveStep)
        s.driveStepClosed()
        let (again, _) = state(d)
        #expect(!again.offersDriveStep)
    }

    @Test func turningDriveConsentOffIsNotAPickAndEndsTheStep() {
        let d = store("org.mapleai.glide.drive-default.consent-off", ["driveConsent": true])
        let (s, _) = state(d)
        s.modePick.wrappedValue = .drive
        #expect(s.mode == .drive)
        s.driveConsent = false
        #expect(s.mode == .dryRun && !s.offersDriveStep)
        // Allowing Drive again never switches to it: that takes a pick, now and at the next start.
        s.driveConsent = true
        #expect(s.mode == .dryRun)
        let (again, _) = state(d)
        #expect(again.mode == .dryRun)
    }

    @Test func allowingDriveInSettingsKeepsAPickedMode() {
        let d = store("org.mapleai.glide.drive-default.allow-picked", ["mode": "guide"])
        let (s, _) = state(d)
        s.driveConsent = true
        #expect(s.mode == .guide && s.modeChosen)
    }

    @Test func theStepConnectsOnceAndNeverOverASessionBeingOpened() {
        let (s, _) = state(store("org.mapleai.glide.drive-default.connect"))
        #expect(s.connectsAfterDriveStep)
        s.status = .connecting
        #expect(!s.connectsAfterDriveStep)
    }

    @Test func aPickerChangeIsAPick() {
        let d = store("org.mapleai.glide.drive-default.picker", ["driveConsent": true])
        let (s, _) = state(d)
        s.modePick.wrappedValue = .guide
        #expect(s.modeChosen && s.mode == .guide)
        let (again, _) = state(d)
        #expect(again.mode == .guide)
    }
}
