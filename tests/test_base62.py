import pytest

from app import base62


@pytest.mark.parametrize("n", [0, 1, 61, 62, 100_000, 3_843, 2**40, 10**18])
def test_round_trip(n):
    assert base62.decode(base62.encode(n)) == n


def test_known_values():
    assert base62.encode(0) == "0"
    assert base62.encode(61) == "Z"
    assert base62.encode(62) == "10"


def test_codes_never_contain_alias_characters():
    # Aliases must contain '-' or '_', so they can never collide with generated codes.
    for n in range(0, 200_000, 997):
        code = base62.encode(n)
        assert "-" not in code and "_" not in code


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        base62.encode(-1)
    with pytest.raises(ValueError):
        base62.decode("abc-")
    with pytest.raises(ValueError):
        base62.decode("")
