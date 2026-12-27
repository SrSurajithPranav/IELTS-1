from datetime import datetime, timedelta
import hmac
import secrets
import os
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from werkzeug.security import generate_password_hash, check_password_hash
from models.db import db
from models.user import User
from models.login_request import LoginRequest
from models.token_blocklist import TokenBlocklist
from utils.emailer import send_email

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          properties:
            name:
              type: string
              example: "John Doe"
            email:
              type: string
              example: "john@example.com"
            password:
              type: string
              example: "password123"
    responses:
      201:
        description: User registered successfully
      409:
        description: Email already registered
    """
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    if not name or not email or not password:
      return jsonify({'error': 'name, email and password are required'}), 400
    if len(password) < 8:
        return jsonify({'error': 'password must be at least 8 characters'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409
    user = User(
        name=name,
        email=email,
        password=generate_password_hash(password),
        role='student'
    )
    db.session.add(user)
    db.session.commit()
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    return jsonify({
      'token': access_token,
      'access_token': access_token,
      'refresh_token': refresh_token,
      'user': user.to_dict(),
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login user and get JWT tokenssss
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        required: true
        schema:
          properties:
            email:
              type: string
              example: "admin@ielts.com"
            password:
              type: string
              example: "Use-a-strong-password"
    responses:
      200:
        description: Login successful
      401:
        description: Invalid credentials
    """
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    if not email or not password:
      return jsonify({'error': 'email and password are required'}), 400
    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password, password):
        return jsonify({'error': 'Invalid credentials'}), 401

    # Optional approval gate for student logins.
    if current_app.config.get('REQUIRE_LOGIN_APPROVAL', True) and user.role == 'student':
      now = datetime.utcnow()
      approved_request = LoginRequest.query.filter(
        LoginRequest.email == user.email,
        LoginRequest.approved.is_(True),
        LoginRequest.used.is_(False),
        LoginRequest.expires_at > now,
      ).order_by(LoginRequest.created_at.desc()).first()

      if not approved_request:
        admin_email = current_app.config.get('ADMIN_APPROVER_EMAIL')
        if not admin_email:
          return jsonify({
            'error': 'Student login approval is enabled but ADMIN_APPROVER_EMAIL is not configured.',
          }), 503

        # Reuse active pending request when available to avoid spamming.
        pending = LoginRequest.query.filter(
          LoginRequest.email == user.email,
          LoginRequest.approved.is_(False),
          LoginRequest.expires_at > now,
        ).order_by(LoginRequest.created_at.desc()).first()

        if not pending:
          pending = LoginRequest(
            email=user.email,
            token=secrets.token_urlsafe(32),
            expires_at=now + timedelta(minutes=20),
          )
          db.session.add(pending)
          db.session.commit()

        backend_base = current_app.config.get('BACKEND_BASE_URL') or request.host_url.rstrip('/')
        approve_url = f"{backend_base.rstrip('/')}/api/auth/approve/{pending.token}"
        subject = f"Approve student login: {user.email}"
        body = (
          "A student requested login access.\n\n"
          f"Student: {user.name} ({user.email})\n"
          f"Requested at: {now.isoformat()} UTC\n\n"
          "Approve this login by opening:\n"
          f"{approve_url}\n\n"
          "This approval expires in 20 minutes."
        )
        send_email(subject, body, admin_email, current_app.config)
        return jsonify({
          'error': 'Login requires admin approval. Approval link sent to admin email.',
          'needs_approval': True,
        }), 403

      approved_request.used = True
      db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    return jsonify({
      'token': access_token,
      'access_token': access_token,
      'refresh_token': refresh_token,
      'user': user.to_dict(),
    }), 200


def _revoke_jti(jti, token_type='access', user_id=None, exp_timestamp=None):
    if not jti or TokenBlocklist.is_revoked(jti):
        return
    expires_at = datetime.utcfromtimestamp(exp_timestamp) if exp_timestamp else None
    db.session.add(TokenBlocklist(
        jti=jti,
        token_type=token_type,
        user_id=user_id,
        expires_at=expires_at,
    ))


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    uid = get_jwt_identity()
    try:
        user = User.query.get(int(uid))
    except (TypeError, ValueError):
        user = None
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401
    access_token = create_access_token(identity=str(user.id))
    return jsonify({'token': access_token, 'access_token': access_token}), 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required(verify_type=False)
def logout():
    """Revoke the current JWT and an optional refresh_token supplied in the request body."""
    jwt_payload = get_jwt()
    uid = None
    try:
        uid = int(get_jwt_identity())
    except (TypeError, ValueError):
        pass
    _revoke_jti(
        jwt_payload.get('jti'),
        token_type=jwt_payload.get('type', 'access'),
        user_id=uid,
        exp_timestamp=jwt_payload.get('exp'),
    )
    data = request.get_json(silent=True) or {}
    raw_refresh = (data.get('refresh_token') or '').strip()
    if raw_refresh:
        try:
            decoded = decode_token(raw_refresh)
            if str(decoded.get('sub')) == str(uid):
                _revoke_jti(
                    decoded.get('jti'),
                    token_type=decoded.get('type', 'refresh'),
                    user_id=uid,
                    exp_timestamp=decoded.get('exp'),
                )
        except Exception:
            pass
    db.session.commit()
    return jsonify({'message': 'Logged out successfully'}), 200


@auth_bp.route('/approve/<token>', methods=['GET'])
def approve_login(token):
    """Approve a pending student login request via magic link."""
    now = datetime.utcnow()
    req = LoginRequest.query.filter_by(token=token).first()
    if not req:
        return jsonify({'error': 'Invalid approval link'}), 404
    if req.expires_at <= now:
        return jsonify({'error': 'Approval link expired'}), 410
    req.approved = True
    db.session.commit()
    return jsonify({'message': f'Login approved for {req.email}. Student can now sign in.'}), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    """
    Get current user profile
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: User profile
      401:
        description: Unauthorized
    """
    user = User.query.get(int(get_jwt_identity()))
    if not user:
        return jsonify({'error': 'Unauthorized'}), 401
    return jsonify(user.to_dict())


# Temporary setup endpoint: promote a user to admin using a one-time token
# Usage (after setting ADMIN_SETUP_TOKEN in env):
# POST /api/auth/setup/promote with JSON {"email": "admin@test.com"}
# Header: X-Setup-Token: <token>
@auth_bp.route('/setup/promote', methods=['POST'])
def setup_promote():
    token = request.headers.get('X-Setup-Token') or request.args.get('token')
    expected = os.getenv('ADMIN_SETUP_TOKEN')
    if not expected:
        return jsonify({'error': 'Setup token not configured on server'}), 503
    if not token or not hmac.compare_digest(str(token), str(expected)):
        return jsonify({'error': 'Invalid setup token'}), 401

    data = request.get_json() or {}
    email = data.get('email')
    if not email:
        return jsonify({'error': 'email is required'}), 400

    user = User.query.filter_by(email=email.strip().lower()).first()
    if not user:
        return jsonify({'error': 'user not found'}), 404

    user.role = 'admin'
    db.session.commit()
    return jsonify({'message': f'{user.email} promoted to admin'}), 200
