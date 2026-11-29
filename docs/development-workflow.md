# Development Workflow

## Purpose

This document defines the team's collaboration,
branching, code review and integration practices.

## Branching Strategy

The project uses a feature-branch workflow.

- The main branch contains the integrated application.
- Development work is performed in separate branches.
- Changes are integrated through pull requests.
- Direct implementation commits to main are avoided.

## Branch Naming

- feature/usXX-short-description
- tech/short-description
- fix/short-description
- docs/short-description

## Development Process

1. Select an assigned issue from the Sprint Backlog.
2. Move the issue to In Progress.
3. Create a dedicated branch.
4. Implement the required functionality.
5. Perform relevant tests.
6. Open a pull request referencing the issue.
7. Move the issue to Review & Test.
8. Obtain a review from another team member.
9. Resolve identified problems.
10. Merge the approved changes into main.
11. Complete verification and acceptance.
12. Close the issue when the applicable completion
    criteria have been satisfied.

## Pull Requests

Each pull request should include:

- A short description of the implemented changes.
- A reference to the related GitHub issue.
- Information about performed tests.
- Known limitations or unresolved problems, if any.

## Code Review

At least one other team member reviews the changes
before merging.

The review considers:

- Correctness of the implementation.
- Compliance with the requirements.
- Code readability and maintainability.
- Relevant tests and validation.
- Integration with existing functionality.

## Completion

Merging a pull request does not automatically mean
that a User Story is Done.

The agreed Definition of Done and Product Owner
acceptance must also be satisfied.

## Decision Status

Accepted – agreed by the project team.

The development workflow applies to all team members
throughout the project.
