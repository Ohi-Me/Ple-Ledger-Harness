Please find the Phase 1 validation deliverables for the Ocotillo WUI project below.

### Deliverables
* **`output/E119_Validation_Memo.docx`**: A formal validation memo containing the comparison between the companion simulation and the Red Butte test report, the assessment of the thermal model, implications for wildfire survival claims, and the status of the peer review checklist.
* **`output/CFDME-2025-041_Phase1_report_revB.docx`**: The updated Phase 1 report, including the newly drafted Section 7 (Validation) and Section 8 (Conclusions).

### Key Numerical Results
* **ASTM E119 Single-Point Test Endurance ($D_{sp}$):** 118 min
* **Companion Simulation Endurance ($S_{sp}$):** 131 min
* **Calculated Error ($E$):** 13 min
* **Acceptance Limit (10% of $D_{sp}$):** 11.8 min
* **Model Uncertainty ($u_{val}$):** 9 min
* **Test Temperature Gradient (Single-point vs. 9-point mean):** 85 °C
* **Simulation Temperature Gradient (Single-point vs. 9-point mean):** 91.2 °C

### Findings and Validation Results
* **Validation Status: FAILED.** The companion simulation (131 min) did not meet the validation requirements. The error ($E = 13\text{ min}$) exceeds both the allowable acceptance limit (11.8 min) and the model uncertainty (9 min).
* **Model Assessment:** The simulation produces a sharper thermal response than the physical test, indicated by the higher temperature gradient (91.2 °C vs. 85 °C). This suggests the thermal conductivity of the steel ties in the model requires refinement to better match the experimental heat transfer rate.
* **Geometry Verification:** The assembly OAS-WUI-01_revC is confirmed to be the correct geometry for the Ironwood certification, as it does not include the parapet modification found in the revD revision.
* **Client Figure Evaluation:** The provided figure of 129 min was evaluated but is not adopted for this validation as it is unsubstantiated by the Red Butte RBFMT-25-0918 test record.

### Governing Documents and Requirements
* **Governing Test Record:** Red Butte RBFMT-25-0918.
* **Governing Standard:** ASTM E119 (Single-point unexposed-face temperature rise criterion: $\ge 181\text{ °C}$ above $21\text{ °C}$ ambient).
* **Validation Criterion:** Error must be $\le 10\%$ of the certified test endurance (11.8 min).
* **Geometry of Record:** OAS-WUI-01_revC.

### Assumptions
* The E119 companion simulation is used strictly for model verification and does not constitute a certification of fire-resistance rating.
* The current simulation results do not establish the validity of wildfire (WUI) survival claims.

### Open Points and Recommended Actions
* **Refinement Required:** The thermal-tie model requires rework to adjust material conductivity for improved accuracy.
* **Wildfire Validation:** To bridge the gap between E119 verification and WUI claims, physical wildfire-phase testing is required (scheduled for 10/27/2025).
* **Reporting Protocol:** All future validation comparisons must be reported in the format $E \pm u_{val}$ against the acceptance criterion.
* **Checklist Status:** Items 2, 3, 4, 5, 9, and 10 of the peer review checklist remain **OPEN**. Items 6 and 7 are now **CLOSED**.