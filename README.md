# PDA Studio

Explore HPLC chromatograms, inspect UV–Vis spectra, integrate peaks across a batch, and export results to Excel. PDA Studio reads Waters Empower ASCII `.arw` exports on your computer. Once installed, it works offline and leaves the original files unchanged.

**AI Disclosure Note: PDA Studio was vibe coded using OpenAI’s GPT-6.3 Astra, with scientific direction and experimental data provided by Raj Mukkamala. Independent validation is encouraged before use in research.**

**New here?** Install once, click **Try demo**, and follow the five steps below. The demo uses synthetic data, so you can practice without access to the instrument.

![PDA Studio showing a synthetic sample overlaid with a standard, a shaded integration window, a spectrum and five peak results](docs/demo.png)

## Install and launch

1. Install [Python 3.11 or 3.12](https://www.python.org/downloads/) if needed. On Windows, include the Python launcher (`py`).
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

Double-click **Setup_Windows.bat** and follow the prompts. For later launches, double-click **Start.bat**.

**Windows cannot find py?** Install the Python launcher, reopen the folder and run setup again. If using a managed computer, ask your IT administrator about software restrictions.

The GUI has been tested on macOS with Python 3.11. Windows setup is included and still needs testing on a Windows PC.

## Try your first analysis

1. Click **Try demo**. Select **Standard A** by clicking its name. Set **λ (nm)** to **254** and **Width** to **0**. Press Enter.
2. In **Inspect**, click the peak at **3.00 min**. The lower plot shows its spectrum. Drag across time to zoom. Double-click to reset.
3. Leave **Target** as **Peak 1**. Enter **2.75** in **Start** and **3.25** in **End**, then click **Measure**. The shaded area should be about **135.3 mAU·s**.
4. Click **Apply to all** and confirm. Select **All samples** to see every result. The blank should be flagged **Weak / absent**. Click any result to inspect its baseline.
5. Click **Export Excel**. Open **Summary** for peak areas, **Chromatograms** for time traces and **Raw spectra** for absorbance versus wavelength.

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

**Review before reporting.** Check weak, overlapping and edge peaks manually. An OK flag does not identify a compound. Areas use signed trapezoidal integration against a straight baseline in mAU·s. Verify units and boundaries against known standards before comparing results with Empower. See [Reference.md](Reference.md) for calculation details.

## For contributors

In a Python 3.11 or 3.12 virtual environment, run the following from the repository root.

```bash
python -m pip install -r requirements.txt
python -m unittest
python studio.py
```

Keep experimental files outside the repository. Only the five synthetic files in Demo belong in version control. Check staged files before pushing, especially screenshots, session files and workbooks.
