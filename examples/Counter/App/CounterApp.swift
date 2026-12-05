import SwiftUI

@main
struct CounterApp: App {
    var body: some Scene {
        WindowGroup { CounterView() }
    }
}

struct CounterView: View {
    @State private var count = 0
    @State private var text = ""
    @State private var showingAlert = false

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                Text("Personal Counter").font(.title)
                Text("Count: \(count)").accessibilityIdentifier("counter.value")
                Button("Add one") { count += 1 }
                    .accessibilityIdentifier("counter.increment")
                Button("Unavailable") {}.disabled(true)
                    .accessibilityIdentifier("counter.disabled")
                TextField("Type here", text: $text)
                    .textFieldStyle(.roundedBorder)
                    .accessibilityIdentifier("counter.input")
                Text("Typed: \(text)").accessibilityIdentifier("counter.echo")
                HStack {
                    Button("Duplicate") {}
                    Button("Duplicate") {}
                }
                Button("Show alert") { showingAlert = true }
                    .accessibilityIdentifier("counter.alert")
                ForEach(0..<20) { index in Text("Row \(index)").padding() }
                Text("End of list").accessibilityIdentifier("counter.end")
            }.padding()
        }
        .accessibilityIdentifier("counter.scroll")
        .alert("Contract alert", isPresented: $showingAlert) {
            Button("Close", role: .cancel) {}
        }
    }
}
