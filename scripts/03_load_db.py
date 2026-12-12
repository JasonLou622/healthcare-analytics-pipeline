# Database Design & Loading
import sqlite3
import pandas as pd

# 1. Connect to local SQLite database (creates healthcare.db if it doesn't exist)
db_path = "healthcare.db"
conn = sqlite3.connect(db_path)
conn.execute("PRAGMA foreign_keys = ON;")  # Enable foreign key constraints

# 2. Read processed CSV
csv_path = "data/processed/cleaned_appointments.csv"
df = pd.read_csv(csv_path)

# 3. Create relational schema
with open("sql/01_create_schema.sql", "r") as f:
	conn.executescript(f.read())

conn.commit() # like the `Save` editor to persist changes permanently to the database file.

# 4. Populate dim_patient (deduplicate patients by patient_id)
dim_patient_df = df[['patient_id', 'gender']].drop_duplicates(subset=['patient_id'])
dim_patient_df.to_sql('dim_patient', conn, if_exists='append', index=False)

# 5. To fill fact_appointment
fact_cols = [
	'appointment_id', 'patient_id', 'scheduled_day', 'appointment_day', 'age',
	'neighbourhood', 'scholarship', 'hypertension', 'diabetes',
	'alcoholism', 'handicap', 'sms_received', 'lead_time_days', 'no_show_flag'
]
df[fact_cols].to_sql('fact_appointment', conn, if_exists='append', index=False)

# 6. Check for patients with more than one recorded age.
ages_per_patient = df.groupby('patient_id')['age'].nunique()
print("Patients with more than one recorded age:", (ages_per_patient > 1).sum())

for row in conn.execute("SELECT sql FROM sqlite_master"):
	print(row[0])  # print the SQL statement for each table in the database

# 7. Verify row insertion counts
patient_count = conn.execute("SELECT COUNT(*) FROM dim_patient;").fetchone()[0] # returns a row as a tuple and takes the first value
appointment_count = conn.execute("SELECT COUNT(*) FROM fact_appointment;").fetchone()[0]

print(f"Database successfully loaded:")
print(f"- Total unique patients in dim_patient: {patient_count}")
print(f"- Total appointments in fact_appointment: {appointment_count}")

conn.close()