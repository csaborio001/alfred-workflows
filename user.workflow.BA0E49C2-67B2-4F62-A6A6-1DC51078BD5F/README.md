# Script Editor Runner

Type `scripts` to list scripts, then type part of the filename or subfolder to
filter. Press Return to run the selected script. Script extensions remain visible
so source and compiled files with the same name can be distinguished.

Source: `/Users/csaborio/Library/Mobile Documents/com~apple~ScriptEditor2/Documents`

Includes .scpt, .applescript, .scptd bundles, JavaScript for Automation (.js), and
script applications (.app), recursively. Hidden files and symlinks are excluded.
AppleScript and JXA run through macOS osascript; apps launch with open. No shell
interpolation or external packages. Listing never executes scripts. Scripts are
not passed any arguments. Scripts requiring arguments must be adapted separately.

Download cloud-only files in Finder first if execution fails. macOS may ask Alfred
to control apps used by your scripts; grant the permissions those scripts require.
Failures appear in Alfred's debugger and trigger a notification; full details are
in last-error.txt under Alfred's workflow cache directory. Ordinary script return
values are not displayed. Long scripts have no imposed timeout. App bundles may
report their own errors after launch.

Only run scripts you intend to execute: they retain their normal side effects.
The workflow is maintained in the local repo and published separately to iCloud.
