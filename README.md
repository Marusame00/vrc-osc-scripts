# VRC OSC Scripts
This repo contains various python OSC helper scripts that I made for VRChat, mostly stuff that interacts with the new chatbox api!

For additional feedback or help feel free to ask me on [Mastodon](https://social.gamingecke.space/@eiffelturm)

All these scripts require python3 and use pip for dependency management unless otherwise specified.

**Be sure to enable OSC in your VRChat radial menu before using these scripts!**

If you want a quick video tutorial on how to use these scripts, check this [video I made](https://www.youtube.com/watch?v=y9XOGtOaIV8)!

## VRCSubs
This script attempts to auto-transcribe your microphone audio into chat bubbles using the Google Web Search Speech API (via the `SpeechRecognition` package) -- It's considered a prototype and has some issues, but is kinda neat!

![VRCSubs in action!](https://raw.githubusercontent.com/Eiffelturm/VRC-OSC-Scripts/main/Screenshots/subtitles.gif)

### Usage
#### Auto
If you're on windows, try double-clicking `VRCSubs.exe` in the folder!

The script should start listening to you right away and will send chatbox messages as you speak!

### OSC Avatar Control
You don't _need_ any avatar-specific setup to use VRCSubs! But if you'd like you can add some additional paramaters to make controlling it easier. For more information check out: [VRCSubs OSC Avatar Toggle Setup](https://github.com/Eiffelturm/VRC-OSC-Scripts/wiki/VRCSubs-OSC-Avatar-Toggle-Setup)

### OSCQuery and the control port
VRCSubs listens for OSC control messages (mic mute status, and the avatar parameters below) on a local UDP port. Older versions always used a fixed port, `9001`, which meant that any other OSC app already holding that port -- VRChat itself, an OSC aggregator, another script -- would take it first and VRCSubs would silently lose its controls.

VRCSubs now uses [OSCQuery](https://github.com/cyberkitsune/tinyoscquery) instead. On startup it advertises its endpoints over OSCQuery and listens on a free UDP port that VRChat discovers automatically, so it no longer competes for a fixed port and can run alongside other OSC tools.

The relevant options in `VRCSubs/Tools/Config.yml` are:

```yaml
# Use OSCQuery to advertise our endpoints to VRChat and pick a free port automatically.
UseOSCQuery: true

# Ignored while UseOSCQuery is true, and used as the fallback if OSCQuery is unavailable.
OSCControlPort: 9001
```

With `UseOSCQuery: true` (the default) the port is chosen at runtime. The console prints which ports were picked:

```
[OSCQuery] Running on HTTP port 50261 and UDP port 52406
[OSCQuery] Loaded values from VRChat!
```

`Loaded values from VRChat!` means VRChat was found and its current parameter values were read. If VRChat is not running yet you will see `VRChat client not found, using config file values` instead, and the values from `Config.yml` are used.

VRCSubs falls back to the fixed `OSCControlPort` when `tinyoscquery` is not installed or when OSCQuery setup raises an error. In that case the console reports it:

```
[OSCQuery] Setup failed: ... - falling back to OSCControlPort 9001
```

Set `UseOSCQuery: false` if you need a predictable fixed port, for example when routing VRCSubs through an OSC aggregator that expects to send to a specific port. Then set `OSCControlPort` to the port you want and point the aggregator at it.

If the fallback port is already taken, VRCSubs reports it and keeps transcribing without the controls rather than exiting:

```
[OSCThread] Unable to listen on port 9001 - [WinError 10048] ...
[OSCThread] Another OSC app is probably using that port. Mic-mute following and OSC avatar controls are disabled for this session.
```

OSCQuery requires OSC to be enabled in your VRChat radial menu, the same as the chatbox output.

### Avatar parameter names
The avatar parameters VRCSubs listens for use the `vrcsub-` prefix, matching the upstream project and existing avatars:

```
/avatar/parameters/vrcsub-Pause
/avatar/parameters/vrcsub-EnableTranslation
/avatar/parameters/vrcsub-FollowMicMute
/avatar/parameters/vrcsub-TranslateInterumResults
```

The older fork prefix `vrcosc-` is still accepted, so avatars built against either naming keep working. Both prefixes are advertised over OSCQuery and both are dispatched.

The parameter name is the config key from `VRCSubs/Tools/Config.yml`, so any option in that file can be driven from an avatar menu. The exceptions are `CapturedLanguage`, `TranslateTo` and `TranslateToSecond`, which take an index into `LanguageMapping` rather than a boolean:

```
/avatar/parameters/vrcsub-CapturedLanguage   3   -> fr-FR
/avatar/parameters/vrcsub-TranslateTo        5   -> ja-JP
```

### Configuration
Some options can be configured in `VRCSubs/Tools/Config.yml` -- Just edit that file and check the comments to see what the options are!

#### Translation
There is a prototype live translation function in VRCSubs. It's considered a prototype and the output may not always be very useful, but if you with to try it adjust the options `EnableTranslation` and `TranslateTo` in `VRCSubs/Config.yml`!

### To-do
- [x] ~~Make the hacky audio-chunking I use cut off words less~~
- [ ] Consider alternative Speech-to-text API
- [ ] Support swaping listened to / translated language via OSC input
- [ ] Make a self-updating standalone exe
- [x] ~~Support OSCQuery when it's out~~
- [x] ~~Communicate VRC mic mute status~~
- [ ] Support non-default mic / better handle mic switching
- [X] ~~Support VRC's chatbox rate-limit~~
- [x] ~~Add gif of this in action to this README~~


## VRCNowplaying
This script broadcasts what you're currently listening to your chatbox, grabbing the data from the Windows MediaManager API.

![VRCNowplaying in action!](https://raw.githubusercontent.com/Eiffelturm/VRC-OSC-Scripts/main/Screenshots/nowplaying.gif)

### Usage
#### Auto
If you're on windows, try double-clicking `VRCNowPlaying.exe` in the folder!

Now, listen to some music and watch your chatbox!

### Config
Some options can be configured in `VRCNowPlaying/Tools/Config.yml` -- Just edit that file and check the comments to see what the options are!

### Text file mode
Instead of reading the Windows media session, VRCNowPlaying can display the contents of a text file. This is useful when your player does not report to the media API, or when you want to drive the chatbox from another program.

Set `UseTextFile: true` in `VRCNowPlaying/Tools/Config.yml`. In this mode `DisplayFormat`, `PausedFormat` and `OnlyShowOnChange` are ignored -- the file contents are sent verbatim.

```yaml
UseTextFile: true
TextFileLocation: "C:/Users/Example/Now_Playing.txt"
TextFileUpdateAlways: false
```

`TextFileLocation` needs double backslashes or forward slashes, or the path will not parse:

```yaml
TextFileLocation: "C:\\Users\\Example\\np.txt"   # good
TextFileLocation: "C:/Users/Example/np.txt"      # also good
TextFileLocation: "C:\Users\Example\np.txt"      # bad
```

The file is polled every 1.5 seconds. Nothing is sent while the file is missing, empty, or whitespace only. With `TextFileUpdateAlways: false` (the default) unchanged contents are not re-sent, so the chatbox does not flicker; set it to `true` to keep the text on screen continuously.

### World blacklist
Some worlds do not allow now-playing chatboxes. VRCNowPlaying checks the world you are in and stays silent there.

The list is fetched at startup from [chatbox-club-blacklist](https://github.com/cyberkitsune/chatbox-club-blacklist), and the current world is read from VRChat's log file:

```
[WorldBlacklist] Starting world monitor!
[WorldBlacklist] Fetching world blacklist...
[WorldBlacklist] Loaded 115 worldids.
```

When you enter a blacklisted world it reports once and suppresses output:

```
[VRCNowPlaying] Not outputting chatbox as current world (<world name>) does not allow NP chatboxes.
```

Output resumes automatically when you leave. Two things to be aware of:

- The list is fetched over the network at startup, so VRCNowPlaying needs internet access to start. If the fetch fails it raises `Unable to fetch current blacklist!` and exits.
- The world is read from `%USERPROFILE%\AppData\LocalLow\VRChat\VRChat\output_log_*.txt`, so VRChat must have been run at least once on this machine.

The blacklist applies to the media path only. In text file mode the loop returns before the check, so a text file is displayed in every world.

### To-do
- [x] ~~Support customizing output format via yml~~
- [x] ~~Gif of this working~~
- [ ] Anything else?

## VRCClock
Displays the current time in your chatbox. It is the smallest of the scripts and has no dependencies beyond `python-osc` and `pyyaml`.

### Usage
```
python VRCClock/VRCClock.py
```

### Config
`VRCClock/Tools/Config.yml`:

```yaml
ClockFormat: "%H:%M"
```

`ClockFormat` is a `strftime` string, so any format code works:

```yaml
ClockFormat: "%H:%M:%S"          # 20:17:42
ClockFormat: "{timezone}: %H:%M" # literal text plus the time
```

The clock is sent to `127.0.0.1:9000` as `/chatbox/input` and refreshed on a loop. `Pause` is reserved for OSC control and should stay `false`.

## VRCSystemStats
Displays CPU, RAM and GPU statistics in your chatbox.

### Usage
```
python -m pip install -r "VRCSystem Stats/Requirements.txt"
python "VRCSystem Stats/VRCSystemStats.py"
```

It needs `psutil` and `gpustat` in addition to the listed requirements. On an NVIDIA card it reads temperature, fan speed and power draw through NVML:

```
[VRCSystemStats] CPU: 47.2% | RAM: 80.8% | RTX 3060: 44C / Fans 0% / 18W
```

### Config
`VRCSystem Stats/Tools/Config.yml`:

```yaml
DisplayMaxCPUCore: true
AMDMode: false
Format: "CPU: {cpu}% | RAM: {ram}% | {gpu_name}: {temperature}C / Fans {fans} / {power}W"
AMDFormat: "CPU: {cpu}% | RAM: {ram}%"
```

- `DisplayMaxCPUCore` reports the busiest core rather than an average, which is usually more representative.
- `AMDMode` switches to `AMDFormat` and skips the NVML query. Set it to `true` on an AMD card, otherwise you get `NVML Error: If you have an AMD graphics card, enable AMDMode in the config.`
- `DisplayCPU`, `DisplayRAM`, `DisplayGPUName`, `DisplayTemperature`, `DisplayFans` and `DisplayPower` toggle individual fields.

## VRCEverything
Combines now playing, system stats, clock and a custom status into a single script, cycling through them in one chatbox. Use this instead of running the individual scripts side by side.

### Usage
```
python VRCEverything/VRCEverything.py
```

It needs `psutil` and `gpustat` as well.

### Config
`VRCEverything/Tools/Config.yml` enables each module independently:

```yaml
EnableNowPlaying: true
EnableSystemStats: true
EnableClock: true
EnableCustomStatus: false
Delay: 0.05
```

`Delay` is the gap between messages in seconds; lower values risk rate limiting. `OverrideMusic` and `OverrideMusicDelay` speed up the other messages while music is playing.

The custom status section cycles a list of messages, indexed by an avatar parameter:

```yaml
CustomStatus: 'AFK, be right back'
EnableWhenAFK: true
CustomStatusMapping:
  - 'AFK, be right back'   # 0
  - 'Eating something'     # 1
  - 'Working in Unity'     # 2
  - 'Sleeping'             # 3
```

With `EnableWhenAFK: true`, going AFK in VRChat suppresses the other modules and shows the custom status instead, then reverts when you come back. `Earmuffs` is tracked the same way.

### OSC control port
VRCClock, VRCSystemStats and VRCEverything all listen for OSC control messages on a local UDP port. Like VRCSubs, they use [OSCQuery](https://github.com/cyberkitsune/tinyoscquery) to advertise their endpoints and pick a free port, so they no longer compete for a fixed port and can run alongside each other and other OSC tools.

```yaml
UseOSCQuery: true
OSCControlPort: 9001
```

With `UseOSCQuery: true` (the default) the port is chosen at runtime:

```
[OSCQuery] Running on HTTP port 50261 and UDP port 52406
[OSCQuery] Loaded values from VRChat!
```

VRCSubs falls back to the fixed `OSCControlPort` when `tinyoscquery` is not installed or when OSCQuery setup raises an error. Set `UseOSCQuery: false` if you need a predictable fixed port, for example when routing through an OSC aggregator.

If the fallback port is already taken, the script reports it and keeps running without the controls:

```
[OSCThread] Unable to listen on port 9001 - [WinError 10048] Only one usage of each socket address (protocol/network address/port) is normally permitted
[OSCThread] Another OSC app is probably using that port. OSC avatar controls are disabled for this session.
```

The chatbox output keeps working either way.