import json
from pathlib import Path
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from models.db import db
from models.user import User
from utils.content_validator import (
    SUPPORTED_READING_TYPES,
    deduplicate_items,
    is_garbage_or_placeholder,
    validate_listening_section,
    validate_mcq_item,
    validate_reading_passage,
)


def test_content_validator_rejects_garbage_and_placeholders():
    assert is_garbage_or_placeholder({'question': 'Analysis Phase 1 test case 2'})[0] is True
    assert is_garbage_or_placeholder({'question': 'Verification Status code: VERIFIED-1'})[0] is True
    assert is_garbage_or_placeholder({'question': 'TODO: write real question'})[0] is True
    assert is_garbage_or_placeholder({'question': 'What is the main argument in Paragraph B?'})[0] is False

    ok, reason = validate_mcq_item({'question': 'Too short', 'options': ['A', 'B'], 'correct': 0})
    assert ok is False and reason == 'question_too_short'

    ok, reason = validate_mcq_item({
        'question': 'Which paragraph discusses urban heat islands?',
        'options': ['Paragraph A', 'Paragraph B'],
        'correct': 0,
    })
    assert ok is True and reason is None

    deduped = deduplicate_items([
        {'question': 'What is the capital of France?'},
        {'question': '  what is the   capital of france? '},
        {'question': 'What is the capital of Japan?'},
    ])
    assert len(deduped) == 2


def test_curated_bank_covers_all_reading_types_and_listening_sections():
    bank_path = Path(__file__).resolve().parents[1] / 'data' / 'curated_ielts_bank.json'
    bank = json.loads(bank_path.read_text(encoding='utf-8'))

    reading_types_found = set()
    for passage in bank['reading']:
        ok, errs = validate_reading_passage(passage)
        assert ok, f"Passage {passage.get('id')} failed validation: {errs}"
        for q in passage['questions']:
            reading_types_found.add(q['question_type'])

    assert SUPPORTED_READING_TYPES.issubset(reading_types_found), (
        f"Missing reading types: {SUPPORTED_READING_TYPES - reading_types_found}"
    )

    sections_found = set()
    for section in bank['listening']:
        ok, errs = validate_listening_section(section)
        assert ok, f"Listening {section.get('id')} failed validation: {errs}"
        sections_found.add(section['section'])

    assert sections_found == {1, 2, 3, 4}


@pytest.fixture
def client():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        user = User(
            name='Practice Student',
            email='practice@example.com',
            password=generate_password_hash('Password123!'),
            role='student',
        )
        db.session.add(user)
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_practice_reading_and_listening_endpoints(client):
    login = client.post('/api/auth/login', json={'email': 'practice@example.com', 'password': 'Password123!'})
    token = login.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    r_resp = client.get('/api/practice/questions?skill=reading&limit=20', headers=headers)
    assert r_resp.status_code == 200
    r_data = r_resp.get_json()
    assert r_data['available'] is True
    assert len(r_data['questions']) >= 13

    l_resp = client.get('/api/practice/questions?skill=listening&limit=20', headers=headers)
    assert l_resp.status_code == 200
    l_data = l_resp.get_json()
    assert l_data['available'] is True
    assert len(l_data['questions']) >= 4

    # Submit a reading attempt
    attempt = client.post('/api/practice/attempts', headers=headers, json={
        'skill': 'reading',
        'question_ids': ['CUR-R1-Q1', 'CUR-R1-Q5'],
        'answers': {'CUR-R1-Q1': 'true', 'CUR-R1-Q5': 'RETENTION'},
        'time_spent_seconds': 95,
    })
    assert attempt.status_code == 201
    att_data = attempt.get_json()
    assert att_data['score'] == 2
    assert att_data['total'] == 2
    assert all(r['correct'] for r in att_data['results'])

    # Submit a listening attempt
    l_attempt = client.post('/api/practice/attempts', headers=headers, json={
        'skill': 'listening',
        'question_ids': ['CUR-L1-Q2', 'CUR-L1-Q4'],
        'answers': {'CUR-L1-Q2': '38', 'CUR-L1-Q4': 'rs4 8pl'},
        'time_spent_seconds': 60,
    })
    assert l_attempt.status_code == 201
    l_att_data = l_attempt.get_json()
    assert l_att_data['score'] == 2
    assert 'transcript' in l_att_data['results'][0]
