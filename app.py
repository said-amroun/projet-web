from flask import Flask, render_template, request, redirect, url_for, session
from models import db, Utilisateur, Enchere, Produit, PrixPropose, Jeton
from datetime import datetime
from models import db, Utilisateur, Enchere, Produit, PrixPropose, Jeton, Favori


app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///base.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'une_clé_secrète_à_changer'

db.init_app(app)

# Fonctions d'aide pour la sécurité
def est_admin():
    if 'utilisateur_id' in session:
        user = Utilisateur.query.get(session['utilisateur_id'])
        return user and user.role == 'admin'
    return False

def est_client():
    if 'utilisateur_id' in session:
        user = Utilisateur.query.get(session['utilisateur_id'])
        return user and user.role == 'client'
    return False

with app.app_context():
    db.create_all()

    if not Jeton.query.first():
        packs = [
            (5, 2),   # 5 jetons pour 2 €
            (10, 3),  # 10 jetons pour 3 €
            (20, 5),  # 20 jetons pour 5 €
        ]
        for nbjeton, prix in packs:
            db.session.add(Jeton(nbjeton=nbjeton, prix=prix))
        db.session.commit()


    if not Produit.query.first():
        produits = [
            ("Casque Bluetooth", "Casque audio sans fil avec réduction de bruit", 129, 2025, 4, 30, 2025, 5, 10, 2),
            ("Montre connectée", "Montre avec suivi de santé et notifications", 89.99, 2025, 5, 1, 2025, 5, 11, 3),
            ("Smartphone Android", "Smartphone 128 Go, écran AMOLED, triple caméra", 399, 2025, 5, 2, 2025, 5, 12, 4),
            ("Enceinte Bluetooth", "Enceinte portable étanche avec basses puissantes", 59.90, 2025, 5, 3, 2025, 5, 13, 1),
            ("Clavier mécanique RGB", "Clavier gamer avec rétroéclairage personnalisable", 79.50, 2025, 5, 4, 2025, 5, 14, 2),
        ]
        for nom, desc, val, y1, m1, d1, y2, m2, d2, jetons in produits:
            p = Produit(nom_produit=nom, description=desc, valeur_initiale=val)
            db.session.add(p)
            db.session.commit()
            e = Enchere(date_debut=datetime(y1, m1, d1), date_fin=datetime(y2, m2, d2), id_produit=p.id_produit, jeton_requis=jetons)
            db.session.add(e)
        db.session.commit()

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

        nouvel_utilisateur = Utilisateur(nom=nom, email=email, motdepasse=motdepasse, nbjetons=5, role='client')
        db.session.add(nouvel_utilisateur)
        db.session.commit()

        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        motdepasse = request.form['motdepasse']

        user = Utilisateur.query.filter_by(email=email, motdepasse=motdepasse).first()
        if user:
            session['utilisateur_id'] = user.id_utilisateur
            session['utilisateur_nom'] = user.nom
            return redirect(url_for('dashboard'))
        else:
            return "Email ou mot de passe incorrect"

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'utilisateur_id' in session:
        utilisateur = Utilisateur.query.get(session['utilisateur_id'])
        return render_template('dashboard.html', utilisateur=utilisateur)
    else:
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/encheres')
def afficher_encheres():
    if 'utilisateur_id' not in session:
        return redirect(url_for('login'))

    filtre = request.args.get('filtre', 'toutes')

    encheres = Enchere.query.join(Produit).add_columns(
        Enchere.id_enchere,
        Enchere.date_debut,
        Enchere.date_fin,
        Enchere.jeton_requis,
        Produit.nom_produit,
        Produit.description,
        Produit.valeur_initiale,
        Produit.id_produit
    ).all()

    infos = []
    now = datetime.now().date()

    favoris_ids = []
    if 'utilisateur_id' in session:
        favoris = Favori.query.filter_by(id_utilisateur=session['utilisateur_id']).all()
        favoris_ids = [f.id_enchere for f in favoris]

    for enchere_row in encheres:
        enchere = enchere_row[0]
        date_fin = enchere.date_fin.date() if isinstance(enchere.date_fin, datetime) else enchere.date_fin
        enchere_terminee = now > date_fin

        if (filtre == "actives" and enchere_terminee) or (filtre == "terminees" and not enchere_terminee):
            continue

        produit = {
            'id_enchere': enchere_row.id_enchere,
            'nom_produit': enchere_row.nom_produit,
            'description': enchere_row.description,
            'valeur_initiale': enchere_row.valeur_initiale,
            'date_debut': enchere_row.date_debut,
            'date_fin': enchere_row.date_fin,
            'jeton_requis': enchere_row.jeton_requis,
            'terminee': enchere_terminee,
            'est_favori': enchere.id_enchere in favoris_ids
        }

        meilleure_mise = db.session.query(PrixPropose).filter_by(
            id_enchere=enchere.id_enchere
        ).order_by(PrixPropose.montant.desc()).first()

        produit['gagnant'] = Utilisateur.query.get(meilleure_mise.id_utilisateur).nom if enchere_terminee and meilleure_mise else None
        produit['meilleure_mise'] = meilleure_mise.montant if meilleure_mise else None

        infos.append(produit)

    return render_template('encheres.html', encheres=infos, filtre=filtre)



@app.route('/encheres/<int:enchere_id>', methods=['GET', 'POST'])
def miser(enchere_id):
    if not est_client():
        return "Accès réservé aux clients.", 403

    enchere = Enchere.query.get_or_404(enchere_id)
    produit = Produit.query.get(enchere.id_produit)
    utilisateur = Utilisateur.query.get(session['utilisateur_id'])

    if enchere.date_fin is None:
        return "Erreur : cette enchère n’a pas de date de fin."

    enchere_terminee = datetime.now().date() > enchere.date_fin

    meilleure_mise = db.session.query(PrixPropose).filter_by(
        id_enchere=enchere.id_enchere
    ).order_by(PrixPropose.montant.desc()).first()

    meilleur_nom = Utilisateur.query.get(meilleure_mise.id_utilisateur).nom if meilleure_mise else None

    nom_gagnant = meilleur_nom if enchere_terminee and meilleure_mise else None
    montant_gagnant = meilleure_mise.montant if enchere_terminee and meilleure_mise else None

    # nouveau : récupère la valeur passée après redirection
    success = request.args.get('success')

    if request.method == 'POST':
        if enchere_terminee:
            return "L'enchère est terminée, vous ne pouvez plus miser."
        montant = float(request.form['montant'])
        if utilisateur.nbjetons < enchere.jeton_requis:
            return "Pas assez de jetons pour miser."
        proposition = PrixPropose(
            montant=montant,
            id_utilisateur=utilisateur.id_utilisateur,
            id_enchere=enchere.id_enchere,
            date_heure_proposition=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        db.session.add(proposition)
        utilisateur.nbjetons -= enchere.jeton_requis
        db.session.commit()

        # nouvelle redirection avec message
        return redirect(url_for('miser', enchere_id=enchere.id_enchere, success=montant))

    return render_template(
        'miser.html',
        enchere=enchere,
        produit=produit,
        utilisateur=utilisateur,
        meilleure_mise=meilleure_mise,
        meilleur_nom=meilleur_nom,
        enchere_terminee=enchere_terminee,
        nom_gagnant=nom_gagnant,
        montant_gagnant=montant_gagnant,
        success=success
    )


@app.route('/mes-mises')
def mes_mises():
    if not est_client():
        return redirect(url_for('login'))

    utilisateur_id = session['utilisateur_id']
    mises = db.session.query(
        PrixPropose.montant,
        PrixPropose.date_heure_proposition,
        Produit.nom_produit
    ).join(
        Enchere, PrixPropose.id_enchere == Enchere.id_enchere
    ).join(
        Produit, Enchere.id_produit == Produit.id_produit
    ).filter(
        PrixPropose.id_utilisateur == utilisateur_id
    ).all()

    return render_template('mes_mises.html', mises=mises)

@app.route('/acheter-jetons', methods=['GET', 'POST'])
def acheter_jetons():
    if not est_client():
        return redirect(url_for('login'))

    utilisateur = Utilisateur.query.get(session['utilisateur_id'])
    packs = Jeton.query.all()
    message = None

    if request.method == 'POST':
        pack_id = int(request.form['pack_id'])
        pack = Jeton.query.get(pack_id)
        if not pack:
            return "Pack invalide"

        utilisateur.nbjetons += pack.nbjeton
        db.session.commit()
        message = f"✅ Vous avez acheté {pack.nbjeton} jetons pour {pack.prix} €."

    return render_template('acheter_jetons.html', utilisateur=utilisateur, packs=packs, message=message)


@app.route('/classement')
def classement():
    if 'utilisateur_id' not in session:
        return redirect(url_for('login'))

    resultats = db.session.query(
        Utilisateur.nom,
        db.func.sum(PrixPropose.montant).label('total_mises')
    ).join(
        PrixPropose, Utilisateur.id_utilisateur == PrixPropose.id_utilisateur
    ).group_by(
        Utilisateur.nom
    ).order_by(
        db.desc('total_mises')
    ).all()

    return render_template('classement.html', resultats=resultats)

@app.route('/creer-enchere', methods=['GET', 'POST'])
def creer_enchere():
    if not est_admin():
        return "Accès réservé aux administrateurs.", 403

    if request.method == 'POST':
        nom = request.form['nom']
        description = request.form['description']
        valeur = float(request.form['valeur'])
        date_debut = datetime.strptime(request.form['date_debut'], '%Y-%m-%d')
        date_fin = datetime.strptime(request.form['date_fin'], '%Y-%m-%d')
        jetons = int(request.form['jetons'])

        produit = Produit(nom_produit=nom, description=description, valeur_initiale=valeur)
        db.session.add(produit)
        db.session.commit()

        enchere = Enchere(date_debut=date_debut, date_fin=date_fin, id_produit=produit.id_produit, jeton_requis=jetons)
        db.session.add(enchere)
        db.session.commit()

        return redirect(url_for('afficher_encheres'))

    return render_template('creer_enchere.html')

@app.route('/admin/utilisateurs', methods=['GET', 'POST'])
def liste_utilisateurs():
    if not est_admin():
        return redirect(url_for('login'))

    if request.method == 'POST':
        user_id = int(request.form['user_id'])
        target = Utilisateur.query.get(user_id)
        if target:
            target.role = 'admin' if target.role == 'client' else 'client'
            db.session.commit()

    utilisateurs = Utilisateur.query.all()
    return render_template('admin_utilisateurs.html', utilisateurs=utilisateurs)

@app.route('/mes-gains')
def mes_gains():
    if not est_client():
        return redirect(url_for('login'))

    utilisateur_id = session['utilisateur_id']

    # Sous-requête pour trouver la meilleure mise par enchère
    sous_requete = db.session.query(
        PrixPropose.id_enchere,
        db.func.max(PrixPropose.montant).label('meilleur_montant')
    ).group_by(PrixPropose.id_enchere).subquery()

    # Lister les enchères gagnées par l'utilisateur
    gains = db.session.query(
        Produit.nom_produit,
        PrixPropose.montant,
        Enchere.date_fin
    ).join(Enchere, PrixPropose.id_enchere == Enchere.id_enchere
    ).join(Produit, Enchere.id_produit == Produit.id_produit
    ).join(sous_requete, db.and_(
        PrixPropose.id_enchere == sous_requete.c.id_enchere,
        PrixPropose.montant == sous_requete.c.meilleur_montant
    )).filter(PrixPropose.id_utilisateur == utilisateur_id
    ).filter(Enchere.date_fin < datetime.now()
    ).all()

    return render_template('mes_gains.html', gains=gains)

@app.route('/test-enchere')
def test_enchere():
    from datetime import datetime, timedelta

    produit = Produit(
        nom_produit="Objet de test",
        description="Produit factice pour test",
        valeur_initiale=1
    )
    db.session.add(produit)
    db.session.commit()

    maintenant = datetime.now()
    enchere = Enchere(
        date_debut=maintenant.date(),
        date_fin=(maintenant + timedelta(minutes=1)).date(),  # Fin dans 1 minute
        id_produit=produit.id_produit,
        jeton_requis=1
    )
    db.session.add(enchere)
    db.session.commit()

    return f"✅ Enchère de test créée avec l'ID {enchere.id_enchere}. Tu peux y accéder via /encheres/{enchere.id_enchere}"

@app.route('/ajouter-favori/<int:enchere_id>')
def ajouter_favori(enchere_id):
    if not est_client():
        return redirect(url_for('login'))

    utilisateur_id = session['utilisateur_id']

    # Vérifie si l'enchère est déjà dans les favoris
    deja_favori = Favori.query.filter_by(id_utilisateur=utilisateur_id, id_enchere=enchere_id).first()
    if not deja_favori:
        favori = Favori(id_utilisateur=utilisateur_id, id_enchere=enchere_id)
        db.session.add(favori)
        db.session.commit()

    return redirect(url_for('afficher_encheres'))

@app.route('/mes-favoris')
def mes_favoris():
    if not est_client():
        return redirect(url_for('login'))

    utilisateur_id = session['utilisateur_id']
    favoris = Favori.query.filter_by(id_utilisateur=utilisateur_id).all()

    encheres = []
    for fav in favoris:
        enchere = Enchere.query.get(fav.id_enchere)
        produit = Produit.query.get(enchere.id_produit)
        encheres.append((enchere, produit))

    return render_template('mes_favoris.html', encheres=encheres)

@app.route('/retirer-favori/<int:enchere_id>')
def retirer_favori(enchere_id):
    if not est_client():
        return redirect(url_for('login'))

    utilisateur_id = session['utilisateur_id']
    favori = Favori.query.filter_by(id_utilisateur=utilisateur_id, id_enchere=enchere_id).first()

    if favori:
        db.session.delete(favori)
        db.session.commit()

    return redirect(url_for('mes_favoris'))


if __name__ == '__main__':
    app.run(debug=True)
