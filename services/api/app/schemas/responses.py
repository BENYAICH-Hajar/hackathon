from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class EntiteMini(BaseModel):
    id_entite: int
    nom: str
    prenom: Optional[str] = None
    siret: Optional[str] = None
    type_entite: str

    model_config = ConfigDict(from_attributes=True)


class LigneTransactionResponse(BaseModel):
    id_ligne: int
    designation: str
    quantite: int
    prix_unitaire_ht: float
    sous_total_ht: float


class DocumentListItem(BaseModel):
    id_document: int
    numero_document: str
    type_document: str
    label_classification: str
    date_emission: str
    mongodb_raw_id: Optional[str] = None
    emetteur_nom: str
    client_nom: Optional[str] = None


class ValidationItem(BaseModel):
    rule_name: str
    is_valid: bool
    message: str


class DocumentDetailResponse(BaseModel):
    id_document: int
    numero_document: str
    type_document: str
    label_classification: str
    mongodb_raw_id: Optional[str] = None
    date_emission: str
    date_integration: str

    emetteur: EntiteMini
    client: Optional[EntiteMini] = None

    sql_details: Dict[str, Any] = Field(default_factory=dict)
    lignes_transaction: List[LigneTransactionResponse] = Field(default_factory=list)

    mongo_raw: Optional[Dict[str, Any]] = None
    mongo_ocr: Optional[Dict[str, Any]] = None
    mongo_classification: Optional[Dict[str, Any]] = None

    validations: List[ValidationItem] = Field(default_factory=list)