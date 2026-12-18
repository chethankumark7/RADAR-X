# RADAR-X • Spatial Medical Intelligence

Use this workstation for local research and education only. Do not use the output to diagnose disease or select treatment.

## Start on Windows

Open PowerShell. Run these commands from the project computer.

    Set-Location 'C:\Users\User\Desktop\RADAR-X\product'
    .\start.cmd

Wait for the startup message. Open http://127.0.0.1:8742/ in a current browser. Press Ctrl+C in the server window to stop the application. If the server is already active, open the address directly. Do not run a second instance.

On a new computer, install Python 3.12 x64. Preserve the sibling artifacts directory. Run setup.cmd before start.cmd. Setup needs internet access. The application uses local files at runtime. No Node process or API key is necessary.

## Use the workstation

1. Select **Explore demonstration** to run V1 on the included CC0 film. The file has no assigned reference label in this application.
2. For a different film, select **Scan Studio**. Check for identifiers in the image before you open it. Select an opaque 8-bit JPEG or PNG. Use a frontal chest radiograph. The software cannot verify projection or body part.
3. Inspect the original. Drag to pan. Use the wheel or the + and - keys to zoom. Select Fit to restore the viewing area. Select Reset to remove display adjustments. Do not use a DICOM file.
4. Select **Analyze image**. Alternatively, select **Present sequence** before analysis. Select Skip to leave the guided sequence. Inference continues.
5. Read all three scores. If ABSTAIN appears, the top score is below the active threshold. Select Compare for the original and Grad-CAM views. The map shows influence on the selected score. It has no validated lesion boundaries.
6. Select **Spatial Lab**. Use the mouse or arrow keys to rotate. Adjust separation. Select a layer in the focus list. Use the Spatial lens over the hologram to remove the illuminated surface locally. Select Simulation to try S00 through S09. The selected pattern does not change the report.
7. Select **Research** to inspect stored evaluation evidence. Select a figure for a full-size view. Use **Copilot** for local rule-based explanations.
8. Use **Report Studio** to check the result before export. PDF contains fitted image copies. JSON contains scores, input preview, attention and model identity. Protect exported files and spatial screenshots.
9. Use **Case Library** to compare, reopen or delete cases. The tab holds up to six analyses in memory. Reload the tab to discard the session. Deletion cannot remove downloaded files or erase operating system memory securely.

## Release procedure

Keep V1 available. Do not overwrite its files. Use a trusted release channel to obtain the FINAL package and an independent SHA-256 inventory. Never certify a candidate by hashing an unknown directory.

1. Put the candidate in ../artifacts/RADAR-X-FINAL. Keep the directory read-only during use.
2. Verify the release origin, head configuration, label order, normalization, preprocessing profile and calibration method. Review the inputs and outputs on an independent reference set.
3. Install product/FINAL.json. Use the V1.json format. Each key is a relative path. Each value is an approved lowercase SHA-256 digest. Include all four configs, the canonical PTH and ONNX files, referenced external data and approved report assets. Do not include executable files.
4. Restart with V1. Open System. Select Verify & activate for FINAL. Check the active release and parity measurement. If verification fails, do not use the candidate. The previous model stays active. Select V1 to switch back.
5. To request a verified FINAL on startup, set $env:RX_MODEL='FINAL' before start.cmd. An invalid startup selection disables inference. Set $env:RX_MODEL='V1' to recover.

The loader accepts the V1 file contract. It supports classifier.weight or classifier.1.weight with a Dropout and Linear head. Dropout is inactive in evaluation. Different architectures, paths, preprocessing algorithms or incompatible schemas need a reviewed adapter. The parity probe cannot establish model validity.

## Verification

Run tests on a separate local session. Do not interrupt another user's analysis. test_api.py activates V1.

    .\env\Scripts\python.exe test_api.py
    .\env\Scripts\python.exe test_switch.py
    npm.cmd ci
    node browser.cjs
    node performance.cjs

The browser tests use the locally installed Playwright Chromium headless shell build 1228. Adjust its path if the test machine uses another build. The screenshot suite uses the demonstration film only. See TESTS.md, ARCHITECTURE.md and ATTRIBUTION.md.
