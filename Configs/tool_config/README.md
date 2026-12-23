# 新手配置使用指南

这里提供 Mihomo、Surge、Shadowrocket、Quantumult X、Loon 和 Egern 的七份完整配置模板。Mihomo 和 Surge iPhone 均默认关闭 Tailscale，可按各自配置的注释开启。

> [!IMPORTANT]
> 这些是公开脱敏模板，里面没有真实节点。必须先下载到本地，把 `获取到的订阅链接` 替换成自己的机场订阅，才能正常使用。

> 仓库提供由 `Rules/Source/allenrules/` 下六个源文件派生的 `Custom` 规则。一条直连与四个已发布地区规则当前有远程订阅，欧洲源暂时为空。请在自己的私人副本中填写节点订阅和其他私人信息。

> Google 与 Gemini 规则统一由 `Rules/Source/Google/google.txt` 维护，并生成各客户端的一条 `Google/google` 远程订阅；支持该远程规则的客户端会在通用 AI 规则之前加载。

> 以后要加入其他 Google 域名，在 `Rules/Source/Google/google.txt` 的对应分类下每行写一个即可，不用逐个改配置。

## 先安装客户端

### Apple 客户端

| 客户端 | 官方下载 | 说明 |
| --- | --- | --- |
| Surge for iPhone / iPad | [App Store](https://apps.apple.com/us/app/surge-5/id1442620678) | 对应 `surge_ios_allen.conf` |
| Surge for Mac | [Surge 官方网站](https://nssurge.com/) | 对应 `surge_mac_allen.conf`；Mac 版不通过 Mac App Store 提供 |
| Shadowrocket | [App Store](https://apps.apple.com/app/shadowrocket/id932747118) | 对应 `shadowrocket_allen.conf`；订阅在首页添加 |
| Quantumult X | [App Store](https://apps.apple.com/us/app/quantumult-x/id1443988620) | 对应 `quantumultx_allen.conf` |
| Loon | [App Store](https://apps.apple.com/us/app/loon/id1373567447) | 对应 `loon_allen.lcf` |
| Egern | [App Store](https://apps.apple.com/app/egern/id1616105820) | 对应 `egern_byallen.yaml` |

App Store 链接指向应用官方商店页面。部分应用可能未在所有国家或地区上架，需要使用已上架该应用的 Apple ID 地区。

### Mihomo 客户端推荐

`mihomo_allen.yaml` 是 Mihomo 配置文件，可以导入以下常用开源客户端：

| 项目 | 支持平台 | 官方下载 |
| --- | --- | --- |
| Clash Verge Rev | Windows、macOS、Linux | [GitHub Releases](https://github.com/clash-verge-rev/clash-verge-rev/releases) |
| FlClash | Android、Windows、macOS、Linux | [GitHub Releases](https://github.com/chen08209/FlClash/releases) |
| Clash Nyanpasu | Windows、macOS、Linux | [GitHub Releases](https://github.com/libnyanpasu/clash-nyanpasu/releases/latest) |

桌面端新手优先考虑 Clash Verge Rev；需要 Android 或多平台统一使用时可选择 FlClash。请只从项目官方 Releases 下载稳定版，不要使用来历不明的二次打包安装包。

## 只看这四步

1. 在下面表格中找到自己的客户端。
2. 点击 `Raw 下载`，把配置保存到本地。
3. 找到 `订阅一`，将其中的 `获取到的订阅链接` 替换为自己的订阅 URL。
4. 导入客户端，更新订阅和远程资源。

不要直接把本页或 Raw 地址当成远程配置订阅。公开模板需要填写私人信息，应该作为本地配置使用。

七份公开模板默认启用由六个源文件派生的五条远程规则订阅。欧洲节点策略组仍保留，未来在 `eu.list` 添加规则后再发布对应远程规则。

| 客户端 | 自定义远程规则已接入 |
| --- | --- |
| Mihomo | 启用 `Custom/{direct,hk,us,jp,sg}` |
| Surge Mac / iPhone | 同上，对应 `Rules/Surge/` |
| Shadowrocket | 同上，对应 `Rules/Shadowrocket/` |
| Quantumult X | 同上，对应 `Rules/QuantumultX/` |
| Loon | 同上，对应 `Rules/Loon/` |
| Egern | 同上，对应 `Rules/Egern/`，使用原生 YAML 规则 |

家宽节点策略组按节点名称匹配“家宽”、包含 `Blossom` 或以 `verizon` 结尾的名称（不区分大小写）；Egern 还保留“家用”“家庭”和独立 `ISP` 标签的匹配。地区故转、优选和其他地区组沿用家宽排除逻辑，排除这些家宽节点。家宽节点可作为 AI 和 Final 策略组的出口。仓库不包含真实节点、订阅地址或凭据；下载模板后仍需在本地填写私人订阅。

后续域名变更只在 `Rules/Source/allenrules/{direct,hk,us,jp,sg,eu}.list` 中维护；文件名决定规则策略。欧洲源有内容后，GitHub Actions 会重新生成对应客户端列表，客户端会按已配置的 86400 秒间隔更新这些资源。

## 我该下载哪个文件

| 你使用的客户端 | 下载文件 | 格式 |
| --- | --- | --- |
| Mihomo、Clash Meta、OpenClash | [mihomo_allen.yaml](mihomo_allen.yaml) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/mihomo_allen.yaml) | YAML |
| Surge for Mac | [surge_mac_allen.conf](surge_mac_allen.conf) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/surge_mac_allen.conf) | Surge 配置 |
| Surge for iPhone（Tailscale 默认关闭） | [surge_ios_allen.conf](surge_ios_allen.conf) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/surge_ios_allen.conf) | Surge 配置 |
| Shadowrocket | [shadowrocket_allen.conf](shadowrocket_allen.conf) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/shadowrocket_allen.conf) | Shadowrocket 配置 |
| Quantumult X | [quantumultx_allen.conf](quantumultx_allen.conf) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/quantumultx_allen.conf) | Quantumult X 配置 |
| Loon | [loon_allen.lcf](loon_allen.lcf) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/loon_allen.lcf) | Loon 配置 |
| Egern | [egern_byallen.yaml](egern_byallen.yaml) · [Raw 下载](https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/Configs/tool_config/egern_byallen.yaml) | Egern YAML 配置 |

## APNs 默认行为

仅 `surge_mac_allen.conf` 默认启用 Apple Push 代理；`surge_ios_allen.conf`、Shadowrocket、Egern、Loon、Quantumult X 和 Mihomo 默认关闭 APNs 专用代理设置，保留直连兜底。需要开启时按各配置内的 APNs 注释设置，并重新加载配置。私人配置中的 `Surge-iPhone-apns.conf` 是单独保留的接管版本。Loon 和 Quantumult X 的 `17.0.0.0/8` 隧道绕过也会影响此网段的其他 Apple 服务。

## 三分钟完成配置

### 第一步：下载并创建私人副本

打开对应的 `Raw 下载`，将文件保存到本地。建议保留一份未修改的原文件，再复制一份作为自己的私人配置。

私人配置中会包含机场订阅、节点密码和证书，不要上传到 GitHub、网盘公开链接或聊天群。

### 第二步：填写机场订阅

七份模板默认只启用 `订阅一`；`订阅二`、`订阅三` 和 `订阅四` 作为停用的预留项。Shadowrocket 的订阅不在配置文件中，首次使用只需在首页添加名为 `订阅一` 的订阅。

| 客户端 | 搜索位置 | 需要修改的内容 |
| --- | --- | --- |
| Mihomo | `proxy-providers` | 替换 `订阅一` 下的 `url` |
| Surge | `[Proxy Group]` | 替换 `订阅一` 行中的 `policy-path` |
| Shadowrocket | Shadowrocket 首页订阅 | 添加名称为 `订阅一` 的订阅；可选再添加 `订阅二` |
| Quantumult X | `[server_remote]` | 替换 `tag=订阅一` 这一行的 URL |
| Loon | `[Remote Proxy]` | 替换 `订阅一 =` 后面的 URL |
| Egern | `policy_groups` | 替换 `name: 订阅一` 下 `urls` 中的地址 |

只替换 URL，不要随意修改主订阅名称。地区策略组依赖该名称读取节点。

### 第三步：处理密码和证书

- Mihomo：`secret` 是网页面板连接控制接口时填写的口令，默认示例为 `mihomo`。
- 看到 `请在本机配置代理节点。`：这是单节点预留位置，不使用单节点可以不处理。
- 看到 `请在本机配置并信任 MitM 证书与口令。`：使用相关功能前，请在设备本机生成或导入证书与口令。

如果只需要基础分流，可以先不启用 MITM。依赖 HTTPS 解密的重写、脚本或插件会暂时不可用，但普通规则分流不受影响。

### 第四步：导入并更新

1. 把修改后的私人配置导入客户端。
2. 更新节点订阅、远程规则和插件资源。
3. 打开 `香港优选`、`日本优选`、`新加坡优选`、`美国优选`，确认能够看到节点。
4. 在通用代理入口和 `Final` 中选择默认出口；Quantumult X 的通用入口是内置小写 `proxy`。
5. 先测试网页、DNS 和直连站点，再按需开启 MITM、重写、脚本或插件。

## 各客户端具体改法

### Mihomo

需要修改：

```yaml
proxy-providers:
  订阅一:
    url: "获取到的订阅链接"

external-controller: 0.0.0.0:9090
secret: mihomo
```

操作要点：

1. 把 `url` 改成自己的订阅地址。
2. 网页面板连接时填写 `secret`。控制接口监听所有网卡，请用防火墙限制访问，不要把 `9090` 暴露到公网。
3. 保持 YAML 缩进，不要使用 Tab。
4. 加载配置后，在面板中更新 Proxy Provider。
5. 如需启用预留订阅，取消对应 Provider 整块的注释并填写 URL；需要该订阅参与的显式 `use` 列表也要加入其名称。

单节点写在 `proxies`，订阅节点由 `proxy-providers` 提供。模板中的 `proxy: DIRECT` 使用 Mihomo 内置直连出口，只表示直连下载订阅，不代表节点流量全部直连；无需额外定义名为“直连”的本地节点。策略组和规则 Provider 均显式声明完整字段，不使用可能被订阅转换工具忽略的 YAML 合并锚点。

### Surge for Mac / iPhone

需要修改：

```ini
订阅一 = select, policy-path=获取到的订阅链接, update-interval=21600
```

操作要点：

1. 只替换 `policy-path=` 后面的 URL。
2. 保留 `订阅一` 名称和后续参数。
3. 如需启用预留订阅，填写 URL、删除对应行开头的 `#`，再把该订阅名称加入 `全部节点` 的 `include-other-group`。
4. MITM 证书需要在 Surge 和系统中本地配置并信任。

Mac 和 iPhone 必须选择对应文件。公开模板不包含特定设备的来源 IP 直连规则；需要下载器直连保护时，请在私人副本中按实际设备地址配置。

### Quantumult X

需要修改：

```ini
[server_remote]
获取到的订阅链接, tag=订阅一, update-interval=21600, opt-parser=false, enabled=true

[server_local]
# 需要单节点时写在这里
```

操作要点：

1. 替换 `[server_remote]` 中 `tag=订阅一` 这一行的 URL。启用预留订阅时，还需将对应的 `enabled=false` 改为 `enabled=true`。
2. 原生 Quantumult X 订阅使用 `opt-parser=false`。
3. 需要转换的非原生订阅才使用 `opt-parser=true`。
4. 单节点添加到保留的 `[server_local]`。
5. 导入后更新节点资源和分流资源。

### Loon

需要修改：

```ini
[Remote Proxy]
订阅一 = 获取到的订阅链接,udp=true,skip-cert-verify=false,enabled=true
```

操作要点：

1. 只替换等号后的订阅 URL，保留其他参数。
2. `enabled=true` 表示启用，`enabled=false` 表示保留但停用。
3. 保持 `skip-cert-verify=false`，不要为了省事关闭证书校验。
4. 如果地区组没有节点，检查订阅节点名称能否匹配 `[Remote Filter]`。
5. MITM 类插件需要先安装并信任本地证书。

### Shadowrocket

操作要点：

1. 在 Shadowrocket 首页添加名称为 `订阅一` 的订阅；如需同时扫描第二个机场，再添加 `订阅二`。
2. 订阅 URL 只保存在 App 本地，不写入配置文件；不要把真实 URL 提交到公开仓库。
3. 导入 `shadowrocket_allen.conf` 后启用配置，在「代理分组」中选择 AI、媒体或社交出口。
4. 模板不包含 MITM、脚本、重写、证书和本地节点；如地区组为空，先确认首页订阅名称与模板一致。
5. Tailscale 默认关闭，需要时按配置内的注释在首页添加兼容节点或订阅后启用对应规则。

### Egern

需要修改：

```yaml
policy_groups:
  - external:
      name: 订阅一
      urls:
        - 获取到的订阅链接
```

操作要点：

1. 只替换 `urls` 下第一条 `获取到的订阅链接`。
2. 如需启用预留订阅，填写 URL、将对应的 `urls_disabled` 改为 `urls`，并把该订阅名称加入 `All Server` 的 `policies`。
3. 保留 `default_subscription_group: 订阅一` 和 `default_proxy_group: Proxy`。
4. 公开模板不包含 MITM、脚本、模块、证书或本地节点；这些内容只能在私人副本中按需配置。
5. 导入后更新订阅与远程规则，确认策略组均能正常引用。

## 这套配置包含什么

- 通用入口：Surge、Loon 和 Mihomo 使用 `Proxy`；Shadowrocket 使用 `默认代理`；Quantumult X 使用内置小写 `proxy`；各客户端同时保留 `Final` 和直连策略。
- 地区优选：香港、日本、新加坡、美国自动测速。
- 地区节点：香港、日本、新加坡、美国、台湾、德国；英国、韩国普通节点并入 `其他地区`。
- 业务分流：Google、AI、YouTube、Telegram、Netflix、Emby、GitHub、Microsoft、Apple、TikTok、测速、CDN 等。
- PT 站点：仓库自有 `PT/Domain` 规则默认使用 `日本节点`。
- 默认直连：公益 AI 和部分国内服务。
- 远程资源：AI、PT、CDN、媒体、游戏平台和常用服务规则。

`其他地区` 有节点时只显示筛选后的节点，不添加常驻 `DIRECT` 或额外的兜底策略组。Mihomo 保留 `empty-fallback: DIRECT`，仅在空组时使用直连；Surge 使用原生空组回退到 `DIRECT` 的行为，可能产生一次警告。Egern、Loon、Quantumult X 已撤回之前误加的常驻直连，但仅空组直连占位尚未确认，不能承诺与前两款等价。

GitHub 和 Docker 保留各自的远程规则，但共用「开发服务」出口；`api.github.com` 仍由本地精确规则优先分流。AI 专属端点（包括 Copilot）继续走 AI。巴哈姆特规则归入「国外媒体」；遇到播放地区限制时，可为该组选择适用地区的节点。

Loon 业务规则使用完整的原生经典列表，SKK 经典规则使用官方直链；没有直接订阅纯域名集。Quantumult X 的原生列表保持 `opt-parser=false`，SKK Surge 格式由已配置的 KOP-XIAO 解析器转换。Loon 基础广告使用 anti-AD 加 SKK 经典补充；QX 基础广告使用 Repcz 原生 Ads_SukkaW，PCDN 单独保留。QX 的 PCDN、微软下载和 AI 采用官方 Clash 经典输出，Apple 和流媒体采用原生 QX 来源，避免订阅含不支持条件的列表。`SurgeAligned` 未发布路径已从所有活动配置移除，不再需要发布这批生成文件。

Egern 使用已发布的原生 YAML：SKK 基础广告采用 Repcz 的 `Ads_SukkaW.yaml`（未混入高级 reject-drop 和独立广告 IP 总集），局域网、Apple 国内、微软 CDN 和 AI 继续使用已发布的仓库资源，国内域名、测速、Apple、Microsoft、Google 和中国 IP 使用 QuixoticHeart。国内媒体及小型兼容差异内置在配置中，避免依赖带有非官方进程字段的旧输出。Telegram ASN/IP 位于具体业务和 CDN 之后、含 IP 的通用代理总集之前。

`Download` 规则仍在仓库中自动维护，但这些模板没有启用 Download 策略组，避免国外下载域名被过度分流。

## 新手不要随便改这些内容

- 不要重命名 `订阅一` 到 `订阅四`、`Proxy`、Quantumult X 的内置 `proxy`、`Final` 和地区策略组。
- 不要打乱规则顺序，规则从上到下首次匹配生效。
- 不要随意修改地区筛选正则，否则可能出现节点串组或节点为空。
- 不要全局关闭证书校验。
- 不要在公开仓库提交真实订阅、Token、UUID、密码、P12、证书或私钥。

## 常见问题

| 问题 | 优先检查 |
| --- | --- |
| 导入后没有节点 | 订阅 URL 是否有效、订阅是否启用、是否更新了节点资源 |
| 地区策略组为空 | 节点名称是否包含香港、HK、日本、JP 等地区关键词 |
| 提示策略不存在 | 是否修改了策略组名称，规则中的策略名是否与配置一致 |
| Mihomo 提示 YAML 错误 | 缩进是否正确，是否误用 Tab，冒号后是否保留空格 |
| Quantumult X 订阅解析失败 | `opt-parser` 是否与订阅格式匹配 |
| MITM、重写或插件无效 | 是否生成、安装并信任证书，客户端开关是否开启 |
| 更新后配置被覆盖 | 不要直接远程订阅公开模板；下载新版后手工合并私人信息 |

## 配置更新方法

仓库有新版本时：

1. 下载新的脱敏模板。
2. 备份旧私人配置中的订阅 URL、密码、证书和单节点。
3. 将私人信息手工合并到新模板。
4. 重新导入并更新资源。

不要直接用新模板覆盖私人配置，否则自己的订阅和证书会丢失。

## 安全提醒

公开模板只保留策略组、规则、插件和配置结构。真实订阅、节点认证、UUID、控制器密钥、P12、证书和私钥都已删除或替换成占位符。

填写完成后的文件属于私人配置。不要截图公开订阅 URL，也不要把文件上传到公开 Issue、聊天记录或 GitHub 提交中。

需要了解规则订阅、自动更新和仓库维护方式，请返回[项目主 README](../../README.md)。

## 2026-09-10 配置更新

七份模板已同步当前个人配置并脱敏。Loon、Quantumult X 和 Mihomo 已启用 anti-AD 官方远程规则，无需 MITM；QX 与 Mihomo 设置每天更新，Loon 按客户端规则资源更新设置刷新。规则从官方地址下载，本仓库未保存 anti-AD 规则副本。已有其他广告规则仍保留，测试时可按需暂停重叠规则。

真实订阅、节点认证、控制器密钥和 MITM 材料已移除或替换；特定内网设备的来源 IP 分流规则未包含在公开模板中。个人公开规则订阅与策略名称保留。下载后请填写自己的节点订阅；需要 HTTPS 重写的模块还需在设备上生成、安装并信任证书。

## 维护者：同步本地配置与公开模板

仓库以 GitHub 的最新 `main` 为基准；个人配置保存在仓库外。不要把旧分支的模板、测试或生成规则整体覆盖到主分支。第三方 Egern 规则由 `tools/update_egern_rules.py` 更新，自有规则由 `tools/generate_rules.py` 生成。

在仓库根目录执行（以下假设七份个人配置放在上一级目录）：

```sh
git pull --ff-only
python3 tools/sanitize_tool_configs.py --source-dir .. --check
```

检查不会修改文件；不一致时返回非零状态，只列文件名。需要同步个人配置变更时执行：

```sh
python3 tools/sanitize_tool_configs.py --source-dir ..
python3 tools/generate_rules.py
python3 -m unittest discover -s tests -v
python3 tools/generate_rules.py --check
python3 tools/sanitize_tool_configs.py --source-dir .. --check
git diff --check
git diff --stat
```

检查通过后，将公开模板、对应测试和说明一起提交，通过 PR 合并；再在本地 `main` 执行 `git pull --ff-only`。只处理单个客户端时可追加 `--only Surge-IOS.conf`，该选项可重复使用。

替换规则源后运行 `python3 tools/check_remote_rules.py`；可用 `--cache-dir /tmp/rule-http` 保存实取内容。新增自有规则地址时须先发布对应文件。它会向活动规则的真实地址发送 HTTP 请求；全部可下载后再分发配置。该检查不会用本地同名文件替代网络下载，也不会读取节点订阅或证书区块。QX 还需执行 `python3 tools/check_qx_config.py --cache-dir /tmp/qx-http --report /tmp/qx-audit.json`：它会真实运行配置中的解析器，任何跳过通知都会导致检查失败，并检查原生语法和策略引用。

**同步判定是“个人配置经过公开模板转换后相同”，不是私人文件逐字相同。** 转换替换订阅和凭据，移除私人节点、证书及设备/IP 专属规则，并统一格式。另有两个明确的公开模板例外：Loon 插件默认关闭；Egern 不发布 MITM、脚本和本地节点区块。它们不是普通分流差异；个人配置保留原设置，命令不会回写私人文件。DNS、策略组和其余分流设置随个人配置同步。

GitHub Actions 无法读取你电脑上的私人配置，因此私人配置变化后需要运行上述命令；远端的定时任务只更新公开规则。

QX 的哔哩哔哩重写使用现有解析器的 `replace` 参数，将上游七处失效的 Blackmatrix7 脚本引用替换为重写作者仓库中的 `js/backup/bilibili_plus.js`，同时保留原始匹配锚点。变更订阅地址后需要重新导入配置；只更新原有资源不会替换地址。
