import pytest

from cs238_robotaxis.records.cache_key import cache_key, canonical_json


def test_canonical_json_ignores_key_order_and_whitespace() -> None:
    assert canonical_json({"b": 1, "a": [1, 2]}) == canonical_json(
        {"a": [1, 2], "b": 1}
    )
    assert canonical_json({"a": 1}) == '{"a":1}'


def test_canonical_json_rejects_nan() -> None:
    with pytest.raises(ValueError, match="non-finite"):
        canonical_json({"x": [1.0, float("nan")]})


def test_cache_key_changes_with_config_and_inputs() -> None:
    base = cache_key("stage", {"a": 1}, {"input": "0" * 64})
    assert base == cache_key("stage", {"a": 1}, {"input": "0" * 64})
    assert base != cache_key("stage", {"a": 2}, {"input": "0" * 64})
    assert base != cache_key("stage", {"a": 1}, {"input": "1" * 64})
    assert base != cache_key("other", {"a": 1}, {"input": "0" * 64})
