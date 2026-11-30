from proofline.archive_citations.folio import clipping
from proofline.archive_citations.contracts import Passage,catalogue_key


# TRAP-45

def test_fullwidth_and_ligatures_map_to_original_article_span():
    body="附图📌Ａ７与 ﬁ 单位。"
    proof=clipping(body,["a7","fi"],{})
    assert [p["text"] for p in proof]==["Ａ７","ﬁ"]
    assert all(body[p["start"]:p["end"]]==p["text"] for p in proof)


def test_alias_from_query_is_preserved_as_evidence_label():
    found=clipping("凉埠一号堤修通。",["冷港"],{"冷港":["凉埠"]})
    assert found[0]["origin"]=="冷港" and found[0]["text"]=="凉埠"


def test_first_sentence_is_explicitly_labeled_without_exact_hit():
    assert clipping("图片说明。补刊附发。",["核定"],{})==[{"start":0,"end":5,"text":"图片说明。","origin":"正文首句"}]


def test_catalogue_locator_and_corrupt_passage():
    source={"city":"枫湾","published":"1988-01-01","edition":"补刊","page":5}
    assert catalogue_key(source)=="枫湾 / 1988-01-01 / 补刊 · 版 5"
    assert not Passage(1,3,"凉埠","词").readback("凉埠一号")


def test_composed_keyword_highlights_original_decomposed_characters():
    body = '挂号牌写着 Cafe\u0301。'
    record = clipping(body, ['café'], {})[0]
    assert body[record['start']:record['end']] == 'Cafe\u0301'
    assert record['origin'] == 'café'
