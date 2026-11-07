r"""მარტივი MVP API — ფრონტი მიაკითხავს, მონაცემს უკვე-შენახული JSON-დან აბრუნებს.

გაშვება:
    .\.venv\Scripts\python.exe -m uvicorn api:app --reload

დოკუმენტაცია (ავტომატური): http://127.0.0.1:8000/docs
"""
import json
from contextlib import asynccontextmanager
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

import colors

# დეპლოიზე data/ (commit-ში), ლოკალურად output/ (სკრაპერის შედეგი) — რომელიც არსებობს
_ROOT = Path(__file__).parent
DATA_FILE = _ROOT / "data" / "all_materials.json"
_FALLBACK = _ROOT / "output" / "all_materials.json"

# --- მონაცემი მეხსიერებაში, გაშვებისას ერთხელ ---
_materials: list[dict] = []


def _load() -> None:
    """JSON-ის ჩატვირთვა + თითოეულს სტაბილური id მივანიჭოთ."""
    global _materials
    path = DATA_FILE if DATA_FILE.exists() else _FALLBACK
    if not path.exists():
        raise RuntimeError(
            f"ფაილი ვერ მოიძებნა: {DATA_FILE}. ჯერ გაუშვი: python main.py"
        )
    bundle = json.loads(path.read_text(encoding="utf-8"))
    items = bundle.get("materials", bundle if isinstance(bundle, list) else [])
    # კედლის ფერების კურირებული პალიტრა — თუ snapshot-ში არ არის, აქ ვამატებთ
    if not any(m.get("category") == colors.CATEGORY for m in items):
        items = items + colors.get_color_materials()
    for i, m in enumerate(items):
        m["id"] = f"{m.get('source')}-{m.get('sku') or i}"
    _materials = items


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load()
    print(f"ჩაიტვირთა {len(_materials)} მასალა")
    yield


app = FastAPI(title="Interior Materials API", version="0.1.0", lifespan=lifespan)

# CORS — MVP-სთვის ყველა origin (მერე ფრონტის დომენით შემოვზღუდავთ)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict:
    return {"status": "ok", "count": len(_materials)}


_IMG_HOSTS = ("https://nova.ge/", "https://www.domino.com.ge/")
_IMG_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"}


@app.get("/img")
def img_proxy(url: str = Query(..., description="nova/domino სურათის URL")) -> Response:
    """სურათის proxy — nova/domino-ს სურათებს CORS არ აქვთ, WebGL ტექსტურად
    ვერ იტვირთება. აქ server-side ვიღებთ და CORS-ით ვაბრუნებთ (middleware ამატებს)."""
    if not url.startswith(_IMG_HOSTS):
        raise HTTPException(status_code=400, detail="დაუშვებელი host")
    try:
        r = requests.get(url, headers=_IMG_UA, timeout=15)
        r.raise_for_status()
    except requests.RequestException:
        raise HTTPException(status_code=502, detail="სურათი ვერ ჩამოიტვირთა")
    content_type = r.headers.get("content-type", "")
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=502, detail="URL არ არის სურათი")
    return Response(
        content=r.content,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/colors")
def colors_list() -> list[dict]:
    """კედლის საღებავის ფერების პალიტრა — ფრონტის color picker-ისთვის."""
    return [m for m in _materials if m.get("category") == colors.CATEGORY]


@app.get("/categories")
def categories() -> list[dict]:
    """კატეგორიების სია რაოდენობებით — ფრონტის ფილტრის მენიუსთვის."""
    counts: dict[tuple, int] = {}
    for m in _materials:
        key = (m.get("source"), m.get("category"))
        counts[key] = counts.get(key, 0) + 1
    return [
        {"source": s, "category": c, "count": n}
        for (s, c), n in sorted(counts.items())
    ]


@app.get("/materials")
def list_materials(
    source: str | None = Query(None, description="nova ან domino"),
    category: str | None = Query(None, description="კატეგორიის slug"),
    q: str | None = Query(None, description="ძებნა სახელში"),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict:
    """მასალების სია ფილტრებით + pagination."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail="min_price > max_price")

    result = _materials

    if source:
        result = [m for m in result if m.get("source") == source]
    if category:
        result = [m for m in result if m.get("category") == category]
    if q:
        ql = q.lower()
        result = [m for m in result if ql in (m.get("name") or "").lower()]
    if min_price is not None:
        result = [m for m in result if (m.get("price") or 0) >= min_price]
    if max_price is not None:
        result = [m for m in result if (m.get("price") or 0) <= max_price]

    total = len(result)
    page = result[offset:offset + limit]
    return {"total": total, "limit": limit, "offset": offset, "items": page}


@app.get("/materials/{material_id}")
def get_material(material_id: str) -> dict:
    """ერთი მასალა id-ით."""
    for m in _materials:
        if m["id"] == material_id:
            return m
    raise HTTPException(status_code=404, detail="მასალა ვერ მოიძებნა")
