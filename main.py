"""Fastest run-length encoder.

Reads the only .in file in /input and writes the run-length encoding
to the matching .out file in /output.  The directories can be
overridden with the RLE_INPUT_DIR / RLE_OUTPUT_DIR environment
variables for local testing; the defaults are the graded paths.

Method: the whole line is treated as one little-endian big integer,
so every step below is a single C loop over the integer's limbs
instead of a Python loop over letters or runs.

* ``x ^ (x << 8)`` puts ``data[i] ^ data[i-1]`` in byte ``i``
  (byte 0 holds ``data[0]``), so a byte is nonzero exactly at the
  first letter of each run.
* A SWAR nonzero-byte test turns that into ``m01``: byte ``i`` is 1
  at run starts and 0 elsewhere.
* Shifting the non-start mask ``z`` down one byte at a time and
  AND-ing accumulates, at each run start, how many following letters
  continue the run, capped at 10.  Adding 48 gives the count digit,
  with ':' as a placeholder for runs of 10 or more.
* Masking ``x`` with ``m01 * 255`` keeps only run-start letters.
  ``to_bytes(...).translate(None, delete=b"\\0")`` compacts both
  sparse planes (letters and digits) in C, and slice assignment
  interleaves them.
* Runs of 10 or more (the ':' placeholders, usually a handful) are
  then spliced in with their exact lengths, found with bytes.find
  on the boundary mask.  If there are thousands of them, the length
  accumulation instead continues to a cap of 20 and a tens-digit
  plane is interleaved, leaving only runs of 20 or more to splice.

Two shapes short-circuit: a single run, and every run of length 1.
"""

import os

# Translate tables for the many-long-runs path.  The capped length
# plane holds '1'..'9' for lengths 1..9, ':'..'C' for 10..19 and
# 'D' for 20 or more; these split it into tens and ones digits,
# with a zero tens byte (deleted later) below length 10 and a ':'
# tens byte marking the runs still to splice.
_TENS = bytes(
    49 if 58 <= i <= 67 else 58 if i == 68 else 0 for i in range(256)
)
_ONES = bytes(
    i if 49 <= i <= 57 else 48 + i - 58 if 58 <= i <= 67 else i
    for i in range(256)
)


def encode(data):
    n = len(data)
    if not n:
        return b""
    if data == data[0:1] * n:
        return data[0:1] + str(n).encode()

    x = int.from_bytes(data, "little")
    d = x ^ (x << 8)
    highs = int.from_bytes(b"\x80" * n, "little")
    ones = highs >> 7
    lo7 = highs - ones
    # SWAR: 0x80 in byte i iff d's byte i is nonzero, i.e. a run starts.
    m01 = ((((d & lo7) + lo7) | d) & highs) >> 7

    if m01 == ones:  # every run has length 1
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        return out

    z = ones ^ m01  # 1 where a letter continues the previous run
    c = m01  # run starts whose run reaches at least the current length
    s = m01  # per run start: min(run length, 10), 0 elsewhere
    zz = z
    for _ in range(9):  # lengths 2..10
        zz >>= 8
        c &= zz
        if not c:
            break
        s += c

    letters = (x & (m01 * 255)).to_bytes(n, "little").translate(
        None, delete=b"\0"
    )
    digits = (s + 48 * m01).to_bytes(n, "little").translate(
        None, delete=b"\0"
    )
    if b":" not in digits:
        out = bytearray(2 * len(letters))
        out[0::2] = letters
        out[1::2] = digits
        return out

    if c.bit_count() > 8000:
        # Thousands of runs of 10 or more: splicing each one would
        # cost more than continuing the accumulation to a cap of 20
        # and interleaving a tens plane.  Only runs of 20 or more
        # (marked ':D' in the output) still need splicing.
        for _ in range(10):  # lengths 11..20
            zz >>= 8
            c &= zz
            if not c:
                break
            s += c
        capped = (s + 48 * m01).to_bytes(n, "little").translate(
            None, delete=b"\0"
        )
        out = bytearray(3 * len(letters))
        out[0::3] = letters
        out[1::3] = capped.translate(_TENS)
        out[2::3] = capped.translate(_ONES)
        ob = bytes(out).translate(None, delete=b"\0")
        if b":" not in ob:
            return ob
        width = 3
    else:
        out = bytearray(2 * len(letters))
        out[0::2] = letters
        out[1::2] = digits
        ob = bytes(out)
        width = 2

    # Splice exact counts for the marked runs.  c marks their
    # starts in the data; ':' marks them in the output, in the
    # same order.
    sparse = c.to_bytes(n, "little")
    mask = m01.to_bytes(n, "little")
    parts = []
    append = parts.append
    view = memoryview(ob)
    start_out = 0
    pos = ob.find(b":")
    start = sparse.find(b"\x01")
    while pos != -1:
        nxt = mask.find(b"\x01", start + 1)
        length = (n if nxt == -1 else nxt) - start
        append(view[start_out:pos - 1])
        append(data[start:start + 1] + str(length).encode())
        start_out = pos + width - 1
        pos = ob.find(b":", pos + 1)
        start = sparse.find(b"\x01", start + 1)
    append(view[start_out:])
    return b"".join(parts)


def main():
    in_dir = os.environ.get("RLE_INPUT_DIR", "/input")
    out_dir = os.environ.get("RLE_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir)
    name = names[0]
    for entry in names:
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    if data[-1:] == b"\n":
        data = data[:-1]
    if data[-1:] == b"\r":
        data = data[:-1]
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as f:
        f.write(encode(data))


if __name__ == "__main__":
    main()
