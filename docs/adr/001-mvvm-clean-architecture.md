# ADR-001: MVVM + Clean Architecture Pattern

**Date**: 2026-05-07  
**Status**: ACCEPTED  
**Stakeholders**: Engineering, Architecture

## Problem

PitViper needs an architecture that:
1. Scales to hundreds of thousands of lines of code
2. Enables comprehensive testing without a running GUI
3. Allows independent development and replacement of subsystems
4. Maintains clear separation between business logic and UI
5. Supports long-term maintainability (decades)

## Decision

Use **MVVM (Model-View-ViewModel)** layered over **Clean Architecture** with strict separation of concerns:

```
┌─ Domain Layer (core/)
│  ├─ Models: Pure data classes
│  └─ Use Cases: Business logic interactors
│  └─ Dependencies: ZERO external
│
├─ Data Layer (data/)
│  ├─ Repositories: File, LSP, Git, AI
│  └─ Service Adapters: External integrations
│  └─ Dependencies: Only domain models + stdlib
│
├─ ViewModel Layer (viewmodels/)
│  ├─ State: Observable presentation state
│  └─ Commands: User actions and responses
│  └─ Dependencies: Domain + Data layers + Qt (signal/slots only)
│
└─ View Layer (ui/)
   ├─ Widgets: PySide6 components
   └─ Panels: Editor, Terminal, Project, etc.
   └─ Dependencies: ViewModel layer only (observes signals)
```

## Key Rules

1. **Domain layer isolation**:
   - Zero Qt imports
   - Zero external dependencies
   - Fully testable with plain Python `unittest`

2. **Data layer abstraction**:
   - Repositories provide interface boundaries
   - Adapters for external services (LSP, Git, AI)
   - All operations local-first (no cloud defaults)

3. **ViewModel as translator**:
   - Converts domain models → presentation state
   - Qt-aware but not Qt-rendering
   - Observable via signals for UI binding

4. **View as thin renderer**:
   - Pure PySide6 widgets
   - Observes ViewModel signals
   - Emits user actions back to ViewModel

## Rationale

1. **Testability**: Domain logic tested without Qt overhead
2. **Modularity**: Each layer independently replaceable
3. **Maintainability**: Clear responsibility boundaries
4. **Scalability**: Enables growth without architectural debt
5. **Offline-first**: Data layer ensures all operations default to local

## Consequences

### Positive
- ✅ 80%+ test coverage achievable
- ✅ Easy to add new LSP servers/AI backends
- ✅ Domain logic never couples to Qt/UI frameworks
- ✅ Clear code review guidelines

### Negative
- ❌ More files/boilerplate than monolithic approach
- ❌ Requires discipline to maintain layer boundaries
- ❌ Learning curve for new contributors

## Trade-offs

**Considered alternatives**:
1. **Monolithic approach**: Simpler initially, unmaintainable at scale ❌
2. **MVP only**: Misses domain layer benefits ❌
3. **Redux pattern**: Overkill for single-user desktop app ❌

**Chosen**: MVVM + Clean Architecture ✅

## Implementation Notes

- Use dataclasses for models (immutable where possible)
- Use ABC for repository interfaces
- Use Qt signals for ViewModel→View communication
- Use dependency injection for repository creation
l

---

