from flask import Flask, render_template, url_for, flash, redirect, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, current_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from forms import RegistrationForm, LoginForm, NewsPostForm

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tbc_education_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'


# --- მონაცემთა მოდელები ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)


class NewsItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    content = db.Column(db.Text, nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# --- მარშრუტები ---
@app.route("/")
def index():
    # Jinja ლუპისთვის ყველა სიახლის ამოღება
    news = NewsItem.query.order_by(NewsItem.date_posted.desc()).all()
    return render_template('index.html', news=news)


@app.route("/register", methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)

        # აქ დავამატეთ is_admin=True
        user = User(username=form.username.data,
                    password=hashed_password,
                    is_admin=True)

        db.session.add(user)
        db.session.commit()
        flash('ანგარიში შეიქმნა! შეგიძლიათ გაიაროთ ავტორიზაცია.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='რეგისტრაცია', form=form)


@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('ავტორიზაცია ვერ მოხერხდა. შეამოწმეთ სახელი და პაროლი.', 'danger')
    return render_template('login.html', title='შესვლა', form=form)


@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route("/post/new", methods=['GET', 'POST'])
@login_required
def new_post():
    # მხოლოდ ადმინის შემოწმება
    if not current_user.is_admin:
        flash('თქვენ არ გაქვთ ამ გვერდზე წვდომის უფლება!', 'danger')
        return redirect(url_for('index'))

    form = NewsPostForm()
    if form.validate_on_submit():
        post = NewsItem(title=form.title.data, content=form.content.data)
        db.session.add(post)
        db.session.commit()
        flash('სიახლე წარმატებით გამოქვეყნდა!', 'success')
        return redirect(url_for('index'))
    return render_template('create_post.html', title='ახალი სიახლე', form=form)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # ბაზის შექმნა
    app.run(debug=True)
