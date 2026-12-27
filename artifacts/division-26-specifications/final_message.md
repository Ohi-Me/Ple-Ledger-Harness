To: Project Reviewer
From: Harlan Sato Engineers LLC
Date: [Current Date]
Subject: Final Submittal - Division 26 Project Specifications and Electrical Design Basis - Building 4410

This hand-over package contains the finalized Division 26 project specifications and the electrical design basis for the Building 4410 Company Operations Facility at Fort Calder. All documents have been tailored from the Unified Facilities Guide Specifications (UFGS) to meet the project-specific criteria, Owner's Project Requirements (OPR), and the Fort Calder Installation Electrical Design Standard (IES-26).

### 1. Deliverables
All files are located in `output/submission.zip`.

**Specifications (`specs/`)**
Each section is provided as a `.docx` file, tailored from the governing UFGS, ensuring compliance with project-specific requirements and formatted according to UFS 1-300-02.
*   `specs/26 05 73 POWER SYSTEM STUDIES.docx`: Requirements for electrical fault, coordination, and arc flash studies.
*   `specs/26 20 00 INTERIOR DISTRIBUTION SYSTEM.docx`: General requirements for interior electrical distribution.
*   `specs/26 24 13 SWITCHBOARDS.docx`: Requirements for switchboard equipment and installation.
*   `specs/26 32 15 ENGINE-GENERATOR SET, STATIONARY (STANDBY).docx`: Specifications for the standby emergency generator.
*   `specs/26 36 23 AUTOMATIC TRANSFER SWITCHES.docx`: Specifications for ATS equipment.
*   `specs/26 51 00 INTERIOR LIGHTING.docx`: Requirements for interior lighting systems and controls.

**Design Basis (`design_basis.xlsx`)**
An electrical design basis workbook containing the following sheets:
*   `Sections`: Summary of Division 26 sections included in the submittal.
*   `Feeders`: Detailed feeder routing, conductor sizing, and raceway data.
*   `ShortCircuit`: Available fault current and specified equipment ratings for major buses.
*   `Photometric`: Calculated lighting values per space based on the coordination model.
*   `StepLoad`: Generator step-load analysis for transient stability.
*   `Register`: Traceability matrix of project requirements to specification sections.
*   `Findings`: Record of design inconsistencies identified and resolved.

### 2. Key Numerical Results
The design is based on the following primary parameters:
*   **Utility Service Transformer:** 1000 kVA, 12.47 kV - 480Y/277V, Z=5.75% (Source: UP-4410 Rev 2).
*   **Standby Generator:** 187.5 kVA (Source: GEN-1 Data Sheet).
*   **Short-Circuit Analysis (Selected Bus):**
    *   Main Switchboard (MSB): 20.6 kA available; 25 kA specified rating.
    *   HM1 Panelboard: 14.0 kA available; 22 kA specified rating.
    *   ATS-E: 13.6 kA available; 22 kA specified rating.
*   **Feeder Sizing (Selected Runs):**
    *   HM1: 2 sets of 4-#250 CU, 1-#EGC (Source: E-601 Rev C).
    *   ATS-E: 4-#4/0 CU, 1-#EGC (Source: E-601 Rev C).
*   **Photometric Parameters:** Light Loss Factor (LLF) = 0.81; Work Plane Height = 2.5 ft; Grid = 1 ft.

### 3. Findings, Conflicts, and Resolutions
| Finding ID | Document | Location | Defect/Conflict | Resolution | Resulting Impact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F-001 | E-601 Rev C | Feeder HM1 | Conductor size discrepancy in previous iterations. | Updated conductor size to 4-#250 CU per DXF. | Ensures compliance with voltage drop and ampacity requirements. |
| F-002 | UP-4410 Rev 2 | Service Data | Transformer capacity upsized from previous submittal. | Updated service transformer to 1000 kVA. | Revised all short-circuit and feeder calculations to match new utility data. |

### 4. Governing Documents and Clauses
The design and specifications comply with:
*   **IES-26 Rev 4:** Fort Calder Installation Electrical Design Standard.
*   **UFC 3-501-01:** Electrical Engineering.
*   **UFC 3-520-01:** Interior Electrical Systems.
*   **UFS 1-300-02:** UFGS Format Standard.
*   **UP-4410 Rev 2:** Utility Service Data.

### 5. Hard Requirements
The following limits were used as the basis for the design and specification ratings:
*   **Service Transformer Capacity:** 1000 kVA (Source: UP-4410 Rev 2).
*   **Generator Standby Capacity:** 187.5 kVA (Source: GEN-1).
*   **Conductor Temperature Rating:** 75°C CU (Source: E-601 General Note 2).
*   **Short-Circuit Equipment Ratings:** Must exceed available fault kA (e.g., MSB rating $\ge$ 20.6 kA).

### 6. Assumptions and Open Points
*   **Assumptions:** Photometric calculations assume a 0.81 Light Loss Factor and a 1 ft grid spacing for all interior spaces unless otherwise noted in the coordination model.
*   **Open Points:** Verification of final manufacturer nameplate data for specific lighting fixtures is recommended during the submittal phase to ensure exact compatibility with the specified drivers.