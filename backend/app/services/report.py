"""PDF/HTML 리포트 생성 서비스 — S-004"""
import io
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import Project, ConstructionCost, ItemMaster


def generate_html_report(project_id: int, db: Session) -> str:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return "<p>프로젝트를 찾을 수 없습니다.</p>"

    costs = db.query(ConstructionCost).filter(
        ConstructionCost.project_id == project_id,
        ConstructionCost.unit_price.isnot(None),
    ).all()

    total_cost = sum(c.unit_price * c.quantity for c in costs)
    anomalies = [c for c in costs if c.is_anomaly]
    cost_per_hh = total_cost / project.total_households if project.total_households else 0

    rows_html = ""
    for c in costs[:50]:  # 리포트에는 상위 50개
        item = db.query(ItemMaster).filter(ItemMaster.id == c.std_code_id).first()
        anomaly_badge = '<span style="color:red">⚠</span>' if c.is_anomaly else ""
        rows_html += f"""
        <tr>
            <td>{item.std_code if item else '-'}</td>
            <td>{item.item_name if item else '-'}</td>
            <td style="text-align:right">{c.quantity:,.2f}</td>
            <td>{item.unit if item else '-'}</td>
            <td style="text-align:right">{c.unit_price:,.0f}</td>
            <td style="text-align:right">{c.unit_price * c.quantity:,.0f}</td>
            <td>{anomaly_badge} {f'{c.anomaly_deviation:+.1f}%' if c.anomaly_deviation else ''}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>Esti-Loader 원가 산정 보고서</title>
<style>
  body {{ font-family: 'Malgun Gothic', sans-serif; margin: 40px; color: #333; }}
  h1 {{ color: #1a5276; border-bottom: 3px solid #1a5276; padding-bottom: 10px; }}
  .summary {{ display: flex; gap: 30px; margin: 20px 0; }}
  .card {{ background: #eaf4fb; padding: 15px 25px; border-radius: 8px; min-width: 150px; }}
  .card .label {{ font-size: 12px; color: #666; }}
  .card .value {{ font-size: 22px; font-weight: bold; color: #1a5276; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 20px; }}
  th {{ background: #1a5276; color: white; padding: 8px; text-align: left; }}
  td {{ padding: 6px 8px; border-bottom: 1px solid #ddd; }}
  tr:hover {{ background: #f5f5f5; }}
  .watermark {{ position: fixed; bottom: 20px; right: 20px; opacity: 0.3; font-size: 12px; color: #999; }}
</style>
</head>
<body>
<h1>Esti-Loader 원가 산정 보고서</h1>
<p>프로젝트: <strong>{project.title}</strong> | 생성일시: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>

<div class="summary">
  <div class="card">
    <div class="label">추정 총공사비</div>
    <div class="value">{total_cost/100000000:.1f}억원</div>
  </div>
  <div class="card">
    <div class="label">세대당 원가</div>
    <div class="value">{cost_per_hh/10000:.0f}만원</div>
  </div>
  <div class="card">
    <div class="label">이상치 공종</div>
    <div class="value" style="color:{'red' if anomalies else 'green'}">{len(anomalies)}개</div>
  </div>
  <div class="card">
    <div class="label">총 세대수</div>
    <div class="value">{project.total_households}세대</div>
  </div>
</div>

<table>
<thead>
  <tr>
    <th>공종코드</th><th>품명</th><th>수량</th><th>단위</th>
    <th>단가(원)</th><th>금액(원)</th><th>편차</th>
  </tr>
</thead>
<tbody>
{rows_html}
</tbody>
</table>
<div class="watermark">대외비 — Esti-Loader</div>
</body>
</html>"""
    return html
