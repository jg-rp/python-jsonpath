"""Array index spelling must not restrict object member names."""

from jsonpath import JSONPointer


def test_array_index_spelling() -> None:
    invalid = ("+1", " 1", "1 ", "１", "-0", "01", "-01", "1_0", "1\n", "١")
    missing = object()
    for token in invalid:
        pointer = JSONPointer("/a/" + token)
        assert pointer.resolve({"a": [1, 2, 3]}, default=missing) is missing
        assert not pointer.exists({"a": [1, 2, 3]})
        assert pointer.resolve({"a": {token: "value"}}) == "value"


def test_valid_array_indices() -> None:
    data = {"a": list(range(12))}
    for index in (0, 1, 10, 11):
        pointer = JSONPointer("/a/" + str(index))
        assert pointer.resolve(data) == index
        assert pointer.resolve_parent(data) == (data["a"], index)


def test_negative_array_index_opt_in() -> None:
    class NegativeJSONPointer(JSONPointer):
        min_int_index = -3

    data = {"a": [1, 2, 3]}
    assert NegativeJSONPointer("/a/-1").resolve(data) == 3
    assert NegativeJSONPointer("/a/-3").resolve(data) == 1
    missing = object()
    for token in ("-0", "-01", "-4"):
        assert NegativeJSONPointer("/a/" + token).resolve(data, default=missing) is missing
