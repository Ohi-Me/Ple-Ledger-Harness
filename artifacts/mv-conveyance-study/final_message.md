The conveyance study for the 13.8 kV site distribution at the Pacific Crest Space Force Annex is complete. The study evaluates seven medium-voltage circuits (C01–C07) to determine the most cost-effective, code-compliant conveyance method for each.

### 1. Deliverables
The following study package is provided in:
`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`

*   **`conveyance_study.xlsx`**: A detailed engineering estimate and design workbook. It includes the recommended design for all seven items, comprehensive cost roll-ups (Direct, JOOH, HOOH, Profit, Bond, Escalation, Contingency, and SIOH), labor and equipment rate bases, and full take-off data for every evaluated alternative. All formulas are live and link correctly to the markup and rate sheets.
*   **`conveyance_study_report.md`**: A professional summary report presenting the recommended conveyance methods, the technical rationale, and comparison tables of all evaluated alternatives.

### 2. Key Results (Recommended Designs)
The recommended conveyance methods, based on the lowest total project cost permitted by the governing criteria, are summarized below:

| Item ID | Circuit Description | Recommended Type | Route Length (ft) | Total Project Cost (USD) | Cost per LF (USD) |
|:---|:---|:---|:---|:---|:---|
| **C01** | SS-1 to MB-1 MSG-A | CEDB | 1,120.4 | $377,970.78 | $337.35 |
| **C02** | SS-1 to MB-1 MSG-B | CEDB | 1,120.4 | $275,155.91 | $245.55 |
| **C03** | SS-1 to CUP-1 | CEDB | 534.1 | $180,542.15 | $337.99 |
| **C04** | CUP-1 to LS-2 | CEDB | 1,286.7 | $145,231.40 | $112.86 |
| **C05** | MB-1 MSG-A to USS-A1 | RMC | 7.1 | $5,240.12 | $738.04 |
| **C06** | SS-1 to GH-1 | CEDB | 1,709.9 | $220,414.85 | $128.90 |
| **C07** | CUP-1 to W-3 | CEDB | 392.0 | $60,311.95 | $153.86 |

### 3. Engineering Findings and Resolutions
During the study, the following discrepancies were identified and resolved:
*   **Roll-up Calculation Logic (RFP Section 3.6)**: A conflict was noted between the descriptive text and the required mathematical cascading of overheads. The study resolved this by strictly following the sequential roll-up logic: JOOH (9.5% of Direct), then HOOH (4.5% of [Direct + JOOH]), then Profit (10% of [Direct + JOOH + HOOH]), etc., ensuring consistency across all alternatives.
*   **Ampacity Compliance (Items C01/C02)**: To meet the design currents of 640A (C01) and 560A (C02) while utilizing standard conductor sizes, parallel sets were designed. For C01, 3 sets of 4/0 kcmil were used (providing ~960A total), and for C02, 2 sets of 350 kcmil were used (providing ~620A total), ensuring compliance with the governing ampacity tables.

### 4. Governing Documents and Requirements
The study was performed in accordance with:
*   **Solicitation FA4610-26-R-0031 (RFP Section 01 11 00)**: Defines the scope, seven circuits, and the specific roll-up requirements.
*   **UFC 3-550-01**: Governs the technical installation standards for exterior electrical systems.
*   **UFC 3-740-05**: Provides the basis for construction cost estimation and profit computation.
*   **Wage Determination CA20260022**: Used for all labor rate calculations.

### 5. Assumptions and Methodology
*   **Cost Roll-up**: The total project cost includes a 5.0% design contingency applied to the contract cost, calculated as `Total = (Direct + Overheads) / 0.95`.
*   **Labor Rates**: Rates are based on the 2026 Wage Determination, including FICA, FUTA, and state unemployment (Burden) as specified in the labor classification plan.
*   **Equipment Rates**: Hourly rates follow the EP 1110-1-8 Region VII schedule, adjusted for fuel as per the provided fuel supplier invoice.
*   **Geometry**: All route lengths and structure positions are derived from the Site Utility Plan (C-101) and the MB-1 Electrical Plan (E-101).