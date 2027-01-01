import SwiftUI
import AppKit

// The library stores preferences and launches the same local Blood executable
// as the CLI. Only the emulator interprets cartridges or loads machine state.
struct Game: Identifiable, Hashable {
    let file: URL
    var id: String { file.path }
    var title: String { file.deletingPathExtension().lastPathComponent }
    var disk: Bool { file.pathExtension.lowercased() == "fds" }
    func biosPath(_ env: [String:String]) -> String {
        env["BLOODNES_FDS_BIOS"] ?? file.deletingLastPathComponent().appendingPathComponent("disksys.rom").path
    }
    func slot(_ number: Int) -> URL {
        URL(fileURLWithPath: id + (number == 0 ? ".state" : ".\(number).state"))
    }
    static func scan(_ root: URL) throws -> [Game] {
        let keys: Set<URLResourceKey> = [.isRegularFileKey, .isSymbolicLinkKey]
        let files = try FileManager.default.contentsOfDirectory(at: root,
            includingPropertiesForKeys: Array(keys), options: [.skipsHiddenFiles])
        return files.compactMap { url -> Game? in
            guard ["nes", "zip", "fds"].contains(url.pathExtension.lowercased()),
                  let info = try? url.resourceValues(forKeys: keys),
                  info.isRegularFile == true, info.isSymbolicLink != true else { return nil }
            return Game(file: url)
        }.sorted { $0.title.localizedStandardCompare($1.title) == .orderedAscending }
    }
}

struct Slot: Identifiable {
    let id: Int
    let date: Date?
    let image: NSImage?
    init(_ game: Game, _ number: Int) {
        id = number
        let file = game.slot(number)
        let png = file.appendingPathExtension("png")
        func modified(_ url: URL) -> Date? {
            guard let info = try? url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey,
                  .contentModificationDateKey]), info.isRegularFile == true, info.isSymbolicLink != true
            else { return nil }
            return info.contentModificationDate
        }
        date = modified(file)
        if let saved = date, let preview = modified(png), preview >= saved,
           let size = try? png.resourceValues(forKeys: [.fileSizeKey]).fileSize, size < 500_000 {
            image = NSImage(contentsOf: png)
        } else { image = nil }
    }
}

@MainActor final class Library: ObservableObject {
    let prefs = UserDefaults.standard
    @Published var root: URL?
    @Published var games: [Game] = []
    @Published var selected: String? { didSet {
        // Play in the sidebar menu selects its game again. Keep the slot chosen for it.
        guard selected != oldValue else { return }
        if let selected { prefs.set(selected, forKey: "selected") }
        readSlots()
    }}
    @Published var slots: [Slot] = []
    @Published var slot = 0
    @Published var favorites = Set(UserDefaults.standard.stringArray(forKey: "favorites") ?? [])
    @Published var recent = UserDefaults.standard.stringArray(forKey: "recent") ?? []
    @Published var error: String?
    @Published var playing: Game?
    @Published var busy = false
    @Published var query = ""
    @Published var filter = 0
    @Published var settings = PlayerSettings.load() {
        didSet { prefs.set(try? JSONEncoder().encode(settings), forKey: "playerSettings") }
    }
    private var player: Process?
    var current: Game? { games.first { $0.id == selected } }
    var visible: [Game] {
        var items = games
        if filter == 1 { items = games.filter { favorites.contains($0.id) } }
        if filter == 2 { items = recent.compactMap { id in games.first { $0.id == id } } }
        if !query.isEmpty { items = items.filter { $0.title.localizedStandardContains(query) } }
        return items
    }

    func start() {
        let path = ProcessInfo.processInfo.environment["BLOODNES_LIBRARY"] ?? prefs.string(forKey: "folder")
        if let path { scan(URL(fileURLWithPath: path, isDirectory: true)) }
    }

    func chooseFolder() {
        let dialog = NSOpenPanel()
        dialog.canChooseDirectories = true
        dialog.canChooseFiles = false
        dialog.prompt = "Open Library"
        dialog.directoryURL = root
        if dialog.runModal() == .OK, let file = dialog.url { scan(file) }
    }

    func scan(_ folder: URL) {
        guard !busy else { return }
        busy = true
        Task {
            defer { busy = false }
            do {
                let list = try await Task.detached { try Game.scan(folder) }.value
                root = folder
                games = list
                query = ""
                filter = 0
                prefs.set(folder.path, forKey: "folder")
                let last = prefs.string(forKey: "selected")
                let next = list.first(where: { $0.id == last })?.id ?? list.first?.id
                if next == selected { readSlots() } else { selected = next }
            } catch { self.error = error.localizedDescription }
        }
    }

    func star(_ game: Game) {
        if !favorites.insert(game.id).inserted { favorites.remove(game.id) }
        prefs.set(Array(favorites), forKey: "favorites")
    }

    func readSlots() {
        guard let game = current else { slots = []; return }
        slots = (0...9).map { Slot(game, $0) }
        slot = slots.max { ($0.date ?? .distantPast) < ($1.date ?? .distantPast) }?.id ?? 0
    }

    var playerURL: URL {
        Bundle.main.bundleURL.appendingPathComponent("Contents/MacOS/bloodnes")
    }

    func launch(_ game: Game, resume: Bool = false, arguments: [String]? = nil,
                video: Bool = false, output: URL? = nil) {
        guard player == nil else { return }
        let proc = Process()
        proc.executableURL = video ? URL(fileURLWithPath:"/usr/bin/python3") : playerURL
        proc.arguments = arguments ?? ["play", game.id]
        var env = ProcessInfo.processInfo.environment
        let bios = game.biosPath(env)
        if game.disk {
            let attributes = try? FileManager.default.attributesOfItem(atPath: bios)
            guard (attributes?[.size] as? NSNumber)?.intValue == 8192 else {
                error = "Place your 8 KiB disksys.rom beside the .fds file or set BLOODNES_FDS_BIOS."
                return
            }
        }
        env["BLOODNES_FDS_BIOS"] = bios
        env["BLOODNES_SLOT"] = String(slot)
        env["BLOODNES_RESUME"] = resume ? "1" : "0"
        env.merge(settings.environment) { _, setting in setting }
        proc.environment = env
        proc.terminationHandler = { child in
            Task { @MainActor in
                self.player = nil
                self.playing = nil
                if child.terminationStatus != 0, video, let output,
                   arguments?.contains("--inputs") == false,
                   FileManager.default.fileExists(atPath: output.path + ".bin") {
                    self.error = "Video export failed. Your inputs are in \(output.lastPathComponent).bin beside the video destination. Use Export Recording to MP4 to retry."
                } else if child.terminationStatus == 3, child.terminationReason == .exit {
                    self.error = "The save file for \(game.title) couldn't be written. Check that the folder with \(game.file.lastPathComponent) is writable and has free space."
                } else if child.terminationStatus != 0 {
                    self.error = arguments != nil ? "Recording failed. Check the cartridge, recording and output path." :
                        resume ? "Check the cartridge and saved state. The player couldn't resume this slot." :
                        "Couldn't start \(game.title). Check the cartridge format and save files."
                } else {
                    self.recent = [game.id] + self.recent.filter { $0 != game.id }.prefix(29)
                    self.prefs.set(self.recent, forKey: "recent")
                }
                if child.terminationStatus == 0, let output {
                    NSWorkspace.shared.activateFileViewerSelecting([output])
                }
                self.readSlots()
                NSApp.activate(ignoringOtherApps: true)
            }
        }
        do {
            try proc.run()
            player = proc
            playing = game
        } catch { self.error = error.localizedDescription }
    }
}

struct SlotTile: View {
    let slot: Slot
    let selected: Bool
    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            ZStack {
                Color.black.opacity(0.3)
                if let image = slot.image {
                    Image(nsImage: image).interpolation(.none).resizable().scaledToFit()
                } else {
                    Image(systemName: slot.date == nil ? "square.dashed" : "clock.arrow.circlepath")
                        .font(.title2).foregroundStyle(.secondary)
                }
            }.aspectRatio(256.0/240.0, contentMode: .fit).clipShape(RoundedRectangle(cornerRadius: 5))
            Text("Slot \(slot.id)").bold()
            Text(slot.date?.formatted(date: .abbreviated, time: .omitted) ?? "Empty")
                .font(.caption).foregroundStyle(.secondary)
        }.padding(7).background(selected ? Color(red: 0.92,green: 0.23,blue: 0.32).opacity(0.15) : Color.secondary.opacity(0.07))
            .clipShape(RoundedRectangle(cornerRadius: 10))
            .overlay(RoundedRectangle(cornerRadius: 10).stroke(selected ? Color(red: 0.92,green: 0.23,blue: 0.32) : .clear, lineWidth: 2))
    }
}

struct Browser: View {
    @ObservedObject var library: Library
    @State private var showSettings = false
    private var sidebar: some View {
        VStack(spacing: 0) {
            VStack(spacing: 10) {
                Picker("Collection", selection: $library.filter) {
                    Text("All").tag(0)
                    Text("Favorites").tag(1)
                    Text("Recent").tag(2)
                }.pickerStyle(.segmented).labelsHidden()
                TextField("Search games", text: $library.query).textFieldStyle(.roundedBorder)
            }.padding(.horizontal, 12).padding(.top, 10)
            let games = library.visible
            List(games, selection: $library.selected) { game in
                HStack {
                    Text(game.title).lineLimit(1).truncationMode(.middle)
                    Spacer()
                    if library.favorites.contains(game.id) { Image(systemName: "star.fill").foregroundStyle(.yellow) }
                }.help(game.file.lastPathComponent).tag(game.id)
                    .contextMenu {
                        Button("Play") { library.selected = game.id; library.launch(game) }
                        Button("Toggle Favorite") { library.star(game) }
                    }
            }
            .onChange(of: games.map(\.id)) { _, ids in
                if !ids.contains(library.selected ?? "") { library.selected = ids.first }
            }
            HStack {
                Text("\(games.count) games").foregroundStyle(.secondary)
                Spacer()
                if library.busy { ProgressView().controlSize(.small) }
                Button { if let root = library.root { library.scan(root) } } label: {
                    Image(systemName: "arrow.clockwise")
                }.disabled(library.busy || library.root == nil).help("Refresh library")
            }.padding(12)
        }
    }

    var body: some View {
        NavigationSplitView {
            sidebar.navigationSplitViewColumnWidth(min: 245, ideal: 290, max: 400)
        } detail: {
            if let game = library.current {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        HStack {
                            Text(game.title).font(.largeTitle.bold()).lineLimit(2)
                            Spacer()
                            Button { library.star(game) } label: {
                                Image(systemName: library.favorites.contains(game.id) ? "star.fill" : "star")
                            }.help("Toggle favorite")
                        }
                        Label(game.file.lastPathComponent,systemImage: game.disk ? "opticaldisc" : "doc.zipper")
                            .foregroundStyle(.secondary).lineLimit(1)
                        if game.disk {
                            Text("F2 ejects or reinserts the disk. F3 inserts the next side.")
                                .font(.callout).foregroundStyle(.secondary)
                        }
                        HStack {
                            Button("Play", systemImage: "play.fill") { library.launch(game) }
                                .buttonStyle(.borderedProminent).keyboardShortcut(.return, modifiers: [])
                            Button("Resume", systemImage: "arrow.clockwise") { library.launch(game,resume: true) }
                                .disabled(library.slots.first { $0.id == library.slot }?.date == nil)
                            Menu("Recordings", systemImage:"record.circle") {
                                Button("Record Inputs…") { library.movie(game,.record) }
                                Button("Play Recording…") { library.movie(game,.watch) }
                                Divider()
                                Button("Record Video…") { library.movie(game,.video) }
                                Button("Export Recording to MP4…") { library.movie(game,.export) }
                            }.fixedSize()
                            if library.playing != nil { ProgressView().controlSize(.small) }
                        }.controlSize(.large).disabled(library.playing != nil)
                        Divider()
                        HStack {
                            Text("Save states").font(.title2.bold())
                            Spacer()
                            if let date = library.slots.first(where: { $0.id == library.slot })?.date {
                                Text(date.formatted()).foregroundStyle(.secondary)
                            }
                        }
                        LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 10),count: 5),spacing: 10) {
                            ForEach(library.slots) { slot in
                                Button { library.slot = slot.id } label: {
                                    SlotTile(slot: slot, selected: slot.id == library.slot)
                                }.buttonStyle(.plain)
                            }
                        }
                        Text("Select a slot before playing. In game, use [ and ] to switch slots, F5 to save and F8 to load.")
                            .foregroundStyle(.secondary)
                    }.padding(26)
                }
            } else {
                ContentUnavailableView {
                    Label(library.root == nil ? "Your NES library" : "No matching games",systemImage: "gamecontroller")
                } description: {
                    Text("Choose a folder with .nes files, .fds disks or single-game ZIPs.")
                } actions: {
                    Button("Choose Folder", action: library.chooseFolder).disabled(library.busy)
                }
            }
        }
        .navigationTitle("Bloodnes")
        .navigationSubtitle(library.root?.lastPathComponent ?? "Library")
        .sheet(isPresented:$showSettings) { SettingsSheet(settings:$library.settings) }
        .toolbar {
            Button("Settings",systemImage:"slider.horizontal.3") { showSettings = true }
                .keyboardShortcut(",")
            Button("Open Folder",systemImage: "folder",action: library.chooseFolder)
                .keyboardShortcut("o").disabled(library.busy)
        }
        .frame(minWidth: 900,minHeight: 620)
        .alert("Bloodnes",isPresented: Binding(get: { library.error != nil },set: { if !$0 { library.error=nil } })) {
            Button("OK") { library.error=nil }
        } message: { Text(library.error ?? "") }
    }
}

#if !LIBRARY_TEST
@main struct BloodnesLibrary: App {
    @StateObject private var library = Library()
    var body: some Scene {
        Window("Bloodnes", id: "library") {
            Browser(library: library)
                .tint(Color(red: 0.91,green: 0.18,blue: 0.27))
                .onAppear { library.start() }
        }.defaultSize(width: 1050,height: 700)
    }
}
#endif
