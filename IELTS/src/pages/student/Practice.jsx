import React, { useEffect, useMemo, useState } from "react";
import { practiceAPI } from "../../services/api";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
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
  const [playingId, setPlayingId] = useState(null);

  const stopSpeech = () => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setPlayingId(null);
  };

  const playTranscript = (question) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (playingId === question.id) {
      stopSpeech();
      return;
    }
    stopSpeech();
    const utterance = new SpeechSynthesisUtterance(question.transcript || "");
    utterance.lang = "en-GB";
    utterance.rate = 0.95;
    utterance.onend = () => setPlayingId(null);
    utterance.onerror = () => setPlayingId(null);
    setPlayingId(question.id);
    window.speechSynthesis.speak(utterance);
  };

  const load = async (targetSkill = skill) => {
    stopSpeech();
    setLoading(true);
    setResult(null);
    setAnswers({});
    try {
      const [questionResponse, history] = await Promise.all([
        practiceAPI.getQuestions(targetSkill, 20),
        practiceAPI.getAttempts(),
      ]);
      setAvailable(questionResponse?.available !== false);
      setReason(questionResponse?.reason || "");
      setQuestions(questionResponse?.questions || []);
      setAttempts(Array.isArray(history) ? history : []);
      setStartedAt(Date.now());
      setElapsed(0);
    } catch (error) {
      setAvailable(false);
      setReason(error.message || "Practice content is unavailable.");
      setQuestions([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(skill);
    return () => stopSpeech();
  }, [skill]);

  useEffect(() => {
    if (!startedAt || result || !available) return undefined;
    const timer = setInterval(() => {
      setElapsed(Math.max(0, Math.floor((Date.now() - startedAt) / 1000)));
    }, 1000);
    return () => clearInterval(timer);
  }, [startedAt, result, available]);

  const answered = useMemo(
    () => questions.filter((question) => String(answers[question.id] || "").trim()).length,
    [answers, questions],
  );

  const submit = async () => {
    if (!questions.length || submitting) return;
    stopSpeech();
    setSubmitting(true);
    try {
      const response = await practiceAPI.submitAttempt({
        skill,
        question_ids: questions.map((question) => question.id),
        answers,
        time_spent_seconds: elapsed,
      });
      setResult(response);
      setAttempts((current) => [response, ...current].slice(0, 5));
    } catch (error) {
      setReason(error.message || "Could not save this attempt.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 8 }}>
        <div className="playfair" style={{ fontSize: 22, fontWeight: 700 }}>
          {skill === "reading" ? "Reading Practice" : "Listening Practice"}
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Button size="sm" variant={skill === "reading" ? "primary" : "outline"} onClick={() => setSkill("reading")}>
            Reading
          </Button>
          <Button size="sm" variant={skill === "listening" ? "primary" : "outline"} onClick={() => setSkill("listening")}>
            Listening
          </Button>
        </div>
      </div>

      <p style={{ color: "var(--muted)", fontSize: 13, marginBottom: 18 }}>
        {skill === "reading"
          ? "Practice across all IELTS Reading question types. Scoring happens on the backend and is saved to your account."
          : "Listen to each section using audio/speech playback and answer the questions. Transcripts appear after submission."}
      </p>

      {loading && <Card>Loading practice content…</Card>}

      {!loading && !available && (
        <Card style={{ border: "1px solid var(--warn)", background: "rgba(183,121,31,.08)" }}>
          <div style={{ fontWeight: 700, marginBottom: 8 }}>Not available yet</div>
          <div style={{ color: "var(--muted)", fontSize: 13 }}>{reason}</div>
        </Card>
      )}

      {!loading && available && questions.length > 0 && !result && (
        <>
          <Card style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
              <div>
                <div style={{ fontWeight: 700 }}>Practice set ({skill})</div>
                <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 4 }}>
                  {answered}/{questions.length} answered
                </div>
              </div>
              <Badge label={`Elapsed ${formatTime(elapsed)}`} color="accent" />
            </div>
          </Card>

          {questions.map((question, index) => (
            <Card key={question.id} style={{ marginBottom: 14 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12, marginBottom: 10, flexWrap: "wrap" }}>
                <div style={{ fontWeight: 700 }}>Question {index + 1}</div>
                <Badge label={String(question.question_type || "").replace(/_/g, " ")} color="warn" />
              </div>

              {skill === "reading" ? (
                <>
                  <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>{question.passage_title}</div>
                  <div style={{ fontSize: 13, lineHeight: 1.6, marginBottom: 12, whiteSpace: "pre-line" }}>{question.passage_text}</div>
                </>
              ) : (
                <div style={{ marginBottom: 12, padding: 12, borderRadius: 10, background: "var(--bg3)", border: "1px solid var(--border)" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
                    Section {question.section} · {question.context_type}
                  </div>
                  <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>{question.scenario}</div>
                  {question.audio_url ? (
                    <audio controls src={question.audio_url} style={{ width: "100%" }} />
                  ) : (
                    <div>
                      <div style={{ fontSize: 11, color: "var(--warn)", marginBottom: 6 }}>
                        ⚠ Licensed IELTS audio recording is not configured for this section. Optional study-aid reader only (not real exam audio):
                      </div>
                      <Button size="sm" variant="outline" onClick={() => playTranscript(question)}>
                        {playingId === question.id ? "⏹ Stop Script Reader" : "🔊 Practice Script Reader (TTS)"}
                      </Button>
                    </div>
                  )}
                </div>
              )}

              <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 8 }}>{question.prompt}</div>

              {Array.isArray(question.options) && question.options.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {question.options.map((opt) => {
                    const selected = answers[question.id] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((current) => ({ ...current, [question.id]: opt }))}
                        style={{
                          textAlign: "left",
                          padding: "10px 12px",
                          borderRadius: 8,
                          border: selected ? "2px solid var(--accent)" : "1px solid var(--border)",
                          background: selected ? "rgba(20,108,114,.1)" : "var(--bg3)",
                          color: "var(--text)",
                          fontSize: 13,
                          fontWeight: selected ? 600 : 400,
                        }}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <input
                  value={answers[question.id] || ""}
                  onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                  placeholder="Type your answer"
                  aria-label={`Answer to question ${index + 1}`}
                  style={{
                    width: "100%", padding: "11px 12px", borderRadius: 8,
                    border: "1px solid var(--border)", background: "var(--bg3)",
                    color: "var(--text)", outline: "none",
                  }}
                />
              )}
            </Card>
          ))}

          <Button onClick={submit} loading={submitting} disabled={submitting}>
            Submit and save attempt
          </Button>
        </>
      )}

      {!loading && result && (
        <Card style={{ marginBottom: 18, border: "1px solid var(--success)", background: "rgba(47,133,90,.08)" }}>
          <div style={{ fontWeight: 700, marginBottom: 6 }}>Attempt saved</div>
          <div style={{ fontSize: 24, fontWeight: 800, color: "var(--accent)" }}>
            {result.score}/{result.total}
          </div>
          <div style={{ color: "var(--muted)", fontSize: 12, margin: "4px 0 14px" }}>
            {result.accuracy_percent}% accuracy · practice score only (not an official IELTS band)
          </div>
          {result.results?.map((item) => (
            <div key={item.id} style={{ padding: "9px 0", borderTop: "1px solid var(--border)", fontSize: 12 }}>
              <strong>{item.correct ? "Correct" : "Review"}</strong> · Your answer: {item.user_answer || "—"} · Correct: {item.correct_answer}
              <div style={{ color: "var(--muted)", marginTop: 3 }}>{item.explanation}</div>
              {item.transcript && (
                <details style={{ marginTop: 4 }}>
                  <summary style={{ cursor: "pointer", color: "var(--accent)" }}>View transcript</summary>
                  <div style={{ marginTop: 4, whiteSpace: "pre-line", color: "var(--muted)" }}>{item.transcript}</div>
                </details>
              )}
            </div>
          ))}
          <Button variant="outline" style={{ marginTop: 14 }} onClick={() => load(skill)}>
            Start another set
          </Button>
        </Card>
      )}

      {attempts.length > 0 && (
        <Card style={{ marginTop: 18 }}>
          <div style={{ fontWeight: 700, marginBottom: 10 }}>Recent saved attempts</div>
          {attempts.slice(0, 5).map((attempt) => (
            <div key={attempt.id} style={{ display: "flex", justifyContent: "space-between", padding: "8px 0", borderTop: "1px solid var(--border)", fontSize: 12 }}>
              <span>{attempt.skill} · {attempt.score}/{attempt.total} ({attempt.accuracy_percent}%)</span>
              <span style={{ color: "var(--muted)" }}>{attempt.completed_at?.slice(0, 10)}</span>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
