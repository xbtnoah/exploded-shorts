"""Style test: a Wi-Fi router on a side table, sliced open, sending waves.
Built only from engine.kit helpers, as Claude would for a new topic."""
from engine import kit
from engine.core import anchor, camera, empty, ground, mat, orbit, sun, world
from engine.kit import M


def build(p, seconds):
    world("sky_top", "wall", 0.9)
    sun((55, 0, 30), 3.0)
    ground("floor")

    # side table
    kit.rounded_box("Table top", (2.4, 1.5, 0.08), (0, 0, 0.9), M.painted("wood"))
    for x in (-1.05, 1.05):
        for y in (-0.6, 0.6):
            kit.tube("leg", 0.04, 0.86, (x, y, 0.45), "z", M.painted("dark"))

    # router body
    r = kit.rounded_box("Router", (1.4, 0.9, 0.22), (0, 0, 1.05), M.plastic("white"), hollow=0.03)
    kit.vents(r, "+z", rows=7, length=0.9, gap=0.08)
    kit.antenna_row(r, 4, height=0.55)
    kit.leds(r, "-y", n=5)
    kit.decal(r, "AX-7800  WI-FI 7", "-y", size=0.05, offset=(0.35, 0.03))
    kit.badge(r, "+z", r=0.09, offset=(0.48, 0.26))
    kit.screws(r, "+z", inset=0.09)

    # board inside, revealed by the cut
    board = kit.rounded_box("Board", (1.2, 0.72, 0.03), (0, 0.02, 0.985), M.pcb())
    for i, (x, y, w) in enumerate([(-0.3, 0.1, 0.22), (0.15, -0.12, 0.18), (0.35, 0.18, 0.12)]):
        kit.rounded_box(f"chip{i}", (w, w, 0.03), (x, y, 1.015), mat("chipm", "chip", 0.4))
    kit.rounded_box("Amplifier", (0.16, 0.1, 0.05), (-0.45, -0.2, 1.025), M.painted("copper"))

    kit.cutaway(r, plane="z", keep="-", at=1.12, animate=(0.5, 1.5))

    kit.wave_shells((0, 0.3, 1.3), n=4, r_max=3.2, t0=0.2, period=0.9, seconds=seconds)

    anchor("Amplifier", (-0.45, -0.2, 1.08))
    anchor("Antenna", (0.2, -0.34, 1.9))

    cam = camera(40)
    orbit(cam, (0, 0, 1.1), radius=3.0, height=2.2, start_deg=-70, end_deg=-100, t0=0, t1=seconds)
