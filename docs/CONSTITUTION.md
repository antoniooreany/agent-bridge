# Project Constitution: Origin Bridge

Version: 1.0.0
Status: Active

## 0. Document Purpose
This document establishes immutable development principles for the Origin Bridge project.
Any specification, task, branch, or code contradicting this constitution is invalid until corrected or until the constitution is revised by explicit version increment.

Document Hierarchy:
1. Constitution (CONSTITUTION.md) — Principles.
2. Specification (SPECIFICATION.md) — What we build and why (behavioral).
3. Plan (PLAN.md) — Architecture, components, branches.
4. Tasks (TASKS.md) — Atomic implementation steps with TDD.

## 1. Specification Before Code
1.1. No implementation code shall be written without an approved specification describing the expected behavior.
1.2. The specification describes WHAT and WHY, not class names or internal implementation details.
1.3. Behavior changes must start with updating the specification first.

## 2. Test-Driven Development (TDD)
2.1. Red-Green-Refactor is mandatory: write a failing test first (Red), write minimal code to pass (Green), then refactor.
2.2. No task is complete without automated tests proving its behavior.
2.3. Unstable external dependencies must have isolated unit tests (fakes/mocks) and separately marked integration tests (@pytest.mark.integration).
2.4. A test that was never seen failing is unproven.

## 3. Gitflow Workflow
3.1. Main branches: main (production-ready stable releases), develop (integration branch).
3.2. Temporary branches: eature/*, 
elease/*, hotfix/*.
3.3. Direct commits to main or develop are prohibited.
3.4. Feature branches are merged only after all tests pass and documentation is updated.

## 4. Unstable External Dependency Handling
4.1. External tools with unstandardized behavior (e.g. CLI wrappers) must be isolated behind project adapters.
4.2. Adapters must explicitly validate output shapes and raise explicit AdapterError upon mismatch.
4.3. Empirical assumptions must be documented with verification timestamps.

## 5. Secret Management
5.1. API keys and tokens must NEVER be committed to version control.
5.2. Secrets must be read exclusively from environment variables.

## 6. Codebase Language & Style
6.1. The codebase, code comments, and documentation must be entirely in English.
6.2. Magic numbers are prohibited; use named constants.
