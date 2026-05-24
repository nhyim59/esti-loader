"""
표준공종코드 매핑 — 품명+규격 기반 fuzzy matching
sentence-transformers 임베딩 사용, 온프레미스 모델만 사용 (PRD 보안 요구사항)
"""
from __future__ import annotations
import numpy as np
from typing import Optional
from sqlalchemy.orm import Session
from ..models import ItemMaster, CodeMapping

_model = None
_item_embeddings: Optional[np.ndarray] = None
_item_ids: list[int] = []
_item_codes: list[str] = []


def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer("snunlp/KR-SBERT-V40K-klueNLI-augSTS")
        except Exception:
            _model = None
    return _model


def _build_index(db: Session):
    global _item_embeddings, _item_ids, _item_codes
    model = _get_model()
    if model is None:
        return

    items = db.query(ItemMaster).all()
    if not items:
        return

    texts = [f"{it.item_name} {it.spec or ''} {it.category} {it.subcategory}" for it in items]
    _item_ids = [it.id for it in items]
    _item_codes = [it.std_code for it in items]
    _item_embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def map_code(raw_name: str, raw_spec: Optional[str], db: Session, threshold: float = 0.65) -> Optional[tuple[int, float]]:
    """(std_code_id, similarity_score) 반환, threshold 미달 시 None"""
    # 기존 매핑 이력 우선 조회
    existing = db.query(CodeMapping).filter(
        CodeMapping.raw_name == raw_name,
        CodeMapping.raw_spec == raw_spec,
    ).order_by(CodeMapping.similarity_score.desc()).first()
    if existing and existing.similarity_score >= threshold:
        return existing.std_code_id, existing.similarity_score

    model = _get_model()
    if model is None or _item_embeddings is None:
        _build_index(db)
    if _item_embeddings is None:
        return None

    query = f"{raw_name} {raw_spec or ''}"
    q_emb = model.encode([query], normalize_embeddings=True)[0]
    scores = np.dot(_item_embeddings, q_emb)
    best_idx = int(np.argmax(scores))
    best_score = float(scores[best_idx])

    if best_score < threshold:
        return None

    std_code_id = _item_ids[best_idx]

    # 매핑 이력 저장
    db.add(CodeMapping(
        raw_name=raw_name,
        raw_spec=raw_spec,
        std_code_id=std_code_id,
        similarity_score=round(best_score, 4),
    ))
    db.commit()

    return std_code_id, best_score


def rebuild_index(db: Session):
    global _item_embeddings
    _item_embeddings = None
    _build_index(db)
