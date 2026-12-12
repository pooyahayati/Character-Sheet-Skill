"""Regression cases for intake, native evidence, proof consistency and final release."""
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

from PIL import Image, ImageDraw

from human_fixture import create_human_job, simulate_release, tool
from sample_job import create_job
from test_subject_routes import route_plan


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = create_human_job(self.root, "portrait", "Essential")
        self.plan = tool.read_json(self.path)
        self.plan["presentation"].update(layout="landscape", layout_version=3)
        self.out = self.root / "delivery"

    def prepare(self):
        self.path.write_bytes(tool.encoded(self.plan))
        return tool.prepare(self.path, self.root / "proof")

    def blocked(self, message):
        with self.assertRaisesRegex(ValueError, message):
            self.prepare()

    def release(self):
        review = simulate_release(self.prepare())
        path = tool.pack(self.path, review, self.out)
        with ZipFile(path) as archive:
            data = json.loads(archive.read("manifest.json"))
            sheet = ET.fromstring(archive.read(data["sheet"]))
            labels = " ".join(n.text or "" for n in sheet.findall(".//{*}text"))
            return data, labels

    def test_denial_deferral_and_non_delivery_do_not_release(self):
        review = simulate_release(self.prepare())
        baseline = tool.read_json(review)
        for key, value in (("approval_reply", "I reject this proof."), ("delivery_reply", "Do not deliver."),
                           ("approval_reply", "تأیید نکردم"), ("delivery_reply", "فعلاً نفرست"),
                           ("delivery_reply", "Approved"), ("approval_reply", "The levels look good"),
                           ("delivery_status", "pending"), ("approval_status", "revision-requested")):
            with self.subTest(key=key, value=value):
                changed = copy.deepcopy(baseline)
                changed["owner"][key] = value
                review.write_bytes(tool.encoded(changed))
                out = self.out / (key + "-" + hashlib.sha256(value.encode()).hexdigest()[:8])
                with self.assertRaisesRegex(ValueError, "owner"):
                    tool.pack(self.path, review, out)
                self.assertFalse(out.exists())

    def test_choice_cannot_be_carried_from_another_subject(self):
        self.plan["level_subject"] = "previous-person"
        self.blocked("user's choice")

    def test_one_reply_can_approve_and_request_the_same_proof(self):
        review = simulate_release(self.prepare())
        record = tool.read_json(review)
        reply = "تأیید می‌کنم و بسته نهایی را بده"
        record["owner"].update(approval_reply=reply, delivery_reply=reply)
        review.write_bytes(tool.encoded(record))
        self.assertTrue(tool.pack(self.path, review, self.out).exists())

    def test_declined_size_cannot_be_proposed_as_approved(self):
        self.plan["specifications"]["size"] = dict(
            status="approved-proposal", value="XL", reason="No measurement", reply="No, I did not approve XL.")
        self.blocked("answer for size")

    def test_level_mentions_and_delayed_choices_do_not_count(self):
        for text in ("سطح جامع را انتخاب نکردم", "Use the master photo", "I will choose Master later", "هر سه"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "choice"):
                tool.check_intake(dict(level="Master", level_reply=text))

    def test_persian_polite_choice(self):
        tool.check_intake(dict(level="Master", level_reply="جامع لطفاً"))

    def test_conflict_requires_an_affirmative_matching_identity(self):
        conflict = self.plan["subject_conflict"] = dict(
            requested="Film 2011", sourced="Film 2001", selected="Film 2001", field="appearance-epoch",
            reply="No. Do not use the 2001 version.")
        self.plan["specifications"]["appearance-epoch"]["value"] = "Film 2011"
        self.blocked("subject conflict")
        conflict["reply"] = "Use Film 2001."
        self.blocked("selected identity")
        self.plan["specifications"]["appearance-epoch"]["value"] = "Film 2001"
        self.assertTrue(self.prepare().is_file())

    def test_retake_never_supports_a_claim(self):
        plan = route_plan(self.root, "necklace", "Standard")
        plan["references"]["bad"] = "Rejected capture"
        plan["photo_checks"] = {"bad": dict(status="retake", file="missing.jpg", shows=[], quality="Blur",
                                             identity="Unverified", orientation="Cannot verify sides", sides_verified=False)}
        for area in ("material", "clasp", "swatch"):
            with self.subTest(area=area):
                self.plan = copy.deepcopy(plan)
                if area == "material":
                    self.plan["specifications"]["material"] = dict(status="documented", reference="bad",
                                                                   value="18-karat gold")
                elif area == "clasp":
                    self.plan["feature_facts"]["clasp"] = dict(included=False, reference="bad")
                else:
                    self.plan["presentation"]["palette"] = [
                        dict(label="Stone", hex="#334455", basis="specified color", reference="bad")]
                self.blocked("Unusable reference")

    def test_side_must_be_verified_on_native_capture(self):
        key = "rp-left-profile"
        view = self.plan["views"][key]
        photos = self.plan["photo_checks"]
        photos[view["references"][0]]["sides_verified"] = False
        photos["capture-1"]["shows"].append(key)
        view["references"].append("capture-1")
        self.blocked("subject's side")

    def test_hidden_clasp_remains_unknown_for_either_assumption(self):
        for present in (False, True):
            with self.subTest(present=present):
                self.plan = route_plan(self.root, "necklace", "Standard", ["clasp"] if present else [])
                fact = self.plan["feature_facts"]["clasp"]
                fact["reply"] = "قفل توی عکس معلوم نیست"
                self.blocked("feature decision")
                fact["reply"] = "بله" if present else "خیر"
                self.assertTrue(self.prepare().is_file())
                self.assertEqual(len(self.plan["views"]), 7 if present else 5)

    def test_no_framed_scene_on_any_route_even_with_a_stray_pixel(self):
        for profile in ("portrait", "full-body", "turnaround-avatar", "solid-object", "device", "set-ring"):
            with self.subTest(profile=profile):
                if profile not in ("portrait", "full-body"):
                    self.plan = route_plan(self.root, profile, "Essential")
                elif profile == "full-body":
                    self.plan = tool.read_json(create_human_job(self.root/"body", profile, "Essential"))
                    self.path = self.root/"body"/"plan.json"
                if profile != "full-body":
                    self.path = self.root/"plan.json"
                self.plan["presentation"]["background_mode"] = "matched"
                v = self.plan["views"][self.plan["approved_views"][0]]
                file = self.path.parent/v["master"]
                w, h = self.plan["specifications"][v["pixel_spec"]]["value"]
                image = Image.new("RGB", (w, h), "#D6D6D6")
                pen = ImageDraw.Draw(image)
                pen.rectangle((w//5, h//5, w*4//5, h*4//5), fill="#352521")
                pen.ellipse((w*2//5, h//4, w*3//5, h*3//4), fill="navy")
                image.putpixel((0, 0), (213, 213, 213))
                image.save(file)
                self.blocked("agreed neutral gray")

    def test_all_marked_matte_patches_must_match(self):
        view = self.plan["views"]["rp-neutral-front"]
        self.plan["presentation"]["background_mode"] = "matched"
        view["background_points"] = [[12, 16], [12, 105], [129, 15], [129, 105]]
        image = Image.new("RGB", (144, 144), "#D6D6D6")
        pen = ImageDraw.Draw(image)
        pen.rectangle((0, 0, 45, 143), fill="#34221E")
        pen.ellipse((48, 12, 105, 130), fill="#152436")
        image.save(self.root / view["master"])
        self.blocked("agreed neutral gray")

    def test_one_sided_studio_detail_with_multiple_clean_samples(self):
        self.path = create_human_job(self.root/"close", "portrait", "Master")
        self.plan = tool.read_json(self.path)
        v = self.plan["views"]["rp-eye-region-detail"]
        v["background_points"] = [[137, 8], [137, 77], [137, 130]]
        image = Image.new("RGB", (144, 144), "#D6D6D6")
        ImageDraw.Draw(image).ellipse((-300, -170, 118, 310), fill="#5E3928")
        image.save(self.path.parent/v["master"])
        self.assertTrue(self.prepare().is_file())

    def test_null_inset_cannot_hide_undersized_native(self):
        v = self.plan["views"]["rp-neutral-front"]
        with Image.open(self.root/v["master"]) as original:
            thumb = original.resize((36, 36))
        thumb.save(self.root/"small.png")
        thumb.resize((144, 144)).save(self.root/v["master"])
        v.update(native_source="small.png", content_box=None)
        self.plan["photo_checks"][v["references"][0]]["file"] = "small.png"
        self.blocked("Insufficient native detail")

    def test_recompressed_identical_pixels_cannot_replace_profile(self):
        front = self.root/self.plan["views"]["rp-neutral-front"]["master"]
        left = self.root/self.plan["views"]["rp-left-profile"]["master"]
        with Image.open(front) as image:
            image.save(left, compress_level=0)
        self.assertNotEqual(front.read_bytes(), left.read_bytes())
        self.blocked("Identical master")

    def test_state_changes_require_separate_files(self):
        for profile, activities, part in (("device", ["mechanism:lid"], "add-mechanism"),
                                           ("necklace", ["clasp"], "add-clasp"),
                                           ("turnaround-avatar", ["mouth-shape:aa", "mouth-shape:oo"], "add-mouth")):
            with self.subTest(profile=profile):
                self.plan = route_plan(self.root, profile, "Standard", activities)
                wanted = self.plan["approved_views"]
                aliases = self.plan["covered_by"] = {}
                for key in list(wanted):
                    if key.startswith(part):
                        wanted.remove(key)
                        del self.plan["views"][key]
                        aliases[key] = dict(view=wanted[0], reason="Same location", reply="Agreed")
                self.blocked("separate files")

    def grouped(self):
        rows = [dict(label=k.capitalize(), value=v.get("value", "Omitted by agreement"), fields=[k])
                for k, v in self.plan["specifications"].items() if k != "master-pixels"]
        self.plan["presentation"]["specification_groups"] = [dict(basis="Record", rows=rows)]
        return next(r for r in rows if r["fields"] == ["dimensions"])

    def test_grouped_values_cannot_invent_measurements(self):
        row = self.grouped()
        row["value"] = "900 kg"
        self.blocked("approved specification")
        row.update(value="Omitted by agreement", label="Material")
        self.blocked("matching specification label")

    def test_grouped_table_cannot_leak_unknown_private_fields(self):
        row = self.grouped()
        row["reply"] = "private-answer-marker"
        self.plan["presentation"]["specification_groups"][0]["notes"] = "private-comment-marker"
        self.plan["presentation"]["palette"] = [
            dict(label="Sample", hex="#223344", basis="specified color", reference="brief",
                 xy={"notes": "private-coordinates"})]
        data, labels = self.release()
        self.assertIn("Omitted by agreement", labels)
        self.assertNotIn("private-", json.dumps(data) + labels)

    def test_caption_and_visible_side_agree_with_the_view(self):
        key = "rp-left-profile"
        self.plan["presentation"]["captions"] = {key: "Right Profile"}
        self.blocked("approved title")
        del self.plan["presentation"]["captions"]
        self.plan["views"][key]["visible_side"] = "Right side of subject"
        self.blocked("Contradictory visible side")

    def test_physical_dimensions_never_double_as_pixels(self):
        self.plan["specifications"]["dimensions"] = dict(
            status="user-specified", reply="Native pixels", value=[144, 144])
        self.plan["views"]["rp-neutral-front"]["pixel_spec"] = "dimensions"
        self.blocked("separate output pixel")

    def test_missing_size_renders_as_omitted_even_with_null_value(self):
        self.plan["specifications"]["size"]["value"] = None
        _, labels = self.release()
        self.assertNotIn("None", labels)
        self.assertEqual(labels.count("Omitted by agreement"), 2)

    def test_calibrated_scale_requires_documented_measure(self):
        for profile in ("device", "solid-object", "set-ring"):
            with self.subTest(profile=profile):
                self.plan = route_plan(self.root, profile, "Essential", ["scale"])
                self.plan["specifications"]["dimensions"] = dict(
                    status="approved-omission", reason="No measurement", reply="Omit it.")
                self.blocked("calibration")
                self.plan["specifications"]["measured-scale"] = dict(
                    status="documented", reference="brief", value="10 mm test bar")
                self.assertTrue(self.prepare().is_file())

    def test_prompt_refuses_any_missing_input_independently(self):
        key = "rp-neutral-front"
        self.plan["views"][key].update(origin="generated", evidence="documented", direction="Look ahead.",
                                       master="future.png", native_source="future.png")
        for missing in ("file", "quality", "pixel_spec"):
            with self.subTest(missing=missing):
                plan = copy.deepcopy(self.plan)
                source = plan["photo_checks"]["capture-1"]
                if missing == "pixel_spec":
                    del plan["views"][key][missing]
                elif missing == "quality":
                    del source[missing]
                else:
                    source[missing] = "lost.png"
                self.path.write_bytes(tool.encoded(plan))
                r = subprocess.run([sys.executable, "-B", tool.__file__, "view-prompt", self.path, key],
                                   capture_output=True)
                self.assertEqual(r.returncode, 1)
                self.assertFalse(r.stdout)
                self.assertIn(b"Delivery blocked", r.stderr)

    def generated(self, count):
        for key in self.plan["approved_views"][:count]:
            v = self.plan["views"][key]
            v.update(origin="generated", evidence="documented", direction="Hold the approved angle.",
                     submitted_prompt=key+".txt")
        self.path.write_bytes(tool.encoded(self.plan))
        for key in self.plan["approved_views"][:count]:
            result = subprocess.run([sys.executable, "-B", tool.__file__, "view-prompt", self.path, key],
                                    check=True, capture_output=True)
            (self.root / (key+".txt")).write_bytes(result.stdout)

    def test_submitted_background_matches_the_prompt_exactly(self):
        self.generated(1)
        file = self.root / "rp-neutral-front.txt"
        file.write_bytes(file.read_bytes().replace(b"#D6D6D6", b"#751818"))
        self.blocked("verbatim")

    def test_generated_documented_and_mixed_panels_are_visibly_labeled(self):
        for count in (1, 3):
            with self.subTest(count=count):
                self.out = self.root/str(count)
                self.generated(count)
                _, labels = self.release()
                self.assertIn("AI-generated", labels)
                self.assertIn("documented", labels.lower())

    def test_default_is_current_landscape(self):
        self.plan["presentation"].pop("layout_version")
        self.plan["presentation"].pop("layout")
        data, _ = self.release()
        self.assertEqual(data["presentation"].get("layout"), "landscape")
        self.assertEqual(data["presentation"].get("layout_version"), 3)
        with ZipFile(next(self.out.glob("*.zip"))) as archive:
            board = ET.fromstring(archive.read(data["sheet"]))
            self.assertGreater(int(board.get("width")), int(board.get("height")))
            self.assertIsNotNone(board.find("{*}metadata"))
            self.assertIsNone(board.find(".//{*}g[@data-panel='production-notes']"))

    def test_appearance_decisions_survive_explicit_legacy_layout(self):
        self.path = create_human_job(self.root/"body", "performance", "Essential")
        self.plan = tool.read_json(self.path)
        self.plan.pop("appearance_details")
        self.plan["presentation"].update(layout="sectioned", layout_reply="Use the old format.")
        self.blocked("appearance details")

    def test_rectangle_exception_is_bound_to_the_actual_file(self):
        self.plan = route_plan(self.root, "device", "Essential")
        v = self.plan["views"][self.plan["approved_views"][0]]
        file = self.root/v["master"]
        image = Image.new("RGB", (64, 80), "#D6D6D6")
        ImageDraw.Draw(image).rectangle((13, 16, 51, 65), fill="navy")
        image.save(file)
        self.blocked("agreed neutral gray")
        v["rectangular_subject"] = dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                                        edge_observation="The navy rectangle is the actual front panel.")
        self.assertTrue(self.prepare().is_file())
        image.putpixel((23, 24), (45, 70, 40))
        image.save(file)
        self.blocked("agreed neutral gray")

    def test_rectangular_speaker_fixture_reaches_packaging(self):
        self.path = create_job(self.root/"speaker", pixels=480)
        self.plan = tool.read_json(self.path)
        manifest, _ = self.release()
        self.assertEqual(len(manifest["views"]), 3)
        self.assertNotIn("edge_observation", json.dumps(manifest))

    def test_empty_gray_panel_cannot_count_as_a_view(self):
        image = self.root/self.plan["views"]["rp-left-profile"]["master"]
        Image.new("RGB", (144, 144), "#D6D6D6").save(image)
        self.blocked("Empty gray image")

    def test_repeated_yes_requires_separate_decision_events(self):
        review = simulate_release(self.prepare())
        record = tool.read_json(review)
        record["owner"].update(approval_reply="بله", delivery_reply="بله")
        review.write_bytes(tool.encoded(record))
        with self.assertRaisesRegex(ValueError, "owner"):
            tool.pack(self.path, review, self.out)
        record["owner"].update(approval_event="turn-1", delivery_event="turn-2")
        review.write_bytes(tool.encoded(record))
        self.assertTrue(tool.pack(self.path, review, self.out).is_file())
