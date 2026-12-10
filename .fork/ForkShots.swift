import XCTest

/// Fork-only: drives demo mode and saves screenshots to /tmp/shots, which the
/// Simulator shares with the runner.
@MainActor
final class ForkShots: XCTestCase {
    private var app: XCUIApplication!

    private func launch(_ flag: String) {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["--demo-screenshots", flag]
        app.launch()
    }

    private func shoot(_ name: String) {
        Thread.sleep(forTimeInterval: 2)
        let png = XCUIScreen.main.screenshot().pngRepresentation
        XCTAssertNoThrow(try png.write(to: URL(fileURLWithPath: "/tmp/shots/\(name).png")))
    }

    private func require(_ element: XCUIElement) {
        if !element.waitForExistence(timeout: 60) {
            shoot("failed")
            XCTFail("missing: \(element)\n\(app.debugDescription)")
        }
    }

    func testLoadMore() {
        launch("--shot-resume")
        require(app.staticTexts["Fix the flaky checkout test"].firstMatch)
        shoot("load-more-1-list")
        let more = app.buttons["Load More"]
        for _ in 0..<20 where !(more.exists && more.isHittable) { app.swipeUp() }
        require(more)
        app.swipeUp()
        shoot("load-more-2-button")
        more.tap()
        shoot("load-more-3-after")
    }

    func testSort() {
        launch("--shot-resume")
        let menu = app.buttons["resume.sort"]
        require(menu)
        shoot("sort-1-default")
        menu.tap()
        shoot("sort-2-menu")
        let day = app.buttons["Day"].firstMatch
        require(day)
        day.tap()
        shoot("sort-3-by-day")
    }

    func testPrompt() {
        launch("--shot-new-agent")
        let field = app.descendants(matching: .any)["startAgent.prompt"].firstMatch
        require(field)
        shoot("prompt-1-empty")
        field.tap()
        field.typeText("Fix the flaky checkout test, then open a pull request.")
        shoot("prompt-2-filled")
    }
}
