# My Top 4 Tactile Switches

**Live:** https://egorlem.github.io/clicky-switches/  
**Repo:** https://github.com/egorlem/clicky-switches

A small, self-contained sound-test page: four tactile switches, four real typing
clips, isolated single-keystroke samples, and a ranking that is actually mine.

It is a reply to [Maxim's clicky-switches page](https://github.com/maxeozakh/clicky-switches)
— same idea, different switches.

## The ranking

| # | Switch | Weight | Recording |
|---|--------|--------|-----------|
| 1 | Gazzew Boba U4T | 68 g bottom-out | TOFU65 · aluminum · Chalk-A PBT |
| 2 | Zealio V2 Redux | 65 g bottom-out | KBDfans 60% Anode · DZ60 · stock 65 g |
| 3 | Gateron Oil King Heavy Tactile | 60 g operating | TOFU60 · FR4 · GMK |
| 4 | DUROCK T1 Tactile | 67 g actuation | D65 · PC plate · HK 9009 PBT |

## Audio sources

Every clip is a real typing test of that switch, not a re-labelled sample:

- **Gazzew Boba U4T 68 g** — [clack labs, “Gazzew Boba U4T Tactile Switches Typing Test (TOFU65)”](https://youtu.be/SDb3tQitMTE?t=6)
- **Zealio V2 65 g** — [Maanchuu, “Stock Zealios V2 65g Sound Test”](https://youtu.be/QGFylZt0ICk?t=43)
- **Gateron Oil King Heavy Tactile** — [Click and Thock, “Gateron Oil King Yellow / Heavy Tactile”](https://youtu.be/9D6FxTVj8LY?t=102)
- **DUROCK T1** — [Jaeyou Park, “Stock Durock T1 Tactile Switches Sound Test | D65 Hotswap”](https://youtu.be/7oaiSxm-pSc?t=54)

Each 12-second clip is cut from a continuous typing section, high-passed at
65–90 Hz, and normalized to exactly −25.0 LUFS integrated. The gain is iterated
after the limiter, so peaky clips cannot end up quieter than the rest; the
short-term level spread across the four clips is under 1 dB. Five isolated
keystrokes are extracted per switch into a 160 ms-stride WAV sprite for the
type-to-test playground. All credits belong to the original recordists.

## Files

```
index.html              the whole page (no build step, no dependencies)
audio/manifest.json     switch metadata + waveform bars
audio/typing/*.mp3      12 s typing clips
audio/keys/*.wav        five-keystroke sprites
build_audio.py          reproducible audio pipeline
```

## Run locally

```sh
python3 -m http.server 8000
# open http://127.0.0.1:8000
```

`file://` will not work because the page fetches `audio/manifest.json`.

## Rebuild the audio

Requires `ffmpeg` and `yt-dlp` (`pip install yt-dlp`):

```sh
python3 build_audio.py
```

The script downloads the four source videos into `raw_audio/`, cuts the windows
declared in `SWITCHES`, regenerates `audio/typing/`, `audio/keys/` and
`audio/manifest.json`, and writes verification spectrograms to
`/tmp/tactile_verify/`.

These clips are excerpts from third-party YouTube videos, included for
comparison only; all rights remain with the original creators.

## Publish on GitHub Pages

```sh
# create an empty repo first (e.g. tactile-switches), then:
git remote add mine https://github.com/<your-user>/tactile-switches.git
git push mine gh-pages:main
```

Then open the repository's **Settings → Pages**, choose **Deploy from a branch
→ main / (root)**. The page will be at
`https://<your-user>.github.io/tactile-switches/`.
