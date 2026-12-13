# Shorts Preflight

Check a short video and its subtitles before uploading. A 60-second cut can look
fine in an editor while the exported audio adds a fraction of a second, or a
caption ends after the final frame. This tool reports where to look.

The default target is **1080 × 1920, 60 fps, 60 seconds**. Change it to match
your creative brief. These defaults are a production choice, not platform rules.

## Try it in under a minute

Install [Python 3.10+](https://www.python.org/downloads/), extract the project,
and open a terminal in the folder containing this README. Use `python3` on
systems where `python` is unavailable.

```sh
python shorts_preflight.py --srt examples/clean.srt
python shorts_preflight.py --srt examples/overlap.srt
```

The first example passes. The second intentionally fails with two timing issues.

```text
FAIL subtitle_blocks=2
 - SRT block 2 overlaps an earlier cue or is out of order.
 - SRT block 2 ends beyond 60s.
```

Move the second cue to 59.100 seconds and trim its end to 60.000 to fix both.

## Check a video

Install [FFmpeg](https://ffmpeg.org/download.html) with ffprobe on PATH.
Run `ffprobe -version` to check the installation. Caption-only checks work
without FFmpeg.

**Windows** — Drag a single local MP4 or SRT onto `Check.cmd`. For a video, the
launcher also checks a matching SRT in the same folder, such as `cut.mp4` and
`cut.srt`. If the window reports a missing command, verify your Python and
FFmpeg installations and reopen the terminal.

**Any supported system** — Use the command line to select files and targets.

```sh
python shorts_preflight.py cut.mp4 --srt cut.srt
python shorts_preflight.py teaser.mp4 --seconds 15 --fps 30 --size 720x1280
python shorts_preflight.py teaser.mp4 --seconds 15 --fps 30 --size 720x1280 --json
```

To install the command in your active Python environment, run
`python -m pip install .` and use `shorts-preflight` in place of
`python shorts_preflight.py`. No additional Python runtime packages are required.

## Reading the results

| Check | What triggers a finding |
| --- | --- |
| Display | Wrong dimensions after quarter-turn rotation, unusual rotation or non-square pixels |
| Runtime | Video track or container differs from target by more than one microsecond |
| Frame count | Count differs from seconds × fps when that product is an integer |
| Frame timing | Duplicate or decreasing timestamps, or drift over one time-base tick from the expected grid |
| Subtitles | Malformed timing, missing text, overlapping or reversed cues, or cues past the cut |

Use an exact rate such as `--fps 30000/1001` for fractional timebases.
A fractional rate may require a different target duration to land on an exact
frame boundary. The duration check remains strict.

A successful check exits with 0. Findings exit with 1. Input or tool errors
exit with 2. Use `--json` for status, observations and issues in build scripts.
Invalid command-line syntax prints usage to stderr and exits with 2.

## Scope and privacy

Checks run locally. The program does not upload media, include caption text
in normal reports, or modify inputs. Use trusted local files. Video checking
decodes the first non-cover video stream with a two-minute timeout and holds
timing data in memory. Prefer short MP4 exports with duration metadata. Timing
is relative to the first video frame. Identical images with different timestamps
can pass. The tool does not evaluate audio quality, speech alignment, visual
content, caption legibility or upload acceptance.

Use ordinary UTF-8 SRT with numbered blocks, comma milliseconds and blank
lines between cues. Overlap is flagged even if it is intentional. When both
files are supplied, caption end times are checked against the earliest of
the target, video and container end times.

## Development

Run `python -m unittest discover -s tests -v`. The real-media test uses a
temporary synthetic clip and skips if FFmpeg or ffprobe is unavailable.
See [CONTRIBUTING.md](CONTRIBUTING.md) for reproduction and review steps.
Distributed under the [MIT license](LICENSE).
