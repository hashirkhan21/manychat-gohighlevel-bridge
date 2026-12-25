from app.bridge import Capture, handle_capture
from tests.fakes import FakeGHL, make_settings


def test_dm_capture_creates_contact_tags_and_opportunity():
    crm, settings = FakeGHL(), make_settings()
    res = handle_capture(Capture("dm", "maya@example.com", subscriber_id="123",
                                 first_name="Maya", ig_username="@maya.flows"), settings, crm)
    assert res.status == "ok" and res.is_new_contact and res.opportunity_created
    rec = crm.contacts[res.ghl_contact_id]
    assert rec["tags"] == ["ig-lead", "manychat", "src-ig-dm"]
    assert rec["fields"] == {"f_ig": "maya.flows", "f_src": "Instagram DM", "f_mc": "123"}
    opp = crm.opportunities[res.opportunity_id]
    assert opp["stage_id"] == "stage-new" and opp["name"] == "Maya - IG DM lead"


def test_comment_keyword_adds_keyword_tag_and_field():
    crm, settings = FakeGHL(), make_settings()
    res = handle_capture(Capture("comment_keyword", "sam@example.com", keyword="FLOW 30"), settings, crm)
    assert res.tags == ["ig-lead", "manychat", "src-ig-comment", "kw-flow-30"]
    assert crm.contacts[res.ghl_contact_id]["fields"]["f_kw"] == "FLOW 30"


def test_same_person_from_second_entry_point_is_merged_not_duplicated():
    crm, settings = FakeGHL(), make_settings()
    first = handle_capture(Capture("story_reply", "lee@example.com"), settings, crm)
    second = handle_capture(Capture("comment_keyword", "LEE@example.com ", keyword="retreat"), settings, crm)
    assert first.ghl_contact_id == second.ghl_contact_id
    assert not second.is_new_contact
    assert len(crm.contacts) == 1
    assert len(crm.opportunities) == 1 and not second.opportunity_created
    assert crm.contacts[first.ghl_contact_id]["tags"] == [
        "ig-lead", "manychat", "src-ig-story", "src-ig-comment", "kw-retreat"]


def test_typo_and_invalid_email_never_reach_the_crm():
    crm, settings = FakeGHL(), make_settings()
    typo = handle_capture(Capture("dm", "kim@hotmial.com"), settings, crm)
    bad = handle_capture(Capture("dm", "sure!"), settings, crm)
    assert typo.status == "typo" and typo.suggestion == "kim@hotmail.com"
    assert bad.status == "invalid_email"
    assert crm.contacts == {}


def test_messenger_payloads_are_ignored():
    crm, settings = FakeGHL(), make_settings()
    res = handle_capture(Capture("dm", "old@example.com", channel="facebook"), settings, crm)
    assert res.status == "ignored_channel" and crm.contacts == {}


def test_unknown_entry_point():
    res = handle_capture(Capture("reel_share", "a@example.com"), make_settings(), FakeGHL())
    assert res.status == "unknown_entry_point"


def test_long_or_messy_fields_are_tidied_not_rejected():
    crm, settings = FakeGHL(), make_settings()
    res = handle_capture(Capture("dm", "maya@example.com", first_name="  Maya \n  Khan " + "x" * 500,
                                 ig_username=" @maya.flows "), settings, crm)
    assert res.status == "ok"
    rec = crm.contacts[res.ghl_contact_id]
    assert rec["fields"]["f_ig"] == "maya.flows"
    opp = crm.opportunities[res.opportunity_id]
    assert opp["name"].startswith("Maya Khan x") and len(opp["name"]) < 140


def test_keyword_tags_keep_accented_letters_and_skip_emoji_only_keywords():
    from app.bridge import tags_for
    from app.config import load_mapping

    mapping = load_mapping()
    entry = next(k for k, v in mapping["entry_points"].items() if v.get("keyword_tag_prefix"))
    prefix = mapping["entry_points"][entry]["keyword_tag_prefix"]
    tags = tags_for(Capture(entry, "a@example.com", keyword="Guía Gratis!"), mapping)
    assert prefix + "guia-gratis" in tags
    tags = tags_for(Capture(entry, "a@example.com", keyword="🔥🔥"), mapping)
    assert not any(t.startswith(prefix) for t in tags)


def test_instagram_profile_link_becomes_the_username():
    crm, settings = FakeGHL(), make_settings()
    res = handle_capture(Capture("dm", "maya@example.com", first_name="Maya",
                                 ig_username="https://www.instagram.com/maya.flows/?hl=en"), settings, crm)
    assert crm.contacts[res.ghl_contact_id]["fields"]["f_ig"] == "maya.flows"
