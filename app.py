from flask import Flask, render_template, request, redirect, url_for
from models import db, Utilisateur

app = Flask(__name__)

# Configuration de la base (ex : SQLite)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///base.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialisation de la BDD
db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    return "Bienvenue sur le site d'enchères !"

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        motdepasse = request.form['motdepasse']

        existing_user = Utilisateur.query.filter_by(email=email).first()
        if existing_user:
            return "Cet email est déjà utilisé."

        nouvel_utilisateur = Utilisateur(
            nom=nom,
            email=email,
            motdepasse=motdepasse,
            nbjetons=5,
            role='client'
        )
        db.session.add(nouvel_utilisateur)
        db.session.commit()

        return redirect(url_for('index'))

    return render_template('register.html')

if __name__ == '__main__':
    app.run(debug=True)
