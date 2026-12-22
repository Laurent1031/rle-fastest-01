# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=rle-fastest-01)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Laurent1031/rle-fastest-01/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=rle-fastest-01)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Laurent1031/rle-fastest-01/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=rle-fastest-01)

Run-length encodes one line of lowercase letters (`aaabbc` -> `a3b2c1`)
as fast as possible in pure Python 3.13, standard library only.

Instead of looping over letters or runs in Python, the whole line is
treated as one little-endian big integer. XOR-ing it with itself
shifted by one byte marks every run start; a SWAR nonzero-byte test
turns that into a boundary mask; shifting the continuation mask and
AND-ing accumulates each run's length (capped at 10) at its start
byte. Masking and zero-deleting compact the run-start letters and
count digits in C, slice assignment interleaves them, and the rare
runs of 10 or more are spliced in with their exact lengths. A single
run and the all-length-1 shape short-circuit.

## Usage

The program reads the only `.in` file in `/input` and writes the
encoding to the matching `.out` file in `/output`:

```sh
python3 -P -s main.py
```

For local testing, `RLE_INPUT_DIR` and `RLE_OUTPUT_DIR` override
those directories.
