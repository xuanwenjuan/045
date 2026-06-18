from elasticsearch import Elasticsearch
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class ElasticsearchClient:
    def __init__(self):
        self.client = None
        self._connect()
        self._create_indices()

    def _connect(self):
        try:
            self.client = Elasticsearch(settings.ELASTICSEARCH_URL)
            if self.client.ping():
                logger.info("Connected to Elasticsearch successfully")
            else:
                logger.warning("Failed to connect to Elasticsearch")
        except Exception as e:
            logger.error(f"Error connecting to Elasticsearch: {e}")
            self.client = None

    def _create_indices(self):
        if not self.client:
            return

        training_logs_mapping = {
            "mappings": {
                "properties": {
                    "timestamp": {"type": "date"},
                    "level": {"type": "keyword"},
                    "source": {"type": "keyword"},
                    "message": {"type": "text"},
                    "round_number": {"type": "integer"},
                    "center_id": {"type": "keyword"},
                    "details": {"type": "object", "dynamic": True}
                }
            }
        }

        aggregation_records_mapping = {
            "mappings": {
                "properties": {
                    "timestamp": {"type": "date"},
                    "round_number": {"type": "integer"},
                    "participating_centers": {"type": "keyword"},
                    "aggregation_weights": {"type": "object"},
                    "global_accuracy": {"type": "float"},
                    "processing_time_ms": {"type": "integer"}
                }
            }
        }

        try:
            if not self.client.indices.exists(index="training_logs"):
                self.client.indices.create(index="training_logs", body=training_logs_mapping)
                logger.info("Created training_logs index")

            if not self.client.indices.exists(index="aggregation_records"):
                self.client.indices.create(index="aggregation_records", body=aggregation_records_mapping)
                logger.info("Created aggregation_records index")
        except Exception as e:
            logger.error(f"Error creating indices: {e}")

    def log_training_event(
        self,
        level: str,
        source: str,
        message: str,
        round_number: Optional[int] = None,
        center_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        if not self.client:
            logger.debug(f"ES unavailable - Log: [{level}] {source}: {message}")
            return

        doc = {
            "timestamp": datetime.utcnow(),
            "level": level,
            "source": source,
            "message": message,
        }

        if round_number is not None:
            doc["round_number"] = round_number
        if center_id is not None:
            doc["center_id"] = center_id
        if details is not None:
            doc["details"] = details

        try:
            self.client.index(index="training_logs", body=doc)
        except Exception as e:
            logger.error(f"Error logging to Elasticsearch: {e}")

    def log_aggregation_record(
        self,
        round_number: int,
        participating_centers: List[str],
        aggregation_weights: Dict[str, float],
        global_accuracy: float,
        processing_time_ms: int
    ):
        if not self.client:
            logger.debug(f"ES unavailable - Aggregation record for round {round_number}")
            return

        doc = {
            "timestamp": datetime.utcnow(),
            "round_number": round_number,
            "participating_centers": participating_centers,
            "aggregation_weights": aggregation_weights,
            "global_accuracy": global_accuracy,
            "processing_time_ms": processing_time_ms
        }

        try:
            self.client.index(index="aggregation_records", body=doc)
        except Exception as e:
            logger.error(f"Error logging aggregation record: {e}")

    def search_logs(
        self,
        query: Optional[str] = None,
        level: Optional[str] = None,
        source: Optional[str] = None,
        center_id: Optional[str] = None,
        round_number: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        page: int = 0,
        size: int = 50
    ) -> Dict[str, Any]:
        if not self.client:
            return {"total": 0, "logs": []}

        es_query = {"bool": {"must": []}}

        if query:
            es_query["bool"]["must"].append({
                "match": {"message": query}
            })

        if level:
            es_query["bool"]["must"].append({
                "term": {"level": level}
            })

        if source:
            es_query["bool"]["must"].append({
                "term": {"source": source}
            })

        if center_id:
            es_query["bool"]["must"].append({
                "term": {"center_id": center_id}
            })

        if round_number is not None:
            es_query["bool"]["must"].append({
                "term": {"round_number": round_number}
            })

        if start_time or end_time:
            range_query = {}
            if start_time:
                range_query["gte"] = start_time
            if end_time:
                range_query["lte"] = end_time
            es_query["bool"]["must"].append({"range": {"timestamp": range_query}})

        if not es_query["bool"]["must"]:
            es_query = {"match_all": {}}

        try:
            result = self.client.search(
                index="training_logs",
                query=es_query,
                from_=page * size,
                size=size,
                sort=[{"timestamp": {"order": "desc"}}]
            )

            logs = []
            for hit in result["hits"]["hits"]:
                source_data = hit["_source"]
                logs.append({
                    "timestamp": source_data.get("timestamp"),
                    "level": source_data.get("level"),
                    "source": source_data.get("source"),
                    "message": source_data.get("message"),
                    "round_number": source_data.get("round_number"),
                    "center_id": source_data.get("center_id"),
                    "details": source_data.get("details")
                })

            return {
                "total": result["hits"]["total"]["value"],
                "logs": logs
            }
        except Exception as e:
            logger.error(f"Error searching logs: {e}")
            return {"total": 0, "logs": []}

    def search_aggregation_records(
        self,
        round_number: Optional[int] = None,
        page: int = 0,
        size: int = 50
    ) -> Dict[str, Any]:
        if not self.client:
            return {"total": 0, "records": []}

        es_query = {"match_all": {}}

        if round_number is not None:
            es_query = {"term": {"round_number": round_number}}

        try:
            result = self.client.search(
                index="aggregation_records",
                query=es_query,
                from_=page * size,
                size=size,
                sort=[{"timestamp": {"order": "desc"}}]
            )

            records = []
            for hit in result["hits"]["hits"]:
                source_data = hit["_source"]
                records.append(source_data)

            return {
                "total": result["hits"]["total"]["value"],
                "records": records
            }
        except Exception as e:
            logger.error(f"Error searching aggregation records: {e}")
            return {"total": 0, "records": []}


es_client = ElasticsearchClient()
