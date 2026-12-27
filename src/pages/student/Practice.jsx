import React, { useEffect, useMemo, useState } from "react";
import { practiceAPI } from "../../services/api";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

function formatTime(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export default function PracticePage({ skill: initialSkill = "reading" }) {
  const [skill, setSkill] = useState(initialSkill);
  const [questions, setQuestions] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [available, setAvailable] = useState(true);
  const [reason, setReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [startedAt, setStartedAt] = useState(null);
  const [elapsed, setElapsed] = useState(0);
  const [expired, setExpired] = useState(false);
  const [current, setCurrent] = useState(0);
  const durationSeconds = skill === "reading" ? 60 * 60 : 30 * 60;

  const load = async (targetSkill = skill) => {
    setLoading(true); setResult(null); setAnswers({}); setCurrent(0); setExpired(false);
    try {
      const [questionResponse, history] = await Promise.all([
        practiceAPI.getQuestions(targetSkill, 40), practiceAPI.getAttempts(),
      ]);
      setAvailable(questionResponse?.available !== false);
      setReason(questionResponse?.reason || "");
      setQuestions(questionResponse?.questions || []);
      setAttempts(Array.isArray(history) ? history : []);
      setStartedAt(Date.now()); setElapsed(0); setExpired(false);
    } catch (error) {
      setAvailable(false); setReason(error.message || "Practice content is unavailable."); setQuestions([]);
    } finally { setLoading(false); }
  };

  useEffect(() => { load(skill); }, [skill]);
  useEffect(() => {
    if (!startedAt || result || !available || expired) return undefined;
    const timer = setInterval(() => {
      const next = Math.floor((Date.now() - startedAt) / 1000);
      setElapsed(Math.min(next, durationSeconds));
      if (next >= durationSeconds) setExpired(true);
    }, 1000);
    return () => clearInterval(timer);
  }, [startedAt, result, available, expired, durationSeconds]);

  const answered = useMemo(() => questions.filter(q => String(answers[q.id] || "").trim()).length, [answers, questions]);
  const question = questions[current];
  const setAnswer = (value) => question && !expired && setAnswers(old => ({ ...old, [question.id]: value }));
  const submit = async (automatic = false) => {
    if (!questions.length || submitting) return;
    if (!automatic && !window.confirm(`Submit this ${skill} attempt? You answered ${answered} of ${questions.length} questions.`)) return;
    setSubmitting(true);
    try {
      const response = await practiceAPI.submitAttempt({ skill, question_ids: questions.map(q => q.id), answers, time_spent_seconds: elapsed });
      setResult(response); setAttempts(old => [response, ...old]);
    } catch (error) { setReason(error.message || "Could not save this attempt."); }
    finally { setSubmitting(false); }
  };

  useEffect(() => {
    if (expired && !result && !submitting) submit(true);
  }, [expired, result, submitting]);

  return <div>
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 8 }}>
      <div className="playfair" style={{ fontSize: 22, fontWeight: 700 }}>{skill === "reading" ? "Reading Practice" : "Listening Practice"}</div>
      <div style={{ display: "flex", gap: 8 }}>
        <Button size="sm" variant={skill === "reading" ? "primary" : "outline"} onClick={() => setSkill("reading")}>Reading</Button>
        <Button size="sm" variant={skill === "listening" ? "primary" : "outline"} onClick={() => setSkill("listening")}>Listening</Button>
      </div>
    </div>
    <p style={{ color: "var(--muted)", fontSize: 13, marginBottom: 18 }}>{skill === "reading" ? "Work through an IELTS-style set, move between questions, and review explanations after submission." : "Practice each section with its configured licensed recording. Missing recordings are clearly identified; transcripts are revealed after submission."}</p>
    {loading && <Card>Loading practice content…</Card>}
    {!loading && !available && <Card><strong>Not available yet</strong><div style={{ color: "var(--muted)", marginTop: 8 }}>{reason}</div></Card>}
    {!loading && available && questions.length > 0 && !result && <>
      <Card style={{ marginBottom: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
          <div><strong>{skill === "reading" ? "Reading test" : "Listening test"}</strong><div style={{ color: "var(--muted)", fontSize: 12, marginTop: 4 }}>{answered}/{questions.length} answered · Question {current + 1} of {questions.length}</div></div>
          <Badge label={`Remaining ${formatTime(Math.max(0, durationSeconds - elapsed))}`} color="accent" />
        </div>
        {expired && !result && <div role="status" style={{ marginTop: 8, color: "var(--warn)", fontSize: 12 }}>Time expired. Your answers are being submitted automatically.</div>}
        <div aria-label="Question progress" style={{ display: "flex", flexWrap: "wrap", gap: 5, marginTop: 12 }}>
          {questions.map((q, i) => <button key={q.id} type="button" aria-label={`Go to question ${i + 1}`} aria-current={i === current ? "step" : undefined} disabled={expired} onClick={() => setCurrent(i)} style={{ width: 30, height: 30, borderRadius: 6, border: i === current ? "2px solid var(--accent)" : "1px solid var(--border)", background: answers[q.id] ? "rgba(20,108,114,.15)" : "var(--bg3)", color: "var(--text)" }}>{i + 1}</button>)}
        </div>
      </Card>
      {question && <Card style={{ marginBottom: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12, marginBottom: 10, flexWrap: "wrap" }}><strong>Question {current + 1}</strong><Badge label={String(question.question_type || "").replace(/_/g, " ")} color="warn" /></div>
        {skill === "reading" ? <><div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>{question.passage_title}</div><div style={{ fontSize: 13, lineHeight: 1.6, marginBottom: 12, whiteSpace: "pre-line" }}>{question.passage_text}</div></> : <div style={{ marginBottom: 12, padding: 12, borderRadius: 10, background: "var(--bg3)", border: "1px solid var(--border)" }}>
          <strong style={{ fontSize: 12 }}>Section {question.section} · {question.context_type}</strong><div style={{ fontSize: 12, color: "var(--muted)", margin: "6px 0" }}>{question.scenario}</div>
          {question.audio_url ? <audio controls preload="metadata" src={question.audio_url} style={{ width: "100%" }} onError={() => setReason("This section recording could not be loaded. Check the configured licensed audio URL.")} /> : <div role="status" style={{ color: "var(--warn)", fontSize: 12 }}>Authentic audio is not configured for Section {question.section}. This section needs a licensed recording before audio practice; no text-to-speech substitute is provided.</div>}
        </div>}
        <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 8 }}>{question.prompt}</div>
        {Array.isArray(question.options) && question.options.length ? <div style={{ display: "grid", gap: 8 }}>{question.options.map(opt => <button key={opt} type="button" aria-pressed={answers[question.id] === opt} disabled={expired} onClick={() => setAnswer(opt)} style={{ textAlign: "left", padding: "10px 12px", borderRadius: 8, border: answers[question.id] === opt ? "2px solid var(--accent)" : "1px solid var(--border)", background: answers[question.id] === opt ? "rgba(20,108,114,.1)" : "var(--bg3)", color: "var(--text)" }}>{opt}</button>)}</div> : <input disabled={expired} value={answers[question.id] || ""} onChange={e => setAnswer(e.target.value)} placeholder="Type your answer" aria-label={`Answer to question ${current + 1}`} style={{ width: "100%", padding: 11, borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg3)", color: "var(--text)" }} />}
      </Card>}
      {reason && <div role="status" style={{ color: "var(--warn)", fontSize: 12, marginBottom: 10 }}>{reason}</div>}
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}><Button variant="outline" disabled={current === 0} onClick={() => setCurrent(i => Math.max(0, i - 1))}>Previous</Button><div style={{ display: "flex", gap: 8 }}><Button variant="outline" disabled={current === questions.length - 1} onClick={() => setCurrent(i => Math.min(questions.length - 1, i + 1))}>Next</Button><Button onClick={submit} loading={submitting} disabled={submitting}>Submit attempt</Button></div></div>
    </>}
    {!loading && result && <Card style={{ marginBottom: 18, border: "1px solid var(--success)" }}>
      <strong>Attempt saved</strong><div style={{ fontSize: 24, fontWeight: 800, color: "var(--accent)", marginTop: 6 }}>{result.score}/{result.total}</div><div style={{ color: "var(--muted)", fontSize: 12, margin: "4px 0 14px" }}>{result.accuracy_percent}% accuracy · practice score only (not an official IELTS band)</div>
      {result.results?.map(item => <div key={item.id} style={{ padding: "9px 0", borderTop: "1px solid var(--border)", fontSize: 12 }}><strong>{item.correct ? "Correct" : "Review"}</strong> · Your answer: {item.user_answer || "—"} · Correct: {item.correct_answer}<div style={{ color: "var(--muted)", marginTop: 3 }}>{item.explanation}</div>{item.transcript && <details style={{ marginTop: 4 }}><summary>View transcript</summary><div style={{ whiteSpace: "pre-line", color: "var(--muted)" }}>{item.transcript}</div></details>}</div>)}
      <Button variant="outline" style={{ marginTop: 14 }} onClick={() => load(skill)}>Start another set</Button>
    </Card>}
    {attempts.length > 0 && <Card style={{ marginTop: 18 }}><strong>Saved attempt history</strong><div style={{ color: "var(--muted)", fontSize: 12, margin: "6px 0 10px" }}>Average accuracy: {Math.round(attempts.reduce((sum, item) => sum + (item.accuracy_percent || 0), 0) / attempts.length)}% across {attempts.length} saved attempt(s).</div>{attempts.slice(0, 10).map(a => <div key={a.id} style={{ display: "flex", justifyContent: "space-between", padding: "8px 0", borderTop: "1px solid var(--border)", fontSize: 12 }}><span>{a.skill} · {a.score}/{a.total} ({a.accuracy_percent}%)</span><span style={{ color: "var(--muted)" }}>{a.completed_at?.slice(0, 10)}</span></div>)}</Card>}
  </div>;
}
