The electrical device takeoff and priced Bill of Materials for the Meridian Data Center — Phase 1, Data Hall 1 have been completed.

### Deliverables
All files are contained within `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`:
- `takeoff.csv`: Summary of device type marks, descriptions, and total quantities.
- `locations.csv`: Distribution of devices by sheet, grid bay, and mounting condition.
- `bom.csv`: Detailed priced bill containing `ATTRIBUTION` rows (device assemblies) and `(PURCHASE)` rows (quantities including spares and carton rounding).
- `register.csv`: Traceability matrix linking takeoff criteria to implemented values.
- `basis.md`: Detailed methodology, assembly definitions, and counting conventions.

### Key Numerical Results
The following device quantities were extracted from the drawing set:
- **F1** (Visible Notification Appliance): 8 EA
- **R1** (Duplex Receptacle, Wall-Mounted): 10 EA
- **R5** (GFCI Receptacle, Weather-Resistant): 4 EA
- **R7** (Floor Receptacle, Two-Gang): 15 EA
- **F4** (Smoke Detector, Ceiling-Mounted): 10 EA
**Total Device Count: 47 EA**

### Governing Documents and Constraints
- **Governing Revision**: Addendum No. 02 (dated 2026-08-07) supersedes all previous revisions for the described scope.
- **Hard Constraints**:
    - **Exact Counts**: No tolerance applied to device counts; every instance identified via plan/keynote was tallied.
    - **Procurement**: 5% spare stock is required for all components.
    - **Ordering**: All (PURCHASE) items are rounded up to the nearest whole carton as per the manufacturer's catalogue.
    - **Pricing**: Applied based on the total required quantity per item using the project price list bands.

### Findings and Conflicts
- **Keyed Note <2> (E-201)**: Requires weather-resistant while-in-use covers for R5 receptacles. The provided manufacturer's catalogue does not include a specific part number for this accessory. 
    - *Resolution*: The requirement is noted in `basis.md`. No purchase line item was added to avoid inventing uncatalogued parts, ensuring the BOM remains strictly tied to available stock.
- **Condition Determination**: Mounting conditions were determined by cross-referencing E-002 with partition construction on A-102. 
    - F1 (Strobe) assemblies are assigned the **RATED-2HR** condition due to North/South wall construction (P2).
    - R5 (GFCI) assemblies are assigned the **DRY-STUD** condition based on proximity to P1 partitions.
- **Unresolved Items**: A symbol identified as "P1" (Square with dot) on sheet E-201 (Row B) could not be matched to the symbol legend or device schedule. It has been listed as an unresolved item in the Basis of Estimate.

### Assumptions and Methodology
- **Assembly Logic**: Each device is treated as an assembly of a device, a box, a ring/mounting hardware, and any specialized accessories (e.g., firestop pads for rated assemblies).
- **DAMP Condition**: While A-102 indicates DAMP areas, the device locations (specifically CRAH units) were evaluated; devices were not placed in DAMP-hatched zones unless specified.
- **Counting**: Keyed notes were used to perform a census of geometry where devices were not explicitly symbol-drawn (e.g., F1 at structural columns).

### Recommended Actions
- Verify the part number for the weather-resistant while-in-use covers for R5 with the owner, as they are required by the specification/keynotes but are absent from the current procurement catalogue.