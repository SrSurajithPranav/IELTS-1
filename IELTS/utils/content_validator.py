"""Content validation pipeline for IELTS question banks.

Distinguishes valid IELTS practice questions from:
- Template/synthetic garbage (e.g. 'Analysis Phase 1', 'VERIFIED-1')
- Incomplete or malformed records
- Duplicate questions
- Placeholder content ('TODO', 'TBD', 'Lorem ipsum', etc.)
"""
import hashlib
import json
import re

GARBAGE_RE = re.compile(
    r'analysis phase \d+'
    r'|test case \d+'
    r'|test variant'
    r'|dataset variable'
    r'|block \d+'
    r'|item code \d+'
    r'|audio testing track'
    r'|track session \d+'
    r'|status verified'
    r'|verification status'
    r'|context does not support'
    r'|no such detail was provided'
    r'|this is a distractor'
    r'|introduced before the answer'
    r'|VERIFIED-\d+'
    r'|simulate|simulating|simulation'
    r'|placeholder'
    r'|context set \d+'
    r'|cue card presentation topic \d+'
    r'|prompt context.*config.*\d+'
    r'|entry number \d+ simulating',
    re.IGNORECASE,
)

PLACEHOLDER_RE = re.compile(
    r'\b(todo|tbd|lorem ipsum|coming soon|insert here|dummy text|sample question)\b'
    r'|\[insert[^\]]*\]',
    re.IGNORECASE,
)

SUPPORTED_READING_TYPES = {
    'multiple_choice',
    'true_false_not_given',
    'yes_no_not_given',
    'matching_headings',
    'matching_information',
    'matching_features',
    'matching_sentence_endings',
    'sentence_completion',
    'summary_completion',
    'note_completion',
    'table_completion',
    'flow_chart_completion',
    'short_answer',
}


def normalize_text(value: str) -> str:
    return ' '.join(str(value or '').casefold().strip().split())


def is_garbage_or_placeholder(payload) -> tuple[bool, str | None]:
    raw = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    if GARBAGE_RE.search(raw):
        return True, 'garbage_marker'
    if PLACEHOLDER_RE.search(raw):
        return True, 'placeholder_marker'
    return False, None


def validate_mcq_item(item: dict) -> tuple[bool, str | None]:
    if not isinstance(item, dict):
        return False, 'not_a_dict'
    q = (item.get('question') or item.get('q') or item.get('prompt') or '').strip()
    if len(q) < 15:
        return False, 'question_too_short'
    opts = item.get('options') or item.get('opts') or []
    if not isinstance(opts, list) or len(opts) < 2:
        return False, 'insufficient_options'
    if any(not str(o).strip() for o in opts):
        return False, 'empty_option'
    correct = item.get('correct', item.get('c'))
    if isinstance(correct, int):
        if not (0 <= correct < len(opts)):
            return False, 'correct_index_out_of_range'
    elif not str(correct or '').strip():
        return False, 'missing_correct_answer'
    flagged, reason = is_garbage_or_placeholder(item)
    if flagged:
        return False, reason
    return True, None


def validate_reading_passage(passage: dict) -> tuple[bool, list[str]]:
    errors = []
    if not isinstance(passage, dict):
        return False, ['passage_not_a_dict']
    title = (passage.get('passage_title') or '').strip()
    text = (passage.get('passage_text') or '').strip()
    questions = passage.get('questions') or []
    if len(title) < 3:
        errors.append('missing_passage_title')
    if len(text.split()) < 40:
        errors.append('passage_too_short')
    flagged, reason = is_garbage_or_placeholder(passage)
    if flagged:
        errors.append(reason)
    if not isinstance(questions, list) or not questions:
        errors.append('no_questions')
        return False, errors
    for idx, q in enumerate(questions):
        qtype = normalize_text(q.get('question_type', '')).replace(' ', '_').replace('/', '_').replace('-', '_')
        if qtype not in SUPPORTED_READING_TYPES:
            errors.append(f'q{idx}_unsupported_type:{qtype}')
        if len((q.get('prompt') or '').strip()) < 10:
            errors.append(f'q{idx}_prompt_too_short')
        if not str(q.get('answer', '')).strip():
            errors.append(f'q{idx}_missing_answer')
        if qtype in ('multiple_choice', 'matching_headings', 'matching_features', 'matching_sentence_endings'):
            opts = q.get('options') or []
            if not isinstance(opts, list) or len(opts) < 2:
                errors.append(f'q{idx}_missing_options')
    return len(errors) == 0, errors


def validate_listening_section(section: dict) -> tuple[bool, list[str]]:
    errors = []
    if not isinstance(section, dict):
        return False, ['section_not_a_dict']
    script = (section.get('transcript') or section.get('script') or '').strip()
    questions = section.get('questions') or []
    if len(script.split()) < 30:
        errors.append('transcript_too_short')
    flagged, reason = is_garbage_or_placeholder(section)
    if flagged:
        errors.append(reason)
    if not isinstance(questions, list) or not questions:
        errors.append('no_questions')
        return False, errors
    for idx, q in enumerate(questions):
        if len((q.get('prompt') or '').strip()) < 8:
            errors.append(f'q{idx}_prompt_too_short')
        if not str(q.get('answer', '')).strip():
            errors.append(f'q{idx}_missing_answer')
    return len(errors) == 0, errors


def deduplicate_items(items: list[dict], key_fields=('question', 'prompt', 'q')) -> list[dict]:
    seen = set()
    unique = []
    for item in items:
        text = ''
        for field in key_fields:
            if item.get(field):
                text = normalize_text(item[field])
                break
        if not text:
            continue
        digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
        if digest not in seen:
            seen.add(digest)
            unique.append(item)
    return unique
