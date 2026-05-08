import os
import time
import logging
from typing import List, Optional, Dict, Any, Generator

from apify_client import ApifyClient
from apify_client.errors import ApifyApiError
from decouple import config as env_config


# -------------------------
# Configuration Class
# -------------------------

class ApifyConfig:
    def __init__(
        self,
        api_token: Any,
        actor_id: Any,
        timeout_secs: int = 300,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ):
        self.api_token = api_token
        self.actor_id = actor_id
        self.timeout_secs = timeout_secs
        self.max_retries = max_retries
        self.retry_delay = retry_delay


# -------------------------
# Input Model
# -------------------------

class SearchInput:
    def __init__(
        self,
        search_queries: List[str],
        type: str = "Video",
        upload_date: Optional[str] = None,
        duration: Optional[str] = None,
        sort_by: str = "Relevance",
        max_page: int = 1,
        country: str = "US",
    ):
        self.search_queries = search_queries
        self.type = type
        self.upload_date = upload_date
        self.duration = duration
        self.sort_by = sort_by
        self.max_page = max_page
        self.country = country

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "searchQueries": self.search_queries,
            "type": self.type,
            "sortBy": self.sort_by,
            "maxPage": self.max_page,
            "country": self.country,
        }

        if self.upload_date is not None:
            payload["uploadDate"] = self.upload_date

        if self.duration is not None:
            payload["duration"] = self.duration

        return payload


# -------------------------
# Logger Setup
# -------------------------

def setup_logger(name: str = "ApifySearchClient") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s - %(name)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


# -------------------------
# Core Client
# -------------------------

class ApifySearchClient:
    def __init__(self, config: ApifyConfig):
        self.config = config
        self.client = ApifyClient(config.api_token)
        self.logger = setup_logger()

    def _validate_input(self, search_input: SearchInput):
        if not search_input.search_queries:
            raise ValueError("search_queries must not be empty")
        if search_input.max_page <= 0:
            raise ValueError("max_page must be > 0")

    def _run_actor(self, input_payload: Dict[str, Any]) -> Dict[str, Any]:
        for attempt in range(1, self.config.max_retries + 1):
            try:
                self.logger.info(f"Running actor (attempt {attempt})...")
                run = self.client.actor(self.config.actor_id).call(
                    run_input=input_payload,
                    timeout_secs=self.config.timeout_secs,
                )

                if run is None:
                    raise ValueError("Actor returned None")

                self.logger.info("Actor run completed")
                return run

            except ApifyApiError as e:
                self.logger.error(f"Apify API error: {e}")
            except Exception as e:
                self.logger.error(f"Unexpected error: {e}")

            if attempt < self.config.max_retries:
                self.logger.info(f"Retrying in {self.config.retry_delay}s...")
                time.sleep(self.config.retry_delay)

        raise RuntimeError("Actor run failed after maximum retries")

    def _iterate_dataset(self, dataset_id: str) -> Generator[Dict[str, Any], None, None]:
        dataset = self.client.dataset(dataset_id)
        for item in dataset.iterate_items():
            yield item

    def search(self, search_input: SearchInput) -> List[Dict[str, Any]]:
        self._validate_input(search_input)

        payload = search_input.to_dict()
        run = self._run_actor(payload)

        dataset_id = run.get("defaultDatasetId")
        if not dataset_id:
            self.logger.warning("No dataset found")
            return []

        results = list(self._iterate_dataset(dataset_id))
        self.logger.info(f"Fetched {len(results)} results")
        return results

    def stream_search(self, search_input: SearchInput) -> Generator[Dict[str, Any], None, None]:
        self._validate_input(search_input)

        payload = search_input.to_dict()
        run = self._run_actor(payload)

        dataset_id = run.get("defaultDatasetId")
        if not dataset_id:
            self.logger.warning("No dataset found")
            return

        for item in self._iterate_dataset(dataset_id):
            yield item


# -------------------------
# Factory (Env-based)
# -------------------------

def create_client_from_env() -> ApifySearchClient:
    api_token = env_config("APIFY_API_TOKEN")
    actor_id = env_config("APIFY_ACTOR_ID")

    if not api_token or not actor_id:
        raise EnvironmentError("Missing APIFY_API_TOKEN or APIFY_ACTOR_ID")

    config = ApifyConfig(
        api_token=api_token,
        actor_id=actor_id,
        timeout_secs=int(os.getenv("APIFY_TIMEOUT", 300)),
        max_retries=int(os.getenv("APIFY_MAX_RETRIES", 3)),
        retry_delay=float(os.getenv("APIFY_RETRY_DELAY", 2)),
    )

    return ApifySearchClient(config)


# -------------------------
# Example Usage
# -------------------------

# if __name__ == "__main__":
#     client = create_client_from_env()

#     search_input = SearchInput(
#         search_queries=["مکس امینی"],
#         type="Video",
#         max_page=1,
#         country="US"
#     )

#     results = client.search(search_input)

#     for item in results:
#         print(item)