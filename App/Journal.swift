import Foundation
import Observation

struct Note: Codable, Identifiable, Equatable {
    let id: UUID
    let text: String
}

@Observable
final class Journal {
    private struct Snapshot: Codable {
        var count = 0
        var notes: [Note] = [
            "Maple by the trail", "Morning clouds", "Creek crossing", "Moss on stone",
            "Shaded clearing", "Pine needles", "Sparrow sighting", "South ridge",
            "Pebbles by the bank", "Rain on the path", "Fern patch", "Old trail post",
            "Evening light", "Trailhead marker"
        ].map { Note(id: UUID(), text: $0) }
    }

    static let storageKey = "journal.snapshot.v1"
    private let defaults: UserDefaults
    private var snapshot: Snapshot

    var count: Int { snapshot.count }
    var notes: [Note] { snapshot.notes }

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        snapshot = defaults.data(forKey: Self.storageKey)
            .flatMap { try? JSONDecoder().decode(Snapshot.self, from: $0) } ?? Snapshot()
    }

    func increase() {
        snapshot.count += 1
        persist()
    }

    func decrease() {
        snapshot.count -= 1
        persist()
    }

    func reset() {
        snapshot.count = 0
        persist()
    }

    @discardableResult
    func save(_ text: String) -> Bool {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return false }
        snapshot.notes.insert(Note(id: UUID(), text: trimmed), at: 0)
        persist()
        return true
    }

    func delete(_ note: Note) {
        snapshot.notes.removeAll { $0.id == note.id }
        persist()
    }

    private func persist() {
        if let data = try? JSONEncoder().encode(snapshot) {
            defaults.set(data, forKey: Self.storageKey)
        }
    }
}
