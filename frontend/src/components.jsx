import React from "react";

export function 会话徽章({ 态 }) {
  const 类 = 态 === "开" ? "徽章-开" : 态 === "检疫" ? "徽章-检疫" : "徽章-关";
  return <span className={`徽章 ${类}`}>{态}</span>;
}

export function 占用灯({ 灯 }) {
  const 文 = 灯 === "绿" ? "占用" : 灯 === "红" ? "撕裂占用" : "空闲";
  return <span className={`占用灯 占用灯-${灯}`}>{文}</span>;
}
