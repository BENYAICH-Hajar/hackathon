from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    DECIMAL
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.postgres import Base


class Utilisateur(Base):
    __tablename__ = "utilisateur"

    id_utilisateur = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    date_creation = Column(DateTime, server_default=func.now())


class Entite(Base):
    __tablename__ = "entite"

    id_entite = Column(Integer, primary_key=True, index=True)
    reference_metier = Column(String(50), unique=True, nullable=False)
    type_entite = Column(String(3), nullable=False)
    nom = Column(String(255), nullable=False)
    prenom = Column(String(100), nullable=True)
    siret = Column(String(14), unique=True, nullable=True)
    adresse = Column(Text, nullable=False)
    email = Column(String(255), nullable=True)
    telephone = Column(String(50), nullable=True)

    documents_emis = relationship(
        "Document",
        foreign_keys="Document.id_emetteur",
        back_populates="emetteur"
    )
    documents_clients = relationship(
        "Document",
        foreign_keys="Document.id_client",
        back_populates="client"
    )


class Document(Base):
    __tablename__ = "document"

    id_document = Column(Integer, primary_key=True, index=True)
    numero_document = Column(String(50), unique=True, nullable=False)
    type_document = Column(String(20), nullable=False)
    label_classification = Column(String(50), nullable=False)
    mongodb_raw_id = Column(String(24), nullable=True)

    id_emetteur = Column(Integer, ForeignKey("entite.id_entite"), nullable=False)
    id_client = Column(Integer, ForeignKey("entite.id_entite"), nullable=True)

    date_emission = Column(Date, nullable=False)
    date_integration = Column(DateTime, server_default=func.now())

    emetteur = relationship("Entite", foreign_keys=[id_emetteur], back_populates="documents_emis")
    client = relationship("Entite", foreign_keys=[id_client], back_populates="documents_clients")

    facture = relationship("Facture", uselist=False, back_populates="document")
    devis = relationship("Devis", uselist=False, back_populates="document")
    kbis = relationship("Kbis", uselist=False, back_populates="document")
    avis_sirene = relationship("AvisSirene", uselist=False, back_populates="document")
    attestation_urssaf = relationship("AttestationUrssaf", uselist=False, back_populates="document")
    rib = relationship("Rib", uselist=False, back_populates="document")
    lignes_transaction = relationship("LigneTransaction", back_populates="document")


class Facture(Base):
    __tablename__ = "facture"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    total_ht = Column(DECIMAL(12, 2), nullable=False)
    montant_tva = Column(DECIMAL(12, 2), nullable=False)
    total_ttc = Column(DECIMAL(12, 2), nullable=False)
    statut = Column(String(50), default="non payé")

    document = relationship("Document", back_populates="facture")


class Devis(Base):
    __tablename__ = "devis"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    validite_jours = Column(Integer, nullable=False)
    total_ht = Column(DECIMAL(12, 2), nullable=False)
    total_ttc = Column(DECIMAL(12, 2), nullable=False)
    est_signe = Column(Boolean, default=False)
    date_signature = Column(Date, nullable=True)
    statut = Column(String(50), default="à signer")

    document = relationship("Document", back_populates="devis")


class Kbis(Base):
    __tablename__ = "kbis"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    greffe = Column(String(100), nullable=False)
    numero_gestion = Column(String(50), nullable=False)
    forme_juridique = Column(String(20), nullable=False)
    capital = Column(String(50), nullable=False)

    document = relationship("Document", back_populates="kbis")


class AvisSirene(Base):
    __tablename__ = "avis_sirene"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    code_ape = Column(String(10), nullable=False)
    activite_principale = Column(Text, nullable=False)
    date_immatriculation = Column(Date, nullable=False)

    document = relationship("Document", back_populates="avis_sirene")


class AttestationUrssaf(Base):
    __tablename__ = "attestation_urssaf"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    code_securite = Column(String(50), unique=True, nullable=False)
    compte_urssaf = Column(String(50), nullable=False)
    date_fin_validite = Column(Date, nullable=False)

    document = relationship("Document", back_populates="attestation_urssaf")


class Rib(Base):
    __tablename__ = "rib"

    id_document = Column(Integer, ForeignKey("document.id_document"), primary_key=True)
    banque = Column(String(150), nullable=False)
    code_banque = Column(String(10), nullable=False)
    code_guichet = Column(String(10), nullable=False)
    numero_compte = Column(String(50), nullable=False)
    cle_rib = Column(String(5), nullable=False)
    iban = Column(String(34), unique=True, nullable=False)
    bic = Column(String(15), nullable=False)
    domiciliation = Column(Text, nullable=False)

    document = relationship("Document", back_populates="rib")


class LigneTransaction(Base):
    __tablename__ = "ligne_transaction"

    id_ligne = Column(Integer, primary_key=True, index=True)
    id_document = Column(Integer, ForeignKey("document.id_document"), nullable=False)
    designation = Column(Text, nullable=False)
    quantite = Column(Integer, nullable=False)
    prix_unitaire_ht = Column(DECIMAL(12, 2), nullable=False)
    sous_total_ht = Column(DECIMAL(12, 2), nullable=False)

    document = relationship("Document", back_populates="lignes_transaction")