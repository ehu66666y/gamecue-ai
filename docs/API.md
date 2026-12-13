# 游戏接口 v1

**0.3.0** · [English and Chinese examples / 中英文接口示例](CONTROL-MEDIA.md) · [Command checks / 口令验收](COMMAND-CHECKS.md)

`POST /v1/control` returns an authored action for a character revision. `POST /v1/search` ranks visible item IDs. `POST /v1/media` returns an asset key from an optional local adapter. All use the same loopback guards, JSON limits, optional bearer token and tier header as `/v1/run`.

`/v1/control` 返回带角色版本的动作，`halted` 表示在调用模型前命中停步词。`/v1/search` 返回可见条目 ID，失败时 `literal` 表示按名称子串查找。`/v1/media` 返回游戏素材键。三者复用 `/v1/run` 的请求保护，均直接提交一个请求对象。

[OpenAPI 3.1 定义](openapi.json)包含请求、响应和内容包结构。C#、Unity 的同名字段与 HTTP JSON 通用。根对象始终是一个游戏事件。只有离线内容文件会使用 `{"cues":[...]}` 包住多个事件。

## 每次触发只传当前任务所需的信息

```json
{
  "id": "harbor.porter",
  "kind": "choice",
  "persona": "搬运工，优先保护怕水的货物。",
  "context": "快下雨了。仓库门敞开，棉布还在码头。",
  "options": [
    { "id": "store", "label": "把棉布搬进仓库" },
    { "id": "cover", "label": "盖好防雨布" }
  ],
  "fallback": "cover"
}
```

| 字段 | 规则 | 用途 |
| --- | --- | --- |
| `id` | 必填，1–64 位，字母、数字、点、下划线和连字符 | 游戏事件 ID，同一内容包不能重复 |
| `kind` | 必填，见下表，区分大小写 | 任务类型 |
| `language` | 可选，最长 35，每段 1–8 个英文字母或数字，以短横线分隔 | 如 `en`、`zh-Hans`，省略沿用中文。按语言分别准备场景和台词，生成语言仍取决于模型 |
| `persona` | 可选，上限 384 | 作者写的角色设定、说话习惯 |
| `instruction` | 可选，上限 384，custom 必填 | 作者给的额外指示，例如使用某种语言 |
| `context` | 可选，上限 4096 | 此时角色确实能知道的事实 |
| `input` | 可选，上限 1024 | 玩家发言或触发事件 |
| `fallback` | 必填，非空单行纯文本，上限 384 | 游戏直接可用的台词，或选择任务的默认 ID |
| `options` | choice 和 intent 必填，2–8 项 | 每项是唯一的 `id` 和非空单行 `label`。ID 同上但最多 16 位，标签最多 80 |
| `routes` | 文本任务可选，省略、空数组或 2–8 项 | 每项含唯一 `id`、匹配用 `label` 和审核过的 `text`。ID 最长 16，标签 80，正文单行 384。配置 `input` 后才能匹配 |

长度由 C# 按 UTF-16 代码单元检查。JSON Schema 对 Unicode 的计数可能不同，最终以 `GameCue.Validate()` 为准。内容包内字段区分大小写。HTTP 和命令行拒绝未知字段与重复键。Unity 的 JsonUtility 会忽略未知字段，内容入库前先用 CLI 校验。

| kind | 适用场合 | 返回字段 |
| --- | --- | --- |
| dialogue | 与 NPC 交谈、商人答疑 | text |
| bark | 环境事件、伙伴短句 | text |
| hint | 只给下一步提示 | text |
| recap | 对传入的已知事件作摘要 | text |
| choice | 意图分类、表情、路线或非关键行为建议 | choiceId |
| intent | 只把 input 与 options 的示例句做向量匹配，input 必填 | choiceId |
| custom | 由 instruction 指定的单行文本任务 | text |

## 原生调用

```csharp
using LSM.GameAI;

var client = new GameAIClient(); // 不配置推理后端时直接返回预写内容
var reply = await client.RunAsync(new GameCue
{
    id = "dock.ferry", kind = GameTask.Dialogue,
    persona = "摆渡人，话少。", context = "船已离港。",
    input = "还能赶上吗？", fallback = "潮退了，明早再来吧。"
});
Console.WriteLine(reply.Text);
```

调用者应当复用一个客户端。客户端本身不存聊天记录。通过 `CuePack.Get(id)` 取得独立副本后，再填入本次对话的输入。无效数据产生 `ArgumentException`，不消耗推理预算。切换场景时取消传入的 `CancellationToken`，调用会抛出 `OperationCanceledException`。不要把已离场的回答写回当前场景。

## 三级策略

默认 `auto` 使用实际注入的能力。`generate` 允许即时生成，`intent` 最多匹配已有条目，`offline` 仅读取保底。配置两个后端和可匹配的 routes 后，生成最多使用总时限的 75%，失败时用剩余预算尝试语义匹配。外部取消直接结束。`choice` 只在生成与保底 ID 之间选择，`intent` 只在匹配与保底 ID 之间选择。

C# 用 `RunWithTierAsync(cue, DeploymentTier.Intent, token)`，Godot 用 `await GameCueAI.run_cue(cue, "intent")`，HTTP 用可选头 `X-GameCue-Tier: intent`。均不能提高宿主上限。`pocket`、`standard` 和 `authoring` 是独立的耗时与长度预算。

## 本机 HTTP

默认地址为 `http://127.0.0.1:19771`。端口可由启动参数配置。服务只绑定 IPv4 回环，Host 必须是对应的 `127.0.0.1:端口`。浏览器带有 Origin 或 Sec-Fetch-Site 的请求会被拒绝。该服务面向原生客户端，网页游戏应由宿主进程转发或使用内嵌推理。

- `GET /v1/health` 返回 `version`、`mode`、`tier`、`profile`、`chatConfigured`、`embeddingConfigured`、`mediaConfigured` 和 `upstreamChecked: false`。`tier` 反映文本与向量能力，媒体端口单独标记。只确认接口服务存活，模型是否可用要实际发送一次事件。
- `POST /v1/run` 使用 UTF-8 和 `Content-Type: application/json`，请求体至多 32 KiB。一个请求只能提交一个事件。
- 如为进程配置了 `GAMEAI_TOKEN`，两个端点都要使用 `Authorization: Bearer <token>`。值为 16–256 位无空格的可打印 ASCII。未配置时，同一台机器上的原生程序可以调用接口。共享电脑建议启用并由启动器传入随机值。

```json
{
  "id": "harbor.porter",
  "text": null,
  "choiceId": "cover",
  "source": "fallback",
  "tier": "offline",
  "routeId": null,
  "generationFailure": null,
  "reason": "offline",
  "elapsedMs": 0
}
```

模型生成或语义匹配成功时 `source` 是 `model`，`reason` 是 `ok`。用 `tier` 区分实际返回路径。命中文本路由时 `routeId` 指向审核台词，`generationFailure` 保留转向匹配前的生成失败原因。其余正常返回均来自 `fallback`。游戏按 kind 读取 text 或 choiceId，另一个字段为 null。

| reason | 含义和处理 |
| --- | --- |
| offline | 没有设置后端，直接使用预写内容 |
| busy | 该客户端已有推理在运行，跳过本次生成，不排队 |
| promptTooLong | 完整提示词超预算，优先减少历史和场景描述 |
| timeout | 超过时间预算，已请求取消。迟到的回答会被丢弃 |
| backendError | 连接失败、HTTP 错误、响应协议错误或后端异常 |
| invalidOutput | 空答、过长、多行、含尖括号、代码围栏、非法控制字符、未完成的生成、工具请求或非候选 ID |
| lowConfidence | 向量最高分不足、并列或与第二名过于接近，选择默认 ID |

HTTP 200 可以是回退。400 表示数据错误，401 表示凭证无效，403 表示来源或 Host 被拒，413 表示请求太大，415 表示内容类型不符。连接接口本身失败时，客户端仍要使用随游戏分发的 fallback。示例客户端用本地原因 `unavailable` 标记这种情况，不属于服务端枚举。

## 向量匹配

`intent` 只传玩家的 `input` 和候选句 `label`，无需生成文字。不会使用角色设定、场景或额外指令，也不会切换到聊天模型。传入文本的总长度受当前档位的提示词字符预算限制。

`ITextEmbedder.EmbedAsync(string[], CancellationToken)` 按输入顺序返回 1–9 行浮点向量，同批维度一致，每行 1–2048 维。首行是玩家发言，其余行为候选句。复用相同候选句和顺序时只算玩家发言。接口只缓存最近一组标签与向量，不保留玩家向量。热切换权重时新建匹配器。

接口比较归一化向量的余弦相似度。默认要求最高分至少 0.72，且比第二名至少高 0.05。分数是匹配信号，不代表预测正确的概率。这两个起始值需要在游戏自己的语料上调校。可在 C# 建立 `new IntentMatcher(embedder, minSimilarity: 0.8, minMargin: 0.08)`。阈值不足时用澄清问题或菜单选择。

## 生成后端约定

`IGameModel.GenerateAsync(ModelPrompt, CancellationToken)` 收到 System、User、MaxTokens 和 Temperature，只返回最终助手文本。保持 System 和 User 分离。不要回显提示词、思考过程、完整聊天 JSON 或工具调用。

| 档位 | 提示词字符 | 最大输出 token | 回答字符 | 超时 |
| --- | ---: | ---: | ---: | ---: |
| pocket，默认 | 640 | 48 | 96 | 2500 ms |
| standard | 1600 | 96 | 192 | 4500 ms |
| authoring | 4096 | 192 | 384 | 30000 ms |

提示词上限包括系统指令、序列化后的输入与候选项。模型自己的上下文还会计入聊天模板和输出 token。字符数不等于 token 数。bark 和 choice 的 token 上限另取 24 和 16 与当前档位上限的较小值。choice 温度为 0，文本温度为 0.35。语义和字数指令仍需内容验收。

回退文本只受作者校验限制，不受生成档位限制。模型输出首尾空白会被清理。屏幕控件需关闭富文本，输出不能当作脚本、富文本标签、文件路径或存档指令。即便 ID 在候选列表里，游戏也应再次检查当前状态、位置与资源条件。
