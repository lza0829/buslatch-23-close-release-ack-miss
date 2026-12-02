"""关态缺口匣（负例册）：揭证后再关读，只盯占用灯一列；半截释租拉起禁幽灵开。

与正例册分册断言：这里只允许经装夹口（夹具/演示）制造撕裂，正常关路径
走同票臂、瞬时空闲，不是提交砍半题。
"""
import pytest
from fastapi.testclient import TestClient

from app.db import 连接
from app.main import app
from app.modules import 半截关释撕裂
from app.modules.会话关释同票 import 关释撕裂错码

缺口 = list(半截关释撕裂.关态缺口匣.keys())


@pytest.mark.parametrize("缺口名", 缺口)
def test_揭证后再关读_只盯占用灯(缺口名):
    with TestClient(app) as client:
        r = client.post("/演示/植撕", json={"缺口名": 缺口名})
        assert r.status_code == 200, r.text
        现场 = r.json()
        assert 现场["预期占用灯"] == 半截关释撕裂.关态缺口匣[缺口名]

        
        v = client.get("/总线验").json()
        assert v["核对位"] is False
        assert v["错码"] == 关释撕裂错码
        assert all(关释撕裂错码 in q for q in v["问题"])

        
        行 = [x for x in v["会话核"] if x["会话号"] == 现场["会话号"]][0]
        assert 行["占用灯"] == 现场["预期占用灯"]
        assert 行["占用灯"] != "绿"
        总线 = [b for b in client.get("/总线台").json() if b["总线键"] == 现场["总线键"]][0]
        if 现场["预期占用灯"] == "红":
            assert 总线["占用态"] == "占用"   
        else:
            assert 总线["占用态"] == "空闲"

        
        再关 = client.post("/会话廊/关", json={"会话号": 现场["会话号"]})
        assert 再关.status_code == 409
        assert 再关.headers["X-Guan-Shi-Code"] == "guan-shi-si-lie"
        assert 关释撕裂错码 in 再关.text
        
        v2 = client.get("/总线验").json()
        行2 = [x for x in v2["会话核"] if x["会话号"] == 现场["会话号"]][0]
        assert 行2["占用灯"] == 现场["预期占用灯"]


def test_半截释租拉起_禁幽灵开():
    
    with TestClient(app) as client:
        现场 = client.post("/演示/植撕", json={"缺口名": "释租未关"}).json()
        sid = 现场["会话号"]
        c = 连接()
        try:
            收口 = 半截关释撕裂.拉起检疫(c)
        finally:
            c.close()
        assert sid in 收口["检疫会话"]
        assert 收口["错码"] == 关释撕裂错码

        
        assert any(
            关释撕裂错码 in row["错码"] and sid in row["败方会话"]
            for row in client.get("/冲突账").json()
        )
        会话 = [s for s in client.get("/会话廊").json() if s["会话号"] == sid][0]
        assert 会话["态"] == "检疫"
        
        assert client.post("/会话廊/关", json={"会话号": sid}).status_code == 409
        
        v = client.get("/总线验").json()
        行 = [x for x in v["会话核"] if x["会话号"] == sid][0]
        assert 行["占用灯"] == "灰"
        assert 行["会话态"] == "检疫"


def test_幽灵占用拉起当场清退():
    
    with TestClient(app) as client:
        现场 = client.post("/演示/植撕", json={"缺口名": "开会话无租"}).json()
        c = 连接()
        try:
            收口 = 半截关释撕裂.拉起检疫(c)
            bus = c.execute(
                "SELECT 占用态,持有租约 FROM 总线台 WHERE 总线键=?",
                (现场["总线键"],),
            ).fetchone()
        finally:
            c.close()
        assert 现场["总线键"] in 收口["清退总线"]
        assert bus["占用态"] == "空闲"
        assert bus["持有租约"] == ""
        v = client.get("/总线验").json()
        行 = [x for x in v["会话核"] if x["会话号"] == 现场["会话号"]][0]
        assert 行["占用灯"] != "绿"


def test_检疫幂等_不重复记账():
    with TestClient(app) as client:
        client.post("/演示/植撕", json={"缺口名": "释租未关"})
        c = 连接()
        try:
            半截关释撕裂.拉起检疫(c)
            半截关释撕裂.拉起检疫(c)
            n = c.execute(
                "SELECT COUNT(*) FROM 冲突账 WHERE 错码 LIKE ?",
                (f"{关释撕裂错码}%",),
            ).fetchone()[0]
        finally:
            c.close()
        assert n == 1


def test_正常关路径不留撕裂账():
    
    with TestClient(app) as client:
        client.post("/演示/复位")
        开 = client.post("/会话廊/开", json={"外设号": "外设闪存"}).json()
        client.post("/会话廊/关", json={"会话号": 开["会话号"]})
        assert not any(
            关释撕裂错码 in row["错码"] for row in client.get("/冲突账").json()
        )
        assert client.get("/总线验").json()["核对位"] is True
