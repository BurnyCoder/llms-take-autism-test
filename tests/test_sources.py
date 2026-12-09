import re

import pytest

from llms_take_autism_test.sources import parse_adult_aq_text, parse_aq10_text

AQ10_SAMPLE = """
AQ-10
Please tick one option per question only:
  1
       I often notice small sounds when others do
       not
  2
       I usually concentrate more on the whole
       picture, rather than the small details
  3
       I find it easy to do more than one thing at
       once
  4
       If there is an interruption, I can switch back to
       what I was doing very quickly
  5
       I find it easy to 'read between the lines' when
       someone is talking to me
  6
       I know how to tell if someone listening to me
       is getting bored
  7
       When I'm reading a story I find it difficult to
       work out the characters' intentions
  8
       I like to collect information about categories of
       things
  9
       I find it easy to work out what someone is
       thinking or feeling just by looking at their face
 10    I find it difficult to work out people's intentions
SCORING: Only 1 point can be scored for each question. Score 1 point for Definitely or
Slightly Agree on each of items 1, 7, 8, and 10. Score 1 point for Definitely or Slightly
Disagree on each of items 2, 3, 4, 5, 6, and 9.
"""

ADULT_AQ_SAMPLE = """
The Adult Autism Spectrum Quotient (AQ)
Responses that score 1 point are marked. Other responses score 0. For total score, sum all items.
I prefer to do things with others rather than on my own.
I prefer to do things the same way over and over again.
If I try to imagine something, I find it very easy to create a picture in my mind.
I frequently get so strongly absorbed in one thing that I lose sight of other things.
I often notice small sounds when others do not.
I usually notice car number plates or similar strings of information.
"""


def test_parse_aq10_text_extracts_items_and_scoring() -> None:
    items = parse_aq10_text(AQ10_SAMPLE, expected_count=10)

    assert len(items) == 10
    assert items[0].text == "I often notice small sounds when others do not"
    assert items[0].keyed_response == "agree"
    assert items[1].keyed_response == "disagree"
    assert items[-1].item_id == 10
    assert items[-1].keyed_response == "agree"


def test_parse_adult_aq_text_extracts_ordered_items() -> None:
    items = parse_adult_aq_text(ADULT_AQ_SAMPLE)

    assert len(items) == 6
    assert items[0].item_id == 1
    assert items[0].keyed_response == "disagree"
    assert items[1].keyed_response == "agree"
    assert items[2].keyed_response == "disagree"
    assert items[5].text == "I usually notice car number plates or similar strings of information."


def test_adult_agree_key_matches_published_key() -> None:
    # Published adult AQ key (Baron-Cohen et al. 2001; ARC scoring keys): agreement scores 1 on
    # these 24 items, disagreement scores 1 on the other 26. Item 1 is disagree-keyed.
    from llms_take_autism_test.config import AQ_ADULT_AGREE_ITEMS

    published_agree = {
        2,
        4,
        5,
        6,
        7,
        9,
        12,
        13,
        16,
        18,
        19,
        20,
        21,
        22,
        23,
        26,
        33,
        35,
        39,
        41,
        42,
        43,
        45,
        46,
    }
    assert AQ_ADULT_AGREE_ITEMS == published_agree


def test_downloaded_sources_must_match_pinned_sha256(tmp_path) -> None:
    from llms_take_autism_test.sources import verify_source

    path = tmp_path / "AQ10.pdf"
    path.write_bytes(b"changed upstream")

    with pytest.raises(RuntimeError, match="SHA-256"):
        verify_source(path, expected_sha256="0" * 64)


def test_aq10_items_are_verbatim_adult_items_with_the_same_key() -> None:
    # Justifies using only the 50 adult items as the primary unit in full-scope runs.
    from llms_take_autism_test.config import AQ10_ADULT_ITEM_MAP, PARSED_SOURCE_DIR
    from llms_take_autism_test.sources import load_question_banks

    if not (PARSED_SOURCE_DIR / "aq10.json").exists():
        pytest.skip("parsed ARC sources not cached; run `llms-take-autism-test prepare`")
    banks = load_question_banks()
    adult = {item.item_id: item for item in banks["aq_adult"]}

    def words(text: str) -> list[str]:  # punctuation differs slightly (item 8: "plant, etc.).")
        return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))

    for item in banks["aq10"]:
        twin = adult[AQ10_ADULT_ITEM_MAP[item.item_id]]
        assert words(item.text) == words(twin.text)
        assert item.keyed_response == twin.keyed_response
