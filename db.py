import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

MONGO_URI = os.getenv('MONGO_URI')

if not MONGO_URI:
    raise ValueError("MONGO_URI is not set in the .env file.")

# Connect to MongoDB Atlas
client = MongoClient(MONGO_URI)
db = client['expense_tracker']

# Collections matching modules
users_col = db['users']
income_col = db['income']
expenses_col = db['expenses']
categories_col = db['categories']
budgets_col = db['budgets']

def check_db_connection():
    try:
        client.admin.command('ping')
        return True
    except Exception as e:
        print(f"MongoDB Connection Error: {e}")
        return False
