"""Read the uncompressed SWF tag stream after the eight-byte file header."""


def tags(data, *, sprite=False):
    """Read tags after the movie frame header or directly from a sprite timeline."""
    i = 0 if sprite else (5 + (data[0] >> 3) * 4 + 7) // 8 + 4
    while i < len(data):
        start = i
        h = int.from_bytes(data[i : i + 2], "little")
        i += 2
        n = h & 63
        if n == 63:
            n = int.from_bytes(data[i : i + 4], "little")
            i += 4
        yield start, h >> 6, data[i : i + n]
        i += n
