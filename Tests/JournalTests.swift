import XCTest
@testable import EnvironmentCheck

final class JournalTests: XCTestCase {
    private var defaults: UserDefaults!
    private var suite: String!

    override func setUpWithError() throws {
        suite = "JournalTests.\(UUID().uuidString)"
        defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
    }

    override func tearDown() {
        defaults?.removePersistentDomain(forName: suite)
        defaults = nil
    }

    func testCounterPersistsThroughIncreaseDecreaseAndReset() {
        let journal = Journal(defaults: defaults)
        XCTAssertEqual(journal.count, 0)
        journal.increase()
        journal.increase()
        journal.decrease()
        XCTAssertEqual(Journal(defaults: defaults).count, 1)
        journal.reset()
        XCTAssertEqual(Journal(defaults: defaults).count, 0)
    }

    func testNotesValidateSaveAndDeleteAcrossInstances() throws {
        let journal = Journal(defaults: defaults)
        let originalCount = journal.notes.count
        XCTAssertFalse(journal.save("   \n "))
        XCTAssertTrue(journal.save("  A fictional trail observation  "))
        let reloaded = Journal(defaults: defaults)
        let note = try XCTUnwrap(reloaded.notes.first)
        XCTAssertEqual(note.text, "A fictional trail observation")
        XCTAssertEqual(reloaded.notes.count, originalCount + 1)
        reloaded.delete(note)
        XCTAssertFalse(Journal(defaults: defaults).notes.contains(note))
        XCTAssertEqual(Journal(defaults: defaults).notes.count, originalCount)
    }

    func testInvalidStoredSnapshotRecoversDefaults() {
        defaults.set(Data([0xFF]), forKey: Journal.storageKey)
        let journal = Journal(defaults: defaults)
        XCTAssertEqual(journal.count, 0)
        XCTAssertFalse(journal.notes.isEmpty)
    }
}
