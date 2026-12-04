# PrivateWebAgent — 本地后台浏览器自动化

A lightweight local Playwright execution layer for AI assistants, with isolated persistent browser profiles, headless navigation, structured JSON output and Discourse search. It can be invoked by a local terminal or by a trusted MCP terminal tool.

## 1. 安装
安装 Git、Python 3.11、Edge 或 Chrome。
```powershell
git clone https://github.com/YFmika-dot/PrivateWebAgent.git
cd PrivateWebAgent
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe selftest.py
```
如需 Playwright 自带 Chromium：运行 .\.venv\Scripts\python.exe -m playwright install chromium。程序依次尝试 Edge、Chrome、Chromium。

## 2. 网站登录
首次在独立浏览器中完成授权；将 profile 名和网址替换为目标网站：
```powershell
.\.venv\Scripts\python.exe agent.py --profile site1 login https://example.com --confirm-visible
```
完成登录后回到命令行按 Enter 保存并关闭。后续读取和搜索默认无头运行。每个网站使用独立 profile，同 profile 串行调用。登录状态由网站决定有效期；过期或换电脑时重新授权。

## 3. 日常读取与搜索
```powershell
.\.venv\Scripts\python.exe agent.py --profile test read https://example.com
.\.venv\Scripts\python.exe agent.py --profile forum search-discourse https://meta.discourse.org "browser automation" --limit 10
.\.venv\Scripts\python.exe agent.py --profile test batch actions.json
```
read 返回 URL、标题、正文、链接；search-discourse 返回帖子、日期、原帖链接、摘要。示例 actions.json：
```json
[{"op":"goto","url":"https://example.com"},{"op":"read"}]
```
batch 支持 click(selector)、fill(selector,text)、press(selector,key)、wait(selector)、scroll(dy)。

## 4. AI 远程调用
可配合 [YFY-LocalMCP](https://github.com/YFmika-dot/YFY-LocalMCP)，通过 OpenAI Secure MCP Tunnel 将 ChatGPT 工具调用转发至本机终端；直接联网和可选 HTTP 代理的部署步骤见该仓库。浏览器网络与 Tunnel 出站网络独立。也可使用其他受信任的本地终端或 MCP 客户端。此项目负责执行，AI 助手负责规划与筛选。

## 5. 排查与安全
- 401/403：确认网站权限，必要时通过对应 profile 重新登录。
- 429：停止批量检索，按网站要求退避。
- profile 占用：先关闭同 profile 的登录窗口或等待已有任务结束。
- 浏览器启动失败：检查 Edge、Chrome 或安装 Chromium。
- 中文关键词：使用 UTF-8 终端，直接传真实关键词，由程序进行 URL 编码。
- MCP 失联：检查 Tunnel Dashboard 与工具连通性。

profiles、Cookie、认证数据、日志及本地配置仅保留在自己的电脑上。仅在获得授权的网站上操作，遵守网站访问规则。涉及提交表单、发送消息或购买的操作应先由用户确认。测试使用独立 profile。自测覆盖后台浏览器、点击输入、读取和跨进程 Cookie 持久化。

## 6. Related projects
This repository is a small CLI, not a hosted autonomous browser agent.
- [Playwright MCP](https://github.com/microsoft/playwright-mcp)
- [browser-use](https://github.com/browser-use/browser-use)
- [OpenBrowser](https://github.com/buildingopen/openbrowser)