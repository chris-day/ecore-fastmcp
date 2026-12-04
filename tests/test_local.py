from pathlib import Path
from emf_graphrag.core import Snapshot, config_from_file

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    return Snapshot(config_from_file(str(ROOT / 'payment.toml')))


def test_payment_snapshot():
    s = snapshot()
    assert len(s.nodes) == 3
    pay = next(n for n in s.nodes if n.endswith('#PAY001'))
    debtor = next(n for n in s.nodes if n.endswith('#%2F'))
    result = s.neighborhood(pay, depth=2)
    assert debtor in {n['id'] for n in result['nodes']}
    assert any(e['reference'] == 'debtor' and e['source'] == pay and e['target'] == debtor for e in result['edges'])
    assert len(s.neighborhood(debtor, direction='in')['edges']) == 2
    assert s.search_elements('PAY001')['results'][0]['id'] == pay
    assert s.neighborhood(pay, limit=1)['truncated']
    item = s.search('PAY001')['results'][0]
    fetched = s.fetch(item['id'])
    assert item['url'] == fetched['url']
    assert 'payment-v1' in fetched['text']
    assert s.search('absent-nonsense')['results'] == []
