from dataclasses import asdict
import html
from datetime import datetime, date, timedelta
from http.server import ThreadingHTTPServer
from .database import get_connection
from .scripts.init_db import init_db
from .services import (
    get_active_rule,
    evaluate_eligibility,
    get_overdue_milestones,
)
from .repository import allocation_repository as allocation_repo
from .repository import learner_repository as learner_repo
from .repository import milestone_repository as milestone_repo
from .repository import project_repository as project_repo
from .repository import reviews_repository as reviews_repo
from .reports import (
    generate_allocation_register_report,
    generate_learner_management_report,
    generate_milestone_report,
    generate_overdue_milestone_report,
    generate_project_completion_report,
    generate_review_report,
)
from .handlers.alloctrack_handler import AllocTrackHandler, configure_renderers

def esc(val):
    return html.escape(str(val if val is not None else ""))

def allocation_status_label(status):
    return "In Progress" if status == "Active" else status

def allocation_status_class(status):
    if status == "Completed":
        return "badge-green"
    if status == "Dropped":
        return "badge-gray"
    return "badge-amber"

def layout(title, subtitle, active_nav, content_html, flash_msg=None, flash_type="success"):
    overdue_count = len(get_overdue_milestones())
    badge = f'<span class="nav-badge">{overdue_count}</span>' if overdue_count > 0 else ""
    flash_html = ""
    if flash_msg:
        flash_html = f'<div class="flash-stack"><div class="alert alert-{esc(flash_type)}">{esc(flash_msg)}</div></div>'

    def nav_cls(name):
        return "nav-item active" if active_nav == name else "nav-item"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Freelance Project Allocation &amp; Delivery Tracker</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-logo">FP</div>
        <div>
          <div class="brand-title">Freelance Project Allocation &amp; Delivery Tracker</div>
          <div class="brand-sub">Learner and project management</div>
        </div>
      </div>
      <nav class="nav-menu">
        <a href="/" class="{nav_cls('dashboard')}"><span>Dashboard</span></a>
        <a href="/learners" class="{nav_cls('learners')}"><span>Learners</span></a>
        <a href="/projects" class="{nav_cls('projects')}"><span>Project Catalogue</span></a>
        <a href="/allocations" class="{nav_cls('allocations')}"><span>Eligibility & Allocation</span></a>
        <a href="/delivery" class="{nav_cls('delivery')}"><span>Milestones & Reviews</span>{badge}</a>
        <a href="/reports" class="{nav_cls('reports')}"><span>Reports & Exports</span></a>
      </nav>
      <div class="sidebar-footer">
        <div class="cohort-pill">Batch: 6:00 PM â€“ 7:30 PM</div>
        <div class="db-status"><span class="dot-green"></span> SQLite Connected</div>
      </div>
    </aside>
    <main class="main-content">
      <header class="topbar">
        <div>
          <h1 class="page-title">{esc(title)}</h1>
          <p class="page-subtitle">{esc(subtitle)}</p>
        </div>
        <div class="topbar-actions">
          <a href="/allocations" class="btn btn-primary">+ Allocate Project</a>
        </div>
      </header>
      {flash_html}
      <div class="page-body">{content_html}</div>
    </main>
  </div>
</body>
</html>"""

def render_dashboard(flash_msg=None, flash_type="success"):
    conn = get_connection()
    cur = conn.cursor()
    total_learners = learner_repo.count(conn)
    active_learners = learner_repo.count(conn, "Active")
    cur.execute("SELECT COUNT(*) FROM projects"); total_projects = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM projects WHERE availability = 'Available'"); available_projects = cur.fetchone()[0]
    active_allocations = allocation_repo.count(conn, "Active")
    completed_allocations = allocation_repo.count(conn, "Completed")
    total_milestones = milestone_repo.count(conn)
    completed_milestones = milestone_repo.count(conn, "Completed")
    overdue_list = get_overdue_milestones()

    recent_allocs = [dict(r) for r in allocation_repo.list_dashboard(conn)]
    tracker = [dict(r) for r in learner_repo.dashboard_tracker(conn)]
    conn.close()

    alloc_rows = "".join([
        f"""<tr>
          <td>{a['allocation_id']}</td>
          <td><strong>{esc(a['learner_name'])}</strong></td>
          <td>{esc(a['project_code'])} Â· {esc(a['project_title'])}</td>
          <td style="width:130px;"><div style="font-size:11px;margin-bottom:3px;">{a['completion_pct']}%</div>
          <div class="progress-bar"><div class="progress-fill {'done' if a['completion_pct']==100 else ''}" style="width:{a['completion_pct']}%;"></div></div></td>
          <td><span class="badge {allocation_status_class(a['status'])}" style="white-space:nowrap;">{esc(allocation_status_label(a['status']))}</span></td>
        </tr>""" for a in recent_allocs
    ]) or '<tr><td colspan="5">No allocations yet.</td></tr>'

    overdue_rows = "".join([
        f"""<tr>
          <td><strong>{esc(m['title'])}</strong></td>
          <td>{esc(m['learner_name'])} ({esc(m['project_code'])})</td>
          <td>{esc(m['due_date'])}</td>
          <td><span class="badge badge-red">{m['days_overdue']}d overdue</span></td>
        </tr>""" for m in overdue_list[:5]
    ]) or '<tr><td colspan="4" style="color:#166534;">No overdue milestones right now.</td></tr>'

    tracker_rows = "".join([
        f"""<tr>
          <td>{l['learner_id']}</td>
          <td><strong>{esc(l['full_name'])}</strong><br><span style="font-size:11px;color:#64748b;">{esc(l['email'])}</span></td>
          <td>{l['attendance_pct']}%</td>
          <td>{l['assessment_score']}</td>
          <td>{l['total_projects']}</td>
          <td>{l['completed_count'] or 0}</td>
          <td style="width:180px;"><div style="font-size:11px;margin-bottom:3px;">{l['avg_completion']}%</div>
          <div class="progress-bar"><div class="progress-fill {'done' if l['avg_completion']==100 else ''}" style="width:{l['avg_completion']}%;"></div></div></td>
        </tr>""" for l in tracker
    ])

    ov_color = "#dc2626" if len(overdue_list) > 0 else "#16a34a"
    body = f"""
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Registered Learners</div><div class="kpi-val">{total_learners}</div><div class="kpi-meta">{active_learners} Active in cohort</div></div>
      <div class="kpi-card"><div class="kpi-label">Project Catalogue</div><div class="kpi-val">{total_projects}</div><div class="kpi-meta">{available_projects} Available for allocation</div></div>
      <div class="kpi-card"><div class="kpi-label">Active Allocations</div><div class="kpi-val">{active_allocations}</div><div class="kpi-meta">{completed_allocations} Completed deliveries</div></div>
      <div class="kpi-card"><div class="kpi-label">Overdue Milestones</div><div class="kpi-val" style="color:{ov_color};">{len(overdue_list)}</div><div class="kpi-meta">{completed_milestones}/{total_milestones} Total milestones done</div></div>
    </div>
    <div class="grid-2">
      <div class="card">
        <div class="card-header"><h2 class="card-title">Project Allocations</h2><a href="/allocations" class="btn btn-secondary btn-sm">View All</a></div>
        <div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Project</th><th>Completion</th><th>Status</th></tr></thead><tbody>{alloc_rows}</tbody></table></div>
      </div>
      <div class="card">
        <div class="card-header"><h2 class="card-title">Overdue Milestone Watchlist</h2><a href="/delivery" class="btn btn-secondary btn-sm">Manage Milestones</a></div>
        <div class="table-wrap"><table><thead><tr><th>Milestone</th><th>Learner / Project</th><th>Due Date</th><th>Delay</th></tr></thead><tbody>{overdue_rows}</tbody></table></div>
      </div>
    </div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">Learner-Wise Project Progress Tracker</h2><a href="/reports" class="btn btn-secondary btn-sm">Full Reports</a></div>
      <div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Attendance</th><th>Assessment</th><th>Assigned</th><th>Completed</th><th>Overall Progress</th></tr></thead><tbody>{tracker_rows}</tbody></table></div>
    </div>"""
    return layout("Operations Dashboard", "Live learner eligibility, active allocations, milestone velocity, and overdue alerts", "dashboard", body, flash_msg, flash_type)

def render_learners(flash_msg=None, flash_type="success"):
    conn = get_connection()
    cur = conn.cursor()
    rows = [asdict(learner) for learner in learner_repo.list_all(conn)]
    conn.close()

    table_rows = ""
    for l in rows:
        ev = evaluate_eligibility(l["learner_id"])
        elig_html = '<span class="badge badge-green">Eligible</span>' if ev["eligible"] else f'<span class="badge badge-red">Ineligible</span><div style="font-size:11px;color:#991b1b;margin-top:3px;">{esc(ev["reasons"][0])}</div>'
        st_badge = "badge-green" if l["status"] == "Active" else "badge-gray"
        table_rows += f"""<tr>
          <td>{l['learner_id']}</td>
          <td><strong>{esc(l['full_name'])}</strong><br><span style="font-size:11px;color:#64748b;">{esc(l['email'])}</span></td>
          <td>{esc(l['skills'])}</td>
          <td>{l['attendance_pct']}%</td>
          <td>{l['assessment_score']}</td>
          <td><span class="badge {st_badge}">{esc(l['status'])}</span></td>
          <td>{elig_html}</td>
          <td><div style="display:flex;gap:5px;flex-wrap:wrap;">
            <a class="btn btn-secondary btn-sm" href="/learners/edit?learner_id={l['learner_id']}">Edit</a>
            <form method="POST" action="/learners/toggle"><input type="hidden" name="learner_id" value="{l['learner_id']}"><button type="submit" class="btn btn-secondary btn-sm">Toggle Status</button></form>
            <form method="POST" action="/learners/delete" onsubmit="return confirm('Delete this learner and all linked allocations, milestones, and reviews?')"><input type="hidden" name="learner_id" value="{l['learner_id']}"><button type="submit" class="btn btn-secondary btn-sm">Delete</button></form>
          </div></td>
        </tr>"""

    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Register New Learner</h2></div>
      <form method="POST" action="/learners">
        <div class="form-grid">
          <div class="form-group"><label>Full Name *</label><input type="text" name="full_name" placeholder="e.g., Kabir Mehta" required></div>
          <div class="form-group"><label>Email Address *</label><input type="email" name="email" placeholder="kabir.demo@example.org" required></div>
          <div class="form-group"><label>Batch</label><input type="text" name="batch" value="6:00 PM - 7:30 PM"></div>
          <div class="form-group"><label>Skills (comma-separated) *</label><input type="text" name="skills" placeholder="Python, SQL, Flask" required></div>
          <div class="form-group"><label>Attendance (%)</label><input type="number" step="0.1" min="0" max="100" name="attendance_pct" value="85.0" required></div>
          <div class="form-group"><label>Assessment Score</label><input type="number" step="0.1" min="0" max="100" name="assessment_score" value="78.0" required></div>
          <div class="form-group"><label>Status</label><select name="status"><option value="Active">Active</option><option value="Inactive">Inactive</option></select></div>
        </div>
        <button type="submit" class="btn btn-primary">Register Learner</button>
      </form>
    </div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">Learner Register ({len(rows)})</h2></div>
      <div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Skills</th><th>Attendance</th><th>Score</th><th>Status</th><th>Eligibility Check</th><th>Action</th></tr></thead><tbody>{table_rows}</tbody></table></div>
    </div>"""
    return layout("Learner Directory & Registration", "Register cohort learners and inspect real-time eligibility against active rules", "learners", body, flash_msg, flash_type)

def render_edit_learner(learner_id, flash_msg=None, flash_type="success"):
    conn = get_connection()
    learner = learner_repo.get_by_id(conn, learner_id)
    conn.close()
    if learner is None:
        return layout("Edit Learner", "Learner record not found", "learners", '<div class="card">Learner not found. <a href="/learners">Return to learner directory</a>.</div>', flash_msg, "danger"), 404

    status_options = "".join(
        f'<option value="{value}" {"selected" if learner.status == value else ""}>{value}</option>'
        for value in ("Active", "Inactive")
    )
    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Edit Learner: {esc(learner.full_name)}</h2></div>
      <form method="POST" action="/learners/update">
        <input type="hidden" name="learner_id" value="{learner.learner_id}">
        <div class="form-grid">
          <div class="form-group"><label>Full Name *</label><input type="text" name="full_name" value="{esc(learner.full_name)}" required></div>
          <div class="form-group"><label>Email Address *</label><input type="email" name="email" value="{esc(learner.email)}" required></div>
          <div class="form-group"><label>Batch</label><input type="text" name="batch" value="{esc(learner.batch)}"></div>
          <div class="form-group"><label>Skills (comma-separated) *</label><input type="text" name="skills" value="{esc(learner.skills)}" required></div>
          <div class="form-group"><label>Attendance (%)</label><input type="number" step="0.1" min="0" max="100" name="attendance_pct" value="{learner.attendance_pct}" required></div>
          <div class="form-group"><label>Assessment Score</label><input type="number" step="0.1" min="0" max="100" name="assessment_score" value="{learner.assessment_score}" required></div>
          <div class="form-group"><label>Status</label><select name="status">{status_options}</select></div>
        </div>
        <button type="submit" class="btn btn-primary">Save Changes</button>
        <a href="/learners" class="btn btn-secondary">Cancel</a>
      </form>
    </div>"""
    return layout("Edit Learner", "Update learner details and eligibility information", "learners", body, flash_msg, flash_type), 200

def render_projects(flash_msg=None, flash_type="success"):
    conn = get_connection()
    cur = conn.cursor()
    rows = [dict(r) for r in project_repo.list_catalog(conn)]
    conn.close()

    table_rows = ""
    for p in rows:
        av_badge = "badge-green" if p["availability"] == "Available" else ("badge-amber" if p["availability"] == "Full" else "badge-gray")
        delete_action = (
            f'<form method="POST" action="/projects/delete" onsubmit="return confirm(\'Permanently delete this project?\')"><input type="hidden" name="project_id" value="{p["project_id"]}"><button type="submit" class="btn btn-secondary btn-sm">Delete</button></form>'
            if p["total_allocations"] == 0 else
            '<span title="Project has allocation history; archive it using Edit">Archive via Edit</span>'
        )
        table_rows += f"""<tr>
          <td>{p['project_id']}</td>
          <td><strong>{esc(p['code'])}</strong></td>
          <td><strong>{esc(p['title'])}</strong><br><span style="font-size:12px;color:#64748b;">{esc(p['description'])}</span></td>
          <td>{esc(p['category'])}<br><span style="font-size:11px;color:#4f46e5;">Req: {esc(p['required_skill'] or 'Any')}</span></td>
          <td>{p['active_slots']} / {p['max_slots']} ({p['completed_slots']} done)</td>
          <td><span class="badge {av_badge}">{esc(p['availability'])}</span></td>
          <td><div style="display:flex;gap:5px;flex-wrap:wrap;"><a class="btn btn-secondary btn-sm" href="/projects/edit?project_id={p['project_id']}">Edit</a>{delete_action}</div></td>
        </tr>"""

    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Add New Project to Catalogue</h2></div>
      <form method="POST" action="/projects">
        <div class="form-grid">
          <div class="form-group"><label>Project Code *</label><input type="text" name="code" placeholder="e.g., PRJ-45" required></div>
          <div class="form-group"><label>Project Title *</label><input type="text" name="title" placeholder="Expense Audit & SQL Reporter" required></div>
          <div class="form-group"><label>Category</label><input type="text" name="category" value="Python & SQL"></div>
          <div class="form-group"><label>Difficulty</label><select name="difficulty"><option value="Beginner">Beginner</option><option value="Intermediate" selected>Intermediate</option><option value="Advanced">Advanced</option></select></div>
          <div class="form-group"><label>Max Active Slots</label><input type="number" min="1" max="50" name="max_slots" value="3" required></div>
          <div class="form-group"><label>Required Skill Tag (Optional)</label><input type="text" name="required_skill" placeholder="e.g., Python"></div>
          <div class="form-group"><label>Initial Availability</label><select name="availability"><option value="Available">Available</option><option value="Full">Full</option><option value="Archived">Archived</option></select></div>
        </div>
        <div class="form-group"><label>Project Description & Scope *</label><textarea name="description" rows="2" placeholder="Describe deliverables, database requirements, and expected outputs..." required></textarea></div>
        <button type="submit" class="btn btn-primary">Add Project</button>
      </form>
    </div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">Catalogue ({len(rows)})</h2></div>
      <div class="table-wrap"><table><thead><tr><th>ID</th><th>Code</th><th>Title & Scope</th><th>Category / Skill</th><th>Slots (Active / Max)</th><th>Status</th><th>Action</th></tr></thead><tbody>{table_rows}</tbody></table></div>
    </div>"""
    return layout("Project Catalogue", "Manage freelance project briefs, slot capacities, and availability status", "projects", body, flash_msg, flash_type)

def render_edit_project(project_id, flash_msg=None, flash_type="success"):
    conn = get_connection()
    project = project_repo.get_by_id(conn, project_id)
    active_slots = allocation_repo.active_count_for_project(conn, project_id) if project else 0
    conn.close()
    if project is None:
        body = '<div class="card">Project not found. <a href="/projects">Return to project catalogue</a>.</div>'
        return layout("Edit Project", "Project record not found", "projects", body, flash_msg, "danger"), 404

    status_options = "".join(
        f'<option value="{value}" {"selected" if project["availability"] == value else ""}>{value}</option>'
        for value in ("Available", "Full", "Archived")
    )
    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Edit Project: {esc(project['code'])} Â· {esc(project['title'])}</h2></div>
      <p>Current active allocations: <strong>{active_slots}</strong>. The maximum slot count cannot be lower than this number.</p>
      <form method="POST" action="/projects/update">
        <input type="hidden" name="project_id" value="{project['project_id']}">
        <div class="form-grid">
          <div class="form-group"><label>Category</label><input type="text" name="category" value="{esc(project['category'])}" required></div>
          <div class="form-group"><label>Required Skill</label><input type="text" name="required_skill" value="{esc(project['required_skill'])}" placeholder="Leave blank for any skill"></div>
          <div class="form-group"><label>Maximum Active Slots *</label><input type="number" name="max_slots" min="{max(1, active_slots)}" max="50" value="{project['max_slots']}" required></div>
          <div class="form-group"><label>Project Status</label><select name="availability">{status_options}</select></div>
        </div>
        <button type="submit" class="btn btn-primary">Save Changes</button>
        <a href="/projects" class="btn btn-secondary">Cancel</a>
      </form>
    </div>"""
    return layout("Edit Project", "Update project category, skill requirement, capacity, or status", "projects", body, flash_msg, flash_type), 200

def render_allocations(flash_msg=None, flash_type="success"):
    conn = get_connection()
    cur = conn.cursor()
    rule = get_active_rule(conn)
    all_learners = [asdict(learner) for learner in learner_repo.list_all(conn)]
    cur.execute("SELECT * FROM projects ORDER BY project_id ASC")
    all_projects = [dict(r) for r in cur.fetchall()]
    allocs = [dict(r) for r in allocation_repo.list_for_management(conn)]
    conn.close()

    learner_opts = "".join([f'<option value="{l["learner_id"]}">{l["learner_id"]}. {esc(l["full_name"])} (Att: {l["attendance_pct"]}%, Score: {l["assessment_score"]}, {esc(l["status"])})</option>' for l in all_learners])
    project_opts = "".join([f'<option value="{p["project_id"]}">{esc(p["code"])} Â· {esc(p["title"])} [{esc(p["availability"])}]</option>' for p in all_projects])
    default_due = (date.today() + timedelta(days=7)).isoformat()

    alloc_rows = ""
    for a in allocs:
        delete_action = f"""<form method="POST" action="/allocations/delete" onsubmit="return confirm('Permanently delete this allocation, its milestones, reviews, and saved submission?')"><input type="hidden" name="allocation_id" value="{a['allocation_id']}"><button type="submit" class="btn btn-secondary btn-sm">Delete Allocation</button></form>"""
        cancel_action = ""
        if a["status"] == "Active":
            cancel_action = f"""<form method="POST" action="/allocations/cancel" onsubmit="return confirm('Cancel this allocation? Its history will be kept and the project slot will be freed.')"><input type="hidden" name="allocation_id" value="{a['allocation_id']}"><button type="submit" class="btn btn-secondary btn-sm">Cancel Allocation</button></form>"""
        alloc_rows += f"""<tr>
          <td>{a['allocation_id']}</td>
          <td><strong>{esc(a['learner_name'])}</strong><br><span style="font-size:11px;color:#64748b;">{esc(a['learner_email'])}</span></td>
          <td><strong>{esc(a['project_code'])}</strong> Â· {esc(a['project_title'])}</td>
          <td>{esc(a['allocation_date'])}</td>
          <td>{esc(a['due_date'])}</td>
          <td>{a['completed_milestones']} / {a['milestone_count']}</td>
          <td style="width:140px;"><div style="font-size:11px;margin-bottom:3px;">{a['completion_pct']}%</div>
          <div class="progress-bar"><div class="progress-fill {'done' if a['completion_pct']==100 else ''}" style="width:{a['completion_pct']}%;"></div></div></td>
          <td><span class="badge {allocation_status_class(a['status'])}" style="white-space:nowrap;">{esc(allocation_status_label(a['status']))}</span></td>
          <td><div style="display:flex;flex-direction:column;align-items:flex-start;gap:5px;"><a class="btn btn-secondary btn-sm" href="/allocations/edit?allocation_id={a['allocation_id']}">Edit</a>{cancel_action}{delete_action}</div></td>
        </tr>"""

    body = f"""
    <div class="grid-2">
      <div class="card">
        <div class="card-header"><h2 class="card-title">1. Edit Eligibility Rules</h2></div>
        <form method="POST" action="/allocations">
          <input type="hidden" name="action" value="update_rules">
          <div class="form-grid">
            <div class="form-group"><label>Rule Profile Name</label><input type="text" name="rule_name" value="{esc(rule['rule_name'])}" required></div>
            <div class="form-group"><label>Minimum Attendance (%)</label><input type="number" step="0.5" min="0" max="100" name="min_attendance" value="{rule['min_attendance']}" required></div>
            <div class="form-group"><label>Minimum Assessment Score</label><input type="number" step="0.5" min="0" max="100" name="min_score" value="{rule['min_score']}" required></div>
            <div class="form-group"><label>Required Learner Status</label>
              <select name="required_status">
                <option value="Active" {'selected' if rule['required_status']=='Active' else ''}>Active</option>
                <option value="" {'selected' if not rule['required_status'] else ''}>Any Status</option>
              </select>
            </div>
            <div class="form-group"><label>Enforce Project Skill Match</label>
              <select name="enforce_skill_match">
                <option value="0" {'selected' if rule['enforce_skill_match']==0 else ''}>No (Flexible)</option>
                <option value="1" {'selected' if rule['enforce_skill_match']==1 else ''}>Yes (Strict Match)</option>
              </select>
            </div>
            <div class="form-group"><label>Duplicate Active Allocation Control</label>
              <select name="allow_multiple_active">
                <option value="0" {'selected' if rule['allow_multiple_active']==0 else ''}>Block Multiple Active Projects</option>
                <option value="1" {'selected' if rule['allow_multiple_active']==1 else ''}>Allow Multiple Different Projects</option>
              </select>
            </div>
          </div>
          <button type="submit" class="btn btn-secondary">Update Eligibility Rules</button>
        </form>
      </div>
      <div class="card">
        <div class="card-header"><h2 class="card-title">2. Check Eligibility & Allocate Project</h2></div>
        <form method="POST" action="/allocations">
          <input type="hidden" name="action" value="allocate">
          <div class="form-group"><label>Select Learner *</label><select name="learner_id" id="learnerSelect" onchange="runLiveCheck()" required><option value="">-- Choose Learner --</option>{learner_opts}</select></div>
          <div class="form-group"><label>Select Project *</label><select name="project_id" id="projectSelect" onchange="runLiveCheck()" required><option value="">-- Choose Project --</option>{project_opts}</select></div>
          <div class="form-group"><label>Target Delivery Due Date *</label><input type="date" name="due_date" value="{default_due}" required></div>
          <div id="eligibilityBox" style="padding:12px;border-radius:8px;background:#f8fafc;border:1px solid #e2e8f0;margin-bottom:14px;font-size:13px;">Select a learner and project to preview live eligibility & duplicate check.</div>
          <button type="submit" class="btn btn-primary">Allocate Project</button>
        </form>
      </div>
    </div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">Project Allocation Register ({len(allocs)})</h2></div>
      <div class="table-wrap"><table><thead><tr><th>Alloc ID</th><th>Learner</th><th>Project</th><th>Allocated</th><th>Due Date</th><th>Milestones</th><th>Completion</th><th>Status</th><th>Action</th></tr></thead><tbody>{alloc_rows}</tbody></table></div>
    </div>
    <script>
    async function runLiveCheck() {{
      const lid = document.getElementById('learnerSelect').value;
      const pid = document.getElementById('projectSelect').value;
      const box = document.getElementById('eligibilityBox');
      if (!lid) {{ box.innerHTML = 'Select a learner and project to preview live eligibility & duplicate check.'; return; }}
      const res = await fetch(`/api/check-eligibility?learner_id=${{lid}}&project_id=${{pid}}`);
      const data = await res.json();
      if (data.eligible) {{
        box.style.background = '#dcfce7'; box.style.borderColor = '#86efac'; box.style.color = '#166534';
        box.innerHTML = `<strong>ELIGIBLE:</strong> ${{data.reasons.join(' ')}}`;
      }} else {{
        box.style.background = '#fee2e2'; box.style.borderColor = '#fca5a5'; box.style.color = '#991b1b';
        box.innerHTML = `<strong>BLOCKED / INELIGIBLE:</strong><ul style="margin:4px 0 0 18px;">${{data.reasons.map(r => `<li>${{r}}</li>`).join('')}}</ul>`;
      }}
    }}
    </script>"""
    return layout("Eligibility Rules & Project Allocation", "Configure cohort eligibility thresholds, verify learner eligibility, and assign projects", "allocations", body, flash_msg, flash_type)

def render_delivery(flash_msg=None, flash_type="success"):
    conn = get_connection()
    cur = conn.cursor()
    allocs = [dict(r) for r in allocation_repo.list_with_project(conn)]

    today_str = date.today().isoformat()
    milestones = [dict(r) for r in milestone_repo.list_with_learner_and_project(conn)]
    reviews = [dict(r) for r in reviews_repo.list_with_learner_and_project(conn)]
    conn.close()

    overdue_cnt = len(get_overdue_milestones())
    alloc_opts = "".join([f'<option value="{a["allocation_id"]}">{a["allocation_id"]}. {esc(a["learner_name"])} ({esc(a["project_code"])})</option>' for a in allocs])
    active_alloc_opts = "".join([f'<option value="{a["allocation_id"]}">{a["allocation_id"]}. {esc(a["learner_name"])} ({esc(a["project_code"])})</option>' for a in allocs if a["status"] == "Active"])
    default_due = (date.today() + timedelta(days=5)).isoformat()

    m_rows = ""
    for m in milestones:
        is_ov = (m["status"] != "Completed" and m["due_date"] < today_str)
        bg = 'style="background:#fef2f2;"' if is_ov else ""
        ov_tag = '<br><span class="badge badge-red">OVERDUE</span>' if is_ov else ""
        st_cls = "badge-green" if m["status"] == "Completed" else ("badge-amber" if m["status"] == "In Progress" else "badge-gray")
        milestone_actions = '<span title="Milestones on completed or cancelled allocations are kept as history">History kept</span>'
        due_date_field = esc(m["due_date"])
        if m["allocation_status"] == "Active":
            delete_action = f"""<form method="POST" action="/milestones/delete" onsubmit="return confirm('Delete this milestone? Allocation completion will be recalculated.')"><input type="hidden" name="milestone_id" value="{m['milestone_id']}"><button type="submit" class="btn btn-secondary btn-sm">Delete</button></form>"""
            milestone_actions = f'''<div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:7px;"><a class="btn btn-secondary btn-sm" href="/milestones/edit?milestone_id={m['milestone_id']}">Edit</a>{delete_action}</div>'''
            due_date_field = f"""{esc(m['due_date'])}{ov_tag}
            <form method="POST" action="/milestones/due-date" style="display:flex;gap:4px;margin-top:5px;">
              <input type="hidden" name="milestone_id" value="{m['milestone_id']}">
              <input type="date" name="due_date" value="{esc(m['due_date'])}" required>
              <button type="submit" class="btn btn-secondary btn-sm">Save Date</button>
            </form>"""
        m_rows += f"""<tr {bg}>
          <td>{m['milestone_id']}</td>
          <td><strong>{esc(m['learner_name'])}</strong><br><span style="font-size:11px;color:#64748b;">Alloc {m['allocation_id']} Â· {esc(m['project_code'])}</span></td>
          <td><strong>{esc(m['title'])}</strong><br><span style="font-size:12px;color:#64748b;">{esc(m['description'])}</span><br>{milestone_actions}</td>
          <td>{due_date_field}</td>
          <td><span class="badge {st_cls}">{esc(m['status'])}</span></td>
        </tr>"""

    sub_rows = "".join([
        f"""<tr>
          <td>{a['allocation_id']}</td>
          <td><strong>{esc(a['learner_name'])}</strong> ({esc(a['project_code'])})</td>
          <td>{f'<a href="{esc(a["submission_link"])}" target="_blank" style="color:#4f46e5;">{esc(a["submission_link"])}</a>' if a['submission_link'] else '<span style="color:#94a3b8;">Not submitted yet</span>'}</td>
          <td>{esc(a['submission_date'] or 'â€”')}</td>
        </tr>""" for a in allocs
    ])

    rev_rows = "".join([
        f"""<tr>
          <td>{r['review_id']}</td>
          <td><strong>{esc(r['learner_name'])}</strong><br><span style="font-size:11px;color:#64748b;">{esc(r['project_code'])} Â· {esc(r['review_date'])}</span></td>
          <td>{esc(r['reviewer_name'])} ({r['rating']}/5)</td>
          <td>{esc(r['feedback'])}</td>
          <td><span class="badge {'badge-green' if r['review_status']=='Approved' else 'badge-amber'}">{esc(r['review_status'])}</span></td>
          <td><div style="display:flex;gap:5px;flex-wrap:wrap;"><a class="btn btn-secondary btn-sm" href="/reviews/edit?review_id={r['review_id']}">Edit</a><form method="POST" action="/reviews/delete" onsubmit="return confirm('Delete this reviewer feedback?')"><input type="hidden" name="review_id" value="{r['review_id']}"><button type="submit" class="btn btn-secondary btn-sm">Delete</button></form></div></td>
        </tr>""" for r in reviews
    ]) or '<tr><td colspan="6">No reviews recorded yet.</td></tr>'

    body = f"""
    <div class="grid-3">
      <div class="card">
        <div class="card-header"><h2 class="card-title">Create Milestone</h2></div>
        <form method="POST" action="/milestones/add">
          <div class="form-group"><label>Active Allocation *</label><select name="allocation_id" required>{active_alloc_opts}</select></div>
          <div class="form-group"><label>Milestone Title *</label><input type="text" name="title" placeholder="e.g., SQLite Schema & Seed Script" required></div>
          <div class="form-group"><label>Description</label><input type="text" name="description" placeholder="Deliverable scope"></div>
          <div class="form-group"><label>Due Date *</label><input type="date" name="due_date" value="{default_due}" required></div>
          <button type="submit" class="btn btn-primary">Add Milestone</button>
        </form>
      </div>
      <div class="card">
        <div class="card-header"><h2 class="card-title">Save Project Submission</h2></div>
        <form method="POST" action="/submissions/save">
          <div class="form-group"><label>Allocation *</label><select name="allocation_id" required>{alloc_opts}</select></div>
          <div class="form-group"><label>GitHub / Live App URL *</label><input type="url" name="submission_link" placeholder="https://github.com/username/project-39" required></div>
          <div class="form-group"><label>Submission Date *</label><input type="date" name="submission_date" value="{today_str}" required></div>
          <button type="submit" class="btn btn-primary">Save Submission</button>
        </form>
      </div>
      <div class="card">
        <div class="card-header"><h2 class="card-title">Record Reviewer Feedback</h2></div>
        <form method="POST" action="/reviews/add">
          <div class="form-group"><label>Allocation *</label><select name="allocation_id" required>{alloc_opts}</select></div>
          <div class="form-group"><label>Reviewer Name</label><input type="text" name="reviewer_name" value="Project Mentor" required></div>
          <div class="form-grid" style="grid-template-columns:1fr 1fr;gap:10px;">
            <div class="form-group"><label>Review Status</label><select name="review_status"><option value="Approved">Approved (100% Complete)</option><option value="Changes Requested">Changes Requested</option><option value="In Review">In Review</option></select></div>
            <div class="form-group"><label>Rating (1â€“5)</label><input type="number" min="1" max="5" name="rating" value="5"></div>
          </div>
          <div class="form-group"><label>Reviewer Feedback *</label><textarea name="feedback" rows="2" placeholder="Code quality, SQL normalization, test verification..." required></textarea></div>
          <button type="submit" class="btn btn-primary">Submit Review</button>
        </form>
      </div>
    </div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">Milestone Tracker ({len(milestones)})</h2><span class="badge badge-red">{overdue_cnt} Overdue</span></div>
      <div class="table-wrap"><table><thead><tr><th>ID</th><th>Allocation</th><th>Milestone</th><th>Due Date</th><th>Status</th></tr></thead><tbody>{m_rows}</tbody></table></div>
    </div>
    <div class="grid-2">
      <div class="card"><div class="card-header"><h2 class="card-title">Submission Records</h2></div><div class="table-wrap"><table><thead><tr><th>Alloc</th><th>Learner & Project</th><th>Submission Link</th><th>Date</th></tr></thead><tbody>{sub_rows}</tbody></table></div></div>
      <div class="card"><div class="card-header"><h2 class="card-title">Reviewer Feedback History</h2></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner / Project</th><th>Reviewer & Rating</th><th>Feedback</th><th>Status</th><th>Action</th></tr></thead><tbody>{rev_rows}</tbody></table></div></div>
    </div>"""
    return layout("Milestones, Submissions & Reviewer Feedback", "Track milestone status, flag overdue tasks, log deliverable URLs, and record mentor reviews", "delivery", body, flash_msg, flash_type)

def render_edit_allocation(allocation_id, flash_msg=None, flash_type="success"):
    conn = get_connection()
    allocation = allocation_repo.get_by_id(conn, allocation_id)
    if allocation is None:
        conn.close()
        body = '<div class="card">Allocation not found. <a href="/allocations">Return to allocation register</a>.</div>'
        return layout("Edit Allocation", "Allocation record not found", "allocations", body, flash_msg, "danger"), 404
    learner = learner_repo.get_by_id(conn, allocation.learner_id)
    project = conn.execute("SELECT code, title FROM projects WHERE project_id = ?", (allocation.project_id,)).fetchone()
    learners = learner_repo.list_all(conn)
    projects = conn.execute("SELECT project_id, code, title, availability FROM projects ORDER BY project_id").fetchall()
    has_history = allocation_repo.has_delivery_history(conn, allocation_id)
    conn.close()
    learner_label = esc(learner.full_name if learner else "Unknown")
    learner_options = "".join(
        f'<option value="{person.learner_id}" {"selected" if person.learner_id == allocation.learner_id else ""}>{esc(person.full_name)} ({esc(person.status)})</option>'
        for person in learners
    )
    project_options = "".join(
        f'<option value="{item["project_id"]}" {"selected" if item["project_id"] == allocation.project_id else ""}>{esc(item["code"])} - {esc(item["title"])} [{esc(item["availability"])}]</option>'
        for item in projects
    )
    if has_history:
        learner_field = f'<div class="form-group"><label>Learner</label><input value="{learner_label}" disabled><input type="hidden" name="learner_id" value="{allocation.learner_id}"></div>'
        assignment_warning = '<p style="grid-column:1/-1;color:#92400e;">Changing the project will move this allocation’s milestones, submission, and reviews under the selected project.</p>'
        form_confirmation = ' onsubmit="return this.project_id.value === this.original_project_id.value || confirm(\'Changing the project also changes how linked delivery history is attributed. Continue?\')"'
    else:
        learner_field = f'<div class="form-group"><label>Learner</label><select name="learner_id">{learner_options}</select></div>'
        assignment_warning = ""
        form_confirmation = ""
    project_field = f'<div class="form-group"><label>Project *</label><select name="project_id" required>{project_options}</select></div>'
    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Edit Allocation #{allocation.allocation_id}</h2></div>
      <form method="POST" action="/allocations/update"{form_confirmation}>
        <input type="hidden" name="allocation_id" value="{allocation.allocation_id}">
        <input type="hidden" name="original_project_id" value="{allocation.project_id}">
        <div class="form-grid">
          {learner_field}
          {project_field}
          {assignment_warning}
          <div class="form-group"><label>Allocation Date *</label><input type="date" name="allocation_date" value="{esc(allocation.allocation_date)}" required></div>
          <div class="form-group"><label>Target Delivery Due Date *</label><input type="date" name="due_date" value="{esc(allocation.due_date)}" required></div>
          <div class="form-group"><label>Submission URL</label><input type="url" name="submission_link" value="{esc(allocation.submission_link)}" placeholder="https://github.com/username/project"></div>
          <div class="form-group"><label>Submission Date</label><input type="date" name="submission_date" value="{esc(allocation.submission_date)}"></div>
          <div class="form-group"><label>Allocation Status</label><select name="status">
            <option value="Active" {'selected' if allocation.status == 'Active' else ''}>In Progress</option>
            <option value="Completed" {'selected' if allocation.status == 'Completed' else ''}>Completed</option>
            <option value="Dropped" {'selected' if allocation.status == 'Dropped' else ''}>Dropped</option>
          </select><small>Completed is allowed only when completion reaches 100%.</small></div>
        </div>
        <p><strong>Current completion:</strong> {esc(allocation.completion_pct)}% (calculated from milestones and reviews)</p>
        <button type="submit" class="btn btn-primary">Save Changes</button>
        <a href="/allocations" class="btn btn-secondary">Cancel</a>
      </form>
    </div>"""
    return layout("Edit Allocation", "Update project assignment and delivery details", "allocations", body, flash_msg, flash_type), 200

def render_edit_milestone(milestone_id, flash_msg=None, flash_type="success"):
    conn = get_connection()
    milestone = milestone_repo.get_by_id(conn, milestone_id)
    if milestone is None:
        conn.close()
        body = '<div class="card">Milestone not found. <a href="/delivery">Return to delivery page</a>.</div>'
        return layout("Edit Milestone", "Milestone record not found", "delivery", body, flash_msg, "danger"), 404
    allocation = allocation_repo.get_by_id(conn, milestone.allocation_id)
    conn.close()
    if allocation is None or allocation.status != "Active":
        body = '<div class="card">Milestones on completed or cancelled allocations are locked as history. <a href="/delivery">Return to delivery page</a>.</div>'
        return layout("Edit Milestone", "Milestone history is locked", "delivery", body, flash_msg, "danger"), 409
    status_options = "".join(
        f'<option value="{value}" {"selected" if milestone.status == value else ""}>{value}</option>'
        for value in ("Pending", "In Progress", "Completed")
    )
    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Edit Milestone: {esc(milestone.title)}</h2></div>
      <form method="POST" action="/milestones/update">
        <input type="hidden" name="milestone_id" value="{milestone.milestone_id}">
        <div class="form-grid">
          <div class="form-group"><label>Milestone Title *</label><input type="text" name="title" value="{esc(milestone.title)}" required></div>
          <div class="form-group"><label>Due Date *</label><input type="date" name="due_date" value="{esc(milestone.due_date)}" required></div>
          <div class="form-group"><label>Status</label><select name="status">{status_options}</select></div>
        </div>
        <div class="form-group"><label>Description</label><textarea name="description" rows="3">{esc(milestone.description)}</textarea></div>
        <button type="submit" class="btn btn-primary">Save Changes</button>
        <a href="/delivery" class="btn btn-secondary">Cancel</a>
      </form>
    </div>"""
    return layout("Edit Milestone", "Update milestone details and progress", "delivery", body, flash_msg, flash_type), 200

def render_edit_review(review_id, flash_msg=None, flash_type="success"):
    conn = get_connection()
    review = reviews_repo.get_by_id(conn, review_id)
    conn.close()
    if review is None:
        body = '<div class="card">Review not found. <a href="/delivery">Return to delivery page</a>.</div>'
        return layout("Edit Review", "Review record not found", "delivery", body, flash_msg, "danger"), 404
    status_options = "".join(
        f'<option value="{value}" {"selected" if review.review_status == value else ""}>{value}</option>'
        for value in ("Approved", "Changes Requested", "In Review")
    )
    body = f"""
    <div class="card">
      <div class="card-header"><h2 class="card-title">Edit Reviewer Feedback #{review.review_id}</h2></div>
      <form method="POST" action="/reviews/update">
        <input type="hidden" name="review_id" value="{review.review_id}">
        <div class="form-grid">
          <div class="form-group"><label>Reviewer Name *</label><input type="text" name="reviewer_name" value="{esc(review.reviewer_name)}" required></div>
          <div class="form-group"><label>Review Date *</label><input type="date" name="review_date" value="{esc(review.review_date)}" required></div>
          <div class="form-group"><label>Review Status</label><select name="review_status">{status_options}</select></div>
          <div class="form-group"><label>Rating (1–5)</label><input type="number" name="rating" min="1" max="5" value="{review.rating}" required></div>
        </div>
        <div class="form-group"><label>Reviewer Feedback *</label><textarea name="feedback" rows="4" required>{esc(review.feedback)}</textarea></div>
        <button type="submit" class="btn btn-primary">Save Changes</button>
        <a href="/delivery" class="btn btn-secondary">Cancel</a>
      </form>
    </div>"""
    return layout("Edit Reviewer Feedback", "Update reviewer comments and rating", "delivery", body, flash_msg, flash_type), 200

def render_reports():
    conn = get_connection()
    try:
        proj_sum = generate_project_completion_report(conn)
        alloc_rep = generate_allocation_register_report(conn)
        learner_rep = generate_learner_management_report(conn)
        milestone_rep = generate_milestone_report(conn)
        review_rep = generate_review_report(conn)
    finally:
        conn.close()
    overdue_rep = generate_overdue_milestone_report()

    p_rows = "".join([f"<tr><td>{p['project_id']}</td><td><strong>{esc(p['code'])}</strong></td><td>{esc(p['title'])}</td><td>{esc(p['availability'])}</td><td>{p['total_allocated']} / {p['max_slots']}</td><td>{p['active_count'] or 0}</td><td>{p['completed_count'] or 0}</td><td><strong>{p['avg_progress']}%</strong></td></tr>" for p in proj_sum])
    ov_rows = "".join([f"<tr><td>{m['milestone_id']}</td><td>{esc(m['learner_name'])}</td><td>{esc(m['project_code'])} Â· {esc(m['project_title'])}</td><td><strong>{esc(m['title'])}</strong></td><td>{esc(m['due_date'])}</td><td><span class='badge badge-red'>{m['days_overdue']} days</span></td></tr>" for m in overdue_rep]) or '<tr><td colspan="6" style="color:#166534;">Zero overdue milestones.</td></tr>'
    a_rows = "".join([f"<tr><td>{a['allocation_id']}</td><td>{esc(a['learner_name'])}</td><td>{esc(a['project_code'])} Â· {esc(a['project_title'])}</td><td>{esc(a['allocation_date'])}</td><td>{esc(a['due_date'])}</td><td>{esc(allocation_status_label(a['status']))}</td><td>{a['completion_pct']}%</td><td>{esc(a['submission_link'] or 'Pending')}</td></tr>" for a in alloc_rep])
    l_rows = "".join([f"<tr><td>{l['learner_id']}</td><td>{esc(l['full_name'])}</td><td>{esc(l['batch'])}</td><td>{l['attendance_pct']}%</td><td>{l['assessment_score']}</td><td>{esc(l['status'])}</td><td>{l['assigned_projects']}</td><td>{l['completed_projects'] or 0}</td><td>{l['avg_completion']}%</td></tr>" for l in learner_rep])
    m_rows = "".join([f"<tr><td>{m['milestone_id']}</td><td>{esc(m['learner_name'])}</td><td>{esc(m['project_code'])}</td><td>{esc(m['title'])}</td><td>{esc(m['due_date'])}</td><td>{esc(m['status'])}</td></tr>" for m in milestone_rep]) or '<tr><td colspan="6">No milestones recorded.</td></tr>'
    rev_rows = "".join([f"<tr><td>{r['review_id']}</td><td>{esc(r['learner_name'])}</td><td>{esc(r['project_code'])}</td><td>{esc(r['reviewer_name'])}</td><td>{r['rating']}/5</td><td>{esc(r['review_status'])}</td><td>{esc(r['feedback'])}</td></tr>" for r in review_rep]) or '<tr><td colspan="7">No reviews recorded.</td></tr>'

    body = f"""
    <div class="card"><div class="card-header"><h2 class="card-title">1. Project Completion Summary</h2><a href="/reports/export/completion" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Code</th><th>Project Title</th><th>Availability</th><th>Assigned</th><th>Active</th><th>Completed</th><th>Avg Progress</th></tr></thead><tbody>{p_rows}</tbody></table></div></div>
    <div class="card"><div class="card-header"><h2 class="card-title">2. Overdue Milestone Report</h2><a href="/reports/export/overdue" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Project</th><th>Milestone</th><th>Due Date</th><th>Delay</th></tr></thead><tbody>{ov_rows}</tbody></table></div></div>
    <div class="card"><div class="card-header"><h2 class="card-title">3. Allocation & Submission Register</h2><a href="/reports/export/allocations" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Project</th><th>Allocated</th><th>Due</th><th>Status</th><th>Completion</th><th>Submission</th></tr></thead><tbody>{a_rows}</tbody></table></div></div>
    <div class="card"><div class="card-header"><h2 class="card-title">4. Learner-Wise Progress Report</h2><a href="/reports/export/learners" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Batch</th><th>Attendance</th><th>Score</th><th>Status</th><th>Assigned</th><th>Completed</th><th>Avg Completion</th></tr></thead><tbody>{l_rows}</tbody></table></div></div>"""
    body += f"""
    <div class="card"><div class="card-header"><h2 class="card-title">5. Milestone Status Report</h2><a href="/reports/export/milestones" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Project</th><th>Milestone</th><th>Due Date</th><th>Status</th></tr></thead><tbody>{m_rows}</tbody></table></div></div>
    <div class="card"><div class="card-header"><h2 class="card-title">6. Reviewer Feedback Report</h2><a href="/reports/export/reviews" class="btn btn-primary btn-sm">Download CSV</a></div><div class="table-wrap"><table><thead><tr><th>ID</th><th>Learner</th><th>Project</th><th>Reviewer</th><th>Rating</th><th>Status</th><th>Feedback</th></tr></thead><tbody>{rev_rows}</tbody></table></div></div>"""
    return layout("Application Reports & CSV Exports", "Project, learner, allocation, milestone, review, and overdue reports", "reports", body)

configure_renderers({
    "render_dashboard": render_dashboard,
    "render_learners": render_learners,
    "render_edit_learner": render_edit_learner,
    "render_projects": render_projects,
    "render_edit_project": render_edit_project,
    "render_allocations": render_allocations,
    "render_edit_allocation": render_edit_allocation,
    "render_edit_milestone": render_edit_milestone,
    "render_edit_review": render_edit_review,
    "render_delivery": render_delivery,
    "render_reports": render_reports,
})


def run_server(port=None, host=None):
    """Start the standalone HTTP app using the hosting provider's address."""
    import os

    port = int(port or os.environ.get("PORT", 5000))
    host = host or os.environ.get("HOST", "0.0.0.0")
    init_db(seed=True)
    server = ThreadingHTTPServer((host, port), AllocTrackHandler)
    print(f"Freelance Project Allocation & Delivery Tracker running at http://{host}:{port}")
    server.serve_forever()


