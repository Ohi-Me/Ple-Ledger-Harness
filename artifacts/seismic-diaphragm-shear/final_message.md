**Building B — Seismic Diaphragm and Shear Wall Design Handover**

This package provides the complete delegated design for the lateral load path of Building B at the Continental Divide Data Center. The design optimizes for cost while ensuring full compliance with the as-built conditions and seismic requirements for a Risk Category III structure.

### 1. Deliverables
*   **`output/design_record.json`**: Machine-readable design parameters, including the selected Intermediate Precast Concrete Shear Wall system, diaphragm method, and finalized material quantities.
*   **`output/diaphragm_plan.dxf`**: Plan drawings for E-W and N-S loading. Includes diaphragm shear distribution (plf), applied shear wall loads (kips), chord/collector/drag strut runs (axial forces), deck attachment zones, and the project grid.
*   **`output/seismic_calculations.xlsx`**: Complete calculation package. Covers effective seismic weights (including construction and future phases), base shear ($C_s$), vertical distribution, diaphragm forces, asymmetric wall force distribution, chord forces, and parapet anchorage.
*   **`output/constraint_register.xlsx`**: A detailed ledger of all governing requirements, their sources, and the design items they bind.
*   **`output/design_basis.md`**: The design narrative, detailing system selection, conflict resolutions, and the economic basis of the design.

### 2. Key Numerical Results
*   **Seismic Response Coefficient ($C_s$)**: 0.1375
*   **Max Diaphragm Unit Shear ($w_{px}$)**: 2655.55 plf (Case S05, X-direction)
*   **Max Applied Wall Load ($F_x$)**: 239.0 kips (Case S05, X-direction)
*   **Max Chord Axial Force**: 238.0 kips
*   **Total Wall Weight (As-built)**: 2140.6 kips
*   **Total Base Mass (Phase 1)**: 3249.0 kips
*   **Estimated Installed Cost**: \$377,834

### 3. Findings, Conflicts, and Resolutions
*   **As-Built Geometry (Source: RFI-041)**: The as-built openings (D-3: 15.5', L-2: 16.0', EY-1: 44.0') differ from the original design. 
    *   *Resolution*: The lateral design incorporates these actual dimensions to calculate corrected pier lengths. 
    *   *Consequence*: This results in an asymmetric distribution of seismic shear to the wall lines (e.g., the West wall carries less shear than the East wall) and a reduction in total seismic weight.
*   **Construction Stage Loading (Source: ERC-07)**: Conflict between standard seismic weight and construction-phase requirements.
    *   *Resolution*: Applied the 0.5 multiplier to the seismic weight for all construction-phase load cases as mandated by the Erection Engineering Criteria.
*   **Diaphragm Capacity (Source: BDS-2026)**: The maximum diaphragm shear (2655.55 plf) exceeds the capacity of standard P5 fastening patterns.
    *   *Resolution*: Specified a "P5-extended" pattern (15 fasteners per 36") to provide a design capacity of 3058 plf.
*   **Cost Optimization**: The initial design used higher-capacity members (C4 chords).
    *   *Resolution*: Performed a capacity-to-demand check and downsized chords to C2 (L6x4x1/2), meeting all requirements while reducing costs.

### 4. Governing Documents and Hard Requirements
The design is governed by the **2024 IBC** and **ASCE 7-22** (via **SDC-02**).

| Requirement | Governing Source | Limit / Value | Design Value |
| :--- | :--- | :--- | :--- |
| **Seismic Design Category** | SDC-02 | Risk Cat III / SDC D | Met |
| **Wall System R-Value** | SDC-02 | $R=4$ (Intermediate) | $R=4$ |
| **Design Format** | SDC-02 | LRFD | LRFD |
| **Diaphragm Method** | DAP-2 | Membrane Model | Membrane |
| **Effective Seismic Weight**| ERC-07 / SDC-02 | $> 0$ | 3249.0 kips (Base) |
| **Chord Axial Capacity** | ASCE 7-22 | Demand $\le$ Capacity | Pass |
| **Deck Attachment** | BDS-2026 | Capacity $\ge$ Demand | 3058 plf |

### 5. Assumptions and Open Points
*   **Assumptions**: Concrete density is assumed to be $150 \text{ pcf}$ (normal weight). Parapet seismic force is calculated as a cantilevered mass at the top of the wall.
*   **Open Points**: The exact timing of the Phase 2 RTU installation is not specified; however, the design accounts for the increased mass in all "Future" load cases.
*   **Recommended Actions**: Ensure that the deck attachment installers strictly follow the "P5-extended" pattern (15 fasteners per 36 in) as specified in the diaphragm plan to maintain the designed shear capacity.