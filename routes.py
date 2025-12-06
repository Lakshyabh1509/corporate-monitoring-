from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash, Response
from models import Loan, Event, Covenant, Document, db
from cim import CovenantInterrogationModule


main_bp = Blueprint('main', __name__)

from functools import wraps
from flask import session, send_file
from supabase_client import supabase
import csv
import io
from datetime import datetime, timedelta
import random

# ===== AUTH DECORATOR =====
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session and not session.get('is_demo'):
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

# ===== DEMO DATA SEEDING =====
def seed_demo_data():
    """Seed demo data for demo mode users"""
    from models import Loan, Covenant, Event, Document
    
    # Check if demo data already exists
    if Loan.query.first():
        return
    
    # Create sample loans
    demo_loans = [
        Loan(borrower_name="Acme Corporation", amount=15000000, currency="USD", status="Active", 
             interest_rate=5.5, spread=2.0, maturity_date=datetime.now().date() + timedelta(days=365)),
        Loan(borrower_name="Global Tech Industries", amount=25000000, currency="USD", status="Active",
             interest_rate=4.75, spread=1.75, maturity_date=datetime.now().date() + timedelta(days=730)),
        Loan(borrower_name="Prime Manufacturing Ltd", amount=8500000, currency="EUR", status="Watchlist",
             interest_rate=6.25, spread=2.5, maturity_date=datetime.now().date() + timedelta(days=545)),
        Loan(borrower_name="Atlas Financial Group", amount=50000000, currency="USD", status="Active",
             interest_rate=4.25, spread=1.5, maturity_date=datetime.now().date() + timedelta(days=1095)),
        Loan(borrower_name="Sterling Investments", amount=12000000, currency="GBP", status="Active",
             interest_rate=5.0, spread=2.25, maturity_date=datetime.now().date() + timedelta(days=455)),
    ]
    
    for loan in demo_loans:
        db.session.add(loan)
    db.session.commit()
    
    # Add covenants for each loan
    covenant_types = ['Leverage Ratio', 'Interest Coverage Ratio', 'Debt-to-EBITDA', 'DSCR']
    for loan in demo_loans:
        for cov_type in random.sample(covenant_types, 2):
            threshold = round(random.uniform(2.0, 4.0), 2)
            actual = threshold * random.uniform(0.7, 1.1)
            status = 'Compliant' if actual <= threshold else ('Warning' if actual <= threshold * 1.1 else 'Breach')
            cov = Covenant(loan_id=loan.id, type=cov_type, threshold=threshold, 
                          actual_value=round(actual, 2), status=status)
            db.session.add(cov)
    
    # Add events
    event_types = ['Restructuring', 'Repricing', 'Amendment', 'Waiver', 'Credit Rating Change']
    for loan in demo_loans:
        for _ in range(random.randint(1, 3)):
            evt = Event(
                loan_id=loan.id,
                type=random.choice(event_types),
                date=datetime.now().date() - timedelta(days=random.randint(1, 90)),
                description=f"{random.choice(event_types)} event for {loan.borrower_name}",
                impact_value=round(random.uniform(-50000, 50000), 2),
                status='Approved'
            )
            db.session.add(evt)
    
    # Add documents
    doc_types = ['Financial Statement', 'Compliance Certificate', 'Audit Report']
    for loan in demo_loans:
        doc = Document(
            loan_id=loan.id,
            name=f"Q4 {datetime.now().year} {random.choice(doc_types)}",
            status=random.choice(['Received', 'Pending']),
            due_date=datetime.now().date() + timedelta(days=random.randint(-10, 30)),
            required_type=random.choice(doc_types)
        )
        db.session.add(doc)
    
    db.session.commit()

def clear_demo_data():
    """Clear all demo data from the database"""
    from models import Loan, Covenant, Event, Document
    Document.query.delete()
    Covenant.query.delete()
    Event.query.delete()
    Loan.query.delete()
    db.session.commit()

# ===== AUTH ROUTES =====
@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        try:
            if not supabase:
                flash("Supabase not configured. Please check .env")
                return render_template('login.html')

            response = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            session['user'] = response.user.email
            session['user_id'] = response.user.id
            session['access_token'] = response.session.access_token
            session['is_demo'] = False
            
            return redirect(url_for('main.index'))
        except Exception as e:
            flash(f"Login failed: {str(e)}")
            
    return render_template('login.html')

@main_bp.route('/demo-login')
def demo_login():
    """Demo login with pre-seeded sample data"""
    session['user'] = 'demo@c-amp.io'
    session['user_id'] = 'demo-user'
    session['is_demo'] = True
    
    # Seed demo data
    seed_demo_data()
    
    flash("Welcome to C-AMP Demo! Explore the platform with sample data.")
    return redirect(url_for('main.index'))

@main_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        try:
            if not supabase:
                flash("Supabase not configured.")
                return render_template('signup.html')

            response = supabase.auth.sign_up({
                "email": email,
                "password": password
            })
            
            if response.user:
                flash("✉️ Verification email sent! Please check your inbox and verify your email before logging in.")
                return redirect(url_for('main.login'))
        except Exception as e:
            flash(f"Signup failed: {str(e)}")
            
    return render_template('signup.html')

@main_bp.route('/logout')
def logout():
    is_demo = session.get('is_demo', False)
    session.clear()
    
    # Clear demo data if was in demo mode
    if is_demo:
        clear_demo_data()
    
    if supabase:
        supabase.auth.sign_out()
    return redirect(url_for('main.login'))


# ===== PAGE ROUTES =====
@main_bp.route('/')
@login_required
def index():
    return render_template('index.html')

@main_bp.route('/loans')
@login_required
def loans_page():
    return render_template('loans.html')

@main_bp.route('/loans/<int:loan_id>')
@login_required
def loan_detail(loan_id):
    return render_template('loan_detail.html', loan_id=loan_id)

@main_bp.route('/events')
@login_required
def events_page():
    return render_template('events.html')

@main_bp.route('/events/<int:event_id>')
@login_required
def event_detail(event_id):
    return render_template('event_detail.html', event_id=event_id)

@main_bp.route('/data-ingestion')
@login_required
def data_ingestion_page():
    return render_template('data_ingestion.html')

@main_bp.route('/compliance')
@login_required
def compliance_page():
    return render_template('compliance.html')

@main_bp.route('/documentation')
@login_required
def documentation_page():
    return render_template('documentation.html')

@main_bp.route('/api/data/entries', methods=['GET'])
def get_data_entries():
    if not supabase:
        return jsonify([])
    
    try:
        # Get current user ID from session
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        response = supabase.table('data_entries').select("*").eq('user_id', user_id).execute()
        return jsonify(response.data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/data/synthetic', methods=['POST'])
def add_synthetic_data():
    if not supabase:
        return jsonify({'error': 'Supabase not configured'}), 500
    
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        synthetic_data = [
            {"user_id": user_id, "title": "Q4 2024 Revenue", "category": "Financial", "data_value": 2450000, "is_synthetic": True, "description": "Projected revenue for Q4"},
            {"user_id": user_id, "title": "Employee Headcount", "category": "HR", "data_value": 127, "is_synthetic": True, "description": "Current full-time employees"},
            {"user_id": user_id, "title": "Marketing ROI", "category": "Marketing", "data_value": 3.2, "is_synthetic": True, "description": "Return on ad spend"},
            {"user_id": user_id, "title": "Server Uptime", "category": "Operational", "data_value": 99.8, "is_synthetic": True, "description": "Uptime percentage"},
            {"user_id": user_id, "title": "Customer Satisfaction", "category": "Analytics", "data_value": 82, "is_synthetic": True, "description": "NPS Score"}
        ]
        
        supabase.table('data_entries').insert(synthetic_data).execute()
        return jsonify({'message': 'Synthetic data added', 'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/data/synthetic', methods=['DELETE'])
def remove_synthetic_data():
    if not supabase:
        return jsonify({'error': 'Supabase not configured'}), 500
    
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        supabase.table('data_entries').delete().eq('user_id', user_id).eq('is_synthetic', True).execute()
        return jsonify({'message': 'Synthetic data removed', 'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ===== API ROUTES =====
@main_bp.route('/api/dashboard')
def get_dashboard_data():
    # Get loan and covenant stats directly from SQLite
    total_loans = Loan.query.count()
    
    # Get covenant compliance stats
    compliant = Covenant.query.filter_by(status='Compliant').count()
    warning = Covenant.query.filter_by(status='Warning').count()
    breach = Covenant.query.filter_by(status='Breach').count()
    
    compliance_stats = {
        'total': total_loans,
        'compliant': compliant,
        'warning': warning,
        'breach': breach
    }
    
    # Get recent events
    recent_events = Event.query.order_by(Event.date.desc()).limit(10).all()
    events_data = [{
        'id': e.id,
        'date': e.date.strftime('%Y-%m-%d') if e.date else 'N/A',
        'description': e.description,
        'type': e.type,
        'loan_borrower': e.loan.borrower_name if e.loan else 'Unknown'
    } for e in recent_events]

    # Get data entry stats (for Supabase users only, demo uses SQLite loans)
    stats = {
        'total_entries': total_loans,
        'synthetic_count': 0,
        'real_count': total_loans
    }
    
    # If regular user with Supabase, get their data entries
    if supabase and 'user_id' in session and not session.get('is_demo'):
        try:
            user_id = session['user_id']
            response = supabase.table('data_entries').select("*").eq('user_id', user_id).execute()
            data = response.data
            stats['total_entries'] = len(data)
            stats['synthetic_count'] = len([d for d in data if d.get('is_synthetic')])
            stats['real_count'] = stats['total_entries'] - stats['synthetic_count']
        except:
            pass

    return jsonify({
        'compliance': compliance_stats,
        'events': events_data,
        'stats': stats
    })

@main_bp.route('/api/loans', methods=['GET'])
def get_loans():
    loans = Loan.query.all()
    return jsonify([{
        'id': l.id,
        'borrower': l.borrower_name,
        'amount': l.amount,
        'currency': l.currency,
        'status': l.status,
        'maturity': l.maturity_date.strftime('%Y-%m-%d') if l.maturity_date else 'N/A'
    } for l in loans])

@main_bp.route('/api/loans/<int:loan_id>')
def get_loan_details(loan_id):
    loan = Loan.query.get_or_404(loan_id)
    
    return jsonify({
        'id': loan.id,
        'borrower': loan.borrower_name,
        'amount': loan.amount,
        'currency': loan.currency,
        'status': loan.status,
        'interest_rate': loan.interest_rate,
        'spread': loan.spread,
        'maturity_date': loan.maturity_date.strftime('%Y-%m-%d') if loan.maturity_date else 'N/A',
        'covenants': [{
            'type': c.type,
            'threshold': c.threshold,
            'actual': c.actual_value,
            'status': c.status
        } for c in loan.covenants],
        'events': [{
            'id': e.id,
            'date': e.date.strftime('%Y-%m-%d') if e.date else 'N/A',
            'type': e.type,
            'description': e.description,
            'status': e.status
        } for e in loan.events],
        'documents': [{
            'name': d.name,
            'type': d.required_type,
            'status': d.status,
            'due_date': d.due_date.strftime('%Y-%m-%d') if d.due_date else 'N/A'
        } for d in loan.documents]
    })

@main_bp.route('/api/events')
def get_events():
    events = Event.query.order_by(Event.date.desc()).all()
    return jsonify([{
        'id': e.id,
        'date': e.date.strftime('%Y-%m-%d') if e.date else 'N/A',
        'type': e.type,
        'description': e.description,
        'status': e.status,
        'loan_borrower': e.loan.borrower_name if e.loan else 'Unknown',
        'impact': e.impact_value
    } for e in events])

@main_bp.route('/api/events/<int:event_id>')
def get_event_detail(event_id):
    e = Event.query.get_or_404(event_id)
    return jsonify({
        'id': e.id,
        'date': e.date.strftime('%Y-%m-%d') if e.date else 'N/A',
        'type': e.type,
        'description': e.description,
        'status': e.status,
        'loan_borrower': e.loan.borrower_name if e.loan else 'Unknown',
        'loan_currency': e.loan.currency if e.loan else '',
        'impact': e.impact_value
    })

@main_bp.route('/api/compliance/pending')
def get_pending_docs():
    docs = Document.query.filter(Document.status.in_(['Pending', 'Overdue'])).all()
    return jsonify([{
        'id': d.id,
        'name': d.name,
        'loan_borrower': d.loan.borrower_name if d.loan else 'Unknown',
        'due_date': d.due_date.strftime('%Y-%m-%d') if d.due_date else 'N/A',
        'status': d.status
    } for d in docs])

@main_bp.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload with proper CSV parsing"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    filename = file.filename.lower()
    
    try:
        if filename.endswith('.csv'):
            # Read CSV content
            content = file.stream.read().decode("UTF8")
            
            # Handle Excel's sep=, directive
            if content.startswith('sep=,'):
                content = content.replace('sep=,\n', '', 1).replace('sep=,\r\n', '', 1)
            
            stream = io.StringIO(content, newline=None)
            reader = csv.DictReader(stream)
            rows = list(reader)
            
            if not rows:
                return jsonify({'error': 'CSV file is empty'}), 400
            
            headers = list(rows[0].keys())
            headers_lower = [h.lower().replace(' ', '_') for h in headers]
            
            # Detect entity type based on headers
            if 'borrower_name' in headers_lower or 'borrower' in headers_lower:
                # Loan data
                count = 0
                for row in rows:
                    loan = Loan(
                        borrower_name=row.get('borrower_name') or row.get('Borrower Name') or row.get('borrower'),
                        amount=float(row.get('amount') or row.get('Amount') or 0),
                        currency=row.get('currency') or row.get('Currency') or 'USD',
                        status=row.get('status') or row.get('Status') or 'Active',
                        interest_rate=float(row.get('interest_rate') or row.get('Interest Rate') or 0),
                        spread=float(row.get('spread') or row.get('Spread') or 0),
                        maturity_date=datetime.strptime(row.get('maturity_date') or row.get('Maturity Date') or datetime.now().strftime('%Y-%m-%d'), '%Y-%m-%d').date() if row.get('maturity_date') or row.get('Maturity Date') else None
                    )
                    db.session.add(loan)
                    count += 1
                db.session.commit()
                return jsonify({'message': f'Successfully imported {count} loans', 'status': 'success', 'count': count})
                
            elif 'event_type' in headers_lower or 'type' in headers_lower:
                # Event data
                count = 0
                for row in rows:
                    loan_id = int(row.get('loan_id') or row.get('Loan ID') or 1)
                    evt = Event(
                        loan_id=loan_id,
                        type=row.get('event_type') or row.get('type') or row.get('Type') or 'Amendment',
                        date=datetime.strptime(row.get('date') or row.get('Date') or datetime.now().strftime('%Y-%m-%d'), '%Y-%m-%d').date(),
                        description=row.get('description') or row.get('Description') or '',
                        impact_value=float(row.get('impact_value') or row.get('Impact Value') or row.get('impact') or 0),
                        status=row.get('status') or row.get('Status') or 'Pending'
                    )
                    db.session.add(evt)
                    count += 1
                db.session.commit()
                return jsonify({'message': f'Successfully imported {count} events', 'status': 'success', 'count': count})
            
            else:
                return jsonify({'error': 'Could not detect data type from CSV headers. Please use our sample CSV templates.'}), 400
                
        else:
            return jsonify({'error': 'Only CSV files are supported'}), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Import failed: {str(e)}'}), 500

# ===== CRUD ENDPOINTS =====
@main_bp.route('/api/loans', methods=['POST'])
def create_loan():
    """Create a new loan"""
    data = request.json
    try:
        loan = Loan(
            borrower_name=data.get('borrower_name'),
            amount=float(data.get('amount', 0)),
            currency=data.get('currency', 'USD'),
            status=data.get('status', 'Active'),
            interest_rate=float(data.get('interest_rate', 0)),
            spread=float(data.get('spread', 0)),
            maturity_date=datetime.strptime(data.get('maturity_date'), '%Y-%m-%d').date() if data.get('maturity_date') else None
        )
        db.session.add(loan)
        db.session.commit()
        return jsonify({'message': 'Loan created successfully', 'id': loan.id, 'status': 'success'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/events', methods=['POST'])
def create_event():
    """Create a new event"""
    data = request.json
    try:
        evt = Event(
            loan_id=int(data.get('loan_id')),
            type=data.get('type', 'Amendment'),
            date=datetime.strptime(data.get('date'), '%Y-%m-%d').date() if data.get('date') else datetime.now().date(),
            description=data.get('description', ''),
            impact_value=float(data.get('impact_value', 0)),
            status=data.get('status', 'Pending')
        )
        db.session.add(evt)
        db.session.commit()
        return jsonify({'message': 'Event created successfully', 'id': evt.id, 'status': 'success'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/covenants', methods=['POST'])
def create_covenant():
    """Create a new covenant"""
    data = request.json
    try:
        cov = Covenant(
            loan_id=int(data.get('loan_id')),
            type=data.get('type', 'Leverage Ratio'),
            threshold=float(data.get('threshold', 0)),
            actual_value=float(data.get('actual_value', 0)),
            status=data.get('status', 'Compliant')
        )
        db.session.add(cov)
        db.session.commit()
        return jsonify({'message': 'Covenant created successfully', 'id': cov.id, 'status': 'success'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/documents', methods=['POST'])
def create_document():
    """Create a new document"""
    data = request.json
    try:
        doc = Document(
            loan_id=int(data.get('loan_id')),
            name=data.get('name', 'Document'),
            status=data.get('status', 'Pending'),
            due_date=datetime.strptime(data.get('due_date'), '%Y-%m-%d').date() if data.get('due_date') else None,
            required_type=data.get('required_type', 'Financial Statement')
        )
        db.session.add(doc)
        db.session.commit()
        return jsonify({'message': 'Document created successfully', 'id': doc.id, 'status': 'success'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/sample-csv/<entity>')
def download_sample_csv(entity):
    """Download sample CSV template"""
    samples = {
        'loans': {
            'headers': ['borrower_name', 'amount', 'currency', 'status', 'interest_rate', 'spread', 'maturity_date'],
            'data': [
                ['Acme Corporation', '15000000', 'USD', 'Active', '5.5', '2.0', '2025-12-31'],
                ['Global Tech Ltd', '25000000', 'USD', 'Active', '4.75', '1.75', '2026-06-30']
            ]
        },
        'events': {
            'headers': ['loan_id', 'type', 'date', 'description', 'impact_value', 'status'],
            'data': [
                ['1', 'Restructuring', '2024-11-15', 'Q4 restructuring agreement', '50000', 'Approved'],
                ['1', 'Amendment', '2024-12-01', 'Rate adjustment', '0', 'Pending']
            ]
        },
        'covenants': {
            'headers': ['loan_id', 'type', 'threshold', 'actual_value', 'status'],
            'data': [
                ['1', 'Leverage Ratio', '3.5', '2.8', 'Compliant'],
                ['1', 'Interest Coverage Ratio', '2.0', '2.5', 'Compliant']
            ]
        },
        'documents': {
            'headers': ['loan_id', 'name', 'required_type', 'due_date', 'status'],
            'data': [
                ['1', 'Q4 2024 Financial Statement', 'Financial Statement', '2025-01-31', 'Pending'],
                ['1', 'Annual Audit Report', 'Audit Report', '2025-03-15', 'Pending']
            ]
        }
    }
    
    if entity not in samples:
        return jsonify({'error': 'Invalid entity type'}), 400
    
    sample = samples[entity]
    output = io.StringIO()
    
    # Add sep=, for Excel to force comma delimiter
    output.write('sep=,\n')
    
    writer = csv.writer(output)
    writer.writerow(sample['headers'])
    writer.writerows(sample['data'])
    
    # Add BOM for Excel compatibility
    csv_content = '\ufeff' + output.getvalue()
    
    # Create response with proper headers
    response = Response(
        csv_content,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=sample_{entity}.csv',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    )
    return response

@main_bp.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    import os
    from openai import OpenAI
    
    data = request.json
    user_message = data.get('message', '')
    
    try:
        client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
        
        # Create a context-aware prompt
        system_prompt = """You are an AI assistant for the C-AMP Corporate Actions Monitoring Platform. 
        You help users with:
        - Understanding loan covenants and compliance
        - Explaining corporate actions (restructurings, repricings)
        - Answering questions about financial ratios
        - Providing guidance on regulatory reporting
        Be concise, professional, and helpful."""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=500
        )
        
        return jsonify({
            'response': response.choices[0].message.content,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({
            'response': f'AI service temporarily unavailable. Error: {str(e)}',
            'status': 'error'
        })
@main_bp.route('/api/reports/generate', methods=['POST'])
def generate_report():
    import pandas as pd
    import io
    from flask import send_file
    from fpdf import FPDF
    
    data = request.json
    report_type = data.get('type', 'custom')
    file_format = data.get('format', 'csv')
    
    # 1. Fetch Data based on Report Type
    if report_type == 'basel':
        # Simulated Basel III Data (Capital Adequacy, Liquidity)
        loans = Loan.query.all()
        records = [{
            'Loan ID': l.id,
            'Borrower': l.borrower_name,
            'Exposure Amount': l.amount,
            'Risk Weight': '100%', # Simplified
            'RWA': l.amount * 1.0,
            'Currency': l.currency,
            'Maturity': l.maturity_date
        } for l in loans]
        filename = f"Basel_III_Report_{pd.Timestamp.now().strftime('%Y%m%d')}"
        
    elif report_type == 'dodd-frank':
        # Simulated Dodd-Frank Data (Stress Testing inputs)
        events = Event.query.all()
        records = [{
            'Event ID': e.id,
            'Date': e.date,
            'Type': e.type,
            'Description': e.description,
            'Impact': e.impact_value,
            'Loan ID': e.loan_id
        } for e in events]
        filename = f"Dodd_Frank_Export_{pd.Timestamp.now().strftime('%Y%m%d')}"
        
    else: # Custom
        # General Portfolio Report
        loans = Loan.query.all()
        records = [{
            'ID': l.id,
            'Borrower': l.borrower_name,
            'Amount': l.amount,
            'Status': l.status,
            'Interest Rate': l.interest_rate,
            'Covenants Count': len(l.covenants)
        } for l in loans]
        filename = f"Custom_Portfolio_Report_{pd.Timestamp.now().strftime('%Y%m%d')}"

    df = pd.DataFrame(records)

    # 2. Generate File
    buffer = io.BytesIO()
    
    if file_format == 'csv':
        df.to_csv(buffer, index=False)
        mimetype = 'text/csv'
        ext = 'csv'
        
    elif file_format == 'excel':
        # Requires openpyxl
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Report')
            # Auto-adjust columns
            worksheet = writer.sheets['Report']
            for column in worksheet.columns:
                max_length = 0
                column = [cell for cell in column]
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_length + 2)
                worksheet.column_dimensions[column[0].column_letter].width = adjusted_width
        mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        ext = 'xlsx'
        
    elif file_format == 'pdf':
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        
        # Title
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, txt=filename.replace('_', ' '), ln=True, align='C')
        pdf.ln(10)
        
        # Table Header
        pdf.set_font("Arial", 'B', 10)
        cols = df.columns.tolist()
        col_width = 190 / len(cols) # Distribute width
        
        for col in cols:
            pdf.cell(col_width, 10, str(col), border=1)
        pdf.ln()
        
        # Table Rows
        pdf.set_font("Arial", size=8)
        for index, row in df.iterrows():
            for col in cols:
                val = str(row[col])[:20] # Truncate for PDF simplicity
                pdf.cell(col_width, 10, val, border=1)
            pdf.ln()
            
        output = pdf.output(dest='S').encode('latin-1')
        buffer.write(output)
        mimetype = 'application/pdf'
        ext = 'pdf'
        
    else:
        return jsonify({'error': 'Invalid format'}), 400

    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{filename}.{ext}",
        mimetype=mimetype
    )
