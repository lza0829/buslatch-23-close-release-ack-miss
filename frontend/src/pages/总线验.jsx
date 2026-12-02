import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import { 会话徽章, 占用灯 } from "../components.jsx";

export default function 总线验() {
  const [v, setV] = useState(null);
  const reload = () => 取("/总线验").then(setV);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">总线验</h1>
      <p className="述">关释核证按会话号交回会话态、租约态、占用态、占用灯、核对位。核对位与关释撕裂错码同屏；揭证负例只盯占用灯一列。</p>
      <div className="行"><button className="次" onClick={reload}>重新核证</button></div>
      {v && (
        <>
          <p className={v.核对位 ? "通" : "断"}>
            {v.核对位 ? "核对位通过" : `核对位失败 · 错码 ${v.错码}`}
          </p>
          <div className="格">
            <div className="格项"><b>{v.占用总线数}</b><span>占用总线数</span></div>
            <div className="格项"><b>{v.开会话数}</b><span>开会话数</span></div>
            <div className="格项"><b>{v.有效租约数}</b><span>有效租约数</span></div>
            <div className="格项"><b>{v.检疫会话数}</b><span>检疫会话数</span></div>
          </div>
          {!!v.问题?.length && <pre className="码">{v.问题.join("\n")}</pre>}
          <div className="表壳">
            <table className="表">
              <thead>
                <tr><th>会话号</th><th>会话态</th><th>租约态</th><th>占用态</th><th>占用灯</th><th>核对位</th><th>错码</th></tr>
              </thead>
              <tbody>
                {(v.会话核 || []).map((x) => (
                  <tr key={x.会话号}>
                    <td>{x.会话号}</td>
                    <td><会话徽章 态={x.会话态} /></td>
                    <td>{x.租约态}</td>
                    <td>{x.占用态}</td>
                    <td><占用灯 灯={x.占用灯} /></td>
                    <td className={x.核对位 ? "通" : "断"}>{x.核对位 ? "同票" : "撕裂"}</td>
                    <td>{x.错码}</td>
                  </tr>
                ))}
                {!(v.会话核 || []).length && <tr><td colSpan={7} className="空">暂无会话</td></tr>}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
