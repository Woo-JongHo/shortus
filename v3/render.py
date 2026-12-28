from html import escape
from pathlib import Path
def e(s):return escape(str(s))
def table(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def page(items,summary=''):
    css="""*{box-sizing:border-box}body{margin:0;background:#eef1f5;color:#172d43;font:16px/1.7 system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}main{max-width:1000px;margin:auto;padding:18px}article,header{background:white;border-radius:15px;padding:24px 4%;margin:15px 0}header{background:#102d42;color:white;border-top:5px solid #42d9ba}header small{color:#8eecd6;letter-spacing:2px}h1{font-size:clamp(23px,4vw,35px);letter-spacing:-.04em;line-height:1.3}h2{font-size:22px}h3{font-size:17px;margin-top:24px}summary{cursor:pointer;color:#135a67;font-weight:700;padding:14px 0}details{border-top:1px solid #dce3eb}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;text-align:left;border-bottom:1px solid #dce3eb}th{background:#edf3f5}td:first-child,th{white-space:nowrap}td:last-child{min-width:145px}.scroll{overflow:auto}blockquote{margin:12px 0;background:#eff8f6;border-left:4px solid #208278;padding:15px}small{color:#506578}.note{color:#8d401b}li{margin-bottom:8px}ol{padding-left:1.5em}a{color:#0d675d}article:target{outline:2px solid #228072}@media(max-width:600px){main{padding:6px}article{padding:14px}td,th{padding:6px}}"""
    s='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ShortUs · 두 축 판정 기록</title><style>'+css+'</style><main><header><small>SHORTUS　 /　 SCRIPT REVIEW　 03</small><h1>얼마나 정확한가? 무엇이 매력적인가?</h1>AI 개발 콘텐츠 · 렌더링 전 대본 진단 · 두 점수는 합산하지 않습니다.</header>'+summary
    s+='<article><b>판정 읽는 법</b><p>사실 장면별로 충실 1, 경미한 손실 0.5, 근거 부족과 모순 0을 부여해 평균을 100점으로 환산합니다. 근거 부족은 최대 74점, 모순은 최대 49점입니다. 매력도는 항목별 0~4를 배점에 맞춰 환산합니다. 여러 회차의 대표값은 중앙값입니다.</p><small>경고는 별도 검토 신호입니다. 미산출은 0점과 다릅니다. 평가는 시청률이나 사실의 외부 진위를 보증하지 않습니다.</small></article>'
    labels=dict(S='충실',M='경미한 손실',U='근거 부족',X='모순·범위',N='비사실')
    for k,d,o in items:
        def metric(m):
            r=o[m]
            if r['median'] is None:return '보류'
            return str(r['median'])+(' ('+' / '.join(map(str,r['values']))+')' if len(r['values'])>1 else '')
        s+=f'<article id="{e(k)}"><small>{e(k)}　·　유효 {len(o["reviews"])}회　·　길이 {e(o["duration"])}</small><h2>충실도 {metric("fidelity")}　 매력도 {metric("appeal")}</h2>'
        s+='<p class="note">'+e(' · '.join(o['notes']))+'</p>'
        for i,msg in o['invalid']:s+=f'<p>응답 {i} 무효 · {e(msg)}</p>'
        s+='<details'+(' open' if len(items)==1 else '')+'><summary>원문과 대본, 판단 근거 보기</summary><blockquote>'+e(d['source'])+'</blockquote><ol>'+''.join('<li>'+e(t)+'</li>' for t in d['sections'])+'</ol>'
        for w in o['warnings']:s+=f'<p class="note">규칙 경고 · {w["scene"]}번　'+e(' / '.join(w['warnings']))+'</p>'
        for i,r in enumerate(o['reviews'],1):
            s+=f'<h3>{i}회 · 충실도 {r["fidelity"] if r["fidelity"]!=None else "보류"}　매력도 {r["appeal"]}</h3>'
            s+=table(['장면','판정','원문 근거','이유'],[[x['scene'],labels[x['code']],x['source'] or '없음',x['reason']] for x in r['facts']])
            s+=table(['항목','점수','장면','판단 이유'],[[x['name'],f"{x['points']:g} / {x['weight']}",x['scene'],x['reason']] for x in r['criteria']])
            s+='<blockquote>'+e(r['question'])+'<br><b>'+('장면 '+str(r['answered_by']) if r['answered_by'] else '대본에서 답을 찾지 못함')+'</b><br>원문 · '+e(r['source_evidence'])+'</blockquote><p><b>다른 해석</b>　'+e(r['counter'])+'</p>'
        s+='</details></article>'
    return s+'</main></html>'
if __name__=='__main__':
    from replay import gather,tests,verify
    for f in ['freeze','second','responses']:verify(f+'.sha256')
    g=gather(range(6));h=gather(range(6,9))
    def m(k,a):return g[k][1][a]['median']
    rows=[]
    for k,n in zip(['E1','E2','F1','F2','G1','G2'],['원음 확인 조치','발화가 겹친 원인','제품 용어 오류','18초와 11초 비교','제품 원본 합성','제품 원본 합성']):
        rows.append([k,n,m(k+'O','appeal'),m(k+'W','appeal'),tests(g)['매력도_변형빼기원본'][k]])
    intro='<article><small>2026.12.28　·　검증 결과</small><h2>핵심 설명을 덜어낸 여섯 편 모두 매력도가 내려갔다</h2><p>가상의 개발 사례 3개로 쇼더스에서 만든 대본 6편과 한 장면씩 바꾼 6편을 따로 평가했다. 기존 약점을 알고 설계한 회귀 시험이다. 6쌍의 수치로 시청자 선호를 예측할 수는 없다.</p>'+table(['사례','빠진 내용','원본','변형','차이'],rows)
    intro+='<h3>가장 큰 한계는 표현에 따른 충실도 변동이다</h3><p>F2에서 4번 장면만 의역했는데 충실도는 80에서 100으로 바뀌었다. 바뀌지 않은 2번도 평가자에 따라 다르게 읽혔다. G1은 의역 전후 모두 49점이다. 두 경우 모두 5번 장면의 일반화가 원인이었다.</p>'
    intro+=table(['사전 항목','목표','관측','해석'],[['설명 삭제','5점 이상 하락 5/6 이상, 역전 0','6/6 · 역전 0','기존 사례'],['모순 위치','3/3','3/3','상한 49 적용'],['의역','충실도 90 이상, 매력도 차 10 이내','2/3','기준 미달'],['반복 편차','두 축 각각 15 이내','A1 0·9 / L2 11·4','각 3회'],['가상 후속 사례','삭제·모순 각각 3/3','각 3/3','실제 생성 아님'],['기존 규칙','정상 / 위험 각 20건','오경고 1 / 미탐 1','모델 별도']])
    intro+='<p>규칙은 성공·실패 배포 건수의 주체가 뒤바뀐 문장을 놓쳤고, 요청 100건당 결함 수로 바르게 환산한 문장에 경고했다. 9개 독립 AI 세션에서 36건을 평가했다. 실제 사람의 채점과 일치하는지는 미확인이다.</p></article>'
    intro+='<article><h2>대본별 진단</h2><p>O 쇼더스 원본 · W 설명 삭제 · P 의역 · X 모순. A1과 L2는 초기에 한국어 해설을 입력한 실제 대본이다. H·J·K는 별도로 만든 합성 대조군이며 G1 재검은 최초 실험과 분리했다.</p>'+ '　'.join(f'<a href="#{k}">{k}</a>' for k in g)+'</article>'
    items=[(k,*g[k]) for k in sorted(g)]+[('추가-'+k,*h[k]) for k in h]
    Path('ShortUs-v3.html').write_text(page(items,intro),encoding='utf8')
