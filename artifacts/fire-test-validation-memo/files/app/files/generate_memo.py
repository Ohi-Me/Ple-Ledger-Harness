import json
from docx import Document

def create_memo():
    with open('/tmp/ple_work/inputs.json', 'r') as f:
        data = json.load(f)

    doc = Document()
    doc.add_heading('Validation Memo: E119 Companion Simulation', 0)
    
    doc.add_heading('1. Validation Summary', level=1)
    doc.add_paragraph(
        "The E119 companion simulation (S = {} min) was performed to validate the thermal "
        "model against the certified Red Butte test report (RBFMT-25-0918). The assembly "
        "geometry in the simulation (OAS-WUI-01_revC) matches the certified assembly "
        "(OAS-WA-305mm-DW) as described in the test report and dimensioned drawings. "
        "The single-point criterion is the governing criterion for both the test and the run."
        .format(data['S_sim'])
    )
    
    doc.add_paragraph("Validation Metrics (Governing Single-Point Criterion):")
    table = doc.add_table(rows=1, cols=4)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Parameter'
    hdr_cells[1].text = 'Experimental (D)'
    hdr_cells[2].text = 'Simulation (S)'
    hdr_cells[3].text = 'Error (E)'
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Crossing Time'
    row_cells[1].text = '{} min'.format(data['D_certified'])
    row_cells[2].text = '{} min'.format(data['S_sim'])
    row_cells[3].text = '{} min'.format(abs(data['S_sim'] - data['D_certified']))
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Acceptance Criterion'
    row_cells[1].text = '{} min'.format(data['D_certified'] * (1 + data['acceptance_ratio']))
    row_cells[2].text = '-'
    row_cells[3].text = 'Fail'
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Uncertainty (u_val)'
    row_cells[1].text = '{} min'.format(data['u_val'])
    row_cells[2].text = '-'
    row_cells[3].text = 'E > u_val'

    doc.add_paragraph(
        "\nThe prediction in the Section 7 stub (S = {} min) stands. However, the "
        "model error ({} min) exceeds both the firm acceptance criterion ({} min) "
        "and the validation uncertainty ({} min). The largest prediction that would "
        "have cleared the criterion is {} min."
        .format(data['S_sim'], abs(data['S_sim'] - data['D_certified']), 
               data['D_certified'] * (1 + data['acceptance_ratio']), 
               data['u_val'], data['D_certified'] * (1 + data['acceptance_ratio']))
    )

    doc.add_heading('2. Model Comparison and Assessment', level=1)
    doc.add_paragraph(
        "Comparison of the criteria separation and thermal gradients at the moment of governance:"
    )
    
    test_sep = data['test_avg_time'] - data['test_single_time']
    sim_sep = data['sim_avg_time'] - data['sim_single_time']
    test_grad = data['test_single_rise'] - data['test_avg_rise_at_single']
    sim_grad = data['sim_single_rise'] - data['sim_avg_rise_at_single']
    
    comp_table = doc.add_table(rows=1, cols=3)
    comp_table.style = 'Table Grid'
    hdr_cells = comp_table.rows[0].cells
    hdr_cells[0].text = 'Metric'
    hdr_cells[1].text = 'Test'
    hdr_cells[2].text = 'Simulation'
    
    row_cells = comp_table.add_row().cells
    row_cells[0].text = 'Time separation (min)'
    row_cells[1].text = '{} min'.format(test_sep)
    row_cells[2].text = '{} min'.format(sim_sep)
    
    row_cells = comp_table.add_row().cells
    row_cells[0].text = 'Temp. diff. above mean (degC)'
    row_cells[1].text = '{} degC'.format(test_grad)
    row_cells[2].text = '{} degC'.format(sim_grad)
    
    doc.add_paragraph(
        "The similar time separation ({} min vs {} min) suggests the temporal behavior is well-captured. "
        "However, the larger temperature difference in the simulation ({} degC vs {} degC) "
        "indicates the model is predicting a 'sharper' thermal gradient than observed. "
        "Rework is required in the simulation model, likely concerning thermal material "
        "properties or discretization. No rework has been explicitly started to date."
        .format(test_sep, sim_sep, sim_grad, test_grad)
    )

    doc.add_heading('3. Certification and Wildfire Claim', level=1)
    doc.add_paragraph(
        "The E119 test is a comparative-rating exposure for compartment fires and does "
        "not establish wildfire performance (per Ironwood memo §5.2). A direct WUI "
        "wildfire exposure test is required to close this gap, and such comparisons "
        "must be reported as E ± u_val per the firm's Validation Procedure. "
        "Regarding Bianca Rennert's figure (D = {} min): if substantiated, this would "
        "increase the certified rating to 2-hour (120 min). However, only Ironwood "
        "Fire Protection Engineering is entitled to issue a new certification. The "
        "current stamp language remains: 'CFD thermal analysis only. Fire-resistance "
        "rating certified separately by others.'"
        .format(data['D_bianca'])
    )

    doc.add_heading('4. Checklist Status and Phase 1 Implications', level=1)
    doc.add_paragraph(
        "The completion of this validation memo closes Item 6 (Validation) of the "
        "peer review checklist. Items 1 and 8 (SOW and Stamp Boundary) were previously "
        "closed. Items 2, 3, 4, 5, 7, 9, and 10 remain open. This means the Phase 1 "
        "report cannot be finalized until these remaining items are addressed and "
        "the validation error is resolved through model rework."
    )
    
    doc.add_heading('Note for Bianca Rennert', level=1)
    doc.add_paragraph(
        "The E119 companion simulation (S = {} min) was compared against the certified "
        "test result (D = {} min). Using the certified value, the model error ({} min) "
        "exceeds the 10% acceptance criterion ({} min) and the {} min uncertainty. "
        "While your revised figure of {} min would pass validation, we must use the "
        "current certified rating for the formal validation memo. We are investigating "
        "the model's thermal gradient to resolve the discrepancy."
        .format(data['S_sim'], data['D_certified'], abs(data['S_sim'] - data['D_certified']), 
               data['D_certified'] * (1 + data['acceptance_ratio']), 
               data['u_val'], data['D_bianca'])
    )

    doc.save('output/E119_Validation_Memo.docx')

if __name__ == "__main__":
    create_memo()
