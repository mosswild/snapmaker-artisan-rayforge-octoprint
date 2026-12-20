# Snapmaker Artisan 40W Laser + Rayforge SOP

> [!IMPORTANT]
> **Safety Summary:** Your configuration keeps the 40W laser **locked (`safety_lock: LOCK`)** at all times except during an active cut workflow. A **double-blink of the enclosure LEDs** signals that all moves have finished and the laser is **off and re-locked**.

---

## System Overview

| Component | Configuration |
| :--- | :--- |
| **CAM / Sender** | Rayforge `1.15.0-beta5` (macOS universal) |
| **Print Server** | OctoPrint `2.0.3` at `http://<YOUR_OCTOPRINT_IP>` (`/dev/ttyUSB0`, `115200` baud) |
| **Machine / Head** | Snapmaker Artisan — **40W Diode Laser** (`tool_number: 1`, `spot_size_mm: [0.1, 0.15]`) + **40W Half-Power / 20W** (`tool_number: 0`, `spot_size_mm: [0.08, 0.1]`) |
| **Crosshair Offset** | Red crosshair is **`21.6 mm` left (`-X`)**, **`0.0 mm` Y** of the laser nozzle (`pointer_offset_x: -21.6`, `pointer_offset_y: 0.0`) |
| **Frame Repeats** | `1` pass (configured on both 40W and 10W heads) |
| **Machine Config** | [2f6a259c-d50c-4563-bba6-0d9518211f7b.yaml](../rayforge/machines/2f6a259c-d50c-4563-bba6-0d9518211f7b.yaml) |
| **G-code Dialect** | [c361162b-4289-43bb-8a98-532f5f55fe9b.yaml](../rayforge/dialects/c361162b-4289-43bb-8a98-532f5f55fe9b.yaml) |

---

## Step-by-Step Cutting Workflow

### 1. Startup (Once per Power-On)
1. Power on the Snapmaker Artisan and OctoPi (`http://<YOUR_OCTOPRINT_IP>`).
2. In OctoPrint, select the **`Artisan Laser`** printer profile and confirm the printer is connected (`/dev/ttyUSB0`, `115200`, state **Operational**). The navbar turns **blue with `• LASER`** when the laser profile is active:

   ![OctoPrint navbar showing blue LASER mode theme when Artisan Laser profile is selected](sop_assets/octoprint_laser_navbar.png)
3. Open **Rayforge** and confirm the top-right status badge shows **`Snapmaker Artisan — Idle`**.
4. Click **Home** (`G28`) once so machine coordinates (`G53`) are calibrated. *(Z homes **upward** away from the bed.)*

   ![Rayforge 1.15.0-beta5 main window showing Snapmaker Artisan Idle](sop_assets/rayforge_overview.png)

### 2. Document & Operation Setup (Rayforge 1.15.0)
1. Import or arrange your parts on the canvas (orienting long cuts along **Y** or wood grain horizontally along **X** helps balance the `0.10 × 0.15 mm` rectangular 40W spot).
2. Assign your 40W recipe to the step (all 9 40W recipes have **Air Assist ON**).
3. **To exclude a single part without deleting it:**
   - In the left sidebar under **Operations → Workflow → Step**, click that part row and press **`Fn + Delete`** (or **Edit → Remove**).
   - *(Note: the 2D canvas may keep a stale pink outline—verify in **3D** view or confirm the step's row count & ETA dropped.)*

   ![Rayforge left sidebar showing 2 Parts with only 1 assigned to Contour (pink = cuts, gray = skipped)](sop_assets/rayforge_sidebar_exclude.png)
4. **To skip an entire workflow:** Disable the workflow rather than only hiding its eye icon *(hidden workflows still cut)*.
5. **For unfamiliar materials:** Use **Tools → Create Material Test Grid** (`Speed vs. Passes` at `100%` power with Air Assist ON) on scrap first.

### 3. Material Placement, Focus & Zeroing
1. Place your material flat on the laser slats and secure any bow/warp with magnets or pins.
2. **Set Z focus height:** Flip down the 40W laser's **focus lever**, jog **Z** down until the lever just touches the top surface of the material, then **flip the lever back up**.
3. Run **Machine → Macros → `Crosshair On - 40W Diode Laser`**.
4. Jog **X and Y** until the red crosshair sits on your desired `(0, 0)` origin (bottom-left of your stock).
5. Run **Machine → Macros → `Zero Origin at Crosshair`** (`G92 X21.6 Y0 Z0`).

   ![Rayforge bottom Controls and Jog panel showing G54, Current Position, Pointer Alignment, Jog Speed/Distance, and Jog pad](sop_assets/rayforge_jog_panel.png)

> [!WARNING]
> Do **not** use Rayforge's **Zero Axes** buttons over OctoPrint—because OctoPrint doesn't stream live `Current Position` (`---`), those buttons silently do nothing ([#995](https://github.com/rayforge-org/rayforge/issues/995)). Always use **`Zero Origin at Crosshair`** (or **`Zero Origin Here`** if aiming with the nozzle).

### 4. Framing (Verify Cut Area)
1. On the **`Current Position`** row in the bottom control panel, toggle **Pointer Alignment** **ON** (the leftmost two-dots button, highlighted gray when active):

   ![Pointer Alignment toggle button in Rayforge bottom control panel](sop_assets/pointer_alignment_button.png)

   - **Pointer Alignment ON:** **Frame** shifts by `+21.6 mm` in X so the **red crosshair** traces the exact cut area on your material.
   - **Pointer Alignment OFF:** **Frame** traces with the **laser nozzle** (useful for checking actual head clearance).
2. Click **Frame** (or **Frame Outline** for tight irregular/round pieces, or **with Overscan** for raster engraving).
   - Traces **1 pass** with no fan, laser stays **locked**, and the crosshair parks back at `(0, 0)` when done.

   ![Rayforge Frame menu options: Frame, Frame with Overscan, Frame Outline, and Frame Outline with Overscan](sop_assets/rayforge_frame_menu.png)

### 5. Running the Cut
1. Close the enclosure door completely (wear laser safety glasses if near the machine).
2. Run **Machine → Macros → `Enclosure Fan On`** (`M2000 W2 P100`).
3. *(Optional)* Toggle **Pointer Alignment** OFF to skip the beam-vs-dry-run confirmation prompt.
4. Click **Send Job**. The following happens automatically:
   - **`WORKFLOW_START`:** Turns crosshair off (`M2000 L13 P0`) and unlocks the laser (`M2000 L1 P0`).
   - **Cut/Engrave:** Air assist pump turns on (`M8`), laser cuts, pump turns off (`M9`).
   - **`WORKFLOW_END`:** Waits for all buffered moves (`M400`), turns laser off (`M5`), re-locks the laser (`M2000 L1 P1`), and **double-blinks the enclosure LEDs** (`M2000 W1 P0/P100`, leaving lights ON).
   - **Postscript:** Failsafe `M400`/`M5`/`M9`/`M2000 L1 P1`, then returns the crosshair to `(0, 0)` (`G0 X21.6 Y0 F3000`).

> [!CAUTION]
> **If you cancel mid-cut (Stop):** OctoPrint's `afterPrintCancelled` script immediately runs `M5` (laser off), `M9` (air pump off), and `M2000 L1 P1` (lock laser). With the **`Artisan Laser`** profile selected, it stops cleanly in place so your **Z focus and `G92` origin stay intact** (whereas the 3D-printing `Artisan` profile parks at `X400 Y400 Z400` and disables steppers).

### 6. Inspecting & Re-Cutting (Without Losing Z or Origin)
1. Let the enclosure fan clear the smoke.
2. Run **Machine → Macros → `Park Head (Upper Right)`** (`G90` + `G53 G0 X380 Y380 F3000`). This moves the head out of the way and brings the bed forward **without touching Z or clearing `G92`**.
3. Open the door and inspect the cut.
4. **If it needs another pass** (and the wood hasn't moved): close the door and either click **Send Job** directly or run **`Return to Origin (Crosshair)`** first.
5. When finished, run **Machine → Macros → `Enclosure Fan Off`** (`M2000 W2 P0`).

---

## Reference: Macros & Automatic Hooks

### Manual Macros (`Machine → Macros`)

| Macro | G-code | Purpose |
| :--- | :--- | :--- |
| **Crosshair On - 40W Diode Laser** | `M2000 L13 P1` | Turns on red targeting crosshair |
| **Crosshair Off - 40W Diode Laser** | `M2000 L13 P0` | Turns off red targeting crosshair |
| **Zero Origin at Crosshair** | `G92 X21.6 Y0 Z0` | Sets `(0, 0, 0)` at the red crosshair (`21.6 mm` left of nozzle) |
| **Zero Origin Here** | `G92 X0 Y0 Z0` | Sets `(0, 0, 0)` directly under the laser nozzle |
| **Enclosure Fan On** | `M2000 W2 P100` | Turns enclosure exhaust fan on at 100% |
| **Enclosure Fan Off** | `M2000 W2 P0` | Turns enclosure exhaust fan off |
| **Park Head (Upper Right)** | `G90` / `G53 G0 X380 Y380 F3000` | Parks head at machine `(380, 380)` without touching Z or `G92` |
| **Return to Origin (Crosshair)** | `G90` / `G0 X21.6 Y0 F3000` | Returns red crosshair to `(0, 0)` without touching Z |

### Automatic Hooks & Dialect Scripts

| Trigger | G-code | Runs on Frame? |
| :--- | :--- | :--- |
| **Dialect Preamble** | `G21`, `G90`, `G0 S0`, `G1 S0`, `G54` | Yes |
| **`WORKFLOW_START` Hook** | `M2000 L13 P0` (crosshair off), `M2000 L1 P0` (unlock laser) | **No** (cuts only) |
| **Air Assist On / Off** | `M8` / `M9` (40W air assist pump) | **No** (cuts only) |
| **40W / 20W Mode (`tool_change`)** | `M400`, `M2000 L23 P0` (20W half-diode) / `M2000 L23 P1` (40W full) | **No** (cuts only) |
| **Inline Laser Power** | `M3 S0` + inline `G1 ... S{power}` / `S0` (`continuous_laser_mode: true`) | **No** (cuts only) |
| **`WORKFLOW_END` Hook** | `M400`, `M5`, `M2000 L1 P1` (lock), double-blink `M2000 W1 P0/P100` | **No** (cuts only) |
| **Dialect Postscript** | `M400`, `M5`, `M9`, `M2000 L23 P1`, `M2000 L1 P1`, `G0 X21.6 Y0 F3000` | Yes |
| **OctoPrint `afterPrintCancelled`** | `M5`, `M9`, `M2000 L1 P1` *(stops in place on `Artisan Laser`; 3D-printer cancel lines run only on other profiles)* | On Cancel |

---

## Reference: 40W Laser Recipes

All 9 40W recipes have **`air_assist: true`** (`recipe_apply: true`) enabled:

| Recipe | Speed (mm/min) | Power | Passes | Air Assist |
| :--- | :---: | :---: | :---: | :---: |
| **40W — 3mm Basswood Cut** *(calibrated)* | `625` | `100%` | `1` | On (`M8`) |
| **40W — Basswood Engraving** *(Half-Power / 20W)* | `4200` | `20%` | `1` | On (`M8`) |
| **40W — Basswood Light Engraving** *(Half-Power / 20W)* | `3800` | `15%` | `1` | On (`M8`) |
| **40W — Basswood Vector Score** | `6000` | `20%` | `1` | On (`M8`) |
| **40W — 3mm Cardboard Cut** | `2000` | `75%` | `1` | On (`M8`) |
| **40W — 3mm Cardboard Fold Perforation** | `2000` | `75%` | `1` | On (`M8`) |
| **40W — 5mm MDF/Engineered Wood Cut** | `540` | `100%` | `1` | On (`M8`) |
| **40W — 5mm MDF Cut (2-Pass)** | `600` | `100%` | `2` | On (`M8`) |
| **40W — MDF Vector Score** | `1800` | `50%` | `1` | On (`M8`) |

### 3 mm Basswood Calibration Reference
At `100%` power, 1 pass dropped out cleanly at `500`, `625`, and `750 mm/min` (`875` and `1000` did not). **`625 mm/min` (1 pass)** gives the cleanest, smoke-free cut with margin for X-axis/glue-pocket variation:

![3mm Basswood Speed vs Passes Material Test Grid](sop_assets/basswood_3mm_test_grid.jpg)

---

## Known `1.15.0-beta5` Quirks & Filed Issues

| Issue | Workaround |
| :--- | :--- |
| [#995](https://github.com/rayforge-org/rayforge/issues/995) — OctoPrint `Zero Axes` buttons do nothing | Use **`Zero Origin at Crosshair`** / **`Zero Origin Here`** macros |
| [#997](https://github.com/rayforge-org/rayforge/issues/997) — Left sidebar right-click menu unresponsive on macOS | Select row + **Edit → Remove** or **`Fn + Delete`** |
| [#998](https://github.com/rayforge-org/rayforge/issues/998) — Stale pink 2D preview after removing part from step | Verify in **3D** view or check row count & ETA |
| [#999](https://github.com/rayforge-org/rayforge/issues/999) — Intermittent `SIGSEGV` in `gtk_action_muxer_action_enabled_changed` | Reopen Rayforge (timing race; config files are unaffected) |
| [#1000](https://github.com/rayforge-org/rayforge/issues/1000) — Mac `delete` (`BackSpace`) key doesn't trigger Remove | Use **`Fn + Delete`** or **Edit → Remove** |
| [#1009](https://github.com/rayforge-org/rayforge/issues/1009) — No job-finished sound/notification in Rayforge | Enclosure LEDs double-blink via `WORKFLOW_END` hook |
