import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import { 会话徽章, 占用灯 } from "../components.jsx";

function 推灯(行, 总线映射, 核映射) {
  const 核 = 核映射[行.会话号];
  if (核) return 核.占用灯;
  const b = 总线映射[行.总线键];
  if (b && b.占用态 === "占用") return "绿";
  return "灰";
}

export default function 会话廊() {
  const [rows, setRows] = useState([]);
  const [总线, set总线] = useState([]);
  const [核, set核] = useState([]);
  const [缺口匣, set缺口匣] = useState([]);
  const [外设号, set外设号] = useState("外设闪存");
  const [err, setErr] = useState("");
  const reload = () =>
    Promise.all([取("/会话廊"), 取("/总线台"), 取("/总线验"), 取("/关释/缺口匣")]).then(
      ([s, b, v, x]) => {
        setRows(s);
        set总线(b);
        set核(v.会话核 || []);
        set缺口匣(x);
      }
    );
  useEffect(() => { reload(); }, []);
  const 开 = () => {
    setErr("");
    递("/会话廊/开", { 外设号 }).then(reload).catch((e) => { setErr(String(e.message || e)); reload(); });
  };
  const 关 = (会话号) => {
    setErr("");
    递("/会话廊/关", { 会话号 }).then(reload).catch((e) => setErr(String(e.message || e)));
  };
  const 植撕 = (缺口名) => {
    setErr("");
    递("/演示/植撕", { 缺口名 }).then(reload).catch((e) => setErr(String(e.message || e)));
  };
  const 总线映射 = Object.fromEntries(总线.map((b) => [b.总线键, b]));
  const 核映射 = Object.fromEntries(核.map((x) => [x.会话号, x]));
  return (
    <div>
      <h1 className="题">会话廊</h1>
      <p className="述">开会话占租约；同总线第二开失败闭。关会话与释租同票，关成功瞬时占用到空闲。会话态徽章与占用灯分列同源、禁止同色。</p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <input value={外设号} onChange={(e) => set外设号(e.target.value)} style={{ background: "#0d1b26", color: "#d8e8ef", border: "1px solid #1c3342", padding: "0.45rem 0.6rem" }} />
        <button className="主钮" onClick={开}>开会话</button>
        <button className="次" onClick={reload}>刷新</button>
      </div>
      <div className="表壳">
        <table className="表">
          <thead>
            <tr><th>会话号</th><th>外设号</th><th>会话态</th><th>占用灯</th><th>租约号</th><th>关释票</th><th>开时</th><th>关时</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.会话号}>
                <td>{r.会话号}</td>
                <td>{r.外设号}</td>
                <td><会话徽章 态={r.态} /></td>
                <td><占用灯 灯={推灯(r, 总线映射, 核映射)} /></td>
                <td>{r.租约号}</td>
                <td>{r.关释票}</td>
                <td>{r.开时}</td>
                <td>{r.关时}</td>
              </tr>
            ))}
            {!rows.length && <tr><td colSpan={8} className="空">暂无行</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="行" style={{ marginTop: "0.8rem" }}>
        {rows.filter((r) => r.态 === "开").map((r) => (
          <button key={r.会话号} className="次" onClick={() => 关(r.会话号)}>关闭 {r.会话号}</button>
        ))}
      </div>

      <section className="关释湾">
        <h2>关释湾 · 关态缺口匣（夹具/揭证专用）</h2>
        <p className="述">装夹撕裂现场后去总线验揭证：负例只盯占用灯一列，红不得假亮绿；关成功瞬时占用水位必须到空闲。</p>
        <div className="行">
          {缺口匣.map((x) => (
            <button key={x.缺口名} className="次" onClick={() => 植撕(x.缺口名)}>
              {x.缺口名}（灯{x.预期占用灯}）
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
