from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Utilisateur(db.Model):
    __tablename__ = 'utilisateur'
    id_utilisateur = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50))
    email = db.Column(db.String(50), unique=True)
    motdepasse = db.Column(db.String(50))
    nbjetons = db.Column(db.Integer, default=5)
    role = db.Column(db.String(50))

    prix_proposes = db.relationship('PrixPropose', backref='utilisateur', lazy=True)


class Jeton(db.Model):
    __tablename__ = 'jeton'
    id_pack = db.Column(db.Integer, primary_key=True)
    nbjeton = db.Column(db.Integer)
    prix = db.Column(db.Integer)


class Produit(db.Model):
    __tablename__ = 'produit'
    id_produit = db.Column(db.Integer, primary_key=True)
    nom_produit = db.Column(db.String(50))
    description = db.Column(db.String(50))
    valeur_initiale = db.Column(db.Integer)

    encheres = db.relationship('Enchere', backref='produit', lazy=True)


class Enchere(db.Model):
    __tablename__ = 'enchere'
    id_enchere = db.Column(db.Integer, primary_key=True)
    date_debut = db.Column(db.Date)
    date_fin = db.Column(db.Date)
    id_produit = db.Column(db.Integer, db.ForeignKey('produit.id_produit'), nullable=False)
    jeton_requis = db.Column(db.Integer)
   
    prix_proposes = db.relationship('PrixPropose', backref='enchere', lazy=True)


class PrixPropose(db.Model):
    __tablename__ = 'prixpropose'
    id_proposition = db.Column(db.Integer, primary_key=True)
    montant = db.Column(db.Integer)
    id_utilisateur = db.Column(db.Integer, db.ForeignKey('utilisateur.id_utilisateur'), nullable=False)
    id_enchere = db.Column(db.Integer, db.ForeignKey('enchere.id_enchere'), nullable=False)
    date_heure_proposition = db.Column(db.String(50))

class Favori(db.Model):
    __tablename__ = 'favori'
    id_favori = db.Column(db.Integer, primary_key=True)
    id_utilisateur = db.Column(db.Integer, db.ForeignKey('utilisateur.id_utilisateur'), nullable=False)
    id_enchere = db.Column(db.Integer, db.ForeignKey('enchere.id_enchere'), nullable=False)

class AchatJeton(db.Model):
    __tablename__ = 'achat_jeton'
    id_achat = db.Column(db.Integer, primary_key=True)
    id_utilisateur = db.Column(db.Integer, db.ForeignKey('utilisateur.id_utilisateur'), nullable=False)
    nb_jetons = db.Column(db.Integer)
    prix_total = db.Column(db.Integer)
    date_achat = db.Column(db.String(50))  # ou db.DateTime si tu préfères
