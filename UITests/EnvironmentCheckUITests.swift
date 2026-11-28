import XCTest

final class EnvironmentCheckUITests: XCTestCase {
    override func setUp() {
        continueAfterFailure = false
    }

    func testRecordedInteraction() {
        let app = launch(reset: true)
        XCTContext.runActivity(named: "CAPTURE_HOME_READY") { _ in
            assertCount("0", in: app)
        }
        hold(6)

        app.buttons["home.increase"].tap()
        assertCount("1", in: app)
        hold(3)
        app.buttons["home.increase"].tap()
        assertCount("2", in: app)
        hold(2)
        app.buttons["home.decrease"].tap()
        assertCount("1", in: app)
        hold(3)

        openNotes(in: app)
        hold(4)
        let note = "A fern beside the trail"
        enter(note, in: app)
        hold(4)
        app.buttons["notes.save"].tap()
        XCTContext.runActivity(named: "CAPTURE_NOTE_SAVED") { _ in
            XCTAssertTrue(app.staticTexts[note].waitForExistence(timeout: 5))
        }
        hold(5)

        app.swipeUp(velocity: .fast)
        let lastVisibleNote = app.staticTexts["Trailhead marker"]
        if !lastVisibleNote.isHittable {
            app.swipeUp(velocity: .fast)
        }
        XCTAssertTrue(lastVisibleNote.isHittable)
        hold(4)

        app.navigationBars["Notes"].buttons.firstMatch.tap()
        XCTContext.runActivity(named: "CAPTURE_HOME_RETURNED") { _ in
            assertCount("1", in: app)
        }
        hold(6)
    }

    func testPersistenceResetAndSwipeDelete() {
        let note = "Temporary trail note"
        let app = launch(reset: true)
        app.buttons["home.increase"].tap()
        openNotes(in: app)
        enter(note, in: app)
        app.buttons["notes.save"].tap()
        XCTAssertTrue(app.staticTexts[note].waitForExistence(timeout: 5))

        app.terminate()
        app.launchArguments = ["--ui-test"]
        app.launch()
        assertCount("1", in: app)
        openNotes(in: app)
        let row = app.cells.containing(.staticText, identifier: note).firstMatch
        XCTAssertTrue(row.waitForExistence(timeout: 5))
        row.swipeLeft()
        let delete = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@", "notes.delete", "Delete")).firstMatch
        XCTAssertTrue(delete.waitForExistence(timeout: 5))
        delete.tap()
        XCTAssertFalse(app.staticTexts[note].exists)

        app.navigationBars["Notes"].buttons.firstMatch.tap()
        app.buttons["home.reset"].tap()
        assertCount("0", in: app)
        app.terminate()
        app.launch()
        assertCount("0", in: app)
        openNotes(in: app)
        XCTAssertFalse(app.staticTexts[note].exists)
        XCTAssertTrue(app.staticTexts["Maple by the trail"].exists)
    }

    private func launch(reset: Bool) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["--ui-test"]
        if reset { app.launchArguments.append("--reset-data") }
        app.launch()
        return app
    }

    private func assertCount(_ value: String, in app: XCUIApplication, file: StaticString = #filePath, line: UInt = #line) {
        let counter = app.staticTexts["home.count"]
        XCTAssertTrue(counter.waitForExistence(timeout: 8), file: file, line: line)
        XCTAssertEqual(counter.label, value, file: file, line: line)
    }

    private func openNotes(in app: XCUIApplication) {
        app.buttons["home.openNotes"].tap()
        XCTAssertTrue(app.navigationBars["Notes"].waitForExistence(timeout: 5))
    }

    private func enter(_ text: String, in app: XCUIApplication) {
        let field = app.textFields["notes.input"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText(text)
    }

    private func hold(_ seconds: TimeInterval) {
        Thread.sleep(forTimeInterval: seconds)
    }
}
