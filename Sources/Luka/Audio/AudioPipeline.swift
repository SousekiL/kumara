import Foundation
import LukaCore
import LukaKit

enum AudioSource: String, CaseIterable, Codable, Sendable {
    case system, microphone, both
}

<<<<<<< HEAD
/// Which capture a chunk came from. Mixed unless Me / Them keeps the two apart.
enum CaptureChannel: Sendable {
    case mixed, system, microphone
}

/// Owns the capture devices, mixes them when both are on (or keeps them apart for Me / Them),
/// and hands out 100 ms s16le chunks.
=======
/// Owns the capture devices and hands their samples to the mixer, which mixes them when both
/// are on and hands out 100 ms s16le chunks.
>>>>>>> upstream/main
final class AudioPipeline: @unchecked Sendable {
    private let lock = NSLock()
<<<<<<< HEAD
    private var system: [Int16] = []
    private var mic: [Int16] = []
    private var source: AudioSource = .system
    /// With both sources on, hand out each one on its own instead of mixing.
    private var separate = false
=======
    private let mixer = AudioMixer()
>>>>>>> upstream/main
    private var systemCapture: SystemAudioCapture?
    private var micCapture: MicrophoneCapture?
    private var feed: FileFeed?

    /// Called on a capture thread.
<<<<<<< HEAD
    var onChunk: @Sendable (Data, Float, CaptureChannel) -> Void = { _, _, _ in }
=======
    var onChunk: @Sendable (Data, Float) -> Void {
        get { mixer.onChunk }
        set { mixer.onChunk = newValue }
    }
>>>>>>> upstream/main

    var isRunning: Bool { lock.withLock { systemCapture != nil || micCapture != nil || feed != nil } }

    func start(_ source: AudioSource, microphone: String?, feedFile: URL?, separate: Bool = false) async throws {
        stop()
<<<<<<< HEAD
        lock.withLock {
            self.source = source
            self.separate = separate && source == .both
            system.removeAll()
            mic.removeAll()
            startedAt = .now
            heardSound = false
        }
=======
        mixer.reset(mixing: source == .both)
>>>>>>> upstream/main
        AudioLog.write("capture start: \(source.rawValue)")
        if let feedFile {
            let feed = try FileFeed(url: feedFile) { [mixer] in mixer.push($0, fromMic: false) }
            lock.withLock { self.feed = feed }
            feed.start()
            return
        }
        if source != .system {
            guard await MicrophoneCapture.requestAccess() else { throw CaptureError.microphoneDenied }
            let capture = MicrophoneCapture(deviceUID: microphone) { [mixer] in mixer.push($0, fromMic: true) }
            try capture.start()
            lock.withLock { micCapture = capture }
        }
        if source != .microphone {
            let capture = SystemAudioCapture { [mixer] in mixer.push($0, fromMic: false) }
            do {
                try capture.start()
            } catch {
                stop()
                throw error
            }
            lock.withLock { systemCapture = capture }
        }
    }

    func stop() {
        let (s, m, f) = lock.withLock { () -> (SystemAudioCapture?, MicrophoneCapture?, FileFeed?) in
            defer { systemCapture = nil; micCapture = nil; feed = nil }
            return (systemCapture, micCapture, feed)
        }
        s?.stop()
        m?.stop()
        f?.stop()
    }

<<<<<<< HEAD
    private func push(_ samples: [Int16], fromMic: Bool) {
        var out: [[Int16]] = []
        var channel = CaptureChannel.mixed
        lock.withLock {
            if separate {
                channel = fromMic ? .microphone : .system
                if fromMic {
                    mic += samples
                    while mic.count >= Self.chunk {
                        out.append(Array(mic.prefix(Self.chunk)))
                        mic.removeFirst(Self.chunk)
                    }
                } else {
                    system += samples
                    while system.count >= Self.chunk {
                        out.append(Array(system.prefix(Self.chunk)))
                        system.removeFirst(Self.chunk)
                    }
                }
            } else if source == .both {
                if fromMic { mic += samples } else { system += samples }
                while true {
                    let ready = min(mic.count, system.count)
                    let stalled = max(mic.count, system.count) >= Self.maxSkew
                    guard ready >= Self.chunk || stalled else { break }
                    let n = Self.chunk
                    var mixed = [Int16](repeating: 0, count: n)
                    for i in 0..<n {
                        let a = i < mic.count ? Int32(mic[i]) : 0
                        let b = i < system.count ? Int32(system[i]) : 0
                        mixed[i] = Int16(clamping: a + b)
                    }
                    mic.removeFirst(min(n, mic.count))
                    system.removeFirst(min(n, system.count))
                    out.append(mixed)
                }
            } else {
                system += samples
                while system.count >= Self.chunk {
                    out.append(Array(system.prefix(Self.chunk)))
                    system.removeFirst(Self.chunk)
                }
            }
        }
        for chunk in out {
            let level = Self.level(chunk)
            if level > 0.2, lock.withLock({ !heardSound }) {
                lock.withLock { heardSound = true }
                AudioLog.write(String(format: "first sound after %.2f s", Date.now.timeIntervalSince(lock.withLock { startedAt })))
            }
            onChunk(Self.encode(chunk), level, channel)
        }
    }

=======
>>>>>>> upstream/main
    static func silence(milliseconds: Int) -> Data {
        AudioMixer.silence(milliseconds: milliseconds)
    }
}

/// Streams a 16 kHz mono s16le file in real time. Used for demos and testing without permissions.
final class FileFeed: @unchecked Sendable {
    private let samples: [Int16]
    private let onSamples: @Sendable ([Int16]) -> Void
    private var timer: DispatchSourceTimer?
    private var offset = 0

    init(url: URL, onSamples: @escaping @Sendable ([Int16]) -> Void) throws {
        var data = try Data(contentsOf: url)
        if url.pathExtension.lowercased() == "wav", data.count > 44 { data = data.dropFirst(44) }
        samples = data.withUnsafeBytes { Array($0.bindMemory(to: Int16.self)) }
        self.onSamples = onSamples
    }

    func start() {
        let timer = DispatchSource.makeTimerSource(queue: .global(qos: .userInitiated))
        timer.schedule(deadline: .now(), repeating: .milliseconds(100))
        timer.setEventHandler { [weak self] in
            guard let self else { return }
            let end = min(self.offset + 1_600, self.samples.count)
            let slice = end > self.offset ? Array(self.samples[self.offset..<end]) : [Int16](repeating: 0, count: 1_600)
            self.offset = end
            self.onSamples(slice)
        }
        timer.resume()
        self.timer = timer
    }

    func stop() {
        timer?.cancel()
        timer = nil
    }
}
