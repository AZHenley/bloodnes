// swiftc -parse-as-library -D LIBRARY_TEST host/mac/*.swift tests/library_checks.swift -o .cache/test-library
import Foundation

@main struct CheckLibrary {
    @MainActor static func main() throws {
        let fm = FileManager.default
        let dir = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try fm.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: dir) }
        for name in ["Game 10.NES","Game 2.zip",".hidden.nes","Puzzle.nes","file.sav","Game 2.zip.state","Side A.FDS","Side A.FDS.track","disksys.rom"] {
            try Data().write(to:dir.appendingPathComponent(name))
        }
        try fm.createDirectory(at: dir.appendingPathComponent("Folder.zip"), withIntermediateDirectories: false)
        let games = try Game.scan(dir)
        precondition(games.map(\.title) == ["Game 2","Game 10","Puzzle","Side A"])
        precondition(games[3].disk && !games[1].disk)
        let bios = URL(fileURLWithPath: games[3].biosPath([:]))
        precondition(bios.resolvingSymlinksInPath() == dir.appendingPathComponent("disksys.rom").resolvingSymlinksInPath())
        precondition(games[3].biosPath(["BLOODNES_FDS_BIOS":"/tmp/custom"]) == "/tmp/custom")
        let model = Library()
        model.games = games
        model.selected = games[0].id
        precondition(model.slots.count == 10 && model.slots[0].date != nil)
        precondition(model.slots[1].date == nil)
        model.slot = 3
        model.selected = games[0].id
        precondition(model.slot == 3)
        model.selected = games[1].id
        model.selected = games[0].id
        precondition(model.slot == 0)
        precondition(games[0].slot(9).lastPathComponent == "Game 2.zip.9.state")
        model.query = "GAME"
        precondition(model.visible.count == 2)
        model.star(games[1])
        model.filter = 1
        precondition(model.visible == [games[1]])
        model.star(games[1])
        model.recent = [games[1].id,games[0].id]
        model.filter = 2
        precondition(model.visible == [games[1],games[0]])
        var options = PlayerSettings()
        options.bind(0, 29, pad: false)
        options.bind(8, 1, pad: true)
        precondition(options.keys[0] == 29 && options.keys[1] == 27)
        precondition(options.buttons[8] == 1 && options.buttons[0] == 0)
        precondition(options.environment["BLOODNES_BINDINGS"]!.split(separator:",").count == 32)
        print("PASS library scanning, search, favorites, recent order and slot selection")
    }
}
