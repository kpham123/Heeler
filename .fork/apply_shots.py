#!/usr/bin/env python3
"""Fork-only: patch a checked-out PR branch so a UI test can screenshot it.

Run from the checkout's root with the test name. Adds launch flags that open
Resume (with made-up conversations) or New Agent over demo mode, plus a UI
test target. Never commit the result to a PR branch.
"""

import shutil
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
test = sys.argv[1]


def replace(path: str, anchor: str, new: str) -> None:
    file = Path(path)
    text = file.read_text()
    assert text.count(anchor) == 1, f"{path}: anchor not found once: {anchor!r}"
    file.write_text(text.replace(anchor, new))


DEMO = "Sources/Heeler/Demo/DemoScreenshotMode.swift"
replace(DEMO, "            .environment(voiceInput)\n",
        "            .environment(voiceInput)\n"
        "            .modifier(ForkShotModifier(hosts: hosts.hosts, console: console))\n")
with open(DEMO, "a") as demo:
    demo.write("""
struct ForkShotModifier: ViewModifier {
    let hosts: [Host]
    let console: ConsoleStore

    func body(content: Content) -> some View {
        let arguments = ProcessInfo.processInfo.arguments
        let resume = arguments.contains("--shot-resume")
        content.fullScreenCover(isPresented: .constant(resume || arguments.contains("--shot-new-agent"))) {
            if resume {
                ResumeConversationView(hosts: hosts, console: console, onOpen: { _ in })
            } else {
                StartAgentView(hosts: hosts, console: console, onStarted: { _ in })
            }
        }
    }
}
""")

if test != "testPrompt":
    STORE = "Packages/HeelerKit/Sources/HeelerDomain/Resume/ResumeConversationStore.swift"
    paged = "var pages = 1" in Path(STORE).read_text()
    flag = 'ProcessInfo.processInfo.arguments.contains("--shot-resume")'
    replace(STORE,
            "        selectedHostConnection = remembered?.id ?? (choices.count == 1 ? choices.first?.id : nil)\n",
            f"        selectedHostConnection = {flag}\n"
            "            ? choices.first?.id\n"
            "            : remembered?.id ?? (choices.count == 1 ? choices.first?.id : nil)\n")
    replace(STORE, "    package var availability: Availability {\n",
            "    package var availability: Availability {\n"
            f"        if {flag} {{ return .reads([.claude, .codex]) }}\n")
    # With paging, Claude Code fills every row asked for, so Load More shows.
    claude = "20 * pages" if paged else "7"
    done = "            isLoadingOlder = false\n" if paged else ""
    replace(STORE, "    package func load() async {\n",
            "    package func load() async {\n"
            f"        if {flag} {{\n"
            "            showReader(currentReader)\n"
            f"            readListings = [.claude: .listed(Self.shotRows(.claude, count: {claude}, offset: 0)),\n"
            "                .codex: .listed(Self.shotRows(.codex, count: 4, offset: 7))]\n"
            f"{done}"
            "            return\n"
            "        }\n")
    replace(STORE, "    package var platformKey: PlatformKey {\n", """    private static func shotRows(_ program: ResumableProgram, count: Int, offset: Int) -> [ListedConversation] {
        let titles = [
            "Fix the flaky checkout test", "Add retry to the payment webhook", "Why is search slow on large carts?",
            "Upgrade the iOS build to Swift 6", "Write the on-call runbook", "Refactor the session cache",
            "Dark mode for the settings screen", "Investigate memory growth in the worker",
            "Paginate the orders API", "Clean up unused feature flags", "Draft the release notes",
        ]
        let directories = ["/home/dev/payments", "/home/dev/search", "/home/dev/mobile-app"]
        let hours: [Double] = [0.5, 2, 5, 26, 30, 75, 100, 140, 290, 410, 600]
        return (0..<count).map { index in
            let n = index + offset
            let age = n < hours.count ? hours[n] : 600 + Double(n - hours.count) * 3
            return ListedConversation(
                conversation: ResumableConversation(
                    program: program, sessionID: "demo-\\(n)",
                    title: titles[n % titles.count], directory: directories[n % directories.count],
                    modified: Date(timeIntervalSinceNow: -age * 3600)),
                root: "/home/dev/.claude")
        }
    }

    package var platformKey: PlatformKey {
""")

tests = Path("Tests/HeelerShots")
tests.mkdir(parents=True, exist_ok=True)
shutil.copy(HARNESS / "ForkShots.swift", tests / "ForkShots.swift")

replace("project.yml", "\ntargets:\n", """
targets:
  HeelerShots:
    type: bundle.ui-testing
    platform: iOS
    sources: [Tests/HeelerShots]
    dependencies:
      - target: Heeler
    settings:
      base:
        GENERATE_INFOPLIST_FILE: "YES"
""")
replace("project.yml", "\nschemes:\n", """
schemes:
  HeelerShots:
    build:
      targets:
        Heeler: all
        HeelerShots: [test]
    test:
      targets:
        - HeelerShots
      language: en
      region: US
""")
