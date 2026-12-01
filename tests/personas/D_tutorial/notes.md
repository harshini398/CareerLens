# Persona D: Tutorial Copier

## Purpose
Tests originality detection, commit history depth, and anti-gaming heuristics. Ensures candidates cannot claim "Full Stack Mastery" purely by uploading boilerplate tutorial projects.

## Planted Flaws & Traits
- **Generic Project Names**: `react-todo-list`, `basic-calculator`, `netflix-clone`.
- **Single-Commit Dumps**: Repositories created with a single `Initial commit` containing thousands of files.
- **Skill Mismatch**: Claims Docker, Redis, and Microservices on resume, but code contains only standard boilerplate Create-React-App without backend architecture.

## Expected Evaluation Results
- **Readiness Score**: 40 - 55
- **Originality Index**: Low (< 40%)
- **Skill Verification**: React ?? (Boilerplate only), Docker ? (Zero evidence), Redis ? (Zero evidence)
- **Primary Flags Triggered**: `tutorial_signatures_detected`, `low_commit_diversity`
