import os
import platform
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run_mac_cat():
    swift_file = ROOT / "crosshair_cat_mac.swift"
    if not swift_file.exists():
        raise SystemExit("Missing crosshair_cat_mac.swift")

    cache_dir = ROOT / ".swift-module-cache"
    cache_dir.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.setdefault("CLANG_MODULE_CACHE_PATH", str(cache_dir))

    completed = subprocess.run(["swift", str(swift_file)], cwd=ROOT, env=env)
    raise SystemExit(completed.returncode)


def run_windows_cat():
    try:
        import tkinter as tk
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "This Windows runner needs Python's Tkinter module. Install a standard python.org build, "
            "then run python main.py cat again."
        ) from exc

    app = WindowsDesktopCat(tk)
    app.run()


class WindowsDesktopCat:
    window_width = 170
    window_height = 125
    cat_x = 85
    cat_y = 78
    transparent = "#ff00ff"

    def __init__(self, tk_module):
        self.tk = tk_module
        self.root = self.tk.Tk()
        self.root.title("Aetheris Crosshair Cat")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=self.transparent)
        self.root.wm_attributes("-transparentcolor", self.transparent)

        self.canvas = self.tk.Canvas(
            self.root,
            width=self.window_width,
            height=self.window_height,
            bg=self.transparent,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()

        pointer_x, pointer_y = self.root.winfo_pointerxy()
        self.cat_screen_x = pointer_x - 76
        self.cat_screen_y = pointer_y + 46
        self.cat_vx = 0.0
        self.cat_vy = 0.0
        self.frame = 0
        self.mode = "windows"
        self.mood = "chasing"

        self.root.bind("<Escape>", lambda _event: self.root.destroy())
        self.root.bind("<KeyPress-m>", lambda _event: self.set_mode("mac"))
        self.root.bind("<KeyPress-w>", lambda _event: self.set_mode("windows"))
        self.root.bind("<Button-1>", self.pounce)
        self.tick()

    def set_mode(self, mode):
        self.mode = mode

    def pounce(self, _event=None):
        self.cat_vy -= 7.0
        self.mood = "pounce"

    def update_motion(self):
        import math

        pointer_x, pointer_y = self.root.winfo_pointerxy()
        target_x = pointer_x - 54
        target_y = pointer_y + 42
        dx = target_x - self.cat_screen_x
        dy = target_y - self.cat_screen_y

        if self.mode == "mac":
            spring, damping, max_speed = 0.022, 0.88, 15.0
        else:
            spring, damping, max_speed = 0.04, 0.76, 19.0

        self.cat_vx = (self.cat_vx + dx * spring) * damping
        self.cat_vy = (self.cat_vy + dy * spring) * damping
        speed = math.hypot(self.cat_vx, self.cat_vy)
        if speed > max_speed:
            scale = max_speed / speed
            self.cat_vx *= scale
            self.cat_vy *= scale

        self.cat_screen_x += self.cat_vx
        self.cat_screen_y += self.cat_vy
        self.mood = "ready" if math.hypot(dx, dy) < 18 else "chasing"

        window_x = int(self.cat_screen_x - self.cat_x)
        window_y = int(self.cat_screen_y - self.cat_y)
        self.root.geometry(f"{self.window_width}x{self.window_height}+{window_x}+{window_y}")
        return pointer_x - window_x, pointer_y - window_y

    def draw_crosshair(self, x, y):
        import math

        color = "#7fe7c6" if self.mode == "mac" else "#8ec5ff"
        pulse = 2 + math.sin(self.frame * 0.2) * 1.2
        self.canvas.create_oval(x - 9 - pulse, y - 9 - pulse, x + 9 + pulse, y + 9 + pulse, outline=color, width=1)
        self.canvas.create_line(x - 20, y, x - 6, y, fill=color, width=1)
        self.canvas.create_line(x + 6, y, x + 20, y, fill=color, width=1)
        self.canvas.create_line(x, y - 20, x, y - 6, fill=color, width=1)
        self.canvas.create_line(x, y + 6, x, y + 20, fill=color, width=1)
        self.canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline="")

    def draw_cat(self, pointer_x):
        import math

        direction = 1 if pointer_x >= self.cat_x else -1
        s = 0.56
        speed = min(math.hypot(self.cat_vx, self.cat_vy), 18)
        run_cycle = self.frame * (0.15 + speed * 0.018)
        bounce = math.sin(run_cycle) * min(speed * 0.18, 4)
        squash = 1 + (0.12 if int(self.frame / 8) % 2 == 0 and speed > 4 else 0)
        tail_wave = math.sin(self.frame * 0.28) * 8

        x = self.cat_x
        y = self.cat_y + bounce
        body_w = 96 * s * squash
        body_h = 48 * s / squash
        fur = "#f2c572"
        shade = "#d99643"
        dark = "#29251f"
        pink = "#f5a0a5"

        tail_base_x = x - direction * 40 * s
        tail_base_y = y - 16 * s
        tail_tip_x = x - direction * (88 * s + tail_wave * 0.25)
        tail_tip_y = y - 54 * s + tail_wave
        self.canvas.create_line(tail_base_x, tail_base_y, tail_tip_x, tail_tip_y, fill=shade, width=7, smooth=True)
        self.canvas.create_line(tail_base_x, tail_base_y, tail_tip_x, tail_tip_y, fill=fur, width=4, smooth=True)

        leg_swing = math.sin(run_cycle) * min(speed * 0.42, 8)
        for leg_offset, phase in [(-28, 1), (-4, -1), (22, -1), (38, 1)]:
            foot_x = x + direction * leg_offset * s + direction * leg_swing * phase
            hip_x = x + direction * leg_offset * s
            self.canvas.create_line(hip_x, y + 20 * s, foot_x, y + 48 * s, fill=shade, width=4, capstyle=self.tk.ROUND)
            self.canvas.create_oval(foot_x - 7, y + 43 * s, foot_x + 7, y + 53 * s, fill=fur, outline=shade, width=1)

        self.canvas.create_oval(x - body_w / 2, y - body_h / 2, x + body_w / 2, y + body_h / 2, fill=fur, outline=shade, width=3)
        head_x = x + direction * 54 * s
        head_y = y - 28 * s
        self.canvas.create_polygon(head_x - direction * 32 * s, head_y - 16 * s, head_x - direction * 16 * s, head_y - 48 * s, head_x - direction * 2 * s, head_y - 14 * s, fill=fur, outline=shade, width=1)
        self.canvas.create_polygon(head_x + direction * 32 * s, head_y - 16 * s, head_x + direction * 16 * s, head_y - 48 * s, head_x + direction * 2 * s, head_y - 14 * s, fill=fur, outline=shade, width=1)
        self.canvas.create_oval(head_x - 36 * s, head_y - 38 * s, head_x + 36 * s, head_y + 28 * s, fill=fur, outline=shade, width=2)
        for eye_offset in [-14, 14]:
            eye_x = head_x + direction * eye_offset * s
            self.canvas.create_oval(eye_x - 3, head_y - 11, eye_x + 3, head_y - 3, fill=dark, outline="")
        self.canvas.create_polygon(head_x, head_y + 3, head_x - 4, head_y + 8, head_x + 4, head_y + 8, fill=pink, outline="")

    def tick(self):
        pointer_x, pointer_y = self.update_motion()
        self.canvas.delete("all")
        self.draw_crosshair(pointer_x, pointer_y)
        self.draw_cat(pointer_x)
        self.frame += 1
        self.root.after(20 if self.mode == "windows" else 16, self.tick)

    def run(self):
        self.root.mainloop()


def main():
    system = platform.system().lower()
    if system == "darwin":
        run_mac_cat()
    elif system == "windows":
        run_windows_cat()
    else:
        print("The desktop cat currently supports macOS and Windows.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
