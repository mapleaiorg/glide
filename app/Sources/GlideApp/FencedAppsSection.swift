import GlideCore
import SwiftUI

/// Settings > Privacy: the apps Glide never captures, reads or acts on.
struct FencedAppsSection: View {
    @ObservedObject var state: AppState
    @ViewState private var picked = ""
    @ViewState private var typed = ""

    var body: some View {
        Section(header: FormHeader("Apps behind the fence")) {
            Text("Glide never opens these apps, never acts in them, and their windows are black in every frame. An app's menu bar icon or a browser extension is not covered. Glide and Glider are always behind the fence.")
                .font(T.callout).foregroundStyle(P.ink2)
            ForEach(state.fencedApps, id: \.self) { app in
                LabeledContent(app) {
                    Button("Remove") { state.fencedApps.removeAll { $0 == app } }
                        .accessibilityLabel("Take \(app) off the fence")
                }
            }
            Picker("Add a running app", selection: $picked) {
                Text("Pick an app").tag("")
                ForEach(AppState.shareableApps(fence: Fence(state.fencedApps)), id: \.self) { Text($0).tag($0) }
            }
            .onChange(of: picked) { _, app in
                add(app)
                picked = ""
            }
            HStack {
                TextField("App name or bundle ID", text: $typed).onSubmit(addTyped)
                Button("Add", action: addTyped).disabled(typed.trimmingCharacters(in: .whitespaces).isEmpty)
            }
            if state.fencedApps != Fence.defaults {
                Button("Restore the default list") { state.fencedApps = Fence.defaults }
            }
        }
    }

    private func addTyped() {
        add(typed)
        typed = ""
    }

    private func add(_ app: String) {
        guard !app.isEmpty else { return }
        let apps = Fence.clean(state.fencedApps + [app])
        if apps != state.fencedApps { state.fencedApps = apps }
    }
}
