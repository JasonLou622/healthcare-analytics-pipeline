# Dataset Overview: This dataset contains 110,527 medical appointments in Brazil with 14 associated variables, including patient demographics, appointment details, and whether the patient showed up for the appointment.

# To identify what drives patient no-shows so clinics can improve scheduling and reduce wasted resources, we will perform data cleaning and feature engineering on this dataset.

import pandas as pd

pd.set_option('display.max_columns', None)  # Display all columns

# Load raw dataset
raw_path = 'data/raw/appointments.csv'
df = pd.read_csv(raw_path)

# Display basic structural info
print("Dataset Shape:", df.shape)
print("\nColumn Info:")
df.info()

print("\nFirst 5 rows:")
print(df.head())

print("\nSummary Statistics:")
print(df.describe(include='all'))  # Summary statistics for all columns

print("\nMissing Values:", df.isna().sum())  # Count of missing values per column
print("\nUnique Values per Column:")
for col in df.columns:
    print(f"{col}: {df[col].nunique()}")

print("\nValue Counts for 'No-show' Column:")
print(df['No-show'].value_counts())

print("\nValue Counts for 'Gender' Column:")
print(df['Gender'].value_counts())

print("\nValue Counts for 'Age' Column:")
print(df['Age'].value_counts().sort_index())

print("\nValue Counts for 'Scholarship' Column:")
print(df['Scholarship'].value_counts())

print("\nValue Counts for 'Hypertension' Column:")
print(df['Hipertension'].value_counts())

print("\nValue Counts for 'Diabetes' Column:")
print(df['Diabetes'].value_counts())

print("\nValue Counts for 'Alcoholism' Column:")
print(df['Alcoholism'].value_counts())

print("\nValue Counts for 'Handcap' Column:")
print(df['Handcap'].value_counts())

print("\nValue Counts for 'SMS_received' Column:")
print(df['SMS_received'].value_counts())