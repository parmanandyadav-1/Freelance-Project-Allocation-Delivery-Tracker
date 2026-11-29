# Project catalogue

The Project Catalogue page lets staff add project briefs and review slot usage.

Each project has a unique code, title, description, category, difficulty, maximum active slots, optional required skill, and availability. New projects default to the `Python & SQL` category, `Intermediate` difficulty, three active slots, and `Available` availability.

Availability can be set to `Available`, `Full`, or `Archived`. Allocation logic marks a project `Full` when its active allocation count reaches its slot limit and returns it to `Available` when active slots open. Archived projects are left archived by this automatic update.

The catalogue shows active and completed allocation counts for each project. A project must be `Available` and have capacity to pass allocation eligibility checks.

Choose **Edit** in a catalogue row to update its category, required skill, maximum active slots, or status. The maximum cannot be lower than the current number of active allocations. A project at its slot limit cannot be marked Available. Completed allocations do not count toward active capacity.

A project with no allocation history can be permanently deleted from its catalogue row. Projects with any allocation history must be archived through **Edit**, preserving the allocation records.
