# Additional overlap audit · 补充查重

[H and D](FOCUS07.md) · [Transfer C](TRANSFER07C.md) · [Fingerprints](overlap07.json) · [Verifier](overlap07.py)

After the first recorded evaluations of commit `2792e1e`, we checked for copies in material that the earlier locks did not necessarily cover. **No labels, examples, scores or thresholds were changed.** This check was added after measurement. Run the following command from the source tree or the unpacked benchmark archive.

在 `2792e1e` 首次录制之后，我们补查了早期封存清单未必涵盖的开发用语。**没有改动题目、标签、分数或门槛。** 这一步是事后核对。在仓库或解压后的评测包根目录运行下面的命令即可复算。

```sh
python benchmarks/overlap07.py --check
```

| Panel / 题集 | Inputs / 独立输入 | Exact / 整句 | Masked only / 仅替换颜色方向后相同 |
| --- | ---: | ---: | ---: |
| H · Cabin & loft / 小屋与阁楼 | 320 | 0 | 0 |
| D · interruption texts / 打断原句 | 176 | 0 | 0 |
| C · four new worlds / 四个新场景 | 256 | 0 | 0 |

D counts the 96 withdrawals once even though they run at two stages. The index covers 12 groups with **12,798** distinct normalized texts and **12,769** masked forms. Counts below are unique digest pairs within each group. Repeated material can appear in several groups.

D 组有 96 句撤销分别在两种状态下测试，查重时每句只算一次。12 组材料合并去重有 **12,798** 条规范化文本、**12,769** 个遮盖后的形式。下表按组内唯一指纹对计数，组与组之间仍可能有重复。

| Group / 分组 | Pairs / 指纹对 | Material / 来源 |
| --- | ---: | --- |
| scene-fit, role-fit | 4,316 + 588 | Training tables for Scene and turn roles / 本地分类器训练表 |
| prior-development | 1,563 | Earlier development fingerprints / 较早的开发指纹 |
| scene-regressions | 3,648 | Vetoes, authority and positive controls / 否决、指令权和正向对照 |
| command-basics, command-strict | 275 + 192 | Live command tests / 现场口令回归 |
| prefixes, reported, revisions | 944 + 860 + 430 | Experimental prefixes, reported speech and corrections / 开发期前缀、转述、改口 |
| screened, discarded | 503 + 1 | Additional development sentences including a discarded candidate / 追加的开发语料，含曾剔除的一句 |
| local-replay | 12 | Example and command checker regression / 私有场景回放工具的示例与回归 |

Apply Unicode NFKC and case folding, then keep letters and numbers. For the second fingerprint, before removing punctuation, replace standalone English red, blue, left and right and the characters 红蓝左右 with `slot` as in H. Each line of the index holds the SHA-256 digest of normalized UTF-8 text followed by the masked digest when it differs. The verifier recomputes these keys from all three sealed panels and compares them with the supplied index. It verifies neither the provenance nor the completeness of the scratch material. Similar phrasing, repeated structures, knowledge of the task and author bias remain possible. None of these results measure human players.

先做 Unicode NFKC 规范化和大小写折叠，再只保留字母与数字。第二种指纹沿用 H 组的方法，在去标点之前，将英文中独立的 red、blue、left、right 和中文的红、蓝、左、右替换为 `slot`。每行指纹先写规范化文本的 UTF-8 SHA-256，第二个摘要有差异时追加在后。脚本从三个封存题集重算指纹，和所附索引比对。它无法证明临时开发材料的来源或完整性，也不能排除近义句、句式相似、已知任务范围或出题者偏差。没有真人玩家参与这三组实验。
