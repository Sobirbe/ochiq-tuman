import csv, json, pathlib, collections
root=pathlib.Path(__file__).resolve().parents[2]
rows=list(csv.DictReader(open(root/'data/SIAT_panel.csv',encoding='utf-8')))
def test_population_2026_total():
    assert sum(float(r['population']) for r in rows if r['year']=='2026' and r['population'])==39023600
def test_no_wage_2026():
    assert not any(r['year']=='2026' and r['wage'] for r in rows)
def test_registry_fields():
    d=json.load(open(root/'data/indicator_registry.json'))
    assert len(d['indicators'])==135
    assert all('aggregation_method' in i and 'missing_value_rules' in i for i in d['indicators'])
def test_comparable_panel():
    d=json.load(open(root/'data/geography/comparable_panel.json'))
    assert d['n_comparable']==192 and len(d['break_affected'])==14
if __name__=='__main__':
    for n,f in list(globals().items()):
        if n.startswith('test_'): f(); print(n,'ok')
