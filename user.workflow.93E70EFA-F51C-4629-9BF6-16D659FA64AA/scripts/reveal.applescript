on run argv
    set playlistID to item 1 of argv
    try
        with timeout of 15 seconds
            tell application "Music"
                activate
                set targetPlaylist to get first user playlist whose persistent ID is playlistID
                reveal targetPlaylist
                repeat 3 times
                    try
                        if persistent ID of view of front browser window is playlistID then return
                    end try
                    delay 0.05
                end repeat
                -- Music can silently ignore reveal on a playlist. Keep the track scoped to its playlist.
                if (count of tracks of targetPlaylist) > 0 then
                    reveal track 1 of targetPlaylist
                else
                    set view of front browser window to targetPlaylist
                end if
                repeat 20 times
                    try
                        if persistent ID of view of front browser window is playlistID then return
                    end try
                    delay 0.1
                end repeat
                error "Unconfirmed"
            end tell
        end timeout
    on error errText number n
        if n is -1743 then
            set hint to "Allow Alfred to control Music in Privacy & Security → Automation."
        else if n is -1728 then
            set hint to "Playlist unavailable. Run plrefresh and try again."
        else
            set hint to "Cannot reveal playlist. Open Music and run plrefresh."
        end if
        display notification hint with title "Music Playlist Navigator"
    end try
end run
