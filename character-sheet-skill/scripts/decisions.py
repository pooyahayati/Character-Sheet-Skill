"""Validate scoped intake choices and private evidence of owner decisions."""
import re
import unicodedata

from view_catalog import LEVEL_NAMES, level_id, need


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(str.maketrans("يكأ۰۱۲۳۴۵۶۷۸۹", "یکا0123456789")).replace("’", "'")
    return " ".join(text.replace("\u200c", " ").split()).strip(" .!،,۔")


def words(value):
    placeholders = {"tbd", "unknown", "pending", "proposed", "unconfirmed", "not specified", "n/a",
                    "نامشخص", "مجهول", "در انتظار تایید"}
    return (isinstance(value, str) and any(c.isalnum() for c in value)
            and normalize(value) not in placeholders)


# Free text is evidence, never a substitute for the decision or a trusted message.
_UNRESOLVED = re.compile(
    r"[?؟]|n't\b|\b(?:no|not|never|reject\w*|declin\w*|refus\w*|cancel\w*|pending|maybe|later|"
    r"might|will approve|will choose|خواهم کرد|شک دارم|"
    r"unsure|unclear|unknown|undecided|unapproved|unconfirmed|disagree\w*|disapprov\w*|wait|instead|unless|if|perhaps|"
    r"نه|خیر|شاید|هنوز|فعلا|بعدا|بعداً|صبر|توقف|مخالفم|نیست|نیستم|رد|لغو|"
    r"نمی\w*|نکرد\w*|نکن\w*|نده\w*|نشده|نشد\w*|ندار\w*|نفرست\w*|نباش\w*)\b")


def resolved(value):
    return words(value) and not _UNRESOLVED.search(normalize(value))


def accepted(value, *, omission=False, option=None):
    """Affirmative selection, or the exact positive option offered for this decision."""
    if not resolved(value):
        return False
    answer = normalize(value)
    if re.search(r"\b(?:omit(?:ted|s)?|exclude(?:s|d)?|leave it out|حذف کن)\b", answer):
        return omission
    return ((words(option) and answer == normalize(option))
            or bool(re.search(r"\b(?:yes|ok|okay|approv(?:e|ed|es|al)|accept(?:ed)?|confirm(?:ed|ation)?|"
                              r"agree(?:d|s)?|بله|باشه|موافقم|موافق هستم|تایید|استفاده کن)\b", answer)))


def check_claim(plan, item, name):
    """A rejected capture can remain in the register, never as proof of a claim."""
    ref = item.get("reference")
    need(ref in plan["references"], f"Missing reference for {name}")
    photo = plan.get("photo_checks", {}).get(ref)
    if photo is not None:
        need(photo.get("status") in {"usable", "detail-only"}, f"Unusable reference for {name}")
        linked = any(detail.get("specification") == name and detail.get("reference") == ref
                     and words(detail.get("region")) for detail in plan.get("appearance_details", {}).values())
        need(linked or words(item.get("region")), f"Name the source region for {name}")
    elif ref in plan.get("technical_checks", {}):
        need(words(plan["technical_checks"][ref].get("coverage_note")), f"Verify source coverage for {name}")


_TERMS = {"Essential": ("essential", "پایه", "ضروری", "پایه و ضروری"),
          "Standard": ("standard", "استاندارد", "متوسط", "استاندارد و کامل"),
          "Master": ("master", "جامع", "پیشرفته", "جامع و پیشرفته")}


def check_intake(plan):
    tier = LEVEL_NAMES[level_id(plan.get("level"))]
    reply = plan.get("level_reply")
    message = "Record the user's choice of Essential, Standard or Master for this subject"
    need(resolved(reply), message)
    if "subject" in plan:
        need(plan.get("level_subject") == plan["subject"], message)
    answer = normalize(reply)
    if "level_options" in plan:
        options = plan["level_options"]
        need(isinstance(options, dict) and options.keys() == _TERMS.keys()
             and all(resolved(v) for v in options.values()), "Record the three actual level options offered")
        labels = {key: normalize(value) for key, value in options.items()}
        need(len(set(labels.values())) == 3 and answer == labels[tier], message)
        for key, label in labels.items():
            tokens = set(re.findall(r"\w+", label))
            names = {name for name, aliases in _TERMS.items() if tokens.intersection(aliases)}
            need(not names or names == {key}, "Level option labels must match their level")
    else:
        # Match the entire answer or a verbatim affirmative clause. Never infer from mentions.
        choices = list(_TERMS[tier])
        if plan["level"] == level_id(tier):
            choices.append(plan["level"])
        direct = re.fullmatch(
            r"(?:(?:لطفا[ً]?|please) )?(?:(?:i )?(?:choose|select|use|want|need) (?:the )?)?"
            r"(?:(?:سطح|گزینه|level|tier) )?(?:" + "|".join(choices) + r")"
            r"(?: (?:level|tier|(?:را |رو )?(?:می خواهم|میخوام|می خوام|انتخاب می کنم)))?"
            r"(?:[,،]? (?:لطفا[ً]?|please))?", answer)
        all_levels = re.fullmatch(
            r"(?:all (?:three|3) (?:levels|tiers)(?:: essential, standard and master)?|"
            r"(?:هر |در )?(?:سه|3) سطح(?: خروجی ها را نشان بده)?)", answer)
        need(direct or all_levels, message)

    if "subject_conflict" in plan:
        c = plan["subject_conflict"]
        error = "Resolve the subject conflict with the owner's actual answer"
        need(isinstance(c, dict) and all(words(c.get(k)) for k in ("requested", "sourced", "selected"))
             and normalize(c["requested"]) != normalize(c["sourced"]) and resolved(c.get("reply")), error)
        field = c.get("field")
        selected = c["selected"]
        spec = plan.get("specifications", {}).get(field, {})
        need(field and selected == spec.get("value") and spec.get("status") != "approved-omission",
             "Match the selected identity to the affected specification")
        need(normalize(c["reply"]) in {normalize(selected), "use " + normalize(selected)}
             or (c.get("option") == selected and normalize(c["reply"]) in
                 {"yes", "approved", "confirmed", "بله", "تایید", "تایید می کنم", "همین نسخه"}), error)


def check_release(owner, snapshot):
    """Require two distinct decisions bound to the reviewed bytes, even for one message."""
    need(owner.get("snapshot") == snapshot, "Record the owner's approval of this exact proof")
    approval, delivery = owner.get("approval_reply"), owner.get("delivery_reply")
    need(owner.get("approval_status") == "approved" and resolved(approval),
         "Record the owner's approval of this exact proof")
    need(owner.get("delivery_status") == "requested" and resolved(delivery),
         "Record the owner's request for final delivery")
    # Use short, affirmative replies to the exact proof and delivery questions.
    approve = r"(?:(?:i )?(?:approve|accept)(?: (?:this|the) (?:proof|sheet))?|approved|تایید(?: می کنم| میکنم| است| شد|ه)?|موافقم)"
    send = (r"(?:(?:i )?request delivery|(?:please )?(?:deliver|send|create|package)(?: (?:me )?(?:the )?(?:final )?"
            r"(?:zip|package|files|it))?|(?:لطفا[ً]? )?(?:بسته|نسخه|فایل|پکیج)(?: ی|ٔ)?(?: نهایی| زیپ)?"
            r"(?: را| رو)? (?:بده|بفرست|ارسال کن|تحویل بده)|تحویل بده)")
    combined = rf"{approve}(?:[.,،! ]+| (?:و|and) ){send}"
    a, d = normalize(approval), normalize(delivery)
    short = {"yes", "بله", "بله همین", "ok", "باشه"}
    separate = a != d or (words(owner.get("approval_event")) and words(owner.get("delivery_event"))
                           and owner["approval_event"] != owner["delivery_event"])
    need(re.fullmatch(approve, a) or re.fullmatch(combined, a) or (a in short and separate),
         "Record the owner's explicit approval of the proof")
    need(re.fullmatch(send, d) or re.fullmatch(combined, d) or (d in short and separate),
         "Record the owner's explicit request for delivery")
