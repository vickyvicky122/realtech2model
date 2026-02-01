# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repository has BMAD (BMad Method) v6.0.0-Beta.4 installed - a structured workflow system for AI-assisted software development. The project name is "realtech2".

## BMAD Architecture

### Directory Structure
- `_bmad/` - BMAD framework installation
  - `core/` - Core module (agents, tasks, workflows, resources)
  - `bmm/` - BMM module (Business Method Module with agents, workflows, teams)
  - `_config/` - Configuration files, manifests, agent customizations
- `docs/` - Output folder for generated documents
  - `planning-artifacts/` - PRDs, architecture docs, UX designs, epics/stories
  - `implementation-artifacts/` - Sprint status, story files, retrospectives
- `.claude/commands/` - Slash commands for Claude Code integration

### Key Configuration Files
- `_bmad/core/config.yaml` - Core settings (user_name, communication_language, output_folder)
- `_bmad/bmm/config.yaml` - Project settings (project_name, artifact paths)
- `_bmad/_config/manifest.yaml` - Module installation manifest

## BMAD Workflow Phases

The BMM module follows a 4-phase development workflow:

1. **1-analysis** - Research, brainstorming, product brief creation
2. **2-planning** - PRD creation, UX design
3. **3-solutioning** - Architecture, epics and stories, implementation readiness check
4. **4-implementation** - Sprint planning, story development, code review, retrospective

## Available Agents

Located in `_bmad/bmm/agents/`:
- `analyst.md` - Business Analyst for research and brief creation
- `pm.md` - Product Manager for PRD and epics/stories
- `architect.md` - Technical Architect for architecture decisions
- `dev.md` - Developer for story implementation
- `sm.md` - Scrum Master for sprint management
- `ux-designer.md` - UX Designer for user experience design
- `quinn.md` - QA automation agent
- `quick-flow-solo-dev.md` - Quick development without full planning

## Common Commands

Use `/bmad-help` at any time to get guidance on next steps.

Key slash commands (in `.claude/commands/`):
- `/bmad-help` - Get workflow guidance
- `/bmad-bmm-quick-spec` - Quick technical specification
- `/bmad-bmm-quick-dev` - Quick development without extensive planning
- `/bmad-bmm-create-prd` - Create PRD (tri-modal: Create, Validate, Edit)
- `/bmad-bmm-create-architecture` - Architecture documentation
- `/bmad-bmm-dev-story` - Implement story tasks
- `/bmad-bmm-code-review` - Adversarial code review
- `/bmad-bmm-sprint-planning` - Generate sprint status tracking

## Agent Activation Protocol

When loading any BMAD agent:
1. Agent reads config from `_bmad/bmm/config.yaml` (or `core/config.yaml`)
2. Stores session variables: `{user_name}`, `{communication_language}`, `{output_folder}`
3. Presents menu and waits for user input
4. Processes user selection via workflow/exec/action handlers

## Workflow Execution

Workflows use step-file architecture:
- Each step is a self-contained instruction file
- Steps are loaded just-in-time (never preload future steps)
- Execute steps sequentially, no skipping
- Track progress in output file frontmatter via `stepsCompleted` array
- Halt at menus and wait for user input

## Key Manifests

Located in `_bmad/_config/`:
- `bmad-help.csv` - Complete workflow catalog with phases, sequences, and agents
- `agent-manifest.csv` - All available agents
- `workflow-manifest.csv` - Workflow definitions
- `task-manifest.csv` - Available tasks
