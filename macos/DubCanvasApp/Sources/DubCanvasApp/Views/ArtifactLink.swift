import SwiftUI
import AppKit

struct ArtifactLink: View {
    let title: String
    let path: String
    @State private var showsPath = false

    private var fileExists: Bool { FileManager.default.fileExists(atPath: path) }

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: path.hasSuffix(".srt") || path.hasSuffix(".vtt") ? "captions.bubble" : "doc")
                .foregroundStyle(.secondary)
            VStack(alignment: .leading, spacing: 2) {
                Text(title).fontWeight(.medium)
                if showsPath {
                    Text(path).font(.caption.monospaced()).foregroundStyle(.secondary)
                        .lineLimit(2).textSelection(.enabled)
                }
                if !fileExists {
                    Text("File missing from its saved location")
                        .font(.caption).foregroundStyle(.orange)
                }
            }
            Spacer()
            Button("Open") { NSWorkspace.shared.open(URL(fileURLWithPath: path)) }
                .disabled(!fileExists)
            Button("Save…") { exportFile(path) }
                .disabled(!fileExists)
            Button { showsPath.toggle() } label: {
                Image(systemName: "info.circle")
            }.help("Show file location")
        }
    }
}

func exportFile(_ path: String) {
    let source = URL(fileURLWithPath: path)
    guard FileManager.default.fileExists(atPath: source.path) else { return }
    let panel = NSSavePanel()
    panel.nameFieldStringValue = source.lastPathComponent
    guard panel.runModal() == .OK, let destination = panel.url else { return }
    do {
        if FileManager.default.fileExists(atPath: destination.path) {
            try FileManager.default.removeItem(at: destination)
        }
        try FileManager.default.copyItem(at: source, to: destination)
    } catch {
        NSAlert(error: error).runModal()
    }
}
