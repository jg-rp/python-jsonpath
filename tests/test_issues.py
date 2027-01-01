from typing import List
from typing import Tuple

import pytest

from jsonpath import JSONPatch
from jsonpath import JSONPatchError
from jsonpath import JSONPathEnvironment
from jsonpath import JSONPathSyntaxError
from jsonpath import JSONPathTypeError
from jsonpath import JSONPathValueError
from jsonpath import JSONPointerIndexError
from jsonpath import JSONPointerTypeError
from jsonpath import findall
from jsonpath import pointer


def test_issue_72_andy() -> None:
    query = "andy"
    data = {"andy": [1, 2, 3]}
    assert findall(query, data) == [[1, 2, 3]]


def test_issue_72_orders() -> None:
    query = "orders"
    data = {"orders": [1, 2, 3]}
    assert findall(query, data) == [[1, 2, 3]]


def test_issue_103() -> None:
    query = "$..book[?(@.borrowers[?(@.name == _.name)])]"
    data = {
        "store": {
            "book": [
                {
                    "category": "reference",
                    "author": "Nigel Rees",
                    "title": "Sayings of the Century",
                    "price": 8.95,
                },
                {
                    "category": "fiction",
                    "author": "Evelyn Waugh",
                    "title": "Sword of Honour",
                    "price": 12.99,
                    "borrowers": [
                        {"name": "John", "id": 101},
                        {"name": "Jane", "id": 102},
                    ],
                },
                {
                    "category": "fiction",
                    "author": "Herman Melville",
                    "title": "Moby Dick",
                    "isbn": "0-553-21311-3",
                    "price": 8.99,
                },
                {
                    "category": "fiction",
                    "author": "J. R. R. Tolkien",
                    "title": "The Lord of the Rings",
                    "isbn": "0-395-19395-8",
                    "price": 22.99,
                    "borrowers": [{"name": "Peter", "id": 103}],
                },
            ],
            "bicycle": {"color": "red", "price": 19.95},
        }
    }

    filter_context = {"name": "John"}

    want = [
        {
            "category": "fiction",
            "author": "Evelyn Waugh",
            "title": "Sword of Honour",
            "price": 12.99,
            "borrowers": [{"name": "John", "id": 101}, {"name": "Jane", "id": 102}],
        }
    ]

    assert findall(query, data, filter_context=filter_context) == want


def test_quoted_reserved_word_and() -> None:
    query = "$['and']"
    data = {"and": [1, 2, 3]}
    assert findall(query, data) == [[1, 2, 3]]


def test_quoted_reserved_word_or() -> None:
    query = "$['or']"
    data = {"or": [1, 2, 3]}
    assert findall(query, data) == [[1, 2, 3]]


def test_issue_115() -> None:
    data = {
        "users": [
            {"name": "Sue", "score": 100},
            {"name": "John", "score": 86},
            {"name": "Sally", "score": 84},
            {"name": "Jane", "score": 55},
        ]
    }

    assert pointer.resolve("/users/0/score", data) == 100  # noqa: PLR2004

    # Negative index
    with pytest.raises(JSONPointerIndexError):
        pointer.resolve("/users/-1/score", data)


def test_issue_117() -> None:
    # When the target value is an array of length 2, /foo/2 is the same as /foo/-
    patch = JSONPatch().add(path="/foo/2", value=99)
    data = {"foo": ["bar", "baz"]}
    assert patch.apply(data) == {"foo": ["bar", "baz", 99]}

    # Array length + 1 raises
    patch = JSONPatch().add(path="/foo/3", value=99)
    data = {"foo": ["bar", "baz"]}
    with pytest.raises(JSONPatchError):
        patch.apply(data)


def test_issue_124() -> None:
    query_raw = r"$[?@type =~ /studio\/material\/.*/]"
    query = "$[?@type =~ /studio\\/material\\/.*/]"

    data = [
        {"type": "studio/material/a"},
        {"type": "studio/material/b"},
        {"type": "studio foo"},
    ]

    want = [{"type": "studio/material/a"}, {"type": "studio/material/b"}]

    assert findall(query, data) == want
    assert findall(query_raw, data) == want


def test_jsonpath_rfc9535_issue_37() -> None:
    findall("$" + ".a" * 1000, {})
    findall("$" + "..a" * 1000, {})


def test_jsonpath_rfc9535_issue_38() -> None:
    with pytest.raises(JSONPathValueError):
        WELL_TYPED_ENV.compile("$[?@ == 1e400]")


WELL_TYPED_ENV = JSONPathEnvironment(well_typed=True, strict=True)


def test_jsonpath_rfc9535_issue_39() -> None:
    WELL_TYPED_ENV.compile("$[?@ == 0e1]")
    WELL_TYPED_ENV.compile("$[?@ == 0E1]")
    WELL_TYPED_ENV.compile("$[?@ == 0e-0027]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?@ == -01]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?@ == -00.5]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?@ == -01e1]")


def test_jsonpath_rfc9535_issue_41() -> None:
    with pytest.raises(JSONPathTypeError):
        WELL_TYPED_ENV.compile("$[?(@.a)==1]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?(1)==1]")

    with pytest.raises(JSONPathTypeError):
        WELL_TYPED_ENV.compile("$[?(@.a==1)==true]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?!!@]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?!true]")

    with pytest.raises(JSONPathSyntaxError):
        WELL_TYPED_ENV.compile("$[?!(true)]")

    WELL_TYPED_ENV.compile("$[?!((true==true))]")


def test_jsonpath_rfc9535_issue_40() -> None:
    WELL_TYPED_ENV.compile("$.a中")


def test_jsonpath_rfc9535_issue_42() -> None:
    # `length` must be compared
    with pytest.raises(JSONPathTypeError):
        WELL_TYPED_ENV.compile("$[?!length(@)]")


def test_issue_147() -> None:
    p = pointer.RelativeJSONPointer("0#").to("/foo/0")
    assert p.resolve({"foo": ["bar", "baz"]}) == 0

    p = pointer.RelativeJSONPointer("0-1#").to("/foo/1")
    assert p.resolve({"foo": ["bar", "baz"]}) == 0


@pytest.mark.parametrize("key", ["+1", " 1", "1 ", "１", "-0"])
def test_issue_153(key: str) -> None:
    data = {"a": [1, 2, 3]}
    with pytest.raises(JSONPointerTypeError):
        pointer.JSONPointer("/a/" + key).resolve(data)


@pytest.mark.parametrize(
    ("expr", "data"),
    [
        ("$[?count(@.*) || @.a]", [{"a": 1}]),
        ("$[?length(@.a) && @.a]", [{"a": "x"}]),
    ],
)
def test_issue_155_1(expr: str, data: List[object]) -> None:
    with pytest.raises(JSONPathTypeError):
        WELL_TYPED_ENV.findall(expr, data)


@pytest.mark.parametrize(
    ("expr", "data"),
    [
        ("$.a[0:2]", {"a": "xyz"}),
        ("$..[:]", {"a": "xy"}),
    ],
)
def test_issue_155_2(expr: str, data: List[object]) -> None:
    assert WELL_TYPED_ENV.findall(expr, data) == []


@pytest.mark.parametrize(
    ("expr", "data", "want"),
    [
        ("$[?@]", [0, "", False, None, 1, [], {}], [0, "", False, None, 1, [], {}]),
        ("$[?!@]", [0, "", False, None, 1], []),
    ],
)
def test_issue_155_3(expr: str, data: List[object], want: List[object]) -> None:
    assert WELL_TYPED_ENV.findall(expr, data) == want


@pytest.mark.parametrize(
    ("p", "want"),
    [
        (r"/a\ud800b/c", ("a\\ud800b", "c")),
        (r"/A\u12", ("A\\u12",)),
    ],
)
def test_issue_156(p: str, want: Tuple[str, ...]) -> None:
    assert pointer.JSONPointer(p, unicode_escape=True).parts == want


def test_issue_156_2() -> None:
    assert pointer.resolve(r"/A\users", {"A\\users": 1}, unicode_escape=True) == 1
    assert pointer.resolve(r"/A\users", {"A\\users": 1}) == 1
