> **uke fork** of [backmeupplz/omarchy-navidrome](https://github.com/backmeupplz/omarchy-navidrome) 0.2.1 (MIT), rebuilt for the
> uke tablet (0.3, 26-oct-2026). The panel owns its service, so it works under third-party bars (serpbar) without patching Omarchy.
> Config: same `~/.config/omarchy/navidrome.json`. Report: `docs/informes/apps-escritorio/NAVIDROME-PLUGIN-20261026.md`.

# Navidrome (uke)

Navidrome (or any Subsonic server) in the Omarchy bar, made for a finger.

- **Bar**: note (opens the panel) + play/pause. Under serpbar the pill is drawn by serpbar (`adapt-serpbar.py` 1b/1t).
- **Panel** with three tabs:
  - **Queue**: tap = play that song, swipe a row left = remove, drag the ≡ grip = reorder; *Todo al azar* (whole library
    at random), *Radio* (songs like the playing one), *Vaciar* (two taps, keeps the playing song).
  - **Library** (`LibraryView.qml`): segments *Álbumes* (cover grid, sort by artist or name), *Artistas* (A-Z, from `getArtists`),
    *Recientes* (played / added, `getAlbumList2`) and *Descargas*; filter box, A-Z letter strip on the right edge of the long
    lists; *Aleatorio* plays the shuffle pool, *Editar* shows the pool checkmarks (Todos / Ninguno); ⋮ holds *Recargar* and
    sign out (two taps). Segments load on first open and stay cached. Album view with *Reproducir*, album shuffle, add to queue
    and *Descargar* / *Descargado* (two taps to delete). Each song row: ⤵ play next, + add to end.
  - **Search**: `search3` across artists, albums and songs (300 ms debounce); artist view with *Radio del artista*.
- **Cover gestures**: swipe left = next, right = previous; tap opens the full-screen player.
- **Full-screen player** (`FullPlayer.qml`, a layer-shell window created only while open): big cover (swipe left/right,
  swipe down closes, tap pauses), big controls, seek bar and the editable queue beside it.
- **Offline**: `nd-dl.py` downloads albums as Opus 160 kbit/s to `~/Music/navidrome/<albumId>/` (`album.json` last = complete).
  Downloaded songs always play from disk; without a server the library and search fall back to the downloads.
- **Endless modes**: shuffle (checked albums), random (library) and radio top up the queue as it runs out. Radio uses
  `getSimilarSongs` (needs Last.fm on the server), then the artist's top songs, then random songs.
- **Light on CPU**: no `time-pos` observation; the position is polled only while the panel (2 s) or the full player (1 s) is
  visible. Streams are Opus 128 kbit/s (the tablet reaches the server at ~50 kB/s). mpv-mpris is off by default
  (`"mpris": true` in `navidrome.json` turns media keys back on, at ~2.4 % of a core while playing).
- Scrobbles "now playing" at the start and the play at half the song (max 4 min).
- Stores only the salted Subsonic token, never the password (mode 600).

## Keys (panel open)

| Key | Action |
|-----|--------|
| `Esc` | back, or close |
| `/` | search |
| `p` / `Space` | pause |
| `n` / `b` | next / previous |
| `s` | shuffle checked albums |
| `f` | full-screen player (there: `Esc`/`f` close, arrows next/previous) |
| `r` | reload library |

## IPC

```bash
omarchy-shell navidrome shuffle | random | radio | toggle | next | previous | status
omarchy-shell navidrome play     # resume, or shuffle when nothing is loaded
omarchy-shell navidrome stop     # empty the queue
omarchy-shell navidrome player   # open the full-screen player (it belongs to the service since 0.4)
omarchy-shell navidrome playAlbum <albumId>   # play that album from its first song
omarchy-shell navidrome playArtist <artistId> # the artist's radio (0.5: top songs, else all their songs shuffled)
```

## Now playing for other plugins (0.4)

Another plugin cannot reach this service's objects, so it writes `$XDG_RUNTIME_DIR/uke-navidrome/now.json` (atomic, on track,
pause, mode, cover and seek changes; not every tick):

```json
{"title","artist","album","cover":"file:///…/covers/640/<id>.img" | "","paused","mode","position","positionAt","duration",
 "index","queue","online","configured","updated"}
```

`position` is seconds at `positionAt` (ms epoch): readers add `now - positionAt` while not paused. Only cached covers go in
`cover` (a `getCoverArt` URL would carry the token); a missing one is queued and the file is rewritten when it arrives.
Next to it, `albums.json`: `{lists: {recent, frequent, newest: [{id, name, artist, cover}]}, day, artists: [{id, name, kind: "top"|"random", cover}], count, offline, updated}` (artists since 0.5: most played first, then a random pick of the day)
(up to 20 per list, 200 px cached covers; `day` is the album of the day, a hash of the date over the library). The lists are
fetched once the library loads, and `recent` again after each scrobble submission (that is when the server counts the play).
The home-screen widget that reads it is `../uke.navidrome-home/`.

## Development

`node test.js` checks the pure helpers (mpv playlist-move mirror, shuffle pick, dedupe, offline search). Under serpbar the
widget is hosted by serpbar, so after editing run `omarchy restart shell`. The service too: Quickshell caches the component
by URL, so `omarchy-shell shell reloadPlugins` keeps running the old Service.qml (seen 6-dic: an old mpv line respawning).
Deploy with `../deploy.sh navidrome-update` (and `navidrome-home` for the widget), then `omarchy-restart-shell`.

## License

MIT
