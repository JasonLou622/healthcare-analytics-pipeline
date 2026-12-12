import pandas as pd
import os

os.makedirs("data/processed", exist_ok=True)  # Create the processed data directory if it doesn't exist

# 1. Load the raw data
raw_path = "data/raw/appointments.csv"
df = pd.read_csv(raw_path)

# As the data descriptions indicate, it covers 110,527 medical appointments in Brazil.
print("Starting cleaning and initial medical appointment raw counts:", len(df))

# 2. Rename columns to consistent snake_case and fix spelling
df = df.rename(columns={
	'PatientId': 'patient_id',
	'AppointmentID': 'appointment_id',
	'Gender': 'gender',
	'ScheduledDay': 'scheduled_day',
	'AppointmentDay': 'appointment_day',
	'Age': 'age',
	'Neighbourhood': 'neighbourhood',
	'Scholarship': 'scholarship',
	'Hipertension': 'hypertension',
	'Diabetes': 'diabetes',
	'Alcoholism': 'alcoholism',
	'Handcap': 'handicap',
	'SMS_received': 'sms_received',
	'No-show': 'no_show'
})

# 3. Standardize IDs
df['patient_id'] = df['patient_id'].astype('int64')

# 4. Parse Dates (strip timestamps to dates for fair lead-time calculation)
df['scheduled_day'] = pd.to_datetime(df['scheduled_day']).dt.date
df['appointment_day'] = pd.to_datetime(df['appointment_day']).dt.date
# print(df[['scheduled_day', 'appointment_day']].head())

# 5. Feature Engineering: Lead Time (Wait Days), subtracting two datetime Series gives a timedelta Series (durations).
df['lead_time_days'] = (pd.to_datetime(df['appointment_day']) - pd.to_datetime(df['scheduled_day'])).dt.days 
# print(df[['scheduled_day', 'appointment_day', 'lead_time_days']].head(10))

# 6. Filter out impossible ages and negative lead times
df_clean = df[(df['age'] >= 0) & (df['age'] <= 115)].copy() # Remove impossible ages (e.g., age < 0 or age > 115)
df_clean = df_clean[df_clean['lead_time_days'] >= 0].copy() # Remove negative lead time (appointment day occurring before scheduled day)
print("After cleaning, remaining medical appointment counts:", len(df_clean))

# Re-check the cleaned data for any remaining impossible ages or negative lead times
# print("\nFirst 10 rows of cleaned data:")
# print(df_clean[['scheduled_day', 'appointment_day', 'age', 'lead_time_days']].head(10))

# 7. Standardize binary target: 0 = Showed up, 1 = No-show
df_clean['no_show_flag'] = (df_clean['no_show'] == 'Yes').astype(int) # turns boolean True/False into 1/0
print("\nRemaining No-show flag counts:")
print(df_clean['no_show_flag'].value_counts())

# 8. Calculate and display overall no-show rate
# print(f"Overall no-show rate: {round(len(df_clean[df_clean['no_show_flag'] == 1])/len(df_clean) * 100, 1)}%")
print(f"\nOverall no-show rate: {df_clean['no_show_flag'].mean() * 100:.1f}%")

# 9. Double-check cleaned data with no-show flag
print("\nFirst 10 rows of cleaned data with no-show flag:")
print(df_clean[['scheduled_day', 'appointment_day', 'age', 'lead_time_days', 'no_show_flag', 'no_show']].head(10))

# 10. Save cleaned dataset and check out summary statistics of lead time and no-show flag
output_path = "data/processed/cleaned_appointments.csv"
df_clean.to_csv(output_path, index=False)
print(f"\nCleaning completed! Saved {len(df_clean)} rows to {output_path}")
print("\nSummary statistics for cleaned data:")
print(df_clean[['lead_time_days', 'no_show_flag']].describe())