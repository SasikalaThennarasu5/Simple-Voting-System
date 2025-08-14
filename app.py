from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, SubmitField
from wtforms.validators import DataRequired
from sqlalchemy import func

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///voting.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -------------------
# Models
# -------------------
class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    party = db.Column(db.String(100), nullable=False)
    votes = db.relationship('Vote', backref='candidate', lazy=True)

class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    voter_name = db.Column(db.String(100), unique=True, nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)

# -------------------
# Forms
# -------------------
class CandidateForm(FlaskForm):
    name = StringField("Candidate Name", validators=[DataRequired()])
    party = StringField("Party", validators=[DataRequired()])
    submit = SubmitField("Add Candidate")

class VoteForm(FlaskForm):
    voter_name = StringField("Your Name", validators=[DataRequired()])
    candidate_id = SelectField("Select Candidate", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Vote")

# -------------------
# Routes
# -------------------
@app.route('/')
def index():
    candidates = Candidate.query.all()
    return render_template('index.html', candidates=candidates)

@app.route('/add_candidate', methods=['GET', 'POST'])
def add_candidate():
    form = CandidateForm()
    if form.validate_on_submit():
        new_candidate = Candidate(name=form.name.data, party=form.party.data)
        db.session.add(new_candidate)
        db.session.commit()
        flash("Candidate added successfully!", "success")
        return redirect(url_for('index'))
    return render_template('add_candidate.html', form=form)

@app.route('/vote', methods=['GET', 'POST'])
def vote():
    form = VoteForm()
    form.candidate_id.choices = [(c.id, f"{c.name} ({c.party})") for c in Candidate.query.all()]

    if form.validate_on_submit():
        existing_vote = Vote.query.filter_by(voter_name=form.voter_name.data).first()
        if existing_vote:
            flash("You have already voted!", "danger")
        else:
            new_vote = Vote(voter_name=form.voter_name.data, candidate_id=form.candidate_id.data)
            db.session.add(new_vote)
            db.session.commit()
            flash("Vote cast successfully!", "success")
        return redirect(url_for('index'))
    return render_template('vote.html', form=form)

@app.route('/results')
def results():
    vote_counts = (
        db.session.query(Candidate.name, Candidate.party, func.count(Vote.id).label("votes"))
        .outerjoin(Vote)
        .group_by(Candidate.id)
        .all()
    )
    return render_template('results.html', vote_counts=vote_counts)

# -------------------
# Run setup
# -------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
