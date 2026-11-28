import SwiftUI

struct NotesView: View {
    let journal: Journal
    @State private var draft = ""
    @FocusState private var editing: Bool

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 12) {
                TextField("New observation", text: $draft)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .submitLabel(.done)
                    .focused($editing)
                    .onSubmit { editing = false }
                    .accessibilityIdentifier("notes.input")
                Button("Save", action: save)
                    .buttonStyle(.borderedProminent)
                    .disabled(draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    .accessibilityIdentifier("notes.save")
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            List {
                Section("Observations") {
                    ForEach(journal.notes) { note in
                        Text(note.text)
                            .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                                Button(role: .destructive) {
                                    withAnimation { journal.delete(note) }
                                } label: {
                                    Label("Delete", systemImage: "trash")
                                }
                                .accessibilityIdentifier("notes.delete")
                            }
                    }
                }
            }
            .accessibilityIdentifier("notes.list")
        }
        .background(Color(uiColor: .systemGroupedBackground))
        .navigationTitle("Notes")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func save() {
        withAnimation {
            if journal.save(draft) {
                draft = ""
                editing = false
                DemoCue.write("saved")
            }
        }
    }
}
