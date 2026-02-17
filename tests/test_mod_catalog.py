from core.mod_catalog import ModCatalogEntry, filter_entries, resolve_enabled, summarize_mod_issues, validate_mod_id


def test_validate_mod_id():
    assert validate_mod_id("UGC_TEST_123")
    assert not validate_mod_id("INVALID")


def test_resolve_enabled_dedups_invalid():
    out = resolve_enabled(["UGC_A", "UGC_A", "BAD", "UGC_B"])
    assert out == ["UGC_A", "UGC_B"]


def test_filter_entries_by_query_and_category():
    entries = [
        ModCatalogEntry(id="UGC_A", name="Arena Mod", category="Arena"),
        ModCatalogEntry(id="UGC_B", name="Dino Pack", category="Mixed Pack"),
    ]
    filtered = filter_entries(entries, query="arena", category="Arena")
    assert len(filtered) == 1
    assert filtered[0].id == "UGC_A"


def test_summarize_mod_issues_reports_invalid_duplicates_unknown_and_unavailable():
    entries = [ModCatalogEntry(id="UGC_A", name="Arena"), ModCatalogEntry(id="UGC_B", name="Pack")]
    summary = summarize_mod_issues(
        ["UGC_A", "UGC_A", "BAD", "UGC_X", "UGC_B"],
        catalog=entries,
        unavailable_ids=["UGC_B"],
    )
    assert summary.valid_ids == ["UGC_A", "UGC_X", "UGC_B"]
    assert summary.duplicate_ids == ["UGC_A"]
    assert summary.invalid_format == ["BAD"]
    assert summary.unknown_ids == ["UGC_X"]
    assert summary.unavailable_ids == ["UGC_B"]
