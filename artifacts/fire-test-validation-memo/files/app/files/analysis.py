import pandas as pd

df = pd.read_csv('/app/files/Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv', comment='#')

ambient = 21.0
avg_limit_rise = 139.0
single_limit_rise = 181.0

avg_limit_abs = ambient + avg_limit_rise
single_limit_abs = ambient + single_limit_rise

# Find time when average criterion is reached
avg_rows = df[df['T_unexposed_avg_C'] >= avg_limit_abs]
avg_reached = avg_rows['time_min'].min() if not avg_rows.empty else None

# Find time when single-point criterion is reached
single_rows = df[df['T_unexposed_max_C'] >= single_limit_abs]
single_reached = single_rows['time_min'].min() if not single_rows.empty else None

print(f"Average criterion reached at: {avg_reached} min")
print(f"Single-point criterion reached at: {single_reached} min")

if avg_reached is not None and single_reached is not None:
    if avg_reached < single_reached:
        sim_governing_time = avg_reached
        sim_governing_type = "average"
    else:
        sim_governing_time = single_reached
        sim_governing_type = "single-point"
    
    print(f"Sim governing: {sim_governing_type} at {sim_governing_time} min")
    
    row = df[df['time_min'] == sim_governing_time].iloc[0]
    mean_at_gov = row['T_unexposed_avg_C']
    single_at_gov = row['T_unexposed_max_C']
    diff = single_at_gov - mean_at_gov
    print(f"Sim at governance (t={sim_governing_time}): Mean={mean_at_gov}, Single={single_at_gov}, Diff={diff}")

    # For the error, uncertainty, and acceptance
    # "I need the error, the acceptance criterion, the uncertainty, and how the error compares against both."
    # This sounds like ASME V&V 20 which is mentioned in the Validation Procedure.
    # Let's find the Validation Procedure.
else:
    print("Criteria not reached in simulation.")

