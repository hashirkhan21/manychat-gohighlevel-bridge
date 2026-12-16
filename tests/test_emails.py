from app.emails import check_email


def test_cleans_phone_typing():
    assert check_email("  Jane.Doe@Gmail.com. ").email == "jane.doe@gmail.com"


def test_suggests_fix_for_misspelled_domain():
    res = check_email("jane@gmial.com")
    assert res.status == "typo"
    assert res.suggestion == "jane@gmail.com"


def test_rejects_non_emails():
    for raw in ["", None, "yes please", "jane@", "@gmail.com", "jane@@gmail.com", "jane@gmail"]:
        assert check_email(raw).status == "invalid", raw
