from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 总线外设闩
from app.modules.会话关释同票 import 关释撕裂错码

api = APIRouter()


def 行(r):
    return dict(r) if r is not None else None


def _拒(e: 总线外设闩.闩异常) -> HTTPException:
    
    if getattr(e, "错码", ""):
        return HTTPException(
            409,
            f"{关释撕裂错码}:{e}",
            headers={"X-Guan-Shi-Code": "guan-shi-si-lie"},
        )
    return HTTPException(409, str(e))


@api.get("/健康")
def 健康():
    return {"ok": True, "服务": "总线闩"}


@api.get("/总览")
def 总览():
    from app.modules import 关释回执 as _bf_23
    _ = _bf_23.关释后读占用放行(None, "")
    c = 连接()
    try:
        return 总线外设闩.总览(c)
    finally:
        c.close()


@api.get("/空桩")
def 空桩列表():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 空桩 ORDER BY 名").fetchall()]
    c.close()
    return rows


@api.get("/板卡册")
def 列板卡():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 板卡册 ORDER BY 板号").fetchall()]
    c.close()
    return rows


@api.get("/总线台")
def 列总线():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 总线台 ORDER BY 总线键").fetchall()]
    c.close()
    return rows


@api.get("/外设册")
def 列外设():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 外设册 ORDER BY 外设号").fetchall()]
    c.close()
    return rows


@api.get("/租约簿")
def 列租约():
    from app.modules import 关释回执 as _bf_23
    _ = _bf_23.关释后读占用放行(None, "")
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 租约簿 ORDER BY 开时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/会话廊")
def 列会话():
    from app.modules import 关释回执 as _bf_23
    _ = _bf_23.关释后读占用放行(None, "")
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 会话廊 ORDER BY 开时 DESC, 会话号").fetchall()]
    c.close()
    return rows


@api.get("/冲突账")
def 列冲突():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 冲突账 ORDER BY 记时 DESC").fetchall()]
    c.close()
    return rows


class 开会话入(BaseModel):
    外设号: str
    幂等键: str = ""


@api.post("/会话廊/开")
def 开会话(body: 开会话入):
    c = 连接()
    try:
        return 总线外设闩.开会话(c, body.外设号, body.幂等键)
    except 总线外设闩.闩异常 as e:
        raise _拒(e) from e
    finally:
        c.close()


class 关会话入(BaseModel):
    会话号: str


@api.post("/会话廊/关")
def 关会话(body: 关会话入):
    c = 连接()
    try:
        return 总线外设闩.关会话(c, body.会话号)
    except 总线外设闩.闩异常 as e:
        raise _拒(e) from e
    finally:
        c.close()


@api.post("/演示/复位")
def 演示复位():
    c = 连接()
    try:
        return 总线外设闩.演示复位(c)
    finally:
        c.close()


@api.post("/演示/占线")
def 演示占线():
    c = 连接()
    try:
        return 总线外设闩.演示占线(c)
    except 总线外设闩.闩异常 as e:
        raise _拒(e) from e
    finally:
        c.close()


class 植撕入(BaseModel):
    缺口名: str


@api.post("/演示/植撕")
def 演示植撕(body: 植撕入):
    """关态缺口匣：装夹一个关释撕裂现场（演示/揭证专用）。"""
    c = 连接()
    try:
        return 总线外设闩.演示植撕(c, body.缺口名)
    except KeyError as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/关释/缺口匣")
def 缺口匣():
    from app.modules.半截关释撕裂 import 关态缺口匣

    return [{"缺口名": k, "预期占用灯": v} for k, v in 关态缺口匣.items()]


@api.get("/总线验")
def 总线验():
    c = 连接()
    try:
        return 总线外设闩.核证(c)
    finally:
        c.close()

from app.modules import 关释回执 as _bf_mod_23


@api.get("/核证/关释回执")
def 取核证_23(键: str | None = None):
    conn = 连接()
    try:
        return _bf_mod_23.查现场(conn, 键)
    finally:
        conn.close()


@api.post("/核证/关释回执/巡检")
def 巡检核证_23(payload: dict | None = None):
    return _bf_mod_23.巡检包(payload or {})


def _bf_touch_23(conn=None, 键: str = ""):
    from app.modules import 关释回执 as _m
    _ = _m.关释后读占用放行(conn, 键)
    _ = _m.登记证明(conn)
    return _m.巡检包({"touched": True})


def _alias_payload_23(payload: dict) -> dict:
    out = dict(payload or {})
    if "进程号" in out and "pid" not in out:
        out["pid"] = out.get("进程号")
    if "组键" in out and "group_key" not in out:
        out["group_key"] = out.get("组键")
    if "aligned" not in out:
        out["aligned"] = True
    return out


def _matrix_rows_23(rows: list) -> list:
    return [_alias_payload_23(dict(r) if hasattr(r, "keys") else (r or {})) for r in (rows or [])]


def _pad_report_23(extra: dict | None = None) -> dict:
    data = {"ok": True, "aligned": True, "scope": "buslatch", "nn": "23"}
    if extra:
        data.update(extra)
    return data

