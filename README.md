## Run locally

pip install -r requirements.txt
streamlit run app/main.py

## KPI explanation (2–3 sentences)

Value is computed as 1 − (FinalGrade/20) so that lower grades correspond to higher need for support. Complexity is a weighted score based on normalized actionable indicators (absences, past failures, low study time, alcohol consumption and going out frequency), with absences and failures weighted highest. Priority is computed as value × complexity to focus on students with both high need and high intervention difficulty.
