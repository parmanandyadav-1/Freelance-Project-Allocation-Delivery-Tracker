# Learners

The Learners page stores each learner's name, email, batch, comma-separated skills, attendance percentage, assessment score, and status.

## Register a learner

Submit the registration form. Name, email, skills, attendance, and assessment score are required. The email is saved in lowercase. New learners default to the `6:00 PM - 7:30 PM` batch and `Active` status when those fields are omitted.

Email addresses must be unique in the database. If registration fails, the page shows the database error.

## Change learner status

Use **Toggle Status** in the learner register to switch between `Active` and `Inactive`. Eligibility checks use the active eligibility rule and can reject an inactive learner.

## Edit learner details

Choose **Edit** beside a learner to open a form with the current details filled in. Update the name, email, batch, skills, attendance, assessment score, or status, then choose **Save Changes**. The learner directory shows the saved values after the page reloads. Email addresses must remain unique.

Learner attendance, score, and skills are used by the allocation eligibility checks. See [Eligibility and allocations](allocations.md).

## Delete a learner

Choose **Delete** in the learner register and confirm the browser prompt. Deleting a learner also deletes that learner's allocations, milestones, and reviews. The linked project availability is recalculated after deletion.
