import SwiftUI

@main
struct FieldNotesApp: App {
    @State private var journal: Journal

    init() {
        let arguments = ProcessInfo.processInfo.arguments
        #if DEBUG
        if arguments.contains("--ui-test"), let defaults = UserDefaults(suiteName: "field-notes-ui-test") {
            if arguments.contains("--reset-data") {
                defaults.removePersistentDomain(forName: "field-notes-ui-test")
            }
            _journal = State(initialValue: Journal(defaults: defaults))
            return
        }
        #endif
        _journal = State(initialValue: Journal())
    }

    var body: some Scene {
        WindowGroup {
            HomeView(journal: journal)
                .tint(Color(red: 0.08, green: 0.38, blue: 0.27))
        }
    }
}

// Debug-only cues synchronize the host's Simulator capture with the app's visible states.
enum DemoCue {
    static func write(_ name: String) {
        #if DEBUG
        guard ProcessInfo.processInfo.arguments.contains("--record-demo") else { return }
        let directory = URL.documentsDirectory.appending(path: "ci-demo", directoryHint: .isDirectory)
        do {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try Data().write(to: directory.appending(path: name), options: .atomic)
        } catch {
            NSLog("Could not write capture cue %@: %@", name, error.localizedDescription)
        }
        #endif
    }
}
