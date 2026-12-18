# 只高亮选项，把决定留给玩家

[English](README.md) · [指代和现场快照](../DevKit/reference/README.zh-CN.md) · [C#](ReferenceAdvice.cs) · [Godot](reference_advice.gd)

玩家说“把离它近的那把递给我”。如果“它”可能指桌子，也可能指长椅，先把两项都显示出来。可选的复核模型稍后能高亮其中一项。**只有玩家选择才能推进问题**。没有模型，菜单也能用。

1. 在开发包副本里，把 `ReferenceAdvice.cs` 与 `DevKit/CSharp/Runtime` 编进同一个程序集，Unity 也走这条路。Godot 则将 `reference_advice.gd` 放到插件内 `reference_port.gd` 旁。版本要匹配，每个角色独占一个读取器。
2. 在游戏线程构造接口，传入读取器、现场观察、条件检查及执行后核验回调。复核默认关闭，最后一个参数传入 true 才打开。调用 `Ask` / `ask` 后，把菜单绑定到返回的**同一个问题对象**。主循环和回调共用单调递增的模拟时钟。
3. 问题有 2～8 个可复核选项时，把脱敏后的语句、每个 ID 对应的不同公开名称交给 `BeginReview` / `begin_review`。排除隐藏信息、存档和身份标识。本地多模型投票可用 `DecideAsync` / `decide`。明确授权的连接可用 `QueryAsync` / `query`。帧回调不等待推理，取消回调也要立即返回。
4. 只要菜单还在，每帧都调用 `Expire` / `expire`。即使没发起复核或复核已经结束，也要继续检查。单纯超时只撤下复核。待选问题对象变了，才收起旧菜单。在游戏线程把原始请求和实际完成结果交给 `Finish` / `finish`。非负行号只能高亮原问题的那一行，−1 清空高亮。
5. 收到玩家输入后，把原问题、选项 ID 和当前时刻交给 `Select` / `select`。追问要另开菜单。产生预览后，还要单独确认，抵达并复核后才结算。撤销、接管、改口或离开场景时，立即调用 `Stop` / `stop`。旧答复不能转给新问题。

[接入示例和离线测试](https://github.com/ehu66666y/gamecue-ai/tree/main/next/advice/README.zh-CN.md) · [返回开发包](../README.zh-CN.md)
