# Shadowrocket & Stash 融合规则（AI 分流 + 去广告）

本仓库自动融合以下两份 Shadowrocket 配置，并通过 GitHub Actions 每日定时追踪上游更新，同时提供配套的 Stash (Clash.Meta) 配置：

1. **[LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)**
   - 完整的 AI 服务分流（`AI.list`，支持 OpenAI / Claude / Gemini / Grok / Perplexity / Cursor 等，默认走美国节点）
   - 国内直连 AI（豆包、DeepSeek 等直连，不绕路）
   - DNS 防泄露（`cloudflare-dns.com#proxy` + `BlockHttpDNS`）、WebRTC 防泄露、苹果服务/推送、香港银行与券商、GitHub/Google/Microsoft/Telegram 等精细分流
2. **[ddgksf2013/Shadowrocket.conf](https://ddgksf2013.top/Profile/Shadowrocket.conf)**
   - **去广告规则**：`Cats-Team/AdRules`（已映射为独立策略组 `🛑 广告拦截`，默认 `REJECT`，可在需要时临时切换 `DIRECT`）
   - **YouTube 去广告增强**：屏蔽 `googlevideo.com` / `youtubei.googleapis.com` QUIC UDP 流量 + URL 重写拦截广告请求 + Maasea YouTube 去广告脚本（已填入合法 JSON 默认参数）
   - **补充媒体分流**：新增 `🇸🇬 狮城节点`、`🎵 TikTok` 策略组及 `GoogleVoice` 分流
   - **TestFlight DNS 优化**：`*testflight.apple.com = server:8.8.4.4`

### 本仓库定制优化
- **修正 `AdRules` 规则优先级**：将微信/QQ（含 `dns.weixin.qq.com.cn`）、私有网络以及 B 站视频调度 `httpdns.bilivideo.com` 提前至 `AdRules` 之前，避免国内 App 误杀重试卡顿。
- **新增 `🎬 AGE动漫` 专属分流**：`wuzhoupai.com` 直连，`agedm.io` / `xzcs3zlph.com` 走 `🎬 AGE动漫` 策略组（默认优先香港/狮城/日本，可一键切直连），国内封面图床（`toutiaoimg.com`、`bdxiguaimg.com`、`hdslb.com`、`cache123.com`）直连加速。
- **保护本地 CA 证书**：生成 `Shadowrocket.conf` 时自动忽略空的 `ca-passphrase` 与 `ca-p12` 字段，远程更新配置时不会覆盖本地已配置的 MITM CA 证书。
- **同步提供 `Stash.yaml`**：将分流规则、Clash `rule-providers`、国内 DoH + 海外 fallback DNS、以及 YouTube 去广告脚本原生适配为 Stash 配置。

---

## 远程订阅链接

### Shadowrocket（小火箭）
```text
https://raw.githubusercontent.com/fuermosi0441/Shadowrocket-Rules/refs/heads/main/Shadowrocket.conf
```
打开 Shadowrocket -> **配置** -> 右上角 `+` -> **添加配置** -> 粘贴链接下载并启用，随后在首页添加你的机场节点或订阅即可。

### Stash
- **GitHub Raw（需在代理连通状态下导入）**：
  ```text
  https://raw.githubusercontent.com/fuermosi0441/Shadowrocket-Rules/refs/heads/main/Stash.yaml
  ```
- **jsDelivr CDN（国内直连避免 TLS 报错）**：
  ```text
  https://cdn.jsdelivr.net/gh/fuermosi0441/Shadowrocket-Rules@main/Stash.yaml
  ```
在 Stash 中导入机场订阅后，将 `Stash.yaml` 作为配置/覆写应用（`proxy-groups` 已开启 `include-all: true`，会自动加载你的节点）。

---

## 开启 HTTPS 解密（用于 YouTube 去广告与模块）

1. Shadowrocket 中点击当前配置右侧 `ⓘ` -> **HTTPS 解密** -> 开启 **HTTPS 解密** -> **生成新的 CA 证书** -> **安装证书**。
2. 打开 iOS **设置** -> **已下载描述文件** -> 安装 Shadowrocket 证书。
3. 打开 iOS **设置** -> **通用** -> **关于本机** -> **证书信任设置** -> 开启对应 Shadowrocket 证书的完全信任。

> **提示**：后续在 Shadowrocket 中直接对当前配置点击「更新」时，本地已信任的 CA 证书会自动保留，无需重新生成或重装系统描述文件。

---

## 自动追踪更新与本地手动生成

- **GitHub Actions 自动更新**：`.github/workflows/update.yml` 每天北京时间 **10:00** 自动拉取上游更新并重新生成 `Shadowrocket.conf`；也可在 **Actions -> Update Shadowrocket Rules -> Run workflow** 手动触发。
- **本地手动更新**：
  ```bash
  python3 scripts/merge_configs.py --output Shadowrocket.conf
  ```
