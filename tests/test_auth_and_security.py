import pytest
from app import create_app
from models.db import db
from models.user import User
from models.task import Task
from models.plan import Plan
from models.submission import Submission
from models.batch import Batch
from models.session import LiveSession
from werkzeug.security import generate_password_hash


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


def _auth_headers(token):
    return {'Authorization': f'Bearer {token}'}


def _create_user(name, email, password, role='student', teacher_id=None):
    u = User(
        name=name,
        email=email,
        password=generate_password_hash(password),
        role=role,
        teacher_id=teacher_id,
    )
    db.session.add(u)
    db.session.commit()
    return u


def _login(client, email, password):
    resp = client.post('/api/auth/login', json={'email': email, 'password': password})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


def test_register_login_me_refresh_and_logout(client):
    # Register
    reg = client.post('/api/auth/register', json={
        'name': 'Alice Student',
        'email': 'alice@example.com',
        'password': 'StrongPassword123',
    })
    assert reg.status_code == 201
    reg_data = reg.get_json()
    assert reg_data['token']
    assert reg_data['refresh_token']
    assert reg_data['user']['email'] == 'alice@example.com'

    # /api/auth/me returns user profile
    me = client.get('/api/auth/me', headers=_auth_headers(reg_data['token']))
    assert me.status_code == 200
    me_data = me.get_json()
    assert me_data['id'] == reg_data['user']['id']
    assert me_data['role'] == 'student'

    # Refresh token issues new access token
    ref = client.post('/api/auth/refresh', headers=_auth_headers(reg_data['refresh_token']))
    assert ref.status_code == 200
    new_access = ref.get_json()['access_token']
    assert new_access

    # Access token cannot be used on /refresh
    bad_ref = client.post('/api/auth/refresh', headers=_auth_headers(new_access))
    assert bad_ref.status_code == 422

    # Logout revokes both access and refresh tokens
    out = client.post(
        '/api/auth/logout',
        headers=_auth_headers(new_access),
        json={'refresh_token': reg_data['refresh_token']},
    )
    assert out.status_code == 200

    # Revoked access token rejected on /me
    me_after = client.get('/api/auth/me', headers=_auth_headers(new_access))
    assert me_after.status_code == 401

    # Revoked refresh token rejected on /refresh
    ref_after = client.post('/api/auth/refresh', headers=_auth_headers(reg_data['refresh_token']))
    assert ref_after.status_code == 401


def test_teacher_isolation_and_rbac(app, client):
    with app.app_context():
        admin = _create_user('Admin', 'admin@test.com', 'Password123!', role='admin')
        t1 = _create_user('Teacher 1', 't1@test.com', 'Password123!', role='teacher')
        t2 = _create_user('Teacher 2', 't2@test.com', 'Password123!', role='teacher')
        s1 = _create_user('Student 1', 's1@test.com', 'Password123!', role='student', teacher_id=t1.id)
        s2 = _create_user('Student 2', 's2@test.com', 'Password123!', role='student', teacher_id=t2.id)

        plan = Plan(name='Test Plan', duration_days=30, session_type='solo')
        db.session.add(plan)
        db.session.commit()

        task = Task(plan_id=plan.id, day_number=1, type='writing', title='Essay 1', description='Write')
        db.session.add(task)
        db.session.commit()

        sub1 = Submission(student_id=s1.id, task_id=task.id, content='Student 1 essay', status='submitted')
        sub2 = Submission(student_id=s2.id, task_id=task.id, content='Student 2 essay', status='submitted')
        batch = Batch(name='Batch A', level='intermediate', max_students=10)
        session = LiveSession(
            title='Live 1',
            host_id=t1.id,
            student_id=s1.id,
            jitsi_room='room-1',
            jitsi_url='https://meet.jit.si/room-1',
        )
        db.session.add_all([sub1, sub2, batch, session])
        db.session.commit()

        s1_id, s2_id = s1.id, s2.id
        sub1_id, sub2_id = sub1.id, sub2.id
        batch_id, session_id = batch.id, session.id

    t1_token = _login(client, 't1@test.com', 'Password123!')['token']
    s1_token = _login(client, 's1@test.com', 'Password123!')['token']
    admin_token = _login(client, 'admin@test.com', 'Password123!')['token']

    # Teacher 1 can view Student 1 report, NOT Student 2 report
    assert client.get(f'/api/reports/student/{s1_id}', headers=_auth_headers(t1_token)).status_code == 200
    assert client.get(f'/api/reports/student/{s2_id}', headers=_auth_headers(t1_token)).status_code == 403

    # Teacher 1 analytics only counts their own 1 student
    ana = client.get('/api/reports/analytics', headers=_auth_headers(t1_token))
    assert ana.status_code == 200
    assert ana.get_json()['students'] == 1

    # Teacher 1 cannot grade Student 2 submission
    assert client.post(
        f'/api/feedback/{sub2_id}',
        headers=_auth_headers(t1_token),
        data={'feedback_text': 'Nice', 'band_score': '7.0'},
    ).status_code == 403
    assert client.post(
        f'/api/feedback/{sub1_id}',
        headers=_auth_headers(t1_token),
        data={'feedback_text': 'Nice', 'band_score': '7.0'},
    ).status_code == 200

    # Teacher 1 cannot mark Student 2 attendance or add Student 2 to a batch
    assert client.post(
        '/api/attendance/',
        headers=_auth_headers(t1_token),
        json={'session_id': session_id, 'student_id': s2_id, 'status': 'present'},
    ).status_code == 403
    assert client.post(
        f'/api/batches/{batch_id}/members',
        headers=_auth_headers(t1_token),
        json={'student_id': s2_id},
    ).status_code == 403

    # Student cannot access staff analytics or another student's report
    assert client.get('/api/reports/analytics', headers=_auth_headers(s1_token)).status_code == 403
    assert client.get(f'/api/reports/student/{s2_id}', headers=_auth_headers(s1_token)).status_code == 403

    # Admin can access both
    assert client.get(f'/api/reports/student/{s2_id}', headers=_auth_headers(admin_token)).status_code == 200
    assert client.get('/api/reports/analytics', headers=_auth_headers(admin_token)).get_json()['students'] == 2
