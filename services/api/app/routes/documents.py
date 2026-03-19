from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.postgres import get_db
from app.models.postgres_models import Document
from app.schemas.responses import DocumentListItem, DocumentDetailResponse, ValidationItem
from app.services.aggregator import get_document_detail

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentListItem])
def list_documents(db: Session = Depends(get_db)):
    documents = db.query(Document).all()

    result = []
    for doc in documents:
        result.append(
            DocumentListItem(
                id_document=doc.id_document,
                numero_document=doc.numero_document,
                type_document=doc.type_document,
                label_classification=doc.label_classification,
                date_emission=doc.date_emission.isoformat(),
                mongodb_raw_id=doc.mongodb_raw_id,
                emetteur_nom=doc.emetteur.nom,
                client_nom=doc.client.nom if doc.client else None,
            )
        )
    return result


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(document_id: int, db: Session = Depends(get_db)):
    data = get_document_detail(db, document_id)
    if not data:
        raise HTTPException(status_code=404, detail="Document introuvable")
    return data


@router.get("/{document_id}/validations", response_model=list[ValidationItem])
def get_document_validations(document_id: int, db: Session = Depends(get_db)):
    data = get_document_detail(db, document_id)
    if not data:
        raise HTTPException(status_code=404, detail="Document introuvable")
    return data["validations"]