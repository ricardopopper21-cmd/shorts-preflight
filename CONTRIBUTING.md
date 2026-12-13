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
