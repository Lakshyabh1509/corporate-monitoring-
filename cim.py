from models import Covenant, Loan, db
from datetime import datetime

class CovenantInterrogationModule:
    @staticmethod
    def check_compliance(covenant):
        """
        Checks a single covenant against its threshold.
        Returns the new status.
        """
        if covenant.actual_value is None:
            return 'Unknown'
        
        status = 'Compliant'
        
        # Financial Covenants
        if covenant.type == 'Leverage Ratio' or covenant.type == 'Debt-to-EBITDA':
            # Lower is better. Breach if actual > threshold.
            if covenant.actual_value > covenant.threshold:
                status = 'Breach'
            elif covenant.actual_value > covenant.threshold * 0.9:
                status = 'Warning'
        
        elif covenant.type == 'Interest Coverage Ratio' or covenant.type == 'DSCR':
            # Higher is better. Breach if actual < threshold.
            if covenant.actual_value < covenant.threshold:
                status = 'Breach'
            elif covenant.actual_value < covenant.threshold * 1.1:
                status = 'Warning'
                
        elif covenant.type == 'Current Ratio':
             # Higher is better
            if covenant.actual_value < covenant.threshold:
                status = 'Breach'
            elif covenant.actual_value < covenant.threshold * 1.1:
                status = 'Warning'

        # Non-Financial / Affirmative Covenants (Simplified)
        # In a real app, this would check boolean flags or document existence
        elif covenant.type == 'Financial Reporting':
            # Example: If actual_value is 0 (missing) -> Breach
            if covenant.actual_value == 0:
                status = 'Breach'

        # Update status if changed
        if covenant.status != status:
            covenant.status = status
            db.session.commit()
            
        return status

    @staticmethod
    def scan_all():
        """
        Scans all covenants and updates their status.
        Returns a summary of compliance.
        """
        covenants = Covenant.query.all()
        results = {'Compliant': 0, 'Warning': 0, 'Breach': 0, 'Unknown': 0}
        
        for cov in covenants:
            status = CovenantInterrogationModule.check_compliance(cov)
            if status in results:
                results[status] += 1
            else:
                results['Unknown'] += 1
                
        return results
