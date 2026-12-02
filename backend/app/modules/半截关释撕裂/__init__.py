"""半截关释撕裂臂（关态缺口臂）。

正常关路径走 ``会话关释同票``，同票原子，不存在半截。本模块只负责：

1. 关态缺口匣夹具：经显式装夹口制造撕裂现场（测试/演示专用，正常写口不可达）；
2. 拉起检疫：启动时扫描撕裂，幽灵开会话判检疫、幽灵占用清退，冲突账钉
   ``关释撕裂`` 错码，检疫会话禁止再被当作正常会话关/续（禁幽灵开）；
3. 核证扫描：向总线验按会话号交回会话态、租约态、占用态、占用灯、核对位。

占用灯三态语义（全系统唯一口径）：
- 绿：总线占用且持有有效租约、租约会话同票一致；
- 红：总线占用但三表对不齐（关释撕裂），禁止假亮绿；
- 灰：总线空闲。
"""
from __future__ import annotations

from app.modules._基 import 新号, 现在
from app.modules.会话关释同票 import 关释撕裂错码

占用灯绿 = "绿"
占用灯红 = "红"
占用灯灰 = "灰"


关态缺口匣 = {
    "已关仍占用": 占用灯红,   
    "关未释租": 占用灯红,     
    "开会话无租": 占用灯红,   
    "释租未关": 占用灯灰,     
}


def _记账(c, 总线键: str, 会话号: str, 错码明细: str) -> None:
    c.execute(
        "INSERT INTO 冲突账(冲突号,总线键,败方会话,胜出租约,错码,记时) "
        "VALUES(?,?,?,?,?,?)",
        (新号("冲突"), 总线键, 会话号, "", f"{关释撕裂错码}:{错码明细}", 现在()),
    )


def 装夹关态缺口(c, 缺口名: str) -> dict:
    """把库现场撕成指定缺口。仅夹具/演示口调用，绕开同票臂直写半截。"""
    if 缺口名 not in 关态缺口匣:
        raise KeyError(f"未知关态缺口:{缺口名}")
    c.execute("BEGIN IMMEDIATE")
    ts = 现在()
    会话号 = 新号("会话")
    租约号 = 新号("租约")
    总线键 = "板甲:SPI0"
    c.execute(
        "INSERT INTO 租约簿(租约号,总线键,持有会话,世代,态,开时,释时,关释票) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (租约号, 总线键, 会话号, 1, "有效", ts, "", ""),
    )
    c.execute(
        "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时,关释票) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (会话号, "外设闪存", 总线键, 租约号, "开", "", ts, "", ""),
    )
    c.execute(
        "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=?, 关释票=? WHERE 总线键=?",
        ("占用", 租约号, ts, "", 总线键),
    )

    if 缺口名 == "已关仍占用":
        
        c.execute("UPDATE 会话廊 SET 态=?, 关时=? WHERE 会话号=?", ("关", ts, 会话号))
        c.execute("UPDATE 租约簿 SET 态=?, 释时=? WHERE 租约号=?", ("已释", ts, 租约号))
    elif 缺口名 == "关未释租":
        c.execute("UPDATE 会话廊 SET 态=?, 关时=? WHERE 会话号=?", ("关", ts, 会话号))
    elif 缺口名 == "开会话无租":
        c.execute("DELETE FROM 租约簿 WHERE 租约号=?", (租约号,))
    elif 缺口名 == "释租未关":
        c.execute("UPDATE 租约簿 SET 态=?, 释时=? WHERE 租约号=?", ("已释", ts, 租约号))
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
            ("空闲", "", ts, 总线键),
        )
    c.commit()
    return {
        "缺口": 缺口名,
        "会话号": 会话号,
        "租约号": 租约号,
        "总线键": 总线键,
        "预期占用灯": 关态缺口匣[缺口名],
    }


def 扫描撕裂(c) -> list[dict]:
    """按会话号核四态：会话态、租约态、占用态、占用灯、核对位。"""
    会话行 = c.execute("SELECT * FROM 会话廊 ORDER BY 开时 DESC, 会话号").fetchall()
    租映射 = {r["租约号"]: dict(r) for r in c.execute("SELECT * FROM 租约簿").fetchall()}
    总线映射 = {r["总线键"]: dict(r) for r in c.execute("SELECT * FROM 总线台").fetchall()}
    核 = []
    for s0 in 会话行:
        s = dict(s0)
        t = 租映射.get(s["租约号"]) if s["租约号"] else None
        b = 总线映射.get(s["总线键"])
        问题 = []
        占用态 = b["占用态"] if b else "缺总线"
        租约态 = t["态"] if t else "缺租约"
        if s["态"] == "开":
            if not t or t["态"] != "有效":
                问题.append("开会话无有效租约")
            elif t["持有会话"] != s["会话号"]:
                问题.append("租约持有会话脱钩")
            if not b or b["占用态"] != "占用" or b["持有租约"] != s["租约号"]:
                问题.append("开会话未反映在总线占用")
        elif s["态"] in ("关", "检疫"):
            if t and t["态"] == "有效":
                问题.append("已关会话租约未释")
            if b and b["占用态"] == "占用" and b["持有租约"] == s["租约号"]:
                问题.append("已关会话仍占总线")
        
        if b and b["占用态"] == "占用":
            灯 = 占用灯绿
            if not t or t["态"] != "有效" or t["持有会话"] != s["会话号"]:
                灯 = 占用灯红
            elif s["态"] != "开":
                灯 = 占用灯红
        else:
            灯 = 占用灯灰
        核.append({
            "会话号": s["会话号"],
            "总线键": s["总线键"],
            "会话态": s["态"],
            "租约态": 租约态,
            "占用态": 占用态,
            "占用灯": 灯,
            "核对位": len(问题) == 0,
            "错码": "" if not 问题 else 关释撕裂错码,
            "问题": 问题,
        })
    return 核


def 拉起检疫(c) -> dict:
    """启动收口：清幽灵占用、检疫幽灵开，冲突账钉关释撕裂。幂等。"""
    c.execute("BEGIN IMMEDIATE")
    检疫 = []
    清退 = []
    for b0 in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall():
        b = dict(b0)
        t = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (b["持有租约"],)
        ).fetchone()
        s = None
        if t:
            s = c.execute(
                "SELECT * FROM 会话廊 WHERE 会话号=?", (t["持有会话"],)
            ).fetchone()
        if not t or t["态"] != "有效" or not s or s["态"] != "开":
            
            c.execute(
                "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
                ("空闲", "", 现在(), b["总线键"]),
            )
            会话号 = s["会话号"] if s else (t["持有会话"] if t else "")
            _记账(c, b["总线键"], 会话号, "幽灵占用清退")
            清退.append(b["总线键"])
            if s and s["态"] == "开":
                c.execute(
                    "UPDATE 会话廊 SET 态=? WHERE 会话号=?", ("检疫", s["会话号"])
                )
                检疫.append(s["会话号"])
    for s0 in c.execute("SELECT * FROM 会话廊 WHERE 态='开'").fetchall():
        s = dict(s0)
        t = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (s["租约号"],)
        ).fetchone()
        if not t or t["态"] != "有效" or t["持有会话"] != s["会话号"]:
            
            c.execute(
                "UPDATE 会话廊 SET 态=? WHERE 会话号=?", ("检疫", s["会话号"])
            )
            _记账(c, s["总线键"], s["会话号"], "幽灵开会话检疫")
            检疫.append(s["会话号"])
    c.commit()
    return {"检疫会话": 检疫, "清退总线": 清退, "错码": 关释撕裂错码}
