# County

Terminal countdown timer with large ASCII digits. Runs on Python 3.6+ without extra packages. Supports pause, reset, and five-minute adjustments.

## Demo

<p align="center">
  <img src="./assets/demo.gif" alt="Demo">
</p>

## What it does

* **Big Display:** Shows the time in large ASCII characters.
* **Visual Feedback:** Flashes **Green** when you add time and **Red** when you remove it.
* **Panic Mode:** The whole timer flashes Red/White when there are less than 10 minutes left.
* **Intervals:** Gives a quick red flash every 30 minutes to help you keep track of long durations.
* **Safety:** It won't let you add time past the original duration (no overruns).

## Installation

Requires Python 3.6 or newer.

    # Clone the repository
    git clone https://github.com/oNxZero/county.git

    # Enter the directory
    cd county

    # Make executable (optional, Linux/macOS)
    chmod +x county.py

## Usage

### Interactive Mode
Run the script and enter a duration.

    python county.py

### Fast-Start (CLI Flags)
Skip the intro and start the timer immediately.

    # Start a 60-minute timer
    python county.py -d 60:00

    # Start a 1-hour, 30-minute timer
    python county.py --duration 01:30:00

### Command Line Help
You can see all options right in the terminal:

```bash
python3 county.py -h
```
    Usage:
      county [-d DURATION]
      county -h | --help

    Flags:
      -d,  --duration TIME    Start immediately with specific duration (HH:MM:SS or MM:SS)
      -h,  --help             Show this help and exit

    Examples:
      county
      county -d 10:00
      county --duration 01:30:00

## Controls

Make sure the terminal window is focused, then use these keys:

| Key | Action | Description |
| :--- | :--- | :--- |
| **[UP]** | **+5 Minutes** | Adds time. Screen flashes green. |
| **[DOWN]** | **-5 Minutes** | Removes time. Screen flashes red. |
| **[SPACE]** | **Pause / Resume** | Pauses the timer and shows a banner. |
| **[R]** | **Reset** | Resets the timer back to the start. |
| **[ESC]** | **Quit** | Closes the script. |

## Configuration

Settings are constants at the top of `county.py`:

    FLASH_LAST_SECONDS = 5 * 60      # Start flashing panic mode at 5 minutes
    RED_INTERVAL = 30 * 60           # Flash red every 30 minutes
    ADJUST_STEP = 5 * 60             # Time to add/remove on keypress (seconds)
    SPEED = 1.0                      # 1.0 = real time (increase to test/debug)
    FLASH_FEEDBACK_DURATION = 0.5    # How long the screen flashes color on input

### Customizing ASCII Art
If you want to change the font, I generated the current one using **ANSI Shadow**. You can grab new ASCII strings here and paste them into the `DIGITS` variable in the script:

* **Generator:** [patorjk.com/software/taag](https://patorjk.com/software/taag/#p=display&f=ANSI+Shadow&t=s&x=none&v=4&h=4&w=80&we=false)
* **Font Used:** ANSI Shadow

## License

Distributed under the MIT License. See `LICENSE` for more information.
