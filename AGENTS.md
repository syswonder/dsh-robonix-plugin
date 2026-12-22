# Repository hygiene

Only stage paths required by the requested change. Use explicit paths with
`git add --`. Never stage the whole tree or force-add ignored files.
Review `git diff --cached --stat` and the staged diff before committing.
Keep screenshots, promotional media and archives in release assets. Link to
them from docs. Never create a release or tag without an explicit request.
Edit the UI sources and regenerate client.js with npm run build.

Enable the tracked guard with `git config --local core.hooksPath .githooks`
in a fresh clone. Run `python3 scripts/check-index.py` to check manually.
