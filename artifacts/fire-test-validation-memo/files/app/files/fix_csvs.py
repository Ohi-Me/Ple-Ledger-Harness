import csv

def fix_csv(path):
    # Read the file, skipping comment lines
    data = []
    with open(path, 'r') as f:
        for line in f:
            if line.strip() and not line.strip().startswith('#'):
                # Use csv reader to parse the line
                reader = csv.reader([line.strip()])
                data.append(next(reader))
    
    # Write the clean data back
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(data)
    print(f"Fixed {path}")

fix_csv('/app/files/Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv')
fix_csv('/app/files/Projects/CFDME-2025-041_Ocotillo_WUI/Validation/burn_data_original_vs_revised.csv')
