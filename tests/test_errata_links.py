from proofline.errata_links.thread import adjacency,lineage


NOW="2026-11-29T11:00+08:00"
RECORDS=[{"id":"O","kind":"original","published":"1988-01-01"},
         {"id":"E","kind":"correction","published":"1988-01-07"}]
EDGE={"source":"O","target":"E","type":"corrects","archived_at":"2026-10-25T10:00+08:00"}


# TRAP-20

def test_cycles_never_repeat_seed_or_descendant():
    network={"A":[("B","corrects")],"B":[("A","corrects"),("C","adds")]}
    assert [r["id"] for r in lineage("A",network)]==["B","C"]


def test_duplicate_edges_do_not_duplicate_proof():
    network, anomalies=adjacency(RECORDS,[EDGE,EDGE],NOW)
    assert anomalies==[] and lineage("O", network)==[{"id":"E","via":"O","relationship":"corrects","depth":1}]


def test_correction_link_to_unknown_issue_is_audited():
    _,anomalies=adjacency(RECORDS,[{**EDGE,"target":"X"}],NOW)
    assert anomalies[0]["reason"]=="MISSING_ISSUE"


def test_wrong_target_role_is_refused():
    wrong=[*RECORDS,{"id":"P","kind":"original","published":"1988-01-12"}]
    _,anomalies=adjacency(wrong,[{**EDGE,"target":"P"}],NOW)
    assert anomalies[0]["reason"]=="WRONG_TARGET_KIND"


def test_malformed_and_cross_event_links_do_not_pollute_valid_chain():
    records = [RECORDS[0] | {"event_id":"F1"}, RECORDS[1] | {"event_id":"F1"},
               {"id":"P", "kind":"correction", "published":"1988-01-07", "event_id":"F2"}]
    network, anomalies = adjacency(records, [{"source":"broken"}, EDGE, EDGE | {"target":"P"}], NOW)
    assert [item["id"] for item in lineage("O", network)] == ["E"]
    assert {row["reason"] for row in anomalies} == {"MALFORMED_LINK", "LINK_EVENT_CONFLICT"}
