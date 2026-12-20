# Snapmaker Artisan (40W / 10W Laser) + Rayforge + OctoPrint Setup

Ready-to-use, sanitized configuration files, macros, G-code dialect, calibrated 40W recipes, OctoPrint laser-safe scripts, and a full SOP for running a **Snapmaker Artisan** laser through **OctoPrint** and **Rayforge (`1.15.0+`)**.

> **Important:** Requires **Rayforge `1.15.0-beta5` or newer** (Rayforge `1.14.0` had an OctoPrint raw-WebSocket bug that left the machine stuck on `Unknown` with Macros/Home/Frame disabled).

## What's Included

- **`rayforge/machines/2f6a259c-d50c-4563-bba6-0d9518211f7b.yaml`** — Snapmaker Artisan machine profile with:
  - 40W & 10W laser heads (`frame_repeat_count: 1`, 40W `pointer_offset_x: -21.6`, `pointer_offset_y: 0.0`)
  - 8 workflow macros (`Crosshair On/Off`, `Zero Origin at Crosshair`, `Zero Origin Here`, `Enclosure Fan On/Off`, `Park Head (Upper Right)`, `Return to Origin (Crosshair)`)
  - Automatic **`WORKFLOW_START`** (turns crosshair off + unlocks laser with `M2000 L1 P0`) and **`WORKFLOW_END`** (`M400` + `M5` + re-locks laser `M2000 L1 P1` + double-blinks enclosure LEDs `M2000 W1 P0/P100` to signal *done & locked*)
- **`rayforge/dialects/c361162b-4289-43bb-8a98-532f5f55fe9b.yaml`** — `Snapmaker Marlin` dialect (`M8`/`M9` air assist pump, no `G28 R` homing surprise, `M400`/`M5`/`M9`/`M2000 L1 P1` postscript failsafe, and crosshair return to `(0, 0)`).
- **`rayforge/recipes/` & `rayforge/materials/`** — 9 40W recipes (all with `air_assist: true`, including a test-grid calibrated **3 mm Basswood Cut** at `625 mm/min`, 100% power, 1 pass) + 4 10W recipes.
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

## Adapting for Other Lasers
The OctoPrint Jinja2 safety-script pattern and Rayforge workflow structure work for any Marlin- or GRBL-based laser behind OctoPrint. To adapt these files for another machine:
- **Bed dimensions & pointer offset:** Update workspace extents and `pointer_offset_x`/`pointer_offset_y` in the Rayforge machine YAML (`rayforge/machines/`), plus the `G92` / park coordinates in the macros.
- **Snapmaker-specific `M2000` commands:** Replace or remove `M2000 L1` (laser lock/unlock), `M2000 L13` (crosshair), `M2000 W1` (enclosure LEDs), and `M2000 W2` (enclosure fan) in the machine hooks, dialect postscript, and OctoPrint scripts if your controller doesn't use Snapmaker Marlin extensions.
- **Air assist:** Swap `M8`/`M9` in the dialect if your machine uses a different air-assist command (e.g., `M7`) or disable `air_assist` in the recipes if you don't have one.
- **Recipes:** Treat the included 40W/10W speeds and power values as starting points and run Rayforge's **Material Test Grid** on scrap first.

## Roadmap / TODO
- [ ] **200W CNC Support (`Artisan CNC` profile):**
  - Add an **`Artisan CNC`** printer profile in OctoPrint with its own distinct UI Customizer navbar color (e.g., green `• CNC`) alongside `Artisan` (orange = 3D Print) and `Artisan Laser` (blue = Laser).
  - Add a CNC branch to OctoPrint's `afterPrintCancelled` / `afterPrintPaused` / `beforePrintResumed` Jinja2 scripts (lift Z clear of stock/clamps first, `M5` spindle off, keep steppers energized—no `M84`, no filament retract/hotend heating).
  - Create a separate Rayforge CNC dialect/profile for the 200W spindle head (without laser `M2000 L1` lock/unlock hooks or the `X21.6` crosshair return move).
- [x] Add a screenshot of the OctoPrint blue `• LASER` navbar theme to `docs/sop_assets/`.
