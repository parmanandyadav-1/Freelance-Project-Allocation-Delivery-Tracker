"""HTTP request handler for the AllocTrack web application."""

import csv
import io
import json
import os
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler

from ..database import get_connection
from ..services import (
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
    register_learner,
    save_submission,
    toggle_learner_status,
    update_learner,
    update_allocation_due_date,
    update_allocation_details,
    update_project_catalog,
    update_milestone_due_date,
    update_eligibility_rule,
    update_milestone,
    update_review,
)
from ..reports.allocation_register_report import generate_csv_rows as allocation_csv_rows
from ..reports.learner_management_report import generate_report as learner_report
from ..reports.milestone_report import generate_report as milestone_report
from ..reports.overdue_milestone_report import generate_report as overdue_milestone_report
from ..reports.project_completion_report import generate_csv_rows as project_completion_csv_rows
from ..reports.review_report import generate_report as review_report

renderers = {}


def configure_renderers(views):
    """Attach the app's HTML render functions to this request handler module."""
    renderers.update(views)

class AllocTrackHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_html(self, html_str, status=200):
        data = html_str.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect_with_flash(self, location, msg, ftype="success"):
        q = urllib.parse.urlencode({"msg": msg, "type": ftype})
        self.send_response(303)
        self.send_header("Location", f"{location}?{q}")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        flash_msg = qs.get("msg", [None])[0]
        flash_type = qs.get("type", ["success"])[0]

        if path == "/static/style.css":
            css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "style.css")
            with open(css_path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif path == "/":
            self.send_html(renderers["render_dashboard"](flash_msg, flash_type))
        elif path == "/learners":
            self.send_html(renderers["render_learners"](flash_msg, flash_type))
        elif path == "/learners/edit":
            learner_id = int(qs.get("learner_id", [0])[0] or 0)
            page, status = renderers["render_edit_learner"](learner_id, flash_msg, flash_type)
            self.send_html(page, status)
        elif path == "/projects":
            self.send_html(renderers["render_projects"](flash_msg, flash_type))
        elif path == "/projects/edit":
            project_id = int(qs.get("project_id", [0])[0] or 0)
            page, status = renderers["render_edit_project"](project_id, flash_msg, flash_type)
            self.send_html(page, status)
        elif path == "/allocations":
            self.send_html(renderers["render_allocations"](flash_msg, flash_type))
        elif path == "/allocations/edit":
            allocation_id = int(qs.get("allocation_id", [0])[0] or 0)
            page, status = renderers["render_edit_allocation"](allocation_id, flash_msg, flash_type)
            self.send_html(page, status)
        elif path == "/delivery":
            self.send_html(renderers["render_delivery"](flash_msg, flash_type))
        elif path == "/milestones/edit":
            milestone_id = int(qs.get("milestone_id", [0])[0] or 0)
            page, status = renderers["render_edit_milestone"](milestone_id, flash_msg, flash_type)
            self.send_html(page, status)
        elif path == "/reviews/edit":
            review_id = int(qs.get("review_id", [0])[0] or 0)
            page, status = renderers["render_edit_review"](review_id, flash_msg, flash_type)
            self.send_html(page, status)
        elif path == "/reports":
            self.send_html(renderers["render_reports"]())
        elif path == "/api/check-eligibility":
            lid = int(qs.get("learner_id", [0])[0] or 0)
            pid = int(qs.get("project_id", [0])[0] or 0) or None
            res = evaluate_eligibility(lid, pid) if lid else {"eligible": False, "reasons": ["Select a learner first."]}
            payload = json.dumps(res).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif path.startswith("/reports/export/"):
            rtype = path.split("/")[-1]
            self.handle_csv_export(rtype)
        else:
            self.send_html("<h1>404 Not Found</h1>", 404)

    def handle_csv_export(self, rtype):
        conn = get_connection()
        try:
            out = io.StringIO()
            w = csv.writer(out)
            if rtype == "allocations":
                w.writerow(["Allocation ID", "Learner", "Email", "Project Code", "Project Title", "Allocation Date", "Due Date", "Status", "Completion %", "Submission Link", "Submission Date"])
                for row in allocation_csv_rows(conn):
                    row[7] = "In Progress" if row[7] == "Active" else row[7]
                    w.writerow(row)
                fname = "allocation_register_report.csv"
            elif rtype == "overdue":
                w.writerow(["Milestone ID", "Allocation ID", "Learner", "Project Code", "Title", "Due Date", "Days Overdue", "Status"])
                for m in overdue_milestone_report():
                    w.writerow([m["milestone_id"], m["allocation_id"], m["learner_name"], m["project_code"], m["title"], m["due_date"], m["days_overdue"], m["status"]])
                fname = "overdue_milestones_report.csv"
            elif rtype == "completion":
                w.writerow(["Code", "Title", "Availability", "Max Slots", "Total Assigned", "Active", "Completed", "Avg Completion %"])
                for row in project_completion_csv_rows(conn): w.writerow(row)
                fname = "project_completion_summary.csv"
            elif rtype == "learners":
                w.writerow(["Learner ID", "Name", "Email", "Batch", "Attendance %", "Score", "Status", "Assigned", "Completed", "Avg Completion %"])
                for r in learner_report(conn):
                    w.writerow([r["learner_id"], r["full_name"], r["email"], r["batch"], r["attendance_pct"],
                                r["assessment_score"], r["status"], r["assigned_projects"],
                                r["completed_projects"], r["avg_completion"]])
                fname = "learner_progress_report.csv"
            elif rtype == "milestones":
                w.writerow(["Milestone ID", "Learner", "Project Code", "Title", "Due Date", "Status"])
                for m in milestone_report(conn):
                    w.writerow([m["milestone_id"], m["learner_name"], m["project_code"], m["title"], m["due_date"], m["status"]])
                fname = "milestone_status_report.csv"
            elif rtype == "reviews":
                w.writerow(["Review ID", "Learner", "Project Code", "Reviewer", "Rating", "Status", "Feedback", "Review Date"])
                for r in review_report(conn):
                    w.writerow([r["review_id"], r["learner_name"], r["project_code"], r["reviewer_name"],
                                r["rating"], r["review_status"], r["feedback"], r["review_date"]])
                fname = "review_feedback_report.csv"
            else:
                self.send_html("<h1>404 Not Found</h1>", 404)
                return
            data = out.getvalue().encode("utf-8")
        finally:
            conn.close()

        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        form = {k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}
        path = urllib.parse.urlparse(self.path).path

        if path == "/learners":
            try:
                register_learner(
                    form["full_name"], form["email"], form.get("batch", "6:00 PM - 7:30 PM"),
                    form["skills"], form["attendance_pct"], form["assessment_score"],
                    form.get("status", "Active"),
                )
                self.redirect_with_flash("/learners", f"Learner '{form['full_name']}' registered successfully.", "success")
            except Exception as e:
                self.redirect_with_flash("/learners", f"Registration failed: {e}", "danger")

        elif path == "/learners/toggle":
            lid = int(form["learner_id"])
            updated = toggle_learner_status(lid)
            message = "Learner status updated." if updated else "Learner not found."
            self.redirect_with_flash("/learners", message, "info" if updated else "danger")

        elif path == "/learners/delete":
            learner_id = int(form["learner_id"])
            try:
                deleted = delete_learner(learner_id)
                message = "Learner and linked records deleted." if deleted else "Learner not found."
                self.redirect_with_flash("/learners", message, "success" if deleted else "danger")
            except Exception as error:
                self.redirect_with_flash("/learners", f"Learner deletion failed: {error}", "danger")

        elif path == "/learners/update":
            learner_id = int(form["learner_id"])
            try:
                updated = update_learner(
                    learner_id,
                    form["full_name"],
                    form["email"],
                    form.get("batch", ""),
                    form["skills"],
                    form["attendance_pct"],
                    form["assessment_score"],
                    form.get("status", "Active"),
                )
                if updated:
                    self.redirect_with_flash("/learners", "Learner details updated.", "success")
                else:
                    self.redirect_with_flash("/learners", "Learner not found.", "danger")
            except Exception as error:
                edit_url = f"/learners/edit?learner_id={learner_id}"
                self.redirect_with_flash(edit_url, f"Learner update failed: {error}", "danger")

        elif path == "/projects":
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("""
                    INSERT INTO projects (code, title, description, category, difficulty, max_slots, availability, required_skill, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (form["code"].strip().upper(), form["title"].strip(), form["description"].strip(),
                      form.get("category", "Python & SQL").strip(), form.get("difficulty", "Intermediate"),
                      int(form["max_slots"]), form.get("availability", "Available"), form.get("required_skill", "").strip(),
                      datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
                conn.close()
                self.redirect_with_flash("/projects", f"Project '{form['code'].upper()}' added to catalogue.", "success")
            except Exception as e:
                conn.close()
                self.redirect_with_flash("/projects", f"Error adding project: {e}", "danger")

        elif path == "/projects/availability":
            pid = int(form["project_id"])
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("UPDATE projects SET availability = ? WHERE project_id = ?", (form["availability"], pid))
            conn.commit()
            conn.close()
            self.redirect_with_flash("/projects", "Project availability updated.", "info")

        elif path == "/projects/update":
            project_id = int(form["project_id"])
            try:
                updated, message = update_project_catalog(
                    project_id, form.get("category", ""), form.get("required_skill", ""),
                    form.get("max_slots", ""), form.get("availability", ""),
                )
                self.redirect_with_flash("/projects", message, "success" if updated else "danger")
            except Exception as error:
                self.redirect_with_flash(f"/projects/edit?project_id={project_id}", f"Project update failed: {error}", "danger")

        elif path == "/projects/delete":
            project_id = int(form["project_id"])
            deleted, message = delete_project(project_id)
            self.redirect_with_flash("/projects", message, "success" if deleted else "danger")

        elif path == "/allocations":
            action = form.get("action", "allocate")
            if action == "update_rules":
                update_eligibility_rule(
                    form["rule_name"], form["min_attendance"], form["min_score"],
                    form.get("required_status", "Active"), form.get("enforce_skill_match", 0),
                    form.get("allow_multiple_active", 0),
                )
                self.redirect_with_flash("/allocations", "Eligibility rules updated.", "success")
            else:
                ok, msg, _ = allocate_project(int(form["learner_id"]), int(form["project_id"]), form["due_date"])
                self.redirect_with_flash("/allocations", msg, "success" if ok else "danger")

        elif path == "/allocations/update-due-date":
            allocation_id = int(form["allocation_id"])
            try:
                updated = update_allocation_due_date(allocation_id, form["due_date"])
                message = "Allocation due date updated." if updated else "Allocation not found."
                self.redirect_with_flash("/allocations", message, "success" if updated else "danger")
            except Exception as error:
                self.redirect_with_flash(f"/allocations/edit?allocation_id={allocation_id}", f"Allocation update failed: {error}", "danger")

        elif path == "/allocations/update":
            allocation_id = int(form["allocation_id"])
            try:
                updated, message = update_allocation_details(
                    allocation_id, form.get("learner_id", ""), form.get("project_id", ""),
                    form.get("allocation_date", ""), form.get("due_date", ""), form.get("status", ""),
                    form.get("submission_link", ""), form.get("submission_date", ""),
                )
                if updated:
                    self.redirect_with_flash("/allocations", message, "success")
                else:
                    page, status = renderers["render_edit_allocation"](
                        allocation_id, message, "danger"
                    )
                    self.send_html(page, status)
            except Exception as error:
                page, status = renderers["render_edit_allocation"](
                    allocation_id, f"Allocation update failed: {error}", "danger"
                )
                self.send_html(page, status)

        elif path == "/allocations/cancel":
            allocation_id = int(form["allocation_id"])
            cancelled, message = cancel_allocation(allocation_id)
            self.redirect_with_flash("/allocations", message, "success" if cancelled else "danger")

        elif path == "/allocations/delete":
            allocation_id = int(form["allocation_id"])
            deleted, message = delete_allocation(allocation_id)
            self.redirect_with_flash("/allocations", message, "success" if deleted else "danger")

        elif path == "/milestones/add":
            aid = int(form["allocation_id"])
            try:
                add_milestone(aid, form["title"], form.get("description", ""), form["due_date"])
                self.redirect_with_flash("/delivery", f"Milestone '{form['title']}' created.", "success")
            except Exception as error:
                self.redirect_with_flash("/delivery", f"Milestone creation failed: {error}", "danger")

        elif path == "/milestones/due-date":
            milestone_id = int(form["milestone_id"])
            updated = update_milestone_due_date(milestone_id, form["due_date"])
            message = "Milestone due date updated." if updated else "Milestone not found."
            self.redirect_with_flash("/delivery", message, "success" if updated else "danger")

        elif path == "/milestones/delete":
            milestone_id = int(form["milestone_id"])
            deleted = delete_milestone(milestone_id)
            message = "Milestone deleted and allocation progress recalculated." if deleted else "Milestone not found or allocation history is locked."
            self.redirect_with_flash("/delivery", message, "success" if deleted else "danger")

        elif path == "/milestones/update":
            milestone_id = int(form["milestone_id"])
            updated, message = update_milestone(
                milestone_id, form.get("title", ""), form.get("description", ""),
                form.get("due_date", ""), form.get("status", ""),
            )
            if updated:
                self.redirect_with_flash("/delivery", message, "success")
            else:
                page, status = renderers["render_edit_milestone"](milestone_id, message, "danger")
                self.send_html(page, status)

        elif path == "/submissions/save":
            aid = int(form["allocation_id"])
            save_submission(aid, form["submission_link"], form["submission_date"])
            self.redirect_with_flash("/delivery", "Project submission link & date saved.", "success")

        elif path == "/reviews/add":
            aid = int(form["allocation_id"])
            rstatus = form["review_status"]
            add_review(aid, form["reviewer_name"], form["feedback"], form.get("rating", 5), rstatus)
            self.redirect_with_flash("/delivery", f"Reviewer feedback saved ({rstatus}).", "success")

        elif path == "/reviews/delete":
            review_id = int(form["review_id"])
            deleted = delete_review(review_id)
            message = "Reviewer feedback deleted." if deleted else "Reviewer feedback not found."
            self.redirect_with_flash("/delivery", message, "success" if deleted else "danger")

        elif path == "/reviews/update":
            review_id = int(form["review_id"])
            updated, message = update_review(
                review_id, form.get("reviewer_name", ""), form.get("feedback", ""),
                form.get("rating", ""), form.get("review_status", ""),
                form.get("review_date", ""),
            )
            if updated:
                self.redirect_with_flash("/delivery", message, "success")
            else:
                page, status = renderers["render_edit_review"](review_id, message, "danger")
                self.send_html(page, status)
