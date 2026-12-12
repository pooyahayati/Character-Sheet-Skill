"""End-to-end packaging and failure gates. Owner replies and visual notes are simulated here."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image

from human_fixture import create_human_job, simulate_release, tool


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = create_human_job(self.root)
        self.plan = tool.read_json(self.path)
        self.out = self.root / "delivery"

    def write(self, plan):
        self.path.write_bytes(tool.encoded(plan))

    def prepare(self):
        return tool.prepare(self.path, self.root / "proof")

    def reviewed(self):
        return simulate_release(self.prepare())

    def blocked(self, plan, pattern):
        self.write(plan)
        with self.assertRaisesRegex(ValueError, pattern):
            self.prepare()

    def test_six_catalog_scopes_extract_sheet_and_all_masters(self):
        for profile, counts in [("portrait", (3, 5, 10)), ("full-body", (4, 7, 13))]:
            previous = set()
            for level, count in zip(("Essential", "Standard", "Master"), counts, strict=True):
                with self.subTest(profile=profile, level=level):
                    job = self.root / profile / level
                    plan_path = create_human_job(job, profile, level)
                    plan = tool.read_json(plan_path)
                    plan["presentation"].update(layout="sectioned", layout_reply="Keep the sectioned layout.")
                    plan_path.write_bytes(tool.encoded(plan))
                    self.assertLess(previous, set(plan["approved_views"]))
                    previous = set(plan["approved_views"])
                    review = simulate_release(tool.prepare(plan_path, job/"proof"))
                    archive_path = tool.pack(plan_path, review, job/"delivery")
                    unpacked = job/"extracted"
                    with ZipFile(archive_path) as archive:
                        self.assertIsNone(archive.testzip())
                        self.assertEqual(len(archive.namelist()), count+2)
                        archive.extractall(unpacked)
                    manifest = tool.read_json(unpacked/"manifest.json")
                    self.assertEqual(manifest["approved_views"], plan["approved_views"])
                    self.assertEqual(manifest["level_name"], level)
                    self.assertEqual(manifest["coverage"], "catalog")
                    self.assertEqual(len(manifest["views"]), count)
                    self.assertEqual(len(list(unpacked.rglob("*.svg"))), 1)
                    self.assertEqual(len(list((unpacked/"views").iterdir())), count)
                    board_path = unpacked/manifest["sheet"]
                    self.assertEqual(hashlib.sha256(board_path.read_bytes()).hexdigest(), manifest["sheet_sha256"])
                    sheet = ET.parse(board_path)
                    images = sheet.findall(".//{*}image")
                    captions = [n.text for n in sheet.findall(".//{*}text")]
                    for value in (plan["title"], "Specifications", "Property", "Value / description", "Basis",
                                  "Color", "As recorded in the source files", "Dimensions", "Omitted by agreement"):
                        self.assertIn(value, captions)
                    self.assertTrue(any(level in text for text in captions))
                    for field in ("scope_source", "level_reply", "approval_reply", "delivery_reply", "likeness_basis"):
                        self.assertNotIn(field, json.dumps(manifest))
                    for row, img in zip(manifest["views"], images, strict=True):
                        code = row["id"]
                        expected = f"human-fixture__sitting-a__{code}__v01.png"
                        self.assertEqual(row["file"], "views/"+expected)
                        self.assertIn(expected, captions)
                        self.assertIn(code, captions)
                        self.assertIn(row["title"], captions)
                        self.assertEqual(row["review"], {"master": "pass", "board": "pass"})
                        asset = unpacked/row["file"]
                        raw = asset.read_bytes()
                        self.assertEqual(raw, (job/plan["views"][code]["master"]).read_bytes())
                        self.assertEqual(raw, base64.b64decode(img.get("href").split(",", 1)[1]))
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                        with Image.open(asset) as master:
                            master.load()
                            self.assertEqual(list(master.size), row["pixels"])

    def test_public_cli_lists_prepares_and_packs(self):
        cli = [sys.executable, "-B", str(Path(tool.__file__).resolve())]
        result = subprocess.run(cli+["list-views", "portrait", "master", "--activity", "smile"],
                                check=True, text=True, capture_output=True)
        self.assertIn("add-smile-front\tSmile Front", result.stdout)
        self.assertIn("11 individual views", result.stdout)
        result = subprocess.run(cli+["prepare", str(self.path), "--out", str(self.root/"proof")],
                                check=True, text=True, capture_output=True)
        review = simulate_release(Path(result.stdout.strip()))
        result = subprocess.run(cli+["pack", str(self.path), str(review), "--out", str(self.out)],
                                check=True, text=True, capture_output=True)
        self.assertTrue(Path(result.stdout.strip()).is_file())

    def test_active_route_and_explicit_subject_profile_before_levels(self):
        for route in ("avatar", "jewelry", "product", "object"):
            self.blocked(dict(self.plan, route=route), "profile belonging")
        self.blocked(dict(self.plan, route="other"), "supported subject route")
        self.blocked(dict(self.plan, profile="unknown"), "Select a catalog profile")
        self.blocked(dict(self.plan, level="auto"), "Choose Essential")
        self.blocked(dict(self.plan, level_reply="pending"), "Record the user's choice")
        self.blocked(dict(self.plan, scope_source=" "), "agreed scope")
        self.blocked(dict(self.plan, likeness_basis="?"), "basis")

    def test_locked_prompt_cli_precedes_capture_and_costumes_use_separate_variants(self):
        key = "rp-neutral-front"
        view = self.plan["views"][key]
        view["direction"] = "Hold a neutral expression facing the camera."
        view.update(master="future.png", native_source="future.png", origin="generated", evidence="documented")
        self.write(self.plan)
        self.assertFalse((self.root/view["master"]).exists())
        cli = [sys.executable, "-B", str(Path(tool.__file__).resolve()), "view-prompt", str(self.path), key]
        prompt = subprocess.run(cli, check=True, text=True, capture_output=True).stdout.rstrip("\n")
        lock = tool.read_json(self.root/"identity.json")
        lines = prompt.splitlines()
        self.assertEqual(lines[2:5], [lock["appearance"], lock["wardrobe"], view["direction"]])
        self.assertIn(key, lines[1])
        self.assertIn("144 x 144", lines[-2])
        self.assertIn(self.plan["presentation"]["background"], lines[-1])
        with self.assertRaisesRegex(ValueError, "separate wardrobe variant"):
            tool.required_views("performance", "Essential", ["styling-variant:evening-suit"])

    def test_legacy_level_ids_show_current_english_names(self):
        for key, name in (("base", "Essential"), ("advanced", "Standard"), ("full", "Master")):
            plan_path = create_human_job(self.root/key, "portrait", key)
            proof = tool.prepare(plan_path, self.root/"proof")
            board = next(proof.parent.glob("*.svg")).read_text(encoding="utf-8")
            self.assertIn(f"{name}  /", board)
            self.assertIn("Portrait", board)

    def test_both_missing_master_and_minimum_dropped_from_approved_list_block(self):
        key = "rp-left-profile"
        del self.plan["views"][key]
        self.blocked(self.plan, "approved view list")
        self.plan["approved_views"].remove(key)
        self.plan["omitted_views"] = {key: {"reason": "No capture.", "reply": "Leave it out."}}
        self.blocked(self.plan, "Missing required views.*rp-left-profile")

    def test_custom_scope_records_all_omissions_and_labels_public_artifacts(self):
        key = "rp-left-profile"
        self.plan["approved_views"].remove(key)
        del self.plan["views"][key]
        self.plan["coverage"] = "custom"
        self.blocked(self.plan, "explicit approval")
        self.plan["custom_scope_reply"] = "Simulated owner approves a custom study without the left profile."
        self.blocked(self.plan, "Document every omitted")
        self.plan["omitted_views"] = {key: {"reason": "No matching capture."}}
        self.blocked(self.plan, "omission")
        self.plan["omitted_views"][key]["reply"] = self.plan["custom_scope_reply"]
        self.write(self.plan)
        with ZipFile(tool.pack(self.path, self.reviewed(), self.out)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["level_name"], "Custom scope (based on Standard)")
            self.assertEqual(manifest["omitted_views"], [key])
            self.assertIn(b"Custom scope (based on Standard)", archive.read(manifest["sheet"]))

    def test_activity_additions_enforced_at_each_level(self):
        for profile in ("portrait", "full-body"):
            for level in tool.LEVEL_NAMES.values():
                base = tool.required_views(profile, level, [])
                result = tool.required_views(profile, level, ["smile", "speaking", "seated", "grip"])
                self.assertEqual(set(result)-set(base), {"add-smile-front", "add-speaking-front", "add-seated-side",
                                                         "add-grip-contact-detail"})
        self.blocked(dict(self.plan, activities=["grip"]), "Missing required views.*add-grip")
        self.blocked(dict(self.plan, activities=["invent"]), "activities")

    def test_tampered_canonical_title_or_wrong_profile_code_blocks(self):
        key = "rp-neutral-front"
        self.plan["views"][key]["title"] = "Facing Left"
        self.blocked(self.plan, "catalog title")
        self.plan["views"][key]["title"] = "Neutral Front"
        self.plan["views"]["rb-standing-front"] = dict(self.plan["views"][key], title="Standing Front")
        self.plan["approved_views"].append("rb-standing-front")
        self.blocked(self.plan, "Wrong profile")

    def test_public_copy_must_be_english_private_replies_may_be_localized(self):
        self.plan["level_reply"] = "سطح استاندارد"
        self.write(self.plan)
        self.assertTrue(self.prepare().is_file())
        for field in ("title", "intended_use", "credit"):
            self.blocked(dict(self.plan, **{field: "عنوان فارسی"}), "English")
        self.plan["specifications"]["color"]["value"] = "نامشخص"
        self.blocked(self.plan, "color")

    def test_every_required_spec_needs_an_answer_or_evidence(self):
        for field in tool.COMMON_FIELDS | tool.ROUTE_FIELDS["person"] | {"master-pixels"}:
            for state in ("absent", "pending", "proposed", "approved-proposal", "approved-omission"):
                with self.subTest(field=field, state=state):
                    plan = copy.deepcopy(self.plan)
                    if state == "absent":
                        del plan["specifications"][field]
                    else:
                        plan["specifications"][field] = {"status": state, "reason": "fixture"}
                    self.write(plan)
                    with self.assertRaises((ValueError, KeyError)):
                        self.prepare()

    def test_identity_checks_and_angle_evidence_required(self):
        key = "rp-left-profile"
        ref = self.plan["views"][key]["references"][0]
        for patch, message in [({"status": "retake"}, "suitable identity"), ({"status": "detail-only"}, "suitable identity"),
                               ({"shows": ["rp-neutral-front"]}, "shows this view"),
                               ({"sides_verified": False}, "subject's side"), ({"quality": ""}, "quality/light")]:
            plan = copy.deepcopy(self.plan)
            plan["photo_checks"][ref].update(patch)
            self.blocked(plan, message)
        self.plan["specifications"]["laterality"] = dict(self.plan["specifications"]["dimensions"])
        self.blocked(self.plan, "subject's side")

    def test_detail_only_reference_and_consented_native_crop(self):
        self.path = create_human_job(self.root, level="Master")
        plan = tool.read_json(self.path)
        key = "rp-eye-region-detail"
        view = plan["views"][key]
        plan["photo_checks"][view["references"][0]]["status"] = "detail-only"
        rect = (12, 14, 108, 78)
        with Image.open(self.root/view["native_source"]) as source:
            source.crop(rect).save(self.root/"crop.png")
        view.update(master="crop.png", pixel_spec="eye-pixels", native_crop=[12, 14, 96, 64])
        plan["specifications"]["eye-pixels"] = {"status": "user-specified", "value": [96, 64],
                                                 "reply": "Fixture chooses the actual crop resolution."}
        self.write(plan)
        self.assertTrue(self.prepare().is_file())
        view["native_crop"][2] = 50
        self.blocked(plan, "Insufficient native detail")

    def test_a_rejected_unreadable_upload_does_not_block_independent_good_views(self):
        self.plan["references"]["blurry"] = "Excluded input, unreadable image."
        self.plan["photo_checks"]["blurry"] = dict(self.plan["photo_checks"]["capture-1"],
            file="rejected.raw", status="retake", shows=[], sides_verified=False)
        (self.root/"rejected.raw").write_bytes(b"damaged capture")
        self.write(self.plan)
        self.assertTrue(self.prepare().is_file())

    def test_image_relative_extra_can_only_fill_a_labeled_custom_scope(self):
        original = "rp-left-profile"
        extra = "extra-facing-image-left"
        view = self.plan["views"].pop(original)
        view.update(title="Facing Image Left", kind="angle", side_basis="image")
        self.plan["views"][extra] = view
        self.plan["approved_views"].remove(original)
        self.plan["approved_views"].append(extra)
        photo = self.plan["photo_checks"][view["references"][0]]
        photo.update(sides_verified=False, shows=[extra])
        self.blocked(self.plan, "Missing required views")
        reply = "Fixture owner agrees to the image-relative custom study."
        self.plan.update(coverage="custom", custom_scope_reply=reply,
                         omitted_views={original: {"reason": "Mirror status unresolved.", "reply": reply}})
        self.write(self.plan)
        self.assertTrue(self.prepare().is_file())
        view["side_basis"] = "subject"
        self.blocked(self.plan, "subject's side")
        view.update(side_basis="image", title="Left Profile")
        self.blocked(self.plan, "image-relative direction")

    def test_preparing_again_preserves_review_and_disallows_a_corrupted_proof(self):
        signed = self.reviewed()
        previous = signed.read_bytes()
        self.assertEqual(self.prepare(), signed)
        self.assertEqual(signed.read_bytes(), previous)
        next(signed.parent.glob("*.svg")).write_text("<svg/>", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Existing proof board differs"):
            self.prepare()

    def test_factual_view_requires_correct_source_and_cannot_be_an_estimate(self):
        key = "rp-neutral-front"
        view = self.plan["views"][key]
        view.update(evidence="approved-estimate")
        self.blocked(self.plan, "Unsupported factual")
        view.update(evidence="observed", origin="generated")
        self.blocked(self.plan, "direct capture")
        view.update(origin="photograph", native_source=self.plan["views"]["rp-left-profile"]["native_source"])
        self.blocked(self.plan, "assessed native capture")

    def test_illustration_needs_specific_approval_and_public_estimate_labels(self):
        self.plan["purpose"] = "concept-preview"
        key = "rp-right-profile"
        self.plan["views"][key].update(origin="generated", evidence="approved-estimate", decision="color")
        self.blocked(self.plan, "explicit approval")
        self.plan["specifications"]["unseen-ear"] = {
            "status": "approved-proposal", "value": "Illustrative ear outline",
            "reason": "Right ear is hidden.", "reply": "Fixture approves this specific illustration only.",
            "covers": [key]}
        self.plan["views"][key]["decision"] = "unseen-ear"
        view = self.plan["views"][key]
        view.update(direction="Show the right profile.", submitted_prompt="right-profile.txt")
        lock = tool.read_json(self.root/"identity.json")
        (self.root/"right-profile.txt").write_text(tool.human_view_prompt(self.plan, lock, key), encoding="utf-8")
        self.write(self.plan)
        with ZipFile(tool.pack(self.path, self.reviewed(), self.out)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            row = next(r for r in manifest["views"] if r["id"] == key)
            self.assertIn("rp-right-profile-estimate__", row["file"])
            self.assertEqual(row["evidence"], "approved-estimate")
            self.assertIn(b"approved-estimate", archive.read(manifest["sheet"]))

    def test_duplicate_pixels_and_duplicate_scope_codes_block(self):
        key = "rp-left-profile"
        view = self.plan["views"][key]
        source = self.root / self.plan["views"]["rp-neutral-front"]["master"]
        (self.root/view["master"]).write_bytes(source.read_bytes())
        self.blocked(self.plan, "Identical master")
        self.plan["approved_views"].append(key)
        self.blocked(self.plan, "Repeated view ID")

    def test_bad_pixels_and_unreadable_or_outside_files_block(self):
        key = "rp-neutral-front"
        for mode in ("missing", "wrong-size", "unreadable", "outside"):
            plan = copy.deepcopy(self.plan)
            if mode == "wrong-size":
                plan["specifications"]["master-pixels"]["value"] = [512, 512]
            else:
                plan["views"][key]["master"] = {"missing": "missing.png", "outside": "../capture.png",
                                                "unreadable": "bad.png"}[mode]
            (self.root/"bad.png").write_bytes(b"not an image")
            self.write(plan)
            with self.assertRaises((ValueError, OSError)):
                self.prepare()

    def test_both_visual_passes_and_real_owner_fields_are_required(self):
        proof = self.reviewed()
        baseline = tool.read_json(proof)
        for stage, fields in tool.PASSES.items():
            for field in ("status", *fields):
                altered = copy.deepcopy(baseline)
                altered["views"]["rp-left-profile"][stage][field] = "fail" if field == "status" else ""
                proof.write_bytes(tool.encoded(altered))
                with self.assertRaisesRegex(ValueError, "rp-left-profile"):
                    tool.pack(self.path, proof, self.out)
        for field in ("approval_reply", "delivery_reply", "snapshot"):
            altered = copy.deepcopy(baseline)
            altered["owner"][field] = ""
            proof.write_bytes(tool.encoded(altered))
            with self.assertRaisesRegex(ValueError, "owner"):
                tool.pack(self.path, proof, self.out)
        self.assertFalse(self.out.exists())

    def test_edits_invalidate_review_and_prior_owner_approval(self):
        first = self.reviewed()
        old = tool.read_json(first)
        self.plan["title"] += " Revised"
        self.write(self.plan)
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.path, first, self.out)
        latest = self.reviewed()
        self.assertNotEqual(first.parent, latest.parent)
        mixed = tool.read_json(latest)
        mixed["owner"] = old["owner"]
        latest.write_bytes(tool.encoded(mixed))
        with self.assertRaisesRegex(ValueError, "owner"):
            tool.pack(self.path, latest, self.out)

    def test_independent_photo_replacement_invalidates_review(self):
        view = self.plan["views"]["rp-neutral-front"]
        # The delivered reconstruction stays unchanged while its independent photo changes.
        view.update(master="render.png", native_source="render.png", origin="render", evidence="documented")
        view.update(direction="Show the neutral front.", submitted_prompt="neutral-front.txt")
        lock = tool.read_json(self.root/"identity.json")
        (self.root/"neutral-front.txt").write_text(tool.human_view_prompt(self.plan, lock, "rp-neutral-front"), encoding="utf-8")
        with Image.open(self.root/self.plan["photo_checks"]["capture-1"]["file"]) as source:
            source.save(self.root/"render.png")
        self.write(self.plan)
        proof = self.reviewed()
        Image.new("RGB", (144, 144), "green").save(self.root/self.plan["photo_checks"]["capture-1"]["file"])
        with self.assertRaisesRegex(ValueError, "Stale review"):
            tool.pack(self.path, proof, self.out)

    def test_tampered_board_and_duplicate_publish_preserve_existing_zip(self):
        proof = self.reviewed()
        delivered = tool.pack(self.path, proof, self.out)
        previous = delivered.read_bytes()
        with self.assertRaises(FileExistsError):
            tool.pack(self.path, proof, self.out)
        self.assertEqual(list(self.out.iterdir()), [delivered])
        next(proof.parent.glob("*.svg")).write_text("<svg/>", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "board differs"):
            tool.pack(self.path, proof, self.out)
        self.assertEqual(delivered.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
