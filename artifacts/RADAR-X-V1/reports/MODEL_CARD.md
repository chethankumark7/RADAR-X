# RADAR-X DenseNet121 Model Card

- **Experiment:** `radarx_densenet121_rx_train_001`
- **Architecture:** DenseNet121 (`ImageNet1K_V1` transfer learning)
- **Classes:** `0: Normal`, `1: COVID-19`, `2: Other Pneumonia`
- **Training/Val/Internal Test:** `1,854 / 371 / 371` patient-grouped images (`0` overlap)
- **External Cohort (`COVIDGR-1.0`):** `852` PA U-Net lung-cropped images (`Normal` and `COVID-19` only)
- **Checkpoint SHA-256:** `ba3ccfe53d2b027315ad7a3e91e56b7aa612fc8268ec289dcce16dadd5da25ee`
- **Best Validation Macro F1:** `0.7497` (epoch `9`)
- **Internal Test Macro F1:** `0.7998` (95% patient-group CI `[0.7531153112408883, 0.8423149523143484]`)
- **Temperature Scaling:** `T = 1.6398` (Internal Test ECE `0.0731` -> `0.0416`)
- **External COVIDGR 2-Class AUC:** `0.7122` | Other Pneumonia Drift: `332/852`

## Intended Use & Limitations
Research and educational demonstrator only; not validated for clinical diagnosis. Susceptible to residual multi-source domain shift; Grad-CAM maps indicate input influence rather than ground-truth lesion boundaries.
