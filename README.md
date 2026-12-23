# Proxy Resource Hub

[![Sync generated rules](https://github.com/allen0039/proxy-resource-hub/actions/workflows/sync-generated-rules.yml/badge.svg)](https://github.com/allen0039/proxy-resource-hub/actions/workflows/sync-generated-rules.yml)

面向 Mihomo、Surge、Shadowrocket、Quantumult X、Loon 和 Egern 的公开脱敏配置与分流规则仓库。配置模板包含地区节点策略、AI、媒体、Apple、PT、海淘和 CDN 等规则，并由 GitHub Actions 自动校验和生成。

> [!IMPORTANT]
> `Configs/tool_config/` 中的文件是公开模板，不包含真实订阅、节点密码或个人密钥。导入前请复制到本地私人文件，替换占位符；不要把填写后的私人配置提交到 GitHub。

## 配置文件

| 客户端 | 配置文件 | 说明 |
| --- | --- | --- |
| Mihomo / Clash Meta / OpenClash | [mihomo_allen.yaml](Configs/tool_config/mihomo_allen.yaml) | 默认关闭 Tailscale，按注释开启 |
| Surge for iPhone / iPad | [surge_ios_allen.conf](Configs/tool_config/surge_ios_allen.conf) | 默认关闭 Tailscale，按注释开启 |
| Surge for Mac | [surge_mac_allen.conf](Configs/tool_config/surge_mac_allen.conf) | 使用 Surge 原生 `Tailnet` |
| Shadowrocket | [shadowrocket_allen.conf](Configs/tool_config/shadowrocket_allen.conf) | 在首页添加名为「订阅一」的订阅 |
| Quantumult X | [quantumultx_allen.conf](Configs/tool_config/quantumultx_allen.conf) | 不包含内置 Tailscale 配置 |
| Loon | [loon_allen.lcf](Configs/tool_config/loon_allen.lcf) | 使用系统 Tailscale 或其他兼容方案 |
| Egern | [egern_byallen.yaml](Configs/tool_config/egern_byallen.yaml) | 使用系统 Tailscale 或其他兼容方案 |

每个文件均提供 [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/)。Raw 地址用于下载模板，不建议直接作为远程配置长期使用。

## 快速开始

1. 下载对应客户端的模板，复制为私人副本。
2. 将 `订阅一` 中的 `获取到的订阅链接` 替换为自己的订阅 URL。默认只启用 `订阅一`，请保留名称，以免策略组无法读取节点。Shadowrocket 在首页添加同名订阅，不需要把订阅 URL 写入配置。
3. Mihomo 面板连接控制接口时填写 `secret`（示例为 `mihomo`）。控制接口监听所有网卡，请用防火墙限制访问，不要暴露到公网。Surge 的订阅地址位于 `[Proxy Group]` 的 `policy-path=`。
4. 导入客户端并更新节点、规则和远程资源。
5. 确认地区组和 `Final` 有可用节点后，再按需启用 MITM、脚本或插件。

### Mihomo Tailscale

`mihomo_allen.yaml` 是唯一模板，Tailscale 默认关闭。使用支持 `type: tailscale` 的 Mihomo 内核时，可在自己的副本按文件头说明开启：

1. 取消 `proxies` 中整个 Tailscale 示例块的注释，保留 YAML 缩进，并填写自己的 `auth-key`。
2. 取消 `dns.nameserver-policy` 的 `+.ts.net` 映射和 `rules` 中 `DOMAIN-SUFFIX,ts.net,Tailscale` 的注释。
3. 重新载入，用设备的完整 `*.ts.net` 域名验证，无须在策略页选择。关闭时重新注释这三处并重新载入。

Mihomo 安卓端对内置 Tailscale 出口的延迟测速支持取决于内核版本，测速失败不等于连接不可用，应通过实际访问 Tailscale 设备验证。

### Surge iPhone Tailscale

`surge_ios_allen.conf` 默认关闭 Tailscale。需要使用时，按文件头的说明取消 `Tailnet` 出口、`[Tailscale home-tailnet]` 段、策略组及相关规则的注释，再在 Surge 的 Tailscale 策略编辑器中完成交互登录。

Surge Mac 使用原生 `Tailnet` 配置；Shadowrocket、Quantumult X、Loon 和 Egern 模板不添加非原生 Tailscale 字段，避免导入后出现兼容性问题。

## 规则资源

规则按客户端格式生成，主要包括：

- AI 与 Google/Gemini；
- Apple、iCloud、Private Relay；
- YouTube、Telegram、Netflix、Spotify、TikTok、游戏和媒体；
- PT 站点、海淘购物；
- CDN、下载、直连和地区规则；
- Egern 原生 YAML 规则及 Quantumult X/Loon 的 SKK 转换规则。

规则源位于 `Rules/Source/`，生成产物位于 `Rules/Mihomo/`、`Rules/Surge/`、`Rules/Shadowrocket/`、`Rules/QuantumultX/`、`Rules/Loon/` 和 `Rules/Egern/`。普通规则使用公开远程 URL，配置模板会按客户端语法引用它们。

## 规则订阅地址

以下规则由 `Rules/Source/allenrules/` 中的源文件生成，源文件是唯一维护入口。
源文件包括 `Rules/Source/allenrules/direct.list`、`Rules/Source/allenrules/hk.list`、`Rules/Source/allenrules/us.list`、`Rules/Source/allenrules/jp.list`、`Rules/Source/allenrules/sg.list` 和预留的 `Rules/Source/allenrules/eu.list`。欧洲源暂时为空，`nodeseek.com` 继续由各客户端本地规则分到日本节点。

| 规则 | Mihomo | Surge | Shadowrocket | Quantumult X | Loon |
| --- | --- | --- | --- | --- | --- |
| 自定义直连 | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Mihomo/Custom/direct.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/direct.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Shadowrocket/Custom/direct.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/QuantumultX/Custom/direct.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/direct.list) |
| 香港节点 | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Mihomo/Custom/hk.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/hk.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Shadowrocket/Custom/hk.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/QuantumultX/Custom/hk.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/hk.list) |
| 美国节点 | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Mihomo/Custom/us.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/us.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Shadowrocket/Custom/us.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/QuantumultX/Custom/us.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/us.list) |
| 日本节点 | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Mihomo/Custom/jp.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/jp.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Shadowrocket/Custom/jp.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/QuantumultX/Custom/jp.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/jp.list) |
| 新加坡节点 | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Mihomo/Custom/sg.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/sg.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Shadowrocket/Custom/sg.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/QuantumultX/Custom/sg.list) | [订阅](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/sg.list) |
| 欧洲节点 | — | — | — | — | — |

UU 远程规则源为 `Rules/Source/allenrules/uuyuancheng.list`，对应生成结果 [Surge](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Surge/Custom/uuyuancheng.list) 和 [Loon](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Rules/Loon/Custom/uuyuancheng.list)。生成结果，禁止手动编辑。

## 安全与脱敏

公开模板会将订阅 URL、控制器口令、UUID、节点认证、Tailscale `auth-key`、证书和私钥替换为占位内容。生成工具为 [`tools/sanitize_tool_configs.py`](tools/sanitize_tool_configs.py)，本地生成方式：

```bash
python3 tools/sanitize_tool_configs.py \
  --source-dir "<PRIVATE_CONFIG_DIR>" \
  --output-dir Configs/tool_config
```

提交前请检查：

- 没有真实订阅 URL、token、密码或证书；
- 没有设备私有 IP、主机名或 Tailscale 密钥；
- `CHANGE_ME` 和 `获取到的订阅链接` 仍为占位符；
- 配置语法和规则引用均通过测试。

## 自动化维护

可直接在 GitHub 网页编辑 `main` 上的 `Rules/Source/` 源文件并提交。不要手动编辑客户端生成文件；例如新加坡分流应改 `Rules/Source/allenrules/sg.list`。`Sync generated rules` 会自动验证并发布 Mihomo、Surge、Shadowrocket、Quantumult X、Loon 和 Egern 的对应规则，再核对启用的自有订阅地址与发布内容是否一致。

- 自定义直连、四个已发布地区以及域名类规则覆盖六类客户端；欧洲源暂时为空，UU 进程规则只生成给已订阅它的 Surge 和 Loon。私有域名仅在本地配置，不要提交。
- `Update SKK rules` 定时更新第三方派生规则；直接引用第三方的规则由上游维护。`Rules/Apple/PrivateRelay.list` 是直接订阅的独立规则，不经过转换。
- 欧洲分流订阅已从 `Custom/de` 更名为 `Custom/eu`；旧的 `Regional` 和 `Personal` 地址已下线。日常更新规则源不必重新导入配置。Actions 成功后，客户端按各自的刷新周期拉取，也可手动更新远程规则。若动作失败，查看失败步骤；修正源文件后重新提交，或从 Actions 手动运行 `Sync generated rules`。同步也会每天补跑一次。

本地可运行：

```bash
python3 tools/generate_rules.py
python3 tools/generate_rules.py --check
python3 -m unittest discover -s tests -v
```

仓库只接受公开脱敏内容。私人订阅、真实节点、证书、密钥和本地设备规则应保留在仓库外。
