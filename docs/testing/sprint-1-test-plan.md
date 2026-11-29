# Sprint 1 – Test Plan

## 1. Objective

Verify that the functionality implemented during Sprint 1
satisfies the Acceptance Conditions of US01–US05 and
complies with the agreed Definition of Done.

## 2. Scope

- US01 – Create draft itinerary
- US02 – Add and edit geolocated fixed stops
- US03 – Order stops and calculate segments
- US04 – Publish itinerary
- US05 – Browse published itineraries

## 3. Test Environment

- Frontend: React + TypeScript
- Backend: Python + FastAPI
- Database: PostgreSQL + PostGIS
- Maps: Leaflet + OpenStreetMap
- Environment: Dedicated test environment
- Version/release: To be recorded
- Test date: To be recorded
- Tester: To be assigned

## 4. Test Prerequisites

- Application components are running.
- Test database is available.
- Authentication and authorization are functional.
- Two editor test accounts are available.
- Public access without authentication is available.
- Suitable test data has been prepared.

## 5. Test Data

### Users

- Editor A: Responsible editor.
- Editor B: Unauthorized editor for Editor A's itinerary.
- Tourist: Unauthenticated visitor.

### Sample Itinerary

- Title: Discover Camerino
- Theme: Cultural heritage
- Description: A thematic visit to Camerino.
- Geographic area: Camerino, Italy

### Sample Fixed Stops

| Stop | Name | Latitude | Longitude |
|---|---|---:|---:|
| A | Historic Centre | 43.1350 | 13.0680 |
| B | University Area | 43.1380 | 13.0700 |
| C | Panoramic Point | 43.1320 | 13.0650 |

Coordinates are illustrative test data.

## 6. Test Cases

### US01 – Create Draft Itinerary

| Test ID | AC | Test procedure | Expected result | Status |
|---|---|---|---|---|
| TC-US01-01 | AC01 | Log in as Editor A. Enter all mandatory itinerary fields and save. | Itinerary is created successfully. | Not tested |
| TC-US01-02 | AC02 | Check the created itinerary status and public catalog. | Status is Draft and the itinerary is not publicly visible. | Not tested |
| TC-US01-03 | AC03 | Create two itineraries and inspect their identifiers and ownership. | Each has a unique ID and the correct responsible editor. | Not tested |
| TC-US01-04 | AC04 | Attempt creation with missing or invalid mandatory fields. Repeat for each field. | Validation errors appear and no invalid itinerary is saved. | Not tested |
| TC-US01-05 | AC05 | Leave and reopen the saved draft. | Previously saved data is displayed correctly. | Not tested |

### US02 – Add and Edit Fixed Stops

| Test ID | AC | Test procedure | Expected result | Status |
|---|---|---|---|---|
| TC-US02-01 | AC01 | Open a draft and add a stop with name, description and valid coordinates. | Stop is saved successfully. | Not tested |
| TC-US02-02 | AC02 | Inspect the stop list and map. | The added stop appears in both representations. | Not tested |
| TC-US02-03 | AC03 | Modify a stop's data, save and reopen it. | Updated data is displayed correctly. | Not tested |
| TC-US02-04 | AC04 | Attempt to save latitude 91 or -91 and longitude 181 or -181 in separate tests. | Invalid coordinates are rejected. | Not tested |
| TC-US02-05 | AC05 | Log in as Editor B and attempt to modify Editor A's stops, including through the API. | Modification is denied and data remains unchanged. | Not tested |

### US03 – Order Stops and Calculate Segments

| Test ID | AC | Test procedure | Expected result | Status |
|---|---|---|---|---|
| TC-US03-01 | AC01 | Set the sequence of three stops to A, B, C. | Explicit sequence is established. | Not tested |
| TC-US03-02 | AC02 | Change the sequence to C, A, B, save and reopen. | Stops appear in the new order. | Not tested |
| TC-US03-03 | AC03 | Attempt to submit a duplicate stop and, separately, a stop belonging to another itinerary. | Both invalid sequences are rejected. | Not tested |
| TC-US03-04 | AC04 | Change the sequence from A, B, C to C, A, B. | Segments change from A-B and B-C to C-A and A-B. | Not tested |
| TC-US03-05 | AC05 | Compare stop descriptions and coordinates before and after reordering. | Descriptive and geographic data remain unchanged. | Not tested |

### US04 – Publish Itinerary

| Test ID | AC | Test procedure | Expected result | Status |
|---|---|---|---|---|
| TC-US04-01 | AC01 | Attempt to publish an itinerary containing all required fields and at least two valid stops. | Publication is permitted. | Not tested |
| TC-US04-02 | AC02 | Confirm publication of a valid draft. | Status changes from Draft to Published. | Not tested |
| TC-US04-03 | AC03 | Open the public catalog after publication. | Published itinerary appears in the catalog. | Not tested |
| TC-US04-04 | AC04 | Compare the public stop sequence with the sequence saved at publication. | The same stops appear in exactly the same order. | Not tested |
| TC-US04-05 | AC05 | Attempt publication with missing required fields, fewer than two stops or invalid stops. | Publication is prevented and shortcomings are indicated. | Not tested |
| TC-US04-06 | AC06 | Inspect participation status after publishing a new itinerary. | Publication does not automatically open operator participation. | Not tested |

### US05 – Browse Published Itineraries

| Test ID | AC | Test procedure | Expected result | Status |
|---|---|---|---|---|
| TC-US05-01 | AC01 | Open the public catalog without logging in. | Published itineraries are accessible. | Not tested |
| TC-US05-02 | AC02 | Inspect an itinerary in the catalog. | Title, theme and short description are displayed. | Not tested |
| TC-US05-03 | AC03 | Open a published itinerary. | Description, ordered stops and their map positions are displayed. | Not tested |
| TC-US05-04 | AC04 | Search for a draft in the catalog and attempt direct access through public views. | Draft is neither listed nor publicly accessible. | Not tested |
| TC-US05-05 | AC05 | Open the catalog in an environment containing no published itineraries. | An understandable empty-state message is displayed. | Not tested |

## 7. Test Execution Summary

| User Story | Test Cases | Passed | Failed | Not Tested |
|---|---:|---:|---:|---:|
| US01 | 5 | 0 | 0 | 5 |
| US02 | 5 | 0 | 0 | 5 |
| US03 | 5 | 0 | 0 | 5 |
| US04 | 6 | 0 | 0 | 6 |
| US05 | 5 | 0 | 0 | 5 |
| Total | 26 | 0 | 0 | 26 |

## 8. Defect Management

Identified defects are recorded as GitHub issues
using the bug label.

Each defect should include:

- Related User Story and test case ID.
- Steps to reproduce.
- Expected result.
- Actual result.
- Severity.
- Supporting evidence.

Failed tests must be repeated after corrections.

## 9. Acceptance and Completion

A User Story can be accepted when:

- All its Acceptance Conditions have passed.
- Relevant automated tests have passed.
- No blocking defects remain open.
- Verification evidence has been recorded.
- The agreed Definition of Done is satisfied.
- Product Owner acceptance has been recorded.

## 10. References

- Original User Stories and Acceptance Conditions
- Definition of Done
- Testing Strategy
- Development Workflow
- GitHub User Story issues

## 11. Status

Test plan prepared.
Test execution pending implementation.
