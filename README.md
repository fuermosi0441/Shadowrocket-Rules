# Shadowrocket 融合规则（AI 分流 + 去广告）

本仓库自动融合以下两份 Shadowrocket 配置，并通过 GitHub Actions 每日定时追踪上游更新，提供个人专属的远程订阅地址：

1. **[LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)**
   - 完整的 AI 服务分流（`AI.list`，支持 OpenAI / Claude / Gemini / Grok / Perplexity / Cursor 等，默认走美国节点）
   - 国内直连 AI（豆包、DeepSeek 等直连，不绕路）
   - DNS 防泄露（DoH + `BlockHttpDNS`）、WebRTC 防泄露、苹果服务/推送、香港银行与券商、GitHub/Google/Microsoft/Telegram 等精细分流
2. **[ddgksf2013/Shadowrocket.conf](https://ddgksf2013.top/Profile/Shadowrocket.conf)**
   - **去广告规则**：`Cats-Team/AdRules`（已映射为独立策略组 `🛑 广告拦截`，默认 `REJECT`，可在需要时临时切换 `DIRECT`）
   - **YouTube 去广告增强**：屏蔽 `googlevideo.com` / `youtubei.googleapis.com` QUIC UDP 流量 + URL 重写拦截广告请求 + Maasea YouTube 去广告脚本
   - **补充媒体分流**：新增 `🇸🇬 狮城节点`、`🎵 TikTok` 策略组及 `GoogleVoice` 分流
   - **TestFlight DNS 优化**：`*testflight.apple.com = server:8.8.4.4`

---

## 快速上手

### 1. 推送到你的 GitHub 仓库

在 GitHub 新建一个仓库（例如 `Shadowrocket-Rules`），然后在本地项目目录执行：

```bash
git init -b main
git add .
git commit -m "feat: initial merged Shadowrocket rules"
git remote add origin https://github.com/<你的用户名>/<你的仓库名>.git
git push -u origin main
```

### 2. 开启 GitHub Actions 自动追踪更新

推送后，进入仓库的 **Actions** 页面：
- 确认允许运行 Workflow（`permissions: contents: write` 已在 `.github/workflows/update.yml` 中配置）。
- 你可以手动点击 **Update Shadowrocket Rules -> Run workflow** 立即触发一次同步，之后每天北京时间 **10:00** 会自动拉取两份上游配置并合并；**仅当规则内容有实质变化时**才会提交更新。
- 首次 Action 运行后，`Shadowrocket.conf` 中的 `update-url` 会自动替换为你的仓库 Raw 地址。

### 3. 在 Shadowrocket 中远程订阅

打开 Shadowrocket（小火箭）-> **配置** -> 右上角 `+` -> **添加配置**，填入你的远程订阅链接：

```text
https://raw.githubusercontent.com/<你的用户名>/<你的仓库名>/refs/heads/main/Shadowrocket.conf
```

导入后点击使用该配置，再在首页添加你自己的节点/机场订阅即可。

### 4. 开启 HTTPS 解密（用于 YouTube 去广告）

如需启用 YouTube 去广告与 URL 重写脚本，请在手机端按顺序开启 MITM：
1. Shadowrocket 中点击当前配置右侧 `ⓘ` -> **HTTPS 解密** -> 开启 **HTTPS 解密** -> **生成新的 CA 证书** -> **安装证书**。
2. 打开 iOS **设置** -> **已下载描述文件** -> 安装 Shadowrocket 证书。
3. 打开 iOS **设置** -> **通用** -> **关于本机** -> **证书信任设置** -> 开启对应 Shadowrocket 证书的完全信任。

---

## 本地手动更新

如需本地测试或手动生成配置文件：

```bash
python3 scripts/merge_configs.py --output Shadowrocket.conf
```
