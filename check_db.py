from supabase_client import supabase

def check_tables():
    tables = ['loans', 'covenants', 'events', 'documents']
    for table in tables:
        try:
            print(f"Checking table: {table}...")
            # Try to select 1 row, just to check existence
            res = supabase.table(table).select("*").limit(1).execute()
            print(f"Table {table} exists.")
        except Exception as e:
            print(f"Error checking table {table}: {e}")

if __name__ == '__main__':
    check_tables()
