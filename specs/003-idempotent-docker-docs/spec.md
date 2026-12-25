# Feature Specification: Idempotent Docker Docs

**Feature Branch**: `chore/idempotent-docs`

**Created**: 2026-08-26

**Status**: Draft

**Input**: User description: "Base URL for the Email Validation API... Run the Docker container... сделай их идемпотентными, внеси изменения в документацию"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Idempotent Container Deployment (Priority: P1)

As a developer or system administrator, I want to be able to repeatedly run the Docker deployment commands for the Email Validation API without encountering "name already in use" or "port already allocated" errors, so that my CI/CD pipeline and local development workflows are robust and reliable.

**Why this priority**: It is the core requirement given by the user to make deployment idempotent.

**Independent Test**: Can be fully tested by running the updated deployment commands twice in a row; the second run should cleanly replace the first container without throwing an error.

**Acceptance Scenarios**:

1. **Given** no existing container named `email-validator-app`, **When** the deployment commands are executed, **Then** a new container is successfully created and started on port 8080.
2. **Given** an existing running container named `email-validator-app`, **When** the deployment commands are executed, **Then** the existing container is gracefully stopped and removed, and a new container is successfully created and started on port 8080.

---

### Edge Cases

- What happens when the container exists but is already stopped? The `docker rm` command should still remove it before `docker run`.
- How does the script handle environments where Docker is not installed or the user lacks permissions? (Out of scope, assume standard Docker environment).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The deployment instructions MUST explicitly name the container (e.g., `--name email-validator-app`).
- **FR-002**: The deployment instructions MUST include commands to forcefully stop any existing container with the same name before starting a new one.
- **FR-003**: The deployment instructions MUST include commands to forcefully remove any existing container with the same name before starting a new one.
- **FR-004**: The stop/remove commands MUST NOT cause the script to exit with an error if the container does not exist (e.g., using `|| true`).
- **FR-005**: The documentation MUST reflect these changes clearly in Markdown format.

### Key Entities

- **Docker Container**: Represents the running instance of the Email Validation API.
- **Documentation File (README/deploy.md)**: The artifact that stores these instructions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Running the documented deployment snippet multiple times consecutively succeeds 100% of the time.
- **SC-002**: Documentation clearly explains why the `stop` and `rm` steps are included for idempotency.

## Assumptions

- Users have a `.env` file present in the same directory where the command is executed.
- Docker is correctly installed and accessible by the executing user without needing `sudo` (or they know to prepend it).
