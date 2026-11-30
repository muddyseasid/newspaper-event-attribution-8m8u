import pytest
from proofline.issue_request.question import parse,segments,entity_scope
from proofline.issue_request.contracts import Search


REQUEST={"from_day":"1987-07-01","through":"1987-07-29","as_at":"2026-11-29T15:00+08:00"}


def test_date_bounds_are_explicit():
    with pytest.raises(ValueError,match="刊期"):
        Search.read({**REQUEST,"through":"1987-06-30"})


def test_fullwidth_query_keeps_phrase_boundaries():
    assert segments('Ａ７ "北埠 防汛" Ａ７')==["a7","北埠 防汛"]


def test_historical_place_alias_maps_to_archive_entity():
    aliases={"浦城":["浦镇"]}
    _,terms,places,_=parse({**REQUEST,"cities":["浦镇"]},"会讯",aliases)
    assert terms==("会讯",) and places==["浦城"]


def test_ambiguous_place_mapping_is_rejected():
    with pytest.raises(ValueError,match="多个"):
        entity_scope(["西巷"],{"老城":["西巷"],"临江":["西巷"]})


def test_correction_mode_cannot_be_a_string():
    with pytest.raises(ValueError, match="布尔值"):
        Search.read({**REQUEST, "include_corrections": "false"})
    assert Search.read({**REQUEST, "include_corrections": False}).include_corrections is False


def test_empty_terms_require_a_known_event_and_smart_quotes_work():
    assert segments('“西堤 渡口”') == ['西堤 渡口']
    with pytest.raises(ValueError, match="事件编号"):
        parse(REQUEST, "　", {})
    assert parse(REQUEST | {"event":"D42"}, "", {})[1] == ()
