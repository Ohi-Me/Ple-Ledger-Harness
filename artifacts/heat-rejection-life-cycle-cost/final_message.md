This memorandum provides the final design documentation for the condenser water heat rejection plant replacements at the Papago Federal Center (CUP, ANNEX, and LAB plants).

### 1. Deliverables

All deliverables are located in `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/`.

*   **`CT_SCHEDULE_P.dxf`** (for P $\in$ {CUP, ANNEX, LAB}): Cooling tower schedule and roof layout. Contains cell-level technical data (Model, GPM, Fan HP, Motor Efficiency, etc.) and plant-level requirements (Total GPM, Design WB, CW Supply, COC, etc.), along with the rectangular plan outlines for cell support frames in plan coordinates.
*   **`CT_CALC_P.xlsx`** (for P $\in$ {CUP, ANNEX, LAB}): Detailed calculation workbook. Includes five sheets: `DesignPoint` (sizing conditions), `OffDesign` (annual scenario-based performance), `WaterBalance` (annual evaporation, drift, blowdown, and makeup), `Energy` (annual chiller, fan, and pump consumption), and `LifeCycleCost` (economic analysis).
*   **`constraint_register.csv`**: A consolidated registry of all hard requirements applied to the design, including the governing document, clause, requirement, and the value used to satisfy the constraint.
*   **`design_basis.md`**: Documentation of the design philosophy, governing constraints for each plant, and resolutions to technical conflicts.

### 2. Key Numerical Results (Design Point)

| Parameter | CUP | ANNEX | LAB |
| :--- | :--- | :--- | :--- |
| **Number of Cells** | 3 | 3 | 4 |
| **Design CW Flow** | 3,000 gpm | 3,000 gpm | 3,195 gpm |
| **Design Wet Bulb** | 75.0 °F | 75.0 °F | 75.0 °F |
| **CW Supply Temp** | 80.0 °F | 80.0 °F | 80.0 °F |
| **Design Range** | 15.0 °F | 15.0 °F | 15.0 °F |
| **Cycles of Conc.** | 3.0 | 3.0 | 3.0 |

### 3. Technical Findings and Conflict Resolutions

Per the requirements in **DC-02**, the following conflicts were identified and resolved to ensure project consistency:

1.  **Weather Basis**: A conflict was identified between the design-criteria memorandum (DC-02) and UFC 3-400-02 regarding the design wet-bulb temperature. **Resolution**: DC-02 was adopted as the governing document.
2.  **Psychrometric Equations**: Divergent equations between the project design-criteria and UFC 3-400-02 were noted. **Resolution**: NASA TN D-8401 was adopted for all psychrometric calculations.
3.  **Evaporation Formulation**: A choice between `saturated-exit` and `loss-factor` methods was required. **Resolution**: The `loss-factor` method was adopted for the water balance and allocation checks.

### 4. Governing Documents and Hard Requirements

The design is governed by **DC-02 (Mechanical Design Criteria Memorandum)**. The following hard constraints were satisfied:

*   **Electrical Capacity**: Total peak coincident demand (chillers + fans + pumps) must not exceed the MCC spare capacity of **500 kW** (Source: E-501/MCC Schedule).
*   **Redundancy**: The plant must maintain at least **20 tons** of cooling capacity under redundancy conditions (Source: DC-02).
*   **Water Allocation**: Annual makeup water must remain within the firm allocation limits defined by the municipal purveyor (Source: PW-LTR-014/019).
*   **Water Chemistry**: Cycles of concentration (COC) must not exceed the allowable limit specified for the current condenser water return temperature (Source: WT-01).
*   **Design Wet Bulb**: All plants are sized for a design outdoor wet-bulb of **75.0 °F** (Source: DC-02).

### 5. Assumptions and Open Points

*   **Economic Assumptions**: Life-cycle cost analysis assumes a **20-year study period**, a **3% discount rate**, and electricity/water rates of **$0.08/kWh** and **$5.00/kgal**, respectively.
*   **Evaporation Method**: The `loss-factor` method was used consistently across all water balance and allocation calculations.
*   **Open Point**: While the current design meets the electrical spare capacity limit, any future increases in chiller load or motor upgrades may require an MCC capacity review.
*   **Recommended Action**: Monitor the annual makeup water usage against the municipal allocation, especially during extreme heat years, to ensure compliance with the reclaimed water firm allocation.