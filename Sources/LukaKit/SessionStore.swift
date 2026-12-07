import Foundation
import LukaCore

/// Sessions live as one JSON file each in Application Support/Luka/Sessions.
@MainActor
@Observable
public final class SessionStore {
    public struct Summary: Identifiable, Equatable {
        public let id: UUID
        public var title: String
        public let createdAt: Date
        public var updatedAt: Date
        public var preview: String
        public var tags: [String]
    }

    public private(set) var summaries: [Summary] = []
    @ObservationIgnored private var cache: [UUID: Transcript] = [:]
    @ObservationIgnored private var savedRevision: [UUID: Int] = [:]
    /// Deleted sessions stay out for good, even if a closing view asks to save them afterwards.
    @ObservationIgnored private var deleted: Set<UUID> = []
    @ObservationIgnored private let directory: URL
    /// Encoding and writing happen here, in order, off the main thread. One queue for every store,
    /// so a store opened afterwards reads what an earlier one wrote.
    private static let disk = DispatchQueue(label: "luka.sessions.disk", qos: .utility)
    private var disk: DispatchQueue { Self.disk }

    /// `base` holds the Luka folder; Application Support by default. `--sessions-dir` overrides both.
    public init(base: URL? = nil) {
        let base = base ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        let args = ProcessInfo.processInfo.arguments
        if let i = args.firstIndex(of: "--sessions-dir"), args.indices.contains(i + 1) {
            directory = URL(fileURLWithPath: args[i + 1], isDirectory: true)
        } else {
            directory = base.appendingPathComponent("Luka/Sessions", isDirectory: true)
        }
        try? FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        // The list fills in a moment after launch: reading every session shouldn't hold the app up.
        let directory = directory
        Task.detached(priority: .userInitiated) { [weak self] in
            let decoder = JSONDecoder()
            let files = (try? FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)) ?? []
            var loaded: [Summary] = []
            for file in files where file.pathExtension == "json" {
                guard let data = try? Data(contentsOf: file),
                      let snapshot = try? decoder.decode(TranscriptSnapshot.self, from: data) else { continue }
                loaded.append(Self.summary(of: snapshot))
            }
            await self?.adopt(loaded)
        }
    }

    /// Sessions read at launch join whatever was saved or deleted meanwhile.
    private func adopt(_ loaded: [Summary]) {
        let known = Set(summaries.map(\.id))
        summaries += loaded.filter { !known.contains($0.id) && !deleted.contains($0.id) }
        summaries.sort { $0.createdAt > $1.createdAt }
    }

    public func transcript(_ id: UUID) -> Transcript? {
        if let cached = cache[id] { return cached }
        // A write still on its way must land before the file is read.
        disk.sync {}
        guard let data = try? Data(contentsOf: url(id)),
              let snapshot = try? JSONDecoder().decode(TranscriptSnapshot.self, from: data) else { return nil }
        let transcript = Transcript(snapshot: snapshot)
        cache[id] = transcript
        savedRevision[id] = transcript.revision
        return transcript
    }

    public func track(_ transcript: Transcript) {
        guard !deleted.contains(transcript.id) else { return }
        cache[transcript.id] = transcript
    }

    /// Whether the session has been written. The list fills in after launch, so a file on disk counts too.
    public func isSaved(_ id: UUID) -> Bool {
        guard !deleted.contains(id) else { return false }
        return summaries.contains { $0.id == id } || FileManager.default.fileExists(atPath: url(id).path)
    }

    /// Writes the session if it changed. A session with nothing said is written only when the
    /// reader has prepared it, by writing its background.
    public func save(_ transcript: Transcript) {
        guard !deleted.contains(transcript.id) else { return }
        cache[transcript.id] = transcript
        let prepared = SessionBackground.isWritten(transcript.background) || !transcript.documents.isEmpty
        // One already written is written again, so a background that was cleared doesn't come back.
        let written = isSaved(transcript.id)
        guard !transcript.lines.isEmpty || prepared || written, savedRevision[transcript.id] != transcript.revision else { return }
        let snapshot = transcript.snapshot
        let file = url(transcript.id)
        disk.async {
            guard let data = try? JSONEncoder().encode(snapshot) else { return }
            try? data.write(to: file, options: .atomic)
        }
        savedRevision[transcript.id] = transcript.revision
        let summary = Self.summary(of: snapshot)
        if let i = summaries.firstIndex(where: { $0.id == transcript.id }) {
            summaries[i] = summary
        } else {
            summaries.insert(summary, at: 0)
            summaries.sort { $0.createdAt > $1.createdAt }
        }
    }

    /// Writes every open session that changed: a typed question or a refreshed summary can land
    /// in a session that isn't the live one.
    public func saveDirty() {
        for t in Array(cache.values) where savedRevision[t.id] != t.revision { save(t) }
    }

    /// Waits for writes on their way: before quitting.
    public func flush() {
        disk.sync {}
    }

    public func delete(_ id: UUID) {
        deleted.insert(id)
        let file = url(id)
        // After any write queued for it, so the file doesn't come back.
        disk.async { try? FileManager.default.removeItem(at: file) }
        cache[id] = nil
        savedRevision[id] = nil
        summaries.removeAll { $0.id == id }
    }

    private func url(_ id: UUID) -> URL {
        directory.appendingPathComponent("\(id.uuidString).json")
    }

    private nonisolated static func summary(of s: TranscriptSnapshot) -> Summary {
        // A session prepared ahead has nothing said yet: its background stands in.
        let first = s.lines.first.map { $0.expectsTranslation && !$0.translatedText.isEmpty ? $0.translatedText : $0.original }
            ?? s.background?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        return Summary(id: s.id, title: s.title, createdAt: s.createdAt, updatedAt: s.updatedAt,
                       preview: String(first.prefix(120)), tags: s.tags ?? [])
    }
}
