"""Database persistence layer: MongoDB Atlas when configured, local JSON fallback otherwise.

This keeps the project production-ready for MongoDB Atlas deployment while
allowing zero-config local execution for solo developers and hackathon judges.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Optional

from app.config import LOCAL_STORE_PATH, MONGODB_DB_NAME, MONGODB_URI

_lock = threading.Lock()


class CampaignRepository:
    def __init__(self) -> None:
        self._mongo_collection = None
        self.backend_type = "local_json"
        self._init_storage()

    def _init_storage(self) -> None:
        if MONGODB_URI:
            try:
                from pymongo import MongoClient

                client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000)
                client.admin.command("ping")
                db = client[MONGODB_DB_NAME]
                self._mongo_collection = db["campaigns"]
                self.backend_type = "mongodb"
                return
            except Exception as exc:
                print(
                    f"[DB] MongoDB unavailable ({exc}). Falling back to local JSON store."
                )
        LOCAL_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not LOCAL_STORE_PATH.exists():
            LOCAL_STORE_PATH.write_text("{}", encoding="utf-8")

    def _read_local(self) -> dict[str, dict[str, Any]]:
        try:
            raw = LOCAL_STORE_PATH.read_text(encoding="utf-8")
            data = json.loads(raw) if raw.strip() else {}
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write_local(self, data: dict[str, dict[str, Any]]) -> None:
        LOCAL_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(str(LOCAL_STORE_PATH) + ".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(LOCAL_STORE_PATH)

    def save(self, campaign: dict[str, Any]) -> dict[str, Any]:
        cid = campaign["id"]
        if self._mongo_collection is not None:
            doc = dict(campaign)
            doc["_id"] = cid
            self._mongo_collection.replace_one({"_id": cid}, doc, upsert=True)
            return campaign
        with _lock:
            store = self._read_local()
            store[cid] = campaign
            self._write_local(store)
        return campaign

    def get(self, campaign_id: str) -> Optional[dict[str, Any]]:
        if self._mongo_collection is not None:
            doc = self._mongo_collection.find_one({"_id": campaign_id})
            if not doc:
                return None
            doc.pop("_id", None)
            return doc
        with _lock:
            store = self._read_local()
            return store.get(campaign_id)

    def list_all(self) -> list[dict[str, Any]]:
        if self._mongo_collection is not None:
            docs = list(self._mongo_collection.find().sort("updated_at", -1))
            for d in docs:
                d.pop("_id", None)
            return docs
        with _lock:
            store = self._read_local()
            items = list(store.values())
        items.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return items

    def delete(self, campaign_id: str) -> bool:
        if self._mongo_collection is not None:
            res = self._mongo_collection.delete_one({"_id": campaign_id})
            return res.deleted_count > 0
        with _lock:
            store = self._read_local()
            if campaign_id not in store:
                return False
            del store[campaign_id]
            self._write_local(store)
            return True


repo = CampaignRepository()
