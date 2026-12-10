import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import sqlite3 as sq

# data accessing
data = pd.read_csv("NewStudentPerformanceFactors.csv")
database_path = "student_performance.db"
dataset_columns = [
    column for column in data.columns if not column.startswith("Unnamed:")
]


def quote_identifier(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def initialize_database():
    column_definitions = []
    for column in dataset_columns:
        dtype = data[column].dtype
        if pd.api.types.is_integer_dtype(dtype):
            sql_type = "INTEGER"
        elif pd.api.types.is_float_dtype(dtype):
            sql_type = "REAL"
        else:
            sql_type = "TEXT"
        column_definitions.append(f"{quote_identifier(column)} {sql_type}")

    connection = sq.connect(database_path)
    try:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS app_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """)
            connection.execute(f"""
                CREATE TABLE IF NOT EXISTS student (
                    studentID INTEGER PRIMARY KEY AUTOINCREMENT,
                    {", ".join(column_definitions)}
                )
                """)

            student_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(student)")
            }
            if "Age" in student_columns:
                connection.execute('ALTER TABLE student DROP COLUMN "Age"')

            imported = connection.execute(
                "SELECT value FROM app_metadata WHERE key = ?",
                ("csv_import_complete",),
            ).fetchone()
            if imported is None:
                placeholders = ", ".join("?" for _ in dataset_columns)
                columns = ", ".join(
                    quote_identifier(column) for column in dataset_columns
                )
                insert_sql = f"INSERT INTO student ({columns}) VALUES ({placeholders})"
                records = []
                for row in data[dataset_columns].to_dict("records"):
                    records.append(
                        tuple(
                            (
                                None
                                if pd.isna(value)
                                else value.item() if hasattr(value, "item") else value
                            )
                            for value in row.values()
                        )
                    )
                connection.executemany(insert_sql, records)
                connection.execute(
                    "INSERT INTO app_metadata (key, value) VALUES (?, ?)",
                    ("csv_import_complete", "true"),
                )
    finally:
        connection.close()


def read_database(query, parameters=()):
    connection = sq.connect(database_path)
    try:
        return pd.read_sql_query(query, connection, params=parameters)
    finally:
        connection.close()


def execute_database(query, parameters=()):
    connection = sq.connect(database_path)
    try:
        with connection:
            return connection.execute(query, parameters).rowcount
    finally:
        connection.close()


initialize_database()

# styles using css
st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        background-color: black;
        border: 1px solid #fff;
        padding: 12px;
        border-radius: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Student Dashboard")
st.caption("using data exploration, visualization and database")
# sidebar contents
st.sidebar.header("Filter Data")
gender_filter = st.sidebar.selectbox(
    "Select Gender", ["All"] + sorted(data["Gender"].dropna().unique().tolist())
)
parental_involvement = st.sidebar.multiselect(
    "Select Parental Involvement", data["Parental_Involvement"].unique()
)
access_to_resources = st.sidebar.multiselect(
    "Select Access to Resources", data["Access_to_Resources"].unique()
)
motivation_level = st.sidebar.multiselect(
    "Select Motivation Level", data["Motivation_Level"].unique()
)
# filtering data with dynamic updates
filtered_data = data.copy()
if gender_filter != "All":
    filtered_data = filtered_data[filtered_data["Gender"] == gender_filter]
if parental_involvement:
    filtered_data = filtered_data[
        filtered_data["Parental_Involvement"].isin(parental_involvement)
    ]
if access_to_resources:
    filtered_data = filtered_data[
        filtered_data["Access_to_Resources"].isin(access_to_resources)
    ]
if motivation_level:
    filtered_data = filtered_data[
        filtered_data["Motivation_Level"].isin(motivation_level)
    ]
# metrics
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Total Students", filtered_data["Exam_Score"].count())
with c2:
    avg_attendance = filtered_data["Attendance"].mean()
    st.metric(
        "Average Attendance Score",
        f"{avg_attendance:.2f}" if pd.notna(avg_attendance) else "N/A",
    )
with c3:
    avg_exam_score = filtered_data["Exam_Score"].mean()
    st.metric(
        "Average Exam Score",
        f"{avg_exam_score:.2f}" if pd.notna(avg_exam_score) else "N/A",
    )
with c4:
    avg_study_hours = filtered_data["Hours_Studied"].mean()
    st.metric(
        "Average Study Hours",
        f"{avg_study_hours:.2f}" if pd.notna(avg_study_hours) else "N/A",
    )

with st.expander("Show Student Statistics"):
    st.write(filtered_data.describe())
graphs_tab, crud_tab = st.tabs(["Graphs and Download", "CRUD Operations"])

with graphs_tab:
    st.markdown("## Visualizing the data")
    with st.container():
        c1, c2 = st.columns(2)
        with c1:
            if not filtered_data.empty:
                fig, ax = plt.subplots(figsize=(5, 5))
                gender_scores = filtered_data.groupby("Gender")["Exam_Score"].mean()
                ax.bar(gender_scores.index, gender_scores.values)
                ax.set_title("Average Exam Score based on Gender")
                ax.set_xlabel("Gender")
                ax.set_ylabel("Average Exam Score")
                st.pyplot(fig)
                plt.close(fig)
        with c2:
            if not filtered_data.empty:
                fig, ax = plt.subplots(figsize=(5, 5))
                category_counts = filtered_data["Performance_category"].value_counts()
                ax.pie(
                    category_counts.values,
                    labels=category_counts.index,
                    autopct="%1.1f%%",
                )
                ax.set_title("Distribution of Students across Performance Categories")
                st.pyplot(fig)
                plt.close(fig)
    with st.container():
        c1, c2 = st.columns(2)
        with c1:
            if not filtered_data.empty:
                fig, ax = plt.subplots(figsize=(5, 5))
                ax.hist(filtered_data["Exam_Score"], bins=10, color="blue", alpha=0.7)
                ax.set_title("Distribution of Exam Scores")
                ax.set_xlabel("Exam Score")
                ax.set_ylabel("Frequency")
                st.pyplot(fig)
                plt.close(fig)
        with c2:
            if not filtered_data.empty:
                fig, ax = plt.subplots(figsize=(5, 5))
                ax.scatter(
                    filtered_data["Hours_Studied"],
                    filtered_data["Exam_Score"],
                    color="green",
                    alpha=0.7,
                )
                ax.set_title("Exam Score vs Hours Studied")
                ax.set_xlabel("Hours Studied")
                ax.set_ylabel("Exam Score")
                st.pyplot(fig)
                plt.close(fig)

    st.subheader("Average Exam Score by Parental Involvement")
    comparison = (
        filtered_data.groupby("Parental_Involvement")["Exam_Score"]
        .agg(Average_Exam_Score="mean", Student_Count="count")
        .reindex(["Low", "Medium", "High"])
        .dropna(subset=["Average_Exam_Score"])
        .reset_index()
    )
    comparison["Average_Exam_Score"] = comparison["Average_Exam_Score"].round(2)
    st.dataframe(comparison, hide_index=True, width="stretch")

    st.download_button(
        "Download the filtered CSV file",
        data=filtered_data.to_csv(index=False).encode("utf-8"),
        file_name="data.csv",
        mime="text/csv",
    )

with crud_tab:
    st.subheader("Create a student")
    with st.form("create_student_form"):
        new_gender = st.selectbox(
            "Gender", sorted(data["Gender"].dropna().unique().tolist())
        )
        hours, attendance, exam_score = st.columns(3)
        with hours:
            new_hours = st.number_input("Hours Studied", min_value=0, step=1)
        with attendance:
            new_attendance = st.number_input(
                "Attendance", min_value=0, max_value=100, step=1
            )
        with exam_score:
            new_exam_score = st.number_input("Exam Score", min_value=0, step=1)

        create_submitted = st.form_submit_button("Add Student")
        if create_submitted:
            new_student = {
                "Gender": new_gender,
                "Hours_Studied": int(new_hours),
                "Attendance": int(new_attendance),
                "Exam_Score": int(new_exam_score),
                "Parental_Involvement": "High",
                "Access_to_Resources": "High",
                "Extracurricular_Activities": "Yes",
                "Sleep_Hours": 7,
                "Previous_Scores": 88,
                "Motivation_Level": "Low",
                "Internet_Access": "Yes",
                "Tutoring_Sessions": 1,
                "Family_Income": "Medium",
                "Teacher_Quality": "High",
                "School_Type": "Private",
                "Peer_Influence": "Neutral",
                "Physical_Activity": 2,
                "Learning_Disabilities": "No",
                "Parental_Education_Level": "Postgraduate",
                "Distance_from_Home": "Near",
                "Score_per_Hour": 2.4286,
                "Performance_category": "Good",
            }
            columns = ", ".join(quote_identifier(column) for column in dataset_columns)
            placeholders = ", ".join("?" for _ in dataset_columns)
            execute_database(
                f"INSERT INTO student ({columns}) VALUES ({placeholders})",
                tuple(new_student[column] for column in dataset_columns),
            )
            st.session_state["crud_message"] = "Student added successfully."
            st.rerun()

    st.subheader("Read student records")
    if "crud_message" in st.session_state:
        st.success(st.session_state.pop("crud_message"))
    student_records = read_database("SELECT * FROM student ORDER BY studentID")
    st.dataframe(student_records, hide_index=True, width="stretch")

    st.subheader("Update a student")
    update_id = st.number_input(
        "Student ID to update", min_value=1, step=1, key="update_student_id"
    )
    existing_student = read_database(
        "SELECT * FROM student WHERE studentID = ?", (int(update_id),)
    )
    if existing_student.empty:
        st.info("Enter an existing student ID to edit its details.")
    else:
        student = existing_student.iloc[0]
        gender_options = sorted(data["Gender"].dropna().unique().tolist())
        current_gender = student["Gender"]
        if current_gender not in gender_options:
            gender_options.append(current_gender)
        with st.form(f"update_student_form_{int(update_id)}"):
            updated_gender = st.selectbox(
                "Gender",
                gender_options,
                index=gender_options.index(current_gender),
                key=f"update_gender_{int(update_id)}",
            )
            updated_hours = st.number_input(
                "Hours Studied",
                min_value=0,
                step=1,
                value=int(student["Hours_Studied"]),
                key=f"update_hours_{int(update_id)}",
            )
            updated_attendance = st.number_input(
                "Attendance",
                min_value=0,
                max_value=100,
                step=1,
                value=int(student["Attendance"]),
                key=f"update_attendance_{int(update_id)}",
            )
            updated_exam_score = st.number_input(
                "Exam Score",
                min_value=0,
                step=1,
                value=int(student["Exam_Score"]),
                key=f"update_exam_score_{int(update_id)}",
            )
            update_submitted = st.form_submit_button("Update Student")
            if update_submitted:
                execute_database(
                    """
                    UPDATE student
                    SET Gender = ?, Hours_Studied = ?, Attendance = ?,
                        Exam_Score = ?
                    WHERE studentID = ?
                    """,
                    (
                        updated_gender,
                        int(updated_hours),
                        int(updated_attendance),
                        int(updated_exam_score),
                        int(update_id),
                    ),
                )
                st.session_state["crud_message"] = "Student updated successfully."
                st.rerun()

    st.subheader("Delete a student")
    with st.form("delete_student_form"):
        delete_id = st.number_input(
            "Student ID to delete", min_value=1, step=1, key="delete_student_id"
        )
        delete_submitted = st.form_submit_button("Delete Student")
        if delete_submitted:
            deleted_rows = execute_database(
                "DELETE FROM student WHERE studentID = ?", (int(delete_id),)
            )
            if deleted_rows:
                st.session_state["crud_message"] = "Student deleted successfully."
                st.rerun()
            else:
                st.warning("No student found with that ID.")

    st.subheader("Search by student ID")
    with st.form("search_student_form"):
        search_id = st.number_input(
            "Student ID to search", min_value=1, step=1, key="search_student_id"
        )
        search_submitted = st.form_submit_button("Search")
    if search_submitted:
        search_result = read_database(
            "SELECT * FROM student WHERE studentID = ?", (int(search_id),)
        )
        if search_result.empty:
            st.warning("No student found with that ID.")
        else:
            st.dataframe(search_result, hide_index=True, width="stretch")
