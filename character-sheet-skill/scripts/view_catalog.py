"""Cumulative view catalogs and feature expansion for the reference-sheet packager."""
import csv
import hashlib
import re
from pathlib import Path


LEVEL_NAMES = {"base": "Essential", "advanced": "Standard", "full": "Master"}
LEVEL_IDS = {name.lower(): key for key, name in LEVEL_NAMES.items()}
LEVEL_IDS.update({key: key for key in LEVEL_NAMES})
ROUTES = {"person", "avatar", "object", "product", "jewelry"}
PROFILE_ROUTES = {"portrait": "person", "full-body": "person", "performance": "person"}
PROFILES = {"portrait": "Portrait", "full-body": "Full Body", "performance": "Human Performance and Wardrobe"}
CATALOG = {}
FEATURES = []


def read_catalog(name):
    path = Path(__file__).resolve().parents[1] / "references" / name
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


for row in read_catalog("human-views.csv"):
    if row["profile"] == "either":
        FEATURES.append(dict(row, scope="person", option=row["entry"], entry="Essential", instance="never"))
    else:
        CATALOG[row["code"]] = row
for row in read_catalog("subject-views.csv"):
    CATALOG[row["code"]] = row
    PROFILES[row["profile"]] = row["profile_title"]
    PROFILE_ROUTES[row["profile"]] = row["route"]
for row in read_catalog("human-performance.csv"):
    CATALOG[row["code"]] = row
FEATURES.extend(read_catalog("feature-views.csv"))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def level_id(value):
    key = LEVEL_IDS.get(str(value).strip().lower())
    need(key, "Choose Essential, Standard or Master")
    return key


def available_features(route, profile):
    return [row for row in FEATURES if {route, profile}.intersection(row["scope"].split("|"))]


def expand_views(base, options, level, activities):
    tiers = list(LEVEL_NAMES.values())
    included = tiers[:tiers.index(LEVEL_NAMES[level_id(level)]) + 1]
    result = {row["code"]: row for row in base if row["entry"] in included}
    need(isinstance(activities, list) and all(isinstance(a, str) for a in activities)
         and len(activities) == len(set(activities)), "Record the agreed activities as a list")
    if "clasp-hinge" in activities and "clasp" not in activities:
        activities = ["clasp", *activities]
    for activity in activities:
        key, sep, part = activity.partition(":")
        need(key != "styling-variant", "Create a separate wardrobe variant and identity record for a changed human look")
        matches = [row for row in options if row["option"] == key]
        need(matches, f"Unsupported activities or features for this profile: {activity}")
        file_part = part
        display_part = part.replace("-", " ").title()
        if key == "mouth-shape" and sep:
            need(part.isascii() and part.isprintable() and re.search(r"[A-Za-z0-9]", part),
                 f"Use the exact printable rig ID: {activity}")
            display_part = part
            file_part = re.sub(r"[^a-z0-9]+", "-", part.lower()).strip("-")
            if file_part != part:
                # Preserve a stable distinct code for case- or punctuation-sensitive rig channels.
                file_part += "-" + hashlib.sha256(part.encode()).hexdigest()[:10]
        for row in matches:
            if sep:
                need(row["instance"] != "never" and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", file_part),
                     f"Invalid feature instance: {activity}")
            else:
                need(row["instance"] != "required", f"Name the approved instance of {key}")
            if row["entry"] not in included or key == "asymmetric-pair":
                continue
            code = row["code"] + ("-" + file_part if part else "")
            title = row["title"] + (" / " + display_part if part else "")
            need(code not in result, f"Repeated feature code: {code}")
            result[code] = dict(row, code=code, title=title)
    if "asymmetric-pair" in activities:
        separate = {}
        for side in ("left", "right"):
            for code, row in result.items():
                member = f"{code}-{side}"
                separate[member] = dict(row, code=member, title=f"{side.title()} / {row['title']}")
        pair = next(row for row in options if row["option"] == "asymmetric-pair")
        separate[pair["code"]] = pair
        result = separate
    return result


def base_rows(profile, *, include_optional=False):
    profiles = {"full-body", "performance"} if profile == "performance" else {profile}
    return [row for row in CATALOG.values() if row["profile"] in profiles
            and (profile != "performance" or include_optional or row.get("performance_use") != "on-request")]


def view_role(profile, row):
    if profile == "performance" and row.get("performance_use") == "on-request":
        return "specialist"
    if row.get("performance_use") == "conditional" or row.get("option") in {"nails", "garment", "wearable"}:
        return "appearance detail"
    return "selected feature" if row.get("option") else "core"


def required_views(profile, level, activities, *, include_optional=False):
    need(profile in PROFILE_ROUTES, "Select a catalog profile")
    return expand_views(base_rows(profile, include_optional=include_optional),
                        available_features(PROFILE_ROUTES[profile], profile), level, activities)
