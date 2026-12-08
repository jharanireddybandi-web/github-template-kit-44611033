
import streamlit as st
import pandas as pd
import json
import os
from datetime import date
from groq import Groq
from dotenv import load_dotenv

# Load API key
load_dotenv()

# Page settings
st.set_page_config(
    page_title="Fleet Maintenance Advisor",
    page_icon="",
    layout="wide"
)

st.title(" Vehicle Fleet Maintenance Advisor")
st.write("Upload vehicle service records and check maintenance status.")

# Required CSV columns
required_columns = [
    "vehicle_id",
    "vehicle_type",
    "service_date",
    "odometer_km",
    "current_km",
    "service_type",
    "cost"
]

# Upload CSV
uploaded_file = st.file_uploader(
    "Upload fleet_service.csv",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        # Read CSV
        uploaded_file.seek(0)
        df = pd.read_csv(uploaded_file)

        # Check missing columns
        missing = set(required_columns) - set(df.columns)

        if missing:
            st.error(f"Missing columns: {', '.join(sorted(missing))}")
            st.stop()

        if df.empty:
            st.error("The uploaded CSV file has no records.")
            st.stop()

        st.success("CSV uploaded successfully!")

        # Convert data types
        df["service_date"] = pd.to_datetime(
            df["service_date"], errors="coerce"
        )

        for col in ["odometer_km", "current_km", "cost"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # Sort and filter the uploaded records table
        st.subheader("Vehicle Service Records")
        with st.expander("Sort and filter records", expanded=True):
            sort_col, direction_col = st.columns(2)

            sort_column = sort_col.selectbox(
                "Sort by",
                options=df.columns.tolist(),
                key="record_sort_column"
            )
            sort_direction = direction_col.selectbox(
                "Sort direction",
                options=["Ascending", "Descending"],
                key="record_sort_direction"
            )

            filter_columns = st.columns(3)
            filtered_records = df.copy()

            for index, column in enumerate(df.columns):
                with filter_columns[index % len(filter_columns)]:
                    query = st.text_input(
                        f"Filter {column}",
                        placeholder="Contains...",
                        key=f"record_filter_{index}_{column}"
                    )

                if query:
                    matches = filtered_records[column].astype(
                        "string"
                    ).str.contains(
                        query,
                        case=False,
                        regex=False,
                        na=False
                    )
                    filtered_records = filtered_records[matches]

            filtered_records = filtered_records.sort_values(
                by=sort_column,
                ascending=sort_direction == "Ascending",
                na_position="last"
            )

        st.caption(
            f"Showing {len(filtered_records)} of {len(df)} records. "
            "Current filters apply to this table and all summaries below."
        )
        st.dataframe(filtered_records, use_container_width=True)

        # Calculate summaries from the records currently selected by filters
        analysis_df = filtered_records.copy()
        today = pd.Timestamp(date.today())

        analysis_df["distance_since_service"] = (
            analysis_df["current_km"] - analysis_df["odometer_km"]
        )

        analysis_df["days_since_service"] = (
            today - analysis_df["service_date"]
        ).dt.days

        # Identify invalid records
        analysis_df["data_error"] = (
            analysis_df["vehicle_id"].isna()
            | analysis_df["service_date"].isna()
            | analysis_df["odometer_km"].isna()
            | analysis_df["current_km"].isna()
            | analysis_df["cost"].isna()
            | (analysis_df["current_km"] < analysis_df["odometer_km"])
            | (analysis_df["odometer_km"] < 0)
            | (analysis_df["current_km"] < 0)
            | (analysis_df["cost"] < 0)
        )

        # Maintenance rules
        analysis_df["due_by_distance"] = (
            analysis_df["distance_since_service"] >= 10000
        )

        analysis_df["due_by_time"] = (
            analysis_df["days_since_service"] >= 180
        )

        analysis_df["maintenance_due"] = (
            ~analysis_df["data_error"]
            & (analysis_df["due_by_distance"] | analysis_df["due_by_time"])
        )

        # Display summary
        due = analysis_df[analysis_df["maintenance_due"]].copy()
        due_vehicles = (
            due.sort_values("service_date", ascending=False, na_position="last")
            .drop_duplicates("vehicle_id")
        )

        st.subheader("Maintenance Summary")

        col1, col2, col3 = st.columns(3)

        col1.metric("Selected Service Records", len(analysis_df))
        col2.metric("Records Due", len(due))
        col3.metric("Data Errors", int(analysis_df["data_error"].sum()))

        # Display due records
        st.subheader("Vehicles Due for Maintenance")

        if not due.empty:
            st.dataframe(
                due.style.highlight_max(
                    subset=["distance_since_service"],
                    color="lightcoral"
                ),
                use_container_width=True
            )
        else:
            st.success("No vehicles are currently due.")

        # Display errors
        st.subheader("Invalid Vehicle Records")

        errors = analysis_df[analysis_df["data_error"]]

        if not errors.empty:
            st.warning("Some records contain invalid data.")
            st.dataframe(errors, use_container_width=True)
        else:
            st.success("No invalid records found.")

        # Cost summary
        st.subheader("Maintenance Cost Summary")

        cost_summary = (
            analysis_df.groupby("vehicle_type")["cost"]
            .agg(["sum", "mean", "count"])
            .reset_index()
        )

        cost_summary.columns = [
            "Vehicle Type",
            "Total Cost",
            "Average Cost",
            "Service Count"
        ]

        st.dataframe(cost_summary, use_container_width=True)

        st.bar_chart(
            cost_summary.set_index("Vehicle Type")["Total Cost"]
        )

        monthly_costs = (
            analysis_df.loc[~analysis_df["data_error"]]
            .dropna(subset=["vehicle_type", "service_date", "cost"])
            .assign(
                service_month=lambda records: records[
                    "service_date"
                ].dt.strftime("%Y-%m")
            )
            .groupby(["vehicle_type", "service_month"], as_index=False)
            .agg(total_cost=("cost", "sum"), service_count=("cost", "count"))
        )

        # Read Groq API key
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            try:
                api_key = st.secrets["GROQ_API_KEY"]
            except Exception:
                api_key = None

        # AI features
        if api_key:

            client = Groq(api_key=api_key)

            st.subheader("AI Maintenance Advisor")

            if not due_vehicles.empty:
                show_all_key = "show_all_ai_due_vehicles"
                if show_all_key not in st.session_state:
                    st.session_state[show_all_key] = False

                if len(due_vehicles) > 3:
                    button_label = (
                        "Show only the first 3 vehicles"
                        if st.session_state[show_all_key]
                        else f"Show all {len(due_vehicles)} due vehicles"
                    )

                    if st.button(
                        button_label,
                        key="toggle_ai_due_vehicle_list"
                    ):
                        st.session_state[show_all_key] = (
                            not st.session_state[show_all_key]
                        )

                visible_due_vehicles = (
                    due_vehicles
                    if st.session_state[show_all_key]
                    else due_vehicles.head(3)
                )

                for index, (_, vehicle) in enumerate(
                    visible_due_vehicles.iterrows()
                ):

                    with st.expander(
                        f"Vehicle {vehicle['vehicle_id']}"
                    ):

                        reason = []

                        if vehicle["due_by_distance"]:
                            reason.append(
                                "10,000 km distance limit reached"
                            )

                        if vehicle["due_by_time"]:
                            reason.append(
                                "180 days time limit reached"
                            )

                        st.write("Reason:", ", ".join(reason))

                        if st.button(
                            f"Generate Maintenance Note - {vehicle['vehicle_id']}",
                            key=f"maintenance_note_{index}_{vehicle['vehicle_id']}"
                        ):

                            prompt = f"""
                            Explain why this vehicle is due
                            for maintenance in simple English.

                            Vehicle ID: {vehicle['vehicle_id']}
                            Vehicle type: {vehicle['vehicle_type']}
                            Distance since service:
                            {vehicle['distance_since_service']} km

                            Days since service:
                            {vehicle['days_since_service']}

                            Do not diagnose mechanical faults.
                            Give only a maintenance recommendation.
                            """

                            try:
                                response = client.chat.completions.create(
                                    model="openai/gpt-oss-120b",
                                    messages=[
                                        {
                                            "role": "user",
                                            "content": prompt
                                        }
                                    ]
                                )

                                st.write(
                                    response.choices[0].message.content
                                )

                            except Exception as e:
                                st.error(f"Groq API Error: {e}")

            # AI cost trend summary
            st.subheader("AI Cost Trend Summary")

            if st.button(
                "Summarize Cost Trends by Vehicle Type",
                key="summarize_cost_trends"
            ):
                if monthly_costs.empty:
                    st.info(
                        "No dated cost records are available in the current selection."
                    )
                else:
                    prompt = f"""
                    Summarize maintenance cost trends by vehicle type using
                    only the monthly data below. Compare months where possible,
                    mention rising or falling costs only when the data supports
                    it, and state when there is not enough history to identify
                    a trend. Do not invent causes or figures.

                    Monthly cost data:
                    {monthly_costs.to_json(orient="records")}
                    """

                    try:
                        response = client.chat.completions.create(
                            model="openai/gpt-oss-120b",
                            messages=[
                                {
                                    "role": "user",
                                    "content": prompt
                                }
                            ]
                        )
                        st.write(response.choices[0].message.content)
                    except Exception as e:
                        st.error(f"Groq API Error: {e}")

            # Weekly maintenance schedule
            st.subheader("Weekly Maintenance Schedule")

            if not due_vehicles.empty:

                if st.button("Generate Weekly Schedule"):

                    schedule_vehicles = due_vehicles[
                        [
                            "vehicle_id",
                            "vehicle_type",
                            "distance_since_service",
                            "days_since_service",
                            "due_by_distance",
                            "due_by_time"
                        ]
                    ]
                    vehicle_ids = (
                        schedule_vehicles["vehicle_id"].astype(str).tolist()
                    )

                    prompt = f"""
                    Create a practical weekly maintenance schedule in valid
                    JSON for these selected vehicles. Schedule each vehicle
                    exactly once and use only the provided vehicle IDs.

                    Vehicle details:
                    {schedule_vehicles.to_json(orient="records")}

                    Format:
                    {{
                        "schedule": [
                            {{
                                "vehicle_id": "V001",
                                "day": "Monday",
                                "task": "General maintenance"
                            }}
                        ]
                    }}

                    Return only valid JSON with no markdown or extra text.
                    """

                    try:
                        response = client.chat.completions.create(
                            model="openai/gpt-oss-120b",
                            messages=[
                                {
                                    "role": "user",
                                    "content": prompt
                                }
                            ]
                        )

                        result = json.loads(
                            response.choices[0].message.content
                        )

                        scheduled_ids = [
                            str(item["vehicle_id"])
                            for item in result["schedule"]
                        ]

                        if sorted(scheduled_ids) != sorted(vehicle_ids):
                            st.error(
                                "AI schedule does not match the due list."
                            )

                        else:
                            st.success("Weekly schedule generated!")
                            st.json(result)

                            schedule_file = json.dumps(
                                result, indent=4
                            )

                            st.download_button(
                                "Download Weekly Schedule",
                                schedule_file,
                                file_name="weekly_schedule.json",
                                mime="application/json"
                            )

                    except Exception as e:
                        st.error(
                            f"Could not generate valid schedule: {e}"
                        )

        else:
            st.warning(
                "Groq API key not found. Add GROQ_API_KEY "
                "to your .env file to enable AI features."
            )

    except pd.errors.EmptyDataError:
        st.error("The uploaded CSV file has no columns.")

    except Exception as e:
        st.error(f"Unable to process CSV: {e}")

else:
    st.info("Please upload your fleet_service.csv file to begin.")
