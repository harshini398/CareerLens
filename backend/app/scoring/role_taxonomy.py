"""
Role Taxonomy & Benchmark Requirements.
"""

ROLE_TAXONOMY = {
    "Backend Developer": {
        "weights": {
            "Python": 0.25,
            "SQL": 0.20,
            "REST APIs": 0.20,
            "Git": 0.10,
            "Testing": 0.10,
            "Docker": 0.10,
            "Cloud": 0.05
        },
        "benchmarks": {
            "Python": 80,
            "SQL": 75,
            "REST APIs": 80,
            "Git": 70,
            "Testing": 70,
            "Docker": 60,
            "Cloud": 50
        },
        "adjacent_roles": [
            {
                "role": "Data Engineer",
                "similarity": 0.72,
                "bridge_skills": ["Data Pipelines", "Apache Spark", "Airflow"]
            },
            {
                "role": "DevOps Engineer",
                "similarity": 0.65,
                "bridge_skills": ["Kubernetes", "Terraform", "CI/CD Pipelines"]
            }
        ]
    },
    "Frontend Developer": {
        "weights": {
            "JavaScript": 0.25,
            "React": 0.25,
            "HTML/CSS": 0.15,
            "TypeScript": 0.15,
            "Git": 0.10,
            "Testing": 0.10
        },
        "benchmarks": {
            "JavaScript": 80,
            "React": 80,
            "HTML/CSS": 75,
            "TypeScript": 70,
            "Git": 70,
            "Testing": 60
        },
        "adjacent_roles": [
            {
                "role": "Full Stack Developer",
                "similarity": 0.80,
                "bridge_skills": ["Node.js", "SQL", "REST APIs"]
            }
        ]
    },
    "Full Stack Developer": {
        "weights": {
            "Python": 0.15,
            "JavaScript": 0.15,
            "React": 0.20,
            "REST APIs": 0.15,
            "SQL": 0.15,
            "Git": 0.10,
            "Docker": 0.10
        },
        "benchmarks": {
            "Python": 70,
            "JavaScript": 75,
            "React": 75,
            "REST APIs": 75,
            "SQL": 70,
            "Git": 70,
            "Docker": 60
        },
        "adjacent_roles": [
            {
                "role": "Backend Developer",
                "similarity": 0.85,
                "bridge_skills": ["Advanced Testing", "System Design"]
            }
        ]
    },
    "Data Engineer": {
        "weights": {
            "Python": 0.30,
            "SQL": 0.30,
            "Data Pipelines": 0.20,
            "Git": 0.10,
            "Cloud": 0.10
        },
        "benchmarks": {
            "Python": 85,
            "SQL": 85,
            "Data Pipelines": 70,
            "Git": 70,
            "Cloud": 60
        },
        "adjacent_roles": [
            {
                "role": "Backend Developer",
                "similarity": 0.75,
                "bridge_skills": ["REST APIs", "Docker"]
            }
        ]
    }
}