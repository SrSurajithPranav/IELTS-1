"""AI & linguistic helper utilities for IELTS evaluation.

- check_grammar        -> LanguageTool public REST API (with safe offline fallback)
- evaluate_writing     -> 4-criterion IELTS Writing rubric (LLM when configured,
                          honest deterministic rubric + LanguageTool otherwise)
- rewrite_writing      -> Configurable LLM rewrite or deterministic rule-based upgrade
- speech_to_text       -> Configurable OpenAI Whisper STT when OPENAI_API_KEY is set;
                          honest unconfigured status otherwise
"""

import json
import os
import re
from collections import Counter
import requests

LANGUAGETOOL_URL = os.getenv("LANGUAGETOOL_URL", "https://api.languagetool.org/v2/check")

COHESIVE_DEVICES = [
    "however", "furthermore", "moreover", "consequently", "therefore",
    "nevertheless", "nonetheless", "in addition", "on the other hand",
    "for instance", "for example", "in contrast", "although", "whereas",
    "in conclusion", "to conclude", "as a result", "meanwhile", "similarly",
]

ACADEMIC_UPGRADES = {
    "big": "significant",
    "good": "beneficial",
    "bad": "detrimental",
    "a lot of": "numerous",
    "lots of": "substantial",
    "very important": "crucial",
    "things": "factors",
    "people think": "many commentators argue",
    "kids": "children",
    "get": "obtain",
    "show": "demonstrate",
    "help": "facilitate",
}


def _round_half_band(value: float) -> float:
    clamped = max(3.0, min(9.0, value))
    return round(clamped * 2) / 2


def _openai_config():
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    base_url = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = (os.getenv("OPENAI_MODEL") or "gpt-4o-mini").strip()
    return api_key, base_url, model


def call_llm_json(system_prompt: str, user_prompt: str, timeout: int = 20) -> dict | None:
    """Call an OpenAI-compatible chat completions endpoint and parse JSON safely."""
    api_key, base_url, model = _openai_config()
    if not api_key:
        return None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    for attempt in range(2):
        try:
            resp = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                if isinstance(parsed, dict):
                    return parsed
        except Exception:
            if attempt == 1:
                return None
    return None


def speech_to_text(audio_url: str) -> dict:
    """Transcribe an app-stored recording via Groq, or OpenAI if Groq is unset.

    Only local upload paths and the exact Cloudinary media host are accepted;
    arbitrary user-supplied URLs are never fetched (SSRF protection).
    """
    from pathlib import Path
    from urllib.parse import urlparse

    def failure(note, configured=True):
        return {"transcript": "", "configured": configured, "mock": False, "note": note}

    groq_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if groq_key:
        api_key = groq_key
        base_url = "https://api.groq.com/openai/v1"
        model = os.getenv("GROQ_STT_MODEL") or "whisper-large-v3-turbo"
        provider = "groq-whisper"
    else:
        api_key, base_url, _ = _openai_config()
        model = os.getenv("OPENAI_STT_MODEL") or "whisper-1"
        provider = "openai-whisper"
    if not api_key:
        return failure("Transcription requires GROQ_API_KEY or OPENAI_API_KEY in the backend environment.", False)
    if not audio_url:
        return failure("A stored audio recording is required.")

    try:
        parsed = urlparse(audio_url)
        if audio_url.startswith("/uploads/") and not parsed.netloc:
            upload_root = (Path(__file__).resolve().parent.parent / "uploads").resolve()
            audio_path = (upload_root / Path(parsed.path).name).resolve()
            if audio_path.parent != upload_root or not audio_path.is_file():
                return failure("Stored recording was not found.")
            audio = audio_path.read_bytes()
            filename = audio_path.name
        elif parsed.scheme == "https" and parsed.hostname == "res.cloudinary.com":
            audio_resp = requests.get(audio_url, timeout=15, allow_redirects=False)
            audio_resp.raise_for_status()
            audio = audio_resp.content
            filename = Path(parsed.path).name or "speech.webm"
        else:
            return failure("Only recordings stored by this application can be transcribed.")
        if len(audio) > 25 * 1024 * 1024:
            return failure("Recording is larger than 25 MB.")
        files = {"file": (filename, audio, "application/octet-stream")}
        data = {"model": model}
        stt_resp = requests.post(
            f"{base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files=files,
            data=data,
            timeout=45,
        )
        stt_resp.raise_for_status()
        transcript = (stt_resp.json().get("text") or "").strip()
        if not transcript:
            return failure("No speech was detected.")
        return {"transcript": transcript, "configured": True, "mock": False, "provider": provider}
    except Exception as exc:
        # Provider response details may contain request data; expose only the exception type.
        return {"transcript": "", "configured": True, "mock": False,
                "error": f"Speech-to-text provider failed ({type(exc).__name__})."}


def check_grammar(text: str) -> dict:
    """Check grammar via LanguageTool public API with safe offline fallback."""
    words = text.split()
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    long_words = [w for w in words if len(w.strip(".,!?;:\"'()")) > 7]
    avg_sent_len = len(words) / max(len(sentences), 1)

    lt_matches = []
    languagetool_available = False
    try:
        resp = requests.post(
            LANGUAGETOOL_URL,
            data={"text": text, "language": "en-GB"},
            timeout=6,
        )
        if resp.status_code == 200:
            lt_matches = resp.json().get("matches", [])
            languagetool_available = True
    except Exception:
        pass

    error_count = len(lt_matches)
    base_score = min(100, int(60 + len(words) * 0.08 + len(long_words) * 0.4))
    grammar_score = max(20, base_score - error_count * 4)

    error_details = []
    repeated_rules = Counter()
    for m in lt_matches[:12]:
        ctx = m.get("context", {})
        text_snippet = ctx.get("text", "")
        offset = ctx.get("offset", 0)
        length = ctx.get("length", 0)
        wrong = text_snippet[offset:offset + length] if text_snippet else ""
        replacements = [r["value"] for r in m.get("replacements", [])[:3]]
        rule_type = m.get("rule", {}).get("issueType", "grammar")
        repeated_rules[rule_type] += 1
        error_details.append({
            "wrong": wrong,
            "message": m.get("message", ""),
            "suggestions": replacements,
            "rule": rule_type,
        })

    suggestions = _get_suggestions(text, avg_sent_len, len(long_words), error_details)
    vocab_richness = round(len({w.lower().strip(".,!?;:\"'()") for w in words if w}) / max(len(words), 1), 2)

    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "avg_sentence_length": round(avg_sent_len, 1),
        "vocabulary_richness": vocab_richness,
        "grammar_score": grammar_score,
        "error_count": error_count,
        "errors": error_details[:6],
        "repeated_issue_types": dict(repeated_rules),
        "suggestions": suggestions,
        "languagetool_available": languagetool_available,
        "mock": False,
    }


def _get_suggestions(text, avg_sent_len, long_word_count, errors):
    suggestions = []
    for e in errors[:3]:
        if e["wrong"] and e["suggestions"]:
            suggestions.append(f'Replace "{e["wrong"]}" -> "{e["suggestions"][0]}" ({e["message"]})')
    if avg_sent_len < 15:
        suggestions.append("Combine short clauses into complex sentences to demonstrate grammatical range.")
    if long_word_count < 8:
        suggestions.append("Incorporate more precise academic vocabulary (e.g., significant, consequently, demonstrate).")
    lower = text.lower()
    if not any(d in lower for d in ("however", "furthermore", "moreover", "consequently")):
        suggestions.append("Add cohesive devices: however, furthermore, consequently, in addition.")
    if len([p for p in text.split("\n") if p.strip()]) < 3:
        suggestions.append("Organize your response into clear paragraphs (introduction, body paragraphs, conclusion).")
    return suggestions[:6]


def evaluate_writing_rubric(text: str, task_type: str = "Task 2", prompt: str = "") -> dict:
    """Evaluate IELTS Writing across all 4 official criteria with honest disclaimers."""
    grammar = check_grammar(text)
    words = text.split()
    word_count = len(words)
    lower = text.lower()
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    target_words = 150 if "task 1" in (task_type or "").lower() else 250

    found_cohesive = [d for d in COHESIVE_DEVICES if re.search(rf"\b{re.escape(d)}\b", lower)]
    vocab_suggestions = []
    for casual, academic in ACADEMIC_UPGRADES.items():
        if re.search(rf"\b{re.escape(casual)}\b", lower):
            vocab_suggestions.append({"original": casual, "suggested": academic})

    # Try configurable LLM evaluation first
    llm_result = call_llm_json(
        system_prompt=(
            "You are an IELTS Writing practice coach. Evaluate the essay strictly on the 4 IELTS criteria: "
            "task_response, coherence_cohesion, lexical_resource, grammatical_range. "
            "Return JSON with keys: estimated_band (number 3.0-9.0 in 0.5 steps), "
            "criteria (object with each criterion having band, feedback, examples array), "
            "recommendations (array of strings)."
        ),
        user_prompt=f"Task Type: {task_type}\nPrompt: {prompt or 'N/A'}\n\nEssay ({word_count} words):\n{text}",
    )
    if llm_result and isinstance(llm_result.get("criteria"), dict):
        return {
            "estimated_band": llm_result.get("estimated_band"),
            "is_official_score": False,
            "disclaimer": "Estimated AI practice indicator only — not an official IELTS examiner score.",
            "evaluation_available": True,
            "provider": "llm",
            "word_count": word_count,
            "target_words": target_words,
            "criteria": llm_result["criteria"],
            "grammar_corrections": grammar["errors"],
            "vocabulary_suggestions": vocab_suggestions,
            "cohesive_devices_used": found_cohesive,
            "repeated_mistakes": grammar["repeated_issue_types"],
            "recommendations": llm_result.get("recommendations", grammar["suggestions"]),
            "analysis": grammar,
        }

    # Deterministic 4-criterion practice rubric fallback
    length_ratio = min(1.0, word_count / max(target_words, 1))
    ta_band = _round_half_band(4.0 + length_ratio * 2.5 + (0.5 if len(paragraphs) >= 3 else 0.0))
    cc_band = _round_half_band(4.5 + min(len(found_cohesive), 6) * 0.35 + (0.5 if len(paragraphs) >= 3 else 0.0))
    lr_band = _round_half_band(4.5 + min(grammar["vocabulary_richness"], 0.7) * 3.0 - min(len(vocab_suggestions), 4) * 0.2)
    gr_band = _round_half_band(4.5 + (grammar["grammar_score"] / 100.0) * 2.5)
    overall = _round_half_band((ta_band + cc_band + lr_band + gr_band) / 4.0)

    first_sentence = next((s.strip() for s in re.split(r"[.!?]+", text) if s.strip()), "")
    criteria = {
        "task_response": {
            "band": ta_band,
            "feedback": (
                f"Word count is {word_count} (recommended minimum: {target_words}). "
                + ("Meets target length." if word_count >= target_words else f"Add ~{target_words - word_count} more words to fully develop your points.")
            ),
            "examples": [first_sentence[:140]] if first_sentence else [],
        },
        "coherence_cohesion": {
            "band": cc_band,
            "feedback": f"Detected {len(paragraphs)} paragraph(s) and {len(found_cohesive)} cohesive device(s).",
            "examples": found_cohesive[:5],
        },
        "lexical_resource": {
            "band": lr_band,
            "feedback": f"Lexical diversity ratio: {grammar['vocabulary_richness']}.",
            "examples": [f"'{v['original']}' -> '{v['suggested']}'" for v in vocab_suggestions[:4]],
        },
        "grammatical_range": {
            "band": gr_band,
            "feedback": f"Average sentence length: {grammar['avg_sentence_length']} words; {grammar['error_count']} grammar/spelling issue(s) flagged.",
            "examples": [e["wrong"] for e in grammar["errors"][:3] if e.get("wrong")],
        },
    }

    return {
        "estimated_band": overall,
        "is_official_score": False,
        "disclaimer": "Estimated rule-based practice indicator only — not an official IELTS examiner score.",
        "evaluation_available": True,
        "provider": "deterministic-rubric",
        "word_count": word_count,
        "target_words": target_words,
        "criteria": criteria,
        "grammar_corrections": grammar["errors"],
        "vocabulary_suggestions": vocab_suggestions,
        "cohesive_devices_used": found_cohesive,
        "repeated_mistakes": grammar["repeated_issue_types"],
        "recommendations": grammar["suggestions"],
        "analysis": grammar,
    }


def rewrite_writing_draft(text: str, target_band: float = 7.5) -> dict:
    """Rewrite/upgrade an essay using LLM when configured, or deterministic upgrades otherwise."""
    llm_result = call_llm_json(
        system_prompt=(
            "You are an IELTS Writing tutor. Rewrite the student's draft to target Band "
            f"{target_band}, preserving their core ideas while improving academic vocabulary, "
            "cohesion, and grammar. Return JSON with keys: rewritten_text, changes (array of short explanations)."
        ),
        user_prompt=text,
    )
    if llm_result and llm_result.get("rewritten_text"):
        return {
            "rewritten_text": llm_result["rewritten_text"],
            "changes": llm_result.get("changes", []),
            "provider": "llm",
            "provider_configured": True,
            "evaluation_available": True,
        }

    # Deterministic rule-based academic register & grammar upgrade
    upgraded = text
    changes = []
    for casual, academic in ACADEMIC_UPGRADES.items():
        pattern = re.compile(rf"\b{re.escape(casual)}\b", re.IGNORECASE)
        if pattern.search(upgraded):
            upgraded = pattern.sub(academic, upgraded)
            changes.append(f"Upgraded '{casual}' -> '{academic}' for stronger academic register.")

    grammar = check_grammar(upgraded)
    for err in grammar["errors"]:
        if err["wrong"] and err["suggestions"]:
            upgraded = upgraded.replace(err["wrong"], err["suggestions"][0], 1)
            changes.append(f"Fixed '{err['wrong']}' -> '{err['suggestions'][0]}'")

    if not changes:
        changes.append("No automatic lexical/grammar substitutions triggered; consider varying sentence openings and adding cohesive linkers.")

    return {
        "rewritten_text": upgraded,
        "changes": changes,
        "provider": "rule-based-enhancer",
        "provider_configured": False,
        "evaluation_available": True,
        "notice": "Rule-based academic vocabulary and grammar corrections applied. Configure OPENAI_API_KEY for full AI paraphrasing.",
    }


def paraphrase_text(text: str, max_variants: int = 3):
    """Lightweight paraphrase generator for quiz review variants."""
    import random
    synonyms = {
        "most": ["most", "the most", "highly"],
        "useful": ["useful", "helpful", "beneficial"],
        "practice": ["practice", "drills", "exercises"],
        "feedback": ["feedback", "corrections", "comments"],
        "weekly": ["weekly", "week-long", "per-week"],
        "best": ["best", "most effective", "most useful"],
        "support": ["support", "help", "aid"],
        "progress": ["progress", "improvement", "advancement"],
    }
    words = text.split()
    variants = set()
    for _ in range(max_variants * 2):
        new_words = []
        swaps = 0
        for w in words:
            key = w.strip(".,?").lower()
            if key in synonyms and swaps < 2 and random.random() < 0.4:
                choice = random.choice(synonyms[key])
                if w[-1] in ".,?":
                    choice += w[-1]
                new_words.append(choice)
                swaps += 1
            else:
                new_words.append(w)
        candidate = " ".join(new_words)
        variants.add(candidate)
        if len(variants) >= max_variants:
            break
    variants.discard(text)
    return list(variants)
