import Foundation
import Testing
@testable import GlideClient
@testable import GlideCore

/// Voice output is opt-in. With default settings the client asks Live for no
/// voice and makes no speaker or player; a user who turns it on gets both.
/// Voice input (push to talk, Live listening) is untouched either way.
@Suite struct VoiceOutputOptInTests {
    final class Box<T> { var value: T; init(_ v: T) { value = v } }

    /// A session with every kind of voice output on, or the defaults.
    func session(speaking: Bool = false, overlay: OverlayController? = nil) -> (ClientSession, Box<[Envelope]>) {
        var cfg = SessionConfig()
        cfg.mode = .dryRun
        cfg.captureEnabled = false
        cfg.inputTap = false
        if speaking {
            cfg.speakLive = true
            cfg.speech = SpeechSettings(enabled: true, engine: .openai, voice: "nova")
            cfg.speechKey = { "k" }
        }
        let s = ClientSession(config: cfg, overlay: overlay)
        let sent = Box<[Envelope]>([])
        s.connection.sentTap = { sent.value.append($0) }
        return (s, sent)
    }

    func capabilities(_ create: Envelope) -> [String] {
        guard case .object(let o) = create.data, case .array(let caps) = o["capabilities"] else { return [] }
        return caps.compactMap { if case .string(let c) = $0 { return c } else { return nil } }
    }

    @Test func theClientCanPlayAVoiceAndStaysQuietByDefault() {
        #expect(Glide.voiceOutput && Glide.capabilities.contains("voice.out"))
        #expect(!SpeechSettings().enabled && !SessionConfig().speakLive && SessionConfig().speech == nil)
    }

    @MainActor @Test(arguments: [false, true])
    func sessionCreateListsWhatTheClientCanDo(withOverlay: Bool) throws {
        let (s, sent) = session(overlay: withOverlay ? OverlayController() : nil)
        s.opened()
        let create = try #require(sent.value.first { $0.type == EventType.sessionCreate })
        let caps = capabilities(create)
        #expect(caps.contains("live") && caps.contains("voice.out"), "\(caps)")
        #expect(caps.contains("say.stream") == withOverlay, "the say bubble streams with an overlay")
    }

    @MainActor @Test func noSpeakerIsMadeUntilTheUserAsksForOne() {
        let (quiet, _) = session(overlay: OverlayController())
        #expect(quiet.speaker == nil)
        quiet.setSpeech(SpeechSettings(enabled: false, engine: .openai), key: { "k" })
        #expect(quiet.speaker == nil)
        quiet.setSpeech(SpeechSettings(enabled: true), key: { "k" })  // turned on in Settings
        #expect(quiet.speaker is SystemSpeech)
        quiet.setSpeech(nil, key: { "k" })
        #expect(quiet.speaker == nil)
    }

    @MainActor @Test(arguments: [false, true])
    func liveAsksForAVoiceOnlyWhenTheUserTurnedItOn(speaking: Bool) throws {
        let (s, sent) = session(speaking: speaking)
        #expect(s.speakLive == speaking)
        s.opened()
        s.handle(Envelope(type: EventType.sessionCreated, ts: 0,
                          data: ["session": "s_fake", "brain": "glide/0.6", "provider": "fake:demo"]))
        s.startLive(provider: "fake:x")
        let start = try #require(sent.value.first { $0.type == EventType.liveStart })
        let text = try start.encoded()
        #expect(text.contains(speaking ? #""speak":true"# : #""speak":false"#), "\(text)")
    }

    /// Voice input stays: push to talk still streams PCM and ends with input.audio.end.
    @MainActor @Test func pushToTalkStillSendsTheMicrophone() throws {
        let (s, sent) = session()
        s.opened()
        s.beginTalk()
        let before = s.connection.sentFrames
        s.sendAudio(Data(count: 1920), seq: 1)
        s.sendAudio(Data(count: 1920), seq: 2)
        s.endAudio()
        #expect(s.connection.sentFrames == before + 2)
        #expect(sent.value.contains { $0.type == EventType.inputAudioEnd })
    }

    /// A say line with spoken replies off is the bubble and the say event only.
    @MainActor @Test func aSayLineOnlyShowsItsBubbleByDefault() {
        let overlay = OverlayController()
        let (s, _) = session(overlay: overlay)
        var said: [String] = []
        s.events.say = { said.append($0) }
        s.handle(Envelope(type: EventType.say, ts: 0, data: ["text": "The file is saved."]))
        #expect(overlay.model.bubble?.text == "The file is saved.")
        #expect(said == ["The file is saved."])
        #expect(s.speaker == nil)
    }
}
