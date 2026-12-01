import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("backend").resolve()))
from app.scoring.readiness_engine import calculate_readiness

PERSONA_INPUTS = {
    "A_strong": {
        "target_role": "Full Stack Engineer",
        "demand": {"Python": 80, "React": 80, "Docker": 70, "PostgreSQL": 70},
        "candidate": {
            "claimed_skills": [
                {"name": "Python", "claimed_level": "Expert"},
                {"name": "React", "claimed_level": "Advanced"},
                {"name": "Docker", "claimed_level": "Advanced"},
            ],
            "evidence": {
                "Python": {"score": 90},
                "React": {"score": 85},
                "Docker": {"score": 82},
                "PostgreSQL": {"score": 85},
            },
            "github_signals": {
                "project_quality_score": 88,
                "consistency_score": 90,
                "engineering_score": 85,
                "documentation_score": 82,
                "repositories_analyzed": 6,
                "recent_activity": True,
            },
        },
    },
    "B_inflated": {
        "target_role": "Frontend Engineer",
        "demand": {"React": 80, "TypeScript": 75, "Docker": 60, "Kubernetes": 60},
        "candidate": {
            "claimed_skills": [
                {"name": "Docker", "claimed_level": "Expert"},
                {"name": "Kubernetes", "claimed_level": "Expert"},
                {"name": "React", "claimed_level": "Expert"},
            ],
            "evidence": {
                "React": {"score": 55},
                "TypeScript": {"score": 40},
                "Docker": {"score": 0},
                "Kubernetes": {"score": 0},
            },
            "github_signals": {
                "project_quality_score": 45,
                "consistency_score": 40,
                "engineering_score": 30,
                "documentation_score": 45,
                "repositories_analyzed": 2,
                "recent_activity": False,
            },
        },
    },
    "C_beginner": {
        "target_role": "Frontend Engineer",
        "demand": {"JavaScript": 85, "HTML/CSS": 80, "React": 75, "Git": 70},
        "candidate": {
            "claimed_skills": [{"name": "JavaScript", "claimed_level": "Beginner"}],
            "evidence": {
                "JavaScript": {"score": 50},
                "HTML/CSS": {"score": 60},
                "React": {"score": 25},
                "Git": {"score": 40},
            },
            "github_signals": {
                "project_quality_score": 40,
                "consistency_score": 30,
                "engineering_score": 25,
                "documentation_score": 35,
                "repositories_analyzed": 1,
                "recent_activity": True,
            },
        },
    },
    "D_tutorial": {
        "target_role": "Frontend Engineer",
        "demand": {"React": 80, "JavaScript": 70, "Docker": 60, "Node.js": 60},
        "candidate": {
            "claimed_skills": [
                {"name": "React", "claimed_level": "Expert"},
                {"name": "Docker", "claimed_level": "Expert"},
                {"name": "Kubernetes", "claimed_level": "Advanced"},
            ],
            "evidence": {
                "React": {"score": 45},
                "JavaScript": {"score": 50},
                "Docker": {"score": 5},
                "Node.js": {"score": 20},
            },
            "github_signals": {
                "project_quality_score": 35,
                "consistency_score": 28,
                "engineering_score": 25,
                "documentation_score": 30,
                "repositories_analyzed": 3,
                "recent_activity": False,
            },
        },
    },
    "G_designer": {
        "target_role": "UI/UX Designer",
        "demand": {"Figma": 90, "User Research": 85, "Wireframing": 80, "Prototyping": 80},
        "candidate": {
            "claimed_skills": [
                {"name": "Figma", "claimed_level": "Expert"},
                {"name": "User Research", "claimed_level": "Advanced"},
                {"name": "Wireframing", "claimed_level": "Expert"},
            ],
            "evidence": {
                "Figma": {"score": 85},
                "User Research": {"score": 80},
                "Wireframing": {"score": 85},
                "Prototyping": {"score": 80},
            },
            "github_signals": {
                "project_quality_score": 75,
                "consistency_score": 70,
                "engineering_score": 60,
                "documentation_score": 80,
                "repositories_analyzed": 0,
                "recent_activity": True,
            },
        },
    },
}

def main():
    personas_dir = Path("tests/personas")
    print("=" * 65)
    print("CAREERLENS GOLDEN PERSONA PIPELINE EVALUATION")
    print("=" * 65)
    for persona_id, spec in PERSONA_INPUTS.items():
        folder = personas_dir / persona_id
        if not folder.exists():
            continue
        result = calculate_readiness(spec["candidate"], spec["demand"])
        result["target_role"] = spec["target_role"]
        result["persona_id"] = persona_id
        out_path = folder / "output.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"{persona_id:<12} | {spec['target_role']:<20} | Score: {result['readiness_score']}/100 | -> {out_path}")
    print("=" * 65)

if __name__ == "__main__":
    main()
