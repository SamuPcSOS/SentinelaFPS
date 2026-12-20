# 🛡️ Sentinela FPS

**Watches your PC while you play, finds out what's killing your FPS, and fixes it without you leaving the game.**

🇧🇷 [Leia em português](README.pt-BR.md)

Most monitoring tools show you numbers (FPS, temperature, RAM) and leave you guessing. Sentinela FPS **learns how each game normally runs on your PC**. When something goes off, it **explains the cause in plain words** and fixes it.

```
⚠️ FPS dropped
Your FPS in Cyberpunk dropped from ~92 to 55 (−40%).
What I found:
• Windows Update is working in the background (12% CPU, 25 MB/s of disk).
✅ Paused Windows Update. It comes back on its own when you close the game.
```

```
📚 Session analysis
In the heaviest parts of Cyberpunk (crowds, explosions, lots on screen), your FPS was ~48,
with quick dips down to ~31. What held your FPS back the most there was the CPU (82% of the time).
Lower view distance and crowd/NPC density. Lowering graphics settings barely helps here.
```

```
⚠️ Graphics card running hot
Your graphics card is at 83 °C, 13 °C above its normal in this game.
What I found:
• Google Chrome is using 18% of the graphics card (probably a video or heavy tab open).
```

## What it does

- **Detects your game automatically** when it opens (fullscreen or heavy graphics card use).
- **Learns each game's normal**: average FPS and temperature on *your* PC.
- **Finds the cause** when FPS drops, the graphics card heats up, the CPU maxes out, the disk chokes or RAM fills up: Windows Update, antivirus, browsers, OneDrive, game launchers and more.
- **Fixes it safely**:
  - lowers the priority of background programs (CPU and disk);
  - frees idle RAM held by other programs;
  - pauses Windows Update while you play;
  - switches off "Power saver" mode while you play;
  - closes programs, **only the ones you allowed** in your list.
- **Analyzes the heavy parts of the game** (crowds, explosions, lots on screen): shows your FPS there, counts stutters and tells you **what's holding you back**: graphics card, CPU, RAM or disk. The tip changes with it: if the CPU is the limit, lowering shadows barely helps, and it tells you so.
- **Doesn't confuse a heavy scene with a problem**: if FPS drops because the scene is heavy and no program is getting in the way, it explains instead of raising a false alarm.
- **Undoes everything when the game closes.**
- **Gets smarter over time.** After each session, it compares with previous ones:
  - if the game got slower because of some program, it learns a fix and applies it **before** your next session starts;
  - if the game got slower and there's nothing it can fix (game update, driver, heat), it watches **3 sessions**, then shows a **mandatory notice** and updates the game's normal. That notice shows even with notifications off, but **never during a game**: it waits for you to close it.

## Two simple options

1. **Ask for my permission** or **fix it automatically**.
2. **Show notifications on screen**: on or off. With automatic mode and notifications off, it works silently and logs everything in its history.

Notifications are small, appear in the corner of the screen and **don't steal focus from your game**.

Available in **English** and **Português** (switch any time with the 🌐 menu).

## Safety

- **Never touches the game process** or anti-cheat (Vanguard, EasyAntiCheat, BattlEye, FACEIT...).
- Doesn't touch Windows system parts, your antivirus, Discord or OBS.
- Closes programs politely (like clicking the X), and only those on your list.
- Everything is undone when the game closes or when you close Sentinela FPS.

## Does it slow down my PC?

Barely. With no game open, it only checks which window is in front every 3 seconds. During a game, it does a full reading every 2 seconds and runs at **low priority**: if your PC is under pressure, your game always comes first.

## Download and run

1. Go to **[Releases](https://github.com/SamuPcSOS/SentinelaFPS/releases)** and download **`SentinelaFPS.exe`**.
2. Double-click it. That's it, no installation needed.
3. Windows may show **"Windows protected your PC"**. That happens with every new program that doesn't have a paid digital signature. Click **More info → Run anyway**. The full source code is right here if you want to check it.

Recommended: click **"Run as administrator"** inside the app. Without it, it can't pause Windows Update or measure FPS.

It needs to be **running, but not on screen**: you can minimize it and play normally.

### Running from source (for developers)

Install [Python 3.10+](https://www.python.org/downloads/) (check "Add Python to PATH"), download the code with **Code → Download ZIP**, extract it and double-click **`iniciar.bat`**.

### Optional extras

| For | Do this |
|---|---|
| **FPS, stutters and heavy-area analysis** | Download PresentMon (the `PresentMon-x.x.x-x64.exe` file) from [github.com/GameTechDev/PresentMon/releases](https://github.com/GameTechDev/PresentMon/releases) and put it in the same folder as `SentinelaFPS.exe`. |
| **AMD/Intel graphics card and CPU temperature** | Install and keep [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) open. NVIDIA cards work without it. |

Without the extras, Sentinela FPS still monitors CPU, RAM, disk and graphics card usage.

## Works with other programs too

Add any heavy program (e.g. `blender.exe`) to the "Games or programs that weren't detected automatically" list. CPU, RAM, disk, Windows Update and temperature checks work the same; FPS only makes sense for programs that draw frames continuously.

## Limitations (being honest)

- **Windows 10/11 only.**
- It can't fix hardware problems: heat from dust, old thermal paste or a weak part. In those cases, it **warns you and explains**.
- In **exclusive fullscreen**, some games hide notifications. Use "borderless fullscreen" or automatic mode.
- Online games can lag because of your internet connection, which Sentinela FPS doesn't measure yet.

## Where data is stored

In `%APPDATA%\SentinelaFPS`: settings, each game's "normal" and the history. Nothing leaves your PC.

## Support the project ❤️

I'm a student and I built Sentinela FPS without even having a PC of my own. With your support, I can buy my own PC and create even more projects like this one.

If you're in Brazil, you can transfer from any bank to my Pix key (Itaú):

`fac98fe7-8eeb-4c77-b272-daf82250155e`

Every bit helps, even a ⭐ on the repository!

## Contributing

Translations, bug reports and pull requests are welcome. All texts live in `idioma.py`, so adding a new language is just one dictionary.

## License

MIT. See [LICENSE](LICENSE).
