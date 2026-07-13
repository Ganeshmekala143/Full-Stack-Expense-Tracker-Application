import os
import sys

# Setup Python path and Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
sys.path.append(os.getcwd())

from db import categories_col, check_db_connection

def add_standard_categories():
    if not check_db_connection():
        print("Failed to connect to MongoDB Atlas. Check your MONGO_URI in .env.")
        sys.exit(1)
        
    print("Connection successful! Resetting and seeding categories...")

    # Clear existing categories to avoid duplicates
    categories_col.delete_many({})

    standard_categories = [
        {"category_id": 401, "category_name": "Food", "monthly_limit": 8000.0, "description": "Daily meals and dining"},
        {"category_id": 402, "category_name": "Travel", "monthly_limit": 5000.0, "description": "Commute and trips"},
        {"category_id": 403, "category_name": "Shopping", "monthly_limit": 10000.0, "description": "Clothing and electronics"},
        {"category_id": 404, "category_name": "Rent", "monthly_limit": 20000.0, "description": "House rent"},
        {"category_id": 405, "category_name": "Utilities", "monthly_limit": 3000.0, "description": "Electricity and internet"},
        {"category_id": 406, "category_name": "Entertainment", "monthly_limit": 4000.0, "description": "Movies and outings"},
    ]

    result = categories_col.insert_many(standard_categories)
    print(f"Successfully seeded {len(result.inserted_ids)} categories!")

if __name__ == "__main__":
    add_standard_categories()
