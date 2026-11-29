# Freelance Project Allocation & Delivery Tracker Test Cases

These are manual test cases based on the current application pages and workflows. Start the app with `python main.py`, then open `http://127.0.0.1:5000`.

Use fresh, unique test data where possible. The app stores data in `data/alloctrack.db` unless `ALLOCTRACK_DB` points to another database.

## TC-01: Register a learner

**Page:** Learners (`/learners`)

**Steps:** Enter a unique name, email, batch, skills, attendance, assessment score, and Active status. Submit the form.

**Expected result:** A success message appears and the learner is listed with the entered details.

## TC-02: Reject a duplicate learner email

**Page:** Learners (`/learners`)

**Precondition:** A learner with the test email already exists.

**Steps:** Try to register another learner using the same email.

**Expected result:** Registration fails and an error message appears. The existing learner remains unchanged.

## TC-03: Change learner status

**Page:** Learners (`/learners`)

**Steps:** Click **Toggle Status** for an Active learner, then refresh the page.

**Expected result:** The learner is shown as Inactive after the toggle and remains Inactive after refresh.

## TC-04: Edit learner details

**Page:** Learners (`/learners`)

**Steps:** Click **Edit** for a learner. Change the name, email, batch, skills, attendance, assessment score, or status. Choose **Save Changes**, then refresh the directory.

**Expected result:** The directory shows the updated details after refresh.

## TC-05: Add a project

**Page:** Project Catalogue (`/projects`)

**Steps:** Enter a unique project code, title, description, category, difficulty, slot limit, and availability. Submit the form.

**Expected result:** The project appears in the catalogue with its details and slot counts.

## TC-06: Check eligibility

**Page:** Eligibility & Allocation (`/allocations`)

**Precondition:** An Active learner meets the current attendance and assessment limits. A project is Available and has an open slot.

**Steps:** Select the learner and project in the allocation form.

**Expected result:** The live eligibility check reports that the learner meets the configured rules and can be allocated.

## TC-07: Allocate an eligible learner

**Page:** Eligibility & Allocation (`/allocations`)

**Precondition:** Use an eligible learner and an Available project with an open slot.

**Steps:** Select the learner and project, choose a due date, and submit the allocation.

**Expected result:** A success message appears. The new allocation is listed as In Progress with today's allocation date, the chosen due date, and 0% completion.

## TC-08: Reject an ineligible allocation

**Page:** Eligibility & Allocation (`/allocations`)

**Precondition:** Set the active rule's minimum attendance above the chosen learner's attendance, or use an Inactive learner when Active status is required.

**Steps:** Select that learner and an Available project, then submit the allocation.

**Expected result:** The allocation is rejected with an eligibility reason. No new allocation is added.

## TC-09: Prevent a duplicate active allocation

**Page:** Eligibility & Allocation (`/allocations`)

**Precondition:** The rule does not allow multiple active allocations. The learner already has an Active allocation.

**Steps:** Try to allocate the learner to another Available project.

**Expected result:** The allocation is rejected with a duplicate active allocation reason. No second Active allocation is added.

## TC-10: Create a milestone

**Page:** Delivery (`/delivery`)

**Precondition:** At least one allocation exists.

**Steps:** Choose an allocation, enter a milestone title and due date, and submit the form. A description is optional.

**Expected result:** The milestone appears in the milestone tracker with Pending status.

## TC-11: Update milestone status and progress

**Page:** Delivery (`/delivery`)

**Precondition:** The allocation has two milestones, both initially Pending.

**Steps:** Choose **Edit** under one milestone, set its status to Completed, and save. Repeat for the other milestone.

**Expected result:** The first update sets allocation completion to 50%. The second sets it to 100% and marks the allocation Completed. The milestone tracker shows both statuses as Completed.

## TC-12: Update a milestone due date

**Page:** Delivery (`/delivery`)

**Precondition:** At least one milestone exists.

**Steps:** Change the due date in that milestone's **Save Date** form and submit it.

**Expected result:** A success message appears. The milestone tracker and overdue status use the new due date after the page reloads.

## TC-13: Save a submission link

**Page:** Delivery (`/delivery`)

**Precondition:** At least one allocation exists.

**Steps:** Choose the allocation, enter a valid project URL and submission date, then save. Refresh the page.

**Expected result:** The submission table still shows the saved URL and date after refresh.

## TC-14: Record reviewer feedback without approval

**Page:** Delivery (`/delivery`)

**Precondition:** An Active allocation exists.

**Steps:** Choose the allocation, enter reviewer name, rating, and feedback. Set the status to Changes Requested and save.

**Expected result:** The feedback appears in the review history. The allocation is not marked Completed by this review.

## TC-15: Approve a review

**Page:** Delivery (`/delivery`)

**Precondition:** An Active allocation exists.

**Steps:** Record reviewer feedback with Approved status.

**Expected result:** The review appears in the history. The allocation becomes Completed with 100% completion.

## TC-16: Find an overdue milestone

**Pages:** Dashboard (`/`) and Reports (`/reports`)

**Precondition:** A milestone on an active allocation has a due date before today and a status other than Completed.

**Steps:** Open the dashboard and Reports page. Also try the overdue milestones CSV download.

**Expected result:** The milestone appears in the overdue list and report with its number of overdue days. It is included in the CSV export.

## TC-17: Check project completion calculation

**Page:** Reports (`/reports`)

**Precondition:** One project has two allocations with completion values of 50% and 100%.

**Steps:** Open the Project Completion Summary.

**Expected result:** The project shows an average progress of 75%, two total allocations, and the correct active and completed counts.

## TC-18: Verify saved records after refresh

**Pages:** Learners, Project Catalogue, Eligibility & Allocation, and Delivery

**Steps:** Create a learner, project, allocation, milestone, submission, and review. Refresh each relevant page.

**Expected result:** Each saved record remains visible with the same values and status after refresh.

## TC-19: Download feature reports

**Page:** Reports (`/reports`)

**Steps:** Download the project completion, overdue milestone, allocation register, learner progress, milestone status, and reviewer feedback CSV files.

**Expected result:** Each download opens as a CSV file with the matching report data and column headings.

## TC-20: Delete a learner and linked records

**Page:** Learners (`/learners`)

**Steps:** Choose **Delete** beside a learner. Confirm the browser prompt and reload the learner directory.

**Expected result:** The learner is removed. The confirmation explains that linked allocations, milestones, and reviews are also deleted, and those records no longer appear.

## TC-21: Edit allocation details

**Page:** Eligibility & Allocation (`/allocations`)

**Steps:** Choose **Edit** beside an allocation. Change its project, allocation date, due date, submission URL/date, or status, then save. Try changing the learner on an allocation with delivery history. Also try marking an allocation Completed below 100% completion.

**Expected result:** Allowed changes appear in the allocation register. Project changes pass eligibility and capacity checks and show a warning when delivery history exists. Learners cannot be changed after delivery history exists. Completed status is rejected until completion is 100%. Active allocations display as In Progress. Completion remains calculated from milestones and reviews.

## TC-22: Edit project catalogue details

**Page:** Project Catalogue (`/projects`)

**Steps:** Choose **Edit** for a project. Change its category, required skill, maximum slots, or status. Save and reload the catalogue.

**Expected result:** The catalogue shows the new values. The maximum slot count cannot be lower than the current active allocation count, and a project at capacity cannot be set to Available.

## TC-23: Delete or archive a project

**Page:** Project Catalogue (`/projects`)

**Steps:** Delete a project with no allocation history. Try deleting a project with allocation history. Open **Edit** for the project with history and set its status to Archived.

**Expected result:** A project without allocation history is deleted. A project with history is retained and must be archived, so its prior records remain available.

## TC-24: Cancel an allocation and reuse its slot

**Pages:** Eligibility & Allocation (`/allocations`)

**Precondition:** An active allocation exists and another eligible learner is available.

**Steps:** Choose **Cancel Allocation** and confirm. Allocate the freed project to the other learner.

**Expected result:** The original allocation is marked Dropped and its milestones, submission, and reviews remain as history. The project slot is freed and can be assigned to the other eligible learner.

## TC-25: Delete an allocation and linked delivery records

**Page:** Eligibility & Allocation (`/allocations`)

**Steps:** Choose **Delete Allocation** and confirm for an allocation that has milestones, a submission, and reviews.

**Expected result:** The allocation and its linked milestones, submission, and reviews are permanently removed. Project availability is recalculated.

## TC-26: Edit a milestone

**Page:** Delivery (`/delivery`)

**Precondition:** A milestone belongs to an active allocation.

**Steps:** Choose **Edit** under the milestone title. Change its title, description, due date, and status. Save and reload the Delivery page.

**Expected result:** The milestone shows the updated values. Allocation completion is recalculated from milestone statuses. Milestones on completed or cancelled allocations remain locked as history.

## TC-27: Delete a milestone

**Page:** Delivery (`/delivery`)

**Precondition:** A milestone belongs to an active allocation.

**Steps:** Choose **Delete** under the milestone title and confirm.

**Expected result:** The milestone is removed and allocation completion is recalculated. Milestones on completed or cancelled allocations cannot be deleted.

## TC-28: Edit reviewer feedback

**Page:** Delivery (`/delivery`)

**Steps:** Choose **Edit** beside a review. Change the reviewer name, feedback, rating, review date, or status. Save and reload the Delivery page.

**Expected result:** The review shows the updated values. Approving a review marks its allocation Completed at 100%. Removing the last approval recalculates allocation status from its milestones.

## TC-29: Delete reviewer feedback

**Page:** Delivery (`/delivery`)

**Steps:** Choose **Delete** beside a review and confirm.

**Expected result:** The review is removed. If it was the last Approved review, allocation completion is recalculated from its milestones.

## TC-30: Check status badge colors and wrapping

**Pages:** Eligibility & Allocation (`/allocations`) and Delivery (`/delivery`)

**Steps:** View an In Progress allocation, an In Progress milestone, and a review with In Review status.

**Expected result:** In Progress appears on one line in a yellow badge. Review statuses also remain on one line; In Review remains a separate review status.

## TC-31: Reject an unavailable project during allocation edit

**Page:** Eligibility & Allocation (`/allocations`)

**Precondition:** A project is Full or Archived.

**Steps:** Edit an allocation and select the unavailable project. Save the changes.

**Expected result:** The update is blocked, the edit page shows an error message, and the existing allocation remains unchanged.
