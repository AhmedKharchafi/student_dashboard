## Run locally

Install dependencies and run the app locally:

```bash
pip install -r requirements.txt
streamlit run app/main.py
```

## Run with Docker Compose

Build and start the application using Docker Compose (recommended):

```bash
docker compose up --build -d
```

Follow logs:

```bash
docker compose logs -f
```

Stop and remove containers:

```bash
docker compose down
```

The app is then available at http://localhost:8501.

If your environment uses the older Compose CLI, use `docker-compose` instead of `docker compose`.

## KPI explanation (2–3 sentences)

Value is computed as 1 − (FinalGrade/20) so that lower grades correspond to higher need for support. Complexity is a weighted score based on normalized actionable indicators (absences, past failures, low study time, alcohol consumption and going out frequency), with absences and failures weighted highest. Priority is computed as value × complexity to focus on students with both high need and high intervention difficulty.
