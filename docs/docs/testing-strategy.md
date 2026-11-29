# Testing Strategy

## Purpose

Ensure that the Tourist Itinerary Management System
satisfies its functional requirements and the agreed
Definition of Done.

## Testing Tools

| Testing Area | Tool |
|---|---|
| Backend testing | Pytest |
| REST API testing | FastAPI TestClient |
| Frontend testing | Vitest |
| Component testing | React Testing Library |
| Database integration testing | PostgreSQL + PostGIS |
| Acceptance testing | Manual test cases |
| Continuous integration | GitHub Actions |

## Testing Levels

### Unit Testing

Verify individual functions, components and business rules.

### Integration Testing

Verify interactions between the frontend, backend,
REST API and database.

### Acceptance Testing

Verify each User Story against its Acceptance Conditions.

### Regression Testing

Verify that newly introduced changes do not break
previously implemented functionality.

## Testing Environment

- Local development environment for development tests.
- Separate test database to avoid modifying application data.
- GitHub Actions for automated continuous integration.

## Verification Process

- Prepare test cases based on Acceptance Conditions.
- Execute relevant automated and manual tests.
- Record actual results and Pass/Fail outcomes.
- Document identified defects.
- Resolve blocking defects before acceptance.
- Record verification evidence in the User Story issue.

## Responsibilities

- Developers implement and execute relevant automated tests.
- Team members review and independently verify functionality.
- The Product Owner verifies Acceptance Conditions
  and records the final acceptance decision.

## Decision Status

Accepted – agreed by the project team.
