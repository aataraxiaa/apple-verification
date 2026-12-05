import SwiftUI

@main
struct CounterApp: App {
    var body: some Scene {
        WindowGroup { CounterView() }
    }
}

struct CounterView: View {
    @State private var count = 0
    var body: some View {
        VStack(spacing: 24) {
            Text("Personal Counter").font(.title)
            Text("Count: \(count)").accessibilityIdentifier("counter.value")
            Button("Add one") { count += 1 }
                .accessibilityIdentifier("counter.increment")
            Button("Unavailable") {}.disabled(true)
                .accessibilityIdentifier("counter.disabled")
        }.padding()
    }
}
