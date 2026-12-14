# 黄铜圆片正上方的是哪个样本？

[English](SCENE-REFERENCE.md) · [感知范围](PERCEPTION.zh-CN.md) · [可运行示例与测试](../tests/scene_reference/README.md)

玩家说“检查黄铜圆片正上方的那个”。宿主已经确认了“检查”这个动作，并筛出了当前能看见、允许检查的三个样本。下图以网格表示货架，**X 向右增大，Y 向下增大**。

| Y | X = 0 | X = 1 |
| --- | --- | --- |
| 0 | 玻璃环 | 空位 |
| 1 | 黄铜圆片 | 玻璃圆片 |

先用“黄铜”和“圆片”锁定参照物，再往上找一格，就能找到玻璃环。英文指令 “Inspect the one immediately above the brass disk” 得到相同结果。如果玩家只说“检查玻璃样本”，有两个样本符合条件，界面可以直接追问 **“看玻璃环，还是玻璃圆片？”**

`SceneReference` 是可选的本地辅助模块，默认关闭。它只读取本轮提供的公开词表和网格，不识别动作、不读场景、不记住历史，也不调用模型或网络。唯一匹配可以向现有复核流程提供一票，供界面预览。

## 发布本轮候选

1. 宿主先处理取消、权限和动作识别。给模块传入本轮该动作允许的全部候选，共 1 到 8 项。参照物也必须在候选中。不要为了凑齐一句话，把隐藏物件或记忆中的旧目标加进来。
2. 将每个公开选项与宿主刚观察到的属性、格子配对。内层数组存放**同一属性的不同说法**。例如“样本”是共用名词，不区分目标。可选的动作前缀由宿主指定，只允许出现在分句开头，匹配前缀不会获得操作权限。
3. 每个选项发布一行，按临时排名从 1 到 N 排好。每行绑定到本轮请求及其选项对象。即使标签、排名都相同，新请求也会拒绝旧行。Godot 直接使用 `begin_review()` 返回的只读请求，其中的候选数组和每个选项也必须只读。
4. 回合、权限或场景变化时丢弃整组数据。宿主负责检测同一回合里的移动，在展示预览前重新检查当前画面，并在玩家确认后、执行前再次检查。

### C# 8 和 .NET Standard 2.1

把 `job.Request` 作为 `current`，另三个参数传入与各样本对应的本轮选项对象。[完整示例](../tests/scene_reference/Shelf.cs)随测试一起编译。

```csharp
using System;
using LSM.GameAI;

public static class Shelf
{
    public static ReviewVote Propose(ReviewRequest current, ReviewChoice brassDisk,
        ReviewChoice glassRing, ReviewChoice glassDisk)
    {
        var brass = new[] { "brass", "黄铜" };
        var glass = new[] { "glass", "玻璃" };
        var disk = new[] { "disk", "disc", "圆片" };
        var ring = new[] { "ring", "环" };
        var rows = new[]
        {
            SceneReference.Publish(current, brassDisk, new[] { brass, disk }, 0, 1),
            SceneReference.Publish(current, glassRing, new[] { glass, ring }, 0, 0),
            SceneReference.Publish(current, glassDisk, new[] { glass, disk }, 1, 1)
        };
        if (Array.Exists(rows, row => row == null)) return null;
        Array.Sort(rows, (a, b) => a.Rank.CompareTo(b.Rank));
        return SceneReference.Vote(current, rows, new[] { "sample", "样本" }, new[] { "inspect", "检查" });
    }
}
```

如果返回 `null`，本轮不提供建议。若另有一份基于同一观察、来自独立信息源的投票，可调用 `ReviewPlan.Combine(current, new[] { spatial, independent })`。

### Godot 4.8

[Godot 示例](../tests/scene_reference/shelf.gd)使用普通数组。请保留协调器返回的请求和选项字典本身，不要复制后再传入。

```gdscript
extends RefCounted
const Ref := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")


static func propose(current: Dictionary, brass_disk: Dictionary, glass_ring: Dictionary,
		glass_disk: Dictionary) -> Dictionary:
	var brass := ["brass", "黄铜"]
	var glass := ["glass", "玻璃"]
	var disk := ["disk", "disc", "圆片"]
	var ring := ["ring", "环"]
	var rows := [
		Ref.publish(current, brass_disk, [brass, disk], 0, 1),
		Ref.publish(current, glass_ring, [glass, ring], 0, 0),
		Ref.publish(current, glass_disk, [glass, disk], 1, 1),
	]
	if rows.any(func(row): return row.is_empty()):
		return {}
	rows.sort_custom(func(a, b): return a.rank < b.rank)
	return Ref.vote(current, rows, ["sample", "样本"], ["inspect", "检查"])
```

空字典表示弃答。两票都有效时，可以调用 `Plan.combine(current, [spatial, independent])`。两个引擎在这一步都不会往外发送数据。

## 如何判断

| 公开描述 | 规则 |
| --- | --- |
| `玻璃圆片` · `glass disc` | 同时满足提到的所有属性，也支持用“且”或 “and” 连接。 |
| `不是黄铜圆片，是玻璃环` · `brass disk, no, glass ring` | 接受一次明确改口，前一段也必须能识别。只有否定或含糊的 “no glass” 就弃答。 |
| `玻璃圆片左边` · `left of the glass disk` | 左右要求同行，上下要求同列，可以隔格。 |
| `黄铜圆片正上方` · `immediately above the brass disk` | 只看相邻一格。空位不会自动跳过。 |
| `与环相邻` · `next to the ring` | 沿一个坐标轴走一格。 |
| `与环对角` · `diagonal to the ring` | 两轴位移的绝对值相等且非零。 |
| `甲和乙之间` · `between the A and the B` | 两个参照物必须不同，且各自唯一。目标须严格落在两者连线的内部。 |
| `最右边的玻璃样本` · `rightmost glass sample` | 先按属性筛选，再比较最右位置。若该轴上有并列第一，则弃答。 |

单独调试时调用 `SceneReference.Resolve(phrase, rows, nouns, actionPrefixes)` 或 `Ref.resolve(phrase, rows, nouns, action_prefixes)`。可使用未绑定的行，如 `new SceneCandidate(1, new[] { glass, ring }, 0, 0)` 或 `{"rank": 1, "features": [glass, ring], "x": 0, "y": 0}`。只有本轮发布的行能用于投票，投票时会用本轮完整的公开文本重新计算。

- `Index` 是按排名排好后从零开始的下标，`-1` 表示需要追问或弃答。`Matches` 是剩余目标数，`Clues` 是当前分句中提到的属性次数，包含参照物。`Relation`、`Immediate`、`Corrected`、`Reason` 分别记录关系、是否明确要求一格、是否改口、判断原因。Godot 对应字段使用小写。
- 遇到 `ambiguous` 或 `ambiguous_anchor`，追问能区分目标的特征。遇到 `unknown_word`、`no_match`、`missing_anchor`、`conflict` 或不完整的改口，请玩家换个说法。遇到 `missing_geometry`、`duplicate_cell` 或输入无效，重新采样并发布候选。不能靠列表顺序打破平局。
- 固定来源 `scene_reference` 给唯一目标 10000 分，其余选项 0 分，按**请求中的数组顺序**排列。最低分和分差都设为 10000，分值只表示是否命中。默认仍需两个独立来源同意。重复调用不能补齐第二票。只有一个候选时，复核计划不会据此认定结果明确。投票不授予执行权限。
- 网格、别名组和候选行只保留在本机。诊断只含计数、下标、标记和固定代码。投票引用现有的公开请求，不添加物件身份或场景元数据。

## 适用范围

宿主应提供完整的公开属性，遗漏的信息无法推断。每行允许 0 到 8 组属性，每组 1 到 8 个别名。共用名词和动作前缀各最多 16 个。每个词条最长 48 个字符，分词后最多 16 个英文单词或汉字。整句最长 256 个字符。支持英文、数字、连字符及汉字。英文按完整单词匹配，优先采用已声明的最长词条。英文字母通常不区分大小写，单独发布的大写字母 `A` 与冠词 `a` 分开处理。请避免别名与语法词冲突，也不要给一个组合词赋予和拆开理解时相互矛盾的含义。

只判断属性时可以同时省略两个坐标。涉及空间位置时，**每个候选**都要占用一个不同的整数格，单轴范围为 −32767 到 32767。整轮使用同一观察方向。模块不处理纵深、连续运动、嵌套关系、跨回合指代或任意自由对话。在具身模拟中，格子只表示公开观测，运动规划与安全约束仍由宿主负责。

## 口语里的属性线索

玩家说“能把那个蓝色方块给我吗”，严格解析器可能因句子里有未登记的词而拒绝。可选的 `AttributeEvidence` 会从口语里找到完整的公开别名，再求候选集合的交集。把上面同一轮登记的物件、通用名词和动作前缀传进去，候选数必须在 2 到 8 之间。两件物品都叫“蓝色”时，单凭颜色无法选中第一件。英文按完整单词匹配，`blueberry` 不会被拆成 `blue`。

```csharp
var hint = AttributeEvidence.Vote(request, rows, nouns, prefixes);
```

```gdscript
const Attributes := preload("res://addons/gamecue_ai/attribute_evidence.gd")
# 在本轮观察的回调里调用
var hint := Attributes.vote(request, rows, nouns, prefixes)
```

两种解析器共用 `scene_reference` 来源，每次选其中一种。10000 分只表示在这套有限词表中有唯一匹配。它不能当作正确率。默认至少要有两类证据，可以再加入独立的向量相似度模型。不一致或没有证据时，可以在本地追问。这张票不能授予动作权限，也不能代替玩家确认或证明动作一定做得到。

**先确定谁是参照物。** 如果窗户的属性里写了“地球仪”，意思是它位于地球仪上方，把窗户当成地球仪就会再往上错选一次。口语模式默认放弃这类相对指代。只有确定每一个参照别名都描述物件自身，才传 `allowRelativeAnchors: true`，在 GDScript 中对应第五个参数。查找角落和正中心时要提供完整的整数坐标。角落为空、缺坐标、中心落在半格处或格位重叠时都不会选附近物品凑数。状态变化后重新观察。

**没识别出的词可能决定答案。** 假如只登记了“蓝色”，玩家要的“卡扣有缺口的蓝色盒子”可能根本不在眼前。这条路径会拦住许多否定、备选和转述表达，仍可能漏掉限定词。请给相似物品补充区别性描述，测试目标缺席的情况，并把完整名称展示给玩家确认。关键选择保留明确点选或追问。[双端示例](COORDINATION.zh-CN.md)演示了这些步骤。[独立评测记录](../benchmarks/meaning08/PROTOCOL.md)保留了最初的错误和调整默认值的依据。
