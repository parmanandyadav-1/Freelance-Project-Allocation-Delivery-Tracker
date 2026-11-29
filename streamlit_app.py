"""Streamlit UI for Freelance Project Allocation & Delivery Tracker."""

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
import os

import streamlit as st

from src.alloctrack.database import DB_PATH, get_connection
from src.alloctrack.reports import (
    generate_allocation_register_report,
    generate_learner_management_report,
    generate_milestone_report,
    generate_overdue_milestone_report,
    generate_project_completion_report,
    generate_review_report,
)
from src.alloctrack.repository import (
    allocation_repository as allocation_repo,
    learner_repository as learner_repo,
    milestone_repository as milestone_repo,
    project_repository as project_repo,
    reviews_repository as reviews_repo,
)
from src.alloctrack.scripts.init_db import init_db
from src.alloctrack.services import (
    add_milestone,
    add_review,
    allocate_project,
    cancel_allocation,
    delete_allocation,
    delete_learner,
    delete_milestone,
    delete_project,
    delete_review,
    evaluate_eligibility,
    get_active_rule,
    register_learner,
    save_submission,
    toggle_learner_status,
    update_allocation_details,
    update_eligibility_rule,
    update_learner,
    update_milestone,
    update_project_catalog,
    update_review,
)


st.set_page_config(
    page_title="Freelance Project Allocation & Delivery Tracker",
    page_icon="📋",
    layout="wide",
)


def rows(query):
    """Fetch query results as dictionaries and always close the connection."""
    conn = get_connection()
    try:
        result = query(conn)
        return [asdict(row) if is_dataclass(row) else dict(row) for row in result]
    finally:
        conn.close()


def learners():
    return rows(learner_repo.list_all)


def projects():
    return rows(project_repo.list_catalog)


def allocations():
    return rows(allocation_repo.list_for_management)


def milestones():
    return rows(milestone_repo.list_with_learner_and_project)


def reviews():
    return rows(reviews_repo.list_with_learner_and_project)


def label_allocation(item):
    return f"#{item['allocation_id']} · {item['learner_name']} · {item['project_code']} {item['project_title']}"


def show_message(result, success="Saved."):
    if isinstance(result, tuple):
        ok, message = result
        (st.success if ok else st.error)(message)
        return ok
    elif result:
        st.success(success)
        return True
    else:
        st.error("The requested change could not be completed.")
        return False


def dashboard():
    st.title("Dashboard")
    learner_rows = learners()
    project_rows = projects()
    allocation_rows = allocations()
    overdue = generate_overdue_milestone_report()
    active = sum(item["status"] == "Active" for item in allocation_rows)
    complete = sum(item["status"] == "Completed" for item in allocation_rows)
    a, b, c, d, e = st.columns(5)
    a.metric("Learners", len(learner_rows))
    b.metric("Projects", len(project_rows))
    c.metric("Active allocations", active)
    d.metric("Completed allocations", complete)
    e.metric("Overdue milestones", len(overdue))
    st.subheader("Recent allocations")
    st.dataframe(allocation_rows, use_container_width=True, hide_index=True)
    st.subheader("Learner progress")
    conn = get_connection()
    try:
        progress = generate_learner_management_report(conn)
    finally:
        conn.close()
    st.dataframe(progress, use_container_width=True, hide_index=True)


def learner_page():
    st.title("Learners")
    with st.expander("Register learner", expanded=False):
        with st.form("register_learner"):
            name = st.text_input("Full name")
            email = st.text_input("Email")
            batch = st.text_input("Batch", "6:00 PM - 7:30 PM")
            skills = st.text_input("Skills (comma separated)")
            x, y = st.columns(2)
            attendance = x.number_input("Attendance (%)", 0.0, 100.0, 75.0)
            score = y.number_input("Assessment score", 0.0, 100.0, 60.0)
            submitted = st.form_submit_button("Register")
        if submitted:
            try:
                register_learner(name, email, batch, skills, attendance, score, "Active")
                st.success("Learner registered.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    data = learners()
    st.dataframe(data, use_container_width=True, hide_index=True)
    if not data:
        return
    selected = st.selectbox("Select learner to edit/delete", data, format_func=lambda x: f"{x['learner_id']} · {x.full_name if hasattr(x, 'full_name') else x['full_name']}")
    learner_id = selected["learner_id"]
    with st.form("edit_learner"):
        x, y = st.columns(2)
        name = x.text_input("Full name", selected["full_name"])
        email = y.text_input("Email", selected["email"])
        batch = x.text_input("Batch", selected["batch"])
        skills = y.text_input("Skills", selected["skills"])
        attendance = x.number_input("Attendance (%)", 0.0, 100.0, float(selected["attendance_pct"]))
        score = y.number_input("Assessment score", 0.0, 100.0, float(selected["assessment_score"]))
        status = st.selectbox("Status", ["Active", "Inactive"], index=["Active", "Inactive"].index(selected["status"]))
        save = st.form_submit_button("Save learner changes")
    if save:
        if show_message(update_learner(learner_id, name, email, batch, skills, attendance, score, status)):
            st.rerun()
    x, y = st.columns(2)
    if x.button("Toggle learner status"):
        if show_message(toggle_learner_status(learner_id)):
            st.rerun()
    if y.button("Delete learner", type="secondary"):
        if show_message(delete_learner(learner_id), "Learner and linked allocation history deleted."):
            st.rerun()


def project_page():
    st.title("Project Catalogue")
    with st.expander("Add project", expanded=False):
        with st.form("create_project"):
            code = st.text_input("Project code")
            title = st.text_input("Project title")
            description = st.text_area("Description and scope")
            x, y = st.columns(2)
            category = x.text_input("Category")
            difficulty = y.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
            skill = x.text_input("Required skill")
            slots = y.number_input("Maximum slots", min_value=1, value=1)
            create = st.form_submit_button("Add project")
        if create:
            conn = get_connection()
            try:
                conn.execute(
                    """INSERT INTO projects
                       (code, title, description, category, difficulty, max_slots, availability, required_skill, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, 'Available', ?, ?)""",
                    (code.strip().upper(), title.strip(), description.strip(), category.strip(), difficulty,
                     int(slots), skill.strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                )
                conn.commit()
                st.success("Project added to the catalogue.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
            finally:
                conn.close()
    data = projects()
    st.dataframe(data, use_container_width=True, hide_index=True)
    if not data:
        st.info("No projects found.")
        return
    selected = st.selectbox("Project to edit", data, format_func=lambda x: f"{x['code']} · {x['title']}")
    with st.form("edit_project"):
        category = st.text_input("Category", selected["category"])
        skill = st.text_input("Required skill", selected["required_skill"] or "")
        slots = st.number_input("Maximum slots", min_value=1, value=int(selected["max_slots"]))
        status_choices = ["Available", "Full", "Archived"]
        status = st.selectbox("Status", status_choices, index=status_choices.index(selected["availability"]))
        save = st.form_submit_button("Save project changes")
    if save:
        if show_message(update_project_catalog(selected["project_id"], category, skill, slots, status)):
            st.rerun()
    if st.button("Delete project (only if no allocation history)"):
        if show_message(delete_project(selected["project_id"])):
            st.rerun()


def allocation_page():
    st.title("Eligibility & Allocation")
    conn = get_connection()
    try:
        rule = get_active_rule(conn)
    finally:
        conn.close()
    with st.expander("Eligibility rules", expanded=False):
        with st.form("rules"):
            rule_name = st.text_input("Rule profile", rule["rule_name"])
            min_attendance = st.number_input("Minimum attendance (%)", 0.0, 100.0, float(rule["min_attendance"]))
            min_score = st.number_input("Minimum assessment score", 0.0, 100.0, float(rule["min_score"]))
            required_status = st.selectbox("Required learner status", ["Active", "Inactive"], index=["Active", "Inactive"].index(rule["required_status"]))
            skill_match = st.checkbox("Enforce project skill match", bool(rule["enforce_skill_match"]))
            multiple = st.checkbox("Allow multiple active allocations", bool(rule["allow_multiple_active"]))
            save_rule = st.form_submit_button("Save eligibility rules")
        if save_rule:
            update_eligibility_rule(rule_name, min_attendance, min_score, required_status, skill_match, multiple)
            st.success("Eligibility rules updated.")
            st.rerun()
    learners_data = learners()
    all_projects = projects()
    projects_data = [p for p in all_projects if p["availability"] != "Archived"]
    allocs = allocations()
    if learners_data and projects_data:
        with st.form("allocate"):
            learner = st.selectbox("Learner", learners_data, format_func=lambda x: f"{x['full_name']} ({x['email']})")
            project = st.selectbox("Project", projects_data, format_func=lambda x: f"{x['code']} · {x['title']} — {x['availability']}")
            due = st.date_input("Target delivery due date", value=date.today())
            check = st.form_submit_button("Check eligibility")
            allocate = st.form_submit_button("Allocate project")
        if check or allocate:
            result = evaluate_eligibility(learner["learner_id"], project["project_id"])
            (st.success if result["eligible"] else st.error)("\n".join(result["reasons"]))
            if allocate:
                ok, message, _ = allocate_project(learner["learner_id"], project["project_id"], due.isoformat())
                (st.success if ok else st.error)(message)
                st.rerun()
    st.subheader("Allocation register")
    st.dataframe(allocs, use_container_width=True, hide_index=True)
    if not allocs:
        return
    selected = st.selectbox("Allocation to manage", allocs, format_func=label_allocation)
    with st.form("edit_allocation"):
        learner_options = learners_data
        project_options = all_projects
        current_learner_idx = next((i for i, x in enumerate(learner_options) if x["learner_id"] == selected["learner_id"]), 0)
        current_project_idx = next((i for i, x in enumerate(project_options) if x["project_id"] == selected["project_id"]), 0)
        learner = st.selectbox("Learner", learner_options, index=current_learner_idx, format_func=lambda x: x["full_name"])
        project = st.selectbox("Project", project_options, index=current_project_idx, format_func=lambda x: f"{x['code']} · {x['title']}")
        allocation_date = st.date_input("Allocation date", date.fromisoformat(selected["allocation_date"]))
        due_date = st.date_input("Due date", date.fromisoformat(selected["due_date"]))
        status_map = {"In Progress": "Active", "Completed": "Completed", "Dropped": "Dropped"}
        status_label = st.selectbox("Status", list(status_map), index=list(status_map.values()).index(selected["status"]))
        link = st.text_input("Submission URL", selected["submission_link"] or "")
        sub_date = st.text_input("Submission date (YYYY-MM-DD)", selected["submission_date"] or "")
        save = st.form_submit_button("Save allocation changes")
    if save:
        ok, message = update_allocation_details(selected["allocation_id"], learner["learner_id"], project["project_id"], allocation_date.isoformat(), due_date.isoformat(), status_map[status_label], link, sub_date)
        if show_message((ok, message)):
            st.rerun()
    x, y = st.columns(2)
    if selected["status"] == "Active" and x.button("Cancel allocation (keep history)"):
        if show_message(cancel_allocation(selected["allocation_id"])):
            st.rerun()
    if y.button("Delete allocation and delivery history"):
        if show_message(delete_allocation(selected["allocation_id"])):
            st.rerun()


def delivery_page():
    st.title("Milestones, Submissions & Reviews")
    allocs = [a for a in allocations() if a["status"] == "Active"]
    if allocs:
        with st.expander("Create milestone", expanded=False):
            with st.form("create_milestone"):
                allocation = st.selectbox("Allocation", allocs, format_func=label_allocation)
                title = st.text_input("Milestone title")
                description = st.text_area("Description")
                due = st.date_input("Due date", date.today())
                submitted = st.form_submit_button("Add milestone")
            if submitted:
                try:
                    add_milestone(allocation["allocation_id"], title, description, due.isoformat())
                    st.success("Milestone created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        with st.expander("Save project submission", expanded=False):
            with st.form("save_submission"):
                allocation = st.selectbox("Allocation for submission", allocations(), format_func=label_allocation)
                link = st.text_input("GitHub / live app URL")
                submitted_on = st.date_input("Submission date", date.today())
                save = st.form_submit_button("Save submission")
            if save:
                save_submission(allocation["allocation_id"], link, submitted_on.isoformat())
                st.success("Submission saved.")
                st.rerun()
        with st.expander("Record reviewer feedback", expanded=False):
            with st.form("review"):
                allocation = st.selectbox("Allocation for review", allocations(), format_func=label_allocation)
                reviewer = st.text_input("Reviewer name", "Project Mentor")
                feedback = st.text_area("Feedback")
                rating = st.slider("Rating", 1, 5, 4)
                review_status = st.selectbox("Review status", ["In Review", "Changes Requested", "Approved"])
                save = st.form_submit_button("Submit review")
            if save:
                try:
                    add_review(allocation["allocation_id"], reviewer, feedback, rating, review_status)
                    st.success("Review recorded.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.subheader("Milestones")
    milestone_data = milestones()
    st.dataframe(milestone_data, use_container_width=True, hide_index=True)
    if milestone_data:
        selected = st.selectbox("Milestone to edit/delete", milestone_data, format_func=lambda x: f"{x['milestone_id']} · {x['title']} ({x['learner_name']})")
        with st.form("edit_milestone"):
            title = st.text_input("Title", selected["title"])
            description = st.text_area("Description", selected["description"] or "")
            due = st.date_input("Due date", date.fromisoformat(selected["due_date"]))
            status = st.selectbox("Status", ["Pending", "In Progress", "Completed"], index=["Pending", "In Progress", "Completed"].index(selected["status"]))
            save = st.form_submit_button("Save milestone")
        if save:
            if show_message(update_milestone(selected["milestone_id"], title, description, due.isoformat(), status)):
                st.rerun()
        if st.button("Delete milestone"):
            if show_message(delete_milestone(selected["milestone_id"])):
                st.rerun()
    st.subheader("Overdue milestones")
    st.dataframe(generate_overdue_milestone_report(), use_container_width=True, hide_index=True)
    st.subheader("Reviewer feedback")
    review_data = reviews()
    st.dataframe(review_data, use_container_width=True, hide_index=True)
    if review_data:
        selected_review = st.selectbox("Review to edit/delete", review_data, format_func=lambda x: f"{x['review_id']} · {x['learner_name']} ({x['review_status']})")
        with st.form("edit_review"):
            reviewer = st.text_input("Reviewer", selected_review["reviewer_name"])
            feedback = st.text_area("Feedback", selected_review["feedback"])
            rating = st.slider("Rating (1-5)", 1, 5, int(selected_review["rating"]))
            review_status = st.selectbox("Review status", ["In Review", "Changes Requested", "Approved"], index=["In Review", "Changes Requested", "Approved"].index(selected_review["review_status"]))
            review_date = st.text_input("Review date (YYYY-MM-DD)", selected_review["review_date"])
            save = st.form_submit_button("Save review")
        if save:
            if show_message(update_review(selected_review["review_id"], reviewer, feedback, rating, review_status, review_date)):
                st.rerun()
        if st.button("Delete review"):
            if show_message(delete_review(selected_review["review_id"])):
                st.rerun()


def report_page():
    st.title("Reports & Exports")
    conn = get_connection()
    try:
        reports = {
            "Learner management": generate_learner_management_report(conn),
            "Allocation register": generate_allocation_register_report(conn),
            "Project completion": generate_project_completion_report(conn),
            "Milestones": generate_milestone_report(conn),
            "Reviewer feedback": generate_review_report(conn),
        }
    finally:
        conn.close()
    reports["Overdue milestones"] = generate_overdue_milestone_report()
    for name, data in reports.items():
        st.subheader(name)
        st.dataframe(data, use_container_width=True, hide_index=True)
        st.download_button(f"Download {name} as CSV", data=_csv(data), file_name=f"{name.lower().replace(' ', '_')}.csv", mime="text/csv", key=f"download_{name}")


def _csv(data):
    import csv
    import io

    output = io.StringIO()
    if data:
        writer = csv.DictWriter(output, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    return output.getvalue()


def render_app():
    if not st.session_state.get("database_initialized"):
        # Seed demo rows only on a genuinely fresh database. In particular,
        # do not repopulate deleted learners on every Streamlit rerun.
        init_db(seed=not os.path.exists(DB_PATH))
        st.session_state.database_initialized = True
    st.sidebar.title("Freelance Project Allocation & Delivery Tracker")
    page = st.sidebar.radio("Navigation", ["Dashboard", "Learners", "Project Catalogue", "Eligibility & Allocation", "Milestones & Reviews", "Reports & Exports"])
    st.sidebar.caption("SQLite database connected")
    if page == "Dashboard":
        dashboard()
    elif page == "Learners":
        learner_page()
    elif page == "Project Catalogue":
        project_page()
    elif page == "Eligibility & Allocation":
        allocation_page()
    elif page == "Milestones & Reviews":
        delivery_page()
    else:
        report_page()


if __name__ == "__main__":
    render_app()
