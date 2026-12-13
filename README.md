# Shorts Preflight

**Catch caption problems before you post.** Open a vertical cut and its captions
side by side, fix overlaps and timing drift, then save an SRT or WebVTT copy.
The editor runs offline in a single HTML file. No account, media uploads,
extensions or server required.

[Download the project ZIP](https://github.com/ricardopopper21-cmd/shorts-preflight/archive/refs/heads/main.zip)
· [Report a problem](https://github.com/ricardopopper21-cmd/shorts-preflight/issues/new/choose)

![Shorts Preflight showing an overlap, a fast caption and a late ending](docs/editor.png)

## Start with the interactive demo

Extract the ZIP and open **Shorts-Preflight.html** in a modern desktop browser.
Try the built-in 12-second example before using your own video.

1. Choose **Fix timing**. Review the two proposed trims and apply them.
2. Select **Issues only**. Open the remaining fast caption and change its text
   to “Sunrise!” to see all checks pass. Use **Undo** to compare.
3. Drop a video and a subtitle file together. You can also paste plain captions.
4. Choose **Sync** to shift every line. If your first cue is correct but the
   last starts 300 ms early, enable gradual drift, enter 0 and 300, and review.
5. Choose **SRT** or **VTT** and **Export**. Keep the original as a backup.

## What the editor checks

Overlapping cues, captions past the cut, out-of-order starts, reading speed
and long lines. The default 20 characters per second and 42 per line are
editable heuristics. Set your own cut and limits in **Check settings**.

The vertical guide approximates interface coverage. Always check final
placement in your publishing app. Preview position is not saved in plain
subtitle files. The editor exports captions only. It cannot burn them into
a video, generate transcripts or check the meaning of your text.

Use plain UTF-8 SRT or WebVTT with up to 5,000 cues and a 2 MB input limit.
Advanced VTT styles, identifiers and positioning are unsupported. Cue numbers
are regenerated. Files stay in memory until you close the page. Video support
depends on browser codecs. For frame-accurate checks, use the optional CLI.

## Help improve the editor

Try a real export in the browser. Which warning saved you a re-export, or
which warning was wrong? [Share feedback](https://github.com/ricardopopper21-cmd/shorts-preflight/issues/new?template=editor.md).
A made-up example is enough. Never share private footage or client captions.

## Optional command-line checker

Check a short video and its subtitles before uploading. A 60-second cut can look
fine in an editor while the exported audio adds a fraction of a second, or a
caption ends after the final frame. This tool reports where to look.

The default target is **1080 × 1920, 60 fps, 60 seconds**. Change it to match
your creative brief. These defaults are a production choice, not platform rules.

### Try the CLI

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

### Check a video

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

### Reading the results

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

### CLI scope and privacy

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

[![Test status](https://github.com/ricardopopper21-cmd/shorts-preflight/actions/workflows/test.yml/badge.svg)](https://github.com/ricardopopper21-cmd/shorts-preflight/actions/workflows/test.yml)

Editor checks use `node --test tests/captions.test.cjs`. For a desktop and mobile viewport smoke test, see [the contributor guide](CONTRIBUTING.md).

Run `python -m unittest discover -s tests -v`. The real-media test uses a
temporary synthetic clip and skips if FFmpeg or ffprobe is unavailable.
See [CONTRIBUTING.md](CONTRIBUTING.md) for reproduction and review steps.
Distributed under the [MIT license](LICENSE).
