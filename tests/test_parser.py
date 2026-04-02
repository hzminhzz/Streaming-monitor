from app.config import InferenceConfig
from inference.parser import PositionParser


def test_parse_long_position() -> None:
    parser = PositionParser(InferenceConfig())
    parsed = parser.parse("Long 2")
    assert parsed.side == "LONG"
    assert parsed.qty == 2.0


def test_parse_short_with_ocr_noise() -> None:
    parser = PositionParser(InferenceConfig())
    parsed = parser.parse("sh0rt 3")
    assert parsed.side == "SHORT"
    assert parsed.qty == 3.0


def test_parse_flat() -> None:
    parser = PositionParser(InferenceConfig())
    parsed = parser.parse("flat")
    assert parsed.side == "FLAT"
