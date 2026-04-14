from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_cors import CORS
import uuid
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Simple in-memory storage (will be replaced with database later)
# Data structure:
# groups = {
#   "group_id": {
#     "name": "Group Name",
#     "members": ["member1", "member2"],
#     "expenses": [
#       {"id": "exp_id", "member": "member1", "amount": 10.50, "vendor": "Store", "category": "Food", "date": "2024-01-01"}
#     ]
#   }
# }
groups = {}

DATA_FILE = 'data.json'

def load_data():
    global groups
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                groups = json.load(f)
        except:
            groups = {}

def save_data():
    with open(DATA_FILE, 'w') as f:
        json.dump(groups, f, indent=2)

# Load data on startup
load_data()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/group/<group_id>')
def group_view(group_id):
    if group_id not in groups:
        return redirect(url_for('index'))
    return render_template('group.html', group_id=group_id)

@app.route('/api/groups', methods=['POST'])
def create_group():
    data = request.json
    group_id = str(uuid.uuid4())[:8]
    group_name = data.get('name', 'Untitled Group')
    member_name = data.get('member', 'Anonymous')
    
    groups[group_id] = {
        'name': group_name,
        'members': [member_name],
        'expenses': []
    }
    save_data()
    
    return jsonify({
        'group_id': group_id,
        'invite_link': f'/group/{group_id}'
    })

@app.route('/api/join', methods=['POST'])
def join_group():
    data = request.json
    group_id = data.get('group_id')
    member_name = data.get('member_name')
    
    if group_id not in groups:
        return jsonify({'error': 'Group not found'}), 404
    
    if member_name and member_name not in groups[group_id]['members']:
        groups[group_id]['members'].append(member_name)
        save_data()
    
    return jsonify({'success': True})

@app.route('/api/expenses', methods=['POST'])
def add_expense():
    """
    Endpoint for Shortcuts integration.
    Expects JSON: {
        "group_id": "xxx",
        "vendor": "Store Name",
        "category": "Food/Transport/etc",
        "amount": 10.50,
        "member": "Member Name"
    }
    """
    data = request.json
    
    group_id = data.get('group_id')
    if not group_id or group_id not in groups:
        return jsonify({'error': 'Invalid group'}), 400
    
    expense_id = str(uuid.uuid4())[:8]
    expense = {
        'id': expense_id,
        'vendor': data.get('vendor', 'Unknown'),
        'category': data.get('category', 'Other'),
        'amount': float(data.get('amount', 0)),
        'member': data.get('member', 'Unknown'),
        'date': datetime.now().isoformat()
    }
    
    groups[group_id]['expenses'].append(expense)
    save_data()
    
    return jsonify({'success': True, 'expense_id': expense_id})

@app.route('/api/groups/<group_id>/expenses', methods=['GET'])
def get_expenses(group_id):
    if group_id not in groups:
        return jsonify({'error': 'Group not found'}), 404
    
    return jsonify({
        'group': groups[group_id],
        'expenses': groups[group_id]['expenses']
    })

@app.route('/api/groups/<group_id>/stats', methods=['GET'])
def get_stats(group_id):
    if group_id not in groups:
        return jsonify({'error': 'Group not found'}), 404
    
    group = groups[group_id]
    expenses = group['expenses']
    
    # Calculate total per member
    member_totals = {}
    for member in group['members']:
        member_totals[member] = 0
    
    for expense in expenses:
        member = expense['member']
        if member in member_totals:
            member_totals[member] += expense['amount']
        else:
            member_totals[member] = expense['amount']
    
    # Calculate category breakdown
    category_totals = {}
    for expense in expenses:
        cat = expense['category']
        if cat not in category_totals:
            category_totals[cat] = 0
        category_totals[cat] += expense['amount']
    
    # Calculate daily spending
    daily_totals = {}
    for expense in expenses:
        date = expense['date'][:10]  # YYYY-MM-DD
        if date not in daily_totals:
            daily_totals[date] = 0
        daily_totals[date] += expense['amount']
    
    total_spent = sum(member_totals.values())
    avg_per_member = total_spent / len(group['members']) if group['members'] else 0
    
    return jsonify({
        'member_totals': member_totals,
        'category_totals': category_totals,
        'daily_totals': daily_totals,
        'total_spent': total_spent,
        'avg_per_member': avg_per_member,
        'member_count': len(group['members']),
        'expense_count': len(expenses)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
