from extensions import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

from flask_login import UserMixin

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='Analyst') # Admin, Analyst, Read-Only

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    borrower_name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(20), default='Active')
    interest_rate = db.Column(db.Float) # e.g., 5.5
    spread = db.Column(db.Float) # e.g., 2.0 (basis points or percentage)
    maturity_date = db.Column(db.Date)
    next_payment_date = db.Column(db.Date)
    events = db.relationship('Event', backref='loan', lazy=True)
    covenants = db.relationship('Covenant', backref='loan', lazy=True)
    documents = db.relationship('Document', backref='loan', lazy=True)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loan.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False) # e.g., Restructuring, Repricing
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    description = db.Column(db.String(200))
    impact_value = db.Column(db.Float) # Financial impact
    status = db.Column(db.String(20), default='Pending') # Pending, Approved

class Covenant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loan.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False) # e.g., Leverage Ratio
    threshold = db.Column(db.Float, nullable=False)
    actual_value = db.Column(db.Float)
    status = db.Column(db.String(20), default='Compliant') # Compliant, Breach, Warning

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loan.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='Pending') # Pending, Received
    due_date = db.Column(db.Date)
    file_path = db.Column(db.String(200))
    version = db.Column(db.Integer, default=1)
    required_type = db.Column(db.String(50)) # e.g., Financial Statement
