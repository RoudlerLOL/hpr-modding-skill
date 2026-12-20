# How to install (step by step, no experience needed)

This guide is for Windows. It takes about 2 minutes. You don't need Git, coding or any commands.

## Before you start

You need **one** of these AI apps, installed and signed in:
- **Claude Code**: the Claude desktop app (Code tab) or the `claude` terminal app
- **Codex**: OpenAI's Codex app or CLI

> ⚠️ Mods made with this skill are not guaranteed to be perfect: always check the export in game and fine-tune it by hand.

## Part 1: Install the skill

### Step 1: Download it
1. Go to **https://github.com/RoudlerLOL/hpr-modding-skill**
2. Click the green **`<> Code`** button (top right of the file list).
3. Click **Download ZIP** at the bottom of the menu.

A file called `hpr-modding-skill-main.zip` lands in your **Downloads** folder.

### Step 2: Unzip it
1. Open your **Downloads** folder.
2. **Right-click** `hpr-modding-skill-main.zip` and choose **Extract All...**
3. Click **Extract**.

A new folder called `hpr-modding-skill-main` opens. Inside it is **another folder with the same name**: double-click to open that one too. Now you'll see files like `install.bat`, `INSTALL.md` and `README.md`.

> ⚠️ Don't skip this step. The installer doesn't work from inside the ZIP.

### Step 3: Run the installer
1. In that folder, **double-click `install.bat`**.
   (If you can't see `.bat`, look for **install** with a gear-window icon.)
2. If a blue box says **"Windows protected your PC"**, click **More info**, then **Run anyway**. Windows shows this for any file downloaded from the internet.
3. A black window asks which app you use. Type the number and press **Enter**:
   - `1` = Claude Code
   - `2` = Codex
   - `3` = Both
4. When it says **Done**, press any key to close it.

### Step 4: Restart your AI app
Close the app **completely** and open it again. For a terminal app, close the terminal window and start a new one.

### Step 5: Check that it worked
Ask your AI:

> What do you know about modding cars for NFS Hot Pursuit Remastered?

If it talks about slots, `VEH_` bundles, Blender 3.6 and DGIorio's add-ons, the skill is working. ✅

In Codex you can also type `$hpr-car-modding` to call it directly.

## Part 2: The modding tools (needed to actually build mods)

The skill teaches the AI how to mod. To build mods, your PC also needs:

1. **Blender 3.6.** It must be 3.6: newer versions don't work with the add-ons. Get it from blender.org → Download → "Previous versions".
2. **DGIorio's NFS Hot Pursuit Remastered add-ons** (importer, exporter, bundle packer), installed into Blender 3.6.
   Also **DGIorio's Criterion modding helpers** (`criterion_modding_helpers.py`), installed the same way.
3. **Python 3** from **python.org**. During install, **tick "Add python.exe to PATH"** at the bottom of the first screen.
4. **NFS Hot Pursuit Remastered** itself (your own copy).
5. Only for **Burnout conversions**: DGIorio's Burnout Paradise importer (with its library) in Blender 3.6, and your own copy of **Burnout Paradise Remastered**.

Then just ask your AI:

> Run the HPR setup check. My Blender is at C:\path\to\blender.exe

It runs `check_setup.py` and tells you what's missing, in plain words.

## Something went wrong?

| Problem | Fix |
|---|---|
| "ERROR: the skill files were not found" | You ran `install.bat` from inside the ZIP. Do Step 2 (Extract All), then run it from the unzipped folder. |
| The black window closes instantly | Right-click `install.bat` → **Show more options** → **Run as administrator**, or redo Step 2. |
| The AI doesn't know about the skill | Fully close and reopen the app (Step 4). Still nothing? Run `install.bat` again and pick the right app. |
| Codex still doesn't see it | Make sure Codex is up to date, then restart it. The installer copies the skill to both places Codex looks (`.agents\skills` and `.codex\skills`). |
| Updating to a new version | Download the ZIP again (Steps 1–3). When the installer asks to replace the old version, type `Y`. |

## Advanced: Claude Code plugin install (auto-updates)
If you use the `claude` terminal app, you can install it as a plugin instead. Type these into Claude Code, one at a time:
```
/plugin marketplace add RoudlerLOL/hpr-modding-skill
```
```
/plugin install hpr-modding@hpr-modding-skill
```
