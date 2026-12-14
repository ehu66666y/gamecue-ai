# 为拿不准的指令增加可选复核

[English](REVIEW.md) · [用自己的场景评测](REVIEW-QUALIFY.zh-CN.md) · [本机 GGUF 配置](LOCAL-REVIEW.zh-CN.md) · [HTTP 复核提示词](../src/LSM.GameAI.Review/reviewer.txt)

普通游戏流程不需要启动复核服务。只有本地判断拿不准时，可信宿主才把**玩家本轮的一句话和最多八个公开候选项**交给这个独立的 .NET 10 进程。模型只能建议预览、要求澄清或放弃判断。服务没有执行、确认、调用工具、返回任意文本或改写游戏状态的接口。

**建议先跑离线检查。** 不要把服务、回环令牌或供应商密钥放进玩家包、存档、浏览器脚本或日志。玩家可以检查自己机器上的进程。使用商业云端密钥时，把复核服务部署在你控制的服务器上，与可信游戏宿主同机。

## 构建与验证

在仓库根目录用 .NET 10 SDK 执行以下命令。项目只使用 SDK 和共享框架。测试会注入模拟处理程序，并在 IPv4 回环地址启动临时服务。它不需要模型、账号或真实供应商，也不会产生推理费用。

```sh
dotnet restore tests/GameAI.Review.Tests --configfile NuGet.Config
dotnet build tests/GameAI.Review.Tests --no-restore -c Release
dotnet tests/GameAI.Review.Tests/bin/Release/net10.0/GameAI.Review.Tests.dll
```

工具压缩包中的 `review-host/` 包含程序 DLL、`.deps.json` 与 `.runtimeconfig.json`。请把这三个文件放在同一目录，使用 **ASP.NET Core Runtime 10** 或 .NET 10 SDK 运行。也可以在源码仓库里按下列步骤生成相同目录并用 Python 标准库检查独立进程。脚本使用临时端口和新令牌，核对缺失配置、认证、默认禁用和完整响应。

```sh
dotnet publish src/LSM.GameAI.Review -c Release --no-restore --no-self-contained -p:UseAppHost=false -o .artifacts/review-host
python tests/GameAI.Review.Tests/published_host.py .artifacts/review-host
```

由可信启动器设置子进程环境变量。每次启动都生成新的 32 字节密码学随机数，转换成 64 位小写十六进制字符串。把它作为 `GAMECUE_REVIEW_TOKEN` 传给复核进程，再通过私有进程间通信交给可信调用方。启动器可用以下 .NET 10 代码生成令牌。

```csharp
string capability = Convert.ToHexStringLower(System.Security.Cryptography.RandomNumberGenerator.GetBytes(32));
```

准备好环境后，在 `review-host/` 或源码构建目录 `src/LSM.GameAI.Review/bin/Release/net10.0/` 中运行下列命令。命令行不接受凭据或上游地址。等服务报告启动成功并确认监听端口确实由此进程占有，再发送令牌。

```sh
dotnet LSM.GameAI.Review.dll
```

只设置令牌时，合法请求会收到 `source=local`、`decision=abstain` 和 `reason=disabled`。令牌缺失或格式不合格会阻止启动。启用复核必须同时设置 **`GAMECUE_REVIEW_ENABLED=1` 和 `GAMECUE_REVIEW_PROVIDER`**。启用后若未明确选择来源，即使环境里有密钥，也会拒绝启动。要禁用复核，去掉 `ENABLED` 或将它设为 `0`。改配置时由启动器生成新令牌并重启服务。

## 选择一种复核来源

下表变量名都需要加上 `GAMECUE_REVIEW_` 前缀。由可信管理员在启动时确定模型和服务地址。游戏请求无权修改配置，一种来源失败也不会自动调用其他来源。启用局域网或云端复核前，请先取得发送本轮原话和公开候选的许可。

| PROVIDER | 除 ENABLED 和 TOKEN 外的配置 | 响应来源 |
| --- | --- | --- |
| `local` | 按[本机 GGUF 指南](LOCAL-REVIEW.zh-CN.md)设置 Win64 运行库、模型路径和完整性校验，不连接 HTTP 模型服务。 | `gguf` |
| `lan` | `ENDPOINT`、`MODEL`。选择已有的私网 OpenAI 兼容服务或 Ollama。 | `lan` |
| `cloud` | `ENDPOINT`、`MODEL` 和 `API_KEY`。使用可信的 HTTPS Chat Completions 服务，填写模型或部署的确切 ID。 | `remote` |

例如，同机部署的 Ollama 可使用以下非敏感设置。把模型名换成该服务已经加载的模型，另行传入随机回环令牌。这个示例无需 API 密钥。

```ini
GAMECUE_REVIEW_ENABLED=1
GAMECUE_REVIEW_PROVIDER=lan
GAMECUE_REVIEW_ENDPOINT=http://127.0.0.1:11434/api/chat
GAMECUE_REVIEW_MODEL=your-local-model
```

如需使用托管服务，先征得发送数据的许可，再替换下列非敏感配置。单独向复核进程注入 `GAMECUE_REVIEW_API_KEY` 和独立的 `GAMECUE_REVIEW_TOKEN`。游戏进程及其他来源的配置都不应继承云服务密钥。

```ini
GAMECUE_REVIEW_ENABLED=1
GAMECUE_REVIEW_PROVIDER=cloud
GAMECUE_REVIEW_ENDPOINT=https://review.example.invalid/v1/chat/completions
GAMECUE_REVIEW_MODEL=your-deployment-id
GAMECUE_REVIEW_FORMAT=json_schema
```

- **云端。** 填写以 `/chat/completions` 结尾的完整 HTTPS 地址，例如 `https://review.example.invalid/v1/chat/completions`。此示例地址故意无法访问。通过服务器的密钥管理系统注入 `API_KEY`，与回环 `TOKEN` 分开。供应商密钥只放在上游请求的 Bearer 头中。地址里不能有凭据、查询串或片段。模型名最长 160 位，可用英文字母、数字和 `._-/:@`。
- **局域网。** 明确指定单个 IP 地址，例如 `https://192.168.1.20:8443/v1/chat/completions` 或 `https://10.0.0.5:11434/api/chat`。仅允许 `127.0.0.1`、`10/8`、`172.16/12` 和 `192.168/16`。不解析域名、不扫描设备、不使用代理和 Cookie、不跟随重定向。HTTPS 证书须受信且匹配该 IP，可配置 `API_KEY`。仅回环可直接用 HTTP。其他指定私网地址还需显式设置 `ALLOW_INSECURE_LAN=1`。**所有 HTTP 地址都禁止携带密钥**，明文请求可能被网络上的其他设备读取或篡改。正式部署请使用 HTTPS。
- **协议。** Chat Completions 默认使用 `FORMAT=json_schema`，发送严格结构定义与 `max_completion_tokens`。兼容服务需要 JSON 模式和 `max_tokens` 时，设置 `FORMAT=json_object`。使用 Ollama 时把路径设为 `/api/chat`，不设置 `FORMAT`，选择由本机实际运行的模型。服务会传入结构定义与 `num_predict`。局域网模式拒绝以 `:cloud` 或 `-cloud` 结尾的模型名。请另行核实自建服务的日志和转发配置，它的路由由服务管理员控制。
- **隐私。** 发送前先清除文本和标签中的隐私数据。上游能看到语言、原话、候选标签、类型、排名、临时编号及固定提示词。服务不转发请求编号、版本、角色摘要、时限、回环令牌、聊天历史、游戏内部 ID 或存档字段，也不记录请求正文、供应商错误详情或密钥。公开字段中直接出现已配置的完整凭据时，服务会拒绝转发。它无法识别所有个人信息或其他服务的密钥。
- **控制性文本。** 遇到明显的模型指令篡改、对话角色标记、常见撤销语或单独的确认语，服务可在联网前直接返回 `reason=invalid`。这种保守检查可能误拦正常用语，也可能漏掉其他注入方式。仍需严格校验模型响应，并保留游戏端的独立安全检查。

## 发起复核

原生宿主调用 `POST http://127.0.0.1:19772/v1/review`。请求的 `Host` 必须是该 IP 和实际端口。按 UTF-8 发送 `Content-Type: application/json` 和 `Authorization: Bearer <回环令牌>`。服务拒绝浏览器来源头、Sec-Fetch 系列请求头、查询串、压缩正文、重复键和未知字段，不提供 CORS。

```json
{
  "id": "eab32ef18a6a4cedad91d777c5c659e1",
  "revision": 12,
  "lang": "zh-Hans",
  "text": "请把窗边的雨伞拿给我。",
  "deadlineMs": 1800,
  "choices": [
    { "id": "c1", "label": "拿门边的雨伞", "kind": "bring", "rank": 1 },
    { "id": "c2", "label": "拿窗边的雨伞", "kind": "bring", "rank": 2 }
  ]
}
```

- 每次生成新的 128 位随机 `id`，写成 32 位小写十六进制。版本 `revision` 是非负的 32 位有符号整数。可选的 `actorHash` 是用会话密钥计算的 64 位小写十六进制摘要。无此字段时直接省略。不要发送长期账号标识。
- `lang` 总长 1–35 位，以短横线分隔多段，每段含 1–8 个英文字母或数字。`text` 和候选标签都必须是非空单行，分别最多 1,024 和 120 个 UTF-16 代码单元。调用方填写剩余的 `deadlineMs`，范围 1–10,000 毫秒，并自行执行端到端超时控制。
- 有 N 项候选时，N 取 1–8，编号 `c1` 到 `cN` 和排名 1 到 N 各用一次。排名 1 是本地首选。编号与游戏对象的映射只保留在可信宿主。类型限于 `bring`、`visit`、`light`、`dialogue`、`inspect`、`follow`、`gesture` 和 `custom`。

下面是一种可能的返回。传过 `actorHash` 才会原样传回。只有 `preview` 能携带 `choiceId`。

```json
{"id":"eab32ef18a6a4cedad91d777c5c659e1","revision":12,"decision":"preview","choiceId":"c2","source":"remote","reason":"ok"}
```

玩家撤销、改口、角色或版本变化、场景关闭时，立刻取消 HTTP 请求并废弃旧提议。[Unity 和 Godot 客户端](REVIEW-CLIENTS.zh-CN.md)不发送 `actorHash`，服务无法推断新请求是否替代了旧请求。显示预览前，再次核对原请求、角色、版本、时限和当前允许的动作。任何效果都须经过玩家重新明确确认与游戏权威状态校验。格式合法的建议仍可能出错，也可能受提示注入影响。停止和确认必须由本地规则处理。

## 失败处理和费用边界

网络或 HTTP 出错时保留本地结果。400、413、415 表示请求正文无效，401、403 表示令牌或来源检查失败，404、405 表示路径或方法错误，408 表示上传超时。合法复核返回 HTTP 200。模型主动放弃或要求澄清时也会有 `reason=ok`。`disabled`、`timeout`、`limit`、`replay`、`invalid`、`unavailable` 一律返回 `source=local` 和 `decision=abstain`。继续沿用本地安全判断，必要时请玩家澄清。

| 变量名，需加 GAMECUE_REVIEW_ 前缀 | 默认值 | 允许范围 |
| --- | ---: | ---: |
| PORT | 19772 | 1–65535 |
| BUDGET_MS | 4000 | 1–10000 |
| MAX_CALLS | 60 | 每个进程 1–10000 次 |
| PER_MINUTE | 6 | 每个滚动分钟 1–60 次 |
| CONCURRENCY | 1 | 网络来源为 1–4，本机 GGUF 仅允许 1 |

请求和服务端时限取较小值，计入已经消耗的上传时间。请求体上限 32 KiB，用户消息 8 KiB，最终判断最多 256 个 UTF-8 字节。上游 HTTP 请求和响应各 16 KiB，生成上限参数 256 个 token。HTTP 服务必须只返回一条完整的助手消息，内容是仅含 `decision` 和 `choiceId` 的 JSON 对象。预览必须使用已提供的编号，其他判断的编号必须是 JSON null。工具调用和截断回复都会触发保底。GGUF 适配器使用简短的本地提示词，把返回的符号映射为相同的判断。

Chat Completions 的 `choices` 必须只有一项，且 `finish_reason="stop"`。Ollama 要求 `done=true` 且 `done_reason="stop"`。两者均须返回非流式 `assistant` 消息，并把 JSON 放在字符串 `content` 中。添加不受支持的封装字段、工具调用、拒绝说明或思考内容会触发保底。HTTP 断开或超时会中止上游读取并丢弃迟到的回复，远端服务是否停止计算由该服务决定。

发送前就占用一次额度，不排队、不重试，取消和失败均不返还。已发送的编号在进程退出前不能再用。传入 `actorHash` 时，同一角色和版本的相同输入在两秒内也会被拒绝。重启会重置这些内存计数。调用次数无法直接折算成金额，请在供应商账户另设费用硬上限。离线测试覆盖协议和失败处理，未测商业模型的实际准确率、时延或费用。

### 私有 llama.cpp 服务

局域网 Chat Completions 接口能识别 llama.cpp b13171 返回的可选 `timings` 计时对象。它会核对三个词元计数与附带的耗时、速率数值，随后丢弃这些信息。出现未知字段、非有限数值，或云端接口带上该扩展时，会在本地回退。计时数据不能改动可用选项。

[两种复核方式的对照](https://github.com/ehu66666y/gamecue-ai/tree/v0.8.0/benchmarks/providers08)使用同一份小型 Qwen 权重，分别实测直接 CPU 调用和本机回环 HTTP 模型服务。只有两个 HTTP 组用于对比前缀缓存。换模型后仍需复测撤销、指代不清和目标替换，公开记录不要包含凭据和玩家原话。
