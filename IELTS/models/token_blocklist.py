from datetime import datetime
from models.db import db


class TokenBlocklist(db.Model):
    __tablename__ = 'token_blocklist'

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), nullable=False, unique=True, index=True)
    token_type = db.Column(db.String(16), nullable=False, default='access')
    user_id = db.Column(db.Integer, nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)

    @classmethod
    def is_revoked(cls, jti: str) -> bool:
        if not jti:
            return True
        return db.session.query(cls.id).filter_by(jti=jti).first() is not None
