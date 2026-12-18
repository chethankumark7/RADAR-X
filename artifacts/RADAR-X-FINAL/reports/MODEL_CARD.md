# RADAR-X Final Model Card (`RX-FINAL-001`)

- **Selected Candidate:** `Candidate_A_V1_Adaptation`
- **Architecture:** DenseNet121 (`Dropout(0.3) + Linear(1024, 3)`)
- **POLCOVID Included:** `True`
- **Validation Macro F1:** `0.6543` (T=`1.1765`, ECE `0.0216`)
- **Internal Test (`n=371`):** Accuracy `0.7951`, Macro F1 `0.7904`, ROC-AUC `0.9269`, ECE `0.0728`
- **External COVIDGR (`n=852`):** 3-Class Acc `0.37089201877934275`, Conditional 2-Class Acc `0.6654929577464789`

Research & educational demonstrator only; not cleared for clinical diagnosis.
