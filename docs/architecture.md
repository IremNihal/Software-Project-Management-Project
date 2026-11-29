# Technology Stack and Architecture

## Project

Tourist Itinerary Management System

## Team Size

3 team members

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React + TypeScript |
| Backend | Python + FastAPI |
| Database | PostgreSQL + PostGIS |
| Interactive maps | Leaflet + OpenStreetMap |
| Communication | REST API |
| Version control | GitHub |

## System Architecture

The system follows a three-tier architecture:

- Presentation layer: React and TypeScript.
- Application layer: Python and FastAPI.
- Data layer: PostgreSQL and PostGIS.

The backend follows a modular monolithic architecture.

The frontend and backend are maintained within a single
GitHub repository.

## Rationale

- Suitable for a small development team.
- Supports incremental development across sprints.
- Supports geographic data and spatial queries.
- Separates presentation, business logic and data management.
- Facilitates collaboration, testing and maintenance.

## Decision Status

Accepted – agreed by the project team.

Additional implementation tools and libraries will be
defined during development environment setup.
