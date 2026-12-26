# Fixed gesture check

Frozen before the first run. [Sixteen fictional cues](cues.tsv) form eight pairs.
The SHA-256 of UTF-8 text normalized to LF with one trailing newline is
`2a73c62619ee35b38cc893116202ffb556bd9a9bd2075940a2cbee69b4c5fb11`.
Each pair keeps the scene and beat, changing the plot, tone and observation.
The author prefers a raised index finger in one context and stillness in the other.
These preferences are subjective. The set was written for this check and is not a measure of general accuracy.

Run the stock studio.gch in file order twice. First use local proposals. Then require the stock CPU reviewer.
For each row create a fresh actor, both poses available (lift priority 900, nod 700),
the expressive trait, one matching weekly key and the row's one observation.
Keep the same 3750 ms line, 1350 ms reserve, revision 1, seed 29 and delivery inputs.
Do not send IDs, expected outcomes, narrative explanations or per-row scores.
Do not edit or drop a row after looking at outputs. The second pass reuses one warm worker,
after the five-line Third Chime scene. No vote is forced.

Count stillness across all 16 lines including skipped and failed lines. Show reasons separately.
A false lift is a lift on a still-labelled line (denominator 8). Count all unwanted poses there too.
Count missed lifts on the eight lift-labelled lines, including any nod. Measure host Begin in microseconds
on all lines and elapsed time to observe a valid answer in milliseconds only on reviewed lines.
A local skip has no reply time. Report medians and maxima. The headless driver samples a weight
at +80 ms without claiming a displayed pose. Retain every row and raw result code.

# 固定手势检查

首轮执行前固定[八对新编情境](cues.tsv)。每对保留场景和节拍，改变剧情、语气和一项观察。
一条预期抬指，一条预期静止。预期体现编写者的表演偏好。这组结果不能推算通用准确率。

先按原顺序跑纯本地习惯，再按同一顺序要求原版 CPU 审核。每句用新角色，性格为 expressive，
双手可用，抬指优先级 900、点头 700，登记当前节拍和语气。两轮共用相同的 studio.gch，
3750 毫秒台词、1350 毫秒预留、版本号 1、种子 29 和相同的动作输入。编号、标签和说明均不送模型。
没有逐题评分，运行后不删改题目。后台接续《第三声铃》五句，复用同一份已预热的模型。

静止率以全部 16 句为分母，另列本地跳过、明确否决和错误。误抬率以 8 句预期静止为分母，
另算这些台词里的全部多余动作。漏抬按预期抬指的 8 句计算，点头也算漏抬。
逐句记录主线程 Begin 的微秒耗时。只在有有效回复时计算后台毫秒耗时，汇总中位数和最大值。
无界面测试在动作开始 80 毫秒后采样，没有实际渲染回执。保留所有原始行和结果代码。
