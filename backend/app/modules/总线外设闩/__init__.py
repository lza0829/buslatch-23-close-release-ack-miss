"""板级总线占用租约与驱动会话主链。

关释唯一架构见 ``会话关释同票``（同票关释臂）；撕裂收口见
``半截关释撕裂``（关态缺口臂，夹具/检疫专用）。本主链不提供半截写口。
"""
from __future__ import annotations

from app.modules._基 import 闩异常, 新号, 现在
from app.modules import 会话关释同票, 半截关释撕裂


def _加列(c, 表: str, 列: str, 声明: str) -> None:
    已加 = {r["name"] for r in c.execute(f"PRAGMA table_info({表})").fetchall()}
    if 列 not in 已加:
        c.execute(f"ALTER TABLE {表} ADD COLUMN {列} {声明}")


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 板卡册 (
  板号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 总线台 (
  总线键 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线名 TEXT NOT NULL,
  协议 TEXT NOT NULL,
  占用态 TEXT NOT NULL DEFAULT '空闲',
  持有租约 TEXT NOT NULL DEFAULT '',
  冻结 TEXT NOT NULL DEFAULT '否',
  更新时 TEXT NOT NULL,
  关释票 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 外设册 (
  外设号 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  名 TEXT NOT NULL,
  地址摘要 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 租约簿 (
  租约号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  持有会话 TEXT NOT NULL,
  世代 INTEGER NOT NULL DEFAULT 1,
  态 TEXT NOT NULL DEFAULT '有效',
  开时 TEXT NOT NULL,
  释时 TEXT NOT NULL DEFAULT '',
  关释票 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 会话廊 (
  会话号 TEXT PRIMARY KEY,
  外设号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  租约号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '关',
  幂等键 TEXT NOT NULL DEFAULT '',
  开时 TEXT NOT NULL DEFAULT '',
  关时 TEXT NOT NULL DEFAULT '',
  关释票 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 冲突账 (
  冲突号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  败方会话 TEXT NOT NULL,
  胜出租约 TEXT NOT NULL DEFAULT '',
  错码 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
"""
    )
    
    _加列(c, "总线台", "关释票", "TEXT NOT NULL DEFAULT ''")
    _加列(c, "租约簿", "关释票", "TEXT NOT NULL DEFAULT ''")
    _加列(c, "会话廊", "关释票", "TEXT NOT NULL DEFAULT ''")


def 演示复位(c) -> dict:
    初始化(c)
    for t in ("冲突账", "会话廊", "租约簿", "外设册", "总线台", "板卡册"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板甲", "主控板甲", ts))
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板乙", "扩展板乙", ts))
    buses = [
        ("板甲:SPI0", "板甲", "SPI0", "SPI"),
        ("板甲:I2C1", "板甲", "I2C1", "I2C"),
        ("板甲:UART0", "板甲", "UART0", "UART"),
        ("板乙:SPI0", "板乙", "SPI0", "SPI"),
    ]
    for 键, 板, 名, 协议 in buses:
        c.execute(
            "INSERT INTO 总线台(总线键,板号,总线名,协议,占用态,持有租约,冻结,更新时,关释票) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (键, 板, 名, 协议, "空闲", "", "否", ts, ""),
        )
    peri = [
        ("外设闪存", "板甲", "板甲:SPI0", "片外闪存", "0x00"),
        ("外设传感", "板甲", "板甲:I2C1", "温湿度", "0x40"),
        ("外设串口屏", "板甲", "板甲:UART0", "串口屏", "tty"),
        ("外设乙闪", "板乙", "板乙:SPI0", "乙板闪存", "0x00"),
    ]
    for 号, 板, 键, 名, 址 in peri:
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            (号, 板, 键, 名, 址, ts),
        )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "板卡数": c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0],
        "总线数": c.execute("SELECT COUNT(*) FROM 总线台").fetchone()[0],
        "外设数": c.execute("SELECT COUNT(*) FROM 外设册").fetchone()[0],
        "占用总线": c.execute("SELECT COUNT(*) FROM 总线台 WHERE 占用态='占用'").fetchone()[0],
        "开会话": c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='开'").fetchone()[0],
        "检疫会话": c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='检疫'").fetchone()[0],
        "有效租约": c.execute("SELECT COUNT(*) FROM 租约簿 WHERE 态='有效'").fetchone()[0],
        "冲突行": c.execute("SELECT COUNT(*) FROM 冲突账").fetchone()[0],
    }


def 开会话(c, 外设号: str, 幂等键: str = "") -> dict:
    p = c.execute("SELECT * FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone()
    if not p:
        raise 闩异常("外设不存在")
    if 幂等键:
        old = c.execute(
            "SELECT * FROM 会话廊 WHERE 幂等键=? AND 态='开'", (幂等键,)
        ).fetchone()
        if old:
            return dict(old)
    
    c.execute("BEGIN IMMEDIATE")
    try:
        bus = c.execute(
            "SELECT * FROM 总线台 WHERE 总线键=?", (p["总线键"],)
        ).fetchone()
        if not bus:
            raise 闩异常("总线不存在")
        if bus["冻结"] == "是":
            raise 闩异常("总线已冻结")
        if bus["占用态"] == "占用" and bus["持有租约"]:
            会话号 = 新号("会话")
            冲突号 = 新号("冲突")
            ts = 现在()
            c.execute(
                "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时,关释票) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (会话号, 外设号, p["总线键"], "", "关", 幂等键 or "", "", ts, ""),
            )
            c.execute(
                "INSERT INTO 冲突账(冲突号,总线键,败方会话,胜出租约,错码,记时) "
                "VALUES(?,?,?,?,?,?)",
                (冲突号, p["总线键"], 会话号, bus["持有租约"], "总线已占用", ts),
            )
            c.commit()
            raise 闩异常("总线已占用")
        ts = 现在()
        会话号 = 新号("会话")
        
        租约号 = 新号("租约")
        c.execute(
            "INSERT INTO 租约簿(租约号,总线键,持有会话,世代,态,开时,释时,关释票) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (租约号, p["总线键"], 会话号, 1, "有效", ts, "", ""),
        )
        c.execute(
            "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时,关释票) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (会话号, 外设号, p["总线键"], 租约号, "开", 幂等键 or "", ts, "", ""),
        )
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=?, 关释票=? WHERE 总线键=?",
            ("占用", 租约号, ts, "", p["总线键"]),
        )
        c.commit()
    except 闩异常:
        c.rollback()
        raise
    except Exception:
        c.rollback()
        raise
    return {
        "会话号": 会话号,
        "租约号": 租约号,
        "总线键": p["总线键"],
        "态": "开",
    }


def 关会话(c, 会话号: str) -> dict:
    
    s = c.execute("SELECT 态 FROM 会话廊 WHERE 会话号=?", (会话号,)).fetchone()
    if s and s["态"] == "检疫":
        raise 闩异常("检疫会话禁止操作（关释撕裂已收口）")
    return 会话关释同票.同票关释(c, 会话号)


def 演示占线(c) -> dict:
    演示复位(c)
    return 开会话(c, "外设闪存")


def 演示植撕(c, 缺口名: str) -> dict:
    """关态缺口匣演示口：复位后装夹一个撕裂现场，供页面对照与揭证。"""
    演示复位(c)
    return 半截关释撕裂.装夹关态缺口(c, 缺口名)


def 核证(c) -> dict:
    占用 = [
        dict(r)
        for r in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall()
    ]
    开 = [
        dict(r)
        for r in c.execute("SELECT * FROM 会话廊 WHERE 态='开'").fetchall()
    ]
    租 = [
        dict(r)
        for r in c.execute("SELECT * FROM 租约簿 WHERE 态='有效'").fetchall()
    ]
    问题 = []
    租映射 = {r["租约号"]: r for r in 租}
    开会话映射 = {r["会话号"]: r for r in 开}
    for b in 占用:
        租约号 = b["持有租约"]
        if not 租约号 or 租约号 not in 租映射:
            问题.append(f"{会话关释同票.关释撕裂错码}:总线{b['总线键']}占用但无有效租约")
            continue
        t = 租映射[租约号]
        if t["总线键"] != b["总线键"]:
            问题.append(f"{会话关释同票.关释撕裂错码}:租约{租约号}总线键漂移")
        if t["持有会话"] not in 开会话映射:
            问题.append(f"{会话关释同票.关释撕裂错码}:租约{租约号}持有会话未开")
        else:
            s = 开会话映射[t["持有会话"]]
            if s["租约号"] != 租约号:
                问题.append(f"{会话关释同票.关释撕裂错码}:会话{s['会话号']}租约号不一致")
            if s["总线键"] != b["总线键"]:
                问题.append(f"{会话关释同票.关释撕裂错码}:会话{s['会话号']}总线键不一致")
    for s in 开:
        if not s["租约号"] or s["租约号"] not in 租映射:
            问题.append(f"{会话关释同票.关释撕裂错码}:开会话{s['会话号']}无有效租约")
    for t in 租:
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (t["总线键"],)).fetchone()
        if not bus or bus["占用态"] != "占用" or bus["持有租约"] != t["租约号"]:
            问题.append(f"{会话关释同票.关释撕裂错码}:有效租约{t['租约号']}未反映在总线占用")

    
    会话核 = 半截关释撕裂.扫描撕裂(c)
    撕裂行 = [x for x in 会话核 if not x["核对位"]]
    for x in 撕裂行:
        for q in x["问题"]:
            问题.append(
                f"{会话关释同票.关释撕裂错码}:会话{x['会话号']}{q}（占用灯{x['占用灯']}）"
            )
    return {
        "核对位": len(问题) == 0,
        "错码": "" if not 问题 else 会话关释同票.关释撕裂错码,
        "问题": 问题,
        "占用总线数": len(占用),
        "开会话数": len(开),
        "有效租约数": len(租),
        "检疫会话数": c.execute(
            "SELECT COUNT(*) FROM 会话廊 WHERE 态='检疫'"
        ).fetchone()[0],
        "会话核": 会话核,
    }
