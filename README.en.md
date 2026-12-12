<div align="center">

# Motivy

You film yourself talking to the camera with your phone. Motivy edits the video on your computer.
Your AI assistant (Claude Code, Antigravity or Grok Build) drives the edit and follows your style.

[![Stars](https://img.shields.io/github/stars/rogerfarolix/motivy-studio?style=flat&label=stars&color=0a0a0a)](https://github.com/rogerfarolix/motivy-studio/stargazers)
[![License Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-872323)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0a0a0a)
![Linux](https://img.shields.io/badge/Linux-deb%20%7C%20rpm%20%7C%20AppImage-0a0a0a)
![MCP](https://img.shields.io/badge/MCP-Claude%20Code%20%7C%20Antigravity%20%7C%20Grok%20Build-f3a48e)

Website: [motivy.nealix.org](https://motivy.nealix.org) · [Changelog](CHANGELOG.md) (in French) · [Version française](README.md)

**Motivy is free. If it helps you, star the repository: it helps other creators find it.**

<img src="docs/images/demo_app.gif" alt="The Motivy app: first launch, dashboard, receiving a video by QR code, dark theme" width="800">

</div>

> The app, the creator profile and the editing guides are in French for now. The engine and the MCP tools work
> with videos in any language Whisper understands. Translations are welcome: see [Contributing](#contributing).

## Why Motivy

Filming a talking-head video takes ten minutes. Editing it often takes an evening: cutting silences and retakes,
adding subtitles, finding footage, adding sound effects, making a thumbnail, writing the description. Many videos stay
on the phone because of that step.

Motivy does this work on your computer. You talk to your AI assistant in Claude Code, Antigravity or Grok Build. It
reads your profile, picks a visual for each sentence, shows you its plan, then asks Motivy to render.

| Step | What Motivy does |
|---|---|
| Transfer | a link and a QR code on your Wi-Fi to send the video from your phone, no cable, no cloud |
| Formats | vertical 9:16 (TikTok, Reels, Shorts) or YouTube 16:9, with the same animated scenes |
| Cuts | removes silences and finds the sentences you repeated or restarted, even a one-word retake |
| Voice | processing suited to a voice recorded from a distance, slight speed-ups inside pauses for a natural pace |
| Subtitles | local transcription (Whisper), text placed under the chin, away from the edges |
| Visuals | real stock footage, website captures, 3D icons, animated emojis, animated scenes |
| Background | local background blur, you and your microphone stay sharp |
| Sound | real sound effects from a library, mixed under your voice |
| Publishing | thumbnail, short description and hashtags. You publish it yourself |
| Watch | a radar of the creators you follow, with a morning alert on Discord |

## How it works

```mermaid
flowchart LR
    T[Phone] -- Wi-Fi link --> M[Motivy on your computer]
    IA[Your AI: Claude Code, Antigravity or Grok Build] -- MCP tools --> M
    P[Your profile: colors, rules, shot guide] --> IA
    M --> V[Edited video + thumbnail + description]
```

Motivy is a local toolkit: cuts, sound, blur, background removal, an animation layer and the render. Your AI uses it
through MCP. Motivy never connects to your Claude, Gemini or Grok account, so you need your own subscription to
Claude (for Claude Code), Google (for Antigravity) or Grok Build.

Your profile describes your style: colors, subtitle position, what you want on screen and what you refuse. If a
proposed edit breaks one of your rules, the engine refuses to render and says why.

## Install on Windows 10 or 11

```powershell
git clone https://github.com/rogerfarolix/motivy-studio.git
cd motivy-studio
powershell -ExecutionPolicy Bypass -File installateur\installer.ps1
```

The installer adds what is missing (Python 3.12, ffmpeg, Node.js), creates an isolated Python environment, installs
the app, connects Motivy to Claude Code, Antigravity or Grok Build, and adds a desktop shortcut. On a modest
computer, add `-Leger` (light mode): the background is not blurred and rendering is much faster.

## Install on Linux

One command, on Ubuntu, Debian, Zorin, Linux Mint, Fedora and derivatives (Intel/AMD or ARM 64-bit):

```bash
curl -fsSL https://raw.githubusercontent.com/rogerfarolix/motivy-studio/main/installateur/installer-linux.sh | bash
```

It detects your distribution and processor, downloads the latest release, checks its SHA-256 checksum, installs it
with `apt` or `dnf` (asks for your `sudo` password), and prepares Python and Chromium during the installation. Then
open **Motivy Studio** from the Applications menu.

You can also pick a file on the [releases page](https://github.com/rogerfarolix/motivy-studio/releases/latest):
`.deb`, `.rpm`, AppImage or a portable `.tar.gz` (no admin rights needed). The [French README](README.md#installation-sous-linux)
details each format, updates and troubleshooting.

## First steps

1. Open Motivy. The welcome screen asks for your name, your style and the folder where videos arrive, then checks
   that your AI is connected.
2. Create your profile: in your AI, say "create my Motivy profile". It asks you about ten questions, or analyzes
   2 or 3 videos you like.
3. Film your video: vertical for social networks, horizontal for YouTube, in one take, with your teleprompter.
4. Send it: "From the phone" button in the video tab, then scan the QR code.
5. Ask your AI: "edit the video I just sent, here is my script". It shows you which visuals it plans and when,
   before rendering.
6. Get the video, the thumbnail and the description, then publish.

## Try it without filming

The [example project](exemple/README.md) (in French) downloads a 38-second raw rush and edits it in YouTube 16:9 on
your computer: cuts, distant voice, a retake removed, subtitles and animated scenes.

```bash
python scripts/exemple.py
```

## The creator profile

A profile is a folder `profils/<name>/` or `~/.motivy/profils/<name>/`:

| File | Role |
|---|---|
| `profil.json` | colors, fonts, logo, subtitle style, rules (zoom, emojis, scene length, number of real shots) |
| `guide.md` | your shot guide, which the AI reads before each edit |
| `avatar/` | optional: your animated avatar (closed, ah, oh, ee, shock as PNG) |

[`profils/roger`](profils/roger) is a complete profile with strict rules.

## MCP tools

Motivy exposes its tools to your AI over MCP: create a video project (9:16 or 16:9), write the scenes, run the
render steps, read the transcript, inspect the audio, search and download sound effects, render carousels, visuals
and reusable templates, manage fonts and logos, and read the radar alerts.

## Known limits

- macOS is not validated yet.
- Rendering needs a decent computer: count 30 minutes to 1 hour for 3 minutes of video with background blur.
  On a small computer, use light mode.
- The radar's daily schedule uses the Windows task scheduler. On Linux, run it on demand.

## Licenses

The code is under the [Apache 2.0](LICENSE) license. Fonts, icons and emojis have their own licenses, listed in
[NOTICE](NOTICE). Noto animated emojis require the credit "Animated emojis: Noto Emoji (Google), CC BY 4.0" in the
video description.

## Contributing

Feedback and contributions are welcome, in English or French. For a big change, open an issue first to discuss it.
Details are in [CONTRIBUTING.md](CONTRIBUTING.md).

Thanks to [@Obed67](https://github.com/Obed67) (Grok Build support) and [@thekiller-dev](https://github.com/thekiller-dev)
(Linux packages, editorial carousels and visuals, templates).

<div align="center">

Made in Benin by [Roger Gnanih](https://roger.nealix.org), after a Grok Bot Day with friends.

</div>
