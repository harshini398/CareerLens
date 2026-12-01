import { useState } from 'react'
import {
  FileSearch, Layers, Sparkles, Target, Users, Zap,
} from 'lucide-react'
import { PageTitle } from '../components/Layout'
import { useCareerLens } from '../context'
import { matchJobDescription } from '../services/api'

const sampleJdText = `Senior Backend Engineer (Python & Cloud Infrastructure)

We are seeking an experienced Senior Backend Engineer to join our core API platform team.

Key Responsibilities:
- Design, build, and maintain high-throughput RESTful APIs using Python (FastAPI / Django).
- Containerize services with Docker and manage deployment pipelines on AWS (ECS / EKS).
- Write robust, automated test suites (pytest) with 80%+ code coverage.
- Optimize PostgreSQL database schemas, indexing strategies, and complex SQL query performance.
- Collaborate with frontend engineers to integrate GraphQL and WebSocket endpoints.

Requirements & Tech Stack:
- 3+ years of professional backend development experience with Python.
- High Priority: Python, Docker, PostgreSQL, REST APIs.
- Medium Priority: Redis caching, CI/CD pipelines, Pytest.
- Low Priority: GraphQL, Kubernetes, Terraform.`

interface SkillPriorityBadge {
  name: string
  category: 'High' | 'Medium' | 'Low'
}

const KNOWN_JD_SKILLS: Array<{ skill: string; category: 'High' | 'Medium' | 'Low' }> = [
  { skill: 'Python', category: 'High' },
  { skill: 'FastAPI', category: 'High' },
  { skill: 'Docker', category: 'High' },
  { skill: 'PostgreSQL', category: 'High' },
  { skill: 'SQL', category: 'High' },
  { skill: 'REST API', category: 'High' },
  { skill: 'React', category: 'High' },
  { skill: 'TypeScript', category: 'Medium' },
  { skill: 'Redis', category: 'Medium' },
  { skill: 'CI/CD', category: 'Medium' },
  { skill: 'Pytest', category: 'Medium' },
  { skill: 'AWS', category: 'Medium' },
  { skill: 'GraphQL', category: 'Low' },
  { skill: 'Kubernetes', category: 'Low' },
  { skill: 'Terraform', category: 'Low' },
]

function parseSkillsFromJd(jdText: string): SkillPriorityBadge[] {
  const lower = jdText.toLowerCase()
  const detected = KNOWN_JD_SKILLS
    .filter((entry) => lower.includes(entry.skill.toLowerCase()))
    .map((entry) => ({ name: entry.skill, category: entry.category }))
  return detected.length > 0
    ? detected
    : [{ name: 'Python', category: 'High' }, { name: 'SQL', category: 'Medium' }]
}

export function RecruiterJdPage() {
  const { analysis } = useCareerLens()
  const activeSkills = (analysis?.claims ?? [])
    .filter((c) => c.status !== 'unsupported')
    .map((c) => c.skill)
  const candidateSkills = activeSkills.length > 0 ? activeSkills : ['Python', 'SQL', 'FastAPI']

  const [rawJd, setRawJd] = useState(sampleJdText)
  const [isExtracted, setIsExtracted] = useState(true)
  const [extracting, setExtracting] = useState(false)
  const [matched, setMatched] = useState(false)
  const [extractedSkills, setExtractedSkills] = useState<SkillPriorityBadge[]>(() =>
    parseSkillsFromJd(sampleJdText)
  )
  const [jdResult, setJdResult] = useState<{
    match_percentage: number
    matched_skills: string[]
    missing_skills: string[]
    recommendation: string
  } | null>(null)
  const [errorMsg, setErrorMsg] = useState('')

  const handleExtract = async () => {
    setExtracting(true)
    setErrorMsg('')
    setExtractedSkills(parseSkillsFromJd(rawJd))
    try {
      const res = await matchJobDescription(rawJd, candidateSkills)
      setJdResult(res)
      setIsExtracted(true)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to reach JD matcher.')
      setIsExtracted(true)
    } finally {
      setExtracting(false)
    }
  }

  const handleMatchPool = async () => {
    await handleExtract()
    setMatched(true)
  }

  const handleLoadSample = () => {
    setRawJd(sampleJdText)
    setExtractedSkills(parseSkillsFromJd(sampleJdText))
    setIsExtracted(true)
  }

  const activeScore = jdResult?.match_percentage ?? analysis?.readiness?.score ?? 82
  const matchedCandidates = [
    {
      name: analysis?.candidate?.name || 'Pooja Sriram',
      role: analysis?.candidate?.targetRole || 'Backend Developer',
      score: activeScore,
      matchTag: activeScore >= 75 ? 'Active Candidate (Top Match)' : 'Active Candidate',
    },
    { name: 'Alex Rivera', role: 'Full Stack Engineer', score: 76, matchTag: 'Strong Fit' },
    { name: 'David Chen', role: 'Data Engineer', score: 68, matchTag: 'Adjacent' },
  ]

  const firstLineTitle = rawJd.split('\n').find((ln) => ln.trim().length > 0)?.slice(0, 55) || 'Target Engineering Role'

  return (
    <div className="page-stack recruiter-jd-page">
      <PageTitle
        label="RECRUITER ENGINE & JOB DESCRIPTION EXTRACTION"
        title="JD requirement extractor."
        detail="Paste any raw Job Description to automatically extract technical requirements, required experience levels, and prioritized skill vectors."
      />

      <section className="jd-split-container">
        <div className="panel jd-input-column">
          <div className="panel-heading-row">
            <div>
              <span className="panel-kicker">01 / RAW JOB DESCRIPTION</span>
              <h3>Paste job requirements</h3>
            </div>
            <button
              type="button"
              className="button button-outline button-small"
              onClick={handleLoadSample}
            >
              <Sparkles size={13} />
              <span>Load Sample JD</span>
            </button>
          </div>

          <div className="textarea-wrapper">
            <textarea
              value={rawJd}
              onChange={(e) => setRawJd(e.target.value)}
              placeholder="Paste raw job description, requirements, or hiring post text here..."
              rows={16}
              className="jd-textarea"
            />
          </div>

          <div className="input-action-bar">
            <button
              type="button"
              className="button button-dark button-large w-full"
              onClick={handleExtract}
              disabled={extracting}
            >
              <FileSearch size={18} />
              <span>{extracting ? 'Parsing Requirements...' : 'Extract Requirements'}</span>
            </button>
          </div>
        </div>

        <div className="panel jd-output-column">
          <div className="panel-heading-row">
            <div>
              <span className="panel-kicker">02 / EXTRACTED REQUIREMENT MAP</span>
              <h3>Structured skill vector</h3>
            </div>
            <span className="status-badge status-verified">
              <span className="status-dot" /> {jdResult ? `${jdResult.match_percentage}% Match` : 'Ready'}
            </span>
          </div>

          {errorMsg && <p className="text-coral" style={{ marginBottom: 8 }}>{errorMsg}</p>}

          {isExtracted ? (
            <div className="extracted-results-wrapper">
              <div className="extracted-meta-card">
                <div className="meta-item">
                  <span className="meta-lbl">Extracted Role Target</span>
                  <strong className="meta-val">{firstLineTitle}</strong>
                </div>
                <div className="meta-item">
                  <span className="meta-lbl">Alignment Note</span>
                  <strong className="meta-val">
                    {jdResult?.recommendation || 'Ready to match against analyzed candidate evidence'}
                  </strong>
                </div>
              </div>

              <div className="skill-priority-section">
                <span className="section-label">PRIORITIZED SKILL BADGES</span>

                {(['High', 'Medium', 'Low'] as const).map((tier) => {
                  const items = extractedSkills.filter((s) => s.category === tier)
                  if (items.length === 0) return null
                  return (
                    <div className="priority-group" key={tier}>
                      <div className={`group-head group-${tier.toLowerCase()}`}>
                        {tier === 'High' ? <Zap size={14} /> : tier === 'Medium' ? <Target size={14} /> : <Layers size={14} />}
                        <span>{tier.toUpperCase()} PRIORITY</span>
                      </div>
                      <div className="badges-flex">
                        {items.map((s) => (
                          <span key={s.name} className={`badge badge-${tier.toLowerCase()}`}>
                            {s.name}
                          </span>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>

              <div className="match-pool-cta-wrap">
                <button
                  type="button"
                  className="button button-dark button-large w-full"
                  onClick={handleMatchPool}
                  disabled={extracting}
                >
                  <Users size={18} />
                  <span>{extracting ? 'Matching...' : 'Match Candidate Pool'}</span>
                </button>
              </div>
            </div>
          ) : (
            <div className="empty-state">
              <FileSearch size={28} />
              <strong>No requirements extracted yet.</strong>
              <span>Paste a job description on the left and click "Extract Requirements".</span>
            </div>
          )}
        </div>
      </section>

      {matched && (
        <section className="panel matched-pool-panel">
          <div className="panel-heading-row">
            <div>
              <span className="panel-kicker">CANDIDATE POOL MATCH RESULTS</span>
              <h3>Top matching evidence profiles</h3>
            </div>
            <button
              type="button"
              className="text-button"
              onClick={() => setMatched(false)}
            >
              Close Results
            </button>
          </div>

          <div className="candidates-matched-list">
            {matchedCandidates.map((c) => (
              <div className="candidate-match-card" key={c.name}>
                <div className="c-info">
                  <div className="c-avatar">{c.name.slice(0, 2)}</div>
                  <div>
                    <strong>{c.name}</strong>
                    <span>{c.role}</span>
                  </div>
                </div>
                <div className="c-score-wrap">
                  <span className="c-tag">{c.matchTag}</span>
                  <strong className="c-score">{c.score}% Match</strong>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
