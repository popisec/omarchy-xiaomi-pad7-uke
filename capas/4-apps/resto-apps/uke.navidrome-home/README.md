# Navidrome on the omamobile home screen (uke, 6-dic-2026)

User widget of `omamobile.home` (`kinds ["home-widget"]`, **2x2 by default** since 0.3, 2..6 x 1..3, capability `commands`). Lives in
`~/.config/omamobile/widgets/uke.navidrome-home/` on the tablet; the source of truth is this folder (`../deploy.sh navidrome-home`).

**0.4 (6-dic 04:15, owner: «el objetivo es mostrarme qué puedo reproducir … que no se centre en lo que está sonando»):** under
4x2 the widget is a launcher; the 0.3 cover-of-what-plays view is gone.
- **«Un álbum para ti»:** one big cover (a horizontal `ListView`, `SnapOneItem`): the album of the day, then recent, most played
  and new interleaved (up to 19, no repeats). A chip says which kind and «n/N». A swipe goes to the next one, a tap plays it.
- **Artistas:** circles in one or two rows (`GridView`, flows sideways, same no-runaway release as the big strip). First the artists
  of the most played albums (thin ring), then a random pick that stays the same all day; compilations are left out. A tap plays
  the artist's radio (`omarchy-shell navidrome playArtist <artistId>`, service 0.5: top songs, else all their songs shuffled).
- **Aleatorio** button. What plays is only a chip: a tiny cover (tap = full player), the title if there is room and a small ⏯.
- Two cells high: controls in a bottom bar. One cell high (2x1, 3x1): a right column, smaller cover, one row of artists.
- Size: **2x2 by default** (the smallest with a big cover and 4 artists); min 2x1, max 6x3. From 4x2 it is the 0.2 layout.

**0.2 (6-dic, at the owner's request: «elegir desde el widget sin tener que entrar a nada»):**
- **Top, playing:** cover (640 px; tap = full-screen player), title, artist · album, progress interpolated with a 1 s timer that
  runs only while visible and playing, and ⏮ ⏯ ⏭.
- **Top, stopped:** the *album of the day* (a hash of the date picks one of the library; tap the cover = it plays), a fact line
  («800 álbumes · 1 sin conexión · lo que más suena: <artist>») and *Aleatorio* / *Todo al azar*.
- **Below, always:** tabs *Recientes* (recently played), *Más escuchados*, *Nuevos* over a horizontal strip of up to 20 album
  covers (200 px cache). A tap plays that album; the strip scrolls with a drag without moving the home page.
- **Strip release (6-dic):** Qt's flick is cancelled (like the home pager). Released under 300 px/s, the strip stays under the
  finger; faster, one OutCubic glide (150–450 ms, at most a strip's width) that lands on a cover's edge. A tap during the glide
  only stops it. At the start of the strip a drag to the right goes to the home pager (previous page).
- After changing `Widget.qml`, restart the shell: the running home screen kept the old code (6-dic).
- Everything comes from two files the `uke.navidrome` service (0.4+) writes, because a widget can reach neither another
  plugin's objects nor the API: `$XDG_RUNTIME_DIR/uke-navidrome/now.json` (playing state) and `albums.json` (`lists.recent|
  frequent|newest`, `day`, `count`, `offline`). `FileView` with `watchChanges`, plus a 3 s reload while visible.
- Orders: `host.run(["omarchy-shell","navidrome",…])` — `playAlbum <id>`, `shuffle`, `random`, `toggle`, `next`, `previous`,
  `player`. The contract allows one start per 2 s, so taps answer at once (⏯ glyph, «Poniendo…» with a ▶ over the tapped cover)
  and the files confirm it; a refused tap just logs `run refused … rate limit`.
- «Recientes» only changes after the server counts a play (the scrobble at half the song, max 4 min): the service refetches it then.

Check: `omamobile-widget check ~/.config/omamobile/widgets/uke.navidrome-home` (ok; qmllint warns about `widget.` inside
delegates, like the stock MediaWidget). Place it: edit mode → Widgets → «Yours», or in `home.json` an item with
`"type": "user:uke.navidrome-home"`.

Cost (0.1, 6-dic, 20 s samples, CLK_TCK 100): quickshell 2.5 % of a core with the widget visible and playing, 1.1 % with it
off-screen; mpv ~4.8 % either way.
