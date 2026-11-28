# Shadowrocket-Rules

一份自用的 Shadowrocket 完整配置：**YouTube 满血去广告 + 防卡顿优化**，兼顾精细分流、防 DNS / WebRTC 泄露与国内服务直连。整合 Maasea 最新版 YouTube 增强双脚本（request / response），并针对新版 `ad_break` 中插广告与备用域名做了专项拦截。

配置文件：[`Shadowrocket.conf`](./Shadowrocket.conf)

---

## ✨ 功能特性

- **📹 YouTube 去广告（满血版）**
  - 集成 Maasea `YouTube.Enhance` 三合一脚本：响应脚本覆盖 `log_event | config`、`browse / next / player / search` 等接口；请求脚本处理 `initplayback` 播放请求与日志请求，含 `youtubei-att` 备用域名
  - URL Rewrite 拦截新版 `ad_break` 中插广告接口、广告统计与 `pagead / ptracking` 上报
  - 封禁 `googlevideo.com` 与 `youtubei` 接口的 UDP（QUIC），并全局 `block-quic = all-proxy`，防卡顿、防广告绕行
  - 脚本参数可调：歌词 / 字幕语言简体中文、屏蔽上传按钮与沉浸式入口（Shorts 默认保留，可在脚本参数中开启屏蔽）
- **🛑 全局广告拦截**：接入 Cats-Team AdRules 规则集，独立「广告拦截」策略组可切换 REJECT / DIRECT
- **🧱 DNS 防泄露**：BlockHttpDNS 规则集 + 劫持常见公共 DNS（8.8.8.8、1.1.1.1 等）的 53 端口请求；国内 DNS（223.5.5.5 / 119.29.29.29）直连解析，海外走代理加密 DNS
- **🛡️ WebRTC 防泄露**：STUN / TURN 常用端口（3478、5349、19302-19309）的境外 UDP 默认拦截，国内同端口流量直连放行
- **🧭 精细分流**：27 个策略组按服务拆分（见下表），AI 服务默认美国节点、TikTok 默认日本 / 狮城、谷歌默认日本节点、微软与苹果默认直连
- **🏦 金融专项**：汇丰香港、香港银行、券商服务独立成组，默认直连、可一键切香港节点
- **🇨🇳 国内优化**：微信 / QQ 图片域名真实 IP 直连、国内域名与 GEOIP CN 直连、局域网与私有地址绕过系统代理
- **🍎 苹果推送**：TCP 5223 端口独立走「苹果推送」组，避免推送延迟

## 🚀 导入方法

1. 复制配置地址：
   ```
   https://raw.githubusercontent.com/fuermosi0441/Shadowrocket-Rules/main/Shadowrocket.conf
   ```
2. 打开 Shadowrocket →「配置」→ 右上角「+」→「下载配置」，粘贴地址下载
3. 选中该配置 →「使用配置」
4. 在「服务器」页导入你自己的订阅 / 节点（本配置不含任何节点信息），回到首页开启连接

配置文件内已写入 `update-url`，在 Shadowrocket 内对配置执行「更新」即可拉取最新版。

## ⚠️ 使用前提

- **节点自备**：本仓库只提供规则与策略组，不包含任何代理服务器或订阅
- **必须开启 HTTPS 解密**：YouTube 脚本与 URL Rewrite 依赖 MITM。请在 Shadowrocket「配置 → 证书」中生成并安装 CA 证书，在 iOS「设置 → 通用 → 关于本机 → 证书信任设置」中开启完全信任，并确认配置的 HTTPS 解密已启用（本配置已内置所需 hostname 列表，并排除了华米、字节系等不兼容域名）
- **地区策略组为自动测速**：香港 / 台湾 / 日本 / 美国 / 狮城等地区组按节点名称关键词自动归类（url-test，每 900 秒测速），节点命名不含地区关键词的会被归入「其他节点」

## 🧩 策略组一览

| 策略组 | 类型 | 默认 / 说明 |
| --- | --- | --- |
| 🚀 节点选择 | select | 全局主开关 |
| 🇭🇰 香港节点 / 🇹🇼 台湾节点 / 🇯🇵 日本节点 / 🇺🇸 美国节点 / 🇸🇬 狮城节点 / 🌐 其他节点 | url-test | 按名称正则自动归类，900 秒自动测速 |
| 🛑 广告拦截 | select | 默认 REJECT |
| 🧱 DNS 防泄露 | select | 默认 REJECT |
| 🛡️ WebRTC 防泄露 | select | 默认 REJECT |
| 🤖 AI 服务 | select | 默认 🇺🇸 美国节点 |
| 📹 油管视频 | select | 默认 🚀 节点选择（谷歌翻译接口也归此组） |
| 🎵 TikTok | select | 默认 🇯🇵 日本节点 |
| 🔍 谷歌服务 | select | 默认 🇯🇵 日本节点 |
| Ⓜ️ 微软服务 | select | 默认 DIRECT |
| 📧 邮件服务 | select | 默认 PROXY |
| 🍏 苹果服务 | select | 默认 DIRECT |
| 🍎 苹果推送 | select | 走 TCP 5223 专项规则 |
| 📲 电报消息 | select | 默认 🚀 节点选择 |
| 🐱 代码托管 | select | GitHub / GitLab / Atlassian |
| 🏦 汇丰香港 / 🏦 香港银行 | select | 默认 DIRECT，可切香港节点 |
| 📈 券商服务 | select | 默认 🇭🇰 香港节点 |
| 🏠 私有网络 | select | 局域网、`.local`、反向解析域名 |
| 🔒 国内服务 | select | 默认 DIRECT |
| 🌍 非中国 | select | 默认 PROXY |
| 🐟 漏网之鱼 | select | FINAL 兜底，默认 PROXY |

## 📏 规则结构

`[Rule]` 按从上到下顺序匹配，主要由 21 个远程规则集 + 本地规则组成：

1. **去广告与 QUIC 拦截**（逻辑规则 + AdRules）
2. **高频本地规则**：微信 / QQ 相关域名、国内 AI 服务（豆包、DeepSeek 等）、局域网与私有域名、苹果推送端口
3. **专项分流**：DNS 防泄露、邮件、谷歌、AI、YouTube、TikTok、Google Voice、哔哩哔哩、电报、代码托管、微软、汇丰香港、香港银行、券商、苹果推送、苹果服务
4. **IP / GEOIP 收尾**：国内 IP 段、WebRTC 端口逻辑规则、GEOIP CN 直连，`FINAL` 交漏网之鱼

`[Host]` 将微信 localhost、局域网反向解析与苹果云服务域名交给系统 DNS；`[URL Rewrite]` 另含 `g.cn / google.cn` 跳转 `google.com`。

## 🙏 规则来源

- [Cats-Team/AdRules](https://github.com/Cats-Team/AdRules) — 广告拦截规则集
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) — YouTube、TikTok、Telegram、微软、中国域名等规则集
- [LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules) — 邮件、谷歌、AI、汇丰香港、香港银行、券商、苹果规则集
- [Maasea/sgmodule](https://github.com/Maasea/sgmodule) — YouTube 增强脚本
- [Script-Hub-Org/Script-Hub](https://github.com/Script-Hub-Org/Script-Hub) — 脚本转换工具

## 📝 说明

- 本配置为个人自用整理，规则集版权归各原作者所有
- YouTube 去广告效果受官方接口变动影响，失效时优先更新 Maasea 脚本与本配置
- 请勿将导出的个人配置（含证书信息）公开分享
