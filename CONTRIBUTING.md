# Contributing

Start with the smallest example that shows the problem. A few synthetic SRT
lines or an FFmpeg command usually work well. Remove private names and paths.
Please keep original client media, credentials and unpublished captions out of
issues and commits.

For a timing fix, include a failing test and a nearby example that should
still pass. Run `python -m unittest discover -s tests -v`, then check
`python shorts_preflight.py --srt examples/overlap.srt --json`. It should
exit with 1 and report two findings. Mention any platform you could not test.

## Maintainer checklist

1. Reproduce the issue and document the expected export settings.
2. Review the change against a passing export and the failing example.
3. Check that the CLI exit codes, JSON fields and privacy properties still hold.
4. Test an installed build and the Windows launcher before tagging a release.
5. Write release notes with links to the fixes and any compatibility changes.

## Editor tests

Run `node --test tests/captions.test.cjs` with Node 22 or newer. It reads
the embedded core so the file users download is the code under test.
Run `python tests/browser.py` with Playwright, Chromium and FFmpeg installed.
The test imports a synthetic WebM file, exports VTT, checks for unexpected
network requests, and captures desktop and phone layouts. See the test
workflow for setup. Do not commit generated screenshots of private material.
