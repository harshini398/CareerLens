import { useState } from 'react'
import {
  Bot, Code2, CornerDownLeft, Mic, MicOff, Send,
  ShieldCheck, Sparkles, Target, User,
} from 'lucide-react'
import { PageTitle } from '../components/Layout'
import { useCareerLens } from '../context'
import { evaluateInterviewAnswer } from '../services/api'

interface ChatMessage {
  id: string
  sender: 'ai' | 'candidate'
  senderName: string
  text: string
  timestamp: string
  codeSnippet?: string
}

export function InterviewChatPage() {
  const { analysis } = useCareerLens()
  const candidateName = analysis?.candidate?.name || 'Pooja Sriram'
  const targetRole = analysis?.candidate?.targetRole || 'Backend Developer'
  const topGapSkill = analysis?.gaps?.[0]?.skill || 'Docker'

  const [inputVal, setInputVal] = useState('')
  const [sending, setSending] = useState(false)
  const [isAudioActive, setIsAudioActive] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'm1',
      sender: 'ai',
      senderName: 'CareerLens AI Interviewer',
      timestamp: '10:14 AM',
      text: `Hello ${candidateName}! Welcome to your technical evidence evaluation for the ${targetRole} role. Let's probe your depth in ${topGapSkill}.`,
    },
    {
      id: 'm2',
      sender: 'ai',
      senderName: 'CareerLens AI Interviewer',
      timestamp: '10:15 AM',
      text: `In your projects, how would you structure production reliability, health checks, and automated test verification around ${topGapSkill}?`,
    },
  ])

  const handleSend = async () => {
    const trimmed = inputVal.trim()
    if (!trimmed || sending) return

    const lastAiMsg = [...messages].reverse().find((m) => m.sender === 'ai')?.text || `Technical check on ${topGapSkill}`
    const newMsg: ChatMessage = {
      id: `m-${Date.now()}`,
      sender: 'candidate',
      senderName: candidateName,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      text: trimmed,
    }

    setMessages((prev) => [...prev, newMsg])
    setInputVal('')
    setSending(true)

    try {
      const evalRes = await evaluateInterviewAnswer(lastAiMsg, trimmed, `${targetRole} - ${topGapSkill}`)
      const score = typeof evalRes.score === 'number' ? evalRes.score : 75
      const verdict = typeof evalRes.verdict === 'string' ? evalRes.verdict : 'Evaluated'
      const feedback = typeof evalRes.feedback === 'string'
        ? evalRes.feedback
        : 'Solid technical explanation recorded.'
      const keyPoints = Array.isArray(evalRes.ideal_answer_key_points)
        ? evalRes.ideal_answer_key_points.map(String).join(' | ')
        : ''

      const aiReply: ChatMessage = {
        id: `ai-${Date.now()}`,
        sender: 'ai',
        senderName: 'CareerLens AI Interviewer',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        text: `[Score: ${score}/100 · ${verdict}] ${feedback}${keyPoints ? ` Next focus: ${keyPoints}` : ''}`,
      }
      setMessages((prev) => [...prev, aiReply])
    } catch {
      const fallbackReply: ChatMessage = {
        id: `ai-${Date.now()}`,
        sender: 'ai',
        senderName: 'CareerLens AI Interviewer',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        text: 'Could not reach the backend interview evaluator. Make sure Uvicorn is running on port 8000.',
      }
      setMessages((prev) => [...prev, fallbackReply])
    } finally {
      setSending(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      e.preventDefault()
      handleSend()
    }
  }

  const handleUploadCode = () => {
    setInputVal((prev) => prev + '\n```python\n# Add your code snippet here\ndef health_check():\n    return {"status": "ok"}\n```')
  }

  return (
    <div className="page-stack interview-chat-page">
      <PageTitle
        label="AI TECHNICAL INTERVIEW EVALUATOR"
        title="Interactive evidence chat."
        detail="Engage in dynamic, scenario-based technical evaluations to verify hands-on execution and architectural depth."
      />

      <section className="interview-layout-container">
        <aside className="panel interview-sidebar">
          <div className="sidebar-section">
            <span className="panel-kicker">CANDIDATE PROFILE</span>
            <div className="candidate-info-card">
              <div className="c-avatar">{candidateName.slice(0, 2)}</div>
              <div>
                <strong>{candidateName}</strong>
                <span>{targetRole}</span>
              </div>
            </div>
          </div>

          <div className="sidebar-divider" />

          <div className="sidebar-section">
            <span className="panel-kicker">CURRENT EVALUATION TOPIC</span>
            <div className="topic-card">
              <Sparkles size={16} className="text-yellow" />
              <div>
                <strong>{topGapSkill} & Production Readiness</strong>
                <small>Verification & architecture depth</small>
              </div>
            </div>
          </div>

          <div className="sidebar-divider" />

          <div className="sidebar-section">
            <span className="panel-kicker">TARGET SKILL UNDER EVALUATION</span>
            <div className="skill-card">
              <Target size={16} className="text-green" />
              <div>
                <strong>Applied {topGapSkill}</strong>
                <span className="skill-tag-pill">{topGapSkill} · Live Verification</span>
              </div>
            </div>
          </div>

          <div className="sidebar-spacer" />

          <div className="fairness-note">
            <ShieldCheck size={15} />
            <p>
              <strong>Live Verification</strong> Responses are evaluated by the CareerLens backend interview engine.
            </p>
          </div>
        </aside>

        <main className="panel interview-chat-feed-panel">
          <div className="chat-feed-header">
            <div className="header-left">
              <Bot size={18} className="text-yellow" />
              <div>
                <strong>AI Technical Assessor</strong>
                <span>Evaluating {topGapSkill} & API Resilience</span>
              </div>
            </div>
            <div className="header-status">
              <span className="online-dot" /> LIVE SESSION
            </div>
          </div>

          <div className="chat-messages-container">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`chat-bubble-row ${msg.sender === 'ai' ? 'ai-bubble-row' : 'candidate-bubble-row'}`}
              >
                <div className="bubble-avatar">
                  {msg.sender === 'ai' ? <Bot size={16} /> : <User size={16} />}
                </div>
                <div className="bubble-content-wrap">
                  <div className="bubble-top-meta">
                    <strong>{msg.senderName}</strong>
                    <span className="timestamp">{msg.timestamp}</span>
                  </div>
                  <div className="bubble-text">
                    <p>{msg.text}</p>
                    {msg.codeSnippet && (
                      <pre className="code-snippet-box">
                        <code>{msg.codeSnippet}</code>
                      </pre>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="chat-bottom-input-bar">
            <div className="input-toolbar">
              <button
                type="button"
                className={`toolbar-btn ${isAudioActive ? 'audio-active' : ''}`}
                onClick={() => setIsAudioActive(!isAudioActive)}
                title={isAudioActive ? 'Mute Microphone' : 'Enable Audio Input'}
              >
                {isAudioActive ? <Mic size={16} className="text-coral" /> : <MicOff size={16} />}
                <span>{isAudioActive ? 'Listening...' : 'Audio Toggle'}</span>
              </button>

              <button
                type="button"
                className="toolbar-btn"
                onClick={handleUploadCode}
                title="Attach Code Snippet"
              >
                <Code2 size={16} />
                <span>Add Code</span>
              </button>
            </div>

            <div className="textarea-send-row">
              <textarea
                value={inputVal}
                onChange={(e) => setInputVal(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Type your technical response or explanation..."
                rows={2}
                className="chat-textarea"
              />
              <div className="send-actions">
                <span className="shortcut-label">
                  <CornerDownLeft size={11} /> Cmd + Enter
                </span>
                <button
                  type="button"
                  className="button button-dark button-small"
                  onClick={handleSend}
                  disabled={sending}
                >
                  <Send size={14} />
                  <span>{sending ? 'Scoring...' : 'Send'}</span>
                </button>
              </div>
            </div>
          </div>
        </main>
      </section>
    </div>
  )
}
