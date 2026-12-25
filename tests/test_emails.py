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


def test_address_inside_a_sentence_is_pulled_out():
    # Used to become "myemailisjane@hotmail.comthanks" and pass as valid.
    r = check_email("My email is Jane@Hotmail.com thanks")
    assert r.status == "ok" and r.email == "jane@hotmail.com"
    r = check_email("sure! its jane @ gmial.com")
    assert r.status == "typo" and r.suggestion == "jane@gmail.com"


def test_two_addresses_or_a_bad_domain_label_are_invalid():
    assert check_email("a@b.com and c@d.com").status == "invalid"
    assert check_email("jane@-bad.com").status == "invalid"


def test_address_in_brackets_or_quotes_as_mail_clients_copy_it():
    for raw in ["Maya Khan <maya@example.com>", "<maya@example.com>", '"maya@example.com"', "(maya@example.com)"]:
        assert check_email(raw).email == "maya@example.com", raw
    assert check_email("<not an email>").status == "invalid"
