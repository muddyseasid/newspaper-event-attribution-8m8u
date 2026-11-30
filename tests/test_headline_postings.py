from proofline.headline_postings.contracts import Hit
from proofline.headline_postings.retrieval import headings,merge


def row(id_,headline,excerpt,event=""):
    return {"id":id_,"headline":headline,"extract":excerpt,"event_id":event}


# TRAP-50

def test_scale_difference_does_not_change_fusion():
    evidence=[Hit("A",("灯塔",),8,False),Hit("B",("大桥",),2,True),Hit("C",(),0,True)]
    assert merge(evidence)==merge([Hit(r.key,r.groups,r.lexical_frequency*40,r.event_exact) for r in evidence])


def test_historical_name_matches_requested_canonical_name():
    hits=headings([row("A","北洋新渡口","码头已通。")],["北埠"],{"北埠":["北洋"]},"")
    assert hits[0].groups==("北埠",) and hits[0].lexical_frequency>0


def test_exact_event_resolves_imprecise_headline():
    hits=headings([row("A","晨讯","图片说明","F1"),row("B","晚讯","天气","F2")],["沙洲"],{},"F1")
    assert [rec.key for rec in hits]==["A"] and hits[0].event_exact


def test_entirely_unrelated_record_never_gets_a_zero_rank():
    assert headings([row("C","时刻表","附表")],["调价"],{},"")==[]


def test_field_evidence_separates_matching_title_from_body():
    from proofline.headline_postings.retrieval import evidence_counts
    docs = [row("A", "河堤抢修", "航道恢复"), row("B", "图片", "河堤位置")]
    hits = headings(docs, ["河堤"], {}, "")
    assert hits[0].title_groups == ("河堤",)
    assert hits[1].body_groups == ("河堤",)
    assert hits[0].lexical_frequency > hits[1].lexical_frequency
    assert evidence_counts(hits)["仅标题命中"] == evidence_counts(hits)["仅正文命中"] == 1
