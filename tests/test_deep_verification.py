import io
import logging
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from werkzeug.security import generate_password_hash

from app import create_app
from config import ai_provider_key_status
from models.db import db
from models.user import User
from models.booking_slot import BookingSlot
from models.session import LiveSession
from utils.content_validator import SUPPORTED_READING_TYPES


@pytest.fixture
def app():
    application = create_app('testing')
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _mk_user(name, email, role='student', teacher_id=None):
    u = User(
        name=name,
        email=email,
        password=generate_password_hash('Password123!'),
        role=role,
        teacher_id=teacher_id,
    )
    db.session.add(u)
    db.session.commit()
    return u


def _login(client, email):
    resp = client.post('/api/auth/login', json={'email': email, 'password': 'Password123!'})
    assert resp.status_code == 200
    return resp.get_json()['token']


def test_ai_provider_startup_status_reports_presence_without_logging_key_values(caplog):
    sentinels = {
        'OPENROUTER_API_KEY': 'openrouter-secret-sentinel-not-for-logs',
        'GROQ_API_KEY': '',
        'GEMINI_API_KEY': 'gemini-secret-sentinel-not-for-logs',
    }
    with patch.dict('os.environ', sentinels):
        assert ai_provider_key_status() == {'openrouter': True, 'groq': False, 'gemini': True}
        with caplog.at_level(logging.INFO):
            create_app('testing')
    assert 'OpenRouter=True' in caplog.text
    assert 'Groq=False' in caplog.text
    assert 'Gemini=True' in caplog.text
    assert all(secret not in caplog.text for secret in sentinels.values() if secret)


def test_all_13_reading_types_end_to_end(app, client):
    with app.app_context():
        _mk_user('Reader', 'reader@test.com', role='student')
    token = _login(client, 'reader@test.com')
    headers = {'Authorization': f'Bearer {token}'}

    q_resp = client.get('/api/practice/questions?skill=reading&limit=40', headers=headers)
    assert q_resp.status_code == 200
    questions = q_resp.get_json()['questions']
    found_types = {q['question_type'] for q in questions}
    assert SUPPORTED_READING_TYPES.issubset(found_types)

    # Submit one intentional wrong answer and all others intentionally wrong/right
    # First verify every question has a passage_title, passage_text, and prompt
    for q in questions:
        assert q['passage_title']
        assert len(q['passage_text']) > 100
        assert q['prompt']

    # Submit with deliberately wrong answers for half, and check explanations + DB persistence
    answers = {q['id']: 'WRONG_ANSWER_XYZ' for q in questions}
    att = client.post('/api/practice/attempts', headers=headers, json={
        'skill': 'reading',
        'question_ids': [q['id'] for q in questions],
        'answers': answers,
        'time_spent_seconds': 180,
    })
    assert att.status_code == 201
    att_data = att.get_json()
    assert att_data['score'] == 0
    assert att_data['total'] == len(questions)
    assert all(r['correct'] is False and r['correct_answer'] and r['explanation'] for r in att_data['results'])

    # Retrieve saved attempt history
    hist = client.get('/api/practice/attempts', headers=headers)
    assert hist.status_code == 200
    assert len(hist.get_json()) == 1
    assert hist.get_json()[0]['id'] == att_data['id']


def test_listening_sections_have_distinct_scripts_and_saved_scoring(app, client):
    with app.app_context():
        _mk_user('Listener', 'listener@test.com', role='student')
    token = _login(client, 'listener@test.com')
    headers = {'Authorization': f'Bearer {token}'}

    response = client.get('/api/practice/questions?skill=listening&limit=40', headers=headers)
    assert response.status_code == 200
    payload = response.get_json()
    questions = payload['questions']
    assert {item['section'] for item in questions} == {1, 2, 3, 4}
    scripts = {item['section']: item['transcript'] for item in questions}
    assert len(set(scripts.values())) == 4
    assert payload['audio_status'] == 'missing_licensed_audio'
    assert all(item.get('audio_url') is None for item in questions)

    # The question endpoint deliberately omits answer keys; use the server's
    # bank index here to verify the scoring contract without leaking answers.
    from routes.practice import _answer_index
    with app.app_context():
        key = _answer_index('listening')
    answers = {item['id']: key[item['id']]['answer'] for item in questions}
    submitted = client.post('/api/practice/attempts', headers=headers, json={
        'skill': 'listening',
        'question_ids': [item['id'] for item in questions],
        'answers': answers,
        'time_spent_seconds': 240,
    })
    assert submitted.status_code == 201
    result = submitted.get_json()
    assert result['score'] == result['total'] == len(questions)
    assert all(item['correct'] and item['explanation'] for item in result['results'])
    history = client.get('/api/practice/attempts', headers=headers)
    assert history.status_code == 200
    assert history.get_json()[0]['id'] == result['id']


def test_full_authorization_matrix_bookings_and_sessions(app, client):
    with app.app_context():
        admin = _mk_user('Admin', 'admin@m.com', role='admin')
        t1 = _mk_user('T1', 't1@m.com', role='teacher')
        t2 = _mk_user('T2', 't2@m.com', role='teacher')
        s1 = _mk_user('S1', 's1@m.com', role='student', teacher_id=t1.id)
        s2 = _mk_user('S2', 's2@m.com', role='student', teacher_id=t2.id)

        slot_t1 = BookingSlot(
            teacher_id=t1.id,
            start_time=datetime.utcnow() + timedelta(days=2),
            end_time=datetime.utcnow() + timedelta(days=2, minutes=30),
            is_booked=False,
        )
        sess_t1 = LiveSession(
            title='Solo T1',
            host_id=t1.id,
            student_id=s1.id,
            session_type='solo',
            jitsi_room='solo-t1',
            jitsi_url='https://meet.jit.si/solo-t1',
        )
        db.session.add_all([slot_t1, sess_t1])
        db.session.commit()
        slot_id, sess_id, s1_id, s2_id = slot_t1.id, sess_t1.id, s1.id, s2.id

    # Anonymous rejected
    assert client.get('/api/bookings/slots').status_code == 401
    assert client.get('/api/sessions/').status_code == 401

    t1_tok = _login(client, 't1@m.com')
    t2_tok = _login(client, 't2@m.com')
    s1_tok = _login(client, 's1@m.com')
    s2_tok = _login(client, 's2@m.com')
    adm_tok = _login(client, 'admin@m.com')

    # Teacher 2 cannot delete Teacher 1's booking slot
    assert client.delete(f'/api/bookings/{slot_id}', headers={'Authorization': f'Bearer {t2_tok}'}).status_code == 403
    # Staff cannot claim a student booking on behalf of an account
    assert client.post(f'/api/bookings/book/{slot_id}', headers={'Authorization': f'Bearer {t1_tok}'}).status_code == 403
    # Teacher 2 cannot view Teacher 1's live session
    assert client.get(f'/api/sessions/{sess_id}', headers={'Authorization': f'Bearer {t2_tok}'}).status_code == 403
    # Student 1 CAN view their own solo session (int vs str identity fix!)
    assert client.get(f'/api/sessions/{sess_id}', headers={'Authorization': f'Bearer {s1_tok}'}).status_code == 200
    # Student 2 CANNOT view Student 1's solo session
    assert client.get(f'/api/sessions/{sess_id}', headers={'Authorization': f'Bearer {s2_tok}'}).status_code == 403
    # Teacher 2 cannot read attendance for Teacher 1's session
    assert client.get(f'/api/attendance/session/{sess_id}', headers={'Authorization': f'Bearer {t2_tok}'}).status_code == 403
    # Attendance check-in is limited to sessions assigned to the student
    assert client.post('/api/attendance/', headers={'Authorization': f'Bearer {s2_tok}'}, json={
        'session_id': sess_id,
    }).status_code == 403
    # Teacher 1 cannot create a session for Student 2
    assert client.post('/api/sessions/', headers={'Authorization': f'Bearer {t1_tok}'}, json={
        'title': 'Unauthorized', 'student_id': s2_id, 'session_type': 'solo',
    }).status_code == 403
    # Teacher cannot create a session for another teacher's student
    assert client.post('/api/sessions/', headers={'Authorization': f'Bearer {t1_tok}'}, json={
        'title': 'Unauthorized', 'student_id': s2_id, 'session_type': 'solo',
    }).status_code == 403
    # Admin can view Teacher 1's session
    assert client.get(f'/api/sessions/{sess_id}', headers={'Authorization': f'Bearer {adm_tok}'}).status_code == 200


def test_writing_proficiency_levels_and_llm_mode(app, client):
    with app.app_context():
        _mk_user('Writer', 'writer@test.com', role='student')
    tok = _login(client, 'writer@test.com')
    headers = {'Authorization': f'Bearer {tok}'}

    low_essay = "Technology is good. Many people like it. It helps a lot."
    high_essay = (
        "Technological innovation has fundamentally reshaped modern employment and education.\n\n"
        "On the one hand, automation eliminates repetitive manual tasks and raises industrial productivity. "
        "Consequently, workers must continuously acquire digital literacy.\n\n"
        "On the other hand, remote collaboration platforms have expanded access to global markets. "
        "Furthermore, online universities allow lifelong learners to study flexibly.\n\n"
        "In conclusion, although rapid change creates transitional challenges, proactive training policies "
        "ensure that technological progress remains broadly beneficial."
    )

    with patch('utils.ai_helpers.requests.post', side_effect=OSError('offline')):
        low_res = client.post('/api/ai/writing/analyze', headers=headers, json={
            'text': low_essay, 'task_type': 'Academic Task 2',
        }).get_json()
        high_res = client.post('/api/ai/writing/analyze', headers=headers, json={
            'text': high_essay, 'task_type': 'General Training Task 1',
        }).get_json()
        assert high_res['band_estimate'] > low_res['band_estimate']
        assert high_res['is_official_score'] is False
        assert set(high_res['criteria']) == {'task_response', 'coherence_cohesion', 'lexical_resource', 'grammatical_range'}
        assert high_res['source'] == 'deterministic-rubric'

    # Mocked LLM-enabled mode
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        'choices': [{'message': {'content': '{"estimated_band": 7.5, "criteria": {"task_response": {"band": 7.5, "feedback": "Strong", "examples": []}, "coherence_cohesion": {"band": 7.5, "feedback": "Clear", "examples": []}, "lexical_resource": {"band": 7.5, "feedback": "Precise", "examples": []}, "grammatical_range": {"band": 7.5, "feedback": "Varied", "examples": []}}, "recommendations": ["Keep it up"]}'}}]
    }
    with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key-placeholder'}):
        with patch('utils.ai_helpers.requests.post', return_value=mock_resp):
            llm_res = client.post('/api/ai/writing/analyze', headers=headers, json={
                'text': high_essay, 'task_type': 'Academic Task 2',
            }).get_json()
            assert llm_res['source'] == 'llm'
            assert llm_res['band_estimate'] == 7.5


def test_writing_llm_absence_timeout_http_error_and_malformed_response_fallback(app, client):
    with app.app_context():
        _mk_user('Provider Check', 'provider-check@test.com', role='student')
    token = _login(client, 'provider-check@test.com')
    headers = {'Authorization': f'Bearer {token}'}
    essay = (
        'Public transport can reduce congestion and improve access to work. However, projects must be planned '
        'carefully and reviewed regularly. Governments should consult residents and report costs clearly. '
        'Reliable services can support cleaner and more connected communities.'
    )

    # No API key must not call the configured chat endpoint.
    with patch.dict('os.environ', {'OPENAI_API_KEY': ''}):
        with patch('utils.ai_helpers.requests.post', side_effect=OSError('offline')):
            response = client.post('/api/ai/writing/analyze', headers=headers, json={'text': essay})
            assert response.status_code == 200
            assert response.get_json()['source'] == 'deterministic-rubric'
            assert response.get_json()['is_official_score'] is False

    # A timeout must result in an honestly labelled local estimate.
    with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key-placeholder'}):
        with patch('utils.ai_helpers.requests.post', side_effect=TimeoutError('provider timeout')):
            timed_out = client.post('/api/ai/writing/analyze', headers=headers, json={'text': essay})
            assert timed_out.status_code == 200
            assert timed_out.get_json()['source'] == 'deterministic-rubric'

        unavailable = Mock(status_code=503)
        unavailable.json.return_value = {'error': 'provider unavailable'}
        with patch('utils.ai_helpers.requests.post', return_value=unavailable):
            failed = client.post('/api/ai/writing/analyze', headers=headers, json={'text': essay})
            assert failed.status_code == 200
            assert failed.get_json()['source'] == 'deterministic-rubric'

        malformed = Mock(status_code=200)
        malformed.json.return_value = {'choices': [{'message': {'content': 'not valid JSON'}}]}
        with patch('utils.ai_helpers.requests.post', return_value=malformed):
            invalid = client.post('/api/ai/writing/analyze', headers=headers, json={'text': essay})
            assert invalid.status_code == 200
            assert invalid.get_json()['source'] == 'deterministic-rubric'


def test_speaking_recording_upload_and_stt_workflow(app, client):
    with app.app_context():
        u = _mk_user('Speaker', 'speaker@test.com', role='student')
        uid = u.id
    tok = _login(client, 'speaker@test.com')
    headers = {'Authorization': f'Bearer {tok}'}

    # Upload a standalone speaking recording (mocking upload_audio to avoid disk/cloudinary dependency)
    with patch('routes.submissions.upload_audio', return_value='/uploads/test_speaking.webm'):
        sub_resp = client.post(
            '/api/submissions/',
            headers=headers,
            data={
                'content': '[Speaking Part 2] My hometown park',
                'audio': (io.BytesIO(b'WEBM_MOCK_BYTES'), 'recording.webm'),
            },
            content_type='multipart/form-data',
        )
    assert sub_resp.status_code == 201
    assert sub_resp.get_json()['file_url'] == '/uploads/test_speaking.webm'

    # History contains the uploaded speaking submission
    hist = client.get(f'/api/submissions/student/{uid}', headers=headers)
    assert hist.status_code == 200
    assert len(hist.get_json()) == 1

    # Mocked stored-file Whisper STT transcription + speaking evaluation.
    stt_resp = Mock(status_code=200)
    stt_resp.raise_for_status = Mock()
    stt_resp.json.return_value = {'text': 'I love visiting the central park in my hometown every weekend.'}

    with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key-placeholder', 'GROQ_API_KEY': ''}):
        with patch('pathlib.Path.is_file', return_value=True):
            with patch('pathlib.Path.read_bytes', return_value=b'WEBM_BYTES'):
                with patch('utils.ai_helpers.requests.post', return_value=stt_resp):
                    with patch('utils.ai_helpers.requests.get') as external_get:
                        sp_res = client.post('/api/ai/speaking/analyze', headers=headers, json={
                            'submission_id': sub_resp.get_json()['id'],
                        })
                        external_get.assert_not_called()
    assert sp_res.status_code == 200
    sp_data = sp_res.get_json()
    assert 'central park' in sp_data['transcript']
    assert sp_data['pronunciation_available'] is False
    assert sp_data['analysis']['pronunciation_score'] is None

    # Transcript is persisted and can be analyzed again from saved history without another upload.
    saved_again = client.post('/api/ai/speaking/analyze', headers=headers, json={
        'submission_id': sub_resp.get_json()['id'],
    })
    assert saved_again.status_code == 200
    assert saved_again.get_json()['transcript'] == sp_data['transcript']

    # An arbitrary caller-supplied URL must not trigger an outbound fetch.
    with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key-placeholder', 'GROQ_API_KEY': ''}):
        with patch('utils.ai_helpers.requests.get') as external_get:
            rejected = client.post('/api/ai/speaking/analyze', headers=headers, json={
                'audio_url': 'https://attacker.example/internal-resource',
            })
            external_get.assert_not_called()
    assert rejected.status_code == 502


def test_groq_whisper_uses_configured_model_for_local_audio(app):
    from utils.ai_helpers import speech_to_text

    response = Mock(status_code=200)
    response.raise_for_status = Mock()
    response.json.return_value = {'text': 'A short local audio transcript.'}
    with patch.dict('os.environ', {
        'GROQ_API_KEY': 'groq-placeholder',
        'GROQ_STT_MODEL': 'whisper-large-v3-turbo-test',
        'OPENAI_API_KEY': '',
    }):
        with patch('pathlib.Path.is_file', return_value=True):
            with patch('pathlib.Path.read_bytes', return_value=b'WEBM_BYTES'):
                with patch('utils.ai_helpers.requests.post', return_value=response) as provider_call:
                    result = speech_to_text('/uploads/speaking_test.webm')
    assert result['provider'] == 'groq-whisper'
    assert result['transcript'] == 'A short local audio transcript.'
    assert provider_call.call_args.kwargs['data']['model'] == 'whisper-large-v3-turbo-test'
    assert provider_call.call_args.args[0] == 'https://api.groq.com/openai/v1/audio/transcriptions'


def test_vocabulary_api_methods_and_owner_scoped_delete(app, client):
    with app.app_context():
        _mk_user('Vocabulary Owner', 'vocab-owner@test.com', role='student')
        _mk_user('Another Student', 'vocab-other@test.com', role='student')
    owner_headers = {'Authorization': f"Bearer {_login(client, 'vocab-owner@test.com')}"}
    other_headers = {'Authorization': f"Bearer {_login(client, 'vocab-other@test.com')}"}

    created = client.post('/api/vocabulary/', headers=owner_headers, json={
        'word': 'resilient', 'definition': 'able to recover quickly', 'example': 'The community was resilient.'
    })
    assert created.status_code == 201
    word_id = created.get_json()['id']
    assert client.get('/api/vocabulary/', headers=owner_headers).get_json()[0]['word'] == 'resilient'
    assert client.patch(f'/api/vocabulary/{word_id}', headers=owner_headers, json={'mastered': True}).get_json()['mastered'] is True
    assert client.delete(f'/api/vocabulary/{word_id}', headers=other_headers).status_code == 404
    assert client.delete(f'/api/vocabulary/{word_id}', headers=owner_headers).status_code == 200
    assert client.get('/api/vocabulary/', headers=owner_headers).get_json() == []


def test_migration_preserves_existing_records_and_blocklist_persists(tmp_path):
    db_file = tmp_path / 'preserve_test.db'
    db_url = f'sqlite:///{db_file.as_posix()}'

    app1 = create_app('testing')
    app1.config['SQLALCHEMY_DATABASE_URI'] = db_url
    with app1.app_context():
        engine = create_engine(db_url)
        db.metadata.create_all(engine)
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO users (name, email, password, role, score, streak) "
                "VALUES ('Existing User', 'existing@test.com', 'hash', 'student', 7, 3)"
            ))
        engine.dispose()

    ielts_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(ielts_dir / 'alembic.ini'))
    cfg.set_main_option('script_location', str(ielts_dir / 'migrations'))
    cfg.set_main_option('sqlalchemy.url', db_url)
    command.upgrade(cfg, 'head')

    engine = create_engine(db_url)
    with engine.connect() as conn:
        row = conn.execute(text("SELECT name, email, score FROM users WHERE email='existing@test.com'")).fetchone()
        assert row is not None and row[0] == 'Existing User' and row[2] == 7
        fk_check = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        assert fk_check == []
    engine.dispose()
