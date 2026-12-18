# RX-AUDIT-001 | RADAR-X V1
Technical handover for Aria | 18 December 2026

## 1. Executive summary

Allow a controlled research prototype. Block clinical use. The standard DenseNet121 checkpoint scored 80.32% on the internal test and 43.43% on COVIDGR with all three outputs active. Only 122 of 426 external COVID-19 images received the COVID-19 label. The separate binary analysis changes the decision rule.

The ZIP supplies the reported results. Sections 2, 3 and 8 identify independent checks. Supplemental evidence comes from Desktop/RADAR-X under dataset/manifests/dataset_manifest.csv, dataset/scripts/03_split_and_preprocess.py, notebooks/RADAR-X-DenseNet121.ipynb and docs/{DATA_CONTRACTS,QUALITY_GATES}. The notebook has no saved outputs. Its code describes methods but cannot certify the exact training run.

## 2. Artifact inventory

Desktop/RADAR-X-V1.zip | 183759463 bytes | SHA-256 f4c9b9d36dd69eb8953385978148bea184ad4ef44c6234a7f99f4a836e98db5d

Checked paths and case collisions. Created a new directory and used exclusive writes. All 22 files passed ZIP CRC and byte comparison. Four directories excluded. No missing or visibly damaged expected file. Only the exported PTH has a supplied reference digest. The other hashes establish a local baseline. No independent signature.

~~~text
Relative path | bytes | SHA-256 | purpose
config/calibration_config.json | 290 | 6c6157a262891a2c52787ccd6ed0b981ea1633247bdd6ed5ec62e437e46ec5f0 | validation temperature and threshold
config/class_mapping.json | 431 | fd3d6c714e9c15cfd819934f308505c6453dbbea199daffc09b0180d22522558 | label order
config/model_config.json | 1048 | 2ba3b5b4482cf1346e770135ecdebe2ad381de3603afd88611b1f7a030148907 | architecture and training
config/preprocessing_config.json | 337 | aa41a63394435a9dd95fa51f0b6a2d18fb07f27726971420d16477c766ac03e5 | image transforms
models/best_stage_a.pth | 28436386 | b26e49db2640abf00d75dd96612c5354a6ec3bf80b116897735a651ed413e4b8 | stage A weights
models/best_val_densenet121.pth | 28442378 | fa62ab4dd7d43ba4e52a5382671ac18ef057f525e7d04fa2413043692ea45fea | selected weights
models/checkpoint_latest.pth | 84417606 | 2df442f161f3978e34d9444b49883eb33ddf61dcc4070e43695d6b1be35f4cb8 | resume state
models/radarx_densenet121.onnx | 975896 | be26d408142cf6af6b37b1d4bc1c356d90cb60ce77964774d1b9de49bc73291d | inference graph
models/radarx_densenet121.onnx.data | 28072448 | 85ed0279e85286ab9a35714f046b9fc544c1bc1ef9a11fed0dbb7033a697b22d | external weights
models/radarx_densenet121.pth | 28441936 | ba3ccfe53d2b027315ad7a3e91e56b7aa612fc8268ec289dcce16dadd5da25ee | export checkpoint
reports/MODEL_CARD.md | 1073 | 29736b93e4bb95d6be884d13728a74b0cff8ed3c4a72a0b35c1681904641033c | intended use
reports/evaluation_metrics.json | 2957 | 83548a711cb4a1f6ae83467eeaaf5cbc1af6ba13b2bc31722685adf42fb0711b | test metrics
reports/source_bias_report.json | 2812 | 282d20fa88e664f3293c43a834a8f5ce55a326e1940d7216145f4a2bb490ac9c | bias and sampling
reports/training_history.csv | 2013 | 67ab45e89377e33a22c4db0a65c873540bd424e9c77aaf623bed850cd11adf0b | epoch log
visualizations/calibration_reliability.png | 76863 | 08d0b3731a03a71b0f57a656e90649721404c4eefbbd9f78d8f7240e8998f0d6 | validation reliability
visualizations/eda_sample_grid.png | 794208 | ed4db7df0b6ea181e96b0e15de6c3dacfc3dd80325088cd1ad1df1a3479ba9f3 | training examples
visualizations/external_test_covidgr.png | 101345 | 0f706e3793aa34ed0aaa2efb070e2e1ad2d4aa9562a7d84fc8f2a9a8215d323a | external matrix and ROC
visualizations/gradcam_examples.png | 1505198 | 309af7930972abee16c49928ee075fc9fff8e7b93f40de0c4f7c5d9ee1294dbc | influence maps
visualizations/internal_test_cm_roc_pr.png | 158275 | 544433d7d57b4ed4e9af452c7270b8f41865973df175926994b02a7d1c21a20b | internal matrix and curves
visualizations/shortcut_and_bias_analysis.png | 98444 | 61f22c0a4e99c1be4a0f8f94c95edb63c45522d23ebedb1ff2a738d33f934ee8 | source and confidence
visualizations/source_class_distribution.png | 119234 | ab20d94ecc5fe8eacafe47db2085d67bbe90b59d4ffa9bfec6252c5f1378aa1d | source coupling
visualizations/training_curves.png | 146480 | 906b8a9403423f6ffc4b533d12177b056619b2de3f491060c51784632c78874f | learning curves
~~~

## 3. Model specifications

DenseNet121, ImageNet1K_V1 transfer per card. Four dense blocks, global spatial mean and linear classifier with weight [3,1024] and bias [3]. Each PTH has 727 model state entries and 6,956,931 parameters including 3,075 head parameters. Counts exclude running statistics and counters.

ONNX IR 10, default opset 18, producer pytorch 2.11.0+cu130. Float32 NCHW input named input [batch_size,3,224,224]. Float32 output logits [batch_size,3]. Only batch is symbolic. Graph contains 120 Conv, 121 Relu, 62 BatchNormalization, 58 Concat, three AveragePool and one each MaxPool, ReduceMean, Reshape and Gemm. Of 431 initializers, 428 reference radarx_densenet121.onnx.data. Keep it beside the graph.

rx_class_mapping_v1 follows RX-DATA-002 and ADR-010. Use 0 Normal, 1 COVID-19, 2 Other Pneumonia throughout. Exclude Indeterminate/Excluded. The config and checkpoint agree.

All four inner ZIP CRC checks passed. Inspected pickle opcodes and decoded metadata with allowlisted inert storage and tensor substitutes. No serialized project functions ran. Model tensors carry cuda:0 tags. The export includes architecture, class count, mapping, temperature, training config, PyTorch version, best global epoch 9 and macro F1 0.7496861011. Its SHA-256 matches config and card. All 727 named shapes and backing storage hashes match best_val, which records stage B, epoch 9 and the same F1. Stage A contains a bare state dictionary. Latest contains stage B epoch 9, optimizer moments, scheduler, history, best epoch 9 and best F1 0.7496861011. Its scheduler and history indicate B9, global 14. Best epoch 9 means global 9, B4. Use the export for inference.

## 4. Dataset specifications

Local manifest SHA-256 9fbea81953cb6e9835de53e408afddc23543e033d369a65f761792390daa1827. Counts below use canonical order.

| Split | Normal | COVID-19 | Other Pneumonia | Images | Patient groups |
|---|---:|---:|---:|---:|---:|
| Train |878|445|531|1854|1332|
| Validation |175|89|107|371|267|
| Internal test |177|89|105|371|267|
| External test |426|426|0|852|unknown|

The primary 2,596 rows contain 1,866 group keys and 2,596 distinct recorded image hashes. No key or recorded hash crosses primary splits. This cannot exclude patient aliases or near duplicates. COVIDGR-1.0 contains PA images from Granada, Spain, cropped to lungs with U-Net. All 852 patient IDs are missing. Distinct row keys cannot establish patient independence.

| Source across splits | Normal | COVID-19 | Other Pneumonia |
|---|---:|---:|---:|
|actualmed|0|58|0|
|cohen_ieee8023|0|278|187|
|figure1|0|33|2|
|midrc_ricord_1c|0|254|0|
|nih_cxr14|1000|0|554|
|nlm_montgomery|80|0|0|
|nlm_shenzhen|150|0|0|
|covidgr_1_0|426|426|0|

## 5. Training results

Experiment radarx_densenet121_rx_train_001. Seed 42, size 224, batch 32, four workers, mixed precision enabled, AdamW, weight decay 0.0001, standard sampling, unweighted cross-entropy. Resume enabled, offline random initialization disabled. Configuration alone cannot prove a resume occurred.

Notebook method. Train with random affine rotation up to 7 degrees, translation up to 5% per axis, scale 0.95 to 1.05, fill 0, brightness and contrast jitter 0.10 each. Stage A freezes backbone and its batch normalization for five head epochs at 0.001. Stage B unfreezes all parameters for up to 25 epochs at 0.0001 with cosine annealing to 0.000001. Latest scheduler T_max 25, last_epoch 9, step count 10. Logged rates are post-step in B.

~~~text
Global Stage LR TrainLoss TrainAcc ValLoss ValAcc ValMacroF1 Images/s
 1 A1 0.001 0.86658 0.60356 0.87788 0.59838 0.47482 76.12
 2 A2 0.001 0.70244 0.70982 0.75154 0.65229 0.59032 425.34
 3 A3 0.001 0.66361 0.72168 0.74106 0.66038 0.58241 419.93
 4 A4 0.001 0.65305 0.71359 0.77157 0.59030 0.56968 433.24
 5 A5 0.001 0.60779 0.74056 0.71416 0.65499 0.61377 422.52
 6 B1 9.960968e-05 0.64158 0.72492 0.63097 0.70889 0.67480 175.60
 7 B2 9.844487e-05 0.45437 0.80852 0.54925 0.74124 0.73433 192.44
 8 B3 9.652394e-05 0.35781 0.86354 0.59248 0.74933 0.74017 192.99
 9 B4 9.387718e-05 0.26581 0.89752 0.60551 0.76011 0.74969 190.04
10 B5 9.054634e-05 0.21203 0.91694 0.59953 0.73315 0.73080 189.05
11 B6 8.658395e-05 0.14383 0.95038 0.69032 0.74663 0.73245 189.45
12 B7 8.205249e-05 0.10713 0.96440 0.94053 0.74663 0.71439 186.94
13 B8 7.702343e-05 0.08259 0.97195 0.75943 0.76550 0.74185 189.06
14 B9 7.157607e-05 0.10572 0.95847 0.83485 0.73854 0.71949 191.31
~~~

A5 had the best A macro F1. B4 won on validation macro F1. Minimum validation loss occurred at B2 and highest validation accuracy at B8. Five subsequent epochs failed to beat B4 on F1. History ends at B9 as expected for patience 5. No stop log in the ZIP.

Source-aware comparison enabled for three epochs. Best validation macro F1 rose from 0.749686 to 0.769957 (+0.020271). The notebook copies the selected baseline, samples source/class strata with inverse frequency capped at 10 times the minimum weight, draws 1,854 samples with replacement per epoch and uses AdamW at 0.00005. It deletes the probe. Extra training and changed learning rate confound the sampling effect. No probe weights, epoch scores, matched control, repeats, test results or measured gradient skew. The export remains the standard model.

## 6. Evaluation results

Reported internal test results. Patient bootstrap used 267 groups and 1,000 resamples with percentile limits.

| Metric | Estimate | 95% interval |
|---|---:|---|
|Accuracy, 298/371|0.803235|0.763082 to 0.845763|
|Balanced accuracy|0.795701|0.748957 to 0.840104|
|Macro F1|0.799772|0.753115 to 0.842315|
|Weighted F1|0.804482|unavailable|
|Macro one-vs-rest ROC AUC|0.921410|unavailable|

Rows are true labels. Columns are predictions in canonical order.

|Internal class|Counts|Support|Precision|Sensitivity|Specificity|F1|ROC AUC|PR score|
|---|---|---:|---:|---:|---:|---:|---:|---:|
|Normal|150 1 26|177|0.837989|0.847458|0.850515|0.842697|0.919797|0.905538|
|COVID-19|2 76 11|89|0.915663|0.853933|0.975177|0.883721|0.986573|0.951664|
|Other Pneumonia|27 6 72|105|0.660550|0.685714|0.860902|0.672897|0.857859|0.692026|

The plot calls the PR score average precision. JSON calls it pr_auc_ovr. No class intervals supplied.

COVIDGR rows are Normal [248,59,119] and COVID-19 [91,122,213]. Exact accuracy 370/852 = 0.434272, down 36.90 percentage points. Class recalls are 0.582160 and 0.286385. Other Pneumonia draws 332/852 = 0.389671 of predictions with zero reference examples. Its sensitivity cannot be estimated.

Separate conditional score p1/max(p0+p1,1e-8) uses calibrated probabilities on all 852 images. At >=0.5 predict COVID-19. Accuracy and balanced accuracy 0.651408, ROC AUC 0.712237, sensitivity 0.504695, specificity 0.798122. Implied TN/FP/FN/TP 340/86/211/215. No external intervals. Do not compare this AUC directly with internal three-class macro AUC.

Temperature scaling minimizes validation negative log likelihood. Notebook uses log temperature initialized at T=1, bounds 0.05 to 20, LBFGS rate 0.05 and 100 maximum iterations. T=1.6397548913955688. Expected calibration error (ECE) uses 15 equal-width confidence bins. Brier is mean summed squared class error.

|Split|ECE raw|ECE scaled|Brier raw|Brier scaled|
|---|---:|---:|---:|---:|
|Validation|0.107382|0.037461|0.354553|0.333222|
|Internal|0.073150|0.041564|0.298129|0.291249|
|External three-output|0.292954|0.191350|unavailable|unavailable|

|Internal source|n|Accuracy|Mean calibrated confidence|Fraction below 0.60|
|---|---:|---:|---:|---:|
|actualmed|8|1|0.861943|0|
|cohen_ieee8023|66|0.636364|0.687640|0.303030|
|figure1|5|1|0.854264|0.200000|
|midrc_ricord_1c|36|0.972222|0.849447|0.055556|
|nih_cxr14|222|0.788288|0.760638|0.162162|
|nlm_montgomery|12|1|0.873617|0|
|nlm_shenzhen|22|0.954545|0.859189|0.136364|

|Projection|n|Accuracy|Mean confidence|
|---|---:|---:|---:|
|AP/Portable|156|0.820513|0.763580|
|Other/Unknown|22|0.954545|0.867319|
|PA|193|0.772021|0.762585|

|Internal perturbation on normalized tensors|Accuracy|Prediction flip rate|Mean confidence|
|---|---:|---:|---:|
|Zero outer 16 pixels|0.768194|0.153639|0.703705|
|Multiply by 0.85|0.803235|0.072776|0.783563|
|Multiply by 1.15|0.773585|0.132075|0.746787|

At confidence >=0.60, retain 309/371 (0.832884), correct 259/309 (0.838188). Flag 62. Fifty errors remain among accepted cases. One threshold cannot establish a risk-coverage curve.

## 7. Visual evidence findings

All eight PNG files decoded and were visually reviewed.

- calibration_reliability.png shows overconfidence near 0.65 to 0.97 before scaling. Scaling brings most upper bins closer to the diagonal. The lowest plotted bins still have zero observed accuracy. Bin counts are absent.
- eda_sample_grid.png shows four examples per class. All four Normal examples are NIH. Framing, black bands, exposure, text, side markers and lines differ across images.
- external_test_covidgr.png shows more COVID-19 cases assigned Other Pneumonia than COVID-19. The binary ROC lies above chance with AUC about 0.712.
- gradcam_examples.png shows four Cohen COVID-19 images. Row 1 predicts COVID-19 at 0.903. The map peaks centrally and below the viewer-right lung near the diaphragm. The A and date are away from the main peaks. Row 2 predicts COVID-19 at 0.642. Both upper edges, the corner near A and lower right are warm. Much of the lung field is cool. Row 3 predicts Other Pneumonia at 0.738. A broad upper central and viewer-left lung response overlaps visible line or device features. The lower B marker is cool. Row 4 predicts Other Pneumonia at 0.589 with a central response spanning heart and adjacent lungs. Border, text and equipment effects are plausible but unproved. These selected maps show influence only. They cannot establish lesion boundaries or pathology location.
- internal_test_cm_roc_pr.png shows 53 of 73 errors between Normal and Other Pneumonia. COVID-19 has the strongest ROC and PR curves. Other Pneumonia precision falls sharply at high recall.
- shortcut_and_bias_analysis.png shows Cohen lowest and three small sources at 100%. Confidence distributions for 298 correct and 73 incorrect cases overlap above 0.60.
- source_class_distribution.png shows no primary source with all three labels. NIH supplies most Normal and Other Pneumonia images and no COVID-19.
- training_curves.png shows a widening training and validation gap after the stage change. Validation loss spikes at epoch 12. Macro F1 peaks at epoch 9.

## 8. Independent verification results

Windows, i7-8665U at 1.90 GHz, eight logical processors, 15.82 GiB visible RAM, 3.61 to 4.07 GiB available. Python 3.12.10, NumPy 2.5.4, ONNX Runtime 1.31.1 CPUExecutionProvider only, four intra-op threads and one inter-op thread. Checked protobuf fields and all external byte ranges. Session creation succeeded. Standalone onnx checker and PyTorch unavailable. The exporter reports success, no error and maximum absolute difference 9.5367431640625e-7. Independent cross-runtime parity remains untested.

Two synthetic runs used NumPy default_rng(42), standard normal float32 [2,3,224,224], first row for batch 1. One warm-up then 20 timed calls per batch per run. Session loads took 481.15 and 472.77 ms. Times below are ms per batch without image handling.

|Run/batch|Min|Median|Mean|p95|Max|
|---|---:|---:|---:|---:|---:|
|1/1|43.91|45.94|46.07|47.32|48.33|
|1/2|90.18|92.54|93.26|97.36|101.91|
|2/1|44.78|46.13|46.05|47.36|47.73|
|2/2|88.12|91.57|91.70|93.82|94.76|

Outputs [1,3] and [2,3] were finite. First-row difference across warm-up batches was zero. Logits [-6.546249,5.660437,2.215636] and [-6.198168,5.317637,2.334656] gave calibrated probabilities [0.000521,0.890517,0.108962] and [0.000766,0.859806,0.139427]. Each sum was 1 at displayed precision. Synthetic tests establish execution only. CIM hardware lookup was denied. Registry and Windows APIs supplied hardware data. First memory query failed. Corrected process handle gave 151.37 MiB peak working set for run 2.

Independent replay used 1,594 local processed RGB images at 224 square, batches up to two, float32 normalization and float64 probability calculations. Load 395.38 ms. All logits finite. Maximum probability sum error 2.22e-16.

|Split|Accuracy|Macro F1 over three outputs|ECE raw/scaled|Brier raw/scaled|Below 0.60 raw/scaled|Retained accuracy raw/scaled|
|---|---:|---:|---|---|---|---|
|Validation|0.762803|0.752781|0.112142/0.041538|0.354379/0.333058|43/72|0.783537/0.809365|
|Internal|0.803235|0.799772|0.082543/0.040000|0.298126/0.291163|42/63|0.832827/0.837662|
|External|0.431925|0.348364|0.293238/0.193770|0.824043/0.746960|227/401|0.460800/0.512195|

Validation rows [148,2,25], [2,76,11], [38,10,59] give one more correct than reported. Internal matrix matches exactly but 63 versus 62 cases fell below threshold. External rows [247,59,120], [92,121,213] give 368 correct and 333 Other Pneumonia predictions. Conditional binary accuracy 0.650235 and positive-over-negative pair win fraction 0.712067 (strict comparison, no tie credit). External macro F1 assigns zero to the absent class. Scaled selection retains only 451/852 with 51.22% exact accuracy. No raw-image pipeline replay, bootstrap rerun or probe replication.

## 9. Backend integration contract

1. Use one persistent FastAPI CPU session with the ONNX pair and all four configs. Pin hashes, verify graph signature and run a startup test. Start with one worker and one active inference. This laptop supports local prediction. Reserve additional memory for decoding, runtime and queues. Peak process usage is no minimum specification. Measure full latency against the project target below 1,500 ms including explanation. Concurrency and Grad-CAM cost remain unknown.
2. Accept authorized, de-identified frontal chest radiographs. Validate PNG/JPEG signatures and decode. Limit files to 26,214,400 bytes, each dimension at least 224, maximum 40 million pixels. Reject corrupt, animated, unsupported or extreme inputs. Keep DICOM conditional on tested single-frame DX/CR monochrome decoding and supported transfer syntax.
3. Apply EXIF transpose then RGB conversion for raster images. For DICOM use float32 pixels times slope plus intercept (defaults 1 and 0). For MONOCHROME1 subtract each value from the rescaled maximum. Compute percentiles 0.5 and 99.5. Clip (x-low)/max(high-low,1e-6) to [0,1], multiply by 255, cast to uint8 grayscale and convert to RGB. Reject nonfinite or flat images.
4. Scale by 224/max(width,height). Use Python round on each scaled dimension with minimum 1. Resize with Pillow bilinear. Paste on black RGB 224 square at floor of half each remaining dimension. Save geometry. Divide by 255, subtract RGB means [0.485,0.456,0.406], divide by [0.229,0.224,0.225]. Use contiguous float32 NCHW. No augmentation or added lung crop. Require repeat tensor difference below 1e-6.
5. Compute raw softmax(logits) and calibrated softmax(logits/T) once per row using maximum subtraction. Validate shape, finite values and sum within 1e-6. Use calibrated argmax and maximum confidence. ABSTAIN below 0.60, otherwise ACCEPT. Never silently remove class 2.
6. POST /api/v1/inferences should return inference_id, scan_id, is_demo, model_identity (version, architecture, checkpoint and ONNX hashes, preprocessing_profile_id, calibration_applied, temperature), prediction (predicted_class, probabilities_raw and probabilities_calibrated keyed by canonical names, confidence, threshold, selective_decision, abstention_reason), uncertainty (entropy, normalized entropy and notice), explainability (method, target layer/class, protected overlay URI, validation status and limitations), execution_metadata (device, latency_ms, software_git_sha, UTC timestamp) and disclaimers. Mark unavailable OOD, dropout, mutual information and explanation fields null or unsupported. Show abstention prominently.
7. The graph exposes logits only. For Grad-CAM use a separate validated CPU PyTorch model in eval mode with gradients enabled. Safely load verified weights. Retain gradients after non-inplace ReLU on net.features output. Backpropagate the target logit through global average pooling and classifier. Spatially average gradients per channel, weight and sum activations, apply ReLU, min-max scale with epsilon 1e-8, convert to uint8 and bilinearly resize to 224. Remove padding and restore orientation and size. Test parity, randomization, stability and lung overlap before display.
8. Require access control, TLS, rate and memory limits, isolated decoding, generated IDs, metadata removal and burned-in identifier review. Keep images local, delete temporary data and exclude identifiers and pixels from logs. Return safe errors with request ID. Use 413 for size, 415 for format, 422 for invalid images, 429 for overload, 503 for unavailable or invalid model and 504 for timeout. Never fabricate predictions. Display ?Research and education only. No clinical diagnosis. Confidence can be wrong under dataset shift.?

## 10. Scientific limitations

Observed source-label coupling, border sensitivity, training divergence and poor external calibration limit generalization. Small perfect source scores offer weak evidence. External PA cropping, scanner differences, site markers, case mix and label definitions could contribute. The available comparisons cannot isolate a cause. Masking can remove anatomy. Grad-CAM cannot prove shortcut use. No verified subgroup safety, independent external patient grouping or clinical benefit.

## 11. Identified defects

- Notebook requests opset 17. The artifact uses 18. Use the graph value.
- Latest and best checkpoints use ambiguous epoch numbering. The notebook uses unrestricted checkpoint loading in the probe. Do not copy that loader.
- Replay differs on validation, external predictions, calibration and selection. Mixed precision during notebook evaluation, runtime differences or input revisions could explain this. Missing original per-image logits and version linkage prevent attribution.
- No complete raw-input parity fixtures, source probe checkpoint, external intervals, validated OOD detector, full risk-coverage analysis or Grad-CAM sanity results. Website schema examples are illustrative.

## 12. Recommended next actions

1. Freeze the paired files, configs, manifest, preprocessing source and runtime versions. Obtain original logits and compare per image with CPU PyTorch and ONNX on identical tensors.
2. Test raw uploads, mapping, abstention, malformed inputs, privacy controls, resource limits and full latency. Keep unverified features disabled.
3. In a separate approved study, compare matched standard and balanced runs across seeds. Evaluate unseen sites with patient IDs, all three classes, crop controls, subgroup intervals, calibration and risk-coverage. Keep test data separate from tuning.

## 13. Final quality-gate status

- TASK STATUS ? Audit complete with exceptions. No retraining, installation, upload, backend implementation or website changes.
- VERIFIED ARTIFACTS ? 22/22 extracted and checked, eight figures reviewed, four checkpoints inspected, CPU batches 1 and 2 passed.
- FAILED CHECKS ? Exact metric replay and notebook-to-graph opset agreement.
- UNRESOLVED ISSUES ? PyTorch parity, replay differences, external validity, probe reproducibility, explanation validation and end-to-end performance.
- INTEGRATION READINESS ? Conditional for a restricted educational and research prototype. Release gates remain open.
- CLINICAL READINESS ? Rejected. Do not use for diagnosis, triage or treatment.
