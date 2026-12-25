"""Nguồn chuyên món gì (D-224)."""
from app.core import database as db
from app.services import srcspec as sp


def test_name_with_underscore():
    assert sp.split("Kho A_capcut,canva") == ("Kho A", ["capcut", "canva"])
    assert sp.split("Kho A_Cap Cut, Canva , canva") == ("Kho A", ["capcut", "canva"])
    assert sp.split("Kho A") == ("Kho A", [])
    assert sp.split("_capcut") == ("_capcut", [])


def test_clean_and_merge():
    t = sp.clean([{"p": "CapCut", "r": "good", "note": "x" * 300}, {"p": "capcut"}, {"p": ""}, 5, {"p": "Canva", "r": "bậy"}])
    assert [x["p"] for x in t] == ["capcut", "canva"] and t[0]["r"] == "good" and len(t[0]["note"]) == 160 and t[1]["r"] == ""
    assert [x["r"] for x in sp.merge(t, ["capcut", "netflix"])] == ["good", "", ""]


def test_result_comes_from_fund():
    T = {"khoa": [{"item": "Canva Pro 7 ngày", "result": "good", "note": "giao nhanh", "at": 9}, {"item": "Canva Pro 1 tháng", "result": "scam", "note": "", "at": 3}]}
    v = sp.view("Kho A", '[{"p":"canva"},{"p":"capcut"}]', T)
    assert v[0]["r"] == "good" and v[0]["note"] == "giao nhanh" and v[0]["auto"] and v[1]["r"] == ""
    assert sp.view("Kho A", '[{"p":"canva","r":"weak"}]', T)[0]["r"] == "weak"
    assert [x["p"] for x in sp.view("Kho A", "hỏng", T)] == ["canva"], "thử ngon thì tự điền"
    assert sp.view("Kho B", "hỏng", T) == []
