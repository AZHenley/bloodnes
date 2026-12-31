import SwiftUI

// SDL scancodes use physical USB keyboard positions. Reserve desktop hotkeys.
struct PlayerSettings: Codable {
    static let keys: [(Int,String)] = (4...29).filter { ![6,12,16].contains($0) }.map {
        ($0, String(UnicodeScalar($0 + 61)!))
    } + [(40,"Return"),(225,"Left Shift"),(229,"Right Shift"),(79,"Right"),(80,"Left"),(81,"Down"),(82,"Up")]
    static let pad = ["South","East","West","North","Back","Guide","Start","Left stick","Right stick",
                      "Left shoulder","Right shoulder","D-pad up","D-pad down","D-pad left","D-pad right"]
    static let buttons = ["A","B","Select","Start","Up","Down","Left","Right"]
    var keys = [27,29,229,40,82,81,80,79,11,10,20,8,26,22,4,7]
    var buttons = [0,2,4,6,11,12,13,14,0,2,4,6,11,12,13,14]
    var volume = 100.0
    var speed = 100
    var smooth = false
    var integerScale = false
    var info = false

    static func load() -> PlayerSettings {
        guard let data = UserDefaults.standard.data(forKey:"playerSettings"),
              let config = try? JSONDecoder().decode(Self.self,from:data),
              config.keys.count == 16, config.buttons.count == 16 else { return Self() }
        return config
    }

    mutating func bind(_ index: Int, _ value: Int, pad: Bool) {
        if pad {
            let first = index / 8 * 8
            if let other = buttons[first..<(first+8)].firstIndex(of:value) {
                buttons.swapAt(other,index)
            } else { buttons[index] = value }
        } else if let other = keys.firstIndex(of:value) {
            keys.swapAt(other,index)
        } else { keys[index] = value }
    }

    var environment: [String:String] {
        ["BLOODNES_VOLUME":String(Int(volume)), "BLOODNES_SPEED":String(speed),
         "BLOODNES_SMOOTH":smooth ? "1" : "0", "BLOODNES_INTEGER":integerScale ? "1" : "0",
         "BLOODNES_INFO":info ? "1" : "0",
         "BLOODNES_BINDINGS":(keys + buttons).map(String.init).joined(separator:",")]
    }
}

struct SettingsSheet: View {
    @Binding var settings: PlayerSettings
    @Environment(\.dismiss) var dismiss
    @State private var player = 0

    private func binding(_ i: Int,pad: Bool) -> Binding<Int> {
        Binding(get: { pad ? settings.buttons[i] : settings.keys[i] },
                set: { settings.bind(i,$0,pad:pad) })
    }

    var body: some View {
        VStack(spacing: 16) {
            HStack {
                Text("Player settings").font(.title.bold())
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.defaultAction)
            }
            Grid(alignment: .leading,horizontalSpacing: 20,verticalSpacing: 10) {
                GridRow {
                    Text("Speed")
                    Picker("Speed",selection:$settings.speed) {
                        ForEach([25,50,100,200,400,0],id:\.self) { rate in
                            Text(rate == 0 ? "Max" : "\(rate)%").tag(rate)
                        }
                    }.pickerStyle(.segmented).labelsHidden()
                }
                GridRow {
                    Text("Volume")
                    HStack {
                        Slider(value:$settings.volume,in:0...100,step:1)
                        Text("\(Int(settings.volume))%").monospacedDigit().frame(width:50)
                    }
                }
                GridRow {
                    Text("Video")
                    HStack(spacing: 16) {
                        Toggle("Smooth",isOn:$settings.smooth)
                        Toggle("Integer scale",isOn:$settings.integerScale)
                        Toggle("Info panel",isOn:$settings.info)
                    }
                }
            }
            Divider()
            Picker("Controls",selection:$player) {
                Text("Player 1").tag(0)
                Text("Player 2").tag(1)
            }.pickerStyle(.segmented)
            Grid(alignment:.leading,horizontalSpacing:18,verticalSpacing:5) {
                GridRow { Text("NES"); Text("Keyboard"); Text("Gamepad") }.foregroundStyle(.secondary)
                ForEach(0..<8,id:\.self) { i in
                    GridRow {
                        Text(PlayerSettings.buttons[i]).frame(width:65,alignment:.leading)
                        Picker("Key",selection:binding(i+8*player,pad:false)) {
                            ForEach(PlayerSettings.keys,id:\.0) { item in Text(item.1).tag(item.0) }
                        }.labelsHidden()
                        Picker("Button",selection:binding(i+8*player,pad:true)) {
                            ForEach(PlayerSettings.pad.indices,id:\.self) { j in Text(PlayerSettings.pad[j]).tag(j) }
                        }.labelsHidden()
                    }
                }
            }
            Text("Reusing a binding swaps the two buttons. Changes apply on the next launch.")
                .foregroundStyle(.secondary).font(.callout)
            Button("Restore defaults") { settings = PlayerSettings() }
        }.padding(22).frame(width:550)
    }
}
