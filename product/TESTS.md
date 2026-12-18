# Verification and performance • RX-PRODUCT-001

## Test scope

The tests used the local Windows workstation and the CC0 film. They check execution. They do not validate diagnostic accuracy.

| Check | Result |
|---|---|
| Windows start.cmd, loopback server, V1 startup and health | Passed after startup probe |
| PNG and grayscale JPEG, corrupt or unsupported bytes, flat, undersized and transparent images | Passed. JPEG initially failed because a single-frame file omitted n_frames. The corrected decoder passed the raster test. |
| Local request header and cross-origin rejection | Passed with small requests. An earlier large cross-origin request ended in a connection reset before the client read the rejection. |
| 2412 × 1956 original and 224 × 224 model view | Original dimensions verified in Chromium. Model content box [0,21,224,203]. |
| Raw versus temperature-scaled scores | Recomputed from raw probabilities. Sum and agreement error below 1e-6. |
| ONNX versus PyTorch | Maximum absolute logit difference 0.0000055433 on the sample. CPU only. |
| Grad-CAM | Repeatable PNG on three runs. Random classifier weight perturbation changed the normalized map. No reference masks for lung-overlap validation. |
| Activation and fallback | Real V1 reactivation passed. Missing FINAL rejected. Isolated Dropout + Linear fixture passed. Modified configuration rejected without replacing the active fixture. |
| Browser workflow | Upload, presentation, original and overlay comparison, full screen, reset, inversion, research figures, assistant, report, reopen, delete and clear exercised. |
| Spatial | All ten material and mask selections exercised in pairs. Ten different rendered outputs recorded. The test did not exhaust all 100 combinations. Rotation, lens, reset, zoom, stack, evidence toggles and snapshot download exercised. Material switches reuse mesh buffers by construction. |
| Exports | PDF signature and browser download verified. JSON and PNG downloads recorded. No independent print-quality audit. |
| Responsive layout | Headless Chromium at 1400 × 860 and 390 × 844. No horizontal body overflow on tested pages. Horizontal mobile navigation and vertical scrolling are intentional. |
| Accessibility | Keyboard controls, labels, visible focus and reduced motion implemented. No screen reader or complete WCAG audit. |

## Timing

The final three sequential HTTP calls on V1 used the same 4 MB film. The median for preparation and ONNX was 202.9 ms. The median through Grad-CAM was 519.7 ms. The median HTTP call was 2311 ms including upload, decoding, PDF generation and response. The previous optimized batch measured 1819 ms median end to end. The initial median was 4634 ms. The full request misses the 1500 ms project goal. Server timings exclude browser rendering. Inspect api-final.txt and api-test.txt.

The portal used ANGLE Direct3D 11 on Intel UHD Graphics 620 at 1366 × 768. Five samples were 59, 59, 58, 59 and 59 FPS. The canvas backing width was 608 px. The 1400 × 860 GPU workflow sampled 59 FPS. Adaptive SwiftShader rendering sampled 27 FPS after optimization. These readings count render-loop submissions. They do not guarantee presentation timing, sustained performance or performance on every material. See hardware.txt, browser-test.txt and gpu-browser.txt.

## Open checks

The actual FINAL release is absent. No external clinical validation, independent localization validation, DICOM testing, new cohort evaluation, long-running load test, or security audit was performed. Test actual FINAL before submission. Review real training and validation provenance before release. The deployment is local and single-user.
