**Project: DC-2 Helena Building A - Roof Deck Design Hand-over**

**Deliverables**
The following files are contained within `output/submission.zip`:
*   `deck_design.xlsx`: The primary design record. Includes:
    *   **Zones**: 10 rectangular zones for 18 gage deck using a 36/5 support pattern and SCREW-10 sidelaps (2 per span).
    *   **DesignBasis**: Design parameters ($P_g = 63$ psf, $C_e = 0.9$, $C_t = 1.0$, $I_s = 1.1$, $\Omega_0 = 2.0$, etc.).
    *   **Drifts**: Surcharge values for MEP-PH-1, SCR-N, PARAPET, and RTU-1.
    *   **CalcSummary**: Maximum demands per zone (governed by Wind X, scenario S05).
    *   **Diaphragm**: In-plane shear, deflection, chord, and collector results.
    *   **BOM**: Total counts for 18 gage deck (42,312 sf), support fasteners (11,754 ea), and sidelap connectors (4,702 ea).
*   `roof_deck_plan.dxf`: A structural framing plan in feet showing zone boundaries, text labels, and roof openings.
*   `constraint_register.xlsx`: A log of the governing requirements satisfied by this design.
*   `design_basis.md`: A narrative summary of the design logic and governing documentation.

**Key Numerical Results**
*   **Deck Gage**: 18
*   **Max Gravity Demand**: 61.66 psf (Snow + Dead)
*   **Max Gravity Capacity**: 177.0 psf
*   **Max Diaphragm Shear (Wind X)**: 655.0 plf
*   **Max Chord Force**: 25.0 kip
*   **Max Collector Force**: 50.0 kip
*   **Max Uplift Demand**: 29.93 psf

**Findings and Resolutions**
*   **Opening Intersection**: It was determined that framed openings create "dead zones" where no deck is required. To ensure complete coverage and compliance with the 6'x6' grid requirement, any cell partially intersected by an opening was excluded from the deck area. This resulted in a net deck area of 42,312 sf.
*   **Gage Optimization**: The 18 gage deck was selected as the most cost-effective solution. Calculations verified that 18 gage capacity (177.0 psf bending; ~690 plf diaphragm shear) satisfies all gravity, uplift, and lateral demands, including the amplification requirements for collectors.
*   **Zoning Strategy**: To minimize installation indirect costs (specifically rectangle set-up), the roof was divided into 10 large rectangular zones that accommodate the three roof openings, rather than using a granular cell-by-cell grid.

**Governing Documents and Clauses**
*   `EOR-DC-RD-01`: Clause 5.1 (Snow load $P_f$), Clause 5.4 (Drift surcharges), Clause 7.4 (Collector amplification $\Omega_0$).
*   `LAT-2026-003`: Clause 6.1 (Chord capacity), Clause 6.2 (Collector capacity).
*   `SNOW-2026-014`: Site-specific ground snow load $P_g$.
*   `NORDECK B-36 Design Manual`: Section 3 (Bending), Section 5 (Diaphragm), and Section 6 (Sidelap connectors).

**Assumptions**
*   The dead load (18 psf) includes the deck, joists, and miscellaneous rooftop equipment/mechanical components.
*   The diaphragm is modeled as semi-rigid for lateral load distribution.
*   The effective seismic weight includes a 20% contribution from the flat roof snow load as required by `EOR-DC-RD-01`.

**Hard Requirements**
*   **Chord Capacity**: $\le$ 38.0 kip (`LAT-2026-003`, 6.1).
*   **Collector Capacity**: $\le$ 58.0 kip (`LAT-2026-003`, 6.2).
*   **Snow Load ($P_f$)**: 43.66 psf (`EOR-DC-RD-01`, 5.1).
*   **Collector Amplification ($\Omega_0$)**: 2.0 (`EOR-DC-RD-01`, 7.4).

**Open Points and Recommended Actions**
*   **Installation QC**: Ensure that the installation of the SCREW-10 sidelap connectors follows the manufacturer's torque specifications to maintain the assumed diaphragm shear capacity.
*   **Edge Detail**: Coordinate the attachment of the perimeter edge member with the structural steel package to ensure continuity for collector forces.