<div align="center">

# County

**A countdown with big digits in your terminal**

<img src="https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&labelColor=0d1b2a&logo=python&logoColor=white" alt="Python 3">
<img src="https://img.shields.io/badge/Libraries-none%20needed-2f855a?style=for-the-badge&labelColor=0d1b2a" alt="No libraries needed">
<img src="https://img.shields.io/badge/Linux-tested-c05621?style=for-the-badge&labelColor=0d1b2a&logo=linux&logoColor=white" alt="Tested on Linux">
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-c53030?style=for-the-badge&labelColor=0d1b2a" alt="MIT license"></a>

<img src="./assets/demo.gif" alt="County counting down, paused, and flashing red at the end" width="100%">

[Install](#install) · [Usage](#usage) · [Controls](#controls) · [Settings](#settings)

</div>

## What it does

| | |
|---|---|
| **Big digits** | Easy to read from across the room |
| **Shows the end** | A line for the time that is left, and the time of day when it will be over |
| **Flashes** | Green when you add time and red when you take some away. Once every 30 minutes too, and in the last fifth of the time (5 minutes at most) |
| **Tells you** | When the time is up it flashes red and sends a message to your desktop |
| **Your colours** | Uses the colours of your terminal. On a [Caelestia](https://github.com/caelestia-dots/shell) desktop it follows the wallpaper |

## Install

```bash
git clone https://github.com/oNxZero/county.git
cd county
python3 county.py
```

To start it from everywhere with `county`:

```bash
sudo install -m755 county.py /usr/local/bin/county
```

> [!NOTE]
> Made and tested on Linux. There is code for Windows in it, but nobody has tried that yet. The message on the desktop needs `notify-send`.

## Usage

```bash
county              # asks for the time
county 25m
county 1h30m
county 10:00
county -d 01:30:00
```

A number alone means seconds. 99:59:59 is the most.

## Controls

| Key | |
|:---:|---|
| <kbd>↑</kbd> <kbd>↓</kbd> | Add or take away 5 minutes, never more than the time you started with |
| <kbd>Space</kbd> | Pause or resume |
| <kbd>R</kbd> | Start over |
| <kbd>Q</kbd> | Quit |

## Settings

These are at the top of `county.py`:

| Name | | Normally |
|---|---|---|
| `FLASH_AT_MOST` | The longest time it flashes at the end | 5 minutes |
| `RED_INTERVAL` | How often it flashes red once | 30 minutes |
| `ADJUST_STEP` | What the arrow keys add or take away | 5 minutes |

The letters are the font [ANSI Shadow](https://patorjk.com/software/taag/#p=display&f=ANSI%20Shadow).

## License

Distributed under the MIT License. See `LICENSE` for more information.
