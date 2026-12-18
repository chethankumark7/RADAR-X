# RADAR-X • Product handover

RX-PRODUCT-001 | Local research workstation | Verified V1

## Start

Open PowerShell. Run the following commands.

    Set-Location 'C:\Users\User\Desktop\RADAR-X\product'
    .\start.cmd

Wait for Uvicorn to finish startup. Open http://127.0.0.1:8742/ . Use http://127.0.0.1:8742/api/health to check the release. If the server is already running, open the address directly. On a new installation, run setup.cmd first.

## Demonstrate

Select Explore demonstration. Inspect the original film. Select Grad-CAM and Compare. Read the calibrated scores. Open Spatial Lab. Separate the evidence planes. Change the material. Select Simulation for manual patterns. Open Research to explain domain shift. Open Report Studio to export the verified analysis. Clear the tab history.

## Locate the implementation

- engine.py and server.py contain the registry, CPU inference, Grad-CAM, verification, research access and PDF export.
- public/ contains the browser application and local assets. anatomy.js and spatial.js implement the schematic atlas and Hologram Stack.
- V1.json pins the release. README.md contains model replacement instructions. The genuine FINAL package is pending.
- ARCHITECTURE.md describes data boundaries. ATTRIBUTION.md identifies assets. TESTS.md records measurements and remaining checks. screens/ contains desktop and mobile previews.

Use de-identified research images only. The service cannot verify anatomy or clinical suitability. Do not present Grad-CAM as localization. Do not use the schematic atlas for patient measurements. The service has no clinical deployment approval. Keep it on loopback.
