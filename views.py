import json
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from db import users_col, income_col, expenses_col, categories_col, budgets_col

# Helper to serialize MongoDB documents to JSON format
def serialize_doc(doc):
    if doc is None:
        return None
    doc = dict(doc)
    if '_id' in doc:
        doc['_id'] = str(doc['_id'])
    return doc

def serialize_docs(docs):
    return [serialize_doc(d) for d in docs]

# Helper to extract JSON body
def get_json_data(request):
    try:
        return json.loads(request.body)
    except Exception:
        return {}

# Helper to parse Date to Month string (e.g. "2026-07-01" -> "July 2026")
def get_month_string(date_str):
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return dt.strftime("%B %Y")
    except Exception:
        return date_str

# Helper to automatically recalculate and update monthly budgets
def update_monthly_budget(user_name, date_or_month):
    # Determine the target month name, e.g., "July 2026"
    if '-' in date_or_month and len(date_or_month) >= 7:
        month_str = get_month_string(date_or_month)
    else:
        month_str = date_or_month
        
    # Aggregate total income for this user and month
    incomes = list(income_col.find({'user_name': user_name}))
    total_income = 0
    for inc in incomes:
        inc_date = inc.get('received_date', '')
        if get_month_string(inc_date) == month_str:
            total_income += inc.get('amount', 0)
            
    # Aggregate total expense for this user and month
    expenses = list(expenses_col.find({'user_name': user_name}))
    total_expense = 0
    for exp in expenses:
        exp_date = exp.get('expense_date', '')
        if get_month_string(exp_date) == month_str:
            total_expense += exp.get('amount', 0)
            
    savings = total_income - total_expense
    budget_status = "Over Budget" if total_expense > total_income else "Under Budget"
    
    existing_budget = budgets_col.find_one({'user_name': user_name, 'month': month_str})
    if existing_budget:
        budgets_col.update_one(
            {'user_name': user_name, 'month': month_str},
            {'$set': {
                'total_income': total_income,
                'total_expense': total_expense,
                'savings': savings,
                'budget_status': budget_status
            }}
        )
    else:
        # Create a new budget object
        max_bud = budgets_col.find_one(sort=[("budget_id", -1)])
        budget_id = (max_bud['budget_id'] + 1) if max_bud and 'budget_id' in max_bud else 501
        new_budget = {
            'budget_id': budget_id,
            'user_name': user_name,
            'month': month_str,
            'total_income': total_income,
            'total_expense': total_expense,
            'savings': savings,
            'budget_status': budget_status
        }
        budgets_col.insert_one(new_budget)

# ==========================================
# MODULE 1 - USER MANAGEMENT
# ==========================================

@csrf_exempt
def add_user(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    full_name = data.get('full_name')
    email = data.get('email')
    password = data.get('password')
    
    if not full_name or not email or not password:
        return JsonResponse({'error': 'Full name, email, and password are required'}, status=400)
        
    if users_col.find_one({'email': email}):
        return JsonResponse({'error': 'Email already registered'}, status=400)
        
    user_id = data.get('user_id')
    if not user_id:
        max_user = users_col.find_one(sort=[("user_id", -1)])
        user_id = (max_user['user_id'] + 1) if max_user and 'user_id' in max_user else 101
    else:
        user_id = int(user_id)
        if users_col.find_one({'user_id': user_id}):
            return JsonResponse({'error': f'User ID {user_id} already exists'}, status=400)
            
    user_doc = {
        'user_id': user_id,
        'full_name': full_name,
        'email': email,
        'phone': data.get('phone', ''),
        'password': password,
        'city': data.get('city', '')
    }
    users_col.insert_one(user_doc)
    return JsonResponse(serialize_doc(user_doc), status=201)

@csrf_exempt
def get_users(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
        
    # Support email & password filter for login helper
    email = request.GET.get('email')
    password = request.GET.get('password')
    if email and password:
        user = users_col.find_one({'email': email, 'password': password})
        if user:
            return JsonResponse(serialize_doc(user), status=200)
        return JsonResponse({'error': 'Invalid credentials'}, status=401)
        
    users = list(users_col.find())
    return JsonResponse(serialize_docs(users), safe=False, status=200)

@csrf_exempt
def update_user(request, id):
    if request.method != 'PUT':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    id = int(id)
    user = users_col.find_one({'user_id': id})
    if not user:
        return JsonResponse({'error': 'User not found'}, status=404)
        
    update_data = {}
    if 'full_name' in data:
        update_data['full_name'] = data['full_name']
    if 'email' in data:
        if data['email'] != user['email'] and users_col.find_one({'email': data['email']}):
            return JsonResponse({'error': 'Email already registered by another user'}, status=400)
        update_data['email'] = data['email']
    if 'phone' in data:
        update_data['phone'] = data['phone']
    if 'password' in data:
        update_data['password'] = data['password']
    if 'city' in data:
        update_data['city'] = data['city']
        
    if update_data:
        users_col.update_one({'user_id': id}, {'$set': update_data})
        
    updated_user = users_col.find_one({'user_id': id})
    return JsonResponse(serialize_doc(updated_user), status=200)

@csrf_exempt
def delete_user(request, id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    id = int(id)
    result = users_col.delete_one({'user_id': id})
    if result.deleted_count == 0:
        return JsonResponse({'error': 'User not found'}, status=404)
    return JsonResponse({'message': 'User deleted successfully'}, status=200)


# ==========================================
# MODULE 2 - INCOME MANAGEMENT
# ==========================================

@csrf_exempt
def add_income(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    user_name = data.get('user_name')
    source = data.get('source')
    amount = data.get('amount')
    received_date = data.get('received_date')
    
    if not user_name or not source or amount is None or not received_date:
        return JsonResponse({'error': 'User name, source, amount, and received date are required'}, status=400)
        
    income_id = data.get('income_id')
    if not income_id:
        max_inc = income_col.find_one(sort=[("income_id", -1)])
        income_id = (max_inc['income_id'] + 1) if max_inc and 'income_id' in max_inc else 201
    else:
        income_id = int(income_id)
        if income_col.find_one({'income_id': income_id}):
            return JsonResponse({'error': f'Income ID {income_id} already exists'}, status=400)
            
    income_doc = {
        'income_id': income_id,
        'user_name': user_name,
        'source': source,
        'amount': float(amount),
        'received_date': received_date,
        'description': data.get('description', '')
    }
    income_col.insert_one(income_doc)
    update_monthly_budget(user_name, received_date)
    return JsonResponse(serialize_doc(income_doc), status=201)

@csrf_exempt
def get_income(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    user_name = request.GET.get('user_name')
    query = {'user_name': user_name} if user_name else {}
    incomes = list(income_col.find(query))
    return JsonResponse(serialize_docs(incomes), safe=False, status=200)

@csrf_exempt
def update_income(request, id):
    if request.method != 'PUT':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    id = int(id)
    income = income_col.find_one({'income_id': id})
    if not income:
        return JsonResponse({'error': 'Income record not found'}, status=404)
        
    update_data = {}
    if 'source' in data:
        update_data['source'] = data['source']
    if 'amount' in data:
        update_data['amount'] = float(data['amount'])
    if 'received_date' in data:
        update_data['received_date'] = data['received_date']
    if 'description' in data:
        update_data['description'] = data['description']
        
    if update_data:
        income_col.update_one({'income_id': id}, {'$set': update_data})
        
    updated_income = income_col.find_one({'income_id': id})
    # Update current month budget
    update_monthly_budget(updated_income['user_name'], updated_income['received_date'])
    # If date changed, also update the previous month's budget
    if 'received_date' in data and data['received_date'] != income['received_date']:
        update_monthly_budget(income['user_name'], income['received_date'])
        
    return JsonResponse(serialize_doc(updated_income), status=200)

@csrf_exempt
def delete_income(request, id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    id = int(id)
    income = income_col.find_one({'income_id': id})
    if not income:
        return JsonResponse({'error': 'Income record not found'}, status=404)
        
    income_col.delete_one({'income_id': id})
    update_monthly_budget(income['user_name'], income['received_date'])
    return JsonResponse({'message': 'Income deleted successfully'}, status=200)


# ==========================================
# MODULE 3 - EXPENSE MANAGEMENT
# ==========================================

@csrf_exempt
def add_expense(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    user_name = data.get('user_name')
    category = data.get('category')
    amount = data.get('amount')
    expense_date = data.get('expense_date')
    payment_method = data.get('payment_method')
    
    if not user_name or not category or amount is None or not expense_date or not payment_method:
        return JsonResponse({'error': 'All fields (user_name, category, amount, expense_date, payment_method) are required'}, status=400)
        
    valid_methods = ['Cash', 'UPI', 'Debit Card', 'Credit Card', 'Net Banking']
    if payment_method not in valid_methods:
        return JsonResponse({'error': f'Invalid payment method. Choose from: {valid_methods}'}, status=400)
        
    expense_id = data.get('expense_id')
    if not expense_id:
        max_exp = expenses_col.find_one(sort=[("expense_id", -1)])
        expense_id = (max_exp['expense_id'] + 1) if max_exp and 'expense_id' in max_exp else 301
    else:
        expense_id = int(expense_id)
        if expenses_col.find_one({'expense_id': expense_id}):
            return JsonResponse({'error': f'Expense ID {expense_id} already exists'}, status=400)
            
    expense_doc = {
        'expense_id': expense_id,
        'user_name': user_name,
        'category': category,
        'amount': float(amount),
        'expense_date': expense_date,
        'payment_method': payment_method,
        'description': data.get('description', '')
    }
    expenses_col.insert_one(expense_doc)
    update_monthly_budget(user_name, expense_date)
    return JsonResponse(serialize_doc(expense_doc), status=201)

@csrf_exempt
def get_expenses(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    user_name = request.GET.get('user_name')
    category = request.GET.get('category')
    
    query = {}
    if user_name:
        query['user_name'] = user_name
    if category:
        query['category'] = category
        
    expenses = list(expenses_col.find(query))
    return JsonResponse(serialize_docs(expenses), safe=False, status=200)

@csrf_exempt
def update_expense(request, id):
    if request.method != 'PUT':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    id = int(id)
    expense = expenses_col.find_one({'expense_id': id})
    if not expense:
        return JsonResponse({'error': 'Expense record not found'}, status=404)
        
    update_data = {}
    if 'category' in data:
        update_data['category'] = data['category']
    if 'amount' in data:
        update_data['amount'] = float(data['amount'])
    if 'expense_date' in data:
        update_data['expense_date'] = data['expense_date']
    if 'payment_method' in data:
        valid_methods = ['Cash', 'UPI', 'Debit Card', 'Credit Card', 'Net Banking']
        if data['payment_method'] not in valid_methods:
            return JsonResponse({'error': f'Invalid payment method. Choose from: {valid_methods}'}, status=400)
        update_data['payment_method'] = data['payment_method']
    if 'description' in data:
        update_data['description'] = data['description']
        
    if update_data:
        expenses_col.update_one({'expense_id': id}, {'$set': update_data})
        
    updated_expense = expenses_col.find_one({'expense_id': id})
    update_monthly_budget(updated_expense['user_name'], updated_expense['expense_date'])
    if 'expense_date' in data and data['expense_date'] != expense['expense_date']:
        update_monthly_budget(expense['user_name'], expense['expense_date'])
        
    return JsonResponse(serialize_doc(updated_expense), status=200)

@csrf_exempt
def delete_expense(request, id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    id = int(id)
    expense = expenses_col.find_one({'expense_id': id})
    if not expense:
        return JsonResponse({'error': 'Expense record not found'}, status=404)
        
    expenses_col.delete_one({'expense_id': id})
    update_monthly_budget(expense['user_name'], expense['expense_date'])
    return JsonResponse({'message': 'Expense deleted successfully'}, status=200)


# ==========================================
# MODULE 4 - CATEGORY MANAGEMENT
# ==========================================

@csrf_exempt
def add_category(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    category_name = data.get('category_name')
    monthly_limit = data.get('monthly_limit')
    
    if not category_name or monthly_limit is None:
        return JsonResponse({'error': 'Category name and monthly limit are required'}, status=400)
        
    if categories_col.find_one({'category_name': category_name}):
        return JsonResponse({'error': f'Category "{category_name}" already exists'}, status=400)
        
    category_id = data.get('category_id')
    if not category_id:
        max_cat = categories_col.find_one(sort=[("category_id", -1)])
        category_id = (max_cat['category_id'] + 1) if max_cat and 'category_id' in max_cat else 401
    else:
        category_id = int(category_id)
        if categories_col.find_one({'category_id': category_id}):
            return JsonResponse({'error': f'Category ID {category_id} already exists'}, status=400)
            
    cat_doc = {
        'category_id': category_id,
        'category_name': category_name,
        'monthly_limit': float(monthly_limit),
        'description': data.get('description', '')
    }
    categories_col.insert_one(cat_doc)
    return JsonResponse(serialize_doc(cat_doc), status=201)

@csrf_exempt
def get_categories(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    cats = list(categories_col.find())
    return JsonResponse(serialize_docs(cats), safe=False, status=200)

@csrf_exempt
def update_category(request, id):
    if request.method != 'PUT':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    id = int(id)
    cat = categories_col.find_one({'category_id': id})
    if not cat:
        return JsonResponse({'error': 'Category not found'}, status=404)
        
    update_data = {}
    if 'category_name' in data:
        if data['category_name'] != cat['category_name'] and categories_col.find_one({'category_name': data['category_name']}):
            return JsonResponse({'error': f'Category name "{data["category_name"]}" already exists'}, status=400)
        update_data['category_name'] = data['category_name']
    if 'monthly_limit' in data:
        update_data['monthly_limit'] = float(data['monthly_limit'])
    if 'description' in data:
        update_data['description'] = data['description']
        
    if update_data:
        categories_col.update_one({'category_id': id}, {'$set': update_data})
        
    updated_cat = categories_col.find_one({'category_id': id})
    return JsonResponse(serialize_doc(updated_cat), status=200)

@csrf_exempt
def delete_category(request, id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    id = int(id)
    result = categories_col.delete_one({'category_id': id})
    if result.deleted_count == 0:
        return JsonResponse({'error': 'Category not found'}, status=404)
    return JsonResponse({'message': 'Category deleted successfully'}, status=200)


# ==========================================
# MODULE 5 - BUDGET MANAGEMENT
# ==========================================

@csrf_exempt
def add_budget(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    user_name = data.get('user_name')
    month = data.get('month')
    
    if not user_name or not month:
        return JsonResponse({'error': 'User name and month are required'}, status=400)
        
    budget_id = data.get('budget_id')
    if not budget_id:
        max_bud = budgets_col.find_one(sort=[("budget_id", -1)])
        budget_id = (max_bud['budget_id'] + 1) if max_bud and 'budget_id' in max_bud else 501
    else:
        budget_id = int(budget_id)
        if budgets_col.find_one({'budget_id': budget_id}):
            return JsonResponse({'error': f'Budget ID {budget_id} already exists'}, status=400)
            
    total_income = data.get('total_income')
    total_expense = data.get('total_expense')
    
    # Calculate totals if not provided
    if total_income is None or total_expense is None:
        incomes = list(income_col.find({'user_name': user_name}))
        total_income = 0
        for inc in incomes:
            if get_month_string(inc.get('received_date', '')) == month:
                total_income += inc.get('amount', 0)
                
        expenses = list(expenses_col.find({'user_name': user_name}))
        total_expense = 0
        for exp in expenses:
            if get_month_string(exp.get('expense_date', '')) == month:
                total_expense += exp.get('amount', 0)
                
    savings = float(total_income) - float(total_expense)
    budget_status = "Over Budget" if float(total_expense) > float(total_income) else "Under Budget"
    
    # Allow manually setting values if provided
    if 'savings' in data:
        savings = float(data['savings'])
    if 'budget_status' in data:
        budget_status = data['budget_status']
        
    bud_doc = {
        'budget_id': budget_id,
        'user_name': user_name,
        'month': month,
        'total_income': float(total_income),
        'total_expense': float(total_expense),
        'savings': float(savings),
        'budget_status': budget_status
    }
    budgets_col.insert_one(bud_doc)
    return JsonResponse(serialize_doc(bud_doc), status=201)

@csrf_exempt
def get_budgets(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    user_name = request.GET.get('user_name')
    month = request.GET.get('month')
    
    query = {}
    if user_name:
        query['user_name'] = user_name
    if month:
        query['month'] = month
        
    # Auto-generate budget if request is specific to user and month, and doesn't exist yet
    if user_name and month and not budgets_col.find_one(query):
        update_monthly_budget(user_name, month)
        
    budgets = list(budgets_col.find(query))
    return JsonResponse(serialize_docs(budgets), safe=False, status=200)

@csrf_exempt
def update_budget(request, id):
    if request.method != 'PUT':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    data = get_json_data(request)
    id = int(id)
    budget = budgets_col.find_one({'budget_id': id})
    if not budget:
        return JsonResponse({'error': 'Budget record not found'}, status=404)
        
    update_data = {}
    if 'total_income' in data:
        update_data['total_income'] = float(data['total_income'])
    if 'total_expense' in data:
        update_data['total_expense'] = float(data['total_expense'])
    if 'savings' in data:
        update_data['savings'] = float(data['savings'])
    if 'budget_status' in data:
        update_data['budget_status'] = data['budget_status']
    if 'month' in data:
        update_data['month'] = data['month']
        
    # Auto recalculate if details change
    t_inc = update_data.get('total_income', budget.get('total_income', 0))
    t_exp = update_data.get('total_expense', budget.get('total_expense', 0))
    if 'savings' not in update_data and ('total_income' in update_data or 'total_expense' in update_data):
        update_data['savings'] = t_inc - t_exp
    if 'budget_status' not in update_data and ('total_income' in update_data or 'total_expense' in update_data):
        update_data['budget_status'] = "Over Budget" if t_exp > t_inc else "Under Budget"
        
    if update_data:
        budgets_col.update_one({'budget_id': id}, {'$set': update_data})
        
    updated_budget = budgets_col.find_one({'budget_id': id})
    return JsonResponse(serialize_doc(updated_budget), status=200)

@csrf_exempt
def delete_budget(request, id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    id = int(id)
    result = budgets_col.delete_one({'budget_id': id})
    if result.deleted_count == 0:
        return JsonResponse({'error': 'Budget record not found'}, status=404)
    return JsonResponse({'message': 'Budget deleted successfully'}, status=200)
