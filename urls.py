from django.urls import path
import views

urlpatterns = [
    # Module 1 - User Management APIs
    path('users/add/', views.add_user),
    path('users/', views.get_users),
    path('users/update/<int:id>/', views.update_user),
    path('users/delete/<int:id>/', views.delete_user),

    # Module 2 - Income Management APIs
    path('income/add/', views.add_income),
    path('income/', views.get_income),
    path('income/update/<int:id>/', views.update_income),
    path('income/delete/<int:id>/', views.delete_income),

    # Module 3 - Expense Management APIs
    path('expenses/add/', views.add_expense),
    path('expenses/', views.get_expenses),
    path('expenses/update/<int:id>/', views.update_expense),
    path('expenses/delete/<int:id>/', views.delete_expense),

    # Module 4 - Category Management APIs
    path('categories/add/', views.add_category),
    path('categories/', views.get_categories),
    path('categories/update/<int:id>/', views.update_category),
    path('categories/delete/<int:id>/', views.delete_category),

    # Module 5 - Budget Management APIs
    path('budgets/add/', views.add_budget),
    path('budgets/', views.get_budgets),
    path('budgets/update/<int:id>/', views.update_budget),
    path('budgets/delete/<int:id>/', views.delete_budget),
]
