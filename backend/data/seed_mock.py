"""
Mock 데이터 시드 스크립트 — PRD 스펙: 18개 현장 × 1,400행 규모
실행: python -m data.seed_mock  (backend/ 디렉토리에서)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal
from app.models import Base, Project, UnitMix, ConstructionCost, ItemMaster, CodeMapping
from app.models import HistoricalBenchmark, MarketIndex, User, Partner, Scenario
from app.models.project import FinishLevel, ProjectStatus
from app.models.benchmark import IndexType
from app.models.user import UserRole
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
random.seed(42)

# ── 표준 공종 항목 (PRD ItemMaster, 약 80개 대표 품목) ─────────────────────────
ITEM_MASTERS = [
    # (std_code, category, subcategory, item_name, spec, unit)
    ("WAEA001", "토공사", "터파기", "일반 터파기", "기계굴착", "m³"),
    ("WAEA002", "토공사", "되메우기", "되메우기 및 잔토처리", "", "m³"),
    ("WAEA003", "토공사", "흙막이", "H-PILE 흙막이", "H-300×300", "m"),
    ("WAEB001", "기초공사", "말뚝", "PHC파일", "Φ400, L=15m", "본"),
    ("WAEB002", "기초공사", "매트기초", "매트기초 콘크리트", "fck=24MPa", "m³"),
    ("WAEC001", "철근콘크리트", "철근", "이형철근", "HD10~HD29", "ton"),
    ("WAEC002", "철근콘크리트", "거푸집", "유로폼 거푸집", "", "m²"),
    ("WAEC003", "철근콘크리트", "콘크리트", "레미콘 타설", "fck=24MPa, 슬럼프 150", "m³"),
    ("WAEC004", "철근콘크리트", "콘크리트", "레미콘 타설", "fck=30MPa, 슬럼프 150", "m³"),
    ("WAED001", "조적공사", "벽돌", "시멘트벽돌", "190×90×57", "천장"),
    ("WAED002", "조적공사", "ALC블록", "ALC블록", "600×200×150", "m²"),
    ("WAEE001", "방수공사", "욕실방수", "우레탄 방수", "2겹", "m²"),
    ("WAEE002", "방수공사", "지붕방수", "아스팔트 시트방수", "3겹", "m²"),
    ("WAEE003", "방수공사", "외벽방수", "투명발수제", "", "m²"),
    ("WAEF001", "단열공사", "외단열", "외단열복합방수", "T=100mm", "m²"),
    ("WAEF002", "단열공사", "내단열", "글라스울 단열재", "T=50mm, 24K", "m²"),
    ("WAEG001", "창호공사", "PVC창호", "PVC 이중창", "시스템창호", "m²"),
    ("WAEG002", "창호공사", "현관문", "스틸도어", "단열", "세트"),
    ("WAEG003", "창호공사", "발코니창", "PVC 3중창", "로이유리", "m²"),
    ("WAEH001", "미장공사", "바닥미장", "셀프레벨링", "T=30mm", "m²"),
    ("WAEH002", "미장공사", "벽미장", "시멘트 모르타르", "T=25mm", "m²"),
    ("WAEI001", "타일공사", "욕실타일", "도기질 타일", "300×300", "m²"),
    ("WAEI002", "타일공사", "주방타일", "자기질 타일", "300×600", "m²"),
    ("WAEI003", "타일공사", "현관타일", "자기질 타일", "600×600", "m²"),
    ("WAEJ001", "도장공사", "외벽도장", "탄성도료", "2회", "m²"),
    ("WAEJ002", "도장공사", "내벽도장", "수성페인트", "2회", "m²"),
    ("WAEJ003", "도장공사", "천장도장", "수성페인트", "2회", "m²"),
    ("WAEK001", "수장공사", "바닥재", "강화마루", "T=12mm", "m²"),
    ("WAEK002", "수장공사", "바닥재", "온돌마루", "T=15mm", "m²"),
    ("WAEK003", "수장공사", "천장재", "석고보드 천장", "T=9.5mm", "m²"),
    ("WAEK004", "수장공사", "벽재", "석고보드 벽체", "T=12.5mm, 2겹", "m²"),
    ("WAEL001", "주방가구", "주방가구", "주방가구 세트", "L=3,600mm", "세트"),
    ("WAEL002", "주방가구", "붙박이장", "드레스룸 붙박이장", "L=2,400mm", "세트"),
    ("WAEM001", "위생기구", "양변기", "양변기 일체형", "절수형", "개"),
    ("WAEM002", "위생기구", "세면기", "세면기 세트", "1200×460", "세트"),
    ("WAEM003", "위생기구", "욕조", "욕조", "1500×800", "개"),
    ("WAEN001", "전기공사", "전기배관", "CD전선관", "Φ28", "m"),
    ("WAEN002", "전기공사", "전선", "HIV전선", "2.5㎟", "m"),
    ("WAEN003", "전기공사", "분전반", "세대 분전반", "20회로", "면"),
    ("WAEN004", "전기공사", "조명", "LED조명", "거실용", "개"),
    ("WAEO001", "기계설비", "난방배관", "PB난방배관", "Φ15", "m"),
    ("WAEO002", "기계설비", "급수배관", "PB급수배관", "Φ15~25", "m"),
    ("WAEO003", "기계설비", "위생배관", "PVC오배수관", "Φ50~100", "m"),
    ("WAEO004", "기계설비", "보일러", "콘덴싱보일러", "13,000kcal", "대"),
    ("WAEP001", "소방설비", "스프링클러", "스프링클러헤드", "K=80", "개"),
    ("WAEP002", "소방설비", "소화기", "분말소화기", "ABC 3.3kg", "개"),
    ("WAEQ001", "엘리베이터", "엘리베이터", "엘리베이터", "13인승, 1.75m/s", "대"),
    ("WAEQ002", "엘리베이터", "화물용EV", "화물용 엘리베이터", "1,000kg", "대"),
    ("WAER001", "외부공사", "조경", "식재공사", "", "식"),
    ("WAER002", "외부공사", "포장", "아스팔트 포장", "T=100mm", "m²"),
    ("WAER003", "외부공사", "주차장", "지하주차장 도장", "에폭시", "m²"),
    ("WAES001", "철골공사", "철골", "H형강", "H-300×300×10×15", "ton"),
    ("WAES002", "철골공사", "데크플레이트", "합성데크", "T=1.2mm", "m²"),
    ("WAET001", "커튼월", "커튼월", "알루미늄 커튼월", "이중유리", "m²"),
    ("WAEU001", "지하주차장", "기계식주차", "기계식주차장치", "2단, 4열", "기"),
    ("WAEV001", "부대시설", "관리사무소", "관리사무소 가구", "", "식"),
    ("WAEW001", "공통가설", "비계", "쌍줄비계", "H=30m 이하", "m²"),
    ("WAEW002", "공통가설", "안전망", "안전망 설치", "", "m²"),
    ("WAEW003", "공통가설", "가설사무소", "가설사무소", "25㎡", "동"),
    ("WAEX001", "철거공사", "콘크리트철거", "콘크리트 파쇄", "", "m³"),
    ("WAEX002", "철거공사", "타일철거", "타일 철거", "", "m²"),
    ("WAEY001", "외장공사", "드라이비트", "드라이비트 외단열", "T=100mm", "m²"),
    ("WAEY002", "외장공사", "석재", "화강석 붙임", "T=30mm", "m²"),
    ("WAEY003", "외장공사", "알루미늄복합판", "알루미늄복합판넬", "T=4mm", "m²"),
    ("WAEZ001", "기타공사", "홈네트워크", "홈네트워크시스템", "", "세트"),
    ("WAEZ002", "기타공사", "음식물처리기", "음식물처리기", "", "세트"),
    ("WAEZ003", "기타공사", "스마트도어락", "스마트도어락", "", "개"),
]

REGIONS = ["서울", "경기", "인천", "부산", "대구", "광주", "대전", "울산", "세종", "강원", "충남", "충북", "전남", "전북", "경남", "경북", "제주"]
REGION_CODES = {r: r[:2] for r in REGIONS}

PROJECT_NAMES = [
    "힐스테이트 {}센트럴", "e편한세상 {}파크", "자이 {}아이파크",
    "래미안 {}퍼스트", "더샵 {}위너", "롯데캐슬 {}스카이",
    "SK뷰 {}센트럴", "푸르지오 {}시티", "아이파크 {}센터", "반도유보라 {}타워"
]


def create_item_masters(db: Session):
    items = []
    for row in ITEM_MASTERS:
        item = ItemMaster(
            std_code=row[0], category=row[1], subcategory=row[2],
            item_name=row[3], spec=row[4], unit=row[5]
        )
        db.add(item)
        items.append(item)
    db.commit()
    for item in items:
        db.refresh(item)
    return {item.std_code: item for item in items}


def create_market_indices(db: Session):
    base_date = date(2021, 1, 1)
    labor_base, material_base, ppi_base = 100.0, 100.0, 100.0
    for month in range(60):  # 5개년 월별
        d = date(2021 + month // 12, (month % 12) + 1, 1)
        labor_val = labor_base * (1 + 0.035 / 12) ** month * random.uniform(0.995, 1.005)
        mat_val = material_base * (1 + 0.045 / 12) ** month * random.uniform(0.99, 1.01)
        ppi_val = ppi_base * (1 + 0.03 / 12) ** month * random.uniform(0.998, 1.002)
        mw_val = 9160 * (1 + 0.05 / 12) ** month  # 최저임금 기준

        for itype, val, src in [
            (IndexType.LABOR, round(labor_val, 2), "대한건설협회"),
            (IndexType.MATERIAL, round(mat_val, 2), "한국물가정보"),
            (IndexType.PPI, round(ppi_val, 2), "한국은행"),
            (IndexType.MINIMUM_WAGE, round(mw_val, 0), "고용노동부"),
        ]:
            db.add(MarketIndex(index_type=itype, date=d, value=val, source=src))
    db.commit()


def create_historical_projects(db: Session, item_map: dict) -> list:
    """18개 과거 현장 이력 데이터 생성"""
    projects = []
    for i in range(18):
        region = REGIONS[i % len(REGIONS)]
        year = random.randint(2021, 2025)
        households = random.choice([200, 300, 400, 500, 600, 800])
        gfa = households * random.uniform(75, 95)
        finish = random.choice(list(FinishLevel))
        name_template = PROJECT_NAMES[i % len(PROJECT_NAMES)]
        title = name_template.format(region) + f" {households}세대"

        proj = Project(
            title=title,
            location=f"{region}시 {region}구",
            region_code=REGION_CODES[region],
            total_gfa=round(gfa, 1),
            total_households=households,
            finish_level=finish,
            construction_period_months=random.randint(24, 36),
            status=ProjectStatus.CONFIRMED,
            year=year,
            is_historical=1,
        )
        db.add(proj)
        db.flush()

        # 평형 구성
        for type_name, area in [("59A", 59.99), ("74B", 74.98), ("84A", 84.99), ("84B", 84.95)]:
            count = households // 4 + random.randint(-10, 10)
            db.add(UnitMix(project_id=proj.id, type_name=type_name, area=area, count=max(count, 10)))

        # 공종별 수량·단가 (이력 현장은 실제 단가 기록)
        scale_factor = households / 400
        for std_code, item in item_map.items():
            qty = _estimate_quantity(std_code, gfa, households, scale_factor)
            base_price = _base_unit_price(std_code)
            year_factor = 1 + (year - 2021) * 0.035
            price = round(base_price * year_factor * random.uniform(0.9, 1.1), 4)
            db.add(ConstructionCost(
                project_id=proj.id,
                std_code_id=item.id,
                quantity=round(qty, 2),
                unit_price=price,
                original_unit_price=price,
                source_refs=None,
                is_anomaly=0,
            ))

        projects.append(proj)

    db.commit()
    for p in projects:
        db.refresh(p)
    return projects


def create_historical_benchmarks(db: Session, item_map: dict, projects: list):
    """Historical_Benchmark 집계 데이터 생성"""
    from collections import defaultdict
    import statistics

    price_data = defaultdict(list)
    for proj in projects:
        for cost in proj.construction_costs:
            key = (cost.std_code_id, proj.year, proj.region_code,
                   "small" if proj.total_households < 300 else "medium" if proj.total_households < 600 else "large")
            price_data[key].append(cost.original_unit_price)

    for (std_code_id, year, region, scale), prices in price_data.items():
        avg = round(statistics.mean(prices), 4)
        std = round(statistics.stdev(prices), 4) if len(prices) > 1 else 0.0
        db.add(HistoricalBenchmark(
            std_code_id=std_code_id,
            year=year,
            region=region,
            project_scale=scale,
            avg_unit_price=avg,
            stddev=std,
            sample_count=len(prices),
        ))
    db.commit()


def _estimate_quantity(std_code: str, gfa: float, households: int, scale: float) -> float:
    qty_map = {
        "WAEA001": gfa * 0.3, "WAEA002": gfa * 0.25, "WAEA003": gfa * 0.05,
        "WAEB001": households * 0.8, "WAEB002": gfa * 0.15,
        "WAEC001": gfa * 0.065, "WAEC002": gfa * 2.1, "WAEC003": gfa * 0.4, "WAEC004": gfa * 0.1,
        "WAED001": gfa * 0.8, "WAED002": gfa * 0.6,
        "WAEE001": households * 4.5, "WAEE002": gfa * 0.12, "WAEE003": gfa * 0.5,
        "WAEF001": gfa * 0.45, "WAEF002": gfa * 0.8,
        "WAEG001": households * 8.0, "WAEG002": households * 1.0, "WAEG003": households * 6.0,
        "WAEH001": gfa * 0.75, "WAEH002": gfa * 1.2,
        "WAEI001": households * 5.5, "WAEI002": households * 3.5, "WAEI003": households * 1.2,
        "WAEJ001": gfa * 0.6, "WAEJ002": gfa * 1.5, "WAEJ003": gfa * 0.8,
        "WAEK001": households * 45.0, "WAEK002": households * 20.0,
        "WAEK003": gfa * 0.8, "WAEK004": gfa * 1.5,
        "WAEL001": households * 1.0, "WAEL002": households * 1.0,
        "WAEM001": households * 1.5, "WAEM002": households * 1.0, "WAEM003": households * 1.0,
        "WAEN001": gfa * 2.5, "WAEN002": gfa * 3.0, "WAEN003": households * 1.0, "WAEN004": households * 8.0,
        "WAEO001": households * 60.0, "WAEO002": households * 40.0,
        "WAEO003": households * 30.0, "WAEO004": households * 1.0,
        "WAEP001": gfa * 0.08, "WAEP002": households * 1.0,
        "WAEQ001": max(1, households // 100), "WAEQ002": max(1, households // 200),
        "WAER001": gfa * 0.05, "WAER002": gfa * 0.2, "WAER003": gfa * 0.3,
        "WAES001": gfa * 0.01, "WAES002": gfa * 0.05,
        "WAET001": gfa * 0.03,
        "WAEU001": max(0, households // 100 - 1),
        "WAEV001": 1.0,
        "WAEW001": gfa * 0.6, "WAEW002": gfa * 0.6, "WAEW003": max(1, int(gfa / 10000)),
        "WAEX001": 0.0, "WAEX002": 0.0,
        "WAEY001": gfa * 0.3, "WAEY002": gfa * 0.05, "WAEY003": gfa * 0.1,
        "WAEZ001": households * 1.0, "WAEZ002": households * 1.0, "WAEZ003": households * 1.0,
    }
    base = qty_map.get(std_code, gfa * 0.1)
    return max(0.01, base * random.uniform(0.92, 1.08))


def _base_unit_price(std_code: str) -> float:
    price_map = {
        "WAEA001": 8500, "WAEA002": 6200, "WAEA003": 85000,
        "WAEB001": 420000, "WAEB002": 145000,
        "WAEC001": 820000, "WAEC002": 18500, "WAEC003": 102000, "WAEC004": 115000,
        "WAED001": 42000, "WAED002": 38000,
        "WAEE001": 35000, "WAEE002": 55000, "WAEE003": 12000,
        "WAEF001": 62000, "WAEF002": 18000,
        "WAEG001": 185000, "WAEG002": 420000, "WAEG003": 220000,
        "WAEH001": 22000, "WAEH002": 18500,
        "WAEI001": 48000, "WAEI002": 52000, "WAEI003": 65000,
        "WAEJ001": 8500, "WAEJ002": 6200, "WAEJ003": 5800,
        "WAEK001": 42000, "WAEK002": 55000, "WAEK003": 22000, "WAEK004": 28000,
        "WAEL001": 2800000, "WAEL002": 2200000,
        "WAEM001": 280000, "WAEM002": 380000, "WAEM003": 480000,
        "WAEN001": 3200, "WAEN002": 1800, "WAEN003": 850000, "WAEN004": 45000,
        "WAEO001": 5200, "WAEO002": 4800, "WAEO003": 6500, "WAEO004": 980000,
        "WAEP001": 28000, "WAEP002": 22000,
        "WAEQ001": 85000000, "WAEQ002": 65000000,
        "WAER001": 350000, "WAER002": 35000, "WAER003": 28000,
        "WAES001": 1850000, "WAES002": 32000,
        "WAET001": 380000,
        "WAEU001": 12000000,
        "WAEV001": 3500000,
        "WAEW001": 8500, "WAEW002": 3200, "WAEW003": 1500000,
        "WAEX001": 45000, "WAEX002": 8500,
        "WAEY001": 72000, "WAEY002": 185000, "WAEY003": 95000,
        "WAEZ001": 1200000, "WAEZ002": 450000, "WAEZ003": 280000,
    }
    return price_map.get(std_code, 50000)


def create_users(db: Session):
    users = [
        User(email="admin@esti-loader.com", hashed_password=pwd_context.hash("admin1234"),
             name="시스템관리자", role=UserRole.ADMIN, team="IT팀"),
        User(email="estimator@esti-loader.com", hashed_password=pwd_context.hash("test1234"),
             name="김견적", role=UserRole.ESTIMATOR, team="예산팀"),
        User(email="pm@esti-loader.com", hashed_password=pwd_context.hash("test1234"),
             name="이PM", role=UserRole.PM, team="사업관리팀"),
    ]
    for u in users:
        db.add(u)
    db.commit()


def create_partners(db: Session):
    categories = ["철근콘크리트", "토공사", "기계설비", "전기공사", "소방설비", "조적공사", "타일공사", "수장공사"]
    for i, cat in enumerate(categories):
        for j in range(5):
            db.add(Partner(
                name=f"{cat} 전문업체 {chr(65+j)}",
                category=cat,
                contract_count=random.randint(3, 25),
                avg_bid_rate=round(random.uniform(0.75, 0.95), 3),
                quality_score=round(random.uniform(3.5, 5.0), 1),
            ))
    db.commit()


def main():
    print("DB 테이블 생성 중...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(ItemMaster).count() > 0:
            print("이미 시드 데이터가 존재합니다. 건너뜁니다.")
            return

        print("① ItemMaster 생성 중... (65개 표준 공종)")
        item_map = create_item_masters(db)

        print("② MarketIndex 생성 중... (5개년 월별 4종 지표)")
        create_market_indices(db)

        print("③ 이력 프로젝트 18개 생성 중...")
        projects = create_historical_projects(db, item_map)

        print("④ HistoricalBenchmark 집계 중...")
        create_historical_benchmarks(db, item_map, projects)

        print("⑤ 사용자 계정 생성 중...")
        create_users(db)

        print("⑥ 파트너사 데이터 생성 중...")
        create_partners(db)

        print(f"✅ Mock 데이터 생성 완료!")
        print(f"   - ItemMaster: {db.query(ItemMaster).count()}개")
        print(f"   - 이력 프로젝트: {db.query(Project).filter_by(is_historical=1).count()}개")
        print(f"   - ConstructionCost: {db.query(ConstructionCost).count()}개")
        print(f"   - HistoricalBenchmark: {db.query(HistoricalBenchmark).count()}개")
        print(f"   - MarketIndex: {db.query(MarketIndex).count()}개")

    finally:
        db.close()


if __name__ == "__main__":
    main()
