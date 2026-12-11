"""Build a review board, then publish the reviewed masters without resampling them."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from PIL import Image

from sheet_layout import check_master_presentation, make_board, public_presentation, section_for, validate_presentation
from view_catalog import (LEVEL_NAMES, PROFILE_ROUTES, PROFILES, ROUTES,
                          available_features, base_rows, expand_views, level_id, need, required_views, view_role)


COMMON_FIELDS = {"size", "dimensions", "color", "finish"}
ROUTE_FIELDS = {
    "person": {"appearance-epoch", "laterality"},
    "avatar": {"style", "proportions", "orientation"},
    "object": {"material", "orientation", "specimen-identity"},
    "product": {"material", "orientation", "model-variant", "product-state"},
    "jewelry": {"material", "orientation", "piece-identity", "construction"},
}
SUPPORTED = {"PNG": ("png", "image/png"), "JPEG": ("jpg", "image/jpeg")}
DECISIONS = {"documented", "user-specified", "approved-proposal", "approved-omission"}
EVIDENCE = {"observed", "documented", "approved-design", "approved-estimate"}
PASSES = {"master": ("structure", "appearance"), "board": ("comparison", "labels_and_framing")}


def words(value):
    if not isinstance(value, str):
        return False
    placeholders = {"tbd", "unknown", "pending", "proposed", "unconfirmed", "not specified", "n/a",
                    "\u0646\u0627\u0645\u0634\u062e\u0635", "\u0645\u062c\u0647\u0648\u0644",
                    "\u062f\u0631 \u0627\u0646\u062a\u0638\u0627\u0631 \u062a\u0623\u06cc\u06cc\u062f"}
    return any(c.isalnum() for c in value) and value.strip().casefold() not in placeholders


def slug(value):
    need(words(value) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value), f"Invalid ID: {value!r}")
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode("utf-8")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def pixel_pair(value):
    return isinstance(value, list) and len(value) == 2 and all(type(n) is int and n > 0 for n in value)


def english(value, field):
    # Also review the wording visually. A Latin-script check cannot identify a language.
    need(words(value) and all((c.isprintable() or c in "\t\r\n") and
                              (not c.isalpha() or "LATIN" in unicodedata.name(c, "")) for c in value),
         f"Supply approved English text for {field}")


def bespoke_catalog(plan):
    definition = plan.get("profile_definition", {})
    english(definition.get("name"), "bespoke profile name")
    need(words(definition.get("reply")), "Agree on the bespoke three-tier shot list")
    groups = definition.get("tiers", {})
    need(set(groups) == set(LEVEL_NAMES.values()), "Define all three bespoke tiers")
    rows = []
    used = set()
    for tier in LEVEL_NAMES.values():
        group = groups[tier]
        need(isinstance(group, list) and group, f"Define the additions for {tier}")
        for row in group:
            code = slug(row["code"])
            need(code.startswith("extra-") and code not in used, f"Invalid or repeated bespoke code: {code}")
            english(row["title"], code)
            need(row["kind"] in {"angle", "detail", "state"}, f"Specify the view kind for {code}")
            used.add(code)
            rows.append(dict(row, entry=tier))
    return rows


def check_appearance_details(plan, expected, available):
    """Resolve the actual appearance of this sitting before counting conditional details."""
    records = plan.get("appearance_details")
    current = plan["route"] == "person" and plan["presentation"].get("layout_version") in (2, 3)
    if records is None and not current:
        return set()
    need(plan["route"] == "person", "Use appearance details on a human plan")
    records = {} if records is None else records
    need(isinstance(records, dict), "Record appearance details by view code")
    def applicable(code):
        return code in available and view_role(plan["profile"], available[code]) == "appearance detail"
    wanted = set(plan["approved_views"])
    short_scope = set(plan.get("omitted_views", {})) if plan.get("coverage") == "custom" else set()
    required = {code for code in (expected.keys() | wanted) - short_scope if applicable(code)}
    need(records.keys() == required, "Resolve the appearance details for this scope: "
         + ", ".join(sorted(required.symmetric_difference(records))))
    inapplicable = set()
    for code, detail in records.items():
        need(isinstance(detail, dict), f"Record the appearance decision for {code}")
        action = detail.get("action")
        spec = plan["specifications"].get(detail.get("specification"), {})
        photo = plan.get("photo_checks", {}).get(detail.get("reference"), {})
        if "reference" in detail:
            need(photo.get("status") in {"usable", "detail-only"} and words(detail.get("region")),
                 f"Identify a usable reference and its visible region for {code}")
        else:
            confirmed = spec.get("status") in {"user-specified", "approved-proposal"} and action != "not-applicable"
            need(confirmed or words(detail.get("reply")), f"Resolve the feature from a photograph or actual owner answer: {code}")
        shared = code in plan.get("covered_by", {})
        if action == "not-applicable":
            need(available[code].get("performance_use") == "conditional" and words(detail.get("reason"))
                 and code not in wanted and not shared, f"Establish why the wardrobe or appearance detail does not apply: {code}")
            inapplicable.add(code)
            continue
        need(action in {"include", "covered"} and (code in wanted) == (action == "include")
             and shared == (action == "covered"), f"Match the appearance decision to the named panel: {code}")
        need(spec.get("status") in {"documented", "user-specified", "approved-proposal"}
             and isinstance(spec.get("value"), str), f"Link the appearance to its descriptive specification: {code}")
        english(detail.get("title"), f"{code} subject-specific title")
        available[code] = dict(available[code], title=detail["title"])
        if action == "include":
            caption = plan["presentation"].get("captions", {}).get(code, detail["title"])
            need(caption == detail["title"], f"Use the same subject-specific caption and delivery title: {code}")
    return inapplicable


def check_coverage(plan):
    profile, route = plan["profile"], plan["route"]
    base = bespoke_catalog(plan) if profile == "bespoke" else base_rows(profile)
    options = available_features(route, profile)
    activities = plan.get("activities")
    expected = expand_views(base, options, plan["level"], activities)
    all_rows = base_rows(profile, include_optional=True) if profile == "performance" else base
    available = expand_views(all_rows, options, "Master", activities)
    inapplicable = check_appearance_details(plan, expected, available)
    wanted = set(plan["approved_views"])
    aliases = plan.get("covered_by", {})
    for feature, match in aliases.items():
        target = match["view"]
        detail = plan.get("appearance_details", {}).get(feature, {})
        need(feature in expected and ("option" in expected[feature] or detail.get("action") == "covered") and feature != "add-pair-front"
             and feature not in wanted and target in wanted and target not in aliases
             and feature not in plan.get("omitted_views", {}) and words(match.get("reason")) and words(match.get("reply")),
             f"Confirm the existing view that covers this feature: {feature}")
        if "asymmetric-pair" in activities:
            need(target.endswith("-" + feature.rsplit("-", 1)[-1]), f"Feature must use the same pair member: {feature}")
    missing = expected.keys() - wanted - aliases.keys() - inapplicable
    mode = plan.get("coverage", "catalog")
    need(mode in {"catalog", "custom"}, "Unknown coverage mode")
    if mode == "custom":
        need(missing and words(plan.get("custom_scope_reply")), "Record explicit approval of the reduced custom scope")
        need(missing <= plan.get("omitted_views", {}).keys(), "Document every omitted minimum in the custom scope")
    else:
        need(not missing, f"Missing required views: {', '.join(sorted(missing))}")
    for code in wanted:
        row = available.get(code)
        if row:
            need(plan["views"][code]["title"] == row["title"], f"Use the catalog title for {code}: {row['title']}")
        else:
            need(code.startswith("extra-"), f"Wrong profile or undeclared feature for {code}")
    return available


def check_feature_facts(plan):
    profile = plan["profile"]
    keys = set()
    if profile in {"earring", "shoe"}:
        keys.add("asymmetric-pair")
    if profile == "necklace":
        keys.add("attached-pendant")
    if profile in {"earring", "necklace", "bracelet", "watch"}:
        keys.add("clasp")
    options = plan.get("activities")
    need(isinstance(options, list), "Record the agreed activities as a list")
    enabled = set(options)
    if "clasp-hinge" in enabled:
        enabled.add("clasp")
    if "clasp" in keys and "clasp" in enabled and level_id(plan["level"]) == "full":
        keys.add("clasp-hinge")
    facts = plan.get("feature_facts", {})
    for key in sorted(keys):
        fact = facts.get(key, {})
        need(isinstance(fact.get("included"), bool) and
             (fact.get("reference") in plan["references"] or words(fact.get("reply"))),
             f"Establish whether the unit includes this feature: {key}")
        need(fact["included"] == (key in enabled), f"Selected activities disagree with the confirmed feature: {key}")


def normalized_answer(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().replace("ي", "ی").replace("ك", "ک").split())


def check_intake(plan):
    tier = LEVEL_NAMES[level_id(plan.get("level"))]
    reply = plan.get("level_reply")
    message = "Record the user's choice of Essential, Standard or Master for this subject"
    need(words(reply), message)
    answer = normalized_answer(reply)
    terms = {"Essential": ("essential", "پایه", "ضروری"),
             "Standard": ("standard", "استاندارد", "متوسط"),
             "Master": ("master", "جامع", "پیشرفته")}
    if "level_options" in plan:
        # Exact option text also supports numbered choices and arbitrary intake languages.
        options = plan["level_options"]
        need(isinstance(options, dict) and options.keys() == set(LEVEL_NAMES.values())
             and all(words(value) for value in options.values()), "Record the three actual level options offered")
        labels = {key: normalized_answer(value) for key, value in options.items()}
        need(len(set(labels.values())) == 3 and answer == labels[tier], message)
        for name, label in labels.items():
            tokens = set(re.findall(r"\w+", label))
            named = {key for key, aliases in terms.items() if tokens.intersection(aliases)}
            need(not named or named == {name}, "Level option labels must match their level")
    else:
        tokens = set(re.findall(r"\w+", answer))
        chosen = {name for name, labels in terms.items() if tokens.intersection(labels)}
        labels = "|".join(terms[tier])
        direct = re.fullmatch(rf"(?:سطح |level |tier )?(?:{labels})(?: و (?:{labels}|کامل))?(?: please)?[.!، ]*", answer)
        stated = re.search(rf"\b(?:selects?|selected|choose|chose|want|need|use|level|tier|سطح|گزینه)\s+(?:the\s+)?(?:{labels})\b"
                           rf"|\b(?:{labels})\s+(?:level|tier|را می|رو می|می‌خوا|میخوا)", answer)
        legacy = level_id(plan["level"])
        if plan["level"] == legacy and (answer == legacy or re.search(rf"\b(?:selects?|chose|level|tier) {legacy}\b", answer)):
            chosen.add(tier)
            stated = True
        all_levels = re.search(r"\b(?:all (?:three|3) (?:levels|tiers)|(?:هر سه|هر ۳|در سه) سطح)\b", answer)
        all_levels = all_levels or answer.strip(".! ") in {"all three", "all 3", "هر سه", "هر ۳"}
        unclear = ("?" in answer or "؟" in answer or "n't" in answer.replace("’", "'") or "نمی" in answer or
                   bool(tokens.intersection({"or", "not", "maybe", "which", "یا", "نه"})))
        need(not unclear and ((chosen == {tier} and (direct or stated)) or (all_levels and (not chosen or chosen == set(terms)))), message)
    if "subject_conflict" in plan:
        conflict = plan["subject_conflict"]
        need(isinstance(conflict, dict) and all(words(conflict.get(k)) for k in ("requested", "sourced", "selected", "reply"))
             and conflict["requested"] != conflict["sourced"], "Resolve the subject conflict with the owner's actual answer")


def check_decisions(plan):
    route, profile = plan.get("route"), plan.get("profile")
    need(route in ROUTES, "Select a supported subject route")
    need(PROFILE_ROUTES.get(profile) == route or profile == "bespoke", "Select a catalog profile belonging to this route")
    check_intake(plan)
    purposes = {"documentary", "concept-preview"} if route == "person" else {"documentary", "design", "concept-preview"}
    need(plan["purpose"] in purposes, "Choose a purpose supported by this route")
    if route == "avatar":
        need(plan.get("avatar_basis") in {"original", "likeness"}, "Specify original or likeness-based avatar")
    for key in ("subject", "variant", "version"):
        slug(plan[key])
    english(plan.get("title"), "project name")
    english(plan.get("intended_use"), "intended use")
    if "credit" in plan:
        english(plan["credit"], "public credit")
    need(words(plan.get("scope_source")), "Record the agreed scope")
    if route == "person" or (route == "avatar" and plan["avatar_basis"] == "likeness"):
        need(words(plan.get("likeness_basis")), "Record the basis for using the likeness")
    refs = plan["references"]
    need(isinstance(refs, dict) and refs and all(slug(k) and words(v) for k, v in refs.items()), "Invalid reference register")
    specs = plan["specifications"]
    required = COMMON_FIELDS | ROUTE_FIELDS[route]
    if route == "avatar" and plan["avatar_basis"] == "likeness":
        required |= ROUTE_FIELDS["person"]
    need(isinstance(specs, dict) and required <= specs.keys(), f"Required specification keys: {sorted(required)}")
    for key, item in specs.items():
        slug(key)
        status = item["status"]
        need(status in DECISIONS, f"Unresolved specification: {key}")
        if "basis_label" in item:
            english(item["basis_label"], f"{key} public source label")
        if status == "documented":
            need(item["reference"] in refs, f"Missing reference for {key}")
        else:
            need(words(item.get("reply")), f"Missing user's answer for {key}")
        if status.startswith("approved-"):
            need(words(item.get("reason")), f"Missing reason for {key}")
        if status == "approved-omission":
            need(item.get("value") is None, f"Omitted specification has a value: {key}")
        else:
            if not pixel_pair(item.get("value")):
                english(item.get("value"), key)
    wanted = plan["approved_views"]
    views = plan["views"]
    need(isinstance(wanted, list) and wanted and all(slug(key) for key in wanted), "Missing approved view IDs")
    need(len(set(wanted)) == len(wanted), "Repeated view ID in scope")
    need(isinstance(views, dict) and set(wanted) == set(views), "Masters do not match the approved view list")
    for key, omission in plan.get("omitted_views", {}).items():
        slug(key)
        need(key not in views and words(omission.get("reason")) and words(omission.get("reply")),
             f"Unconfirmed or contradictory view omission: {key}")
    check_feature_facts(plan)
    validate_presentation(plan, english, words)
    return check_coverage(plan)


def inspect_image(raw):
    with Image.open(io.BytesIO(raw)) as image:
        need(image.format in SUPPORTED, "Master format must be PNG or JPEG")
        fmt, size = image.format, image.size
        image.verify()
    with Image.open(io.BytesIO(raw)) as image:
        need(getattr(image, "n_frames", 1) == 1, "Supply one still image per view")
        need(image.getexif().get(274, 1) == 1, "Normalize EXIF orientation before review")
        image.load()
    return fmt, size


def job_file(root, name):
    need(words(name) and not Path(name).is_absolute(), "Use job-relative input paths")
    path = (root / name).resolve()
    need(root in path.parents and path.is_file(), f"Missing or out-of-job input: {name}")
    return path


def human_identity(root, plan):
    """Read the single appearance and wardrobe record shared by this job's tiers."""
    need(words(plan.get("identity_lock")), "Register the human identity lock before production")
    lock = read_json(job_file(root, plan["identity_lock"]))
    need(lock.get("subject") == plan["subject"] and lock.get("variant") == plan["variant"],
         "The identity lock belongs to a different subject or wardrobe variant")
    slug(lock.get("appearance_id"))
    for field in ("appearance", "wardrobe"):
        english(lock.get(field), f"locked {field}")
        need(lock[field] == lock[field].strip(), f"Remove outer whitespace from locked {field}")
    anchors = lock.get("anchors")
    need(isinstance(anchors, list) and anchors and len(set(anchors)) == len(anchors)
         and all(ref in plan["references"] and
                 plan.get("photo_checks", {}).get(ref, {}).get("status") in {"usable", "detail-only"} for ref in anchors),
         "Link the identity lock to assessed photographs of this appearance")
    return lock


def human_view_prompt(lock, view):
    direction = view.get("direction")
    english(direction, "per-view camera or performance direction")
    return "\n".join((lock["appearance"], lock["wardrobe"], direction))


def check_render_prompt(root, lock, view, code):
    """Check the prompt actually sent, including any provider-specific surrounding text."""
    need(words(view.get("submitted_prompt")), f"Keep the submitted generation prompt for {code}")
    raw = job_file(root, view["submitted_prompt"]).read_bytes()
    submitted = raw.decode("utf-8-sig").replace("\r\n", "\n")
    need(human_view_prompt(lock, view) in submitted,
         f"The submitted prompt must copy the locked identity, wardrobe and view direction verbatim: {code}")
    return digest(raw)


def source_info(path, cache):
    if path not in cache:
        raw = path.read_bytes()
        _, size = inspect_image(raw)
        cache[path] = (digest(raw), size)
    return cache[path]


def check_photos(root, plan, source_cache):
    checks = plan.get("photo_checks", {})
    has_likeness = plan["route"] == "person" or plan.get("avatar_basis") == "likeness"
    need(isinstance(checks, dict) and (checks or not has_likeness), "Assess the supplied photographs before production")
    fingerprints = {}
    for ref, photo in checks.items():
        need(ref in plan["references"], f"Unregistered photo: {ref}")
        need(photo["status"] in {"usable", "detail-only", "retake"}, f"Missing photo assessment: {ref}")
        need(all(words(photo.get(k)) for k in ("quality", "orientation", "identity")),
             f"Record quality/light, orientation and identity/epoch checks for {ref}")
        need(isinstance(photo.get("sides_verified"), bool), f"Record whether subject sides are verified: {ref}")
        need(isinstance(photo["shows"], list) and all(slug(k) for k in photo["shows"]), f"Invalid coverage: {ref}")
        if photo["status"] != "retake":
            fingerprints[ref] = source_info(job_file(root, photo["file"]), source_cache)[0]
    return fingerprints


def check_technical_sources(root, plan):
    checks = plan.get("technical_checks", {})
    need(isinstance(checks, dict) and (not checks or plan["route"] != "person"), "Invalid technical evidence register")
    hashes = {}
    for ref, item in checks.items():
        need(ref in plan["references"] and ref not in plan.get("photo_checks", {}), f"Invalid technical reference: {ref}")
        need(item["kind"] in {"model", "drawing", "artwork"} and words(item.get("revision"))
             and words(item.get("coverage_note")) and isinstance(item.get("sides_verified"), bool),
             f"Verify source revision, geometry and orientation for {ref}")
        need(isinstance(item.get("shows"), list) and all(slug(k) for k in item["shows"]), f"Invalid coverage: {ref}")
        raw = job_file(root, item["file"]).read_bytes()
        need(raw, f"Empty technical evidence: {ref}")
        hashes[ref] = digest(raw)
    return hashes


def check_view_evidence(plan, key, view, row):
    kind = row["kind"] if row else view.get("kind")
    need(kind in {"angle", "detail", "state"}, f"Specify the kind of extra view: {key}")
    directional = bool({"left", "right"} & set(key.split("-")))
    if row and not key.startswith("extra-"):
        side_basis = "subject" if directional else "none"
    else:
        side_basis = view.get("side_basis")
        need(side_basis in {"subject", "image", "none"} and (not directional or side_basis != "none"),
             f"Specify the side basis of the extra view: {key}")
        if side_basis == "image":
            need("image" in view["title"].lower().split(), f"State the image-relative direction in the title: {key}")
    photos = [p for ref, p in plan.get("photo_checks", {}).items() if ref in view["references"]]
    usable = [p for p in photos if p["status"] == "usable" or (p["status"] == "detail-only" and kind == "detail")]
    if plan["route"] == "person" or plan.get("avatar_basis") == "likeness":
        need(usable, f"No suitable identity or angle reference for {key}")
    if view["evidence"] == "approved-design":
        if side_basis == "subject":
            need(plan["specifications"]["orientation"]["status"] != "approved-omission",
                 f"Agree the design's orientation for {key}")
        return
    technical = [s for ref, s in plan.get("technical_checks", {}).items() if ref in view["references"]]
    if view["evidence"] == "approved-estimate":
        need(usable or technical, f"Provide an anchor for this illustrative reconstruction: {key}")
        return
    captures = [p for p in usable if key in p["shows"]]
    matching = captures + [s for s in technical if key in s["shows"]]
    need(matching, f"No assessed reference shows this view: {key}")
    if side_basis == "subject":
        field = "laterality" if plan["route"] == "person" else "orientation"
        need(plan["specifications"][field]["status"] != "approved-omission"
             and any(p["sides_verified"] for p in matching), f"Verify the subject's side for {key}")
    if view["origin"] in {"photograph", "video-frame"}:
        need(any(Path(p["file"]) == Path(view["native_source"]) for p in captures),
             f"Use the assessed native capture for {key}")


def check_feature_matches(plan, available):
    for code, match in plan.get("covered_by", {}).items():
        target = match["view"]
        view = plan["views"][target]
        if view["evidence"] in {"approved-design", "approved-estimate"}:
            choice = plan["specifications"].get(view.get("decision"), {})
            need(code in choice.get("covers", []), f"Design decision does not cover the claimed feature: {code}")
        else:
            check_view_evidence(plan, code, view, available[code])
        states = {word for word in target.split("-") if word in {"open", "closed"}}
        opposite = {"open": "closed", "closed": "open"}
        need(all(opposite[state] not in code.split("-") for state in states),
             f"Opposite states cannot share one view: {code} and {target}")


def check_view_source(plan, key, catalog_row):
    view = plan["views"][key]
    title, origin, evidence = view["title"], view["origin"], view["evidence"]
    english(title, f"{key} title")
    english(view["visible_side"], f"{key} visible side")
    need(origin in {"photograph", "video-frame", "render", "generated", "artwork"}, f"Unknown origin: {key}")
    need(evidence in EVIDENCE, f"Missing or unresolved view evidence: {key}")
    refs = view["references"]
    need(isinstance(refs, list) and refs and all(ref in plan["references"] for ref in refs), f"Unknown reference: {key}")
    if evidence in {"approved-estimate", "approved-design"}:
        purpose = "design" if evidence == "approved-design" else "concept-preview"
        need(plan["purpose"] == purpose and origin in {"render", "generated", "artwork"}, f"Unsupported factual view: {key}")
        choice = plan["specifications"].get(view.get("decision"), {})
        states = {"approved-proposal", "user-specified"} if purpose == "design" else {"approved-proposal"}
        need(choice.get("status") in states, f"Design or estimate needs explicit approval: {key}")
        need(isinstance(choice.get("covers"), list) and key in choice["covers"],
             f"The approved design decision must cover {key}")
    elif evidence == "observed":
        need(origin in {"photograph", "video-frame"}, f"Only a direct capture may be labeled observed: {key}")
    check_view_evidence(plan, key, view, catalog_row)
    return title, origin, evidence, refs


def load_view(root, plan, key, prefix, source_cache, catalog_row):
    view = plan["views"][key]
    title, origin, evidence, refs = check_view_source(plan, key, catalog_row)
    target = plan["specifications"][view["pixel_spec"]]
    need(target["status"] != "approved-omission" and pixel_pair(target["value"]), f"Missing requested pixels: {key}")
    master = job_file(root, view["master"])
    raw = master.read_bytes()
    fmt, size = inspect_image(raw)
    need(list(size) == target["value"], f"Master resolution differs from approved target: {key}")
    native = job_file(root, view["native_source"])
    master_sha = digest(raw)
    source_cache[master] = (master_sha, size)
    native_sha, native_size = source_info(native, source_cache)
    region = view.get("native_crop", [0, 0, *native_size])
    need(isinstance(region, list) and len(region) == 4 and all(type(n) is int for n in region), f"Invalid native crop: {key}")
    x, y, w, h = region
    need(x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= native_size[0] and y+h <= native_size[1],
         f"Insufficient native detail or invalid native crop: {key}")
    if "content_box" not in view:
        need(w >= size[0] and h >= size[1], f"Insufficient native detail or invalid native crop: {key}")
    content = check_master_presentation(plan, key, view, raw, native, region, catalog_row)
    ext, mime = SUPPORTED[fmt]
    suffix = "-estimate" if evidence == "approved-estimate" else ""
    name = f"{prefix}__{key}{suffix}__{plan['version']}.{ext}"
    record = {"id": key, "title": title, "visible_side": view["visible_side"], "file": f"views/{name}",
              "origin": origin, "evidence": evidence, "references": refs, "pixels": list(size),
              "native_pixels": list(native_size), "native_crop": region, "native_sha256": native_sha,
              "section": section_for(plan, key, view, catalog_row), "sha256": master_sha}
    if content is not None:
        record["content_box"] = content
    return record, mime, raw


def profile_name(plan):
    return plan["profile_definition"]["name"] if plan["profile"] == "bespoke" else PROFILES[plan["profile"]]


def display_level(plan):
    name = LEVEL_NAMES[level_id(plan["level"])]
    if plan.get("coverage") == "custom":
        return f"Custom scope (based on {name})"
    return f"Bespoke / {name}" if plan["profile"] == "bespoke" else name




def assemble(path):
    plan = read_json(path)
    available = check_decisions(plan)
    root = path.resolve().parent
    source_cache = {}
    photo_hashes = check_photos(root, plan, source_cache)
    if plan["route"] == "person":
        plan["_identity"] = human_identity(root, plan)
    photo_hashes.update(check_technical_sources(root, plan))
    check_feature_matches(plan, available)
    prefix = f"{plan['subject']}__{plan['variant']}"
    base = f"{prefix}__{plan['version']}"
    rows, assets, seen = [], {}, {}
    for key in plan["approved_views"]:
        record, mime, raw = load_view(root, plan, key, prefix, source_cache, available.get(key))
        if plan["route"] == "person" and plan["views"][key]["origin"] in {"generated", "render", "artwork"}:
            record["prompt_sha256"] = check_render_prompt(root, plan["_identity"], plan["views"][key], key)
        need(record["file"] not in assets, f"Two view IDs map to the same delivery filename: {key}")
        previous = seen.get(record["sha256"])
        need(previous is None, f"Identical master for distinct views: {previous} and {key}")
        seen[record["sha256"]] = key
        rows.append(record)
        assets[record["file"]] = (mime, raw)
    board = make_board(plan, rows, assets, profile_name(plan), display_level(plan))
    sheet_path = f"sheet/{prefix}__sheet__{plan['version']}.svg"
    snapshot = digest(encoded({"plan": plan, "photos": photo_hashes, "views": rows, "board": digest(board)}))
    return plan, base, rows, assets, board, sheet_path, snapshot


def blank_reviews(rows):
    return {row["id"]: {stage: {"status": "pending", **dict.fromkeys(fields, "")}
                         for stage, fields in PASSES.items()} for row in rows}


def reviewed_board(review_path, snapshot, rows, board, sheet_path):
    review = read_json(review_path)
    need(review["snapshot"] == snapshot, "Stale review: prepare and inspect the current revision")
    entries = review["views"]
    need(set(entries) == {r["id"] for r in rows}, "Review does not cover every view")
    for key, entry in entries.items():
        for stage, fields in PASSES.items():
            item = entry[stage]
            need(item["status"] == "pass" and all(words(item.get(k)) for k in fields),
                 f"Unfinished or failed {stage} review: {key}")
    path = review_path.with_name(Path(sheet_path).name)
    need(path.read_bytes() == board, "Review board differs from final board")
    return path, review.get("owner", {})


def prepare(path, out):
    _, _, rows, _, board, sheet_path, snapshot = assemble(path)
    out.mkdir(parents=True, exist_ok=True)
    # Short working paths also fit Windows hosts without long-path support.
    # The full digest in the record still binds the review and the approval.
    directory = out / snapshot[:24]
    board_name = Path(sheet_path).name
    review = directory / "review.json"
    if not directory.exists():
        with tempfile.TemporaryDirectory(dir=out) as scratch:
            staged = Path(scratch) / "proof"
            staged.mkdir()
            (staged / board_name).write_bytes(board)
            owner = {"snapshot": None, "approval_reply": "", "delivery_reply": ""}
            (staged / "review.json").write_bytes(encoded({"snapshot": snapshot, "views": blank_reviews(rows), "owner": owner}))
            try:
                staged.rename(directory)
            except OSError:
                if not directory.is_dir():
                    raise
    need(read_json(review).get("snapshot") == snapshot, "Existing proof directory belongs to another snapshot")
    need((directory / board_name).read_bytes() == board, "Existing proof board differs from the current board")
    return review


def pack(path, review_path, out):
    plan, base, rows, assets, board, sheet_path, snapshot = assemble(path)
    _, owner = reviewed_board(review_path, snapshot, rows, board, sheet_path)
    need(owner.get("snapshot") == snapshot and words(owner.get("approval_reply")),
         "Record the owner's approval of this exact proof")
    need(words(owner.get("delivery_reply")), "Record the owner's request for final delivery")
    specs = {k: {field: entry[field] for field in ("status", "value", "basis_label") if field in entry}
             for k, entry in plan["specifications"].items()}
    manifest = {k: plan[k] for k in ("title", "subject", "variant", "version", "route", "profile",
                                      "purpose", "intended_use", "activities", "approved_views")}
    if plan.get("covered_by"):
        manifest["covered_by"] = {key: value["view"] for key, value in plan["covered_by"].items()}
    if plan.get("appearance_details"):
        manifest["appearance_details"] = {
            code: {key: item[key] for key in ("action", "title", "specification") if key in item}
            for code, item in plan["appearance_details"].items()}
    if plan["profile"] == "bespoke":
        manifest["profile_name"] = profile_name(plan)
    if "credit" in plan:
        manifest["credit"] = plan["credit"]
    if plan["route"] == "person":
        manifest["locked_identity"] = {k: plan["_identity"][k] for k in ("appearance_id", "appearance", "wardrobe", "variant")}
    manifest.update(level=level_id(plan["level"]), level_name=display_level(plan), coverage=plan.get("coverage", "catalog"))
    manifest.update(specifications=specs, presentation=public_presentation(plan),
                    omitted_views=list(plan.get("omitted_views", {})), views=rows,
                    sheet=sheet_path, sheet_sha256=digest(board), snapshot=snapshot)
    for row in rows:
        row["review"] = {stage: "pass" for stage in PASSES}
    files = {name: raw for name, (_, raw) in assets.items()}
    files.update({sheet_path: board, "manifest.json": encoded(manifest)})
    out.mkdir(parents=True, exist_ok=True)
    dest = out / (base + ".zip")
    with tempfile.NamedTemporaryFile(dir=out, suffix=".tmp", delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as archive:
            for name, raw in files.items():
                archive.writestr(name, raw)
        with zipfile.ZipFile(temp) as archive:
            need(archive.namelist() == list(files), "Archive membership mismatch")
            for name, raw in files.items():
                need(archive.read(name) == raw, f"Archive verification failed: {name}")
        if os.name == "nt":
            os.rename(temp, dest)  # atomic and fails if this delivery version already exists
        else:
            os.link(temp, dest)
        return dest
    finally:
        temp.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    levels = sub.add_parser("list-levels", help="Offer all three levels for a new subject without starting a proof")
    levels.add_argument("profile", choices=PROFILES)
    listing = sub.add_parser("list-views", help="Show an exact cumulative shot list before collecting references")
    listing.add_argument("profile", choices=PROFILES)
    listing.add_argument("level", help="Essential, Standard or Master")
    listing.add_argument("--activity", action="append", default=[], help="Applicable feature, optionally feature:instance")
    listing.add_argument("--include-optional", action="store_true", help="Also list specialist performance views")
    listing.add_argument("--show-roles", action="store_true", help="Distinguish core, appearance and supplemental views")
    profiles = sub.add_parser("list-profiles", help="Show available profiles and features by subject route")
    profiles.add_argument("route", choices=sorted(ROUTES))
    prompt = sub.add_parser("view-prompt", help="Print the exact locked human prompt before generating a view")
    prompt.add_argument("plan", type=Path)
    prompt.add_argument("code")
    for action in ("prepare", "reviewed-proof", "pack"):
        parser = sub.add_parser(action)
        parser.add_argument("plan", type=Path)
        if action != "prepare":
            parser.add_argument("review", type=Path)
        if action != "reviewed-proof":
            parser.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    try:
        if args.action == "view-prompt":
            plan = read_json(args.plan)
            available = check_decisions(plan)
            need(plan.get("route") == "person" and args.code in plan["approved_views"],
                 "Choose an approved view in a human job")
            check_view_source(plan, args.code, available.get(args.code))
            print(human_view_prompt(human_identity(args.plan.resolve().parent, plan), plan["views"][args.code]))
            print(f"Use a neutral gray studio background in this image (sRGB {plan['presentation']['background']}).")
            return
        if args.action == "list-levels":
            print(PROFILES[args.profile])
            print("Level\tCore views\tConditional views before subject-specific additions")
            for name in LEVEL_NAMES.values():
                views = required_views(args.profile, name, [])
                core = sum(view_role(args.profile, row) == "core" for row in views.values())
                print(name, core, len(views) - core, sep="\t")
            print("Which level do you want for this subject?")
            return
        if args.action == "list-profiles":
            for key, name in PROFILES.items():
                if PROFILE_ROUTES[key] == args.route:
                    options = sorted({r["option"] for r in available_features(args.route, key)})
                    print(key, name, ", ".join(options), sep="\t")
            return
        if args.action == "list-views":
            views = required_views(args.profile, args.level, args.activity, include_optional=args.include_optional)
            for code, row in views.items():
                fields = [code, row["title"]]
                if args.show_roles:
                    fields.append(view_role(args.profile, row))
                print("\t".join(fields))
            if args.show_roles:
                print(f"{len(views)} catalog entries before checking subject features")
            else:
                print(f"{len(views)} individual views")
            return
        if args.action == "reviewed-proof":
            _, _, rows, _, board, sheet_path, snapshot = assemble(args.plan)
            result, _ = reviewed_board(args.review, snapshot, rows, board, sheet_path)
        elif args.action == "prepare":
            result = prepare(args.plan, args.out)
        else:
            result = pack(args.plan, args.review, args.out)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, SyntaxError, Image.DecompressionBombError) as exc:
        cli.exit(1, f"Delivery blocked: {exc}\n")
    print(result)


if __name__ == "__main__":
    main()
