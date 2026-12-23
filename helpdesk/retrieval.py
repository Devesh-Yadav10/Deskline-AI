"""Small local vector store. Explicit hashed bag-of-words embeddings avoid downloads."""
import hashlib
import json
import math
import re
from functools import lru_cache
import chromadb
from .config import ROOT

DIM = 512
STOP = set("a an and are as at be can could do does for from how i if in is it me my of on or please so that the this to up was we what when where which who will with would you your policy policies company employees employee get".split())
ALIASES = {"vacations":"vacation", "holidays":"holiday", "leaves":"leave", "days":"day", "expenses":"expense", "claims":"claim", "receipts":"receipt", "forgotten":"forgot", "passwords":"password", "applications":"application", "devices":"device", "working":"work", "remotely":"remote", "resetting":"reset", "lost":"lost", "installing":"install", "reimbursements":"reimbursement", "certificates":"certificate"}

def tokens(text):
    return [ALIASES.get(t,t) for t in re.findall(r"[a-z0-9]+",text.lower()) if t not in STOP]

def embed(text: str) -> list[float]:
    vector = [0.0] * DIM
    for word in set(tokens(text)):
        n = int.from_bytes(hashlib.blake2b(word.encode(), digest_size=8).digest(), "big")
        vector[n % DIM] += 1.0
    magnitude = math.sqrt(sum(x*x for x in vector))
    return [x/magnitude for x in vector] if magnitude else vector

@lru_cache(maxsize=1)
def collection():
    records = json.loads((ROOT / "policies/handbook.json").read_text())
    # Ephemeral DB rebuilt at startup; no model/network call.
    db = chromadb.EphemeralClient()
    c = db.get_or_create_collection("helpdesk_policies", metadata={"hnsw:space":"cosine"})
    c.upsert(ids=[r["id"] for r in records],
             documents=[r["text"] for r in records],
             embeddings=[embed(r["title"]+" "+r["terms"]+" "+r["text"]) for r in records],
             metadatas=[{k:r[k] for k in ("title","document","section","terms")} for r in records])
    return c

def retrieve(question: str, limit: int = 3) -> list[dict]:
    query_tokens = set(tokens(question))
    if not query_tokens:
        return []
    c = collection()
    result = c.query(query_embeddings=[embed(question)], n_results=min(limit, c.count()),
                     include=["documents","metadatas","distances"])
    items = []
    for pid, content, meta, dist in zip(result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]):
        similarity = 1-float(dist)
        overlap = query_tokens & set(tokens(meta["terms"]+" "+meta["title"]))
        if similarity >= 0.09 and overlap:
            items.append({"id":pid, "text":content, "title":meta["title"],
                          "document":meta["document"],"section":meta["section"],
                          "score": round(similarity,3), "overlap":len(overlap)})
    return sorted(items,key=lambda d:(-d["overlap"],-d["score"]))
