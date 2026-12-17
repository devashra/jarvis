from manim import *

config.pixel_width = 480
config.pixel_height = 480
config.frame_width = 4.8
config.frame_height = 4.8
config.frame_rate = 30
config.background_opacity = 0.0

CYAN = ManimColor("#4fe3ff")
ORANGE = ManimColor("#ffb347")


class Dial(Scene):
    def construct(self):
        R = 1.85
        ticks = VGroup()
        for i in range(60):
            a = PI / 2 - i * TAU / 60
            long = i % 5 == 0
            inner = R - (0.26 if long else 0.13)
            ticks.add(Line(inner * np.array([np.cos(a), np.sin(a), 0]), R * np.array([np.cos(a), np.sin(a), 0]),
                           stroke_width=5 if long else 2.5, color=WHITE, stroke_opacity=0.9 if long else 0.5))
        base = Circle(radius=R + 0.12, stroke_width=3, color=WHITE, stroke_opacity=0.35)
        p = ValueTracker(0.0001)

        def arc():
            ang = -TAU * 38.2 / 60 * p.get_value()
            col = interpolate_color(CYAN, ORANGE, p.get_value())
            glow = Arc(radius=R + 0.12, start_angle=PI / 2, angle=ang, stroke_width=26, color=col, stroke_opacity=0.25)
            main = Arc(radius=R + 0.12, start_angle=PI / 2, angle=ang, stroke_width=10, color=col)
            tip = Dot(point=(R + 0.12) * np.array([np.cos(PI / 2 + ang), np.sin(PI / 2 + ang), 0]), radius=0.11, color=WHITE)
            return VGroup(glow, main, tip)

        hand = always_redraw(arc)
        self.add(base, ticks, hand)
        self.wait(34 / 30)
        self.play(p.animate.set_value(1.0), run_time=98 / 30, rate_func=linear)
        self.wait(18 / 30)
