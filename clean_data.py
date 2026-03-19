import pandas as pd

def clean_fleet_data(input_file):
    df = pd.read_csv(input_file)
    
    # 1. Date/Time normalization
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # 2. Feature Engineering
    df['safety_penalty_score'] = (df['harsh_braking_count'] * 2) + \
                                 (df['harsh_acceleration_count'] * 2) + \
                                 (df['harsh_cornering_count'] * 1) + \
                                 (df['over_speeding'] * 5)
    
    df['is_idling_heavy'] = (df['speed_kmh'] == 0) & (df['ignition_status'] == 1) & (df['idle_time_minutes'] > 5)

    # 3. PROFESSIONAL STEP: Column Selection (Slicing)
    # We only keep what we need for the dashboard. This ensures the CSV matches the SQL table.
    essential_columns = [
        'record_id', 'timestamp', 'driver_name', 'vehicle_make', 'vehicle_model',
        'latitude', 'longitude', 'speed_kmh', 'total_odometer_km', 'obd_fuel_level_pct',
        'is_overloaded', 'harsh_braking_count', 'harsh_acceleration_count', 
        'harsh_cornering_count', 'over_speeding', 'safety_penalty_score', 'is_idling_heavy'
    ]
    
    df_final = df[essential_columns]
    
    # Save the "Sliced" file
    output_name = "fleet_data_cleaned.csv"
    df_final.to_csv(output_name, index=False)
    
    print(f"--- Success! {output_name} now has {len(df_final.columns)} columns ---")

if __name__ == "__main__":
    clean_fleet_data("teltonika_fmc003_data.csv")