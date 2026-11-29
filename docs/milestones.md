# Milestones

Milestones describe the steps attached to an allocation. Create them from the Delivery page by choosing an active allocation, entering a title and due date, and optionally adding a description.

New milestones start as `Pending`. Choose **Edit** under a milestone title to change its title, description, due date, or status (`Pending`, `In Progress`, or `Completed`). Completing a milestone records the current date; changing it to another status clears that completion date. The due date can also be changed from the tracker.

After a milestone is added, deleted, or its status changes, allocation progress is recalculated as:

```text
completed milestones / total milestones * 100
```

An allocation with all milestones completed becomes `Completed`. Otherwise, it remains `Active`, unless it was already `Dropped`. Choose **Edit** beside a milestone to change its title, description, due date, or status while its allocation is active. Deleting a milestone also recalculates progress. Completed or cancelled allocations keep milestone history. Only active allocation milestones appear in the overdue watchlist and report.
