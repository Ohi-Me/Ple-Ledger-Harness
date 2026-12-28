Please find the lateral design package for Building A2 at the Northern Divide Data Campus enclosed in the following archive:

**/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip**

### Deliverables
*   **`lateral_schedule.xlsx`**: Comprehensive design schedule containing nine worksheets: `DeckZones` (stiffness and capacity), `ChordSchedule` (member selection and cost), `Piers` (panel geometry and stiffness), `ShearWalls` (line loads and reactions), `Diaphragm` (unit shears at specified stations), `Chords` (member forces), `Drift` (global axis deflections), `Convergence` (mesh refinement verification), and `Cost` (total package installation cost).
*   **`diaphragm_plan.dxf`**: Plan view of the diaphragm layout on the building grid (feet), reflecting as-built geometry.
*   **`constraint_register.xlsx`**: A compliance matrix (Sheet: `Register`) mapping all design requirements to their governing documents and clauses.
*   **`calculations.pdf`**: The structural calculation package detailing the analysis procedure, load combinations, and member verifications.
*   **`design_basis.md`**: The design basis narrative, including tabulated wind loading parameters and material properties.

### Key Design Parameters & Results
The analysis was performed using the following governing parameters:
*   **Design Wind Speed ($V$):** 115 mph
*   **Topographic Factor ($K_{zt}$):** 1.19
*   **Wind Directionality Factor ($K_d$):** 0.85
*   **Load Combination:** 0.6W (ASD)
*   **Concrete Compressive Strength ($f'_c$):** 5,000 psi
*   **Modulus of Elasticity ($E_c$):** 4,030 ksi

Specific unit shears, chord forces, wall reactions, and deflections are recorded by scenario in the `lateral_schedule.xlsx` file.

### Findings & Resolutions
*   **Geometry Discrepancy:** A conflict was identified between the 2024 architectural drawings and the 2026 as-built data.
    *   **Resolution:** In accordance with the project's requirement for as-built accuracy, the 2026 Federated Model and the Roof Line Scan (SR-2026-118) were used as the governing geometry for the diaphragm and shear wall layout.
*   **As-Built Parapet:** The roof line scan confirmed the existence of a cantilevered parapet above the roof deck, which was incorporated into the wind load distribution.

### Governing Documents
*   **Structural Design Criteria:** `EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2.pdf`
*   **Wind Study:** `WT-2026-07_Boundary_Layer_Wind_Study.pdf`
*   **Owner's Basis of Design:** `OBD-NDDC-A2_Owners_Basis_of_Design_extract.docx`
*   **As-Built Data:** `NDDC-A2_Federated_Model_2026.ifc` and `SR-2026-118_Roof_Line_Scan_Report.pdf`

### Hard Requirements & Compliance Limits
The design was verified against the following limits:
*   **Diaphragm Deflection:** $\le 0.55$ in (Source: `OBD-NDDC-A2`)
*   **Pier Drift:** $\le h/400$ (Source: `EOR-NDDC-A2-S01`)
*   **Concrete Strength:** $f'_c = 5,000$ psi (Source: `EOR-NDDC-A2-S01`)

### Open Points & Recommended Actions
*   **Connection Verification:** While deck-to-panel connection stiffness was assumed based on available catalogues, it is recommended that the Engineer of Record verify the specific embed capacity once the vendor submittals for the Kestrel Ridge connections are received.