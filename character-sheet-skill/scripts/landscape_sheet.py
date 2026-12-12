"""Landscape reference sheet with a large, evidence-labeled specifications column."""
import base64
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import ImageFont


INK = "#172725"
MUTED = "#495956"
ACCENT = "#245D54"
PAPER = "#FAFBF9"
LINE = "#BDCAC5"
FONT = "Arial, Helvetica, sans-serif"
ORIGINS = {"generated": "AI-generated", "photograph": "Photograph", "video-frame": "Video frame",
           "render": "Render", "artwork": "Artwork"}


@lru_cache(maxsize=32)
def face(size, bold):
    names = ("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return None


@lru_cache(maxsize=4096)
def measure(value, size, bold=False):
    font = face(size, bold)
    return font.getlength(value) if font else len(value) * size * .72


def wrap(value, width, size, bold=False):
    """Wrap public copy by measured width, retaining hyphens and every ID character."""
    lines = []
    remaining = value
    while remaining and measure(remaining, size, bold) > width:
        low, high = 1, len(remaining)
        while low < high:
            mid = (low + high + 1) // 2
            if measure(remaining[:mid], size, bold) <= width:
                low = mid
            else:
                high = mid - 1
        segment = remaining[:low+1]
        cut = segment.rfind(" ", 0, low+1)
        if cut <= 0:
            cut = remaining.rfind("-", 0, low) + 1 or low
        lines.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        lines.append(remaining)
    return lines


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items()})


def box(parent, x, y, w, h, color):
    return element(parent, "rect", x=x, y=y, width=w, height=h, fill=color)


def label(parent, x, baseline, value, size=17, *, bold=False, color=INK, anchor="start", **metadata):
    node = element(parent, "text", x=x, y=baseline, fill=color, **{
        "font-family": FONT, "font-size": size, "font-weight": "bold" if bold else "normal",
        "text-anchor": anchor, **metadata})
    node.text = value
    return node


def lines_at(parent, lines, x, y, size, leading, **style):
    for line in lines:
        label(parent, x, y+size, line, size, **style)
        y += leading
    return y


def filename_pattern(rows):
    patterns = set()
    for row in rows:
        filename = Path(row["file"]).name
        stem, sep, tail = filename.rpartition("__" + row["id"])
        if not sep or not tail.startswith(("-estimate__", "__")):
            return None
        patterns.add(stem + "__{view-code}" + tail)
    return patterns.pop() if len(patterns) == 1 else None


def captions(plan, row, tile_width, shared_name):
    title = plan["presentation"].get("captions", {}).get(row["id"], row["title"])
    names = wrap(title, tile_width-10, 16, True)
    ids = wrap(row["id"], tile_width-10, 12)
    filename = [] if shared_name else wrap(Path(row["file"]).name, tile_width-10, 12)
    return names, ids + filename


def band_groups(section_order, rows, performance):
    sections = {s: [r for r in rows if r["section"] == s] for s in section_order}
    sections = {s: items for s, items in sections.items() if items}
    if performance:
        bands = [("Full Body Turnaround",), ("Expression Sheet", "Head Details"),
                 ("Pose Sheet", "Hand Gestures"), ("Wardrobe and Accessories",), ("Micro-expressions",)]
    else:
        bands = [tuple(list(sections)[i:i+2]) for i in range(0, len(sections), 2)]
    result = []
    for band in bands:
        current = [(name, sections.pop(name)) for name in band if name in sections]
        if current:
            result.append(current)
    result.extend([(name, items)] for name, items in sections.items())
    return result


def view_block(svg, plan, items, name, x, y, width, shared_name, images, mixed_evidence,
               photo_scale=None, min_tile=119):
    section = element(svg, "g", **{"data-section-heading": name})
    label(section, x, y+23, name, 23, bold=True)
    sizes = {tuple(r["pixels"]) for r in items}
    classes = {r["evidence"] for r in items}
    show_origins = len({v["origin"] for v in plan["views"].values()}) > 1
    metadata = []
    if len(sizes) == 1:
        w, h = next(iter(sizes))
        metadata.append(f"{w} × {h} px")
    if mixed_evidence and len(classes) == 1:
        metadata.append(next(iter(classes)))
    header_note = "  /  ".join(metadata)
    if measure(name, 23, True) + measure(header_note, 14) + 18 > width:
        y += 18
    if header_note:
        label(section, x+width, y+22, header_note, 14, color=MUTED, anchor="end")
    box(section, x, y+29, width, 1, LINE)
    top = y+35
    gap = 5
    max_cols = max(1, int((width+gap) // min_tile))
    lines = math.ceil(len(items)/max_cols)
    cols = math.ceil(len(items)/lines)
    tile = (width-gap*(cols-1)) // cols
    full = name in {"Full Body Turnaround", "Pose Sheet"}
    img_h = max(105, min(round(tile*(1.4 if full else .95)), 198 if full else 151))
    if photo_scale is not None:
        natural = max(round(tile*r["pixels"][1]/r["pixels"][0]) for r in items)
        img_h = min(max(1, natural), round(img_h*photo_scale))
    for offset in range(0, len(items), cols):
        batch = items[offset:offset+cols]
        max_caption = 0
        for i, row in enumerate(batch):
            left = x+i*(tile+gap)
            group = element(section, "g", **{"data-view-id": row["id"], "data-file": row["file"]})
            pixels = " × ".join(map(str, row["pixels"])) + " px"
            element(group, "title").text = " | ".join((row["title"], Path(row["file"]).name, pixels,
                                                      row["origin"], row["evidence"]))
            box(group, left, top, tile, img_h, plan["presentation"]["background"])
            node = element(group, "image", x=left, y=top, width=tile, height=img_h,
                           preserveAspectRatio="xMidYMid meet", **{"data-view": row["id"], "data-section": name})
            images.append((node, row))
            title, technical = captions(plan, row, tile, shared_name)
            if len(sizes) > 1:
                technical.append(pixels)
            if len(classes) > 1:
                technical.extend(wrap(row["evidence"], tile-10, 12))
            if show_origins:
                technical.extend(wrap(ORIGINS[row["origin"]], tile-10, 12))
            lower = lines_at(group, title, left+3, top+img_h+4, 16, 19, bold=True)
            lower = lines_at(group, technical, left+3, lower+2, 12, 14, color=MUTED)
            max_caption = max(max_caption, lower-top-img_h)
        top += img_h + max_caption + 4
    return top


def specification_groups(plan, fallback):
    if "specification_groups" in plan["presentation"]:
        # Editorial grouping never drops the identity lock, resolution or approved gray.
        def fixed(item):
            name, value, basis = item
            return {"basis": basis, "rows": [{"label": name, "value": value}]}
        identity = [fixed(item) for item in fallback[:3]] if plan["route"] == "person" else []
        return identity + plan["presentation"]["specification_groups"] + [fixed(item) for item in fallback[-2:]]
    grouped = defaultdict(list)
    for name, value, basis in fallback:
        grouped[basis].append({"label": name, "value": value})
    return [{"basis": basis, "rows": values} for basis, values in grouped.items()]


def specs_panel(svg, plan, fallback, x, y, width):
    group = element(svg, "g", **{"data-panel": "specifications"})
    ground = box(group, x, y, width, 1, "#EFF3F0")
    pad = 20
    left, inner = x+pad, width-2*pad
    label(group, left, y+40, "Specifications", 32, bold=True)
    version = plan["presentation"].get("layout_version", 1)
    compact = version >= 2
    y += 54 if compact else 59
    label_w = max(108, round(inner*.25))
    groups = specification_groups(plan, fallback)
    if version >= 3:
        words = (word for g in groups for row in g["rows"] for word in row["label"].split())
        longest = max((measure(word, 18, True) for word in words), default=0)
        label_w = min(round(inner*.42), max(label_w, math.ceil(longest)+14))
    for category in groups:
        heading = wrap(category["basis"], inner, 17, True)
        y = lines_at(group, heading, left, y+6, 17, 22, bold=True, color=ACCENT)
        box(group, left, y+4, inner, 1, "#A8BAB2")
        y += 13
        for row in category["rows"]:
            if version >= 3 and any(measure(word, 18, True) > label_w-12 for word in row["label"].split()):
                y = lines_at(group, wrap(row["label"], inner, 18, True), left, y+1, 18, 24, bold=True,
                             **{"data-field": "|".join(row.get("fields", []))})
                y = lines_at(group, wrap(row["value"], inner, 22), left, y, 22, 27,
                             **{"data-field": "|".join(row.get("fields", []))}) + 6
                continue
            prop = wrap(row["label"], label_w-12, 18, True)
            value = wrap(row["value"], inner-label_w-4, 22)
            data = {"data-field": "|".join(row.get("fields", []))}
            y1 = lines_at(group, prop, left, y+1, 18, 24, bold=True, **data)
            y2 = lines_at(group, value, left+label_w, y, 22, 27, **data)
            y = max(y1, y2)+(6 if compact else 8)
        y += 3
    bottom = y+8
    ground.set("height", str(bottom-int(ground.get("y"))))
    return bottom


def palette(svg, plan, x, y, width):
    samples = plan["presentation"]["palette"]
    label(svg, x, y+20, "Color palette", 20, bold=True)
    if not samples:
        return lines_at(svg, ["Subject swatches omitted by agreement."], x, y+28, 16, 21, color=MUTED)
    common = {s["basis"] for s in samples}
    if len(common) == 1:
        basis = next(iter(common))
        label(svg, x+width, y+20, "Image samples" if basis == "image sample" else "Specified colors",
              16, color=MUTED, anchor="end")
    y += 30
    cols = min(len(samples), max(1, int(width//92)))
    if plan["presentation"].get("layout_version", 1) >= 2:
        cols = math.ceil(len(samples)/math.ceil(len(samples)/cols))
    gap = 8
    slot = (width-gap*(cols-1))//cols
    for start in range(0, len(samples), cols):
        ends = []
        for i, sample in enumerate(samples[start:start+cols]):
            left = x+i*(slot+gap)
            box(svg, left, y, slot, 13, sample["hex"])
            end = lines_at(svg, wrap(sample["label"], slot, 15, True), left, y+17, 15, 18, bold=True)
            label(svg, left, end+14, sample["hex"], 14, color=MUTED)
            if len(common) > 1:
                end = lines_at(svg, wrap(sample["basis"], slot, 13), left, end+19, 13, 16, color=MUTED)
            ends.append(end)
        y = max(ends)+25
    return y


def draw_bands(parent, bands, plan, x0, top, art_w, gap, shared_name, mixed, min_tile=119, scale=None):
    images = []
    for band in bands:
        room = art_w-gap*(len(band)-1)
        total = sum(len(items) for _, items in band)
        x, ends = x0, []
        for i, (name, items) in enumerate(band):
            fraction = max(.38, min(.62, len(items)/total))
            block_w = x0+art_w-x if i == len(band)-1 else round(room*fraction)
            end = view_block(parent, plan, items, name, x, top, block_w, shared_name, images, mixed, scale, min_tile)
            ends.append(end)
            x += block_w+gap
        top = max(ends)+8
    return top, images


def fit_photo_bands(art, bottom, initial, args, max_scale=3.0):
    """Spend the available height on pictures, preserving full source framing."""
    low, high = 1.0, max_scale
    best = initial
    for attempt in range(8):
        scale = high if attempt == 0 else (low+high)/2
        trial = ET.Element("g")
        end, images = draw_bands(trial, *args, scale=scale)
        if end <= bottom:
            low, best = scale, images
            art[:] = trial[:]
            if attempt == 0:
                break
        else:
            high = scale
    return best


def image_coverage(images):
    # Score the fitted photographs, excluding the gray letterboxing around them.
    # Logarithms give small evidence-bearing panels a meaningful share of the page.
    total = 0.0
    for node, row in images:
        w, h = row["pixels"]
        fit = min(float(node.get("width"))/w, float(node.get("height"))/h)
        total += math.log(fit * math.sqrt(w*h))
    return total


def fit_subject_sections(art, bottom, images, args):
    bands, *rest = args
    layouts = [bands]
    if any(len(band) > 1 for band in bands):
        layouts.append([[section] for band in bands for section in band])
    best = image_coverage(images)
    for layout in layouts:
        for min_tile in (180, 260, 360, 480):
            trial = ET.Element("g")
            options = (layout, *rest, min_tile)
            end, candidate = draw_bands(trial, *options, scale=1)
            if end > bottom:
                continue
            candidate = fit_photo_bands(trial, bottom, candidate, options, max_scale=8)
            score = image_coverage(candidate)
            if score > best:
                best, images = score, candidate
                art[:] = trial[:]
    return images


def sheet_metadata(plan, rows, pattern):
    return {
        "overview": plan["presentation"]["overview"], "credit": plan.get("credit", ""),
        "filename_pattern": pattern, "studio_gray": plan["presentation"]["background"],
        "covered_by": {k: v["view"] for k, v in plan.get("covered_by", {}).items()},
        "omitted_views": sorted(plan.get("omitted_views", {})),
        "views": [{k: r[k] for k in ("id", "title", "file", "pixels", "evidence", "origin")} for r in rows]}


def landscape_board(plan, rows, assets, profile, level, section_order, spec_rows):
    """Measure first, and embed unchanged masters once the landscape frame fits."""
    width = 1920
    shared_name = filename_pattern(rows)
    mixed_evidence = len({r["evidence"] for r in rows}) > 1
    bands = band_groups(section_order, rows, plan["profile"] == "performance")
    version = plan["presentation"].get("layout_version", 1)
    photo_layout = version >= 2
    while True:
        svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", lang="en")
        element(svg, "title").text = plan["title"]
        if photo_layout:
            element(svg, "desc").text = plan["presentation"]["overview"]
            element(svg, "metadata").text = json.dumps(sheet_metadata(plan, rows, shared_name), ensure_ascii=False)
        background = box(svg, 0, 0, width, 1, PAPER)
        pad, gap = 32, 24
        inner = width-2*pad
        right_w = round(inner*.335)
        if photo_layout:
            right_w = round(right_w*.8)
        art_w = inner-right_w-gap
        right = pad+art_w+gap
        summary = f"{level}  /  {len(rows)} views  /  {plan['version']}"
        title_width = inner - measure(summary, 24, True) - gap if version >= 3 else inner*.72
        title_lines = wrap(plan["title"], title_width, 43, True)
        y = lines_at(svg, title_lines, pad, 14, 43, 52, bold=True)
        label(svg, width-pad, 52, summary, 24,
              bold=True, color=ACCENT, anchor="end")
        subtitle = profile
        if photo_layout and not mixed_evidence:
            evidence = rows[0]["evidence"]
            status = {"observed": "Photographic reference", "documented": "Documented reference",
                      "approved-design": "Approved design", "approved-estimate": "Illustrative reconstruction"}[evidence]
            subtitle += "  /  " + status
        if len({r["origin"] for r in rows}) == 1:
            origin = rows[0]["origin"]
            if origin == "generated" and all(r["evidence"] == "approved-estimate" for r in rows):
                subtitle = profile + "  /  AI reconstruction (illustrative)"
            elif origin != "photograph" or mixed_evidence:
                subtitle += "  /  " + ORIGINS[origin]
        label(svg, pad, y+18, subtitle, 19, color=MUTED)
        label(svg, width-pad, y+18, f"{plan['subject']}  /  {plan['variant']}", 17, color=MUTED, anchor="end")
        box(svg, pad, y+31, inner, 2, INK)
        top = y+45
        art = element(svg, "g", **{"data-panel": "views"}) if photo_layout else svg
        band_args = bands, plan, pad, top, art_w, gap, shared_name, mixed_evidence
        left_end, images = draw_bands(art, *band_args, scale=1 if photo_layout else None)
        right_end = specs_panel(svg, plan, spec_rows, right, top, right_w)
        right_end = palette(svg, plan, right, right_end+15, right_w)
        if photo_layout:
            height = round(width*2/3)
            needed = max(left_end, right_end)+pad
            if needed <= height:
                images = fit_photo_bands(art, height-pad, images, band_args)
                if version >= 3 and plan["profile"] != "performance":
                    images = fit_subject_sections(art, height-pad, images, band_args)
                break
            width = max(width+24, min(math.ceil(width*1.15), math.ceil(needed*1.5)))
            continue
        foot = max(left_end, right_end)+10
        footer = element(svg, "g", **{"data-panel": "production-notes"})
        box(footer, pad, foot, inner, 1, LINE)
        purpose = plan["presentation"]["overview"]
        foot = lines_at(footer, wrap(purpose, inner, 17), pad, foot+9, 17, 22, color=INK)
        dimensions = sorted({tuple(r["pixels"]) for r in rows})
        sizes = " / ".join(f"{w} x {h}" for w, h in dimensions)
        evidence = ", ".join(sorted({r["evidence"] for r in rows}))
        technical = f"Native pixels  {sizes}   |   {evidence}   |   Studio gray  {plan['presentation']['background']}"
        if shared_name:
            technical += "   |   File name  " + shared_name
        foot = lines_at(footer, wrap(technical, inner, 15), pad, foot+3, 15, 20, color=MUTED)
        for key, match in sorted(plan.get("covered_by", {}).items()):
            foot = lines_at(footer, wrap(f"{key} is shown in {match['view']}", inner, 15), pad, foot+2, 15, 20, color=MUTED)
        if plan.get("omitted_views"):
            foot = lines_at(footer, wrap("Agreed omissions: "+", ".join(sorted(plan["omitted_views"])), inner, 15),
                            pad, foot+2, 15, 20, color=MUTED)
        if "credit" in plan:
            foot = lines_at(footer, wrap(plan["credit"], inner, 14), pad, foot+2, 14, 18, color=MUTED)
        height = foot+18
        if width >= height*1.5:
            target = round(width*2/3)
            footer.set("transform", f"translate(0 {target-height})")
            height = target
            break
        width = max(width+24, min(math.ceil(width*1.15), math.ceil(height*1.5)))
    for image, row in images:
        mime, raw = assets[row["file"]]
        image.set("href", f"data:{mime};base64," + base64.b64encode(raw).decode("ascii"))
    background.set("height", str(height))
    svg.set("width", str(width*2))
    svg.set("height", str(height*2))
    svg.set("viewBox", f"0 0 {width} {height}")
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)
