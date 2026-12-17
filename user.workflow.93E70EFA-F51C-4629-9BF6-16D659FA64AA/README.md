# Music Playlist Navigator

Double-click the .alfredworkflow package and import into Alfred 5 with Powerpack.
Type pl to browse, pl Techno to filter, then Return to navigate. Assign the blank
Hotkey in the workflow editor for direct access. Run plrefresh to rebuild the
60-second local metadata cache immediately. No account setup or network API.

Allow Alfred to control Music under System Settings → Privacy & Security →
Automation. If results are missing, open Music, wait for library sync and use
plrefresh. Only playlists exposed by Music scripting are available. For large
folder trees the first load may take longer while reading parent paths.
Duplicates include the folder and a shortened ID. The complete ID selects the item.

Music can silently ignore reveal. The action checks the browser view and can
reveal the first track within the playlist, which may highlight that row.
For empty playlists it tries setting the browser view. Unconfirmed navigation
produces a notification. No playback or queue commands are sent.

Run ./build.sh to test and package. For manual checks import on a clean Mac,
try pl with Music closed, repeat with accented names, emoji, duplicates in
different folders and smart playlists. Confirm the correct list opens while
playing and paused, checking track, elapsed time and Up Next. Test a disposable
empty playlist and remove it while cached to check error handling. Run plrefresh
and confirm it disappears. Check the hotkey after assigning it.
