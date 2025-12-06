from app import create_app
from models import db, Loan, Covenant, Event, Document, User
from datetime import datetime, timedelta
import random
from faker import Faker

fake = Faker()
app = create_app()

def seed_data():
    with app.app_context():
        print("Dropping existing data...")
        db.drop_all()
        db.create_all()
        
        print("Seeding Users...")
        if not User.query.first():
            admin = User(username="admin", role="Admin")
            admin.set_password("admin123")
            analyst = User(username="analyst", role="Analyst")
            analyst.set_password("analyst123")
            db.session.add_all([admin, analyst])
            db.session.commit()
        
        print("Seeding Loans...")
        loans = []
        currencies = ['USD', 'EUR', 'GBP', 'JPY']
        statuses = ['Active', 'Watchlist', 'Distressed', 'Closed']
        
        for _ in range(50):
            loan = Loan(
                borrower_name=fake.company(),
                amount=round(random.uniform(1_000_000, 500_000_000), 2),
                currency=random.choice(currencies),
                status=random.choices(statuses, weights=[0.7, 0.2, 0.05, 0.05])[0],
                interest_rate=round(random.uniform(2.0, 12.0), 2),
                spread=round(random.uniform(1.0, 5.0), 2),
                maturity_date=fake.future_date(end_date='+5y'),
                next_payment_date=fake.future_date(end_date='+30d')
            )
            loans.append(loan)
        
        db.session.add_all(loans)
        db.session.commit()
        
        print("Seeding Covenants, Events, and Documents...")
        covenant_types = ['Leverage Ratio', 'Interest Coverage Ratio', 'Debt-to-EBITDA', 'DSCR', 'Current Ratio']
        event_types = ['Restructuring', 'Repricing', 'Amendment', 'Waiver', 'Financial Reporting', 'Credit Rating Change']
        doc_types = ['Financial Statement', 'Compliance Certificate', 'Audit Report', 'Legal Opinion']
        
        for loan in loans:
            # Covenants (2-5 per loan)
            for _ in range(random.randint(2, 5)):
                cov_type = random.choice(covenant_types)
                threshold = round(random.uniform(1.5, 5.0), 2)
                
                # Generate actual value based on threshold to create mix of compliant/breach
                if random.random() < 0.8: # 80% chance compliant
                    if cov_type in ['Leverage Ratio', 'Debt-to-EBITDA']:
                        actual = threshold * random.uniform(0.5, 0.95)
                    else:
                        actual = threshold * random.uniform(1.1, 2.0)
                else: # 20% chance warning/breach
                    if cov_type in ['Leverage Ratio', 'Debt-to-EBITDA']:
                        actual = threshold * random.uniform(0.95, 1.2)
                    else:
                        actual = threshold * random.uniform(0.8, 1.05)
                        
                cov = Covenant(
                    loan_id=loan.id,
                    type=cov_type,
                    threshold=threshold,
                    actual_value=round(actual, 2),
                    status='Compliant' # Will be updated by CIM scan
                )
                db.session.add(cov)
            
            # Events (0-10 per loan)
            for _ in range(random.randint(0, 10)):
                evt_date = fake.date_between(start_date='-1y', end_date='today')
                evt = Event(
                    loan_id=loan.id,
                    type=random.choice(event_types),
                    date=evt_date,
                    description=fake.sentence(),
                    impact_value=round(random.uniform(-100000, 100000), 2) if random.random() > 0.5 else 0,
                    status='Approved'
                )
                db.session.add(evt)
                
            # Documents (1-3 per loan)
            for _ in range(random.randint(1, 3)):
                doc_type = random.choice(doc_types)
                doc = Document(
                    loan_id=loan.id,
                    name=f"{doc_type} - {fake.year()}",
                    status=random.choice(['Received', 'Pending', 'Overdue']),
                    due_date=fake.date_between(start_date='-30d', end_date='+30d'),
                    required_type=doc_type
                )
                db.session.add(doc)

        db.session.commit()
        print("Data seeded successfully!")

if __name__ == '__main__':
    seed_data()
