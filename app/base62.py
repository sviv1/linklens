"""Base62 encoding for short codes. Pure functions, no dependencies."""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_INDEX = {ch: i for i, ch in enumerate(ALPHABET)}


def encode(n: int) -> str:
    if n < 0:
        raise ValueError("base62 encodes non-negative integers only")
    if n == 0:
        return ALPHABET[0]
    out = []
    while n:
        n, rem = divmod(n, 62)
        out.append(ALPHABET[rem])
    return "".join(reversed(out))


def decode(s: str) -> int:
    if not s:
        raise ValueError("empty string")
    n = 0
    for ch in s:
        if ch not in _INDEX:
            raise ValueError(f"invalid base62 character: {ch!r}")
        n = n * 62 + _INDEX[ch]
    return n
