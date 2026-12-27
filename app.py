from flask import Flask, request
from sqlalchemy.exc import OperationalError
from sqlalchemy import inspect, text
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flasgger import Flasgger
import os
from werkzeug.security import generate_password_hash
from config import config, ai_provider_key_status

# Import models
from models.db import db
from models.user import User
from models.plan import Plan
from models.task import Task
from models.student_plan import StudentPlan
from models.submission import Submission
from models.batch import Batch, BatchMember
from models.login_request import LoginRequest
from models.notification import Notification
from models.session import LiveSession, SessionRecording
from models.quiz import Quiz, QuizQuestion, QuizAttempt
from models.resource import Resource
from models.token_blocklist import TokenBlocklist
from utils.schema import ensure_user_schema_columns, ensure_columns

def create_app(config_name=None):
    """Application factory."""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    if config_name in ('development', 'testing'):
        provider_status = ai_provider_key_status()
        app.logger.info(
            "AI provider key presence (values hidden): OpenRouter=%s, Groq=%s, Gemini=%s",
            provider_status['openrouter'],
            provider_status['groq'],
            provider_status['gemini'],
        )
    # Ensure JWT secret is available in development/testing for a smoother DX.
    # In production, require explicit env var to avoid leaking secrets.
    if not app.config.get('JWT_SECRET_KEY'):
        if config_name in ('development', 'testing'):
            app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY') or 'dev-jwt-secret-key-for-local-testing-only-32b'
            # Flask sessions also rely on SECRET_KEY in some extensions
            app.config.setdefault('SECRET_KEY', app.config['JWT_SECRET_KEY'])
        else:
            # Leave unset in production; config.ProductionConfig.init_app should validate.
            pass
    app.url_map.strict_slashes = False  # Prevent 308 redirects that drop Authorization header

    # Run config-specific validation (e.g. ProductionConfig checks DATABASE_URL)
    config_cls = config[config_name]
    if hasattr(config_cls, 'init_app'):
        config_cls.init_app(app)
    
    # Initialize extensions
    db.init_app(app)
    # Initialize Socket.IO (extensions.socketio) so other modules can emit.
    # Browser origins must be explicit in production; wildcard CORS would
    # allow any site to make credentialed requests to the API.
    allowed_origins = app.config.get('CORS_ALLOWED_ORIGINS') or (
        ['http://localhost:5173', 'http://127.0.0.1:5173']
        if config_name in ('development', 'testing')
        else []
    )
    from extensions import socketio
    socketio.init_app(app, cors_allowed_origins=allowed_origins)
    jwt = JWTManager(app)

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload.get('jti')
        return TokenBlocklist.is_revoked(jti)

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return {'error': 'Token has been revoked'}, 401
    CORS(app,
         resources={r"/api/.*": {"origins": allowed_origins}},
            supports_credentials=True,
         allow_headers=["Content-Type", "Authorization"],
         methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
         expose_headers=["Authorization"]
    )
    # Rate limiter
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    limiter = Limiter(key_func=get_remote_address, app=app, default_limits=["200 per day", "50 per hour"])
    
    # Initialize Swagger UI with proper config
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": 'apispec',
                "route": '/apispec.json',
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/apidocs/",
        "title": "IELTS API",
        "version": "1.0.0",
        "description": "IELTS Training Platform API",
        "termsOfService": "",
        "contact": {
            "email": "support@ielts.com"
        }
    }
    
    # Only enable the interactive Swagger UI in development to avoid the frontend
    # attempting to fetch /apispec.json when the backend is not running in prod.
    if config_name == 'development' or app.config.get('ENABLE_SWAGGER', False):
        Flasgger(
            app,
            config=swagger_config,
            template={
                "definitions": {},
                "securityDefinitions": {
                    "Bearer": {
                        "type": "apiKey",
                        "name": "Authorization",
                        "in": "header",
                        "description": "JWT Authorization header using the Bearer scheme. Example: \"Authorization: Bearer {token}\""
                    }
                }
            }
        )

    @app.before_request
    def normalize_authorization_header():
        """Allow raw JWT token in Authorization header (Swagger convenience)."""
        auth = request.headers.get('Authorization', '').strip()
        if auth and not auth.lower().startswith('bearer '):
            request.environ['HTTP_AUTHORIZATION'] = f'Bearer {auth}'

    uploads_dir = os.path.join(os.path.dirname(__file__), 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)

    from flask import send_from_directory

    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        return send_from_directory(uploads_dir, filename)
    
    # Health check endpoints
    @app.route('/', methods=['GET'])
    def root_health():
        """Root health check for platform health checks"""
        return {'status': 'ok', 'service': 'ielts-api'}, 200
    
    # Import and register blueprints (moved here so limiter is available)
    from routes.auth import auth_bp
    from routes.tasks import tasks_bp
    from routes.submissions import submissions_bp
    from routes.feedback import feedback_bp
    from routes.plans import plans_bp
    from routes.users import users_bp
    from routes.batches import batches_bp
    from routes.students import students_bp
    from routes.sessions import sessions_bp
    from routes.quizzes import quizzes_bp, resources_bp
    from routes.ai import ai_bp
    from routes.leaderboard import leaderboard_bp
    from routes.notifications import notifs_bp
    from routes.announcements import announcements_bp
    from routes.vocabulary import vocabulary_bp
    from routes.speaking import speaking_bp
    from routes.attendance import attendance_bp
    from routes.mistakes import mistakes_bp
    from routes.bookings import bookings_bp
    from routes.listening import listening_bp
    from routes.reading import reading_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(submissions_bp, url_prefix='/api/submissions')
    app.register_blueprint(feedback_bp, url_prefix='/api/feedback')
    app.register_blueprint(plans_bp, url_prefix='/api/plans')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(batches_bp, url_prefix='/api/batches')
    app.register_blueprint(students_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(quizzes_bp)
    app.register_blueprint(resources_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(notifs_bp)
    app.register_blueprint(announcements_bp)
    app.register_blueprint(vocabulary_bp)
    app.register_blueprint(speaking_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(mistakes_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(listening_bp)
    app.register_blueprint(reading_bp)
    from routes.reports import reports_bp
    app.register_blueprint(reports_bp)
    from routes.practice import practice_bp
    app.register_blueprint(practice_bp)
    import models.practice_attempt  # noqa: F401
    import models.mistake, models.speaking_topic, models.attendance, models.booking_slot, models.announcement  # noqa: F401

    # Apply specific rate limit to login endpoint (10 per minute)
    try:
        login_view = app.view_functions.get('auth.login')
        if login_view:
            limiter.limit("10 per minute")(login_view)
        # Apply rate limits to heavy endpoints
        bulk_view = app.view_functions.get('quizzes.create_review_quizzes_bulk')
        if bulk_view:
            limiter.limit("5 per minute")(bulk_view)
        single_view = app.view_functions.get('quizzes.create_review_quiz_for_user')
        if single_view:
            limiter.limit("20 per hour")(single_view)
        token_create = app.view_functions.get('quizzes.create_job_token')
        if token_create:
            limiter.limit("5 per day")(token_create)
    except Exception:
        pass
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health():
        """
        Health check endpoint
        ---
        tags:
          - System
        responses:
          200:
            description: Server is healthy
        """
        return {'status': 'healthy'}, 200
    
    # Create tables
    with app.app_context():
        try:
            db.create_all()
        except OperationalError as exc:
            message = str(exc.orig) if getattr(exc, 'orig', None) else str(exc)
            if 'ENOTFOUND' in message or 'tenant/user' in message:
                raise RuntimeError(
                    "Supabase connection failed. Re-copy the exact DATABASE_URL from Supabase Dashboard → Connect → Transaction pooler. "
                    "Use the pooler host, the exact `postgres.<project_ref>` username, and keep the password URL-encoded."
                ) from exc
            raise RuntimeError(
                "Database initialization failed. Check that DATABASE_URL is the exact Supabase/Postgres connection string."
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                "Database initialization failed. Check that DATABASE_URL is the exact "
                "Supabase/Postgres connection string, that special characters in the "
                "password are URL-encoded, and that the host/user pair matches the "
                "copy-pasted value from Supabase Dashboard."
            ) from exc

        try:
            ensure_columns(db, 'batches', {'level': "VARCHAR(20) DEFAULT 'intermediate'", 'max_students': 'INTEGER DEFAULT 10'})
            ensure_columns(db, 'mistakes', {'suggestion': 'VARCHAR(500)'})
        except Exception as exc:
            raise RuntimeError('Database schema update failed for batches/mistakes.') from exc

        try:
            ensure_user_schema_columns(db)
        except Exception as exc:
            raise RuntimeError(
                "Database schema migration failed during startup. Check the database permissions and connection string."
            ) from exc

        try:
            inspector = inspect(db.engine)
            student_plan_columns = {column['name'] for column in inspector.get_columns('student_plans')}
            column_sql = {
                'due_date': 'DATE',
                'reminder_days': 'INTEGER DEFAULT 3',
                'reminder_sent_at': 'TIMESTAMP',
            }
            for column_name, column_type in column_sql.items():
                if column_name not in student_plan_columns:
                    db.session.execute(text(f'ALTER TABLE student_plans ADD COLUMN {column_name} {column_type}'))
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise RuntimeError(
                'Database schema update failed for student_plans. '
                'Check database permissions and run migrate_db.py.'
            ) from exc

        # Demo accounts and generated demo content are opt-in for local work.
        # Never seed predictable credentials or mock learning data in production.
        from models.user import User

        if config_name == 'development' and app.config.get('SEED_DEMO_DATA'):
            demo_teacher_password = os.getenv('DEMO_TEACHER_PASSWORD')
            demo_student_password = os.getenv('DEMO_STUDENT_PASSWORD')
            if not demo_teacher_password or not demo_student_password:
                raise RuntimeError(
                    'SEED_DEMO_DATA=true requires DEMO_TEACHER_PASSWORD and '
                    'DEMO_STUDENT_PASSWORD.'
                )
            if not User.query.filter_by(email='teacher@ielts.com').first():
                db.session.add(User(
                    name='Ms. Kavitha',
                    email='teacher@ielts.com',
                    password=generate_password_hash(demo_teacher_password),
                    role='admin',
                    score=0,
                    streak=0,
                ))

            if not User.query.filter_by(email='student@ielts.com').first():
                db.session.add(User(
                    name='Arjun Kumar',
                    email='student@ielts.com',
                    password=generate_password_hash(demo_student_password),
                    role='student',
                    score=0,
                    streak=0,
                ))

            db.session.commit()
            from models.user import User

            seeded_student_emails = {
                'student1@gmail.com',
                'student2@gmail.com',
                'student3@gmail.com',
                'student4@gmail.com',
                'student5@gmail.com',
                'student@ielts.com',
                'priya@ielts.com',
                'ravi@ielts.com',
                'anjali@ielts.com',
                'rohan@ielts.com',
            }

            if os.getenv('REMOVE_SEEDED_DEMO_ACCOUNTS', 'true').lower() == 'true':
                demo_users = User.query.filter(User.email.in_(seeded_student_emails)).all()
                demo_ids = [user.id for user in demo_users]

                if demo_ids:
                    from models.submission import Submission
                    from models.student_plan import StudentPlan

                    session_ids = [session.id for session in LiveSession.query.filter(LiveSession.student_id.in_(demo_ids)).all()]

                    if session_ids:
                        SessionRecording.query.filter(SessionRecording.session_id.in_(session_ids)).delete(synchronize_session=False)
                        LiveSession.query.filter(LiveSession.id.in_(session_ids)).delete(synchronize_session=False)

                    Submission.query.filter(Submission.student_id.in_(demo_ids)).delete(synchronize_session=False)
                    StudentPlan.query.filter(StudentPlan.student_id.in_(demo_ids)).delete(synchronize_session=False)
                    BatchMember.query.filter(BatchMember.student_id.in_(demo_ids)).delete(synchronize_session=False)
                    User.query.filter(User.id.in_(demo_ids)).delete(synchronize_session=False)
                    db.session.commit()

            # Ensure required plans exist with requested pricing/cadence details.
            required_plans = [
                {
                    'name': 'Solo Training - 60 Days',
                    'duration_days': 60,
                    'session_type': 'solo',
                    'description': 'INR 10000 for 2 months. 1:1 mentorship. Meeting every 2 days.'
                },
                {
                    'name': 'Solo Training - 90 Days',
                    'duration_days': 90,
                    'session_type': 'solo',
                    'description': 'INR 15000 for 3 months. 1:1 mentorship. Meeting every 2 days.'
                },
                {
                    'name': 'Group Training - 60 Days',
                    'duration_days': 60,
                    'session_type': 'group',
                    'description': 'INR 6000 for 60 days. Group cohort. Attendance requested from all members every 2 days.'
                },
                {
                    'name': 'Group Training - 90 Days',
                    'duration_days': 90,
                    'session_type': 'group',
                    'description': 'INR 10000 for 90 days. Group cohort. Attendance requested from all members every 2 days.'
                },
            ]

            for rp in required_plans:
                existing = Plan.query.filter_by(name=rp['name']).first()
                if existing:
                    existing.duration_days = rp['duration_days']
                    existing.session_type = rp['session_type']
                    existing.description = rp['description']
                else:
                    db.session.add(Plan(**rp))

            db.session.commit()

            speaking_prompts = [
                "Describe a place in your city where students like to study and explain why it helps concentration.",
                "Talk about a teacher who changed the way you learn and say what made the lessons effective.",
                "Describe a skill you improved through practice and explain the routine that helped you most.",
                "Talk about a time you had to speak in public and how you prepared for it.",
                "Describe a helpful habit that improved your daily routine.",
            ]
            writing_prompts = [
                "Some people think online classes are more effective than classroom classes. Discuss both views and give your opinion.",
                "Many cities invest in public transport instead of roads. Discuss the advantages and disadvantages.",
                "Some students prefer to study alone while others prefer group study. Discuss both views and give your opinion.",
                "Public libraries should receive more funding than sports stadiums. Discuss both views and give your opinion.",
                "The best way to learn a language is to live in a country where it is spoken. Discuss both views and give your opinion.",
            ]
            reading_prompts = [
                "Read a passage about renewable energy adoption and answer questions on inference, detail, and main ideas.",
                "Read a passage about study habits and identify the statements that are true, false, or not given.",
                "Read a passage about urban farming and complete matching headings and summary completion tasks.",
                "Read a passage about public health campaigns and choose the best title for each section.",
                "Read a passage about digital learning tools and locate the evidence for each claim.",
            ]
            listening_prompts = [
                "Listen to a campus conversation about accommodation and complete form completion questions.",
                "Listen to a lecture on climate change and answer multiple-choice questions about causes and effects.",
                "Listen to an interview about career planning and identify the speaker's main opinion.",
                "Listen to a museum tour guide and fill in the missing notes for opening times and ticket rules.",
                "Listen to a student announcement and match the key instructions to the correct action.",
            ]

            def build_task_specs(day_number):
                level = 'beginner' if day_number < 15 else 'intermediate' if day_number < 45 else 'advanced'
                return [
                    {
                        'type': 'speaking',
                        'title': f'Day {day_number} Speaking Lab',
                        'description': f"{speaking_prompts[(day_number - 1) % len(speaking_prompts)]} Speak for 60 to 90 seconds and record your answer.",
                        'duration': '15 min',
                        'difficulty': level,
                    },
                    {
                        'type': 'writing',
                        'title': f'Day {day_number} Writing Challenge',
                        'description': f"{writing_prompts[(day_number - 1) % len(writing_prompts)]} Write 250 words with a clear introduction, body, and conclusion.",
                        'duration': '30 min',
                        'difficulty': level,
                    },
                    {
                        'type': 'reading',
                        'title': f'Day {day_number} Reading Sprint',
                        'description': reading_prompts[(day_number - 1) % len(reading_prompts)],
                        'duration': '25 min',
                        'difficulty': level,
                    },
                    {
                        'type': 'listening',
                        'title': f'Day {day_number} Listening Drill',
                        'description': listening_prompts[(day_number - 1) % len(listening_prompts)],
                        'duration': '20 min',
                        'difficulty': level,
                    },
                ]

            for plan in Plan.query.all():
                for day_number in range(1, plan.duration_days + 1):
                    for task_spec in build_task_specs(day_number):
                        existing_task = Task.query.filter_by(
                            plan_id=plan.id,
                            day_number=day_number,
                            type=task_spec['type'],
                        ).first()

                        if existing_task:
                            existing_task.title = task_spec['title']
                            existing_task.description = task_spec['description']
                            existing_task.duration = task_spec['duration']
                            existing_task.difficulty = task_spec['difficulty']
                        else:
                            db.session.add(Task(
                                plan_id=plan.id,
                                day_number=day_number,
                                type=task_spec['type'],
                                title=task_spec['title'],
                                description=task_spec['description'],
                                duration=task_spec['duration'],
                                difficulty=task_spec['difficulty'],
                            ))

            db.session.commit()
    
    return app

if __name__ == '__main__':
    app = create_app()
    debug = os.getenv('FLASK_DEBUG', '0').lower() in {'1', 'true', 'yes'}
    port = int(os.getenv('PORT', 5000))
    app.run(debug=debug, use_reloader=debug, host='0.0.0.0', port=port)
