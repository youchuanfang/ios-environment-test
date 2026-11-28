import SwiftUI

struct HomeView: View {
    let journal: Journal
    @State private var showingNotes = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 22) {
                    counter
                    Button {
                        showingNotes = true
                    } label: {
                        Label("Open notes", systemImage: "square.and.pencil")
                            .frame(maxWidth: .infinity, minHeight: 34)
                    }
                    .buttonStyle(.borderedProminent)
                    .accessibilityIdentifier("home.openNotes")
                }
                .padding(20)
            }
            .background(Color(uiColor: .systemGroupedBackground))
            .navigationTitle("Field Notes")
            .navigationDestination(isPresented: $showingNotes) {
                NotesView(journal: journal)
            }
            .onChange(of: showingNotes) { wasShowing, isShowing in
                if wasShowing && !isShowing { DemoCue.write("returned") }
            }
            .onAppear { DemoCue.write("ready") }
        }
    }

    private var counter: some View {
        VStack(alignment: .leading, spacing: 20) {
            Label("Observation counter", systemImage: "binoculars")
                .font(.headline)
            Text(String(journal.count))
                .font(.system(size: 76, weight: .semibold, design: .rounded))
                .monospacedDigit()
                .contentTransition(.numericText())
                .accessibilityIdentifier("home.count")
            HStack(spacing: 10) {
                Button("Decrease", systemImage: "minus") {
                    withAnimation(.easeInOut(duration: 0.25)) { journal.decrease() }
                }
                .accessibilityIdentifier("home.decrease")
                Button("Increase", systemImage: "plus") {
                    withAnimation(.easeInOut(duration: 0.25)) { journal.increase() }
                }
                .accessibilityIdentifier("home.increase")
            }
            .buttonStyle(.bordered)
            .controlSize(.large)
            Button("Reset", systemImage: "arrow.counterclockwise") {
                withAnimation(.easeInOut(duration: 0.25)) { journal.reset() }
            }
            .accessibilityIdentifier("home.reset")
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(22)
        .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 22))
    }
}
