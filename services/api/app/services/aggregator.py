from datetime import date, datetime
from sqlalchemy.orm import Session

from app.models.postgres_models import Document
from app.db.mongo import (
    images_raw_collection,
    ocr_results_collection,
    classified_documents_collection,
)


def _serialize_decimal(value):
    if value is None:
        return None
    return float(value)


def _serialize_date(value):
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)


def _clean_mongo_doc(doc):
    if not doc:
        return None
    cleaned = {}
    for key, value in doc.items():
        if key == "_id":
            cleaned[key] = str(value)
        elif isinstance(value, (date, datetime)):
            cleaned[key] = value.isoformat()
        else:
            cleaned[key] = value
    return cleaned


def _build_sql_details(document: Document):
    if document.type_document == "facture" and document.facture:
        return {
            "total_ht": _serialize_decimal(document.facture.total_ht),
            "montant_tva": _serialize_decimal(document.facture.montant_tva),
            "total_ttc": _serialize_decimal(document.facture.total_ttc),
            "statut": document.facture.statut,
        }

    if document.type_document == "devis" and document.devis:
        return {
            "validite_jours": document.devis.validite_jours,
            "total_ht": _serialize_decimal(document.devis.total_ht),
            "total_ttc": _serialize_decimal(document.devis.total_ttc),
            "est_signe": document.devis.est_signe,
            "date_signature": _serialize_date(document.devis.date_signature),
            "statut": document.devis.statut,
        }

    if document.type_document == "kbis" and document.kbis:
        return {
            "greffe": document.kbis.greffe,
            "numero_gestion": document.kbis.numero_gestion,
            "forme_juridique": document.kbis.forme_juridique,
            "capital": document.kbis.capital,
        }

    if document.type_document == "avis_sirene" and document.avis_sirene:
        return {
            "code_ape": document.avis_sirene.code_ape,
            "activite_principale": document.avis_sirene.activite_principale,
            "date_immatriculation": _serialize_date(document.avis_sirene.date_immatriculation),
        }

    if document.type_document == "attestation_urssaf" and document.attestation_urssaf:
        return {
            "code_securite": document.attestation_urssaf.code_securite,
            "compte_urssaf": document.attestation_urssaf.compte_urssaf,
            "date_fin_validite": _serialize_date(document.attestation_urssaf.date_fin_validite),
        }

    if document.type_document == "rib" and document.rib:
        return {
            "banque": document.rib.banque,
            "code_banque": document.rib.code_banque,
            "code_guichet": document.rib.code_guichet,
            "numero_compte": document.rib.numero_compte,
            "cle_rib": document.rib.cle_rib,
            "iban": document.rib.iban,
            "bic": document.rib.bic,
            "domiciliation": document.rib.domiciliation,
        }

    return {}


def _build_validations(document: Document, mongo_classification: dict | None):
    validations = []

    if document.type_document == "facture" and document.facture:
        expected_ttc = float(document.facture.total_ht) + float(document.facture.montant_tva)
        actual_ttc = float(document.facture.total_ttc)

        validations.append({
            "rule_name": "coherence_ttc",
            "is_valid": round(expected_ttc, 2) == round(actual_ttc, 2),
            "message": (
                "Le total TTC est cohérent avec HT + TVA."
                if round(expected_ttc, 2) == round(actual_ttc, 2)
                else "Le total TTC n'est pas cohérent avec HT + TVA."
            ),
        })

    if document.type_document == "attestation_urssaf" and document.attestation_urssaf:
        expired = document.attestation_urssaf.date_fin_validite < date.today()
        validations.append({
            "rule_name": "date_validite_urssaf",
            "is_valid": not expired,
            "message": "Attestation URSSAF valide." if not expired else "Attestation URSSAF expirée.",
        })

    if document.emetteur and document.emetteur.type_entite == "B2B":
        has_siret = bool(document.emetteur.siret)
        validations.append({
            "rule_name": "presence_siret_emetteur",
            "is_valid": has_siret,
            "message": "SIRET émetteur présent." if has_siret else "SIRET émetteur absent.",
        })

    if mongo_classification:
        predicted_label = mongo_classification.get("predicted_label")
        if predicted_label:
            is_same = predicted_label.lower() == document.label_classification.lower()
            validations.append({
                "rule_name": "coherence_classification",
                "is_valid": is_same,
                "message": (
                    "La classification Mongo est cohérente avec PostgreSQL."
                    if is_same
                    else "La classification Mongo diffère de la classification PostgreSQL."
                ),
            })

    return validations


def _safe_mongo_fetch(document):
    mongo_raw = None
    mongo_ocr = None
    mongo_classification = None

    if not document.mongodb_raw_id:
        return mongo_raw, mongo_ocr, mongo_classification

    try:
        mongo_raw = images_raw_collection.find_one({"_id": document.mongodb_raw_id})
        mongo_ocr = ocr_results_collection.find_one({"mongodb_raw_id": document.mongodb_raw_id})
        mongo_classification = classified_documents_collection.find_one({"mongodb_raw_id": document.mongodb_raw_id})
    except Exception:
        mongo_raw = None
        mongo_ocr = None
        mongo_classification = None

    return (
        _clean_mongo_doc(mongo_raw),
        _clean_mongo_doc(mongo_ocr),
        _clean_mongo_doc(mongo_classification),
    )


def get_document_detail(db: Session, document_id: int):
    document = db.query(Document).filter(Document.id_document == document_id).first()
    if not document:
        return None

    mongo_raw, mongo_ocr, mongo_classification = _safe_mongo_fetch(document)

    lignes = [
        {
            "id_ligne": ligne.id_ligne,
            "designation": ligne.designation,
            "quantite": ligne.quantite,
            "prix_unitaire_ht": float(ligne.prix_unitaire_ht),
            "sous_total_ht": float(ligne.sous_total_ht),
        }
        for ligne in document.lignes_transaction
    ]

    return {
        "id_document": document.id_document,
        "numero_document": document.numero_document,
        "type_document": document.type_document,
        "label_classification": document.label_classification,
        "mongodb_raw_id": document.mongodb_raw_id,
        "date_emission": document.date_emission.isoformat(),
        "date_integration": _serialize_date(document.date_integration),
        "emetteur": {
            "id_entite": document.emetteur.id_entite,
            "nom": document.emetteur.nom,
            "prenom": document.emetteur.prenom,
            "siret": document.emetteur.siret,
            "type_entite": document.emetteur.type_entite,
        },
        "client": (
            {
                "id_entite": document.client.id_entite,
                "nom": document.client.nom,
                "prenom": document.client.prenom,
                "siret": document.client.siret,
                "type_entite": document.client.type_entite,
            }
            if document.client else None
        ),
        "sql_details": _build_sql_details(document),
        "lignes_transaction": lignes,
        "mongo_raw": mongo_raw,
        "mongo_ocr": mongo_ocr,
        "mongo_classification": mongo_classification,
        "validations": _build_validations(document, mongo_classification),
    }