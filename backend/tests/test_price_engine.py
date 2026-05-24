"""AI 단가 엔진 핵심 로직 테스트 — PRD 요구: 단가 엔진 ≥ 80% 커버리지"""
import pytest
from unittest.mock import MagicMock, patch
from app.services.price_engine import (
    _project_to_feature,
    _time_adjustment_factor,
    detect_anomaly,
    ANOMALY_THRESHOLD,
)
from app.models.project import FinishLevel, ProjectStatus


def make_project(**kwargs):
    p = MagicMock()
    p.id = kwargs.get("id", 1)
    p.region_code = kwargs.get("region_code", "서울")
    p.finish_level = kwargs.get("finish_level", FinishLevel.STANDARD)
    p.total_households = kwargs.get("total_households", 400)
    p.year = kwargs.get("year", 2024)
    p.is_historical = kwargs.get("is_historical", 0)
    return p


def test_project_to_feature_shape():
    proj = make_project()
    feat = _project_to_feature(proj)
    assert feat.shape == (3,)
    assert all(0 <= v <= 2 for v in feat)


def test_project_to_feature_finish_levels():
    p_basic = make_project(finish_level=FinishLevel.BASIC)
    p_premium = make_project(finish_level=FinishLevel.PREMIUM)
    feat_basic = _project_to_feature(p_basic)
    feat_premium = _project_to_feature(p_premium)
    assert feat_basic[1] < feat_premium[1]


def test_anomaly_threshold_value():
    assert ANOMALY_THRESHOLD == 0.15


def test_detect_anomaly_within_range():
    db = MagicMock()
    bench = MagicMock()
    bench.avg_unit_price = 100000.0
    bench.year = 2023
    db.query.return_value.filter.return_value.order_by.return_value.first.return_value = bench

    item = MagicMock()
    item.std_code = "WAEC001"
    db.query.return_value.filter.return_value.first.return_value = item

    with patch("app.services.price_engine._time_adjustment_factor", return_value=1.0):
        is_anomaly, deviation = detect_anomaly(105000.0, 1, 2024, "서울", db)
    assert not is_anomaly
    assert abs(deviation) < 15


def test_detect_anomaly_exceeds_threshold():
    db = MagicMock()
    bench = MagicMock()
    bench.avg_unit_price = 100000.0
    bench.year = 2023
    db.query.return_value.filter.return_value.order_by.return_value.first.return_value = bench

    item = MagicMock()
    item.std_code = "WAEC001"
    db.query.return_value.filter.return_value.first.return_value = item

    with patch("app.services.price_engine._time_adjustment_factor", return_value=1.0):
        is_anomaly, deviation = detect_anomaly(120000.0, 1, 2024, "서울", db)
    assert is_anomaly
    assert deviation == pytest.approx(20.0, abs=0.1)


def test_detect_anomaly_no_benchmark():
    db = MagicMock()
    db.query.return_value.filter.return_value.order_by.return_value.first.return_value = None
    is_anomaly, deviation = detect_anomaly(100000.0, 1, 2024, "서울", db)
    assert not is_anomaly
    assert deviation is None
