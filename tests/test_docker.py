import pytest
from app.judge import available,run_code

@pytest.mark.skipif(not available(), reason='Docker judge image unavailable')
def test_live_docker():
    tests=[{'args':[[1,2,3]],'expected':6}]
    assert run_code('def solve(xs): return sum(xs)',tests)['verdict']=='Accepted'
    assert run_code('def solve(xs): return 0',tests)['verdict']=='Wrong answer'
    r=run_code('def solve(xs): return 0',tests,hidden=True)
    assert 'expected' not in r['cases'][0]
