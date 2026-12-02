import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import { 占用灯 } from "../components.jsx";

export default function 总线台() {
  const [rows, setRows] = useState([]);
  const [核, set核] = useState([]);
  const reload = () =>
    Promise.all([取("/总线台"), 取("/总线验")]).then(([b, v]) => {
      setRows(b);
      set核(v.会话核 || []);
    });
  useEffect(() => { reload(); }, []);
  const 灯 = (r) => {
    if (r.占用态 !== "占用") return "灰";
    const 撕裂红 = 核.some(
      (x) => x.总线键 === r.总线键 && x.占用灯 === "红" && x.占用态 === "占用"
    );
    return 撕裂红 ? "红" : "绿";
  };
  return (
    <div>
      <h1 className="题">总线台</h1>
      <p className="述">每条总线的协议、占用灯与持有租约。占用绿必须对上有效租约；关释撕裂亮红，禁止假亮绿。</p>
      <div className="行"><button className="次" onClick={reload}>刷新</button></div>
      <div className="表壳">
        <table className="表">
          <thead>
            <tr><th>总线键</th><th>板号</th><th>总线名</th><th>协议</th><th>占用灯</th><th>持有租约</th><th>关释票</th><th>更新时</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.总线键}>
                <td>{r.总线键}</td>
                <td>{r.板号}</td>
                <td>{r.总线名}</td>
                <td>{r.协议}</td>
                <td><占用灯 灯={灯(r)} /></td>
                <td>{r.持有租约}</td>
                <td>{r.关释票}</td>
                <td>{r.更新时}</td>
              </tr>
            ))}
            {!rows.length && <tr><td colSpan={8} className="空">暂无行</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
