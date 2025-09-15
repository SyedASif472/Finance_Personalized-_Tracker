import csv, sqlite3, os, pandas as pd, datetime
from ml_model.predictor import predict_next_month
# Simple keyword-based categorizer
KEYWORDS = {
    'food': ['restaurant','cafe','dinner','lunch','food','dominos','mcdo','pizza','hotel','canteen'],
    'travel': ['uber','ola','taxi','bus','flight','rail','train','metro','petrol','diesel','fuel'],
    'bills': ['electric','electricity','water','bill','phone','internet','netflix','spotify','subscription','rent'],
    'shopping': ['amazon','flipkart','shopping','myntra','store','mall','shop'],
}
def categorize(description):
    if not description: return 'others'
    desc = description.lower()
    for cat, kwlist in KEYWORDS.items():
        for kw in kwlist:
            if kw in desc:
                return cat
    return 'others'
def parse_csv_and_store(csv_file, db_path='database.db'):
    df = pd.read_csv(csv_file)
    # expecting columns: date, description, amount (positive for expense), type (debit/credit)
    for idx, row in df.iterrows():
        date = str(row.get('date') or row.get('Date') or '')
        desc = str(row.get('description') or row.get('Description') or row.get('remarks') or '')
        amt = float(row.get('amount') or row.get('Amount') or 0)
        ttype = row.get('type') if row.get('type') else ('debit' if amt>0 else 'credit')
        cat = categorize(desc)
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute('INSERT INTO transactions (date, description, amount, type, category) VALUES (?,?,?,?,?)',
                  (date, desc, amt, ttype, cat))
        conn.commit()
        conn.close()
def add_transaction(data, db_path='database.db'):
    date = data.get('date') or datetime.date.today().isoformat()
    desc = data.get('description') or 'manual'
    amt = float(data.get('amount') or 0)
    ttype = data.get('type') or ('debit' if amt>0 else 'credit')
    cat = data.get('category') or categorize(desc)
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('INSERT INTO transactions (date, description, amount, type, category) VALUES (?,?,?,?,?)',
              (date, desc, amt, ttype, cat))
    conn.commit()
    conn.close()
def get_summary(db_path='database.db'):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query('SELECT * FROM transactions', conn, parse_dates=['date'])
    conn.close()
    if df.empty:
        return {'total_expense':0, 'by_category':{}, 'monthly':{}, 'predicted_next_month':0}
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['month'] = df['date'].dt.to_period('M')
    # consider expenses as positive amounts
    df['expense'] = df['amount'].abs()
    by_cat = df.groupby('category')['expense'].sum().to_dict()
    monthly = df.groupby(df['month'].astype(str))['expense'].sum().to_dict()
    predicted = predict_next_month(monthly)
    return {'total_expense': sum(df['expense']), 'by_category': by_cat, 'monthly': monthly, 'predicted_next_month': predicted}
def generate_charts(summary, base_dir):
    import matplotlib.pyplot as plt, os
    images_dir = os.path.join(base_dir, 'static','images')
    os.makedirs(images_dir, exist_ok=True)
    # pie chart by category
    fig1, ax1 = plt.subplots()
    labels = list(summary['by_category'].keys())
    sizes = list(summary['by_category'].values())
    if sizes and sum(sizes)>0:
        ax1.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
        ax1.axis('equal')
        p1 = os.path.join(images_dir, 'by_category.png')
        fig1.savefig(p1, bbox_inches='tight')
    else:
        p1 = None
    # bar chart monthly
    fig2, ax2 = plt.subplots(figsize=(8,4))
    months = list(summary['monthly'].keys())
    vals = list(summary['monthly'].values())
    if months:
        ax2.bar(months, vals)
        ax2.set_xticklabels(months, rotation=45, ha='right')
        ax2.set_ylabel('Expense')
        p2 = os.path.join(images_dir, 'monthly.png')
        fig2.savefig(p2, bbox_inches='tight')
    else:
        p2 = None
    # prediction simple gauge (as text rendered)
    fig3, ax3 = plt.subplots(figsize=(6,2))
    ax3.axis('off')
    pred = summary.get('predicted_next_month', 0)
    ax3.text(0.5,0.5, f'Predicted next month expense: {pred:.2f}', ha='center', va='center', fontsize=14)
    p3 = os.path.join(images_dir, 'prediction.png')
    fig3.savefig(p3, bbox_inches='tight')
    plt.close('all')
    return {'by_category': os.path.basename(p1) if p1 else None,
            'monthly': os.path.basename(p2) if p2 else None,
            'prediction': os.path.basename(p3)}
