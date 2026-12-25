from pathlib import Path

import pytest

from app.backfill import read_export, run_backfill, summarise, write_report
from app.ghl import GHLError
from tests.fakes import FakeGHL, make_settings

SAMPLE = Path(__file__).resolve().parents[1] / "samples" / "manychat-export-sample.csv"


def test_reads_manychat_export_with_its_own_column_names():
    rows = read_export(SAMPLE)
    assert len(rows) == 6
    assert rows[0] == {"email": "priya.k@example.com", "first_name": "Priya",
                       "ig_username": "priya.moves", "subscriber_id": "2001", "keyword": "FLOW30"}


def test_export_without_email_column_is_refused(tmp_path):
    bad = tmp_path / "no-email.csv"
    bad.write_text("Contact Id,First Name\n1,Ana\n", encoding="utf-8")
    with pytest.raises(ValueError, match="No email column"):
        read_export(bad)


def test_dry_run_never_touches_the_crm():
    crm = FakeGHL()
    outcomes = run_backfill(read_export(SAMPLE), make_settings(), crm, apply=False)
    assert [o.status for o in outcomes] == [
        "would_send", "would_send", "typo", "invalid_email", "duplicate_in_file", "invalid_email"]
    assert crm.contacts == {}


def test_apply_creates_one_contact_per_person_with_import_tag():
    crm = FakeGHL()
    outcomes = run_backfill(read_export(SAMPLE), make_settings(), crm, apply=True)
    assert summarise(outcomes) == {"ok": 2, "typo": 1, "invalid_email": 2, "duplicate_in_file": 1}
    assert sorted(r["email"] for r in crm.contacts.values()) == ["priya.k@example.com", "tom@example.com"]
    priya = crm.contacts[crm.by_email["priya.k@example.com"]]
    assert "src-manychat-import" in priya["tags"]
    assert len(crm.opportunities) == 2


def test_rerunning_the_same_export_adds_no_duplicates():
    crm, settings = FakeGHL(), make_settings()
    rows = read_export(SAMPLE)
    run_backfill(rows, settings, crm, apply=True)
    second = run_backfill(rows, settings, crm, apply=True)
    assert len(crm.contacts) == 2 and len(crm.opportunities) == 2
    assert {o.detail for o in second if o.status == "ok"} == {"merged with existing contact"}


def test_one_crm_failure_does_not_stop_the_rest():
    class FlakyGHL(FakeGHL):
        def upsert_contact(self, *, email, **kw):
            if email.startswith("priya"):
                raise GHLError(500, "server error")
            return super().upsert_contact(email=email, **kw)

    crm = FlakyGHL()
    outcomes = run_backfill(read_export(SAMPLE), make_settings(), crm, apply=True)
    by_row = {o.row: o.status for o in outcomes}
    assert by_row[2] == "crm_error"
    assert by_row[3] == "ok"          # Tom still goes through
    assert by_row[6] == "crm_error"   # Priya's second row is retried, not skipped as a duplicate


def test_report_csv(tmp_path):
    out = tmp_path / "report.csv"
    write_report(run_backfill(read_export(SAMPLE), make_settings(), None), out)
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "row,email,status,detail,ghl_contact_id"
    assert len(lines) == 7


def test_reads_an_export_resaved_from_excel_on_windows(tmp_path):
    path = tmp_path / "export.csv"
    path.write_bytes("Contact Id,First Name,Email\n3001,José,jose@example.com\n".encode("cp1252"))
    rows = read_export(path)
    assert rows[0]["email"] == "jose@example.com"
    assert "José" in rows[0].values()
