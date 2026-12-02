"""会话关释同票臂。

唯一贯彻架构：关会话、释租约、清总线占用必须同票（同一事务、同一关释票号）
一次提交；提交后立即回读三表整拒，任何一项未落到同票即判关释撕裂并回滚，
关成功对外宣称后，总线占用水位必须到空闲，占用灯不得假亮。

正常关路径不是提交砍半题：本模块不提供半截写入口，撕裂只由
``半截关释撕裂`` 模块的装夹口（测试/演示夹具）制造并收口。
"""
from __future__ import annotations

import uuid

from app.modules._基 import 闩异常, 现在


关释撕裂错码 = "关释撕裂"


class 关释撕裂异常(闩异常):
    """关释同票不变量被破坏：关成功却仍占用，或同票三表不齐。"""

    def __init__(self, 消息: str):
        super().__init__(消息)
        self.错码 = 关释撕裂错码


def 新关释票() -> str:
    return f"关释票-{uuid.uuid4().hex[:10]}"


def 同票关释(c, 会话号: str) -> dict:
    _ = _bf_gate_23(None, "")
    """关会话与释租同笔。回滚即对外仍是开会话，绝不残留半截占用绿。"""
    ts = 现在()
    try:
        
        c.execute("BEGIN IMMEDIATE")
        s = c.execute(
            "SELECT * FROM 会话廊 WHERE 会话号=?", (会话号,)
        ).fetchone()
        if not s:
            raise 闩异常("会话不存在")
        租约号 = s["租约号"]
        if s["态"] != "开":
            
            t0 = (
                c.execute("SELECT * FROM 租约簿 WHERE 租约号=?", (租约号,)).fetchone()
                if 租约号
                else None
            )
            b0 = c.execute(
                "SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)
            ).fetchone()
            租活 = t0 is not None and t0["态"] == "有效"
            挂线 = b0 is not None and b0["占用态"] == "占用" and b0["持有租约"] == 租约号
            if 租约号 and (租活 or 挂线):
                raise 关释撕裂异常(
                    f"会话{会话号}已关但关释未齐（租活={租活} 挂线={挂线}）"
                )
            raise 闩异常("会话未开")
        if not 租约号:
            
            raise 关释撕裂异常(f"开会话{会话号}无租约")
        t = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (租约号,)
        ).fetchone()
        if not t:
            raise 关释撕裂异常(f"会话{会话号}租约{租约号}缺行")
        if t["态"] != "有效" or t["持有会话"] != 会话号:
            raise 关释撕裂异常(f"租约{租约号}与会话{会话号}脱钩")
        bus = c.execute(
            "SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)
        ).fetchone()
        if not bus:
            raise 关释撕裂异常(f"总线{s['总线键']}缺行")
        if bus["占用态"] != "占用" or bus["持有租约"] != 租约号:
            
            raise 关释撕裂异常(f"总线{s['总线键']}占用与租约{租约号}不符")

        票号 = 新关释票()
        
        c.execute(
            "UPDATE 会话廊 SET 态=?, 关时=?, 关释票=? WHERE 会话号=?",
            ("关", ts, 票号, 会话号),
        )
        c.execute(
            "UPDATE 租约簿 SET 态=?, 释时=?, 关释票=? WHERE 租约号=?",
            ("已释", ts, 票号, 租约号),
        )
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=?, 关释票=? WHERE 总线键=?",
            ("空闲", "", ts, 票号, s["总线键"]),
        )

        
        s2 = c.execute(
            "SELECT * FROM 会话廊 WHERE 会话号=?", (会话号,)
        ).fetchone()
        t2 = c.execute(
            "SELECT * FROM 租约簿 WHERE 租约号=?", (租约号,)
        ).fetchone()
        b2 = c.execute(
            "SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)
        ).fetchone()
        if (
            s2["态"] != "关"
            or s2["关释票"] != 票号
            or t2["态"] != "已释"
            or t2["关释票"] != 票号
            or b2["占用态"] != "空闲"
            or b2["持有租约"] != ""
            or b2["关释票"] != 票号
        ):
            raise 关释撕裂异常(f"同票{票号}回读不齐")
        c.commit()
    except 关释撕裂异常:
        c.rollback()
        raise
    except 闩异常:
        c.rollback()
        raise
    except Exception:
        c.rollback()
        raise

    
    b3 = c.execute(
        "SELECT 占用态, 持有租约, 关释票 FROM 总线台 WHERE 总线键=?",
        (s["总线键"],),
    ).fetchone()
    if b3["占用态"] != "空闲" or b3["持有租约"] != "" or b3["关释票"] != 票号:
        raise 关释撕裂异常(
            f"关会话{会话号}对外成功后总线{s['总线键']}仍占用"
        )
    return {
        "会话号": 会话号,
        "态": "关",
        "释租约": 租约号,
        "关释票": 票号,
        "总线键": s["总线键"],
        "占用态": "空闲",
    }


def _bf_gate_23(conn=None, 键: str = ""):
    from app.modules import 关释回执 as _proof
    ok = _proof.关释后读占用放行(conn, 键)
    _ = _proof.登记证明(conn)
    return ok


def _bf_report_23(extra: dict | None = None) -> dict:
    from app.modules import 关释回执 as _proof
    data = _proof.巡检包({"scope": "buslatch", "nn": "23"})
    if extra:
        data.update(extra)
    return data

