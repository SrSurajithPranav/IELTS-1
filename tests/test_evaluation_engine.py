from unittest.mock import patch
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from models.db import db
from models.user import User


@pytest.fixture
def client():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        user = User(
            name='Eval Student',
            email='eval@example.com',
            password=generate_password_hash('Password123!'),
            role='student',
        )
        db.session.add(user)
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _headers(client):
    login = client.post('/api/auth/login', json={'email': 'eval@example.com', 'password': 'Password123!'})
    return {'Authorization': f"Bearer {login.get_json()['token']}"}


def test_writing_analyze_and_rewrite_honest_fallback(client):
    headers = _headers(client)
    essay = (
        "Many people think that big cities have a lot of problems.\n\n"
        "However, public transport can help reduce traffic congestion. "
        "Furthermore, green parks are very important for citizens.\n\n"
        "In conclusion, governments should invest in sustainable infrastructure."
    )

    with patch.dict('os.environ', {'OPENAI_API_KEY': '', 'GROQ_API_KEY': ''}):
      with patch('utils.ai_helpers.requests.post', side_effect=OSError('offline')):
        res = client.post('/api/ai/writing/analyze', headers=headers, json={
            'text': essay,
            'task_type': 'Task 2',
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data['evaluation_available'] is True
        assert data['is_official_score'] is False
        assert set(data['criteria'].keys()) == {
            'task_response',
            'coherence_cohesion',
            'lexical_resource',
            'grammatical_range',
        }
        assert len(data['vocabulary_suggestions']) >= 1

        rw = client.post('/api/ai/writing/rewrite', headers=headers, json={'text': essay})
        assert rw.status_code == 200
        rw_data = rw.get_json()
        assert rw_data['evaluation_available'] is True
        assert rw_data['provider_configured'] is False
        assert 'significant' in rw_data['rewritten_text'] or 'numerous' in rw_data['rewritten_text']


def test_speaking_analyze_honest_pronunciation_and_stt(client):
    headers = _headers(client)
    with patch.dict('os.environ', {'OPENAI_API_KEY': '', 'GROQ_API_KEY': ''}):
        with patch('utils.ai_helpers.requests.post', side_effect=OSError('offline')):
            res = client.post('/api/ai/speaking/analyze', headers=headers, json={
                'transcript': 'I enjoy visiting the city library because it is quiet and helps me focus on my studies.',
            })
            assert res.status_code == 200
            data = res.get_json()
            assert data['evaluation_available'] is False
            assert data['transcript_checks_available'] is True
            assert data['pronunciation_available'] is False
            assert data['analysis']['pronunciation_score'] is None
            assert data['analysis']['fluency_score'] is None
            assert data['analysis']['lexical_score'] is None
            assert data['analysis']['grammar_score'] is None
            assert data['analysis']['suggestions'] == []
            assert 'No IELTS criterion estimates' in data['notice']
            assert data['criteria']['pronunciation']['available'] is False

            # Audio-only without a configured provider honestly reports STT unavailable.
            stt_res = client.post('/api/ai/speaking/analyze', headers=headers, json={
                'audio_url': '/uploads/audio.webm',
            })
            assert stt_res.status_code == 200
            assert stt_res.get_json()['evaluation_available'] is False
            assert stt_res.get_json()['stt']['configured'] is False
