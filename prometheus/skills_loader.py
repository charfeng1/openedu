"""Skills loader for Prometheus - loads and manages Claude Skills"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List

SKILLS_DIR = Path(__file__).parent.parent / "skills"


def parse_yaml_frontmatter(content: str) -> tuple[Dict[str, str], str]:
    """Parse YAML frontmatter from markdown content"""
    # Match YAML frontmatter between --- delimiters
    frontmatter_pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
    match = re.match(frontmatter_pattern, content, re.DOTALL)

    if not match:
        return {}, content

    frontmatter_text = match.group(1)
    body = match.group(2)

    # Simple YAML parser for our needs (name and description only)
    metadata = {}
    for line in frontmatter_text.split('\n'):
        if ':' in line:
            key, value = line.split(':', 1)
            metadata[key.strip()] = value.strip()

    return metadata, body


def load_skill(skill_name: str) -> Dict[str, str]:
    """Load a single skill's content and metadata from SKILL.md with YAML frontmatter"""
    skill_path = SKILLS_DIR / skill_name

    if not skill_path.exists():
        raise FileNotFoundError(f"Skill '{skill_name}' not found at {skill_path}")

    # Load SKILL.md with YAML frontmatter
    skill_md_path = skill_path / "SKILL.md"
    if not skill_md_path.exists():
        raise FileNotFoundError(f"Skill instructions not found: {skill_md_path}")

    with open(skill_md_path) as f:
        content = f.read()

    # Parse frontmatter and body
    metadata, instructions = parse_yaml_frontmatter(content)

    if not metadata.get("name") or not metadata.get("description"):
        raise ValueError(f"Skill '{skill_name}' missing required frontmatter fields (name, description)")

    return {
        "name": metadata["name"],
        "description": metadata["description"],
        "instructions": instructions,
    }


def load_all_skills() -> Dict[str, Dict[str, str]]:
    """Load all available skills"""
    skills = {}

    if not SKILLS_DIR.exists():
        return skills

    for skill_dir in SKILLS_DIR.iterdir():
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
            try:
                skill_name = skill_dir.name
                skills[skill_name] = load_skill(skill_name)
            except Exception as e:
                print(f"Warning: Failed to load skill '{skill_dir.name}': {e}")

    return skills


def format_skills_for_system_prompt() -> str:
    """Format all skills into a system prompt section"""
    skills = load_all_skills()

    if not skills:
        return ""

    prompt_parts = ["\n\n## Available Skills\n"]
    prompt_parts.append(
        "You have access to specialized skills that provide detailed workflows for specific tasks. "
        "When a task matches a skill's purpose, follow the skill's instructions carefully.\n"
    )

    for skill_name, skill_data in skills.items():
        prompt_parts.append(f"\n### Skill: {skill_name}\n")
        prompt_parts.append(f"**Description:** {skill_data['description']}\n\n")
        prompt_parts.append(skill_data["instructions"])
        prompt_parts.append("\n---\n")

    return "".join(prompt_parts)


def get_skill_names() -> List[str]:
    """Get list of available skill names"""
    skills = load_all_skills()
    return list(skills.keys())
