from pymongo import MongoClient
from app.config import MONGO_URI, MONGO_DB, MONGO_COLLECTION

client = MongoClient(MONGO_URI)
mongo_db = client[MONGO_DB]

images_raw_collection = mongo_db[MONGO_COLLECTION]
ocr_results_collection = mongo_db["ocr_results"]
classified_documents_collection = mongo_db["classified_documents"]