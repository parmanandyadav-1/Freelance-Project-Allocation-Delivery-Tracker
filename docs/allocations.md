# Eligibility and allocations

The Eligibility & Allocation page contains the active eligibility rule, a live eligibility check, and the allocation register.

## Eligibility rule

The active rule controls minimum attendance, minimum assessment score, required learner status, optional skill matching, and whether a learner may have multiple active allocations. Saving a rule deactivates the previous rule and stores the new one.

## Check and allocate

Choose a learner and project, then set the delivery due date. The page checks eligibility as the selections change. Allocation is blocked when a learner fails the configured thresholds, has an active allocation while multiple active allocations are disallowed, the project is unavailable or full, or a required skill does not match.

On successful allocation, the app creates an active allocation with today's date and zero completion, then synchronizes project availability. The allocation register shows the learner, project, dates, milestone count, completion percentage, and status.

Choose **Edit** in the allocation register to change its project, allocation date, target due date, submission URL/date, or status. A project can be changed even after delivery starts; existing milestones, submissions, and reviews will then be associated with the newly selected project. Learner reassignment is limited to allocations without delivery history. Eligibility and capacity checks apply when reactivating or reassigning. Completion remains calculated from milestones and reviews. An allocation can be marked `Completed` only at 100% completion. Eligibility rules can be changed in the rule configuration form at the top of this page.

Choose **Cancel Allocation** for an active assignment to free its project slot while preserving its milestones, submission, and reviews as history. You can then allocate that project to another eligible learner. Choose **Delete Allocation** to permanently remove an assignment and its linked milestones, reviews, and saved submission. Project availability is recalculated after either action.

New allocations start in `In Progress`. The database stores this active working state as `Active`; the interface displays it as `In Progress`.

Completion is recalculated from milestone statuses. An approved review also marks the allocation complete. See [Milestones](milestones.md) and [Submissions and reviews](reviews.md).
