import json, os, tempfile, threading, unittest, urllib.request
from datetime import date, timedelta
from urllib.parse import urlencode
from src.alloctrack import database, services
from src.alloctrack.app import AllocTrackHandler
from src.alloctrack.scripts.init_db import init_db
from src.alloctrack.reports.project_completion_report import generate_report as generate_project_completion_report
from http.server import ThreadingHTTPServer

class TestAllocTrackEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_file = os.path.join(self.tmpdir.name, "test_alloctrack.db")
        database.DB_PATH = self.db_file
        init_db(db_path=self.db_file, seed=True)

    def tearDown(self):
        self.tmpdir.cleanup()

    def start_http_server(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), AllocTrackHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{port}"

    def post_form(self, base_url, route, form):
        request = urllib.request.Request(
            f"{base_url}{route}",
            data=urlencode(form).encode("utf-8"),
            method="POST",
        )
        return urllib.request.urlopen(request)

    def test_01_register_learner(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("INSERT INTO learners (full_name, email, batch, skills, attendance_pct, assessment_score, status, created_at) VALUES ('Kabir Mehta', 'kabir.test@example.org', '6:00 PM - 7:30 PM', 'Python, SQL', 89.0, 82.0, 'Active', '2026-11-28')")
        conn.commit()
        cur.execute("SELECT full_name FROM learners WHERE email = 'kabir.test@example.org'")
        self.assertEqual(cur.fetchone()["full_name"], "Kabir Mehta")
        conn.close()

    def test_02_add_project(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("INSERT INTO projects (code, title, description, category, difficulty, max_slots, availability, required_skill, created_at) VALUES ('PRJ-99', 'Invoice Reconciler', 'Automated reconciliation', 'Python & SQL', 'Intermediate', 2, 'Available', 'Python', '2026-11-28')")
        conn.commit()
        cur.execute("SELECT max_slots FROM projects WHERE code = 'PRJ-99'")
        self.assertEqual(cur.fetchone()["max_slots"], 2)
        conn.close()

    def test_03_check_eligibility_pass_and_fail(self):
        self.assertTrue(services.evaluate_eligibility(3, 1, db_path=self.db_file)["eligible"])
        self.assertFalse(services.evaluate_eligibility(5, 1, db_path=self.db_file)["eligible"])

    def test_04_allocate_eligible_learner(self):
        ok, _, alloc_id = services.allocate_project(3, 1, (date.today() + timedelta(days=7)).isoformat(), db_path=self.db_file)
        self.assertTrue(ok and alloc_id is not None)

    def test_05_reject_ineligible_allocation(self):
        ok, _, alloc_id = services.allocate_project(5, 1, (date.today() + timedelta(days=7)).isoformat(), db_path=self.db_file)
        self.assertFalse(ok)
        self.assertIsNone(alloc_id)

    def test_06_prevent_duplicate_active_allocation(self):
        ok, msg, _ = services.allocate_project(1, 2, (date.today() + timedelta(days=7)).isoformat(), db_path=self.db_file)
        self.assertFalse(ok)
        self.assertIn("Duplicate active allocation blocked", msg)

    def test_07_create_milestone(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("INSERT INTO milestones (allocation_id, title, description, due_date, status) VALUES (2, 'Unit Tests', 'Add coverage', ?, 'Pending')", ((date.today() + timedelta(days=3)).isoformat(),))
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM milestones WHERE allocation_id = 2")
        self.assertEqual(cur.fetchone()[0], 4)
        conn.close()

    def test_08_update_milestone_and_completion_calc(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("UPDATE milestones SET status = 'Completed' WHERE allocation_id = 1")
        conn.commit()
        conn.close()
        self.assertEqual(services.recalculate_allocation_progress(1, db_path=self.db_file), 100.0)

    def test_09_save_submission_link(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("UPDATE allocations SET submission_link = 'https://github.com/demo/priya-prj40', submission_date = '2026-11-28' WHERE allocation_id = 2")
        conn.commit()
        cur.execute("SELECT submission_link FROM allocations WHERE allocation_id = 2")
        self.assertEqual(cur.fetchone()[0], "https://github.com/demo/priya-prj40")
        conn.close()

    def test_10_record_reviewer_feedback(self):
        conn = database.get_connection(self.db_file)
        cur = conn.cursor()
        cur.execute("INSERT INTO reviews (allocation_id, reviewer_name, feedback, rating, review_status, review_date) VALUES (2, 'QA Lead', 'Great SQL design', 5, 'Approved', '2026-11-28')")
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM reviews WHERE allocation_id = 2")
        self.assertEqual(cur.fetchone()[0], 1)
        conn.close()

    def test_11_identify_overdue_milestones(self):
        overdue = services.get_overdue_milestones(db_path=self.db_file)
        self.assertGreaterEqual(len(overdue), 1)
        self.assertEqual(overdue[0]["title"], "Reorder Alert Logic")

    def test_13_update_milestone_due_date(self):
        conn = database.get_connection(self.db_file)
        milestone_id = conn.execute("SELECT milestone_id FROM milestones ORDER BY milestone_id LIMIT 1").fetchone()[0]
        conn.close()
        new_due_date = (date.today() + timedelta(days=14)).isoformat()

        self.assertTrue(services.update_milestone_due_date(milestone_id, new_due_date, db_path=self.db_file))

        conn = database.get_connection(self.db_file)
        saved_due_date = conn.execute("SELECT due_date FROM milestones WHERE milestone_id = ?", (milestone_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(saved_due_date, new_due_date)

    def test_12_live_http_server_routes_and_csv(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), AllocTrackHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            for route in ["/", "/learners", "/projects", "/allocations", "/delivery", "/reports", "/static/style.css"]:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}") as resp:
                    page = resp.read().decode("utf-8")
                    self.assertEqual(resp.status, 200)
                    if route == "/delivery":
                        self.assertIn('action="/milestones/due-date"', page)
                    if route == "/reports":
                        for report_title in ["Project Completion Summary", "Overdue Milestone Report",
                                             "Allocation & Submission Register", "Learner-Wise Progress Report",
                                             "Milestone Status Report", "Reviewer Feedback Report"]:
                            self.assertIn(report_title, page)

            csv_exports = {
                "allocations": "Allocation ID,Learner,Email",
                "overdue": "Milestone ID,Allocation ID,Learner",
                "completion": "Code,Title,Availability",
                "learners": "Learner ID,Name,Email",
                "milestones": "Milestone ID,Learner,Project Code",
                "reviews": "Review ID,Learner,Project Code",
            }
            for report_type, expected_header in csv_exports.items():
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/reports/export/{report_type}"
                ) as csv_resp:
                    self.assertEqual(csv_resp.status, 200)
                    self.assertIn(expected_header, csv_resp.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()

    def test_14_complete_ui_workflow_and_refresh(self):
        base_url = self.start_http_server()

        with self.post_form(base_url, "/learners", {
            "full_name": "UI Workflow Learner",
            "email": "ui.workflow@example.org",
            "batch": "6:00 PM - 7:30 PM",
            "skills": "Python, SQL",
            "attendance_pct": "92",
            "assessment_score": "88",
            "status": "Active",
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        learner_id = conn.execute("SELECT learner_id FROM learners WHERE email = ?", ("ui.workflow@example.org",)).fetchone()[0]
        conn.close()

        with self.post_form(base_url, "/projects", {
            "code": "UI-PRJ-01",
            "title": "UI Workflow Project",
            "description": "Project created through the catalogue form",
            "category": "Python & SQL",
            "difficulty": "Intermediate",
            "max_slots": "2",
            "availability": "Available",
            "required_skill": "Python",
        }) as response:
            self.assertEqual(response.status, 200)
        with self.post_form(base_url, "/projects", {
            "code": "UI-PRJ-02",
            "title": "Second UI Project",
            "description": "Used to check duplicate allocation blocking",
            "category": "Python & SQL",
            "difficulty": "Intermediate",
            "max_slots": "2",
            "availability": "Available",
            "required_skill": "Python",
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        project_id = conn.execute("SELECT project_id FROM projects WHERE code = ?", ("UI-PRJ-01",)).fetchone()[0]
        second_project_id = conn.execute("SELECT project_id FROM projects WHERE code = ?", ("UI-PRJ-02",)).fetchone()[0]
        conn.close()

        with self.post_form(base_url, "/allocations", {
            "action": "update_rules",
            "rule_name": "UI Workflow Rule",
            "min_attendance": "75",
            "min_score": "60",
            "required_status": "Active",
            "enforce_skill_match": "1",
            "allow_multiple_active": "0",
        }) as response:
            self.assertEqual(response.status, 200)

        eligibility_url = f"{base_url}/api/check-eligibility?learner_id={learner_id}&project_id={project_id}"
        with urllib.request.urlopen(eligibility_url) as response:
            self.assertTrue(json.loads(response.read().decode("utf-8"))["eligible"])
        due_date = (date.today() + timedelta(days=7)).isoformat()

        with self.post_form(base_url, "/learners", {
            "full_name": "UI Ineligible Learner",
            "email": "ui.ineligible@example.org",
            "batch": "6:00 PM - 7:30 PM",
            "skills": "Python",
            "attendance_pct": "65",
            "assessment_score": "90",
            "status": "Active",
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        ineligible_id = conn.execute("SELECT learner_id FROM learners WHERE email = ?", ("ui.ineligible@example.org",)).fetchone()[0]
        conn.close()
        ineligible_url = f"{base_url}/api/check-eligibility?learner_id={ineligible_id}&project_id={project_id}"
        with urllib.request.urlopen(ineligible_url) as response:
            self.assertFalse(json.loads(response.read().decode("utf-8"))["eligible"])
        with self.post_form(base_url, "/allocations", {
            "action": "allocate", "learner_id": str(ineligible_id),
            "project_id": str(project_id), "due_date": due_date,
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM allocations WHERE learner_id = ?", (ineligible_id,)).fetchone()[0], 0)
        conn.close()

        with self.post_form(base_url, "/allocations", {
            "action": "allocate", "learner_id": str(learner_id),
            "project_id": str(project_id), "due_date": due_date,
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        allocation_id = conn.execute(
            "SELECT allocation_id FROM allocations WHERE learner_id = ? AND project_id = ? ORDER BY allocation_id DESC LIMIT 1",
            (learner_id, project_id),
        ).fetchone()[0]
        conn.close()

        with self.post_form(base_url, "/allocations", {
            "action": "allocate", "learner_id": str(learner_id),
            "project_id": str(second_project_id), "due_date": due_date,
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        active_count = conn.execute("SELECT COUNT(*) FROM allocations WHERE learner_id = ? AND status = 'Active'", (learner_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(active_count, 1)

        with self.post_form(base_url, "/projects/availability", {
            "project_id": str(second_project_id), "availability": "Archived",
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        second_project_status = conn.execute("SELECT availability FROM projects WHERE project_id = ?", (second_project_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(second_project_status, "Archived")

        with self.post_form(base_url, "/milestones/add", {
            "allocation_id": str(allocation_id), "title": "UI Milestone",
            "description": "Created through the UI", "due_date": due_date,
        }) as response:
            self.assertEqual(response.status, 200)
        conn = database.get_connection(self.db_file)
        milestone_id = conn.execute("SELECT milestone_id FROM milestones WHERE title = ?", ("UI Milestone",)).fetchone()[0]
        conn.close()

        overdue_date = (date.today() - timedelta(days=1)).isoformat()
        with self.post_form(base_url, "/milestones/due-date", {
            "milestone_id": str(milestone_id), "due_date": overdue_date,
        }) as response:
            self.assertEqual(response.status, 200)
        with self.post_form(base_url, "/milestones/status", {
            "milestone_id": str(milestone_id), "status": "In Progress",
        }) as response:
            self.assertEqual(response.status, 200)
        overdue = services.get_overdue_milestones(db_path=self.db_file)
        self.assertIn(milestone_id, [row["milestone_id"] for row in overdue])

        with self.post_form(base_url, "/milestones/status", {
            "milestone_id": str(milestone_id), "status": "Completed",
        }) as response:
            self.assertEqual(response.status, 200)

        submission_link = "https://example.org/ui-workflow-project"
        submission_date = date.today().isoformat()
        with self.post_form(base_url, "/submissions/save", {
            "allocation_id": str(allocation_id), "submission_link": submission_link,
            "submission_date": submission_date,
        }) as response:
            self.assertEqual(response.status, 200)

        for review_status in ["Changes Requested", "Approved"]:
            with self.post_form(base_url, "/reviews/add", {
                "allocation_id": str(allocation_id), "reviewer_name": "UI Reviewer",
                "feedback": f"Feedback: {review_status}", "rating": "5",
                "review_status": review_status,
            }) as response:
                self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        allocation = conn.execute(
            "SELECT status, completion_pct, submission_link, submission_date FROM allocations WHERE allocation_id = ?",
            (allocation_id,),
        ).fetchone()
        review_statuses = [row[0] for row in conn.execute(
            "SELECT review_status FROM reviews WHERE allocation_id = ? ORDER BY review_id", (allocation_id,)
        ).fetchall()]
        conn.close()
        self.assertEqual(allocation["status"], "Completed")
        self.assertEqual(allocation["completion_pct"], 100.0)
        self.assertEqual(allocation["submission_link"], submission_link)
        self.assertEqual(allocation["submission_date"], submission_date)
        self.assertEqual(review_statuses, ["Changes Requested", "Approved"])

        with urllib.request.urlopen(f"{base_url}/reports") as response:
            report_page = response.read().decode("utf-8")
        self.assertIn("UI Workflow Project", report_page)
        self.assertIn("100.0%", report_page)
        self.assertIn("UI Milestone", report_page)
        self.assertIn("UI Reviewer", report_page)

        with urllib.request.urlopen(f"{base_url}/") as response:
            dashboard_page = response.read().decode("utf-8")
        self.assertIn("Project Allocations", dashboard_page)
        self.assertIn("Learner-Wise Project Progress Tracker", dashboard_page)
        self.assertIn("UI Workflow Learner", dashboard_page)

        with urllib.request.urlopen(f"{base_url}/learners") as response:
            self.assertIn("UI Workflow Learner", response.read().decode("utf-8"))
        with urllib.request.urlopen(f"{base_url}/projects") as response:
            project_page = response.read().decode("utf-8")
        self.assertIn("UI Workflow Project", project_page)
        self.assertIn("Archived", project_page)
        with urllib.request.urlopen(f"{base_url}/allocations") as response:
            self.assertIn("UI Workflow Learner", response.read().decode("utf-8"))
        with urllib.request.urlopen(f"{base_url}/delivery") as response:
            delivery_page = response.read().decode("utf-8")
        self.assertIn(submission_link, delivery_page)
        self.assertIn("Feedback: Approved", delivery_page)
        self.assertIn("Feedback: Changes Requested", delivery_page)

        conn = database.get_connection(self.db_file)
        project_summary = next(
            row for row in generate_project_completion_report(conn)
            if row["project_id"] == project_id
        )
        conn.close()
        self.assertEqual(project_summary["total_allocated"], 1)
        self.assertEqual(project_summary["completed_count"], 1)
        self.assertEqual(project_summary["avg_progress"], 100.0)

    def test_15_edit_learner_through_ui_and_refresh(self):
        base_url = self.start_http_server()

        with urllib.request.urlopen(f"{base_url}/learners") as response:
            directory_page = response.read().decode("utf-8")
        self.assertIn("/learners/edit?learner_id=1", directory_page)

        with urllib.request.urlopen(f"{base_url}/learners/edit?learner_id=1") as response:
            edit_page = response.read().decode("utf-8")
        self.assertIn('value="Aarav Sharma"', edit_page)
        self.assertIn('value="aarav.sharma.demo@example.org"', edit_page)

        with self.post_form(base_url, "/learners/update", {
            "learner_id": "1",
            "full_name": "Aarav Sharma Updated",
            "email": "aarav.updated@example.org",
            "batch": "Weekend Batch",
            "skills": "Python, SQL, Testing",
            "attendance_pct": "96",
            "assessment_score": "91",
            "status": "Inactive",
        }) as response:
            self.assertEqual(response.status, 200)

        with urllib.request.urlopen(f"{base_url}/learners") as response:
            refreshed_page = response.read().decode("utf-8")
        self.assertIn("Aarav Sharma Updated", refreshed_page)
        self.assertIn("aarav.updated@example.org", refreshed_page)
        self.assertIn("Python, SQL, Testing", refreshed_page)

        conn = database.get_connection(self.db_file)
        learner = conn.execute(
            "SELECT full_name, email, batch, skills, attendance_pct, assessment_score, status FROM learners WHERE learner_id = 1"
        ).fetchone()
        conn.close()
        self.assertEqual(learner["full_name"], "Aarav Sharma Updated")
        self.assertEqual(learner["email"], "aarav.updated@example.org")
        self.assertEqual(learner["batch"], "Weekend Batch")
        self.assertEqual(learner["skills"], "Python, SQL, Testing")
        self.assertEqual(learner["attendance_pct"], 96.0)
        self.assertEqual(learner["assessment_score"], 91.0)
        self.assertEqual(learner["status"], "Inactive")

    def test_16_delete_learner_through_ui_cascades_related_records(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/learners") as response:
            directory = response.read().decode("utf-8")
        self.assertIn("/learners/delete", directory)
        self.assertIn("all linked allocations, milestones, and reviews", directory)

        conn = database.get_connection(self.db_file)
        allocation_ids = [row[0] for row in conn.execute(
            "SELECT allocation_id FROM allocations WHERE learner_id = 1"
        ).fetchall()]
        self.assertTrue(allocation_ids)
        conn.close()

        with self.post_form(base_url, "/learners/delete", {"learner_id": "1"}) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("Learner and linked records deleted", response.read().decode("utf-8"))

        conn = database.get_connection(self.db_file)
        self.assertIsNone(conn.execute("SELECT learner_id FROM learners WHERE learner_id = 1").fetchone())
        for allocation_id in allocation_ids:
            self.assertIsNone(conn.execute("SELECT allocation_id FROM allocations WHERE allocation_id = ?", (allocation_id,)).fetchone())
            self.assertIsNone(conn.execute("SELECT milestone_id FROM milestones WHERE allocation_id = ?", (allocation_id,)).fetchone())
            self.assertIsNone(conn.execute("SELECT review_id FROM reviews WHERE allocation_id = ?", (allocation_id,)).fetchone())
        conn.close()

    def test_17_edit_allocation_due_date_through_ui(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/allocations") as response:
            register = response.read().decode("utf-8")
        self.assertIn("/allocations/edit?allocation_id=1", register)

        with urllib.request.urlopen(f"{base_url}/allocations/edit?allocation_id=1") as response:
            edit_page = response.read().decode("utf-8")
        self.assertIn('name="due_date"', edit_page)
        self.assertIn("Aarav Sharma", edit_page)

        new_due_date = (date.today() + timedelta(days=21)).isoformat()
        with self.post_form(base_url, "/allocations/update-due-date", {
            "allocation_id": "1", "due_date": new_due_date,
        }) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("Allocation due date updated", response.read().decode("utf-8"))

        with urllib.request.urlopen(f"{base_url}/allocations") as response:
            refreshed_register = response.read().decode("utf-8")
        self.assertIn(new_due_date, refreshed_register)
        conn = database.get_connection(self.db_file)
        saved_date = conn.execute("SELECT due_date FROM allocations WHERE allocation_id = 1").fetchone()[0]
        conn.close()
        self.assertEqual(saved_date, new_due_date)

    def test_18_edit_milestone_details_through_ui(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/delivery") as response:
            delivery = response.read().decode("utf-8")
        self.assertIn("/milestones/edit?milestone_id=1", delivery)
        self.assertIn('class="badge badge-amber"', delivery)

        with urllib.request.urlopen(f"{base_url}/milestones/edit?milestone_id=1") as response:
            edit_page = response.read().decode("utf-8")
        self.assertIn('name="title"', edit_page)
        self.assertIn('name="description"', edit_page)

        new_due_date = (date.today() + timedelta(days=14)).isoformat()
        with self.post_form(base_url, "/milestones/update", {
            "milestone_id": "1", "title": "Updated schema milestone",
            "description": "Updated scope", "due_date": new_due_date,
            "status": "In Progress",
        }) as response:
            self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        milestone = conn.execute(
            "SELECT title, description, due_date, status FROM milestones WHERE milestone_id = 1"
        ).fetchone()
        allocation = conn.execute(
            "SELECT completion_pct, status FROM allocations WHERE allocation_id = 1"
        ).fetchone()
        conn.close()
        self.assertEqual(tuple(milestone), ("Updated schema milestone", "Updated scope", new_due_date, "In Progress"))
        self.assertEqual(allocation["status"], "Active")
        self.assertGreaterEqual(allocation["completion_pct"], 0)

    def test_19_edit_review_through_ui_and_sync_completion(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/delivery") as response:
            delivery = response.read().decode("utf-8")
        self.assertIn("/reviews/edit?review_id=1", delivery)

        with urllib.request.urlopen(f"{base_url}/reviews/edit?review_id=1") as response:
            edit_page = response.read().decode("utf-8")
        self.assertIn('name="feedback"', edit_page)
        self.assertIn('name="rating"', edit_page)

        review_date = date.today().isoformat()
        with self.post_form(base_url, "/reviews/update", {
            "review_id": "1", "reviewer_name": "Updated Mentor",
            "feedback": "Approved after final checks", "rating": "5",
            "review_status": "Approved", "review_date": review_date,
        }) as response:
            self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        review = conn.execute(
            "SELECT reviewer_name, feedback, rating, review_status, review_date FROM reviews WHERE review_id = 1"
        ).fetchone()
        allocation = conn.execute(
            "SELECT status, completion_pct FROM allocations WHERE allocation_id = 1"
        ).fetchone()
        conn.close()
        self.assertEqual(tuple(review), ("Updated Mentor", "Approved after final checks", 5, "Approved", review_date))
        self.assertEqual(allocation["status"], "Completed")
        self.assertEqual(allocation["completion_pct"], 100.0)

    def test_20_cancel_allocation_frees_slot_and_keeps_history(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/allocations") as response:
            page = response.read().decode("utf-8")
        self.assertIn('action="/allocations/cancel"', page)

        with self.post_form(base_url, "/allocations/cancel", {"allocation_id": "1"}) as response:
            self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        allocation = conn.execute("SELECT status FROM allocations WHERE allocation_id = 1").fetchone()
        milestone_count = conn.execute("SELECT COUNT(*) FROM milestones WHERE allocation_id = 1").fetchone()[0]
        conn.close()
        self.assertEqual(allocation["status"], "Dropped")
        self.assertGreater(milestone_count, 0)

    def test_21_delete_allocation_cascades_delivery_records(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/allocations") as response:
            page = response.read().decode("utf-8")
        self.assertIn('action="/allocations/delete"', page)

        with self.post_form(base_url, "/allocations/delete", {"allocation_id": "1"}) as response:
            self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        self.assertIsNone(conn.execute("SELECT allocation_id FROM allocations WHERE allocation_id = 1").fetchone())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM milestones WHERE allocation_id = 1").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM reviews WHERE allocation_id = 1").fetchone()[0], 0)
        conn.close()

    def test_22_delete_project_only_without_allocation_history(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/projects") as response:
            page = response.read().decode("utf-8")
        self.assertIn('action="/projects/delete"', page)
        self.assertIn("Archive via Edit", page)

        with self.post_form(base_url, "/projects/delete", {"project_id": "3"}) as response:
            self.assertEqual(response.status, 200)
        with self.post_form(base_url, "/projects/delete", {"project_id": "1"}) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("allocation history", response.read().decode("utf-8"))

        conn = database.get_connection(self.db_file)
        self.assertIsNone(conn.execute("SELECT project_id FROM projects WHERE project_id = 3").fetchone())
        self.assertIsNotNone(conn.execute("SELECT project_id FROM projects WHERE project_id = 1").fetchone())
        conn.close()

    def test_23_delete_milestone_and_review_through_ui(self):
        base_url = self.start_http_server()
        with urllib.request.urlopen(f"{base_url}/delivery") as response:
            page = response.read().decode("utf-8")
        self.assertIn('action="/milestones/delete"', page)
        self.assertIn('action="/reviews/delete"', page)

        with self.post_form(base_url, "/milestones/delete", {"milestone_id": "1"}) as response:
            self.assertEqual(response.status, 200)
        with self.post_form(base_url, "/reviews/delete", {"review_id": "1"}) as response:
            self.assertEqual(response.status, 200)

        conn = database.get_connection(self.db_file)
        self.assertIsNone(conn.execute("SELECT milestone_id FROM milestones WHERE milestone_id = 1").fetchone())
        self.assertIsNone(conn.execute("SELECT review_id FROM reviews WHERE review_id = 1").fetchone())
        conn.close()

if __name__ == "__main__":
    unittest.main(verbosity=2)
