from steamcachefix import vdf


def test_parse_manifest():
    d = vdf.loads('"AppState"\n{\n\t"appid"\t\t"10"\n\t"name" "A \\"B\\""\n\t"x" { "y" "1" }\n}')
    assert d["AppState"]["appid"] == "10"
    assert d["AppState"]["name"] == 'A "B"'
    assert d["AppState"]["x"]["y"] == "1"
