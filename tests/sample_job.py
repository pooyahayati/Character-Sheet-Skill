"""Create a fictional, dimensioned speaker job. All approvals here are test data."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


ANGLES = {
    "dv-device-front": ("Device Front", 0, 0),
    "dv-device-back": ("Device Back", 180, 0),
    "dv-front-three-quarter": ("Front Three-Quarter", 34, 17),
}


def render_speaker(path, azimuth, elevation, pixels, background="#D6D6D6"):
    # Shared physical coordinates in millimeters. The case is 140 x 94 x 76.
    a, e = math.radians(azimuth), math.radians(elevation)
    ca, sa, ce, se = math.cos(a), math.sin(a), math.cos(e), math.sin(e)
    eye = (sa*ce, se, ca*ce)
    image = Image.new("RGB", (pixels, pixels), background)
    draw = ImageDraw.Draw(image)

    def project(x, y, z):
        k = pixels / 205
        return (pixels/2 + k*(ca*x-sa*z), pixels/2 - k*(-sa*se*x+ce*y-ca*se*z))

    faces = [
        ("front", (0, 0, 1), 70, 47, "#ede6d6", lambda u,v: (u,v,38)),
        ("back", (0, 0, -1), 70, 47, "#e0d9c9", lambda u,v: (-u,v,-38)),
        ("control", (1, 0, 0), 38, 47, "#b8b09f", lambda u,v: (70,v,-u)),
        ("left", (-1, 0, 0), 38, 47, "#d7cebc", lambda u,v: (-70,v,u)),
        ("top", (0, 1, 0), 70, 38, "#f1ecdf", lambda u,v: (u,47,-v)),
        ("base", (0, -1, 0), 70, 38, "#aaa291", lambda u,v: (u,-47,v)),
    ]
    for face, normal, half_w, half_h, color, coords in faces:
        if sum(n*d for n, d in zip(normal, eye)) < 0.0001:
            continue

        def polygon(points, fill):
            draw.polygon([project(*coords(u, v)) for u, v in points], fill=fill)

        def rect(x, y, w, h, fill):
            polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h)], fill)

        def disc(x, y, radius, fill):
            points = [(x+radius*math.cos(i*math.tau/64), y+radius*math.sin(i*math.tau/64)) for i in range(64)]
            polygon(points, fill)

        rect(-half_w, -half_h, 2*half_w, 2*half_h, color)
        if face == "front":
            disc(-18, 0, 35, "#373a36")
            disc(-18, 0, 32.5, "#60665d")
            for x in range(-28, 29, 4):
                for y in range(-28, 29, 4):
                    if x*x + y*y < 29*29:
                        disc(-18+x, y, 1.05, "#292f2b")
            disc(39, 5, 11, "#a8532c")
            disc(39, 5, 8.8, "#cb7545")
            rect(38.4, 8.5, 1.2, 4.4, "#412e22")
        elif face == "control":
            rect(-14, 2, 28, 8, "#514b42")
            rect(-12.7, 3.3, 25.4, 5.4, "#ca7446")
        elif face == "back":
            rect(-14, -12, 28, 8, "#464740")
            rect(-10, -10.2, 20, 4.4, "#242720")
            for x in (-58, 58):
                for y in (-36, 36):
                    disc(x, y, 2.3, "#656458")
                    rect(x-1.3, y-.27, 2.6, .54, "#343831")
        elif face == "top":
            disc(43, -19, 3.2, "#56574e")
            disc(43, -19, 2.0, "#c87443")
    image.save(path, "PNG")


def create_job(root: Path, pixels=2400):
    (root/"masters").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(__file__, root/"model.py")
    values = {"size": "Desk model S", "dimensions": "140 x 94 x 76 mm (width x height x depth)",
              "color": "Ivory enclosure, gray grille and amber controls", "finish": "Matte",
              "material": "Fictional coated enclosure", "orientation": "Grille at the front",
              "product-state": "Assembled and inactive", "model-variant": "Test speaker S, ivory"}
    plan = {"subject": "fixture-speaker", "level_subject": "fixture-speaker", "variant": "ivory", "version": "v02",
            "title": "Desk Speaker Study", "route": "product", "profile": "device", "purpose": "documentary",
            "intended_use": "Fictional geometry demonstration", "activities": [], "level": "Essential",
            "level_reply": "Essential", "scope_source": "Fixture selects the three catalog angles.",
            "references": {"model": "Dimensioned procedural fixture model"},
            "technical_checks": {"model": {"kind": "model", "file": "model.py", "revision": "Study 2",
                                           "shows": list(ANGLES), "coverage_note": "All three camera angles use this model.",
                                           "sides_verified": True}},
            "presentation": {"background": "#D6D6D6", "reply": "Simulated owner selects light gray.",
                             "overview": "An ivory desktop speaker with a large grille and one amber dial.",
                             "palette": [{"label": "Dial finish", "hex": "#CB7545", "basis": "specified color",
                                          "reference": "model"}]},
            "specifications": {k: {"status": "documented", "value": v, "reference": "model"} for k, v in values.items()},
            "approved_views": list(ANGLES), "views": {}}
    plan["specifications"]["master-pixels"] = {"status": "user-specified", "value": [pixels, pixels],
                                               "reply": "Fixture chooses this native output size."}
    for code, (title, az, el) in ANGLES.items():
        file = f"masters/{code}.png"
        render_speaker(root/file, az, el, pixels)
        plan["views"][code] = {"title": title, "visible_side": title, "master": file, "native_source": file,
                               "pixel_spec": "master-pixels", "origin": "render", "evidence": "documented",
                               "references": ["model"]}
        if az in (0, 180) and el == 0:
            # The perpendicular projection of the enclosure is an actual rectangle.
            with Image.open(root/file) as image:
                field = Image.new("RGB", image.size, plan["presentation"]["background"])
                bounds = ImageChops.difference(image, field).getbbox()
            x, y = (int(pixels*(.5 - half/205)) for half in (70, 47))
            if not bounds or max(abs(a-b) for a, b in zip(bounds, (x, y, pixels-x, pixels-y))) > 1:
                raise ValueError(f"Enclosure projection mismatch: {code}")
            plan["views"][code]["rectangular_subject"] = {
                "sha256": hashlib.sha256((root/file).read_bytes()).hexdigest(),
                "edge_observation": f"The four edges at {bounds} match the 140 x 94 mm enclosure projection."}
    path = root/"plan.json"
    path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return path


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    print(create_job(cli.parse_args().directory))
