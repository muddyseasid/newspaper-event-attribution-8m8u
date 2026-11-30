from proofline.imprint_archive.snapshot import archived,scoped


REQ={"as_at":"2026-11-29T11:00+08:00","from_day":"1988-01-01","through":"1988-03-01",
     "city_keys":["枫湾"],"known_cities":{"旧枫":"枫湾"}, "editions":["晨刊"]}
BASE={"id":"F5","revision":1,"published":"1988-02-01","catalogued_at":"2026-09-01T11:00+08:00",
      "edition":"补刊","city":"旧枫","page":4,"headline":"血脂所","extract":"馆藏勘误内容。","kind":"correction"}


# TRAP-42

def test_future_catalogue_entry_cannot_alter_snapshot():
    rows=[BASE,{**BASE,"revision":2,"catalogued_at":"2026-11-29T12:00+08:00","headline":"后来的实物更正"}]
    choices,rejected=archived(rows,REQ)
    assert choices[0].headline==BASE["headline"] and rejected=={"NOT_CATALOGUED":1}


def test_same_revision_conflict_is_not_randomly_resolved():
    result,counts=archived([BASE,{**BASE,"page":2}],REQ)
    assert result==[] and counts=={"ARCHIVE_REVISION_CONFLICT":1}


def test_out_of_requested_edition_eligible_only_as_linked_material():
    rows,_=archived([BASE],REQ)
    found=scoped(rows,REQ)
    assert len(found)==1 and not found[0]["in_scope"] and found[0]["city_key"]=="枫湾"


def test_gaps_in_selected_publish_range_exclude_both_roles():
    rows,_=archived([{**BASE,"published":"1987-12-30"}],REQ)
    assert scoped(rows,REQ)==[]


def test_impossible_dates_and_unknown_issue_editions_are_isolated():
    wrong_date = BASE | {"id":"F3", "catalogued_at":"1987-12-01T12:00+08:00"}
    wrong_edition = BASE | {"id":"F4", "edition":"午间增补"}
    rows, rejected = archived([BASE, wrong_date, wrong_edition], REQ)
    assert [row.issue for row in rows] == ["F5"]
    assert rejected == {"BAD_ARCHIVE_RECORD": 2}
