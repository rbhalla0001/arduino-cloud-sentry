# arduino-cloud-sentry
Automated local backup and change-tracking for Arduino Cloud sketches on Linux.
# 🛡️ Arduino Cloud Sentry

### "Built by a Maker, for Makers."

I love the Arduino Cloud and ESP32s, but I'm also great at making "silly" mistakes—like overriding my best sketches or losing versions. I needed a safety net that didn't require a PhD in GitHub to use.

**Arduino Cloud Sentry** is a simple, secure, and automated local backup suite for Linux Mint. It pulls your sketches from the cloud and stores them safely on your own hardware.

## ✨ Why I built this:
- **Relatable:** No complex repositories or confusing commands.
- **Heartfelt:** Built because I lost one too many sketches to "copy-paste" errors.
- **Secure:** Uses the native Linux Keyring. No passwords hidden in the scripts.
- **Automated:** Set it once, and let it guard your code while you focus on building.

## 🚀 How it works:
1. **The Engine (Python):** Securely connects to Arduino and downloads your code + secrets.
2. **The Sentry (Bash):** Checks for changes every hour and zips them up.
3. **The Driver (Bash):** Manages the environment and makes sure everything runs like clockwork.

## 🛠️ Requirements:
- Linux (Tested on Linux Mint)
- `libsecret-tools` (to talk to your Linux keychain)
- `msmtp` (if you want email alerts)

---
*If you find this helpful, feel free to give it a ⭐ on GitHub!*
