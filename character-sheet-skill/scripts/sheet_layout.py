"""Section layout, verified swatches and neutral-gray presentation for a reference sheet."""
from __future__ import annotations

import base64
import hashlib
import io
import math
import re
import textwrap
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageCms, ImageStat, ImageFilter

from landscape_sheet import ORIGINS, landscape_board
from decisions import accepted, check_claim, resolved, words
from view_catalog import need


SECTION_ORDER = {
    "person": ("Full Body Turnaround", "Expression Sheet", "Micro-expressions", "Head Details",
               "Pose Sheet", "Hand Gestures", "Appearance Details", "Wardrobe and Accessories", "Head Turnaround", "Other Details"),
    "avatar": ("Turnaround", "Face and Expressions", "Pose and Movement", "Attachments and Details"),
    "object": ("Whole Object and Orientation", "Surface and Construction", "Condition and Marks"),
    "product": ("Product Views", "Operating States and Contents", "Construction and Controls", "Markings and Graphics"),
    "jewelry": ("Piece and Orientation", "Settings and Surface", "Fastenings and Connections", "Measurements"),
}


def section_for(plan, code, view, catalog):
    route = plan["route"]
    if plan["profile"] == "performance" and code == "rb-face-front" and not view.get("section"):
        return "Expression Sheet"
    section = view.get("section") or (catalog or {}).get("section")
    if section:
        if route == "person":
            section = {"Expressions": "Expression Sheet", "Pose Variations": "Pose Sheet"}.get(section, section)
        need(section in SECTION_ORDER[route], f"Choose a section belonging to the route: {code}")
        return section
    kind = (catalog or view)["kind"]
    if route == "person":
        if (catalog or {}).get("option") == "nails":
            return "Appearance Details"
        if (catalog or {}).get("option") == "garment":
            return "Wardrobe and Accessories"
        if code.startswith(("rb-face", "rp-eye", "rp-nose")):
            return "Head Details"
        if "hands" in code or "grip" in code:
            return "Hand Gestures"
        if "feet" in code or "wearable" in code:
            return "Wardrobe and Accessories"
        if code.startswith(("add-smile", "add-speaking")):
            return "Expression Sheet"
        if kind == "state":
            return "Pose Sheet"
        if kind == "detail":
            return "Other Details"
        return "Head Turnaround" if plan["profile"] == "portrait" else "Full Body Turnaround"
    if route == "avatar":
        if any(s in code for s in ("face-design", "facial-feature", "mouth", "speaking", "eyes-", "eye-design", "smiling", "surprised", "face-detail")):
            return "Face and Expressions"
        if kind == "state" or "grip" in code:
            return "Pose and Movement"
        return "Attachments and Details" if kind == "detail" else "Turnaround"
    if route == "object":
        if any(s in code for s in ("condition", "maker-mark", "identifying-detail")):
            return "Condition and Marks"
        return "Surface and Construction" if kind == "detail" else "Whole Object and Orientation"
    if route == "product":
        if any(s in code for s in ("label", "information-panel", "seal-detail")):
            return "Markings and Graphics"
        if kind == "state" or "interior" in code or "inside-" in code:
            return "Operating States and Contents"
        return "Construction and Controls" if kind == "detail" else "Product Views"
    if "measured-scale" in code:
        return "Measurements"
    if any(s in code for s in ("clasp", "suspension", "connection", "attachment", "pin-", "hinge", "catch-detail")):
        return "Fastenings and Connections"
    return "Settings and Surface" if kind == "detail" else "Piece and Orientation"


def hex_color(value):
    need(isinstance(value, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", value), "Provide a six-digit sRGB color")
    return tuple(bytes.fromhex(value[1:]))


def spec_value(entry):
    return "Omitted by agreement" if entry["status"] == "approved-omission" else entry["value"]


def spec_label(key):
    return key.replace("-", " ").capitalize()


def grouped_value(plan, keys):
    values = [spec_value(plan["specifications"][k]) for k in keys]
    return values[0] if len(keys) == 1 else " / ".join(
        f"{spec_label(k)} — {v}" for k, v in zip(keys, values))


def validate_presentation(plan, english):
    style = plan.get("presentation", {})
    need(isinstance(style, dict) and resolved(style.get("reply")), "Confirm the neutral gray background and presentation")
    style.setdefault("layout", "landscape")
    if style["layout"] == "landscape":
        style.setdefault("layout_version", 3)
    rgb = hex_color(style.get("background"))
    need(rgb[0] == rgb[1] == rgb[2] and 0 < rgb[0] < 255, "Choose a neutral gray background")
    if rgb[0] < 0xA8:
        need(accepted(style.get("alternate_gray_reply")) or style["background"].casefold() in style["reply"].casefold(),
             "Confirm the darker alternative explicitly or use the agreed light neutral gray")
    need(style.get("background_mode", "studio") in {"studio", "matched"}, "Choose studio or matched background mode")
    need(style["layout"] in {"landscape", "sectioned"}, "Choose a supported sheet layout")
    if "layout_version" in style:
        need(style.get("layout") == "landscape" and type(style["layout_version"]) is int
             and style["layout_version"] in {1, 2, 3}, "Choose a supported landscape layout version")
    if style.get("layout_version") != 3:
        need(resolved(style.get("layout_reply")), "Record the owner's explicit alternative layout choice")
    captions = style.get("captions", {})
    need(isinstance(captions, dict) and captions.keys() <= set(plan["approved_views"]), "Link short captions to approved views")
    for code, label in captions.items():
        english(label, f"{code} sheet caption")
    if "specification_groups" in style:
        groups = style["specification_groups"]
        need(style.get("layout") == "landscape" and isinstance(groups, list) and groups,
             "Provide a nonempty grouped landscape specifications table")
        used = set()
        for group in groups:
            need(isinstance(group, dict), "Provide a basis and rows for every specification group")
            english(group.get("basis"), "public specification basis")
            need(isinstance(group.get("rows"), list) and group["rows"], "Supply the rows for every specification group")
            for entry in group["rows"]:
                need(isinstance(entry, dict), "Provide a label, value and fields for every specification row")
                english(entry.get("label"), "specification label")
                keys = entry.get("fields")
                need(isinstance(keys, list) and keys and all(isinstance(k, str) for k in keys)
                     and len(keys) == len(set(keys)) and used.isdisjoint(keys), "Map each specification field once")
                used.update(keys)
        pixel_keys = {v["pixel_spec"] for v in plan["views"].values()}
        need(used == set(plan["specifications"]) - pixel_keys, "Cover all non-pixel specification fields in the grouped table")
        for group in groups:
            for entry in group["rows"]:
                value = grouped_value(plan, entry["fields"])
                need(entry.get("value", value) == value, "Use only approved specification values in the table")
                if len(entry["fields"]) == 1:
                    name = spec_label(entry["fields"][0])
                    need(entry["label"].replace("-", " ").casefold() == name.casefold(),
                         f"Use the matching specification label: {name}")
                entry["value"] = value
    english(style.get("overview"), "subject overview")
    palette = style.get("palette")
    need(isinstance(palette, list), "Record an evidence-based palette or an agreed omission")
    if not palette:
        need(accepted(style.get("palette_omission_reply"), omission=True), "Confirm omission of undocumented subject swatches")
    labels = set()
    for swatch in palette:
        english(swatch.get("label"), "palette label")
        label = swatch["label"].casefold()
        need(label not in labels, "A palette role is repeated")
        labels.add(label)
        hex_color(swatch.get("hex"))
        basis = swatch.get("basis")
        if basis == "image sample":
            need(swatch.get("view") in plan["approved_views"], "Link the swatch to a delivered view")
        elif basis == "specified color":
            if "reference" in swatch:
                check_claim(plan, swatch, swatch["label"])
            else:
                need(resolved(swatch.get("reply")), "Record the source or owner's answer for a specified swatch")
        else:
            raise ValueError("Distinguish image samples from specified colors")


def point(value, size):
    return (isinstance(value, list) and len(value) == 2 and
            all(type(n) is int and 0 <= n < limit for n, limit in zip(value, size)))


@lru_cache(maxsize=12)
def srgb_profile(profile_bytes):
    source = ImageCms.ImageCmsProfile(io.BytesIO(profile_bytes))
    # Check the transform, including transfer curves. The display name alone can be misleading.
    steps = (0, 8, 24, 48, 80, 112, 144, 176, 208, 240, 255)
    colors = [(r, g, b) for r in steps for g in steps for b in steps]
    samples = Image.new("RGB", (len(colors), 1))
    samples.putdata(colors)
    transformed = ImageCms.profileToProfile(samples, source, ImageCms.createProfile("sRGB"),
                                            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode="RGB")
    return all(hi <= 2 for _, hi in ImageChops.difference(samples, transformed).getextrema())


def require_srgb(image, code):
    message = f"Convert the working image to sRGB before review: {code}"
    need(image.mode in {"RGB", "RGBA", "L", "LA", "P"}, message)
    profile = image.info.get("icc_profile")
    if profile:
        try:
            need(srgb_profile(profile), message)
        except (OSError, ImageCms.PyCMSError) as exc:
            raise ValueError(message) from exc
    elif "srgb" not in image.info:
        if "gamma" in image.info:
            need(abs(image.info["gamma"]-0.45455) < .01, message)
        if "chromaticity" in image.info:
            standard = (.3127, .3290, .64, .33, .30, .60, .15, .06)
            actual = image.info["chromaticity"]
            need(len(actual) == 8 and all(abs(a-b) < .002 for a, b in zip(actual, standard)), message)


def check_gray_field(image, gray, mode, probes, code, whole_subject, *, closeup=False):
    width, height = image.size
    radius = max(1, min(5, min(width, height)//100))

    def clean(x, y):
        patch = image.crop((max(x-radius, 0), max(y-radius, 0), min(x+radius+1, width), min(y+radius+1, height)))
        if mode == "matched":
            return all(low == high == gray[0] for low, high in patch.getextrema())
        median = ImageStat.Stat(patch).median
        return max(median)-min(median) <= 8 and all(abs(v-gray[0]) <= 14 for v in median)

    supplied = probes is not None
    if not supplied:
        probes = [[int((width-1)*fx), int((height-1)*fy)] for fx in (.025, .975) for fy in (.025, .975)]
    need(isinstance(probes, list) and len(probes) >= 2 and all(point(p, image.size) for p in probes),
         f"Identify separate empty gray background patches: {code}")
    hits = [(x, y) for x, y in probes if clean(x, y)]
    message = f"Independent image lacks separated patches of the agreed neutral gray: {code}"
    if supplied:
        need(len(hits) == len(probes), f"Check every marked patch of agreed neutral gray: {code}")
    need(any(math.dist(a, b) >= min(width, height)*.20 for a in hits for b in hits), message)

    # Test the field inside the frame as well. A matching floor or four painted corners
    # must not certify a different backdrop. Ignore foreground and soft contact shadows.
    grid = [(round((width-1)*fx), round((height-1)*fy)) for fx in (.07, .16, .28, .50, .72, .84, .93)
            for fy in (.08, .22, .38, .62, .78, .92)]
    inside = {(x, y) for x, y in hits if .05*width <= x <= .95*width and .05*height <= y <= .95*height}
    inside.update((x, y) for x, y in grid if clean(x, y))

    def distributed(points):
        if len(set(points)) < 3:
            return False
        xs, ys = zip(*points)
        return (max(xs)-min(xs) >= .24*(width-1) and max(ys)-min(ys) >= .24*(height-1)
                and (not whole_subject or (min(ys) <= .4*height and max(ys) >= .6*height)))

    if distributed(inside) and any(.14*width <= x <= .86*width and .14*height <= y <= .86*height for x, y in inside):
        return
    if closeup and supplied:
        # A macro may expose only one strip. Corroborate the manual samples with
        # clean interior patches spanning a substantial part of that strip.
        for axis, length in enumerate((width, height)):
            positions = [p[axis] for p in inside]
            if (len(set(inside)) >= 3 and max(positions)-min(positions) >= .36*length
                    and any(.25*length <= v <= .75*length for v in positions)):
                return
    # A tight silhouette can leave genuine background only in narrow side gaps.
    # Require explicit distributed samples including two away from the image corners.
    side_gaps = {(x, y) for x, y in hits if .25*width <= x <= .75*width or .25*height <= y <= .75*height}
    need(supplied and len(hits) == len(probes) and distributed(hits) and len(side_gaps) >= 2, message)


def check_inner_field(image, gray, mode, code, whole_subject, view, master_hash, human):
    """Look past a painted frame. Isolated edge noise cannot expand the scene bounds."""
    diff = ImageChops.difference(image, Image.new("RGB", image.size, gray))
    red, green, blue = diff.split()
    mask = ImageChops.lighter(red, ImageChops.lighter(green, blue)).point(lambda n: 255 if n > 14 else 0)
    if not mask.getbbox():
        need(diff.getbbox(), f"Empty gray image: {code}")
        return
    inner = mask.filter(ImageFilter.MinFilter(3))
    bounds = inner.getbbox()
    if not bounds:
        return
    left, top, right, bottom = bounds
    if left <= 1 or top <= 1 or right >= image.width-1 or bottom >= image.height-1:
        return
    if not all(inner.getpixel((x, y)) for x in (left, right-1) for y in (top, bottom-1)):
        return
    # A true rectangular object and a rectangular photograph can share a silhouette.
    # Require a per-file observation for the exception, never a global skip switch.
    observation = view.get("rectangular_subject", {})
    if not human and observation.get("sha256") == master_hash and words(observation.get("edge_observation")):
        return
    check_gray_field(image.crop(bounds), gray, mode, None, code, whole_subject)


def check_master_presentation(plan, code, view, raw, native, native_region, catalog_row):
    """Check agreed background patches, exact native insets and swatch sample coordinates."""
    gray = hex_color(plan["presentation"]["background"])
    with Image.open(io.BytesIO(raw)) as opened:
        require_srgb(opened, code)
        if "A" in opened.getbands() or "transparency" in opened.info:
            need(opened.convert("RGBA").getchannel("A").getextrema() == (255, 255), f"Flatten transparency onto gray: {code}")
        image = opened.convert("RGB")
    width, height = image.size
    pixel_hash = hashlib.sha256(image.tobytes()).hexdigest()
    content = view.get("content_box")
    mode = plan["presentation"].get("background_mode", "studio")
    kind = (catalog_row or view).get("kind")
    section = section_for(plan, code, view, catalog_row)
    whole_subject = section in {"Full Body Turnaround", "Pose Sheet"} or (kind == "angle" and plan["route"] != "person")
    human_silhouette = plan["route"] == "person" and (
        kind in {"angle", "state"} or code.startswith(("rb-face-", "hp-face-")) or
        section in {"Hand Gestures", "Pose Sheet", "Expression Sheet", "Micro-expressions"})
    if content is not None:
        need(isinstance(content, list) and len(content) == 4 and all(type(n) is int for n in content),
             f"Invalid native inset: {code}")
        left, top, w, h = content
        x, y, sw, sh = native_region
        need(0 < left and 0 < top and left+w < width and top+h < height and (w, h) == (sw, sh),
             f"Keep the entire native inset at 1:1 with gray on four sides: {code}")
        with Image.open(native) as source:
            require_srgb(source, code)
            source_rgb = source.crop((x, y, x+sw, y+sh)).convert("RGB")
        expected = Image.new("RGB", image.size, gray)
        expected.paste(source_rgb, (left, top))
        need(ImageChops.difference(image, expected).getbbox() is None, f"Native inset or gray surround differs: {code}")
        # A true flat work or subject-filled detail may have no background of its own.
        # A portrait, gesture, stance or other whole view still has to pass inside its mount.
        if plan["profile"] != "one-sided-artwork" and (kind != "detail" or human_silhouette):
            probes = view.get("background_points")
            if probes is not None:
                need(isinstance(probes, list) and all(point(p, image.size) for p in probes),
                     f"Identify empty patches inside the native inset: {code}")
                probes = [[px-left, py-top] for px, py in probes]
            check_gray_field(source_rgb, gray, mode, probes, code, whole_subject)
            check_inner_field(source_rgb, gray, mode, code, whole_subject, view, hashlib.sha256(raw).hexdigest(),
                              plan["route"] == "person")
    else:
        check_gray_field(image, gray, mode, view.get("background_points"), code, whole_subject,
                         closeup=kind == "detail" and not human_silhouette)
        check_inner_field(image, gray, mode, code, whole_subject, view, hashlib.sha256(raw).hexdigest(),
                          plan["route"] == "person")
    for swatch in plan["presentation"]["palette"]:
        if swatch["basis"] == "image sample" and swatch["view"] == code:
            xy = swatch.get("xy")
            need(point(xy, image.size) and image.getpixel(tuple(xy)) == hex_color(swatch["hex"]),
                 f"Swatch differs from the decoded image sample: {swatch['label']}")
    return content, pixel_hash


def public_presentation(plan):
    style = plan["presentation"]
    public = {k: style[k] for k in ("layout", "layout_version", "captions") if k in style}
    if "specification_groups" in style:
        public["specification_groups"] = [
            {"basis": group["basis"], "rows": [
                {k: row[k] for k in ("label", "value", "fields")} for row in group["rows"]]}
            for group in style["specification_groups"]]
    return {**public,
            "background": style["background"], "background_mode": style.get("background_mode", "studio"),
            "overview": style["overview"],
            "palette": [{k: s[k] for k in (("label", "hex", "basis", "view", "xy") if s["basis"] == "image sample"
                                           else ("label", "hex", "basis"))} for s in style["palette"]]}


def specification_rows(plan, rows):
    if plan["route"] == "person":
        lock = plan["_identity"]
        yield "Appearance record", lock["appearance_id"], "Locked Character Identity"
        yield "Appearance", lock["appearance"], "Photographic references"
        yield "Wardrobe variant", lock["wardrobe"], plan["variant"]
    sources = {"documented": "Documented", "user-specified": "Owner specified",
               "approved-proposal": "Approved proposal", "approved-omission": "Approved omission"}
    pixel_keys = {v["pixel_spec"] for v in plan["views"].values()}
    for key, entry in plan["specifications"].items():
        if key in pixel_keys:
            continue
        yield spec_label(key), spec_value(entry), entry.get("basis_label", sources[entry["status"]])
    sizes = sorted({tuple(r["pixels"]) for r in rows})
    yield "Independent image sizes", " / ".join(f"{w} x {h} px" for w, h in sizes), "Verified files"
    yield "Studio background", plan["presentation"]["background"] + " sRGB", "Approved presentation"


def performance_layout(groups, x0, y, width, rect, text, notes):
    """Keep turnarounds, acting poses and the shared neutral portrait directly comparable."""
    data = dict(groups)
    families = [
        ("Full Body Turnaround", "Expression Sheet"), ("Micro-expressions", "Head Details"),
        ("Pose Sheet", "Hand Gestures"), ("Wardrobe and Accessories",),
    ]
    if all(len(data.get(k, [])) <= 2 for k in ("Pose Sheet", "Hand Gestures", "Wardrobe and Accessories")):
        families[2:] = [("Pose Sheet", "Hand Gestures", "Wardrobe and Accessories")]
    listed = {k for band in families for k in band}
    families.extend((k,) for k in data if k not in listed)
    positions = {}
    number = 0
    for band in families:
        names = [name for name in band if name in data]
        if not names:
            continue
        gap = 18
        room = width - gap * (len(names) - 1)
        widths = [room // len(names)] * len(names)
        if len(names) == 2 and names[0] in {"Full Body Turnaround", "Micro-expressions"}:
            first_width = round(room * .535)
            widths = [first_width, room - first_width]
        else:
            widths[-1] += room - sum(widths)
        blocks = []
        for name, block in zip(names, widths):
            items = data[name]
            cap = 4 if name in {"Full Body Turnaround", "Micro-expressions"} else 3
            if len(names) == 1:
                cap = 6
            cols = min(len(items), cap)
            tile = (block - 20) // cols
            lines = math.ceil(len(items) / cols)
            ratio = 1.33 if name in {"Full Body Turnaround", "Pose Sheet"} else .92
            preferred_h = min(round(tile * ratio), round(width * .225))
            blocks.append((name, block, items, cols, tile, lines, preferred_h))
        heading = 83 if any(n in notes for n in names) else 60
        caption = 85
        band_h = max(heading + lines * (preferred_h + caption) + 8 for *_, lines, preferred_h in blocks)
        x = x0
        for name, block, items, cols, tile, lines, _ in blocks:
            number += 1
            rect(x, y, block, band_h, "#fafafa", "#bdbdbd")
            text(x + 13, y + 38, f"{number}. {name}", 30, True, **{"data-heading": name})
            if name in notes:
                text(x + 14, y + 64, notes[name], 18)
            tile_h = (band_h - heading - 8) // lines - caption
            for i, row in enumerate(items):
                line, col = divmod(i, cols)
                filled = min(cols, len(items) - line * cols)
                left = x + (block - filled * tile) // 2 + col * tile
                positions[row["id"]] = (left, y + heading + line * (tile_h + caption), tile, tile_h)
            x += block + gap
        y += band_h + gap
    return positions, y


def make_board(plan, rows, assets, profile_label, level_label):
    if plan["presentation"].get("layout") == "landscape":
        return landscape_board(plan, rows, assets, profile_label, level_label,
                               SECTION_ORDER[plan["route"]], list(specification_rows(plan, rows)))
    ordered = [(name, [r for r in rows if r["section"] == name]) for name in SECTION_ORDER[plan["route"]]]
    groups = [(name, items) for name, items in ordered if items]
    cell = max(292, max(len(Path(r["file"]).name)*7 + 34 for r in rows),
               max(len(r["title"])*10 + 22 for r in rows))
    margin, gap = 28, 16
    lanes = 3 if plan["profile"] == "performance" and len(rows) >= 20 else 2
    half = cell * lanes + 28
    width = 2*half + gap + 2*margin
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", lang="en", width=str(width))
    ET.SubElement(svg, "title").text = plan["title"]

    def rect(x, y, w, h, color, stroke=None):
        attrs = dict(x=str(x), y=str(y), width=str(w), height=str(h), fill=color)
        if stroke:
            attrs["stroke"] = stroke
        return ET.SubElement(svg, "rect", attrs)

    def text(x, y, value, size=17, bold=False, fill="#252729", anchor="start", **attrs):
        n = ET.SubElement(svg, "text", x=str(x), y=str(y), fill=fill, attrib={
            "font-family": "Arial, sans-serif", "font-size": str(size), "font-weight": "bold" if bold else "normal",
            "text-anchor": anchor, **attrs})
        n.text = value
        return n

    def paragraph(x, y, line, max_width, size=17, bold=False):
        for part in textwrap.wrap(line, width=max(12, int(max_width/(size*.79)))):
            text(x, y, part, size, bold)
            y += size+8
        return y

    backdrop = rect(0, 0, width, 1, "#ededed")
    y = paragraph(margin, 52, plan["title"], width-2*margin, 34, True)
    y = paragraph(margin, y+1, f"{profile_label}  /  {level_label}  /  {len(rows)} individual views  /  {plan['version']}", width-2*margin, 21)
    y = paragraph(margin, y, f"Subject: {plan['subject']}   |   Variant: {plan['variant']}   |   Purpose: {plan['purpose']}",
                  width-2*margin, 15)
    y = paragraph(margin, y, "Intended use: "+plan["intended_use"], width-2*margin, 15) + 10
    positions = {}
    gray = plan["presentation"]["background"]
    notes = {}
    if plan["profile"] == "performance" and any(r["id"] == "rb-face-front" and r["section"] == "Head Details" for r in rows):
        notes["Expression Sheet"] = "Neutral reference: Face Front / rb-face-front in Head Details"
    elif plan["profile"] == "performance" and any(r["id"] == "rb-face-front" for r in rows):
        notes["Expression Sheet"] = "Face Front is the shared neutral reference."
    if plan["profile"] == "performance":
        positions, y = performance_layout(groups, margin, y, width - 2*margin, rect, text, notes)
        groups = []
    first = 0
    while first < len(groups):
        pair = groups[first:first+2]
        # A long turnaround and one small companion are easier to inspect in consecutive full rows.
        if len(pair) == 2 and len(pair[0][1]) >= 6 and len(pair[1][1]) <= 2:
            pair = pair[:1]
        full = len(pair) == 1
        block_w = width-2*margin if full else half
        blocks = []
        for section, items in pair:
            cols = min(len(items), lanes*2 if full else lanes)
            tile_w = (block_w-24)//cols
            aspect = .99 if section == "Full Body Turnaround" else .76
            tile_h = round(min(cell*1.35, tile_w*aspect))
            height = 60+(23 if section in notes else 0)+math.ceil(len(items)/cols)*(tile_h+85)
            blocks.append((section, items, cols, tile_w, tile_h, height))
        band_h = max(b[-1] for b in blocks)
        for side, (section, items, cols, tile_w, tile_h, height) in enumerate(blocks):
            x = margin+side*(half+gap)
            if len(items) == 1 and not full:
                # Use the available height for the artwork or face anchor opposite a detail grid.
                headroom = 145+(23 if section in notes else 0)
                tile_h = min(band_h-headroom, tile_w+cell//2)
                height = tile_h+headroom
            rect(x, y, block_w, height, "#fafafa", "#bdbdbd")
            text(x+14, y+32, f"{first+side+1}. {section}", 23, True, **{"data-heading": section})
            if section in notes:
                text(x+14, y+53, notes[section], 15)
            for i, row in enumerate(items):
                left = x+12+(i%cols)*tile_w
                upper = y+47+(23 if section in notes else 0)+(i//cols)*(tile_h+85)
                positions[row["id"]] = (left, upper, tile_w, tile_h)
        y += band_h+gap
        first += len(blocks)
    for r in rows:
        cx, upper, tile_w, tile_h = positions[r["id"]]
        rect(cx+3, upper, tile_w-6, tile_h, gray)
        mime, raw = assets[r["file"]]
        ET.SubElement(svg, "image", x=str(cx+3), y=str(upper), width=str(tile_w-6), height=str(tile_h),
                      href="data:"+mime+";base64,"+base64.b64encode(raw).decode("ascii"),
                      preserveAspectRatio="xMidYMid meet", attrib={"data-view": r["id"], "data-section": r["section"]})
        x = cx+tile_w//2
        base = upper+tile_h
        text(x, base+20, r["title"], 17, True, anchor="middle")
        text(x, base+38, r["id"], 13, anchor="middle")
        filename = Path(r["file"]).name
        label_size = min(12, (tile_w-15)/(max(1,len(filename))*.60))
        text(x, base+54, filename, round(label_size, 2), anchor="middle")
        w, h = r["pixels"]
        text(x, base+70, f"{w} x {h} px  /  {ORIGINS[r['origin']]}  /  {r['evidence']}", 12, anchor="middle")

    y += 19
    text(margin, y, "Overview", 23, True)
    y = paragraph(margin, y+30, plan["presentation"]["overview"], width-2*margin) + 12
    text(margin, y, "Color Palette", 22, True)
    y += 14
    swatches = public_presentation(plan)["palette"]
    if swatches:
        slots = min(6 if width >= 1700 else 5, len(swatches))
        stride = (width-2*margin)//slots
        for i in range(0, len(swatches), slots):
            ends = []
            for j, swatch in enumerate(swatches[i:i+slots]):
                x = margin+j*stride
                rect(x, y, stride-14, 23, swatch["hex"], "#a2a2a2")
                line = paragraph(x, y+43, swatch["label"], stride-20, 15, True)
                text(x, line, swatch["hex"]+" / "+swatch["basis"], 14)
                ends.append(line)
            y = max(ends)+26
    else:
        y = paragraph(margin, y+13, "Subject swatches omitted by agreement.", width-2*margin) + 13
    y = paragraph(margin, y+6, f"Studio background: {gray} / sRGB", width-2*margin, 16) + 12
    text(margin, y, "Specifications", 22, True)
    y += 15
    table_w = width - 2*margin
    columns = (round(table_w*.19), round(table_w*.63))
    widths = (*columns, table_w-sum(columns))
    for index, fields in enumerate([("Property", "Value / description", "Basis"), *specification_rows(plan, rows)]):
        size = 17
        lines = [textwrap.wrap(value, width=max(10, int((w-26)/(size*.72)))) for value, w in zip(fields, widths)]
        row_h = 13 + 23*max(len(group) for group in lines)
        x = margin
        for w, group in zip(widths, lines):
            fill = "#404345" if index == 0 else ("#f7f7f7" if index%2 else "#e9e9e9")
            rect(x, y, w, row_h, fill, "#bdbdbd")
            for i, line in enumerate(group):
                text(x+12, y+24+23*i, line, size, index == 0 or x == margin,
                     fill="#ffffff" if index == 0 else "#222426",
                     **{"data-spec-row": str(index)})
            x += w
        y += row_h
    y += 24
    for feature, match in sorted(plan.get("covered_by", {}).items()):
        y = paragraph(margin, y, f"{feature} is shown in {match['view']}", width-2*margin)
    if plan.get("omitted_views"):
        y = paragraph(margin, y, "Agreed omissions: "+", ".join(sorted(plan["omitted_views"])), width-2*margin)
    if "credit" in plan:
        y = paragraph(margin, y, "Credit: "+plan["credit"], width-2*margin, 14)
    height = y+margin
    backdrop.set("height", str(height))
    svg.set("height", str(height))
    svg.set("viewBox", f"0 0 {width} {height}")
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)
