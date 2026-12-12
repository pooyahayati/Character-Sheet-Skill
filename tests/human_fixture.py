"""Technical fixtures. The colored test targets and quoted replies simulate a human job."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "character-sheet-skill" / "scripts"))
import pack_sheet as tool


def presentation():
    return {"background": "#D6D6D6", "reply": "Simulated owner approves the neutral studio gray.",
            "overview": "Native test targets exercise the reference sheet workflow.", "palette": [],
            "palette_omission_reply": "The fixture owner omits subject swatches."}


def create_human_job(root, profile="portrait", level="Standard", activities=None, pixels=144, *, include_optional=False):
    root.mkdir(exist_ok=True, parents=True)
    (root / "captures").mkdir(exist_ok=True)
    activities = activities or []
    catalog = tool.required_views(profile, level, activities, include_optional=include_optional)
    specs = {
        "size": {"status": "approved-omission", "reason": "No physical sizing in the fixture.",
                 "reply": "Fixture owner excludes nominal size and physical measurements."},
        "dimensions": {"status": "approved-omission", "reason": "No calibrated measurement.",
                       "reply": "Fixture owner excludes nominal size and physical measurements."},
        "color": {"status": "user-specified", "value": "As recorded in the source files",
                  "reply": "Fixture owner selects source appearance only."},
        "finish": {"status": "user-specified", "value": "Unretouched",
                   "reply": "Fixture owner selects unretouched output."},
        "appearance-epoch": {"status": "documented", "value": "Test sitting A", "reference": "brief"},
        "laterality": {"status": "documented", "value": "Subject-relative sides recorded in the test setup",
                       "reference": "brief"},
        "master-pixels": {"status": "user-specified", "value": [pixels, pixels],
                          "reply": "Fixture owner selects native resolution."},
    }
    plan = {"route": "person", "profile": profile, "purpose": "documentary",
            "subject": "human-fixture", "variant": "sitting-a", "version": "v01",
            "title": "Human Sheet Workflow Test", "intended_use": "Internal packaging test",
            "likeness_basis": "Simulated working record. The colored targets contain no person's likeness.",
            "scope_source": "Simulated owner agreed to these codes, sizes and omissions.",
            "level": level, "level_reply": level, "level_subject": "human-fixture", "activities": activities,
            "references": {"brief": "Fictional test brief"}, "photo_checks": {}, "specifications": specs,
            "identity_lock": "identity.json", "presentation": presentation(), "approved_views": list(catalog), "views": {}}
    lock = {"subject": plan["subject"], "variant": plan["variant"], "appearance_id": "test-sitting-a",
            "anchors": ["capture-1"], "appearance": "The fixed test figure has a single rectangular silhouette.",
            "wardrobe": "The technical target has a flat blue fill."}
    (root/"identity.json").write_bytes(tool.encoded(lock))
    for i, (code, row) in enumerate(catalog.items(), start=1):
        rel = f"captures/{code}.png"
        target = Image.new("RGB", (pixels, pixels), "#D6D6D6")
        pen = ImageDraw.Draw(target)
        pen.rounded_rectangle((pixels//4+i, pixels//4, 3*pixels//4, 3*pixels//4), radius=6, fill=(18, 30, 55+i))
        pen.text((5, 6), str(i), fill="black")
        target.save(root/rel)
        ref = f"capture-{i}"
        plan["references"][ref] = "Simulated independent input for " + row["title"]
        plan["photo_checks"][ref] = {"file": rel, "status": "usable", "shows": [code],
                                     "sides_verified": True, "quality": "Fixture quality record.",
                                     "orientation": "Fixture orientation record.", "identity": "Fixture identity record."}
        plan["views"][code] = {"title": row["title"], "visible_side": row["title"], "origin": "photograph",
                               "evidence": "observed", "references": [ref], "master": rel,
                               "native_source": rel, "pixel_spec": "master-pixels"}
        if tool.view_role(profile, row) == "appearance detail":
            spec = "look-" + code
            specs[spec] = {"status": "documented", "value": row["title"], "reference": ref, "region": "Marker"}
            plan.setdefault("appearance_details", {})[code] = dict(
                action="include", reference=ref, region="Marker", title=row["title"], specification=spec)
    path = root / "plan.json"
    path.write_bytes(tool.encoded(plan))
    return path


def simulate_release(review_path):
    record = tool.read_json(review_path)
    for code, entry in record["views"].items():
        for stage, fields in tool.PASSES.items():
            entry[stage] = {field: f"Simulated {field} inspection of {code}" for field in fields}
            entry[stage]["status"] = "pass"
    record["owner"] = {"snapshot": record["snapshot"], "approval_status": "approved",
                       "delivery_status": "requested", "approval_reply": "I approve this proof.",
                       "delivery_reply": "Send the final package."}
    review_path.write_bytes(tool.encoded(record))
    return review_path
