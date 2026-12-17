# Bookmark Manager

- `bk add URL TITLE` then Return saves a link with your chosen title.
  Example: `bk add https://example.com My Example Website`. Quotes are optional.
- `bk add URL` fetches the HTML page title when you press Return. Failed or
  missing titles fall back to the URL. Bare domains use HTTPS.
- Repeat `bk add URL TITLE` to rename an existing bookmark; repeat `bk add URL`
  to refresh its page title. Failed refreshes preserve existing titles.
- `bk` lists titles with URLs underneath; `bk example` searches both.
- Return opens the selected link in the default browser.
- Right arrow opens Alfred Universal Actions, including Delete Bookmark,
  Open with FF, Open with FF Dev, and Open with Chrome.
- Tab opens a compact menu containing only those four bookmark actions.
- Command-C copies the selected URL.

The right-arrow menu is Alfred's native Universal Actions list, so built-in
and other installed actions can also appear. If right arrow is disabled in
Alfred Preferences → Features → Universal Actions, enable its keyboard trigger
or use Alfred's configured Universal Actions shortcut. Global preferences are
not changed by this workflow. URL actions also appear for URLs outside this
workflow; Delete Bookmark only deletes a matching saved bookmark.

Bookmarks are stored in `bookmarks.sqlite3` under Alfred's workflow data folder,
usually `~/Library/Application Support/Alfred/Workflow Data/org.csaborio.alfred.bookmarks`.
This database is local to this Mac and is not published by the code sync script.
Back it up separately if desired. SQLite transactions protect concurrent updates.
Duplicate URLs are ignored after basic scheme/host normalization. Path, query,
and fragment are preserved. Deleting a bookmark is immediate.

Only HTTP/HTTPS URLs without embedded credentials are accepted. URLs are passed
as process arguments, never interpolated into shell code. Page HTML is fetched only when saving without a supplied title, never during
listing or typing. Fetches have a six-second timeout, five-redirect limit, and
1 MiB response limit. JavaScript-only titles and login-required pages may fall
back to the URL. Existing bookmarks are preserved by an automatic database
migration; re-add a URL to give an old bookmark a title. Firefox, Firefox Developer Edition,
and Google Chrome are opened from their standard /Applications locations.

Implemented with macOS /usr/bin/python3 and standard libraries. Run tests with
`/usr/bin/python3 -B test_bookmarks.py`. Tests cover saving, duplicates, filtering,
deleting, URL validation, exact browser commands (mocked), and workflow graph
connections. Browser launches are not exercised by automated tests.

Alfred reference: https://www.alfredapp.com/help/workflows/inputs/script-filter/json/
Universal Actions: https://www.alfredapp.com/help/workflows/triggers/universal-action/
