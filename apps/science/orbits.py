"""Animação científica (Manim CE): órbitas keplerianas e queda em um buraco negro.

Renderizar:  uv run manim -qm apps/science/orbits.py KeplerOrbits
"""

import numpy as np
from manim import (
    BLACK,
    BLUE_C,
    DOWN,
    ORANGE,
    UP,
    WHITE,
    YELLOW,
    Create,
    Dot,
    FadeIn,
    ParametricFunction,
    Scene,
    Text,
    TracedPath,
    ValueTracker,
    VGroup,
    Write,
    always_redraw,
    config,
)

config.background_color = "#05060f"


class KeplerOrbits(Scene):
    def construct(self):
        title = Text("Segunda Lei de Kepler", font_size=40, color=WHITE).to_edge(UP)
        self.play(Write(title))
        a, e = 3.0, 0.6
        b = a * np.sqrt(1 - e**2)
        c = a * e
        orbit = ParametricFunction(
            lambda t: np.array([a * np.cos(t) - c, b * np.sin(t), 0]),
            t_range=[0, 2 * np.pi],
            color=BLUE_C,
            stroke_opacity=0.5,
        )
        star = (
            Dot(radius=0.18, color=YELLOW).set_glow_factor(1)
            if hasattr(Dot, "set_glow_factor")
            else Dot(radius=0.18, color=YELLOW)
        )
        self.play(FadeIn(star), Create(orbit))
        M = ValueTracker(0.0)  # anomalia média: avança uniformemente no tempo

        def position(mean_anomaly: float) -> np.ndarray:
            E = mean_anomaly
            for _ in range(8):  # resolve a equação de Kepler M = E - e sin E (Newton)
                E = E - (E - e * np.sin(E) - mean_anomaly) / (1 - e * np.cos(E))
            return np.array([a * np.cos(E) - c, b * np.sin(E), 0])

        planet = always_redraw(lambda: Dot(position(M.get_value()), radius=0.1, color=ORANGE))
        trail = TracedPath(planet.get_center, stroke_color=ORANGE, stroke_width=3, dissipating_time=1.2)
        speed = always_redraw(
            lambda: Text(f"distância ao Sol: {np.linalg.norm(position(M.get_value())):.2f} UA", font_size=26).to_edge(
                DOWN
            )
        )
        self.add(trail, planet, speed)
        self.play(M.animate.set_value(4 * np.pi), run_time=8, rate_func=lambda t: t)
        note = Text("Mais perto do Sol, mais rápido o planeta se move", font_size=28, color=YELLOW)
        self.play(FadeIn(VGroup(note).next_to(title, DOWN)))
        self.wait(1)
        _ = BLACK
