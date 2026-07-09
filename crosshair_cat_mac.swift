import Cocoa

let windowWidth: CGFloat = 170
let windowHeight: CGFloat = 125
let catX: CGFloat = 85
let catY: CGFloat = 78

final class CatWindow: NSWindow {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }
}

final class CatView: NSView {
    var pointer = NSEvent.mouseLocation
    var catScreen = CGPoint(x: NSEvent.mouseLocation.x - 76, y: NSEvent.mouseLocation.y - 46)
    var catVelocity = CGPoint.zero
    var frameIndex = 0
    var mode = "mac"
    var mood = "chasing"

    override var acceptsFirstResponder: Bool { true }

    override func mouseDown(with event: NSEvent) {
        catVelocity.y += 7
        mood = "pounce"
    }

    override func keyDown(with event: NSEvent) {
        let key = event.charactersIgnoringModifiers?.lowercased() ?? ""
        if key == "m" {
            mode = "mac"
        } else if key == "w" {
            mode = "windows"
        } else if event.keyCode == 53 {
            NSApplication.shared.terminate(nil)
        }
    }

    func updateMotion(window: NSWindow) {
        pointer = NSEvent.mouseLocation
        let target = CGPoint(x: pointer.x - 54, y: pointer.y - 42)
        let dx = target.x - catScreen.x
        let dy = target.y - catScreen.y

        let spring: CGFloat = mode == "mac" ? 0.022 : 0.04
        let damping: CGFloat = mode == "mac" ? 0.88 : 0.76
        let maxSpeed: CGFloat = mode == "mac" ? 15 : 19

        catVelocity.x = (catVelocity.x + dx * spring) * damping
        catVelocity.y = (catVelocity.y + dy * spring) * damping

        let speed = hypot(catVelocity.x, catVelocity.y)
        if speed > maxSpeed {
            let scale = maxSpeed / speed
            catVelocity.x *= scale
            catVelocity.y *= scale
        }

        catScreen.x += catVelocity.x
        catScreen.y += catVelocity.y
        mood = hypot(dx, dy) < 18 ? "ready" : "chasing"

        let origin = CGPoint(x: catScreen.x - catX, y: catScreen.y - catY)
        window.setFrameOrigin(origin)
        needsDisplay = true
    }

    override func draw(_ dirtyRect: NSRect) {
        NSColor.clear.setFill()
        dirtyRect.fill()

        let pointerInWindow = CGPoint(x: pointer.x - (catScreen.x - catX), y: pointer.y - (catScreen.y - catY))
        drawCrosshair(at: pointerInWindow)
        drawCat(pointerX: pointerInWindow.x)
        frameIndex += 1
    }

    func drawCrosshair(at point: CGPoint) {
        let color = mode == "mac" ? NSColor(calibratedRed: 0.50, green: 0.91, blue: 0.78, alpha: 1) : NSColor(calibratedRed: 0.56, green: 0.77, blue: 1, alpha: 1)
        let pulse = 2 + sin(CGFloat(frameIndex) * 0.2) * 1.2
        color.setStroke()
        color.setFill()

        let ring = NSBezierPath(ovalIn: NSRect(x: point.x - 9 - pulse, y: point.y - 9 - pulse, width: 18 + pulse * 2, height: 18 + pulse * 2))
        ring.lineWidth = 1.5
        ring.stroke()

        for line in [
            (CGPoint(x: point.x - 20, y: point.y), CGPoint(x: point.x - 6, y: point.y)),
            (CGPoint(x: point.x + 6, y: point.y), CGPoint(x: point.x + 20, y: point.y)),
            (CGPoint(x: point.x, y: point.y - 20), CGPoint(x: point.x, y: point.y - 6)),
            (CGPoint(x: point.x, y: point.y + 6), CGPoint(x: point.x, y: point.y + 20))
        ] {
            let path = NSBezierPath()
            path.move(to: line.0)
            path.line(to: line.1)
            path.lineWidth = 1.5
            path.stroke()
        }

        NSBezierPath(ovalIn: NSRect(x: point.x - 2, y: point.y - 2, width: 4, height: 4)).fill()
    }

    func drawCat(pointerX: CGFloat) {
        let direction: CGFloat = pointerX >= catX ? 1 : -1
        let s: CGFloat = 0.56
        let speed = min(hypot(catVelocity.x, catVelocity.y), 18)
        let runCycle = CGFloat(frameIndex) * (0.15 + speed * 0.018)
        let bounce = sin(runCycle) * min(speed * 0.18, 4)
        let squash: CGFloat = mode == "mac" ? 1 + sin(runCycle) * min(speed * 0.004, 0.08) : 1 + ((frameIndex / 8) % 2 == 0 && speed > 4 ? 0.12 : 0)
        let tailWave = sin(CGFloat(frameIndex) * (mode == "mac" ? 0.13 : 0.28)) * (mode == "mac" ? 7 : 8)

        let x = catX
        let y = catY + bounce
        let fur = NSColor(calibratedRed: 0.95, green: 0.77, blue: 0.45, alpha: 1)
        let shade = NSColor(calibratedRed: 0.85, green: 0.59, blue: 0.26, alpha: 1)
        let dark = NSColor(calibratedRed: 0.16, green: 0.14, blue: 0.12, alpha: 1)
        let pink = NSColor(calibratedRed: 0.96, green: 0.63, blue: 0.65, alpha: 1)

        drawLine(from: CGPoint(x: x - direction * 40 * s, y: y + 16 * s), to: CGPoint(x: x - direction * (88 * s + tailWave * 0.25), y: y + 54 * s + tailWave), color: shade, width: 7)
        drawLine(from: CGPoint(x: x - direction * 40 * s, y: y + 16 * s), to: CGPoint(x: x - direction * (88 * s + tailWave * 0.25), y: y + 54 * s + tailWave), color: fur, width: 4)

        let legSwing = sin(runCycle) * min(speed * 0.42, 8)
        for pair in [(-28.0, 1.0), (-4.0, -1.0), (22.0, -1.0), (38.0, 1.0)] {
            let legOffset = CGFloat(pair.0)
            let phase = CGFloat(pair.1)
            let footX = x + direction * legOffset * s + direction * legSwing * phase
            let hipX = x + direction * legOffset * s
            drawLine(from: CGPoint(x: hipX, y: y - 20 * s), to: CGPoint(x: footX, y: y - 48 * s), color: shade, width: 4)
            drawOval(NSRect(x: footX - 7, y: y - 53 * s, width: 14, height: 6), fill: fur, stroke: shade, width: 1)
        }

        drawOval(NSRect(x: x - 48 * s * squash, y: y - 24 * s / squash, width: 96 * s * squash, height: 48 * s / squash), fill: fur, stroke: shade, width: 2)
        for stripe in [-20.0, 0.0, 20.0] {
            let sx = x + direction * CGFloat(stripe) * s
            drawLine(from: CGPoint(x: sx, y: y + 22 * s), to: CGPoint(x: sx + direction * 10 * s, y: y + 6 * s), color: shade, width: 1.5)
        }

        let headX = x + direction * 54 * s
        let headY = y + 28 * s
        drawPolygon(points: [
            CGPoint(x: headX - direction * 32 * s, y: headY + 16 * s),
            CGPoint(x: headX - direction * 16 * s, y: headY + 48 * s),
            CGPoint(x: headX - direction * 2 * s, y: headY + 14 * s)
        ], fill: fur, stroke: shade)
        drawPolygon(points: [
            CGPoint(x: headX + direction * 32 * s, y: headY + 16 * s),
            CGPoint(x: headX + direction * 16 * s, y: headY + 48 * s),
            CGPoint(x: headX + direction * 2 * s, y: headY + 14 * s)
        ], fill: fur, stroke: shade)
        drawOval(NSRect(x: headX - 36 * s, y: headY - 28 * s, width: 72 * s, height: 66 * s), fill: fur, stroke: shade, width: 2)

        for eyeOffset in [-14.0, 14.0] {
            let eyeX = headX + direction * CGFloat(eyeOffset) * s
            drawOval(NSRect(x: eyeX - 3, y: headY + 3, width: 6, height: 8), fill: dark, stroke: dark, width: 1)
        }
        drawPolygon(points: [CGPoint(x: headX, y: headY - 3), CGPoint(x: headX - 4, y: headY - 8), CGPoint(x: headX + 4, y: headY - 8)], fill: pink, stroke: pink)
    }

    func drawLine(from: CGPoint, to: CGPoint, color: NSColor, width: CGFloat) {
        color.setStroke()
        let path = NSBezierPath()
        path.move(to: from)
        path.line(to: to)
        path.lineWidth = width
        path.lineCapStyle = .round
        path.stroke()
    }

    func drawOval(_ rect: NSRect, fill: NSColor, stroke: NSColor, width: CGFloat) {
        fill.setFill()
        stroke.setStroke()
        let path = NSBezierPath(ovalIn: rect)
        path.lineWidth = width
        path.fill()
        path.stroke()
    }

    func drawPolygon(points: [CGPoint], fill: NSColor, stroke: NSColor) {
        fill.setFill()
        stroke.setStroke()
        let path = NSBezierPath()
        path.move(to: points[0])
        for point in points.dropFirst() {
            path.line(to: point)
        }
        path.close()
        path.lineWidth = 2
        path.fill()
        path.stroke()
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    var window: CatWindow!
    var catView: CatView!
    var timer: Timer!

    func applicationDidFinishLaunching(_ notification: Notification) {
        catView = CatView(frame: NSRect(x: 0, y: 0, width: windowWidth, height: windowHeight))
        catView.wantsLayer = true
        catView.layer?.backgroundColor = NSColor.clear.cgColor

        window = CatWindow(
            contentRect: NSRect(x: catView.catScreen.x - catX, y: catView.catScreen.y - catY, width: windowWidth, height: windowHeight),
            styleMask: [.borderless],
            backing: .buffered,
            defer: false
        )
        window.isOpaque = false
        window.backgroundColor = .clear
        window.hasShadow = false
        window.level = .screenSaver
        window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]
        window.contentView = catView
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(catView)

        timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 60.0, repeats: true) { [weak self] _ in
            guard let self else { return }
            self.catView.updateMotion(window: self.window)
        }
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.activate(ignoringOtherApps: true)
app.run()
