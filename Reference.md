# PDA Studio

Desktop analysis for Waters Empower ASCII .arw exports. The viewer works offline. It reads originals and saves results separately. No instrument connection or Empower installation is needed.

See [README.md](README.md) for installation and the synthetic demo.

## First analysis

1. Open folder or drag one folder or a selection of .arw files into the window. Wait for import. Review exclusions under View import issues. An excluded file never enters a fit or peak table. Compare damaged exports with the originals before copying them again.
2. Select a sample. Check additional rows to overlay. Set wavelength in nm. Width 0 selects the closest recorded wavelength. A positive width averages measured channels within the centered band, with nearest-channel fallback. The adjacent label reports the actual channel or range.
3. Inspect mode — click for a spectrum, drag across time to zoom, scroll to zoom around a point, double-click to reset. Click the spectrum to change wavelength. PDA map gives a downsampled overview with percentile clipping and approximately uniform axes. Click to move both cursors. Numerical measurements use recorded times and wavelengths.
4. Give the peak a unique Target name. Find peak suggests boundaries around the most prominent apex within 0.075 min of a click. Inspect them with Peak zoom. Draw baseline uses two clicks. Drag either active endpoint to revise it. Alternatively type Start and End in minutes and press Measure. Reusing the name replaces that result. Undo restores previous peak measurements only.
5. Apply to all copies the same time limits across loaded injections. It replaces measurements for that name where applicable. Click results to review or adjust individual samples. All samples changes the results table only. Weak or absent, near-edge and multiple-peak flags are screening aids. OK does not confirm identity or detection. Min mAU is a user-defined height threshold, not a validated detection limit.
6. Spectrum shows the nearest scan. Correct subtracts an interpolated spectrum between baseline endpoints when the cursor is inside an active peak. Workbook spectra are always raw.
7. Optional calibration — enter known injected standard concentrations in µM and leave unknowns empty. Use a distinct target per analyte and method. The calibration uses OK results for the same target, requested wavelength and width. It uses unweighted linear regression with an intercept and at least two distinct levels. Verify all standards used the same actual detector band and acquisition method. Unknown concentrations appear in Excel only for OK peaks within the calibration range, multiplied by the unknown's dilution factor. Do not treat two levels as validation.
8. Export Excel gives all results, raw spectra at cursor and apexes, current-wavelength chromatograms, metadata, import errors and fit coefficients. Save plot exports the visible figure. Save session stores measurements and source references in JSON. Keep source files with their original filenames. Reopen via Open session and locate the folder if moved. SHA-256 checks prevent reuse of results on changed files. Only open trusted session files.

## Measurement conventions

The program uses a straight line between the nearest sampled endpoints, signed trapezoidal area in mAU·s, and maximum corrected height and time inside the window. Negative residuals contribute to the integral. Weak traces can have a nominal maximum and area even without a detectable peak. The software does not reproduce Empower's proprietary integration or units. Compare with matched standards and manually reviewed limits before quantitative use.

Supported input includes the tested tab-delimited Empower layout with two metadata lines, Wavelength and Time headings and AU or mAU data. Fixed-wavelength two-column numeric files with a recognizable nm channel are also supported. Digitally valid rows can still contain scientific artifacts. Each full run uses about 38 MB of resident matrix memory plus temporary import space. Split large projects into batches if necessary.
