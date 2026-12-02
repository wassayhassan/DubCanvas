import AppKit
import SwiftUI

struct ProjectsView: View {
    @EnvironmentObject private var state: AppState
    @Environment(\.openWindow) private var openWindow
    @Environment(\.scenePhase) private var scenePhase
    @State private var search = ""
    @State private var projectToDelete: ProjectSummary?
    @State private var confirmDelete = false

    private var recentProjects: [ProjectSummary] {
        let sorted = state.projects.sorted { $0.updatedAt > $1.updatedAt }
        guard !search.isEmpty else { return sorted }
        return sorted.filter {
            $0.displayName.localizedCaseInsensitiveContains(search) ||
            $0.source.localizedCaseInsensitiveContains(search)
        }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 26) {
                VStack(alignment: .leading, spacing: 7) {
                    Text("Welcome to DubCanvas")
                        .font(.largeTitle.bold())
                    Text("Choose a video and a voice to start a dubbing job.")
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                }

                HStack(alignment: .top, spacing: 24) {
                    newProjectCard
                        .frame(minWidth: 250, maxWidth: 330)
                    recentProjectsCard
                        .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            }
            .frame(maxWidth: 1050, alignment: .leading)
            .padding(28)
            .frame(maxWidth: .infinity, alignment: .top)
        }
        .navigationTitle("Jobs")
        .toolbar {
            Button { state.refreshProjects() } label: {
                Label("Refresh Jobs", systemImage: "arrow.clockwise")
            }
        }
        .task { state.refreshProjects() }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { state.refreshProjects() }
        }
        .onReceive(NotificationCenter.default.publisher(for: NSWindow.didBecomeKeyNotification)) { _ in
            state.refreshProjects()
        }
        .sheet(isPresented: $state.showingSystemCheck) {
            SystemCheckSheet().environmentObject(state)
        }
        .confirmationDialog("Delete \(projectToDelete?.displayName ?? "project")?", isPresented: $confirmDelete) {
            if let projectToDelete {
                Button("Delete Job and Generated Files", role: .destructive) {
                    state.deleteProject(projectToDelete)
                }
            }
        } message: {
            Text("This removes the job's subtitles, audio, cached media, and processing history. The original video file stays on your Mac. This cannot be undone.")
        }
    }

    private var newProjectCard: some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 16) {
                Image(systemName: "folder.badge.plus")
                    .font(.system(size: 36))
                    .foregroundStyle(.tint)
                    .accessibilityHidden(true)
                Text("Start a new job")
                    .font(.title2.bold())
                Text("Each job produces one dub and its subtitles.")
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
                Button("Create New Job", systemImage: "plus") {
                    openWindow(id: "workspace", value: WorkspaceRequest.newProject(in: state.outputFolder))
                }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.large)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
        }
    }

    private var recentProjectsCard: some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 16) {
                HStack {
                    Text("Recent jobs")
                        .font(.title2.bold())
                    Spacer()
                    Text("\(state.projects.count)")
                        .font(.callout).foregroundStyle(.secondary)
                        .monospacedDigit()
                }
                TextField("Search by job name or source", text: $search)
                    .textFieldStyle(.roundedBorder)
                if let error = state.projectDeletionError {
                    Label(error, systemImage: "exclamationmark.triangle")
                        .foregroundStyle(.orange)
                }

                if recentProjects.isEmpty {
                    ContentUnavailableView {
                        Label(search.isEmpty ? "No jobs yet" : "No matching jobs", systemImage: "folder")
                    } description: {
                        Text(search.isEmpty ? "Start a job with a video file or link." : "Try a different name or source.")
                    }
                    .frame(minHeight: 230)
                } else {
                    LazyVStack(spacing: 8) {
                        ForEach(recentProjects) { project in
                            HStack(spacing: 12) {
                                Button {
                                    openWindow(id: "workspace", value: WorkspaceRequest.existing(project, in: state.outputFolder))
                                } label: {
                                    HStack(spacing: 12) {
                                    Image(systemName: "folder.fill")
                                        .font(.title3).foregroundStyle(.tint)
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(project.displayName).fontWeight(.semibold)
                                            .foregroundStyle(.primary)
                                        Text("\(project.statusLabel) · \(project.updatedAt.prefix(10))")
                                            .font(.caption).foregroundStyle(.secondary)
                                        Text(project.source)
                                            .font(.caption).foregroundStyle(.secondary)
                                            .lineLimit(1).truncationMode(.middle)
                                    }
                                    Spacer(minLength: 8)
                                    Image(systemName: "chevron.right")
                                        .foregroundStyle(.tertiary)
                                    }
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel("Open \(project.displayName)")
                                Menu {
                                    Button("Delete Job…", role: .destructive) {
                                        projectToDelete = project
                                        confirmDelete = true
                                    }
                                    .disabled(project.status == "running" || state.deletingProjectID != nil)
                                } label: {
                                    Image(systemName: "ellipsis.circle")
                                }
                                .menuStyle(.borderlessButton)
                                .help("Job actions")
                            }
                            .padding(12)
                            .background(.quaternary, in: RoundedRectangle(cornerRadius: 10))
                        }
                    }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
        }
    }
}
