from judge import judge
def baseline(d):
 return [r['사유'] for r in judge(d)['신뢰도점검']['근거'] if r['사유']!='의미 검토 없음' and not r['사유'].startswith(('별도 의미 검토','미추출 비율'))]
