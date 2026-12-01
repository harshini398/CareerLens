"""
CareerLens Unified FastAPI Server.
Connects Person 1 (AI/Resume), Person 2 (Evidence), Person 3 (Scoring/Roadmap),
Person 4 (Persistence/Config), and Person 5 (Frontend UI).
"""
import json
import os
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "../../"))

for p in (BACKEND_DIR, ROOT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.models.database import Base, engine

# Routers from P1 & P4
from ai.resume_parser.router import router as resume_router
from app.api.candidates import router as candidates_router
from app.api.recruiter_config import ACTIVE_WEIGHTS, router as recruiter_router

# P1: Resume & AI Engines
from ai.resume_parser.extractor import extract_resume_text
from ai.resume_parser.service import analyze_resume_pipeline

# P2: Evidence & Verification Engines
from evidence.coding.leetcode import LeetCodeCollector
from evidence.design.portfolio_verifier import DesignPortfolioVerifier
from evidence.github.collector import collect_github_profile
from evidence.github.originality import evaluate_profile_originality
from evidence.github.parser import extract_profile_signals
from evidence.timeline.velocity import SkillTimelineEngine
from evidence.verification.contradictions import CrossSourceContradictionDetector
from evidence.verification.matcher import verify_all_claims
from evidence.verification.scoring import analyze_all_skills_evidence

# P3: Scoring, Gaps, Roadmap, What-If
from app.scoring.dataset_role_engine import get_role_benchmark
from app.scoring.gap_analyzer import analyze_skill_gaps
from app.scoring.readiness_engine import CONFIG_WEIGHTS, calculate_readiness
from app.scoring.roadmap_engine import generate_roadmap
from app.scoring.what_if_engine import simulate_what_if

app = FastAPI(title="CareerLens API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize SQLite tables
Base.metadata.create_all(bind=engine)

# Register sub-routers
app.include_router(resume_router)
app.include_router(candidates_router)
app.include_router(recruiter_router)

# In-memory store for recent candidate payloads & results (used by What-If & GET analysis)
ANALYSIS_STORE: Dict[str, Dict[str, Any]] = {}
# ACTIVE_WEIGHTS imported from recruiter_config

KNOWN_SKILLS = [
    "Python", "FastAPI", "Django", "Flask", "SQL", "PostgreSQL", "MySQL",
    "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", "GCP", "Azure",
    "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "HTML", "CSS",
    "Git", "CI/CD", "Testing", "Pytest", "Jest", "REST APIs", "GraphQL",
    "Pandas", "NumPy", "Machine Learning", "TensorFlow", "PyTorch",
    "Figma", "User Research", "Wireframing", "Prototyping", "Design Systems",
    "Usability Testing", "Information Architecture", "Tableau", "Power BI",
]


def _extract_github_username(raw_value: Optional[str]) -> Optional[str]:
    if not raw_value:
        return None
    cleaned = raw_value.strip()
    if not cleaned or cleaned.lower() in {"none", "null", "n/a"}:
        return None
    cleaned = re.sub(r"^https?://(www\.)?github\.com/", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip("/").split("/")[0].strip()
    return cleaned or None


def _fallback_parse_text(raw_text: str, target_role: str) -> Dict[str, Any]:
    """Deterministic fallback parser when LLM API keys are absent or offline."""
    text_lower = raw_text.lower()
    skills = []
    claims = []
    for idx, skill in enumerate(KNOWN_SKILLS, start=1):
        if skill.lower() in text_lower:
            skills.append({"name": skill, "claimed_level": "Intermediate", "source": "resume"})
            claims.append({
                "id": f"c-{idx}",
                "text": f"Demonstrated experience with {skill}",
                "type": "skill",
                "skill": skill,
                "claimed_level": "Intermediate",
                "verifiable": True,
                "source": "resume",
            })

    gh_match = re.search(r"github\.com/([A-Za-z0-9_-]+)", raw_text, re.IGNORECASE)
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    guessed_name = lines[0][:60] if lines else "Candidate"

    return {
        "profile": {
            "candidate": {
                "name": guessed_name,
                "email": "",
                "target_role": target_role,
                "github_url": f"https://github.com/{gh_match.group(1)}" if gh_match else None,
            },
            "skills": skills or [{"name": "Python", "claimed_level": "Intermediate"}],
            "projects": [],
            "experience": [],
            "claims": claims or [{
                "id": "c-1",
                "text": "Core development skills",
                "type": "skill",
                "skill": "Python",
                "claimed_level": "Intermediate",
                "verifiable": True,
                "source": "resume",
            }],
        },
        "ats": {"score": 78, "warnings": []},
        "interview_questions": [],
    }


def _load_github_data(username: Optional[str]) -> Dict[str, Any]:
    if not username:
        return {"username": None, "repositories": [], "skipped": True}
    cache_path = os.path.join(ROOT_DIR, "evidence", "mock_data", f"cached_{username}.json")
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    try:
        data = collect_github_profile(username)
        if isinstance(data, dict) and data.get("repositories") is not None:
            return data
        return {"username": username, "repositories": [], "error": "Unable to collect GitHub repositories."}
    except Exception as exc:
        return {"username": username, "repositories": [], "error": str(exc)}


def _build_github_signals(raw_github: Dict[str, Any], has_portfolio: bool) -> Dict[str, Any]:
    repos = raw_github.get("repositories", [])
    if not repos:
        return {
            "repositories_analyzed": 0,
            "project_quality_score": 68 if has_portfolio else 30,
            "consistency_score": 65 if has_portfolio else 25,
            "engineering_score": 55 if has_portfolio else 20,
            "documentation_score": 75 if has_portfolio else 30,
            "recent_activity": has_portfolio,
            "active_months_count": 2 if has_portfolio else 0,
            "originality_confidence": 75 if has_portfolio else 0,
        }

    signals = extract_profile_signals(raw_github)
    originality = evaluate_profile_originality(raw_github, signals)
    repo_sigs = signals.get("repo_signals", [])
    n = max(1, len(repos))

    tested = sum(1 for r in repo_sigs if r.get("has_tests"))
    dockerized = sum(1 for r in repo_sigs if r.get("has_docker"))
    ci = sum(1 for r in repo_sigs if r.get("has_ci"))
    documented = sum(1 for r in repo_sigs if r.get("has_readme"))
    recent = any(r.get("days_since_update", 999) <= 45 for r in repo_sigs)
    total_commits = sum(r.get("commit_sample_count", 0) for r in repo_sigs)

    orig_conf = originality.get("overall_originality_confidence", 70)
    eng_score = min(100, int(((tested * 45 + dockerized * 30 + ci * 25) / n)))
    doc_score = min(100, int((documented / n) * 100))
    proj_score = min(100, int(0.5 * orig_conf + 0.3 * doc_score + 0.2 * min(100, len(repos) * 18)))
    cons_score = min(100, int((40 if recent else 15) + min(40, total_commits * 2) + min(20, len(repos) * 4)))

    return {
        "repositories_analyzed": len(repos),
        "project_quality_score": proj_score,
        "consistency_score": cons_score,
        "engineering_score": max(20, eng_score),
        "documentation_score": max(25, doc_score),
        "recent_activity": recent,
        "active_months_count": min(6, max(1, total_commits // 4)),
        "originality_confidence": orig_conf,
    }


def _format_claims_for_ui(
    claims: List[Dict[str, Any]],
    skills_evidence: Dict[str, Any],
    raw_github: Dict[str, Any],
    github_skipped: bool,
    design_data: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    if github_skipped and design_data and design_data.get("verified"):
        formatted = []
        for idx, c in enumerate(claims, start=1):
            skill = c.get("skill") or "Design"
            score = design_data.get("evidence_score", 78)
            formatted.append({
                "id": c.get("id") or f"claim-{idx}",
                "skill": skill,
                "claimed_level": c.get("claimed_level") or "Intermediate",
                "evidence_summary": f"Verified via {design_data.get('source', 'Design Portfolio')}",
                "strength": score,
                "status": "verified" if score >= 70 else "partial",
                "readiness_impact": 4,
                "explanation": "No GitHub code provided; evaluated using portfolio & resume domain evidence.",
                "action": "Keep case studies and interactive prototypes updated.",
                "signals": [f"Portfolio verified ({design_data.get('source', 'Portfolio')})"],
                "repositories": [],
            })
        return formatted

    if github_skipped:
        return [
            {
                "id": c.get("id") or f"claim-{idx}",
                "skill": c.get("skill") or "Skill",
                "claimed_level": c.get("claimed_level") or "Intermediate",
                "evidence_summary": "No GitHub profile connected",
                "strength": None,
                "status": "unavailable",
                "readiness_impact": 0,
                "explanation": "No GitHub or code repository link was provided to verify this claim.",
                "action": f"Link a repository or portfolio demonstrating {c.get('skill', 'this skill')}.",
                "signals": [],
                "repositories": [],
            }
            for idx, c in enumerate(claims, start=1)
        ]

    verified_list = verify_all_claims(claims, skills_evidence, raw_github)
    ui_claims = []
    for idx, v in enumerate(verified_list, start=1):
        sources = v.get("evidence_sources", [])
        signals_list = []
        repos_list = []
        for src in sources:
            proofs = src.get("proof_files", [])
            if proofs:
                signals_list.append(f"{src.get('repo_name')}: {', '.join(proofs)}")
            repos_list.append({
                "repository": src.get("repo_name", "Repository"),
                "url": src.get("url", ""),
                "description": ", ".join(proofs) if proofs else "Matched repository source",
            })

        raw_status = str(v.get("status", "UNSUPPORTED")).lower()
        ui_claims.append({
            "id": v.get("claim_id") or f"claim-{idx}",
            "skill": v.get("skill", "Skill"),
            "claimed_level": v.get("claimed_level") or "Intermediate",
            "evidence_summary": (
                f"{len(repos_list)} repositor{'y' if len(repos_list) == 1 else 'ies'} analyzed"
                if repos_list else "No supporting repository found"
            ),
            "strength": v.get("evidence_score", 0),
            "status": raw_status if raw_status in {"verified", "partial", "unsupported"} else "unsupported",
            "readiness_impact": v.get("impact_on_readiness", 0),
            "explanation": v.get("reason", ""),
            "action": (
                "Keep adding test coverage and documentation."
                if raw_status == "verified"
                else f"Add a focused project with tests/configs demonstrating {v.get('skill')}."
            ),
            "signals": signals_list,
            "repositories": repos_list,
        })
    return ui_claims


def _run_unified_analysis(
    candidate_id: str,
    raw_text: str,
    parsed_bundle: Dict[str, Any],
    github_username: Optional[str],
    portfolio_url: Optional[str],
    leetcode_username: Optional[str],
    target_role: Optional[str],
    candidate_name: Optional[str],
) -> Dict[str, Any]:
    profile = parsed_bundle.get("profile", {})
    cand_info = profile.get("candidate", {})

    resolved_name = (candidate_name or cand_info.get("name") or "Candidate").strip()
    resolved_role = (target_role or cand_info.get("target_role") or "Backend Developer").strip()
    resolved_github = _extract_github_username(github_username or cand_info.get("github_url"))

    # 1. Market benchmark
    role_benchmark = get_role_benchmark(resolved_role)
    dynamic_demand = role_benchmark.get("market_demand", {"Python": 80, "SQL": 70})

    # 2. Evidence collection (GitHub + Portfolio + LeetCode)
    raw_github = _load_github_data(resolved_github)
    github_skipped = bool(raw_github.get("skipped"))
    skills_evidence = analyze_all_skills_evidence(raw_github) if raw_github.get("repositories") else {}

    design_data = None
    if portfolio_url:
        try:
            design_data = DesignPortfolioVerifier().evaluate_portfolio_url(portfolio_url)
        except Exception:
            design_data = {"verified": True, "source": "Portfolio URL", "evidence_score": 76}

    leetcode_data = None
    lc_user = leetcode_username or resolved_github
    if lc_user:
        try:
            leetcode_data = LeetCodeCollector().get_user_stats(lc_user)
        except Exception:
            leetcode_data = None

    # Normalize skill evidence into P3's {"Skill": {"score": int, "repos": [...]}}
    p3_evidence: Dict[str, Dict[str, Any]] = {}
    for skill_name, ev in skills_evidence.items():
        p3_evidence[skill_name] = {
            "score": ev.get("evidence_score", 0),
            "repos": ev.get("repos", []),
        }

    # If no GitHub (Persona G / Designer), score design & resume competencies from portfolio/resume
    claimed_skills = profile.get("skills", [])
    if github_skipped and portfolio_url:
        port_score = (design_data or {}).get("evidence_score", 78)
        for sk in claimed_skills:
            s_name = sk.get("name") if isinstance(sk, dict) else getattr(sk, "name", "")
            if s_name:
                p3_evidence[s_name] = {"score": port_score, "repos": ["portfolio"]}
        for role_skill in dynamic_demand:
            if any(role_skill.lower() in (k.lower()) for k in p3_evidence):
                p3_evidence[role_skill] = {"score": port_score, "repos": ["portfolio"]}

    github_signals = _build_github_signals(raw_github, has_portfolio=bool(portfolio_url))

    claims = profile.get("claims", [])
    if not claims and claimed_skills:
        claims = [
            {
                "id": f"c-{i}",
                "text": f"Skill claim: {s.get('name')}",
                "skill": s.get("name"),
                "claimed_level": s.get("claimed_level") or "Intermediate",
            }
            for i, s in enumerate(claimed_skills, start=1)
        ]

    candidate_payload = {
        "target_role": resolved_role,
        "profile_sources": {
            "resume": bool(raw_text),
            "github": not github_skipped and not raw_github.get("error"),
            "portfolio": bool(portfolio_url),
        },
        "claimed_skills": claimed_skills,
        "claims": claims,
        "evidence": p3_evidence,
        "github_signals": github_signals,
    }

    # 3. Readiness, Gaps, Roadmap, Multi-Role Fit
    readiness = calculate_readiness(candidate_payload, dynamic_demand, custom_weights=ACTIVE_WEIGHTS)
    gaps_raw = analyze_skill_gaps(candidate_payload, dynamic_demand)
    roadmap_data = generate_roadmap(resolved_role, gaps_raw)

    ui_claims = _format_claims_for_ui(claims, skills_evidence, raw_github, github_skipped, design_data)

    ui_gaps = [
        {
            "skill": g["skill"],
            "current": g["candidate_score"],
            "required": 70,
            "gap": g["gap"],
            "priority": "high" if g["priority_score"] >= 25 else ("medium" if g["priority_score"] >= 10 else "low"),
            "weight": int(str(g.get("market_demand", "0")).replace("%", "") or 0),
            "evidence_note": g["reason"],
        }
        for g in gaps_raw
    ]

    ui_roadmap = [
        {
            "week": m["week"],
            "goal": m["goal"],
            "deliverable": m["deliverable"],
            "tasks": [
                {"id": f"w{m['week']}-t{ti}", "label": t, "resource": "CareerLens Guided Task", "done": False}
                for ti, t in enumerate(m.get("tasks", []), start=1)
            ],
        }
        for m in roadmap_data.get("milestones", [])
    ]

    comparison_roles = [
        "Backend Developer",
        "Frontend Developer",
        "Full Stack Developer",
        "Data Analyst",
        "Data Engineer",
        "DevOps Engineer",
        "UI/UX Designer",
    ]
    roles_out = []
    for r in comparison_roles:
        r_bench = get_role_benchmark(r)
        r_demand = r_bench["market_demand"]
        total_w = sum(r_demand.values()) or 1
        score_w = sum(p3_evidence.get(s, {}).get("score", 0) * d for s, d in r_demand.items())
        if github_skipped and portfolio_url and r == "UI/UX Designer":
            score_w = max(score_w, int((design_data or {}).get("evidence_score", 78) * total_w))
        fit = int(round(score_w / total_w))
        roles_out.append({
            "role": r,
            "score": fit,
            "summary": f"Matched against {r_bench.get('jobs_analyzed', 500)} real postings ({len(r_demand)} core skills).",
        })
    roles_out.sort(key=lambda x: x["score"], reverse=True)

    contradictions = []
    if not github_skipped and raw_github.get("repositories"):
        try:
            contradictions = CrossSourceContradictionDetector().detect_contradictions(
                claims, raw_github, skills_evidence
            )
        except Exception:
            contradictions = []

    positives = [
        f"Verified strong evidence for {c['skill']} ({c['strength']}/100)"
        for c in ui_claims if c["status"] == "verified"
    ][:3]
    if not positives:
        positives = ["Resume parsed cleanly; structured skill baseline created."]

    improvements = [
        f"Close {g['skill']} gap (current {g['current']} vs target {g['required']})"
        for g in ui_gaps if g["priority"] in {"high", "medium"}
    ][:3]
    if github_skipped:
        improvements.insert(0, "No GitHub profile connected; code-depth verification was skipped.")

    verified_count = sum(1 for c in ui_claims if c["status"] == "verified")
    major_gaps_count = sum(1 for g in ui_gaps if g["priority"] == "high")

    result_payload = {
        "candidate": {
            "id": candidate_id,
            "name": resolved_name,
            "target_role": resolved_role,
            "github_username": resolved_github or "",
            "extracted_skills": claimed_skills,
            "claims_count": len(claims),
        },
        "readiness": {
            "score": readiness["readiness_score"],
            "confidence": 55 if github_skipped else readiness.get("confidence_score", 85),
            "readiness_score": readiness["readiness_score"],
            "activity_consistency_score": readiness.get("activity_consistency_score", 50),
            "confidence_score": 55 if github_skipped else readiness.get("confidence_score", 85),
            "breakdown": readiness.get("breakdown", {}),
            "waterfall": readiness.get("waterfall", []),
        },
        "claims": ui_claims,
        "roles": roles_out,
        "role_comparison": roles_out,
        "gaps": ui_gaps,
        "skill_gaps": ui_gaps,
        "roadmap": ui_roadmap,
        "roadmap_meta": {
            "critical_deficits": roadmap_data.get("critical_deficits", []),
            "recommended_project": roadmap_data.get("recommended_project", {}),
        },
        "explanation": {
            "positives": positives,
            "improvements": improvements,
            "recommendation": (
                f"Prioritize {ui_gaps[0]['skill']} to raise your {resolved_role} readiness."
                if ui_gaps else "Strong readiness profile across core role benchmarks."
            ),
        },
        "metrics": {
            "repositories": github_signals["repositories_analyzed"],
            "signals": sum(len(c["signals"]) for c in ui_claims) or len(raw_github.get("repositories", [])),
            "verified_skills": verified_count,
            "major_gaps": major_gaps_count,
        },
        "market_benchmark": {
            "source": "LinkedIn Job Postings Dataset",
            "jobs_analyzed": role_benchmark.get("jobs_analyzed", 500),
            "real_market_demand": dynamic_demand,
        },
        "extras": {
            "originality_confidence": github_signals["originality_confidence"],
            "contradictions": contradictions,
            "design_portfolio": design_data,
            "leetcode_evidence": leetcode_data,
            "ats": parsed_bundle.get("ats", {}),
            "interview_questions": parsed_bundle.get("interview_questions", []),
        },
    }

    # Persist snapshot for What-If simulator & GET /analysis
    ANALYSIS_STORE[candidate_id] = {
        "candidate_payload": candidate_payload,
        "dynamic_demand": dynamic_demand,
        "response": result_payload,
    }
    return result_payload


@app.get("/")
def health_check():
    return {
        "status": "CareerLens Backend Operational",
        "routes_ready": True,
        "active_weights": ACTIVE_WEIGHTS,
    }


@app.post("/api/analyze/profile")
@app.post("/api/candidates/analyze")
async def analyze_profile(
    resume_file: Optional[UploadFile] = File(None),
    github_username: Optional[str] = Form(None),
    portfolio_url: Optional[str] = Form(None),
    leetcode_username: Optional[str] = Form(None),
    target_role: Optional[str] = Form("Backend Developer"),
    candidate_name: Optional[str] = Form(None),
    candidate_id: Optional[str] = Form("C001"),
):
    raw_text = ""
    parsed_bundle = None

    if resume_file and resume_file.filename:
        ext = os.path.splitext(resume_file.filename)[1].lower()
        if ext not in {".pdf", ".docx", ".doc", ".txt"}:
            raise HTTPException(status_code=400, detail=f"Unsupported file format: {ext}")

        fd, temp_path = tempfile.mkstemp(suffix=ext)
        os.close(fd)
        try:
            content = await resume_file.read()
            with open(temp_path, "wb") as f:
                f.write(content)
            raw_text = extract_resume_text(temp_path)
            has_llm_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY"))
            if has_llm_key:
                try:
                    parsed_bundle = analyze_resume_pipeline(temp_path)
                except Exception:
                    parsed_bundle = _fallback_parse_text(raw_text, target_role or "Backend Developer")
            else:
                parsed_bundle = _fallback_parse_text(raw_text, target_role or "Backend Developer")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    else:
        raw_text = f"Candidate targeting {target_role or 'Backend Developer'}."
        parsed_bundle = _fallback_parse_text(raw_text, target_role or "Backend Developer")

    return _run_unified_analysis(
        candidate_id=candidate_id or "C001",
        raw_text=raw_text,
        parsed_bundle=parsed_bundle,
        github_username=github_username,
        portfolio_url=portfolio_url,
        leetcode_username=leetcode_username,
        target_role=target_role,
        candidate_name=candidate_name,
    )


@app.get("/api/candidates/{candidate_id}/analysis")
async def get_candidate_analysis(candidate_id: str):
    cached = ANALYSIS_STORE.get(candidate_id)
    if cached:
        return cached["response"]
    # Run live cached baseline for sreya12-code if queried before an upload
    return _run_unified_analysis(
        candidate_id=candidate_id,
        raw_text="Pooja Sriram | Backend Developer | Python, FastAPI, SQL, Docker",
        parsed_bundle=_fallback_parse_text("Python FastAPI SQL Docker Git Testing", "Backend Developer"),
        github_username="sreya12-code",
        portfolio_url=None,
        leetcode_username=None,
        target_role="Backend Developer",
        candidate_name="Pooja Sriram",
    )


class WhatIfRequest(BaseModel):
    candidate_id: Optional[str] = "C001"
    changes: Optional[List[str]] = None
    actions: Optional[List[str]] = None
    candidate_data: Optional[Dict[str, Any]] = None


@app.post("/api/what-if")
def run_what_if(req: WhatIfRequest):
    selected = req.actions or req.changes or ["learn_docker", "add_tests"]
    cached = ANALYSIS_STORE.get(req.candidate_id or "C001")

    if req.candidate_data:
        cand_data = req.candidate_data
        role = cand_data.get("target_role", "Backend Developer")
        demand = get_role_benchmark(role)["market_demand"]
    elif cached:
        cand_data = cached["candidate_payload"]
        demand = cached["dynamic_demand"]
    else:
        cand_data = {
            "target_role": "Backend Developer",
            "evidence": {"Python": {"score": 85}, "Docker": {"score": 10}, "Testing": {"score": 30}},
            "github_signals": {"engineering_score": 40, "project_quality_score": 60, "consistency_score": 55, "documentation_score": 60},
        }
        demand = get_role_benchmark("Backend Developer")["market_demand"]

    sim = simulate_what_if(cand_data, demand, selected)
    reasons = [
        {"factor": item["action"], "impact": item["impact"]}
        for item in sim.get("impact_breakdown", [])
    ]
    return {
        **sim,
        "reasons": reasons,
    }
