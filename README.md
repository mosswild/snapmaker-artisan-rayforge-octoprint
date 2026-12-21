# Snapmaker Artisan (40W / 10W Laser) + Rayforge + OctoPrint Setup

Ready-to-use, sanitized configuration files, macros, G-code dialect, calibrated 40W recipes, OctoPrint laser-safe scripts, and a full SOP for running a **Snapmaker Artisan** laser through **OctoPrint** and **Rayforge (`1.15.0+`)**.

> **Important:** Requires **Rayforge `1.15.0-beta5` or newer** (Rayforge `1.14.0` had an OctoPrint raw-WebSocket bug that left the machine stuck on `Unknown` with Macros/Home/Frame disabled).

## What's Included

- **`rayforge/machines/2f6a259c-d50c-4563-bba6-0d9518211f7b.yaml`** — Snapmaker Artisan machine profile with:
  - 40W full-power (`tool_number: 1`), **40W Half-Power / 20W** (`tool_number: 0` for finer engraving), and 10W laser heads (`frame_repeat_count: 1`, 40W `pointer_offset_x: -21.6`, `pointer_offset_y: 0.0`)
  - 8 workflow macros (`Crosshair On/Off`, `Zero Origin at Crosshair`, `Zero Origin Here`, `Enclosure Fan On/Off`, `Park Head (Upper Right)`, `Return to Origin (Crosshair)`)
  - Automatic **`WORKFLOW_START`** (turns crosshair off + unlocks laser with `M2000 L1 P0`) and **`WORKFLOW_END`** (`M400` + `M5` + re-locks laser `M2000 L1 P1` + double-blinks enclosure LEDs `M2000 W1 P0/P100` to signal *done & locked*)
- **`rayforge/dialects/c361162b-4289-43bb-8a98-532f5f55fe9b.yaml`** — `Snapmaker Marlin` dialect with **inline laser power** (`continuous_laser_mode: true`, `M3 S0`, inline `S` on motion moves so overscan doesn't stop & over-burn raster edges), automatic **40W/20W half-diode switching** (`tool_change: M400\nM2000 L23 P{tool_number}`), `M8`/`M9` air assist pump, `M400`/`M5`/`M9`/`M2000 L23 P1`/`M2000 L1 P1` postscript failsafe, and crosshair return to `(0, 0)`.
- **`rayforge/recipes/` & `rayforge/materials/`** — 9 40W recipes (all with `air_assist: true`, including a test-grid calibrated **3 mm Basswood Cut** at `625 mm/min`, 100% power, 1 pass, and Basswood engraving recipes wired to the **40W Half-Power / 20W** head) + 4 10W recipes.
- **`octoprint/octoprint_gcode_scripts.json`** — Jinja2-conditional `afterPrintCancelled`, `afterPrintPaused`, and `beforePrintResumed` scripts that behave safely for **both** 3D printing (`Artisan` profile) and Laser (`Artisan Laser` profile).
- **`octoprint/octoprint_laser_extras.json`** — `Artisan Laser` OctoPrint printer profile, blue `• LASER` navbar CSS for **UI Customizer**, and a `Suppress Snapmaker status` terminal filter.
- **`docs/artisan_40w_rayforge_sop.md`** — Full step-by-step operating procedure with screenshots and `1.15.0-beta5` workarounds.

## Quick Setup

### 1. Rayforge
1. Quit Rayforge.
2. Copy the folders inside `rayforge/` (`machines/`, `dialects/`, `recipes/`, `materials/`) into your Rayforge config directory:
   - **macOS:** `~/Library/Application Support/rayforge/`
   - **Linux:** `~/.config/rayforge/`
   - **Windows:** `%APPDATA%\rayforge\`
3. Open `machines/2f6a259c-d50c-4563-bba6-0d9518211f7b.yaml` and replace `<YOUR_OCTOPRINT_IP>` and `<YOUR_OCTOPRINT_API_KEY>` with your OctoPrint IP/hostname and API key (or edit them inside Rayforge's **Settings → Machine → Connection**).
4. Reopen Rayforge and select **Snapmaker Artisan**.

### 2. OctoPrint (1-Command Setup)
Run the included zero-dependency Python setup script—it prompts you for your OctoPrint host, API key, and desired laser profile name (default: `Artisan Laser`), preserves your existing 3D-printer Cancel/Pause/Resume scripts inside the `{% else %}` block, adds the blue `• LASER` UI Customizer navbar CSS, and adds the Snapmaker terminal filter:

```bash
python3 octoprint/configure_octoprint_artisan_laser.py
```

*(Pass `--dry-run` to preview changes first, or `--host`, `--api-key`, and `--profile-name` to run non-interactively. Manual JSON reference files are also included in `octoprint/`.)*

### 3. Read the SOP
See [docs/artisan_40w_rayforge_sop.md](docs/artisan_40w_rayforge_sop.md) for the complete per-cut workflow, Pointer Alignment framing guide, and safety notes.

## Adapting for Other Snapmaker Laser Modules (10W, 20W, 2W IR)
The `Snapmaker Marlin` dialect (`M2000 L1` safety lock, enclosure fan `M2000 W2`, LEDs `M2000 W1`) and OctoPrint scripts work across Snapmaker laser modules, with a few module-specific differences:

- **10W Diode (455 nm):** Already included as a head in `rayforge/machines/` (plus 4 starter recipes). Has no red crosshair or air pump (`air_assist` off). Its built-in camera is a Luban/touchscreen feature rather than a G-code workflow in Rayforge, so frame with a low-power beam (`frame_power_percent: 2.0`), zero with **`Zero Origin Here`** (`G92 X0 Y0 Z0`), and change the dialect postscript return from `G0 X21.6 Y0` to `G0 X0 Y0`.
- **20W Diode (455 nm):** Supports Smart Air Assist (`M8`/`M9`) and red crosshair (`M2000 L13 P1/P0`), but its crosshair offset is on **Y** (~`15.1 mm`, `0 mm` X) rather than the 40W's `-21.6 mm` X. Add a 20W head in Rayforge and update `pointer_offset_x/y`, the crosshair zero/return macros, and the dialect postscript return to match.
- **2W IR (1064 nm):** Supports red crosshair (`M2000 L13 P1/P0`) with its own calibrated offset (see **Settings → 2W Laser → Cross Line Indicator Offset** on the touchscreen) and has no air pump (`air_assist` off). It also adds **`M2000 L30 P<n>`** for **Standby Mode** (TEC thermal protection)—verify `P0`/`P1` behavior on your firmware before wiring it into `WORKFLOW_START` / `WORKFLOW_END` hooks.
- **Recipes:** For 20W, 2W IR, or new materials, dial in speed, power, and passes with Rayforge's **Material Test Grid** on scrap first.

## Companion Addon: Rayforge Web Pendant
If your computer isn't right next to the Artisan while you're aligning stock or focusing the laser, check out [**rayforge-pendant**](https://github.com/mosswild/rayforge-pendant)—a Rayforge addon that serves a mobile-friendly web CNC pendant / control panel on your local network so you can jog, zero, frame, and trigger macros right from your phone or tablet.

## Roadmap / TODO
- [ ] **Verify `M2000 L1` Safety Lock & Enclosure Door Interlock behavior (experiments to run):**
  - **Door open at unlock:** With the enclosure door open, send `M1006`, then `M2000 L1 P0`, then `M1006` (and re-lock with `M2000 L1 P1`) to verify whether firmware refuses to unlock or if `M2000 L1 P0` overrides door-open protection.
  - **Door opened while unlocked over USB:** With the door closed, send `M2000 L1 P0` and confirm `M1006` shows unlocked, then open the door and re-check `M1006` to verify whether opening the door immediately re-engages `safety_lock: LOCK` / kills laser power during a USB/OctoPrint job.
  - **Compare against Snapmaker Luban:** Export a small 40W `.nc` job from Luban and inspect its header/footer to see whether Luban emits `M2000 L1 P0`/`P1` directly or relies on the touchscreen/controller, and update SOP/hooks accordingly (including `M1010` door-detection checks if needed).
- [ ] **200W CNC Support (`Artisan CNC` profile):**
  - Add an **`Artisan CNC`** printer profile in OctoPrint with its own distinct UI Customizer navbar color (e.g., green `• CNC`) alongside `Artisan` (orange = 3D Print) and `Artisan Laser` (blue = Laser).
  - Add a CNC branch to OctoPrint's `afterPrintCancelled` / `afterPrintPaused` / `beforePrintResumed` Jinja2 scripts (lift Z clear of stock/clamps first, `M5` spindle off, keep steppers energized—no `M84`, no filament retract/hotend heating).
  - Create a separate Rayforge CNC dialect/profile for the 200W spindle head (without laser `M2000 L1` lock/unlock hooks or the `X21.6` crosshair return move).
- [x] Add a screenshot of the OctoPrint blue `• LASER` navbar theme to `docs/sop_assets/`.
