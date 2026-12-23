"""Fastest run-length encoder: whole-line SWAR over one big integer.

Reads the only .in file in /input and writes the encoding to the
matching .out file in /output; RLE_INPUT_DIR / RLE_OUTPUT_DIR
override the directories for local tests.  Every step below is a
C loop over the integer's limbs or over bytes, never a Python loop
over letters or runs:

* ``x ^ (x << 8)`` is nonzero in byte i exactly where a run starts.
  Translating it through _NZ gives the run-start mask as bytes, and
  a find for a zero byte in the same bytes short-circuits the
  all-length-1 shape.
* Shifting the continuation mask down one byte at a time and
  AND-ing accumulates, at each run start, min(run length, 10) as a
  digit byte ('1'..'9', ':' for 10 or more) in one sparse plane.
* Masking x to run starts gives the letters plane.  Both sparse
  planes compact with translate(delete=b"\\0") and interleave by
  slice assignment; ':' runs are then spliced in with their exact
  lengths.  If there are thousands of them, the accumulation
  instead continues to a cap of 20 and a tens plane is interleaved,
  leaving only runs of 20 or more to splice.
"""

import os

_NZ = b"\0" + b"\x01" * 255  # map a byte to 1 if nonzero, else 0


def encode(data):
    n = len(data)
    if not n:
        return b""
    if data[0] == data[-1] and data == bytes([data[0]]) * n:
        return bytes([data[0]]) + str(n).encode()

    x = int.from_bytes(data, "little")
    diff = (x ^ (x << 8)).to_bytes(n + 1, "little")
    if diff.find(b"\0", 1, n) == -1:  # every run has length 1
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        return out

    mask = diff.translate(_NZ)  # 1 at run starts, mask[n] == 1 sentinel
    ones = int.from_bytes(b"\x01" * n, "little")
    starts = int.from_bytes(mask, "little") & ones
    reach = starts  # starts whose run reaches the current length
    plane = 49 * starts  # digit plane, '1' at each start for now
    shifted = ones ^ starts  # continuation mask, shifted down per step
    for _ in range(9):  # run lengths 2..10
        shifted >>= 8
        reach &= shifted
        if not reach:
            break
        plane += reach

    letters = (x & (starts * 255)).to_bytes(n, "little").translate(
        None, delete=b"\0"
    )
    plane_bytes = plane.to_bytes(n, "little")
    digits = plane_bytes.translate(None, delete=b"\0")
    if b":" not in digits:
        out = bytearray(2 * len(letters))
        out[0::2] = letters
        out[1::2] = digits
        return out

    if reach.bit_count() > 8000:
        # Thousands of runs of 10 or more: splicing each would cost
        # more than continuing to a cap of 20 and interleaving a
        # tens plane.  Only runs of 20 or more still splice.
        for _ in range(10):  # run lengths 11..20
            shifted >>= 8
            reach &= shifted
            if not reach:
                break
            plane += reach
        plane_bytes = plane.to_bytes(n, "little")
        capped = plane_bytes.translate(None, delete=b"\0")
        # Split capped bytes ('1'..'9', ':'..'C' for 10..19, 'D'
        # for 20+) into tens (0 below 10, ':' at 20+) and ones.
        tens = b"\0" * 58 + b"1" * 10 + b":" + b"\0" * 187
        ones_digit = (
            bytes(range(49)) + b"123456789" + b"0123456789" + b"D"
            + bytes(range(69, 256))
        )
        out = bytearray(3 * len(letters))
        out[0::3] = letters
        out[1::3] = capped.translate(tens)
        out[2::3] = capped.translate(ones_digit)
        ob = bytes(out).translate(None, delete=b"\0")
        if b":" not in ob:
            return ob
        width = 3
        marker = b"D"  # plane byte marking runs of 20 or more
    else:
        out = bytearray(2 * len(letters))
        out[0::2] = letters
        out[1::2] = digits
        ob = out
        width = 2
        marker = b":"  # plane byte marking runs of 10 or more

    # Splice exact counts for the marked runs: marker bytes in
    # plane_bytes give their starts, mask gives the next start.
    parts = []
    append = parts.append
    view = memoryview(ob)
    start_out = 0
    pos = ob.find(b":")
    start = plane_bytes.find(marker)
    while pos != -1:
        nxt = mask.find(b"\x01", start + 1)
        length = (n if nxt == -1 else nxt) - start
        append(view[start_out:pos - 1])
        append(bytes([data[start]]) + str(length).encode())
        start_out = pos + width - 1
        pos = ob.find(b":", pos + 1)
        start = plane_bytes.find(marker, start + 1)
    append(view[start_out:])
    return b"".join(parts)


def main():
    in_dir = os.environ.get("RLE_INPUT_DIR", "/input")
    out_dir = os.environ.get("RLE_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read()
    end = len(data)
    while end and data[end - 1] in (10, 13):  # strip LF / CRLF / CR
        end -= 1
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "wb") as f:
        # memoryview slice: strip the line end without copying the line
        f.write(encode(memoryview(data)[:end]))


if __name__ == "__main__":
    main()
