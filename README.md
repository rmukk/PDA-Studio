# PDA Studio

Explore HPLC chromatograms, inspect UV–Vis spectra, integrate peaks across a batch, and export results to Excel. PDA Studio reads Waters Empower ASCII `.arw` exports on your computer. Once installed, it works offline and leaves the original files unchanged.

**AI Disclosure Statement: PDA-Studio was vibe coded using OpenAI’s GPT-6.3 Astra, with scientific direction and experimental data provided by Raj Mukkamala. Independent validation is encouraged before use in research.**

**New here?** Install once, click **Try demo**, and follow the five steps below. The demo uses synthetic data, so you can practice without access to the instrument.

![PDA Studio showing a synthetic sample overlaid with a standard, a shaded integration window, a spectrum and five peak results](docs/demo.png)

## Install and launch

1. Install [Python 3.11 or 3.12](https://www.python.org/downloads/) if needed.
2. On GitHub choose **Code → Download ZIP**. Extract the entire ZIP to a writable folder on your computer. Keep the launcher, Python files, and Demo folder together.
3. Follow the steps for your computer. First-time setup downloads dependencies into a local environment and launches the app. Leave the terminal window open while working.

### Mac

Open **Terminal** with Command + Space. Type `cd` followed by a space, drag the extracted folder into Terminal and press Return. Use the same folder each time.

**First installation** — run the following and enter **y** when prompted. Setup creates a private Python environment, checks startup and opens the app.

```bash
bash Setup_Mac.command
```

**Later launches** — from the same folder run

```bash
bash Start.command
```

**Already set up?** Keep your existing environment. After replacing the updated files, use the later launch command. You can skip setup unless the environment is missing or incomplete.

**Troubleshooting.** If Finder blocks a downloaded launcher, use the Terminal instructions above after verifying the download source. No changes to macOS security settings are required. The app automatically finds hidden Qt platform plugins on every launch. If setup reports a missing Cocoa library, check that the entire folder is available locally and rerun setup. Keep the project outside cloud-synced folders when possible.

### Windows

The setup script uses `py` to start Python. You only need to check this once.

1. Open **Command Prompt** from the Start menu. Type `py -3 --version` and press Enter.
2. If you see a version such as `Python 3.12.8`, close Command Prompt. If Windows says it cannot find `py`, install the [Python Install Manager](https://www.python.org/downloads/windows/) or enable **Python Launcher** in the classic Python installer. Open a new Command Prompt and repeat the check.
3. Double-click **Setup_Windows.bat** in the extracted folder. Follow the prompts to install the packages and open PDA Studio.
4. Next time, double-click **Start.bat**.

The GUI has been tested on macOS with Python 3.11. Windows setup is included and still needs testing on a Windows PC.

## Try your first analysis

1. Click **Try demo**. Select **Standard A** by clicking its name. Set **λ (nm)** to **254** and **Width** to **0**. Press Enter.
2. In **Inspect**, click the peak at **3.00 min**. The lower plot shows its spectrum. Drag across time to zoom. Double-click to reset.
3. Leave **Target** as **Peak 1**. Enter **2.75** in **Start** and **3.25** in **End**, then click **Measure**. The shaded area should be about **135.3 mAU·s**.
4. Click **Apply to all** and confirm. Select **All samples** to see every result. The blank should be flagged **Weak / absent**. Click any result to inspect its baseline.
5. Click **Export Excel**. Open **Summary** for peak areas, **Chromatograms** for time traces and **Raw spectra** for absorbance versus wavelength.

## How PDA Studio measures a peak

The top plot shows absorbance over time at the selected wavelength. **Height** tells you how far the peak rises above its baseline. **Area** also accounts for how long the signal lasts, so a broader peak can have more area than a narrow peak of the same height.

1. **Draw the baseline.** PDA Studio connects the recorded points nearest **Start** and **End** with a straight line. Choose points where the signal has returned to the local background on either side of the peak.
2. **Subtract the baseline.** At each time point, the app subtracts the line from the measured absorbance. The highest corrected value is the peak height in milli-absorbance units (mAU). Its time is the reported retention time (RT).
3. **Add up the area.** Between each pair of readings, the app multiplies their average corrected height by the elapsed time. It adds these small trapezoids across the window, converting minutes to seconds to report **mAU·s**. Signal below the line subtracts from the total. See [SciPy’s trapezoidal rule](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.trapezoid.html) and [the calculation in analysis_core.py](analysis_core.py).

For example, if two corrected readings are 4 and 6 mAU one second apart, that interval contributes **(4 + 6) ÷ 2 × 1 = 5 mAU·s**.

### What does Min mAU change?

**Min mAU** sets a review threshold for peak height. The default is **0.1 mAU** (0.0001 AU). It is a starting value, not a validated detection limit. Changing it leaves the area unchanged for the same trace and time window. Click **Measure** again to update the flag.

Try these settings on **Standard A** at 254 nm with **Width** set to 0.

| Start–End (min) | Min mAU | Height (mAU) | Area (mAU·s) | Review |
|---|---:|---:|---:|---|
| 2.75–3.25 | 0.1 | 15.0 | 135.3 | OK |
| 2.75–3.25 | 20 | 15.0 | 135.3 | Weak / absent |
| 2.90–3.10 | 0.1 | 11.3 | 77.5 | OK |

The last window places both endpoints partway up the peak. The higher baseline cuts off much of the area even though the result passes the review checks. **Check the shaded region before applying a window to the whole batch.**

A peak below the height threshold or with zero or negative area gets **Weak / absent**. The threshold also affects the **Multiple peaks** check. Only **OK** results enter the calibration fit or receive concentration estimates. If you tried the examples, restore **2.75–3.25 min** and **0.1 mAU**, then click **Measure** before continuing.

## Understanding Peak Integration

Explore how peak detection, baseline selection, minimum peak
height (Min mAU), and trapezoidal integration work using
an interactive demonstration with both symmetric and
irregular chromatographic peaks.

**[Launch Interactive Peak Explorer](https://rmukk.github.io/PDA-Studio/Peak_explorer.html)**

No installation required. Runs directly in your browser.

### Optional calibration check

Select each standard by name, enter the value in **Standard (µM)** and press Enter. Use **5** for A, **10** for B and **20** for C. Leave Unknown and Blank empty. Keep **Dilution ×** at **1**. Select **Calibration** in the lower plot and export Excel again. The synthetic unknown should read **12.0 µM** in **Summary**.

## Analyze your own samples

In Empower, export the full PDA spectrum channel for each injection, often labeled **2998 (200–800)nm**. Select ASCII file output, tab-delimited columns, **Export Time Column** and **Export Fields** with row labels. Include SampleName, Vial, Channel, Channel Id, Det. Units and Run Time. See [Waters’ export instructions](https://support.waters.com/KB_Inf/Empower_Breeze/WKB77571_How_to_export_3D_raw_data_from_Empower_to_a_Microsoft_Excel_spreadsheet).

Click **Open folder** or drag in one folder of exports. Review **View import issues** before measuring. Single-wavelength exports support chromatograms only. Choose a wavelength and retention window appropriate for your standard. The demo values are for practice.

| To do this | Use this control |
|---|---|
| Overlay injections | Click a sample name to select it. Check other rows to overlay them. |
| Change wavelength | Type a wavelength or click the spectrum. Width 0 selects the nearest recorded wavelength. |
| Suggest a baseline | Choose **Find peak**, click near the apex and inspect with **Peak zoom**. |
| Draw a baseline | Choose **Draw baseline** and click both ends. Drag either dot to adjust. |
| Measure another peak | Give it a new **Target** name. Reusing a name replaces its measurement. |
| Process the batch | **Apply to all** uses the same limits for every loaded injection, including unchecked rows. Make individual edits afterward. |
| Save a figure | **Save plot** exports PDF, PNG or SVG. |
| Resume or share work | **Save session** creates a JSON file. Keep it alongside the unchanged source files. Choose **Open session** to resume. |

**Review before reporting.** Check weak, overlapping and edge peaks manually. An OK flag does not identify a compound. Verify units and boundaries against known standards before comparing results with Empower. See [Reference.md](Reference.md) for calculation details.

## For contributors

In a Python 3.11 or 3.12 virtual environment, run the following from the repository root.

```bash
python -m pip install -r requirements.txt
python -m unittest
python studio.py
```

Keep experimental files outside the repository. Only the five synthetic files in Demo belong in version control. Check staged files before pushing, especially screenshots, session files and workbooks.
