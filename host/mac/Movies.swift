import AppKit
import UniformTypeIdentifiers

enum MovieAction {
    case record, watch, video, export
}

@MainActor extension Library {
    func movie(_ game: Game, _ action: MovieAction) {
        var input: URL?
        if action == .watch || action == .export {
            let open = NSOpenPanel()
            open.allowedContentTypes = [UTType(filenameExtension:"bin") ?? .data]
            open.message = "Choose a two-controller recording for \(game.title)."
            guard open.runModal() == .OK, let file = open.url else { return }
            input = file
        }
        if action == .watch, let file = input {
            launch(game, arguments: ["watch",game.id,file.path])
            return
        }
        let video = action != .record
        let encoder = ["/opt/homebrew/bin/ffmpeg","/usr/local/bin/ffmpeg"]
            .first { FileManager.default.isExecutableFile(atPath:$0) }
        if video && encoder == nil {
            error = "Video requires FFmpeg. Install it with brew install ffmpeg."
            return
        }
        let save = NSSavePanel()
        let ext = video ? "mp4" : "bin"
        save.nameFieldStringValue = game.title + "." + ext
        save.allowedContentTypes = [UTType(filenameExtension:ext) ?? .data]
        save.message = action == .export ? "Choose a new file for the video." :
            "Start from power-on. Press Escape to finish recording."
        guard save.runModal() == .OK, let output = save.url else { return }
        guard !FileManager.default.fileExists(atPath:output.path) else {
            error = "Choose a new filename to keep the existing recording."
            return
        }
        if action == .video && FileManager.default.fileExists(atPath:output.path + ".bin") {
            error = "An input recording already exists for that video. Choose another name or export the existing inputs."
            return
        }
        if video, let encoder {
            guard let tool = Bundle.main.url(forResource:"video",withExtension:"py") else {
                error = "The video exporter is missing from this app."
                return
            }
            var arguments = ["-I",tool.path,game.id,output.path,"--player",playerURL.path,"--ffmpeg",encoder]
            if let input { arguments += ["--inputs",input.path] }
            launch(game,arguments:arguments,video:true,output:output)
        } else {
            launch(game,arguments:["record",game.id,output.path],output:output)
        }
    }
}
