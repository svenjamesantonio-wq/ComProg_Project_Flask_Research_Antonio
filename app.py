import csv
import json
import os
from flask import Flask, render_template, redirect, url_for, request, flash, send_from_directory
from flask_login import LoginManager, login_user, login_required, logout_user
from werkzeug.security import generate_password_hash, check_password_hash

from forms import RegisterForm, LoginForm
from models import db, User

app = Flask(__name__, instance_relative_config=True)

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=form.email.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('analytics'))
        else:
            flash("Invalid email or password.")
    return render_template('login.html', form=form)


@app.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    return render_template('logged_out.html')

@app.route('/students')
@login_required
def students():
    return render_template('students.html')


@app.route('/analytics')
@login_required
def analytics():
    summary_path = os.path.join(app.root_path, 'outputs', 'tables', 'aqu01_summary.json')
    group_csv_path = os.path.join(app.root_path, 'outputs', 'tables', 'aqu01_group_summary.csv')

    with open(summary_path, 'r', encoding='utf-8') as f:
        summary = json.load(f)

    group_rows = []
    if os.path.exists(group_csv_path):
        with open(group_csv_path, 'r', encoding='utf-8') as f:
            group_rows = list(csv.DictReader(f))

    return render_template('analytics.html', summary=summary, group_rows=group_rows)


@app.route('/outputs/static/<path:filename>')
@login_required
def output_static(filename):
    return send_from_directory(os.path.join(app.root_path, 'outputs', 'static'), filename)


@app.route('/outputs/animations/<path:filename>')
@login_required
def output_animation(filename):
    return send_from_directory(os.path.join(app.root_path, 'outputs', 'animations'), filename)


if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)
