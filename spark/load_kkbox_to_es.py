"""
Lightweight Real KKBox -> Elasticsearch Bulk Indexer (Only touches 'spotify_users' index)
Uses the exact explicit MultiField Mapping from spark_etl_process.py so Spring Boot & Vue 3
can run immediately against 50,000 genuine WSDM KKBox records.
"""

import json
import os
import time
import urllib.error
import urllib.request

import pandas as pd

ES_HOST = os.environ.get("ES_HOST", "http://localhost:9200")
ES_INDEX = "spotify_users"

ES_INDEX_MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "max_result_window": 100000,
    },
    "mappings": {
        "properties": {
            "user_id": {"type": "keyword"},
            "msno": {"type": "keyword"},
            "city": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "age": {"type": "integer"},
            "gender": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "registered_via": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "signup_date": {"type": "keyword"},
            "tenure_days": {"type": "integer"},
            "payment_plan_days": {"type": "integer"},
            "subscription_type": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "plan_list_price": {"type": "integer"},
            "actual_amount_paid": {"type": "integer"},
            "discount_amount": {"type": "integer"},
            "is_auto_renew": {"type": "integer"},
            "is_cancel": {"type": "integer"},
            "n_prev_churns": {"type": "integer"},
            "days_between_subs": {"type": "integer"},
            "survival_days": {"type": "integer"},
            "is_churn": {"type": "integer"},
            "subscription_status": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        }
    },
}


def recreate_index():
    url = f"{ES_HOST}/{ES_INDEX}"
    try:
        req = urllib.request.Request(url, method="DELETE")
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"Reset existing index '{ES_INDEX}': HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    data = json.dumps(ES_INDEX_MAPPING).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="PUT")
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Created index '{ES_INDEX}' with explicit 20-field KKBox mapping: HTTP {resp.status}")


def send_bulk(lines):
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    req = urllib.request.Request(
        f"{ES_HOST}/{ES_INDEX}/_bulk",
        data=payload,
        headers={"Content-Type": "application/x-ndjson"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        items = body.get("items", [])
        if body.get("errors"):
            failed = sum(1 for it in items if "error" in it.get("index", {}))
            return len(items) - failed, failed
        return len(items), 0


def main():
    t0 = time.time()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, "kkbox_real_user_behavior_50000_rows.csv")
    df = pd.read_csv(csv_path)
    df["user_id"] = df["user_id"].astype(str)
    print(f"Loaded {len(df):,} real KKBox records from {csv_path}")

    recreate_index()

    batch_size = 2500
    lines = []
    total_ok, total_err = 0, 0
    for rec in df.to_dict(orient="records"):
        lines.append(json.dumps({"index": {"_index": ES_INDEX, "_id": rec["user_id"]}}))
        lines.append(json.dumps(rec))
        if len(lines) >= batch_size * 2:
            ok, err = send_bulk(lines)
            total_ok += ok
            total_err += err
            lines = []
    if lines:
        ok, err = send_bulk(lines)
        total_ok += ok
        total_err += err

    req = urllib.request.Request(f"{ES_HOST}/{ES_INDEX}/_refresh", method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Refreshed '{ES_INDEX}': HTTP {resp.status}")

    print(f"Bulk indexing complete in {time.time() - t0:.2f}s: succeeded={total_ok:,}, failed={total_err}")


if __name__ == "__main__":
    main()
