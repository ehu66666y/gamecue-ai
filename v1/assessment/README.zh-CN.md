# 双面板独立验收

[English](README.md) · [验收协议](PROTOCOL.zh-CN.md) · [角色与格式](ROLES.zh-CN.md)

使用 Python 3.11 及以上版本的标准库。采集需要完整的本地 Developer 发行目录、.NET SDK 10、Godot 4.8 控制台程序和 Unity 2022.3 编辑器的可执行文件路径。Unity 仅使用随附的编译器和 Mono，不打开编辑器。使用已审核的本地开发包，全程不需要联网或安装依赖。

以下 PowerShell 命令从仓库根目录执行。将变量设为实际开发包、已安装引擎、排重表和全新证据位置。证据目录放在 Developer 和源码树之外。清单检查会拒绝缺失、修改、多余或链接的包内文件。

~~~powershell
$tool = 'v1/assessment/assess.py'
$developer = 'build/Developer'
$study = 'evidence/4ab'
$engine = $godotConsole
$editor = $unityEditor
~~~

### Windows 临时目录

采集和复跑请使用完整路径。Windows 有时把临时目录写成类似 `ADMINI~1` 的短名，解析为长名后会触发防链接检查。可以在新的 PowerShell 窗口中先执行下列命令。设置只影响该进程及其子进程。

```powershell
$tempRoot = (New-Item -ItemType Directory -Force -Path 'evidence/scratch').FullName
$env:TMPDIR = $tempRoot
$env:TEMP = $tempRoot
$env:TMP = $tempRoot
```

## 用公开题演练

每次使用新目录。以下命令只复制已公开的 3O/P 题目，依次完成六份作业、封存、计分、复核和全量再回放。输出始终标为演练。如果保留了 3O/P 旧排重表，可增加 --deny 参数传入。请勿使用已经包含这两组题的新版排重表。

~~~powershell
python -I -B -S -X utf8 $tool dry-run --study evidence/rehearsal --developer $developer --engine $engine --editor $editor --replay-out evidence/rehearsal-replay
python -I -B -S -X utf8 v1/assessment/test_assessment.py --rehearsal evidence/rehearsal
~~~

## 出题前冻结

传入历史排重表和本次全部开发语料的哈希表，可重复使用 --deny。每个 JSON 对象有 scene、text 两个数组，元素为小写 SHA-256 十六进制指纹。依次执行 NFKC 规范化、casefold、只保留字母数字，再对 UTF-8 字节求哈希。正式冻结还会自动加入公开的 3A 至 3P。单独保存命令打印的 freeze.json 摘要。冻结时尚未创建本轮私有答案。

~~~powershell
python -I -B -S -X utf8 $tool freeze --study $study --developer $developer --deny $priorDeny --deny $additionalDeny
~~~

协调人持有研究根目录，按[角色规范](ROLES.zh-CN.md)向四个独立会话分发材料。两名作者分别提交 A、B。协调人只检查公开文件，处理结构、词表或重复问题后，向两名评审各自提供一份对应面板的独立 open 副本。单组初检可在 screen 后加 --panel A 或 --panel B。承诺之前必须联合检查两组。

~~~powershell
python -I -B -S -X utf8 $tool screen --study $study
python -I -B -S -X utf8 $tool commit --study $study
~~~

commit 承诺全部 20 个文件的原始字节哈希。另存它打印的 procedure.json 摘要。采集只解码公开题，可将已核验的代码、冻结协议、角色规范、deny.json、freeze.json、公开文件、commitments.json 和 procedure.json 复制到隔离的采集机。等全部作业封存后再在计分副本中放回原来的 sealed 和 review。

## 一键执行

以下命令串行运行剩余作业，检查所有作业清单，生成 evidence.json，再按原始答案计分并从轨迹重新核算。

~~~powershell
python -I -B -S -X utf8 $tool run --study $study --developer $developer --engine $engine --editor $editor
~~~

需要完全分离采集与计分时，使用下列分步命令。六份作业可逐个运行，已完成的作业不能替换。seal 成功前不打开答案。

~~~powershell
foreach ($panel in 'A','B') {
    foreach ($hostId in 'dotnet','godot','unity') {
        python -I -B -S -X utf8 $tool capture --study $study --developer $developer --panel $panel --host $hostId --engine $engine --editor $editor
        if ($LASTEXITCODE -ne 0) { throw '请保留未完成的尝试，先查明原因。' }
    }
}
python -I -B -S -X utf8 $tool seal --study $study
python -I -B -S -X utf8 $tool score --study $study
~~~

单独保存最终清单摘要，复验时作为 $pin 使用。verify 只依赖 Python、原验收代码和封存的研究目录。replay 还需要冻结的 Developer 包和三个主机，新建目录记录完整轨迹、比较结果和变化行号，禁止覆盖首次计时。

~~~powershell
python -I -B -S -X utf8 $tool verify --study $study --pin $pin
python -I -B -S -X utf8 $tool replay --study $study --developer $developer --engine $engine --editor $editor --pin $pin --out evidence/4ab-replay
~~~

## 核读证据

- REPORT.md 按主机列出结果。results.json 保留精确动作、遗漏、误撤销、评审分歧、错误提议、删物、逐行变化和各调度写入。未通过的门槛不会被隐藏。加 --require-pass 可令未达标的实验返回退出码 2。结构错误和回放差异独立报错。
- predictions/面板/主机/尝试编号 下存尝试记录、三份有序 JSONL 轨迹和作业清单。首行记录列名、时钟频率、初始化与预热 tick 数和输入摘要，数据行末列是单次耗时 tick。分数、删物及分歧索引从 0 开始。port 按 procedure.json 的生命周期顺序排列，每种连续 352 行。
- 计时期间保持主机空闲，其他采集和重型构建不要同时运行。首次读取可能含 JIT 或缓存开销，初始化另报。P95 依据原始 tick 判门槛，不先四舍五入。预热和复测不能替换首轮冷启动成绩。
- 基础设施失败时，保留失败目录并查明原因。仅重跑未完成的单份 capture，附 --retry-reason 和不含敏感信息的简短说明。新尝试使用递增编号。之后继续 run 或手动完成余下步骤。已经采完整的超时或错误答案必须按原样计分。
- 文件摘要用于比对独立保留的证据，不能单独证明作者相互隔离。拥有目录访问权的人仍可手工查看答案，须在 CLI 外落实访问分离。
