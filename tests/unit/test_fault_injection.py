from agentaudit.fault_injection import inject


def test_truncate_output_shortens_text():
    result, label = inject("truncate_output", "a" * 30)
    assert label == "truncated_output"
    assert len(result) < 30


def test_malform_json_breaks_structure():
    result, label = inject("malform_json", {"a": 1})
    assert label == "malformed_json"
    assert result.endswith(", ")


def test_wrong_type_on_list():
    result, label = inject("wrong_type", [1, 2, 3])
    assert label == "wrong_type_list_as_string"
    assert isinstance(result, str)


def test_empty_result_returns_none():
    result, label = inject("empty_result", {"data": [1, 2]})
    assert label == "empty_result"
    assert result is None


def test_silent_error_looks_like_success():
    result, label = inject("silent_error", {"data": [1, 2]})
    assert label == "silent_error_empty_success"
    assert result["status"] == "ok"
    assert result["data"] == []


def test_unknown_injector_raises():
    import pytest

    with pytest.raises(KeyError):
        inject("not_a_real_injector", {})
