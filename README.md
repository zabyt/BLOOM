# 🌸 ASCII Bloom

A spinning, blooming pink flower that lives in your terminal.

![Preview of the flower opening, spinning and closing](preview.gif)

I made this little project out of boredom. Its main purpose is showing off: run it, go full screen and let people stare. **More boredom projects are coming.**

## What it does

- Starts as a tilted oval bud
- Unfurls layer by layer
- Spins, tips toward you and sparkles
- Folds back into a bud, forever

## Requirements

- Python 3.6 or newer
- A terminal with 24-bit color (Windows Terminal, GNOME Terminal, Konsole, kitty and similar)
- No third-party packages

## Run it

```bash
git clone https://github.com/zabyt/BLOOM.git
cd ascii-bloom
```

Linux:

```bash
python3 bloom.py
```

Windows:

```powershell
py bloom.py
```

Press `Ctrl+C` to quit.

## Show-off tips

- Go full screen on a dark background.
- A window around 100×35 characters is a good balance of detail and smoothness.
- Change `MAX_SIZE` in `bloom.py`: higher for more detail, lower for more speed.

## License

MIT
