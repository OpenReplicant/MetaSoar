"""System 1 skills (docs/system1-skills.md, M-19/M-21): a manifest, an observer interface, a runner with a model fallback.
A skill folder is an Agent Skill (SKILL.md) plus `system1.yaml`, `observers/`, `scripts/` and `cases/`; a harness that knows
nothing of System 1 still loads it."""
from .manifest import Manifest, ManifestError, load  # noqa: F401
from .runner import Runner, Decision  # noqa: F401
