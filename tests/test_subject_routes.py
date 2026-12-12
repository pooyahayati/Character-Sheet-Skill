"""Catalog, evidence and ZIP acceptance tests. Owner decisions in these tests are fictional."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw

from human_fixture import presentation, simulate_release, tool


def route_plan(root, profile, level="Master", options=None):
    root.mkdir(exist_ok=True, parents=True)
    route = tool.PROFILE_ROUTES[profile]
    options = options or []
    wanted = tool.required_views(profile, level, options)
    fields = tool.COMMON_FIELDS | tool.ROUTE_FIELDS[route]
    specs = {k: {"status": "user-specified", "value": "Test value for " + k,
                 "reply": "Simulated owner specifies this fixture value."} for k in fields}
    specs["output-pixels"] = {"status": "user-specified", "value": [64, 80], "reply": "Native test pixels."}
    specs["test-design"] = {"status": "approved-proposal", "value": "Distinct orientation markers for each panel",
                            "covers": list(wanted), "reason": "Synthetic workflow test",
                            "reply": "Fixture owner approves the listed markers and orientation."}
    plan = dict(route=route, profile=profile, purpose="design", intended_use="Package test",
                subject="fixture", level_subject="fixture", variant="a", version="v01", title="Route Test",
                scope_source="Simulated owner agrees to the list.", level=level, level_reply=level,
                activities=options, references={"brief": "Fictional marker design"}, specifications=specs,
                presentation=presentation(), approved_views=list(wanted), views={})
    if route == "avatar":
        plan["avatar_basis"] = "original"
    plan["feature_facts"] = {k: {"included": k in options or (k == "clasp" and "clasp-hinge" in options),
                                 "reply": "Simulated owner identified this feature in the test unit."}
                             for k in ("asymmetric-pair", "attached-pendant", "clasp", "clasp-hinge")}
    for i, (code, row) in enumerate(wanted.items()):
        image = Image.new("RGB", (64, 80), "#D6D6D6")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((13, 16, 51, 65), radius=6, fill=(30 + i, 50, 180))
        draw.text((21, 32), str(i), fill="white")
        file = f"panel-{i}.png"
        image.save(root / file)
        plan["views"][code] = {"master": file, "native_source": file, "title": row["title"], "visible_side": row["title"],
            "pixel_spec": "output-pixels", "origin": "render", "evidence": "approved-design", "decision": "test-design",
            "references": ["brief"]}
    return plan


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.job = self.root / "plan.json"

    def prepare(self, plan):
        self.job.write_bytes(tool.encoded(plan))
        return tool.prepare(self.job, self.root / "p")

    def blocked(self, plan, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            self.prepare(plan)

    def test_all_new_profiles_and_all_tiers_package_exact_files(self):
        count = 0
        for profile, route in tool.PROFILE_ROUTES.items():
            if route == "person":
                continue
            prior = set()
            for tier in tool.LEVEL_NAMES.values():
                with self.subTest(profile=profile, tier=tier):
                    plan = route_plan(self.root, profile, tier)
                    plan["presentation"].update(layout="landscape", layout_version=3)
                    self.assertLess(prior, set(plan["approved_views"]))
                    prior = set(plan["approved_views"])
                    proof = self.prepare(plan)
                    with ZipFile(tool.pack(self.job, simulate_release(proof), self.root / str(count))) as archive:
                        manifest = json.loads(archive.read("manifest.json"))
                        board = ET.fromstring(archive.read(manifest["sheet"]))
                        panels = {n.get("data-view-id"): n for n in board.findall(".//{*}g[@data-view-id]")}
                        self.assertEqual(set(panels), prior)
                        self.assertGreater(int(board.get("width")), int(board.get("height")))
                        self.assertIsNone(board.find(".//{*}g[@data-panel='production-notes']"))
                        self.assertEqual(archive.testzip(), None)
                        self.assertEqual(manifest["level_name"], tier)
                        self.assertEqual(set(archive.namelist()), {manifest["sheet"], "manifest.json", *(r["file"] for r in manifest["views"])})
                        for r in manifest["views"]:
                            label = panels[r["id"]].find("{*}title").text
                            self.assertEqual(panels[r["id"]].get("data-file"), r["file"])
                            self.assertIn(r["title"], label)
                            self.assertIn(Path(r["file"]).name, label)
                            self.assertEqual(hashlib.sha256(archive.read(r["file"])).hexdigest(), r["sha256"])
                    count += 1
        self.assertEqual(count, 66)

    def test_sparse_landscape_uses_space_and_preserves_every_master(self):
        plan = route_plan(self.root, "faceted-gem", "Master")
        boards = []
        for version in (2, 3):
            plan["presentation"].update(layout="landscape", layout_version=version, layout_reply="Compare both layouts.")
            proof = self.prepare(plan)
            boards.append(ET.parse(next(proof.parent.glob("*.svg"))))
        old, new = boards
        def display_widths(board):
            return {n.get("data-view"): min(float(n.get("width")), float(n.get("height"))*64/80)
                    for n in board.findall(".//{*}image")}
        before, after = display_widths(old), display_widths(new)
        self.assertEqual(set(before), set(after))
        self.assertGreater(min(after.values()), min(before.values()) * 1.15)
        self.assertEqual({n.get("data-view"): n.get("href") for n in old.findall(".//{*}image")},
                         {n.get("data-view"): n.get("href") for n in new.findall(".//{*}image")})
        spec = new.find(".//{*}g[@data-panel='specifications']")
        self.assertIn("Construction", [n.text for n in spec.findall("{*}text")])

    def test_route_fields_and_design_decision_cannot_be_guessed(self):
        for profile in ("flat-avatar", "solid-object", "bag", "pendant"):
            p = route_plan(self.root, profile)
            key = p["approved_views"][-1]
            p["specifications"]["test-design"]["covers"].remove(key)
            self.blocked(p, "decision must cover")
            for field in tool.ROUTE_FIELDS[p["route"]]:
                missing = copy.deepcopy(p)
                del missing["specifications"][field]
                self.blocked(missing, "Required specification")
            p["purpose"] = "documentary"
            self.blocked(p, "Unsupported factual")

    def test_documented_model_needs_matching_revision_orientation_and_fingerprint(self):
        p = route_plan(self.root, "pendant", "Essential")
        (self.root/"technical.txt").write_text("Fixture inspection drawing, revision A", encoding="utf-8")
        p["references"]["model"] = "Local drawing"
        p["purpose"] = "documentary"
        p["technical_checks"] = {"model": dict(file="technical.txt", kind="drawing", revision="A",
            coverage_note="All three projections are in the test source.", shows=list(p["views"]), sides_verified=True)}
        for v in p["views"].values():
            v.update(origin="render", evidence="documented", references=["model"])
        proof = simulate_release(self.prepare(p))
        (self.root/"technical.txt").write_text("Different drawing", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.job, proof, self.root/"out")
        p["technical_checks"]["model"]["sides_verified"] = False
        self.blocked(p, "subject's side")
        p["technical_checks"]["model"]["shows"] = ["pd-pendant-front"]
        self.blocked(p, "No assessed reference")
        p["views"]["pd-pendant-front"].update(evidence="observed", origin="photograph")
        self.blocked(p, "assessed native capture")

    def test_clasp_pendant_pair_and_viseme_expansion(self):
        levels = list(tool.LEVEL_NAMES.values())
        for tier, adds in zip(levels, (2, 5, 8), strict=True):
            plain = tool.required_views("necklace", tier, [])
            extra = tool.required_views("necklace", tier, ["clasp-hinge", "attached-pendant"])
            self.assertEqual(len(extra)-len(plain), adds)
        p = route_plan(self.root, "earring", "Master", ["asymmetric-pair"])
        self.assertEqual(len(p["views"]), 21)
        self.assertIn("er-lower-edge-detail-right", p["views"])
        del p["views"]["er-whole-front-left"]
        p["approved_views"].remove("er-whole-front-left")
        self.blocked(p, "Missing required views")
        with self.assertRaisesRegex(ValueError, "instance"):
            tool.required_views("flat-avatar", "Master", ["mouth-shape"])
        mouth = tool.required_views("flat-avatar", "Master", ["mouth-shape:aa", "mouth-shape:oh"])
        self.assertIn("add-mouth-shape-aa", mouth)
        self.assertIn("add-mouth-shape-oh", mouth)
        p = route_plan(self.root, "flat-avatar", "Essential", ["mouth-shape:viseme_O", "mouth-shape:viseme_o"])
        with ZipFile(tool.pack(self.job, simulate_release(self.prepare(p)), self.root/"rig")) as archive:
            m = json.loads(archive.read("manifest.json"))
            self.assertTrue({"Mouth Shape / viseme_O", "Mouth Shape / viseme_o"} <= {r["title"] for r in m["views"]})
            self.assertEqual(len({r["file"].lower() for r in m["views"]}), 4)
        with self.assertRaisesRegex(ValueError, "Unsupported activities"):
            tool.required_views("pendant", "Master", ["mouth-shape:aa"])

    def test_likeness_based_design_needs_photographic_identity(self):
        p = route_plan(self.root, "avatar-head")
        p.update(avatar_basis="likeness", likeness_basis="Simulated owner basis")
        p["specifications"].update({k: p["specifications"]["style"] for k in tool.ROUTE_FIELDS["person"]})
        self.blocked(p, "Assess the supplied photographs")

    def test_unknown_clasp_is_not_treated_as_an_absent_clasp(self):
        p = route_plan(self.root, "necklace")
        del p["feature_facts"]["clasp"]
        self.blocked(p, "whether the unit includes this feature: clasp")
        p["feature_facts"]["clasp"] = {"included": True, "reference": "brief"}
        self.blocked(p, "disagree with the confirmed feature")

    def test_feature_overlap_requires_agreement_and_cannot_replace_minimum(self):
        p = route_plan(self.root, "device", "Standard", ["controls"])
        code = "add-control-panel-detail"
        del p["views"][code]
        p["approved_views"].remove(code)
        self.blocked(p, "Missing required views")
        p["covered_by"] = {code: {"view": "dv-working-area-detail", "reason": "Controls fill the frame.", "reply": ""}}
        self.blocked(p, "Confirm the existing view")
        p["covered_by"][code]["reply"] = "Fixture agrees this panel is the control detail."
        self.assertTrue(self.prepare(p).is_file())
        p["covered_by"]["dv-device-front"] = p["covered_by"][code]
        self.blocked(p, "Confirm the existing view")

    def test_unlisted_subtype_requires_three_agreed_tiers(self):
        p = route_plan(self.root, "two-sided-object", "Essential")
        p["profile"] = "bespoke"
        self.blocked(p, "bespoke profile")
        allrows = {}
        for tier, names in zip(tool.LEVEL_NAMES.values(), [["Face A", "Face B"], ["Join"], ["Rim"]]):
            allrows[tier] = [dict(code="extra-"+n.lower().replace(" ","-"), title=n, kind="angle") for n in names]
        p["profile_definition"] = dict(name="Joined study", reply="Simulated bespoke profile approval.", tiers=allrows)
        old = list(p["views"].values())
        p["views"] = {r["code"]: dict(v, title=r["title"], side_basis="none") for v,r in zip(old, allrows["Essential"], strict=True)}
        p["approved_views"] = list(p["views"])
        p["specifications"]["test-design"]["covers"] = list(p["views"])
        self.assertTrue(self.prepare(p).is_file())
        del allrows["Master"]
        self.blocked(p, "all three")
