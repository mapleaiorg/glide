import CoreAudio
import Foundation

/// Whether another app is playing sound now. While Live listens, a voice in a
/// video or a call can reach the microphone and sound like the user, so the
/// brain asks for a click before it acts on a request heard over it. Only the
/// yes or no leaves this file, never which app it is.
public enum SpeakerWatch {
    /// Nil when macOS cannot say (before 14.2).
    public static func otherAudio(own: pid_t = ProcessInfo.processInfo.processIdentifier) -> Bool? {
        guard #available(macOS 14.2, *) else { return nil }
        guard let processes = objects(AudioObjectID(kAudioObjectSystemObject), kAudioHardwarePropertyProcessObjectList)
        else { return nil }
        return processes.contains { id in
            guard let running = word(id, kAudioProcessPropertyIsRunningOutput), running != 0 else { return false }
            return word(id, kAudioProcessPropertyPID).map { pid_t(bitPattern: $0) } != own
        }
    }

    private static func address(_ selector: AudioObjectPropertySelector) -> AudioObjectPropertyAddress {
        AudioObjectPropertyAddress(mSelector: selector, mScope: kAudioObjectPropertyScopeGlobal,
                                   mElement: kAudioObjectPropertyElementMain)
    }

    private static func objects(_ id: AudioObjectID, _ selector: AudioObjectPropertySelector) -> [AudioObjectID]? {
        var at = address(selector), size: UInt32 = 0
        guard AudioObjectGetPropertyDataSize(id, &at, 0, nil, &size) == noErr else { return nil }
        var out = [AudioObjectID](repeating: 0, count: Int(size) / MemoryLayout<AudioObjectID>.size)
        guard !out.isEmpty else { return [] }
        guard AudioObjectGetPropertyData(id, &at, 0, nil, &size, &out) == noErr else { return nil }
        return Array(out.prefix(Int(size) / MemoryLayout<AudioObjectID>.size))
    }

    /// A 32-bit property (a flag or a pid).
    private static func word(_ id: AudioObjectID, _ selector: AudioObjectPropertySelector) -> UInt32? {
        var at = address(selector), size = UInt32(MemoryLayout<UInt32>.size), out: UInt32 = 0
        return AudioObjectGetPropertyData(id, &at, 0, nil, &size, &out) == noErr ? out : nil
    }
}
