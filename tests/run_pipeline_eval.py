import json
import os
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path("backend").resolve()))

from app.scoring.readiness_engine import calculate_readiness_score
from app.scoring.role_matcher import match_roles
from app.scoring.semantic_matcher import calculate_profile_semantic_match

def evaluate_persona(persona_folder: Path):
    notes_path = persona_folder / "notes.md"
    links_path = persona_folder / "links.json"
    
    with open(links_path, "r") as f:
        links = json.load(f)
        
    persona_id = persona_folder.name
    
    # Simulate extracted skills & stats based on persona traits
    if persona_id == "A_strong":
        skills = ["Python", "FastAPI", "React", "Docker", "PostgreSQL", "CI/CD", "Git"]
        github_stats = {
            "public_repos": 6,
            "stars": 12,
            "commit_count": 48,
            "languages": {"Python": 50, "TypeScript": 40, "HTML": 10},
            "activity_weeks": 24,
            "has_ci": True,
            "has_docker": True,
            "has_tests": True,
            "originality_score": 92.0
        }
    elif persona_id == "D_tutorial":
        skills = ["React", "JavaScript", "Node.js", "Docker", "Redis", "Kubernetes"]
        github_stats = {
            "public_repos": 3,
            "stars": 0,
            "commit_count": 3, # Single commit dumps
            "languages": {"JavaScript": 90, "HTML": 10},
            "activity_weeks": 2,
            "has_ci": False,
            "has_docker": False,
            "has_tests": False,
            "originality_score": 30.0 # Tutorial signature
        }
    elif persona_id == "G_designer":
        skills = ["Figma", "User Research", "Wireframing", "Usability Testing", "Design Systems", "Prototyping"]
        github_stats = None # No GitHub!
    else:
        return

    # 1. Run Role Matching
    role_matches = match_roles(skills)
    top_role = role_matches[0]["role_name"] if role_matches else "General Tech"
    
    # 2. Run Readiness Engine
    eval_result = calculate_readiness_score(
        resume_skills=skills,
        github_stats=github_stats,
        target_role=top_role,
        role_matches=role_matches
    )
    
    # Save output.json directly in the persona folder
    output_path = persona_folder / "output.json"
    with open(output_path, "w") as f:
        json.dump(eval_result, f, indent=2)
        
    print(f"[{persona_id}]")
    print(f"  -> Top Role: {top_role}")
    print(f"  -> Final Readiness Score: {eval_result['readiness_score']}/100 ({eval_result['performance_band']})")
    print(f"  -> Saved to: {output_path}")
    print()

def main():
    personas_dir = Path("tests/personas")
    print("=" * 70)
    print("EXECUTING CAREERLENS PIPELINE EVALUATION ON PERSONAS")
    print("=" * 70)
    
    for folder_name in ["A_strong", "D_tutorial", "G_designer"]:
        folder = personas_dir / folder_name
        if folder.exists():
            evaluate_persona(folder)
            
    print("=" * 70)
    print("Evaluation complete! All output.json files written.")

if __name__ == "__main__":
    main()
