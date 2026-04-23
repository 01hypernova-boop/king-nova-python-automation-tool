from flask import render_template, url_for, flash, redirect, request
from automated_content_creation import app, db, bcrypt, mail
from automated_content_creation.models import User, Post
from automated_content_creation.forms import RegistrationForm, LoginForm
import stripe

stripe.api_key = 'your_stripe_api_key'

@app.route('/')
@app.route('/home')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(username=form.username.data, email=form.email.data, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You are now able to log in', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            flash('Login Successful!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
    return render_template('login.html', title='Login', form=form)

@app.route('/generate_content', methods=['GET', 'POST'])
def generate_content():
    if request.method == 'POST':
        # Logic to generate content using AI (TBD)
        generated_content = 'Sample generated content'
        return jsonify({'content': generated_content})
    return render_template('generate_content.html')

@app.route('/subscribe', methods=['GET', 'POST'])
def subscribe():
    if request.method == 'POST':
        # Logic to handle Stripe subscription (TBD)
        customer = stripe.Customer.create(
            email=request.form['email'],
            source=request.form['stripeToken']
        )
        subscription = stripe.Subscription.create(
            customer=customer.id,
            items=[{
                'plan': 'your_plan_id',
            }],
            expand=['latest_invoice.payment_intent']
        )
        return jsonify(subscription)
    return render_template('subscribe.html')