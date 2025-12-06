from supabase_client import supabase
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()

def seed_supabase():
    print("Seeding Supabase...")
    
    # Clear existing data (optional, be careful in prod)
    # supabase.table('documents').delete().neq('id', 0).execute()
    # supabase.table('events').delete().neq('id', 0).execute()
    # supabase.table('covenants').delete().neq('id', 0).execute()
    # supabase.table('loans').delete().neq('id', 0).execute()

    # Create Loans
    loans = []
    currencies = ['USD', 'EUR', 'GBP', 'JPY']
    statuses = ['Active', 'Watchlist', 'Distressed', 'Closed']
    
    print("Generating Loans...")
    for _ in range(20): # Reduced count for speed, can increase
        loan = {
            'borrower_name': fake.company(),
            'amount': round(random.uniform(1_000_000, 500_000_000), 2),
            'currency': random.choice(currencies),
            'status': random.choices(statuses, weights=[0.7, 0.2, 0.05, 0.05])[0],
            'interest_rate': round(random.uniform(2.0, 12.0), 2),
            'spread': round(random.uniform(1.0, 5.0), 2),
            'maturity_date': fake.future_date(end_date='+5y').isoformat(),
            'next_payment_date': fake.future_date(end_date='+30d').isoformat()
        }
        try:
            res = supabase.table('loans').insert(loan).execute()
            if res.data:
                loans.append(res.data[0])
        except Exception as e:
            print(f"Error inserting loan: {e}")

    print(f"Created {len(loans)} loans.")

    covenant_types = ['Leverage Ratio', 'Interest Coverage Ratio', 'Debt-to-EBITDA', 'DSCR', 'Current Ratio']
    event_types = ['Restructuring', 'Repricing', 'Amendment', 'Waiver', 'Financial Reporting', 'Credit Rating Change']
    doc_types = ['Financial Statement', 'Compliance Certificate', 'Audit Report', 'Legal Opinion']

    for loan in loans:
        loan_id = loan['id']
        
        # Covenants
        for _ in range(random.randint(2, 5)):
            cov_type = random.choice(covenant_types)
            threshold = round(random.uniform(1.5, 5.0), 2)
            
            if random.random() < 0.8:
                if cov_type in ['Leverage Ratio', 'Debt-to-EBITDA']:
                    actual = threshold * random.uniform(0.5, 0.95)
                else:
                    actual = threshold * random.uniform(1.1, 2.0)
            else:
                if cov_type in ['Leverage Ratio', 'Debt-to-EBITDA']:
                    actual = threshold * random.uniform(0.95, 1.2)
                else:
                    actual = threshold * random.uniform(0.8, 1.05)
            
            cov = {
                'loan_id': loan_id,
                'type': cov_type,
                'threshold': threshold,
                'actual_value': round(actual, 2),
                'status': 'Compliant' # Logic will update this
            }
            supabase.table('covenants').insert(cov).execute()

        # Events
        for _ in range(random.randint(0, 8)):
            evt_date = fake.date_between(start_date='-1y', end_date='today')
            evt = {
                'loan_id': loan_id,
                'type': random.choice(event_types),
                'date': evt_date.isoformat(),
                'description': fake.sentence(),
                'impact_value': round(random.uniform(-100000, 100000), 2) if random.random() > 0.5 else 0,
                'status': 'Approved'
            }
            supabase.table('events').insert(evt).execute()

        # Documents
        for _ in range(random.randint(1, 3)):
            doc_type = random.choice(doc_types)
            doc = {
                'loan_id': loan_id,
                'name': f"{doc_type} - {fake.year()}",
                'status': random.choice(['Received', 'Pending', 'Overdue']),
                'due_date': fake.date_between(start_date='-30d', end_date='+30d').isoformat(),
                'required_type': doc_type
            }
            supabase.table('documents').insert(doc).execute()

    print("Supabase seeded successfully!")

if __name__ == '__main__':
    seed_supabase()
