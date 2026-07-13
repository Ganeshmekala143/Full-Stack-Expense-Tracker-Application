import sys
from db import users_col, income_col, expenses_col, categories_col, budgets_col, check_db_connection

def seed_db():
    print("Testing connection to MongoDB...")
    if not check_db_connection():
        print("Failed to connect to MongoDB Atlas. Check your MONGO_URI in .env.")
        sys.exit(1)
        
    print("Connection successful! Seeding data...")

    # Clear existing sample data to prevent duplicates
    users_col.delete_many({"user_id": 101})
    income_col.delete_many({"income_id": 201})
    expenses_col.delete_many({"expense_id": 301})
    categories_col.delete_many({"category_id": 401})
    budgets_col.delete_many({"budget_id": 501})

    # Sample User
    user = {
        "user_id": 101,
        "full_name": "Rahul Sharma",
        "email": "rahul@gmail.com",
        "phone": "9876543210",
        "password": "rahul123",
        "city": "Hyderabad"
    }
    users_col.insert_one(user)
    print("Seeded User")

    # Sample Income
    income = {
        "income_id": 201,
        "user_name": "Rahul Sharma",
        "source": "Salary",
        "amount": 60000.0,
        "received_date": "2026-07-01",
        "description": "Monthly Salary"
    }
    income_col.insert_one(income)
    print("Seeded Income")

    # Sample Expense
    expense = {
        "expense_id": 301,
        "user_name": "Rahul Sharma",
        "category": "Food",
        "amount": 450.0,
        "expense_date": "2026-07-05",
        "payment_method": "UPI",
        "description": "Lunch at Restaurant"
    }
    expenses_col.insert_one(expense)
    print("Seeded Expense")

    # Sample Category
    category = {
        "category_id": 401,
        "category_name": "Food",
        "monthly_limit": 8000.0,
        "description": "Daily meals and dining"
    }
    categories_col.insert_one(category)
    print("Seeded Category")

    # Also seed other standard categories if they don't exist
    standard_categories = [
        {"category_id": 402, "category_name": "Travel", "monthly_limit": 5000.0, "description": "Commute and trips"},
        {"category_id": 403, "category_name": "Shopping", "monthly_limit": 10000.0, "description": "Clothing and electronics"},
        {"category_id": 404, "category_name": "Rent", "monthly_limit": 20000.0, "description": "House rent"},
        {"category_id": 405, "category_name": "Utilities", "monthly_limit": 3000.0, "description": "Electricity and internet"},
        {"category_id": 406, "category_name": "Entertainment", "monthly_limit": 4000.0, "description": "Movies and outings"},
    ]
    for sc in standard_categories:
        if not categories_col.find_one({"category_name": sc["category_name"]}):
            categories_col.insert_one(sc)

    # Sample Budget
    budget = {
        "budget_id": 501,
        "user_name": "Rahul Sharma",
        "month": "July 2026",
        "total_income": 60000.0,
        "total_expense": 35000.0,
        "savings": 25000.0,
        "budget_status": "Under Budget"
    }
    budgets_col.insert_one(budget)
    print("Seeded Budget")
    
    print("\nDatabase seeded successfully!")

if __name__ == "__main__":
    seed_db()
