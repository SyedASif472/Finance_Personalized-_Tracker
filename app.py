from flask import Flask, render_template, request, redirect, url_for, send_from_directory
import os, sqlite3, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from utils import parse_csv_and_store, add_transaction, get_summary, generate_charts
from models import init_db, get_db_connection
app = Flask(__name__)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')
init_db(DB_PATH)
@app.route('/')
def index():
    return render_template('index.html')
@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        f = request.files.get('file')
        if not f:
            return redirect(request.url)
        csv_path = os.path.join(BASE_DIR, 'uploads')
        os.makedirs(csv_path, exist_ok=True)
        save_path = os.path.join(csv_path, f.filename)
        f.save(save_path)
        parse_csv_and_store(save_path, DB_PATH)
        return redirect(url_for('dashboard'))
    return render_template('upload.html')
@app.route('/add', methods=['POST'])
def add():
    data = request.form.to_dict()
    add_transaction(data, DB_PATH)
    return redirect(url_for('dashboard'))
@app.route('/dashboard')
def dashboard():
    summary = get_summary(DB_PATH)
    img_paths = generate_charts(summary, BASE_DIR)
    return render_template('dashboard.html', summary=summary, images=img_paths)
@app.route('/static/images/<path:filename>')
def images(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'static','images'), filename)
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
