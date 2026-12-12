import os
import pandas as pd
import sqlite3

os.makedirs("data/processed", exist_ok=True) # Ensure the output directory exists before saving CSV files

pd.set_option("display.max_columns", None)

# Connect to the SQLite database
db_path = "healthcare.db"
conn = sqlite3.connect(db_path)

# Query 1: Lead Time vs. No-Show Rate

# df = pd.read_csv("data/processed/cleaned_appointments.csv")
# bins   = [-1, 0, 3, 7, 14, float('inf')]
# labels = ['Same Day', '1-3', '4-7', '8-14', '15+']
# df['lead_time_bucket'] = pd.cut(df['lead_time_days'], bins=bins, labels=labels)
# print(df.groupby('lead_time_bucket', observed=True)['no_show_flag'].agg(['size', 'sum', 'mean']))

# Save the no-show rate to three decimal places for avoiding calculation errors in Excel when comparing the no-show rates between lead-time groups, also for better accuracy of `Same Day` in the chart.
query_lead_time = '''
SELECT
	CASE
		WHEN lead_time_days = 0 THEN '00. Same Day'
		WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
		WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
		WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
		ELSE '04. 15+ Days'
	END AS lead_time_bucket,
	COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 3) AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket
ORDER BY lead_time_bucket;
'''

df_lead_time = pd.read_sql(query_lead_time, conn)
print(df_lead_time)

# Export Query 1 results
output_csv_1 = "data/processed/kpi_lead_time_summary.csv"
df_lead_time.to_csv(output_csv_1, index=False)
print(f"Saved lead time data results to {output_csv_1}\n")

# Query 2: Appointment Sequence via Window Function (CTE)

# df = df.sort_values(['patient_id', 'appointment_day', 'appointment_id'])
# df['visit_number'] = df.groupby('patient_id').cumcount() + 1 # like ROW_NUMBER() in SQL.
# df['visit_sequence'] = df['visit_number'].clip(upper=4) # number of visits capped at 4 for labeling
# print(df.groupby('visit_sequence')['no_show_flag'].agg(['size', 'sum', 'mean']))

query_visit_sequence = '''
WITH ranked_appointments AS (
	SELECT
		appointment_id,
		patient_id,
		appointment_day,
		no_show_flag,
		ROW_NUMBER() OVER (
			PARTITION BY patient_id
			ORDER BY appointment_day, appointment_id
		) AS visit_number
	FROM fact_appointment
)

SELECT
	CASE
		WHEN visit_number = 1 THEN '1st-time Visit'
		WHEN visit_number = 2 THEN '2nd-time Visit'
		WHEN visit_number = 3 THEN '3rd-time Visit'
		ELSE '4th+ time Visit'
	END AS visit_sequence,
	COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM ranked_appointments
GROUP BY visit_sequence
ORDER BY visit_sequence;
'''

df_visit_sequence = pd.read_sql(query_visit_sequence, conn)
print(df_visit_sequence)

# Export Query 2 results
output_csv_2 = "data/processed/kpi_visit_sequence_summary.csv"
df_visit_sequence.to_csv(output_csv_2, index=False)
print(f"Saved visit sequence data results to {output_csv_2}\n")

# Query 3: No-show rate by lead time and SMS reminder
query_sms_received = '''
SELECT
	CASE
		WHEN lead_time_days = 0 THEN '00. Same Day'
		WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
		WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
		WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
		ELSE '04. 15+ Days'
	END AS lead_time_bucket,
	sms_received,
	COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket, sms_received
ORDER BY lead_time_bucket, sms_received;
'''

df_sms_received = pd.read_sql(query_sms_received, conn)
print(df_sms_received)

# Export Query 3 results
output_csv_3 = "data/processed/kpi_sms_received_summary.csv"
df_sms_received.to_csv(output_csv_3, index=False)
print(f"Saved SMS received data results to {output_csv_3}\n")

# Query 4: SMS reminder impact on no-show rates
query_sms_difference = '''
WITH sms_rate_difference AS (
SELECT
	CASE
		WHEN lead_time_days = 0 THEN '00. Same Day'
		WHEN lead_time_days BETWEEN 1 AND 3 THEN '01. 1-3 Days'
		WHEN lead_time_days BETWEEN 4 AND 7 THEN '02. 4-7 Days'
		WHEN lead_time_days BETWEEN 8 AND 14 THEN '03. 8-14 Days'
		ELSE '04. 15+ Days'
	END AS lead_time_bucket,
	sms_received,
	AVG(no_show_flag) * 100.0 AS no_show_rate_pct
FROM fact_appointment
GROUP BY lead_time_bucket, sms_received
)

SELECT
	lead_time_bucket,
	ROUND(MAX(CASE WHEN sms_received = 0 THEN no_show_rate_pct END), 1) AS no_sms_rate_pct,
	ROUND(MAX(CASE WHEN sms_received = 1 THEN no_show_rate_pct END), 1) AS sms_received_rate_pct,
	ROUND(
		MAX(CASE WHEN sms_received = 1 THEN no_show_rate_pct END) -
		MAX(CASE WHEN sms_received = 0 THEN no_show_rate_pct END), 1
	) AS rate_difference_pct
FROM sms_rate_difference
GROUP BY lead_time_bucket
ORDER BY lead_time_bucket;
'''

df_sms_difference = pd.read_sql(query_sms_difference, conn)
print(df_sms_difference)

# Export Query 4 results
output_csv_4 = "data/processed/kpi_sms_difference_summary.csv"
df_sms_difference.to_csv(output_csv_4, index=False)
print(f"Saved SMS difference data results to {output_csv_4}\n")

# Query 5: Examine SMS reminder and No-SMS rates without lead time buckets
query_sms_rates = '''
SELECT
	sms_received,
    COUNT(*) AS total_appointments,
	SUM(no_show_flag) AS total_no_shows,
	ROUND(AVG(no_show_flag) * 100.0, 1) AS no_show_rate_pct
FROM fact_appointment
GROUP BY sms_received
ORDER BY sms_received;
'''

df_sms_rates = pd.read_sql(query_sms_rates, conn)
print(df_sms_rates)

# Export Query 5 results
output_csv_5 = "data/processed/kpi_sms_rates_summary.csv"
df_sms_rates.to_csv(output_csv_5, index=False)
print(f"Saved SMS rates data results to {output_csv_5}\n")

# Query 6: Share of appointments that received an SMS reminder by exact lead time.
query_sms_share = '''
SELECT
	lead_time_days,
	COUNT(*) AS total_appointments,
	ROUND(AVG(sms_received) * 100.0, 1) AS sms_received_pct
FROM fact_appointment
WHERE lead_time_days <= 7
GROUP BY lead_time_days
ORDER BY lead_time_days;
'''

df_sms_share = pd.read_sql(query_sms_share, conn)
print(df_sms_share)

# Export Query 6 results
output_csv_6 = "data/processed/kpi_sms_share_summary.csv"
df_sms_share.to_csv(output_csv_6, index=False)
print(f"Saved SMS share data results to {output_csv_6}\n")

# Create Excel sheets for all the queries and summaries
sms_rates_summary = pd.DataFrame({"Note": [
    "When comparing within lead-time groups, patients who received an SMS reminder have a lower no-show rate than those who did not receive one.",
    f"When lead time is ignored, patients who received an SMS reminder have a higher no-show rate ({df_sms_rates.iloc[1]['no_show_rate_pct']:.1f}%) than those who did not receive one ({df_sms_rates.iloc[0]['no_show_rate_pct']:.1f}%).",
    f"38,562 of 110,521 appointments (35%) had a lead time of 0 days (same-day appointments) with a {df_lead_time.iloc[0]['no_show_rate_pct']:.1f}% no-show rate, and none of them received an SMS reminder.",
    "According to the result, this hospital system sent no SMS reminders for bookings under 3 days.",
    "Therefore, the overall no-show rate for SMS and no-SMS groups is not a fair comparison because the no-SMS group includes many same-day appointments with a very low no-show rate.",
    "When the overall result points in the opposite direction from the lead-time group results, it is an example of Simpson's Paradox: a trend can appear within groups but disappear or reverse when the groups are combined.",
    "Lead-time rates are saved to three decimal places so Excel can calculate exact ratios; all other rates are saved to one decimal.",
	"These are associations, not proof that SMS reminders cause better attendance. A controlled pilot would be needed to confirm it.",
]})

summary_notes = pd.DataFrame({"Note": [
	"This Excel file contains the results of SQL analytics queries on 110,521 cleaned healthcare appointments.",
	f"1. No-show rates rise with lead time from {df_lead_time.iloc[0]['no_show_rate_pct']:.1f}% for same-day appointments to {df_lead_time.iloc[3]['no_show_rate_pct']:.1f}% for 8-14 days, and {df_lead_time.iloc[4]['no_show_rate_pct']:.1f}% for 15+ days.",
	f"2. No-show rates stay roughly flat across different visit sequences ({df_visit_sequence.iloc[0]['no_show_rate_pct']:.1f}% for 1st visit, {df_visit_sequence.iloc[1]['no_show_rate_pct']:.1f}% to {df_visit_sequence.iloc[2]['no_show_rate_pct']:.1f}% for subsequent visits).",
	f"3. Within every lead-time group, appointments with an SMS reminder have a lower no-show rate, by {abs(df_sms_difference.iloc[1]['rate_difference_pct']):.1f} to {abs(df_sms_difference.iloc[4]['rate_difference_pct']):.1f} percentage points.",
	f"4. The gap is largest for appointments booked 15+ days in advance ({df_sms_difference.iloc[4]['no_sms_rate_pct']:.1f}% without SMS vs. {df_sms_difference.iloc[4]['sms_received_rate_pct']:.1f}% with SMS).",
    "5. Lead-time rates are saved to three decimal places so Excel can calculate exact ratios; all other rates are saved to one decimal.",
	"6. These are associations, not proof that SMS causes better attendance. A controlled pilot would be needed to confirm it.",
]})

with pd.ExcelWriter("data/processed/kpi_noshow_rates_analytics.xlsx") as writer:
    df_lead_time.to_excel(writer, sheet_name="Data Lead Time", index=False)
    df_visit_sequence.to_excel(writer, sheet_name="Data Visit Sequence", index=False)

    sheet_name = "SMS vs. No-SMS"
    row_start = 0
    df_sms_difference.to_excel(writer, sheet_name=sheet_name, index=False, startrow=row_start)
    row_start_for_sms_rates = row_start + len(df_sms_difference) + 3
    df_sms_rates.to_excel(writer, sheet_name=sheet_name, index=False, startrow=row_start_for_sms_rates)
    row_start_for_notes = row_start_for_sms_rates + len(df_sms_rates) + 3
    # Add the notes in sms_rates_summary into the same Excel sheet (SMS vs. No-SMS) below the data tables.
    sms_rates_summary.to_excel(writer, sheet_name=sheet_name, index=False, startrow=row_start_for_notes)
    df_sms_share.to_excel(writer, sheet_name="Data SMS Share", index=False)
    summary_notes.to_excel(writer, sheet_name="Summary", index=False)

# Close the database connection
conn.close()
