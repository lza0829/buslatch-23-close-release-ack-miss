"""关释同票匣（正例册）：开后再关，关成功瞬时占用水位到空闲。"""
from fastapi.testclient import TestClient

from app.main import app


def _开(client, 外设号="外设闪存"):
    r = client.post("/会话廊/开", json={"外设号": 外设号})
    assert r.status_code == 200, r.text
    return r.json()


def test_关后占用空闲且三表同票():
    with TestClient(app) as client:
        client.post("/演示/复位")
        开 = _开(client)
        sid, 旧租 = 开["会话号"], 开["租约号"]
        r = client.post("/会话廊/关", json={"会话号": sid})
        assert r.status_code == 200, r.text
        关 = r.json()
        
        assert 关["态"] == "关"
        assert 关["占用态"] == "空闲"
        assert 关["释租约"] == 旧租
        assert 关["关释票"]

        总线 = [b for b in client.get("/总线台").json() if b["总线键"] == 开["总线键"]][0]
        assert 总线["占用态"] == "空闲"
        assert 总线["持有租约"] == ""
        租约 = [t for t in client.get("/租约簿").json() if t["租约号"] == 旧租][0]
        assert 租约["态"] == "已释"
        会话 = [s for s in client.get("/会话廊").json() if s["会话号"] == sid][0]
        assert 会话["态"] == "关"
        
        assert 会话["关释票"] == 租约["关释票"] == 总线["关释票"] == 关["关释票"]

        v = client.get("/总线验").json()
        assert v["核对位"] is True
        assert v["错码"] == ""


def test_关后再开强制新租约号():
    with TestClient(app) as client:
        client.post("/演示/复位")
        开一 = _开(client)
        client.post("/会话廊/关", json={"会话号": 开一["会话号"]})
        开二 = _开(client)
        
        assert 开二["租约号"] != 开一["租约号"]
        assert 开二["会话号"] != 开一["会话号"]
        总线 = [b for b in client.get("/总线台").json() if b["总线键"] == 开一["总线键"]][0]
        assert 总线["持有租约"] == 开二["租约号"]
        assert 总线["占用态"] == "占用"
        assert client.get("/总线验").json()["核对位"] is True


def test_关与再开同窗失败闭():
    
    with TestClient(app) as client:
        client.post("/演示/复位")
        _开(client)
        撞 = client.post("/会话廊/开", json={"外设号": "外设闪存"})
        assert 撞.status_code == 409
        assert any(c["错码"] == "总线已占用" for c in client.get("/冲突账").json())
        
        assert client.get("/总线验").json()["核对位"] is True


def test_重复关失败闭且不改占用():
    with TestClient(app) as client:
        client.post("/演示/复位")
        开 = _开(client)
        assert client.post("/会话廊/关", json={"会话号": 开["会话号"]}).status_code == 200
        再关 = client.post("/会话廊/关", json={"会话号": 开["会话号"]})
        assert 再关.status_code == 409
        总线 = [b for b in client.get("/总线台").json() if b["总线键"] == 开["总线键"]][0]
        assert 总线["占用态"] == "空闲"
        assert client.get("/总线验").json()["核对位"] is True


def test_关占分色_灯与徽章不同色():
    
    with TestClient(app) as client:
        client.post("/演示/复位")
        开 = _开(client)
        client.post("/会话廊/关", json={"会话号": 开["会话号"]})
        核 = client.get("/总线验").json()["会话核"]
        行 = [x for x in 核 if x["会话号"] == 开["会话号"]][0]
        assert 行["会话态"] == "关"
        assert 行["占用灯"] == "灰"   
        assert 行["核对位"] is True
