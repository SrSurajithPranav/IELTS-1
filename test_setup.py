"""Smoke tests for backend imports, schema initialization, and core routes.

Run under pytest, or directly with ``python test_setup.py``.
"""
import sys


def test_imports():
    from flask import Flask
    from flask_cors import CORS
    from flask_jwt_extended import JWTManager
    from flask_sqlalchemy import SQLAlchemy
    import cloudinary

    assert Flask is not None
    assert CORS is not None
    assert JWTManager is not None
    assert SQLAlchemy is not None
    assert cloudinary is not None


def test_models():
    from models.db import db
    from models.user import User
    from models.plan import Plan
    from models.task import Task
    from models.student_plan import StudentPlan
    from models.submission import Submission
    from models.batch import Batch, BatchMember

    assert db is not None
    assert User.__tablename__ == 'users'
    assert Plan.__tablename__ == 'plans'
    assert Task.__tablename__ == 'tasks'
    assert StudentPlan.__tablename__ == 'student_plans'
    assert Submission.__tablename__ == 'submissions'
    assert Batch.__tablename__ == 'batches'
    assert BatchMember.__tablename__ == 'batch_members'


def test_app_creation():
    from app import create_app

    app = create_app('testing')
    assert app.config['TESTING'] is True
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'


def test_database():
    from sqlalchemy import inspect
    from app import create_app
    from models.db import db

    app = create_app('testing')
    with app.app_context():
        db.create_all()
        tables = set(inspect(db.engine).get_table_names())
        assert {'users', 'plans', 'tasks', 'submissions', 'token_blocklist'} <= tables


def test_auth_routes():
    from app import create_app

    app = create_app('testing')
    routes = {rule.rule for rule in app.url_map.iter_rules()}
    assert {'/api/auth/register', '/api/auth/login', '/api/auth/me'} <= routes


if __name__ == '__main__':
    tests = [
        ('Imports', test_imports),
        ('Models', test_models),
        ('App Creation', test_app_creation),
        ('Database', test_database),
        ('Routes', test_auth_routes),
    ]
    results = []
    for name, test in tests:
        try:
            test()
            print(f'PASS: {name}')
            results.append(True)
        except Exception as exc:
            print(f'FAIL: {name}: {exc}')
            results.append(False)
    passed = sum(results)
    print(f'\nTotal: {passed}/{len(tests)} tests passed')
    sys.exit(0 if passed == len(tests) else 1)
