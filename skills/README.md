# Agent skills

Each folder is a self-contained skill in the open `SKILL.md` format (Agent Skills): a `SKILL.md` file
with instructions and metadata, and a `scripts/` folder with a Python script that uses the standard
library only.

| Skill | Use it for |
|---|---|
| [`fuel-blend-compliance`](fuel-blend-compliance/SKILL.md) | Predicting density, viscosity, flash point, cetane number and lower heating value of HVO, FAME, n-butanol, PODE/OME or HEFA-SPK blends in diesel, marine gas oil or Jet A-1, from typical or the user's own pure-fuel values, checking them against EN 590, ISO 8217 DMA or ASTM D7566, and finding the range of compliant blend shares |
| [`lifecycle-ghg-defaults`](lifecycle-ghg-defaults/SKILL.md) | Finding default life-cycle GHG values from IMO, FuelEU Maritime, RED II, CORSIA and the EU methods for RFNBOs and low-carbon fuels, China's electricity factors and R&D GREET 2024 results (ranges, and each published value with its table and row), comparing them on a stated basis, and computing FuelEU well-to-wake intensity and percentage savings |

## Installation

- Claude Code: copy the skill folder into `~/.claude/skills/` (all projects) or `.claude/skills/` (one
  project).
- Claude apps: compress the skill folder into a ZIP file and upload it in the skills settings.
- Other agents that read `SKILL.md` skills: place the folder where the agent loads skills from.

The scripts call `https://3yenergy.com/api/v1`, so the agent's environment must allow that host. If
the 3Y Green Fuels MCP server (`https://3yenergy.com/mcp`) is connected instead, the skills use its tools
and the scripts are not needed. Set `GREEN_FUELS_API` to point the scripts at another deployment of the
same API.

## Scope

The skills give indicative predictions and published default values. They do not replace laboratory
tests or the official texts of standards and regulations.
