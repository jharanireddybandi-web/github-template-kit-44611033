# Vehicle Fleet Maintenance Advisor

## Run locally

1. Install dependencies with `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and set `GROQ_API_KEY` to a newly rotated key.
3. Start the app with `python -m streamlit run app.py`.

The app also supports `GROQ_API_KEY` through Streamlit secrets. Never commit
`.env` or Streamlit secrets files.

## System architecture

The application is a Streamlit interface backed by pandas: a user uploads a fleet-service CSV, the app validates its required columns and converts date and numeric fields, then displays the records with sorting and per-column filters. The filtered records flow into the maintenance checks, invalid-record list, and vehicle-type cost summaries; due vehicles are identified from their service age and distance, and monthly costs are grouped for trend analysis. When the user requests an AI feature, the app reads the Groq API key from the environment or Streamlit secrets and sends the relevant selected-record details or cost aggregates to Groq to generate maintenance notes, cost insights, or a weekly schedule. The schedule response is parsed and checked against the due-vehicle list before it is shown and offered as a JSON download.

## Using the app

Upload a fleet service CSV, then use the sort and filter controls. The current
filtered records drive the maintenance, cost, and AI summaries. With a Groq API
key configured, the app can generate a note for each due vehicle, summarize
monthly cost trends by vehicle type, and draft a weekly schedule as downloadable
JSON. The AI Maintenance Advisor shows three due vehicles by default; use its
button to show the full list.

## Demo video

<video controls width="720">
  <source src="assets/fleet-maintenance-demo.mp4" type="video/mp4">
</video>

[Download the demo video](assets/fleet-maintenance-demo.mp4).