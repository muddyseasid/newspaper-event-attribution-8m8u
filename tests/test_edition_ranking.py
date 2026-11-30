from proofline.edition_ranking.contracts import Rated
from proofline.edition_ranking.rank import assign,editions
import pytest


def entry(key,page=1,format_="晨刊"):
    return {"id":key,"kind":"original","published":"1988-01-01","city_key":"枫湾","page":page,"edition":format_}


def hit(key):
    return {"id":key,"recall":0.2,"terms":["码头"],"event_match":True}


def test_descendant_weight_decays_with_link_depth():
    records=[entry("O"),entry("A",2),entry("B",3)]
    ranking,_=assign(records,[hit("O")],{"O":[{"id":"A","depth":1},{"id":"B","depth":2}]})
    assert [r.key for r in ranking]==["O","A","B"] and ranking[1].score>ranking[2].score


def test_multiple_incoming_links_use_best_parent_without_inflating_score():
    ranked,proof=assign([entry("A"),entry("B",2),entry("C",3)],[hit("A"),hit("B")],
                        {"A":[{"id":"C","depth":1}],"B":[{"id":"C","depth":2}]})
    assert ranked[-1].score==pytest.approx(0.72) and len(proof["C"])==2


def test_same_page_material_collapses_to_first_ranked_entry():
    sources={key:entry(key) for key in "AB"}|{"C":entry("C",format_="晚刊")}
    chosen=editions([Rated(k,1,"original",0,0) for k in "ABC"],sources,4)
    assert [r.key for r in chosen]==["A","C"]


def test_page_limit_is_enforced_after_deduplication():
    sources={key:entry(key,n) for n,key in enumerate("ABC",1)}
    assert len(editions([Rated(k,1,"original",0,0) for k in "ABC"],sources,1))==1


def test_duplicate_pages_record_winner_and_omitted_archives():
    from proofline.edition_ranking.rank import coverage
    a, b, c = (Rated(k, 1, "original", 0, 0) for k in "ABC")
    pages = {"A":entry("A"), "B":entry("B"), "C":entry("C", 3)}
    report = coverage([a,b,c], [a], pages)
    assert report[0]["selected"] == "A" and report[0]["omitted"] == ["B"]
    assert report[1]["selected"] is None and report[1]["omitted"] == ["C"]
