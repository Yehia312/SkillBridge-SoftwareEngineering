import json
from pathlib import Path

PREREQUISITES = {
    "docker": ["git", "linux"],
    "kubernetes": ["docker"],
    "fastapi": ["python", "rest apis"],
    "react": ["html", "css", "javascript"],
    "nextjs": ["react"],
}


def load_resources(file_path="backend/data/learning_resources.json"):
    return json.loads(Path(file_path).read_text(encoding="utf-8-sig"))


def _build_tasks(skill_name, resources):
    first_res = resources[0] if resources else {}
    res_title = first_res.get("title", f"{skill_name} official documentation") if isinstance(first_res, dict) else str(first_res)
    return [
        {"id": "learn", "title": "Learn the concept", "detail": f"Study {skill_name} basics via {res_title}", "completed": False},
        {"id": "practice", "title": "Practice", "detail": f"Solve exercises on {skill_name}", "completed": False},
        {"id": "mini_project", "title": "Build a mini-project", "detail": f"Apply {skill_name} in a small task", "completed": False},
        {"id": "completed", "title": "Mark as completed", "detail": f"Confirm readiness for {skill_name}", "completed": False},
    ]


def _order_by_prerequisites(skills_list, norm_map):
    ordered = []
    remaining = list(skills_list)
    added = set()

    while remaining:
        progressed = False
        next_remaining = []
        for skill in remaining:
            key = skill.strip().lower()
            prereqs = [p for p in PREREQUISITES.get(key, []) if p in norm_map and p not in added]
            if not prereqs:
                ordered.append(skill)
                added.add(key)
                progressed = True
            else:
                next_remaining.append(skill)
        if not progressed:
            for skill in next_remaining:
                key = skill.strip().lower()
                if key not in added:
                    ordered.append(skill)
                    added.add(key)
            break
        remaining = next_remaining

    return ordered


def generate_roadmap(missing_skills, resources=None):
    catalog = resources if resources is not None else load_resources()
    if isinstance(catalog, dict):
        norm_map = {k.strip().lower(): (k.strip(), v if isinstance(v, list) else [v]) for k, v in catalog.items()}
    else:
        norm_map = {}
        for item in catalog:
            skill_label = str(item.get("skill", "")).strip()
            if skill_label:
                norm_map.setdefault(skill_label.lower(), (skill_label, []))
                norm_map[skill_label.lower()][1].append(item)

    unique_skills = []
    seen = set()
    for skill in missing_skills:
        key = skill.strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique_skills.append(skill.strip())

    ordered_skills = _order_by_prerequisites(unique_skills, norm_map)

    steps = []
    for skill in ordered_skills:
        key = skill.lower()
        canonical_name, res_list = norm_map.get(key, (skill, []))
        steps.append({
            "step": len(steps) + 1,
            "skill": canonical_name,
            "prerequisites": [p for p in PREREQUISITES.get(key, []) if p in seen],
            "resources": res_list,
            "tasks": _build_tasks(canonical_name, res_list),
        })

    return {"total_steps": len(steps), "roadmap": steps}